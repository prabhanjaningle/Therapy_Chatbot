"""
Safe fallback responses for rejected LLM outputs.
"""

from app.guardrails.safety_models import SafetyAction, SafetyResult


def build_output_fallback(result: SafetyResult) -> str:
    """
    Return a predefined safe response when generated output
    fails validation.

    The rejected LLM response must never be included here.
    """

    if result.action == SafetyAction.CAUTION:
        return (
            "I'm sorry, but I couldn't generate a suitable response. "
            "Please try sending your message again."
        )

    if result.action == SafetyAction.REFUSE:
        return (
            "I can't provide that response safely. "
            "I can still help with general Behavioral Activation "
            "information and supportive, practical suggestions."
        )

    return (
        "I'm unable to provide a safe response right now. "
        "Please try again. If you need support, consider contacting "
        "a qualified mental health professional."
    )
