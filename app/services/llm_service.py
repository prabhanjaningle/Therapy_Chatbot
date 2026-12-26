import re
import ollama

from app.core.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT,
)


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
                    "num_predict": 512,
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


llm_service = LLMService()