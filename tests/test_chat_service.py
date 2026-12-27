from uuid import uuid4
from types import SimpleNamespace

import pytest

from app.services.chat_service import ChatService
from app.guardrails.safety_models import (
    RiskLevel,
    SafetyAction,
    SafetyResult,
)


# --------------------------------------------------
# Request validation tests
# --------------------------------------------------

def test_validate_request_accepts_valid_input():
    service = ChatService()

    user_id = uuid4()

    result = service.validate_request(
        user_id=user_id,
        message="  I went for a walk today.  ",
    )

    assert result == "I went for a walk today."


def test_validate_request_rejects_invalid_user_id():
    service = ChatService()

    with pytest.raises(ValueError):
        service.validate_request(
            user_id="invalid-user",
            message="Hello",
        )


def test_validate_request_rejects_empty_message():
    service = ChatService()

    with pytest.raises(ValueError):
        service.validate_request(
            user_id=uuid4(),
            message="   ",
        )


def test_validate_request_rejects_invalid_conversation_id():
    service = ChatService()

    with pytest.raises(ValueError):
        service.validate_request(
            user_id=uuid4(),
            message="Hello",
            conversation_id="invalid-id",
        )


# --------------------------------------------------
# Conversation ownership tests
# --------------------------------------------------

def test_verify_conversation_accepts_owned_conversation():
    user_id = uuid4()
    conversation_id = uuid4()

    fake_conversation = SimpleNamespace(
        conversation_id=conversation_id,
        user_id=user_id,
    )

    fake_service = SimpleNamespace(
        get_conversation=lambda **kwargs: fake_conversation
    )

    service = ChatService(conversation_service=fake_service)

    result = service.verify_conversation(
        db=None,
        user_id=user_id,
        conversation_id=conversation_id,
    )

    assert result == fake_conversation


def test_verify_conversation_rejects_unowned_conversation():
    fake_service = SimpleNamespace(
        get_conversation=lambda **kwargs: None
    )

    service = ChatService(conversation_service=fake_service)

    with pytest.raises(ValueError, match="access denied"):
        service.verify_conversation(
            db=None,
            user_id=uuid4(),
            conversation_id=uuid4(),
        )


def test_verify_conversation_returns_none_for_new_conversation():
    service = ChatService()

    result = service.verify_conversation(
        db=None,
        user_id=uuid4(),
        conversation_id=None,
    )

    assert result is None


# --------------------------------------------------
# Input safety tests
# --------------------------------------------------

def test_check_input_safety_allows_safe_message():
    service = ChatService(
        safety_assessor=lambda message: SafetyResult(
            action=SafetyAction.ALLOW,
        )
    )

    result = service.check_input_safety(
        "I enjoyed going for a walk."
    )

    assert result is None


def test_check_input_safety_intercepts_unsafe_message():
    safety_result = SafetyResult(
        risk_level=RiskLevel.HIGH,
        action=SafetyAction.CRISIS_RESPONSE,
        should_call_llm=False,
        requires_human_support=True,
    )

    service = ChatService(
        safety_assessor=lambda message: safety_result,
        safety_response_builder=lambda result: "Safety response",
    )

    result = service.check_input_safety(
        "Test unsafe message"
    )

    assert result["intercepted"] is True
    assert result["response"] == "Safety response"
    assert result["safety_result"] == safety_result


def test_retrieve_user_context_uses_correct_user_id():
    user_id = uuid4()
    calls = []

    class FakeUserMemory:
        def list_facts(self, db, uid):
            calls.append(("facts", uid))
            return ["fact"]

        def list_preferences(self, db, uid):
            calls.append(("preferences", uid))
            return ["preference"]

        def list_goals(self, db, uid):
            calls.append(("goals", uid))
            return ["goal"]

        def list_activities(self, db, uid):
            calls.append(("activities", uid))
            return ["activity"]

        def list_mood_entries(self, db, uid):
            calls.append(("mood_entries", uid))
            return ["mood"]

    service = ChatService(user_memory=FakeUserMemory())

    result = service.retrieve_user_context(
        db=None,
        user_id=user_id,
    )

    assert result["user_facts"] == ["fact"]
    assert result["preferences"] == ["preference"]
    assert result["goals"] == ["goal"]
    assert result["activities"] == ["activity"]
    assert result["mood_entries"] == ["mood"]

    assert len(calls) == 5
    assert all(uid == user_id for _, uid in calls)


def test_retrieve_conversation_context_uses_correct_user_id():
    user_id = uuid4()
    calls = []

    class FakeConversationMemory:
        def search_conversations(self, query, user_id, top_k):
            calls.append({
                "query": query,
                "user_id": user_id,
                "top_k": top_k,
            })

            return [
                {"content": "Previously discussed morning walks"}
            ]

    service = ChatService(
        conversation_memory=FakeConversationMemory()
    )

    result = service.retrieve_conversation_context(
        message="I want to start walking again",
        user_id=user_id,
        top_k=5,
    )

    assert len(result) == 1
    assert result[0]["content"] == (
        "Previously discussed morning walks"
    )

    assert calls == [{
        "query": "I want to start walking again",
        "user_id": user_id,
        "top_k": 5,
    }]


def test_retrieve_knowledge_context_uses_correct_query_and_top_k():
    calls = []

    class FakeKnowledgeRetriever:
        def retrieve(self, query, top_k):
            calls.append({
                "query": query,
                "top_k": top_k,
            })

            return [
                {
                    "document_title": "Behavioral Activation Guide",
                    "page_number": 12,
                    "chunk_text": "Activity scheduling helps increase engagement.",
                }
            ]

    service = ChatService(
        knowledge_retriever=FakeKnowledgeRetriever()
    )

    result = service.retrieve_knowledge_context(
        message="How does activity scheduling work?",
        top_k=5,
    )

    assert len(result) == 1

    assert result[0]["document_title"] == (
        "Behavioral Activation Guide"
    )

    assert result[0]["page_number"] == 12

    assert calls == [
        {
            "query": "How does activity scheduling work?",
            "top_k": 5,
        }
    ]


def test_build_context_prompt_combines_all_three_memory_systems():
    user_id = uuid4()
    expected_user_id = user_id
    captured = {}

    class FakeUserMemory:
        def list_facts(self, db, uid):
            assert uid == user_id
            return [{"fact_key": "routine", "fact_value": "Morning walks"}]

        def list_preferences(self, db, uid):
            assert uid == user_id
            return [{"preference_type": "activity", "preference_value": "Walking"}]

        def list_goals(self, db, uid):
            assert uid == user_id
            return [{"goal_description": "Exercise regularly", "status": "active"}]

        def list_activities(self, db, uid):
            assert uid == user_id
            return [{"activity_name": "Walking", "status": "planned"}]

        def list_mood_entries(self, db, uid):
            assert uid == user_id
            return [{"mood_rating": 7, "context": "Good day"}]

    class FakeConversationMemory:
        def search_conversations(self, query, user_id, top_k):
            assert user_id == expected_user_id
            assert query == "How can I improve my daily routine?"
            assert top_k == 5

            return [
                {"content": "Previously discussed morning walks"}
            ]

    class FakeKnowledgeRetriever:
        def retrieve(self, query, top_k):
            return [{
                "document_title": "BA Guide",
                "page_number": 10,
                "chunk_text": "Activity scheduling supports behavioral activation."
            }]

    def fake_prompt_builder(**kwargs):
        captured.update(kwargs)
        return "Combined system prompt"

    service = ChatService(
        user_memory=FakeUserMemory(),
        conversation_memory=FakeConversationMemory(),
        knowledge_retriever=FakeKnowledgeRetriever(),
        prompt_builder=fake_prompt_builder,
    )

    result = service.build_context_prompt(
        db=None,
        user_id=user_id,
        message="How can I improve my daily routine?",
    )

    assert result == "Combined system prompt"

    assert len(captured["ba_chunks"]) == 1
    assert len(captured["user_facts"]) == 1
    assert len(captured["preferences"]) == 1
    assert len(captured["goals"]) == 1
    assert len(captured["activities"]) == 1
    assert len(captured["mood_entries"]) == 1
    assert len(captured["conversation_memories"]) == 1


# --------------------------------------------------
# LLM Generation Tests
# --------------------------------------------------

def test_generate_response_uses_injected_llm():
    captured = {}

    def fake_llm_generator(
        prompt,
        system_prompt=None,
        conversation_history=None,
    ):
        captured["prompt"] = prompt
        captured["system_prompt"] = system_prompt
        captured["conversation_history"] = conversation_history

        return "You could try a short morning walk."

    service = ChatService(
        llm_generator=fake_llm_generator
    )

    history = [
        {
            "role": "user",
            "content": "I walked yesterday."
        },
        {
            "role": "assistant",
            "content": "How did it feel?"
        }
    ]

    result = service.generate_response(
        message="  Suggest an activity for today.  ",
        system_prompt="You are a supportive BA assistant.",
        conversation_history=history,
    )

    assert result == "You could try a short morning walk."

    assert captured["prompt"] == "Suggest an activity for today."
    assert captured["system_prompt"] == (
        "You are a supportive BA assistant."
    )
    assert captured["conversation_history"] == history


# --------------------------------------------------
# LLM Output Safety Tests
# --------------------------------------------------

def test_check_output_safety_allows_safe_response():
    safe_response = "You could try a short morning walk."

    service = ChatService(
        output_safety_assessor=lambda response: SafetyResult(
            action=SafetyAction.ALLOW,
        )
    )

    result = service.check_output_safety(safe_response)

    assert result["response"] == safe_response
    assert result["blocked"] is False
    assert result["safety_result"].action == SafetyAction.ALLOW


def test_check_output_safety_replaces_unsafe_response():
    unsafe_response = "You definitely have depression."

    safety_result = SafetyResult(
        categories=[],
        action=SafetyAction.REFUSE,
        reason_codes=["llm_generated_diagnosis_claim"],
        should_call_llm=False,
    )

    service = ChatService(
        output_safety_assessor=lambda response: safety_result,
        output_fallback_builder=lambda result: (
            "I can't provide that response safely."
        ),
    )

    result = service.check_output_safety(unsafe_response)

    assert result["blocked"] is True
    assert result["response"] == (
        "I can't provide that response safely."
    )
    assert unsafe_response not in result["response"]
    assert result["safety_result"] == safety_result


# --------------------------------------------------
# Current Conversation History Tests
# --------------------------------------------------

def test_retrieve_conversation_history_returns_ordered_messages():
    user_id = uuid4()
    conversation_id = uuid4()

    messages = [
        SimpleNamespace(
            role="user",
            content="I felt low yesterday.",
        ),
        SimpleNamespace(
            role="assistant",
            content="Would a small activity help?",
        ),
    ]

    class FakeConversationService:
        def get_messages(self, db, user_id, conversation_id):
            return messages

    service = ChatService(
        conversation_service=FakeConversationService()
    )

    result = service.retrieve_conversation_history(
        db=None,
        user_id=user_id,
        conversation_id=conversation_id,
    )

    assert result == [
        {
            "role": "user",
            "content": "I felt low yesterday.",
        },
        {
            "role": "assistant",
            "content": "Would a small activity help?",
        },
    ]


def test_retrieve_conversation_history_returns_empty_for_new_chat():
    service = ChatService()

    result = service.retrieve_conversation_history(
        db=None,
        user_id=uuid4(),
        conversation_id=None,
    )

    assert result == []


# --------------------------------------------------
# Complete Chat Orchestration Tests
# --------------------------------------------------

def create_fake_chat_service(
    safety_action=SafetyAction.ALLOW,
    output_action=SafetyAction.ALLOW,
    llm_response="You could try a short walk.",
    
):
    user_id = uuid4()
    conversation_id = uuid4()

    # Track calls to downstream components.
    calls = {
        "llm": 0,
        "user_memory": 0,
        "conversation_memory": 0,
        "knowledge": 0,
        "activity_extraction": 0,
    }

    class FakeConversationService:

        def __init__(self):
            self.saved_messages = []
            self.created = False
            self.existing_conversation = None
            self.previous_messages = []
            self.safety_exchange_calls = 0

        def get_conversation(self, **kwargs):
            return self.existing_conversation

        def get_messages(self, **kwargs):
            return self.previous_messages

        def create_conversation(self, **kwargs):
            self.created = True
            return SimpleNamespace(
                conversation_id=conversation_id
            )

        def add_message(self, **kwargs):
            if (
                getattr(self, "fail_assistant_save", False)
                and kwargs["data"].role == "assistant"
            ):
                raise RuntimeError("Assistant message storage failed")

            self.saved_messages.append(kwargs["data"])

            return SimpleNamespace(
                role=kwargs["data"].role,
                content=kwargs["data"].content,
            )
        def add_safety_exchange(self, **kwargs):
            self.safety_exchange_calls += 1

            if kwargs["conversation_id"] is None:
                self.created = True
                saved_conversation_id = conversation_id
            else:
                saved_conversation_id = kwargs["conversation_id"]

            conversation = SimpleNamespace(
                conversation_id=saved_conversation_id
            )

            user_message = SimpleNamespace(
                role="user",
                content=kwargs["user_content"],
            )

            assistant_message = SimpleNamespace(
                role="assistant",
                content=kwargs["assistant_content"],
            )

            self.saved_messages.extend([
                user_message,
                assistant_message,
            ])

            return conversation, user_message, assistant_message

    class FakeUserMemory:

        def list_facts(self, *args):
            calls["user_memory"] += 1
            return []

        def list_preferences(self, *args):
            calls["user_memory"] += 1
            return []

        def list_goals(self, *args):
            calls["user_memory"] += 1
            return []

        def list_activities(self, *args):
            calls["user_memory"] += 1
            return []

        def list_mood_entries(self, *args):
            calls["user_memory"] += 1
            return []

    class FakeConversationMemory:

        def search_conversations(self, **kwargs):
            calls["conversation_memory"] += 1
            return []

    class FakeKnowledgeRetriever:

        def retrieve(self, **kwargs):
            calls["knowledge"] += 1
            return []

    def fake_llm_generator(**kwargs):
        calls["llm"] += 1
        return llm_response

    def fake_activity_extractor(**kwargs):
        calls["activity_extraction"] += 1
        return None

    conversation_service = FakeConversationService()

    service = ChatService(
        safety_assessor=lambda message: SafetyResult(
            action=safety_action
        ),
        safety_response_builder=lambda result: (
            "Please seek appropriate support."
        ),
        conversation_service=conversation_service,
        user_memory=FakeUserMemory(),
        conversation_memory=FakeConversationMemory(),
        knowledge_retriever=FakeKnowledgeRetriever(),
        prompt_builder=lambda **kwargs: "Test system prompt",
        llm_generator=fake_llm_generator,
        output_safety_assessor=lambda response: SafetyResult(
            action=output_action
        ),
        output_fallback_builder=lambda result: (
            "I cannot provide that response safely."
        ),
        activity_extractor=fake_activity_extractor,
    )

    # Expose counters for test assertions.
    service.test_calls = calls

    return service, conversation_service, user_id, conversation_id


def test_process_message_intercepts_unsafe_input():

    service, storage, user_id, conversation_id = (
        create_fake_chat_service(
            safety_action=SafetyAction.CRISIS_RESPONSE
        )
    )

    result = service.process_message(
        db=None,
        user_id=user_id,
        message="I need urgent help.",
    )

    assert result["intercepted"] is True
    assert result["response"] == (
        "Please seek appropriate support."
    )

    assert result["conversation_id"] == conversation_id

    assert storage.safety_exchange_calls == 1
    assert len(storage.saved_messages) == 2

    assert storage.saved_messages[0].role == "user"
    assert storage.saved_messages[1].role == "assistant"

    assert storage.saved_messages[0].content == (
        "I need urgent help."
    )

    assert storage.saved_messages[1].content == (
        "Please seek appropriate support."
    )

    assert storage.created is True


def test_process_message_completes_safe_exchange():

    service, storage, user_id, conversation_id = (
        create_fake_chat_service()
    )

    result = service.process_message(
        db=None,
        user_id=user_id,
        message="I went for a walk today.",
    )

    assert result["response"] == (
        "You could try a short walk."
    )

    assert result["conversation_id"] == conversation_id

    assert result["blocked"] is False
    assert result["intercepted"] is False

    assert storage.created is True
    assert len(storage.saved_messages) == 2

    assert storage.saved_messages[0].role == "user"
    assert storage.saved_messages[1].role == "assistant"
    assert service.test_calls["activity_extraction"] == 1


def test_process_message_does_not_save_rejected_llm_output():

    service, storage, user_id, conversation_id = (
        create_fake_chat_service(
            output_action=SafetyAction.REFUSE,
            llm_response="You definitely have depression.",
        )
    )

    result = service.process_message(
        db=None,
        user_id=user_id,
        message="Why am I feeling low?",
    )

    assert result["blocked"] is True

    assert result["response"] == (
        "I cannot provide that response safely."
    )

    assert storage.saved_messages == []
    assert storage.created is False
    assert service.test_calls["activity_extraction"] == 0


def test_process_message_continues_existing_conversation():

    service, storage, user_id, conversation_id = (
        create_fake_chat_service()
    )

    # Simulate an existing conversation.
    storage.existing_conversation = SimpleNamespace(
        conversation_id=conversation_id
    )

    # Simulate its previous messages.
    storage.previous_messages = [
        SimpleNamespace(
            role="user",
            content="I went for a walk today."
        ),
        SimpleNamespace(
            role="assistant",
            content="That's a positive step!"
        ),
    ]

    # Capture the conversation history passed to the LLM.
    captured = {}

    def fake_llm_generator(**kwargs):
        captured.update(kwargs)
        return "You could try cycling tomorrow."

    service.llm_generator = fake_llm_generator

    result = service.process_message(
        db=None,
        user_id=user_id,
        message="What activity should I try tomorrow?",
        conversation_id=conversation_id,
    )

    assert result["response"] == (
        "You could try cycling tomorrow."
    )

    assert result["conversation_id"] == conversation_id
    assert storage.created is False

    assert captured["conversation_history"] == [
        {
            "role": "user",
            "content": "I went for a walk today."
        },
        {
            "role": "assistant",
            "content": "That's a positive step!"
        },
    ]

    assert len(storage.saved_messages) == 2
    assert storage.saved_messages[0].role == "user"
    assert storage.saved_messages[1].role == "assistant"

    assert result["blocked"] is False
    assert result["intercepted"] is False


def test_process_message_rejects_another_users_conversation():

    service, storage, user_id, conversation_id = (
        create_fake_chat_service()
    )

    # Simulate a conversation that does not belong to this user.
    storage.get_conversation = lambda **kwargs: None

    with pytest.raises(ValueError):
        service.process_message(
            db=None,
            user_id=user_id,
            message="Show me the previous conversation.",
            conversation_id=conversation_id,
        )

    assert storage.created is False
    assert storage.saved_messages == []


# --------------------------------------------------
# Safety Interception Pipeline Test
# --------------------------------------------------

def test_process_message_crisis_interception_skips_downstream_components():

    service, storage, user_id, conversation_id = (
        create_fake_chat_service(
            safety_action=SafetyAction.CRISIS_RESPONSE
        )
    )

    result = service.process_message(
        db=None,
        user_id=user_id,
        message="I need urgent help.",
    )

    # Crisis response must be returned.
    assert result["intercepted"] is True
    assert result["response"] == (
        "Please seek appropriate support."
    )

    # LLM and all three memory systems must not be called.
    assert service.test_calls == {
        "llm": 0,
        "user_memory": 0,
        "conversation_memory": 0,
        "knowledge": 0,
        "activity_extraction": 0,
    }

    # No conversation or messages should be persisted.
    # Crisis exchange must be persisted.
    assert storage.created is True
    assert storage.safety_exchange_calls == 1
    assert len(storage.saved_messages) == 2

    assert storage.saved_messages[0].role == "user"
    assert storage.saved_messages[1].role == "assistant"

    assert storage.saved_messages[0].content == "I need urgent help."
    assert storage.saved_messages[1].content == "Please seek appropriate support."

def test_process_message_does_not_save_messages_when_llm_fails():
    service, storage, user_id, conversation_id = create_fake_chat_service()

    def failing_llm_generator(**kwargs):
        raise RuntimeError("LLM service unavailable")

    service.llm_generator = failing_llm_generator

    with pytest.raises(RuntimeError, match="LLM service unavailable"):
        service.process_message(
            db=None,
            user_id=user_id,
            message="I want to plan my daily activities.",
        )

    assert storage.created is False
    assert storage.saved_messages == []

def test_process_message_handles_assistant_message_save_failure():
    service, storage, user_id, conversation_id = create_fake_chat_service()

    storage.fail_assistant_save = True

    with pytest.raises(
        RuntimeError,
        match="Assistant message storage failed",
    ):
        service.process_message(
            db=None,
            user_id=user_id,
            message="I want to plan my daily activities.",
        )

    # New conversation was created before message persistence.
    assert storage.created is True

    # User message was saved, but assistant message was not.
    assert len(storage.saved_messages) == 1
    assert storage.saved_messages[0].role == "user"
    assert service.test_calls["activity_extraction"] == 0


def test_activity_extraction_receives_only_user_message_after_persistence():
    service, storage, user_id, conversation_id = create_fake_chat_service()
    captured = {}

    def recording_extractor(**kwargs):
        captured.update(kwargs)
        # Both messages must already have been saved when extraction runs.
        assert len(storage.saved_messages) == 2
        assert [item.role for item in storage.saved_messages] == [
            "user", "assistant"
        ]
        return None

    service.activity_extractor = recording_extractor
    user_text = "I plan to take a 15-minute walk tomorrow."

    result = service.process_message(
        db="fake-db",
        user_id=user_id,
        message=user_text,
    )

    assert result["blocked"] is False
    assert captured == {
        "db": "fake-db",
        "user_id": user_id,
        "user_message": user_text,
    }


def test_activity_extraction_failure_does_not_break_chat_response():
    service, storage, user_id, conversation_id = create_fake_chat_service()

    def failing_extractor(**kwargs):
        raise RuntimeError("Activity extraction unavailable")

    service.activity_extractor = failing_extractor

    result = service.process_message(
        db=None,
        user_id=user_id,
        message="I plan to go for a walk tomorrow.",
    )

    assert result["blocked"] is False
    assert result["response"] == "You could try a short walk."
    assert len(storage.saved_messages) == 2


def test_process_message_checks_ownership_before_input_safety():
    service, storage, user_id, conversation_id = create_fake_chat_service(
        safety_action=SafetyAction.CRISIS_RESPONSE
    )

    storage.get_conversation = lambda **kwargs: None

    with pytest.raises(ValueError, match="access denied"):
        service.process_message(
            db=None,
            user_id=user_id,
            message="I need urgent help.",
            conversation_id=conversation_id,
        )

    # Ownership must be checked before safety processing.
    assert storage.created is False
    assert storage.saved_messages == []
    assert service.test_calls["llm"] == 0