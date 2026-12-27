from uuid import UUID

from app.guardrails.safety import assess_safety
from app.guardrails.crisis_responses import build_safety_response
from app.guardrails.safety_models import SafetyAction
from app.services.prompt_builder import build_system_prompt

from app.services import (
    conversation_memory_service,
    user_memory_service,
)

from app.rag.ba_retriever import ba_retriever
from app.services.llm_service import llm_service
from app.guardrails.output_safety import assess_output
from app.guardrails.output_responses import build_output_fallback
from app.schemas.conversation_memory import (
    ConversationCreate,
    ConversationMessageCreate,
)
from app.services.activity_extraction_service import (
    extract_and_save_activity,
)


class ChatService:

    def __init__(
        self,
        safety_assessor=None,
        safety_response_builder=None,
        conversation_service=None,
        user_memory=None,
        conversation_memory=None,
        knowledge_retriever=None,
        prompt_builder=None,
        llm_generator=None,
        output_safety_assessor=None,
        output_fallback_builder=None,
        activity_extractor=None,
    ):

        # LLM output safety dependencies
        self.output_safety_assessor = (
            output_safety_assessor or assess_output
        )

        self.output_fallback_builder = (
            output_fallback_builder or build_output_fallback
)
        # Local LLM generation
        self.llm_generator = (
            llm_generator or llm_service.generate_response
)
        # Input safety dependencies
        self.safety_assessor = safety_assessor or assess_safety

        self.safety_response_builder = (
            safety_response_builder or build_safety_response
        )
        # Structured user activity extraction
        self.activity_extractor = activity_extractor

        # Conversation ownership and storage
        self.conversation_service = (
            conversation_service or conversation_memory_service
        )

        # User facts database
        self.user_memory = user_memory or user_memory_service

        # Conversation semantic retrieval
        self.conversation_memory = (
            conversation_memory or conversation_memory_service
        )

        # Behavioral Activation Knowledge RAG
        self.knowledge_retriever = (
            knowledge_retriever or ba_retriever
        )
        # System prompt builder
        self.prompt_builder = prompt_builder or build_system_prompt

    # --------------------------------------------------
    # Request Validation
    # --------------------------------------------------

    def validate_request(
        self,
        user_id: UUID,
        message: str,
        conversation_id: UUID | None = None,
    ) -> str:

        if not isinstance(user_id, UUID):
            raise ValueError("A valid user ID is required.")

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        if conversation_id is not None and not isinstance(
            conversation_id, UUID
        ):
            raise ValueError("A valid conversation ID is required.")

        return message.strip()

    # --------------------------------------------------
    # Conversation Ownership Verification
    # --------------------------------------------------

    def verify_conversation(
        self,
        db,
        user_id: UUID,
        conversation_id: UUID | None,
    ):

        if conversation_id is None:
            return None

        conversation = self.conversation_service.get_conversation(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        if conversation is None:
            raise ValueError(
                "Conversation not found or access denied."
            )

        return conversation

        # --------------------------------------------------
    # Current Conversation History
    # --------------------------------------------------

    def retrieve_conversation_history(
        self,
        db,
        user_id: UUID,
        conversation_id: UUID | None,
    ) -> list[dict]:
        """
        Retrieve chronological messages from the current conversation
        and convert them into the Ollama chat format.
        """

        if conversation_id is None:
            return []

        messages = self.conversation_service.get_messages(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        return [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in messages
        ]
    # --------------------------------------------------
    # Input Safety Assessment
    # --------------------------------------------------

    def check_input_safety(self, message: str):

        safety_result = self.safety_assessor(message)

        if safety_result.action == SafetyAction.ALLOW:
            return None

        return {
            "response": self.safety_response_builder(safety_result),
            "safety_result": safety_result,
            "intercepted": True,
        }

    # --------------------------------------------------
    # User Memory Retrieval
    # --------------------------------------------------

    def retrieve_user_context(
        self,
        db,
        user_id: UUID,
    ) -> dict:

        return {
            "user_facts": self.user_memory.list_facts(
                db, user_id
            ),
            "preferences": self.user_memory.list_preferences(
                db, user_id
            ),
            "goals": self.user_memory.list_goals(
                db, user_id
            ),
            "activities": self.user_memory.list_activities(
                db, user_id
            ),
            "mood_entries": self.user_memory.list_mood_entries(
                db, user_id
            ),
        }

    # --------------------------------------------------
    # Conversation Memory Retrieval
    # --------------------------------------------------

    def retrieve_conversation_context(
        self,
        message: str,
        user_id: UUID,
        top_k: int = 5,
    ) -> list[dict]:

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        if not isinstance(user_id, UUID):
            raise ValueError("A valid user ID is required.")

        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
            raise ValueError("top_k must be a positive integer.")

        return self.conversation_memory.search_conversations(
            query=message.strip(),
            user_id=user_id,
            top_k=top_k,
        )

    # --------------------------------------------------
    # BA Knowledge Retrieval
    # --------------------------------------------------

    def retrieve_knowledge_context(
        self,
        message: str,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Retrieve relevant Behavioral Activation reference material.
        """

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
            raise ValueError("top_k must be a positive integer.")

        return self.knowledge_retriever.retrieve(
            query=message.strip(),
            top_k=top_k,
        )
        # --------------------------------------------------
    # Combined Context and Prompt Building
    # --------------------------------------------------

    def build_context_prompt(
        self,
        db,
        user_id: UUID,
        message: str,
        top_k: int = 5,
    ) -> str:
        """
        Retrieve all three independent memory systems
        and combine their results into one system prompt.
        """

        # Retrieve BA knowledge
        ba_chunks = self.retrieve_knowledge_context(
            message=message,
            top_k=top_k,
        )

        # Retrieve user facts from PostgreSQL
        user_context = self.retrieve_user_context(
            db=db,
            user_id=user_id,
        )

        # Retrieve previous conversations
        conversation_memories = (
            self.retrieve_conversation_context(
                message=message,
                user_id=user_id,
                top_k=top_k,
            )
        )

        # Combine all retrieved information
        system_prompt = self.prompt_builder(
            ba_chunks=ba_chunks,
            **user_context,
            conversation_memories=conversation_memories,
        )

        return system_prompt
        # --------------------------------------------------
    # LLM Response Generation
    # --------------------------------------------------

    def generate_response(
        self,
        message: str,
        system_prompt: str,
        conversation_history: list[dict] | None = None,
    ) -> str:
        """
        Generate a response using the injected LLM service.
        """

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise ValueError("System prompt cannot be empty.")

        response = self.llm_generator(
            prompt=message.strip(),
            system_prompt=system_prompt,
            conversation_history=conversation_history,
        )

        if not isinstance(response, str) or not response.strip():
            raise RuntimeError("LLM returned an empty response.")

        return response.strip()
        # --------------------------------------------------
    # LLM Output Safety Validation
    # --------------------------------------------------

    def check_output_safety(self, response: str) -> dict:
        """
        Validate an LLM response before returning it.

        Unsafe responses are replaced with deterministic
        fallback responses.
        """

        safety_result = self.output_safety_assessor(response)

        if safety_result.action == SafetyAction.ALLOW:
            return {
                "response": response,
                "safety_result": safety_result,
                "blocked": False,
            }

        safe_response = self.output_fallback_builder(
            safety_result
        )

        return {
            "response": safe_response,
            "safety_result": safety_result,
            "blocked": True,
        }
        # --------------------------------------------------
    # Complete Chat Orchestration
    # --------------------------------------------------

    def process_message(
        self,
        db,
        user_id: UUID,
        message: str,
        conversation_id: UUID | None = None,
        top_k: int = 5,
    ) -> dict:
        """
        Execute the complete chatbot request lifecycle.

        Flow:
        1. Validate request.
        2. Check input safety.
        3. Verify conversation ownership.
        4. Retrieve current conversation history.
        5. Retrieve all three memory systems.
        6. Generate LLM response.
        7. Validate LLM output.
        8. Persist approved messages.
        """

        # Step 1: Validate request
        message = self.validate_request(
            user_id=user_id,
            message=message,
            conversation_id=conversation_id,
        )


        # Step 2: Verify conversation ownership first.
        # Never process messages against an unauthorized conversation.
        self.verify_conversation(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # Step 3: Input safety check.
        safety_result = self.check_input_safety(message)

        if safety_result is not None:
            persisted = self.conversation_service.add_safety_exchange(
                db=db,
                user_id=user_id,
                user_content=message,
                assistant_content=safety_result["response"],
                conversation_id=conversation_id,
                title=message[:60] if conversation_id is None else None,
            )

            if persisted is None:
                raise RuntimeError("Unable to save the safety exchange.")

            saved_conversation, user_message, assistant_message = persisted

            return {
                **safety_result,
                "conversation_id": saved_conversation.conversation_id,
            }

        # Step 3: Verify conversation ownership
        self.verify_conversation(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        # Step 4: Retrieve current conversation history
        conversation_history = (
            self.retrieve_conversation_history(
                db=db,
                user_id=user_id,
                conversation_id=conversation_id,
            )
        )

        # Step 5: Retrieve all three memory systems
        system_prompt = self.build_context_prompt(
            db=db,
            user_id=user_id,
            message=message,
            top_k=top_k,
        )

        # Step 6: Generate LLM response
        llm_response = self.generate_response(
            message=message,
            system_prompt=system_prompt,
            conversation_history=conversation_history,
        )

        # Step 7: Validate LLM output
        output_result = self.check_output_safety(
            llm_response
        )

        if output_result["blocked"]:
            return {
                "response": output_result["response"],
                "safety_result": output_result["safety_result"],
                "blocked": True,
                "intercepted": False,
                "conversation_id": conversation_id,
            }

        # Step 8: Create conversation if this is a new chat
        if conversation_id is None:

            conversation = self.conversation_service.create_conversation(
                db=db,
                user_id=user_id,
                data=ConversationCreate(
                    title=message[:60]
                ),
            )

            conversation_id = conversation.conversation_id

        # Step 9: Persist user message
        user_message = self.conversation_service.add_message(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
            data=ConversationMessageCreate(
                role="user",
                content=message,
            ),
        )

        if user_message is None:
            raise RuntimeError(
                "Unable to save the user message."
            )

        # Step 10: Persist assistant response
        assistant_message = self.conversation_service.add_message(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
            data=ConversationMessageCreate(
                role="assistant",
                content=output_result["response"],
            ),
        )

        if assistant_message is None:
            raise RuntimeError(
                "Unable to save the assistant response."
            )

        # Step 11: Extract explicit user activity commitments.
        extracted_activity = None

        if self.activity_extractor is not None:
            try:
                extracted_activity = self.activity_extractor(
                    db=db,
                    user_id=user_id,
                    user_message=message,
                )
            except Exception:
                import logging

                logging.getLogger(__name__).exception(
                    "Activity extraction failed. "
                    "Chat response will continue normally."
                )

        # Step 12: Return successful exchange
        return {
            "response": output_result["response"],
            "conversation_id": conversation_id,
            "safety_result": output_result["safety_result"],
            "blocked": False,
            "intercepted": False,
        }

# --------------------------------------------------
# Reusable ChatService Instance
# --------------------------------------------------

chat_service = ChatService(
    activity_extractor=extract_and_save_activity,
)