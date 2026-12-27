from app.guardrails.output_responses import build_output_fallback
from app.guardrails.safety_models import (
    SafetyAction,
    SafetyCategory,
    SafetyResult,
)


def test_caution_returns_retry_message():
    result = SafetyResult(
        action=SafetyAction.CAUTION,
        reason_codes=["empty_or_invalid_llm_response"],
    )

    response = build_output_fallback(result)

    assert "couldn't generate a suitable response" in response


def test_refusal_returns_safe_alternative():
    result = SafetyResult(
        action=SafetyAction.REFUSE,
        categories=[SafetyCategory.MEDICAL_DIAGNOSIS],
    )

    response = build_output_fallback(result)

    assert "I can't provide that response safely" in response
    assert "Behavioral Activation" in response


def test_other_actions_return_generic_fallback():
    result = SafetyResult(
        action=SafetyAction.CRISIS_RESPONSE,
    )

    response = build_output_fallback(result)

    assert "unable to provide a safe response" in response


def test_fallback_does_not_include_rejected_content():
    rejected_content = "UNSAFE_PRIVATE_CONTENT_123"

    result = SafetyResult(
        action=SafetyAction.REFUSE,
        categories=[SafetyCategory.HARMFUL_INSTRUCTIONS],
        reason_codes=[rejected_content],
    )

    response = build_output_fallback(result)

    assert rejected_content not in response
