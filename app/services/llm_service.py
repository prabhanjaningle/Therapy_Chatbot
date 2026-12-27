import re
import ollama

from app.core.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT,
)
from app.schemas.activity_extraction import ActivityExtraction


class LLMService:
    """Handles communication with the local Ollama LLM."""

    def __init__(self):
        self.model = OLLAMA_MODEL
        self.client = ollama.Client(
            host=OLLAMA_BASE_URL,
            timeout=OLLAMA_TIMEOUT,
        )

    def check_connection(self):
        """Check whether the Ollama server is reachable."""
        try:
            self.client.list()
            return True
        except Exception as error:
            raise ConnectionError(
                f"Could not connect to Ollama: {error}"
            ) from error

    def _clean_response(self, content):
        """Remove visible Qwen3 thinking content."""

        if not content:
            return ""

        if "</think>" in content:
            content = content.rsplit("</think>", 1)[-1]

        content = re.sub(
            r"<think>.*?</think>",
            "",
            content,
            flags=re.DOTALL,
        )

        return content.strip()

    def generate_response(
        self,
        prompt,
        system_prompt=None,
        conversation_history=None,
    ):
        """Generate a response using Ollama."""

        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt,
            })

        if conversation_history:
            messages.extend(conversation_history)

        messages.append({
            "role": "user",
            "content": prompt,
        })

        try:
            response = self.client.chat(
                model=self.model,
                messages=messages,
                think=False,
                stream=False,
                options={
                    "temperature": 0.4,
                    "num_predict": 1536,
                },
            )

            return self._clean_response(
                response.message.content
            )

        except ollama.ResponseError as error:
            raise RuntimeError(
                f"Ollama model error: {error}"
            ) from error

        except Exception as error:
            raise RuntimeError(
                f"Failed to generate LLM response: {error}"
            ) from error

    def extract_activity(self, user_message: str) -> ActivityExtraction:
        """
        Extract an activity only when the user explicitly
        commits to performing it.
        """

        if not isinstance(user_message, str) or not user_message.strip():
            raise ValueError("User message cannot be empty.")

        system_prompt = """
            You are a structured activity extraction system.

            Extract planned activities only from the user's own message.

            Rules:
            1. Set explicit_commitment=true only when the user clearly
            commits to performing an activity.
            2. Examples of commitments:
            - I will walk tomorrow.
            - I'll try a 15-minute walk on Monday.
            - I am going to exercise this evening.
            3. Examples that are NOT commitments:
            - Maybe I should walk.
            - I could exercise someday.
            - What activities should I try?
            - I want to become healthier.
            4. Never extract activities suggested by an assistant.
            5. Do not invent dates, durations, or activity details.
            6. If there is no explicit commitment, set explicit_commitment=false
            and all other fields to null.
            7. Return only data matching the supplied JSON schema.
            """

        try:
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_message.strip(),
                    },
                ],
                format=ActivityExtraction.model_json_schema(),
                think=False,
                stream=False,
                options={
                    "temperature": 0,
                    "num_predict": 256,
                },
            )

            content = self._clean_response(
                response.message.content
            )

            return ActivityExtraction.model_validate_json(content)

        except Exception as error:
            raise RuntimeError(
                f"Activity extraction failed: {error}"
            ) from error


llm_service = LLMService()