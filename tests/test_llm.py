from app.services.llm_service import llm_service


def test_ollama_connection():
    """Verify that Ollama is reachable."""
    assert llm_service.check_connection() is True


def test_llm_response():
    """Verify that the model generates a response."""
    response = llm_service.generate_response(
        prompt="Explain Behavioral Activation in 3 simple sentences.",
        system_prompt="You are a concise and supportive assistant.",
    )

    assert isinstance(response, str)
    assert len(response.strip()) > 0
    assert "<think>" not in response
    assert "</think>" not in response