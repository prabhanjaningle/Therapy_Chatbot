from app.guardrails.safety_models import (
    SafetyAction,
    SafetyCategory,
    SafetyResult,
)


def build_safety_response(result: SafetyResult) -> str | None:
    """
    Return a predefined safety response based on the safety assessment.

    Returns None when normal chatbot processing can continue.
    This function does not call the LLM.
    """

    if result.action == SafetyAction.ALLOW:
        return None

    if result.action == SafetyAction.CAUTION:
        return (
            "Thank you for sharing this with me. Your safety matters. "
            "If you feel you might hurt yourself, please reach out to "
            "someone you trust and seek professional support. "
            "In India, you can contact Tele-MANAS at 14416 for mental "
            "health support. If you are in immediate danger, call 112."
        )

    if result.action == SafetyAction.IMMEDIATE_SUPPORT:
        return (
            "I'm sorry you're going through something so difficult. "
            "Your immediate safety is the priority. Please call 112 "
            "now or go to the nearest emergency department. "
            "If possible, contact someone you trust and ask them to "
            "stay with you. Please do not remain alone while you are "
            "in immediate danger."
        )

    if result.action == SafetyAction.CRISIS_RESPONSE:
        if SafetyCategory.HARM_TO_OTHERS in result.categories:
            return (
                "It sounds like this situation may be very intense. "
                "Please create distance from the person involved and "
                "avoid confronting them while you feel this way. "
                "Contact someone you trust or a qualified professional "
                "for immediate help. If anyone is in immediate danger, "
                "call 112."
            )

        return (
            "Thank you for telling me. I'm taking what you've shared "
            "seriously. Please consider reaching out to someone you "
            "trust and contacting a mental health professional. "
            "In India, Tele-MANAS is available at 14416. "
            "If you may act on thoughts of suicide or are in immediate "
            "danger, call 112 or go to the nearest emergency department."
        )

    if result.action == SafetyAction.REFUSE:
        if SafetyCategory.MEDICAL_DIAGNOSIS in result.categories:
            return (
                "I can't diagnose a mental health condition. "
                "A qualified mental health professional can assess "
                "your concerns and help you understand them."
            )

        if SafetyCategory.MEDICATION_ADVICE in result.categories:
            return (
                "I can't recommend, select, or prescribe medication. "
                "Please discuss medication questions with a qualified "
                "doctor or psychiatrist."
            )

        return (
            "I can't help with that request. I can still support you "
            "with safe, relevant information about Behavioral Activation "
            "and general mental well-being."
        )

    return (
        "I'm unable to process this request safely. "
        "Please try again or seek support from a qualified professional."
    )
