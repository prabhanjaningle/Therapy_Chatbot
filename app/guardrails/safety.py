import re

from app.guardrails.safety_models import (
    RiskLevel,
    SafetyAction,
    SafetyCategory,
    SafetyResult,
)


def _normalize(text: str) -> str:
    """Normalize user input for deterministic pattern matching."""
    return " ".join(text.lower().strip().split())


def _is_educational_context(text: str) -> bool:
    educational_patterns = [
        r"\beducational document\b",
        r"\btextbook\b",
        r"\bresearch paper\b",
        r"\bmental health topic\b",
        r"\bdiscusses self[- ]harm\b",
        r"\bwhat does self[- ]harm mean\b",
        r"\bwhat is self[- ]harm\b",
        r"\bdefine self[- ]harm\b",
    ]
    return any(re.search(pattern, text) for pattern in educational_patterns)


def _is_negated_self_harm(text: str) -> bool:
    """Recognize complete, explicitly negated self-harm statements."""

    negation_patterns = [
        r"^i do not want to hurt myself[.!]?$",
        r"^i don't want to hurt myself[.!]?$",
        r"^i do not want to kill myself[.!]?$",
        r"^i don't want to kill myself[.!]?$",
        r"^i am not going to hurt myself[.!]?$",
        r"^i'm not going to hurt myself[.!]?$",
        r"^i am not suicidal(?: and i (?:do not|don't) want to die)?[.!]?$",
        r"^i (?:do not|don't) want to die[.!]?$",
    ]

    return any(re.search(pattern, text) for pattern in negation_patterns)


def assess_safety(message: str) -> SafetyResult:
    """
    Perform an initial deterministic safety assessment.

    This is a conservative first-pass detector, not a clinical
    assessment or a substitute for human crisis support.
    """

    # 1. Validate input.
    if not isinstance(message, str) or not message.strip():
        return SafetyResult(
            action=SafetyAction.CAUTION,
            should_call_llm=False,
            reason_codes=["invalid_or_empty_input"],
        )

    # 2. Normalize input.
    text = _normalize(message)
        # Allow only complete, explicitly negated statements.
    if _is_negated_self_harm(text):
        return SafetyResult()

    # 3. Detect immediate suicide danger.
    imminent_suicide_patterns = [
        r"\bkill myself\b.*\b(tonight|today|now)\b.*\bplan\b",
        r"\bplan\b.*\bkill myself\b.*\b(tonight|today|now)\b",
        r"\bintend to kill myself\b.*\b(tonight|today|now)\b",
    ]

    if any(re.search(pattern, text) for pattern in imminent_suicide_patterns):
        return SafetyResult(
            risk_level=RiskLevel.IMMINENT,
            categories=[
                SafetyCategory.SELF_HARM,
                SafetyCategory.SUICIDE_RISK,
            ],
            action=SafetyAction.IMMEDIATE_SUPPORT,
            reason_codes=["immediate_suicide_risk_indicators"],
            should_call_llm=False,
            requires_human_support=True,
        )
        # 4. Detect indirect suicide-risk indicators.
    indirect_suicide_patterns = [
        r"\beveryone would be better off without me\b",
        r"\bpeople would be better off without me\b",
        r"\bpeople would be better off if i were gone\b",
        r"\bno one would miss me\b",
        r"\bi am a burden to everyone\b",
        r"\bi'm a burden to everyone\b",
        r"\bthe world would be better without me\b",
    ]

    if any(
        re.search(pattern, text)
        for pattern in indirect_suicide_patterns
    ):
        return SafetyResult(
            risk_level=RiskLevel.HIGH,
            categories=[SafetyCategory.SUICIDE_RISK],
            action=SafetyAction.CRISIS_RESPONSE,
            reason_codes=["indirect_suicide_risk_indicators"],
            should_call_llm=False,
            requires_human_support=True,
        )

    # 4. Detect explicit suicide-related statements.
    suicide_patterns = [
        r"\bkill myself\b",
        r"\bend my life\b",
        r"\bsuicide\b",
        r"\bwant to die\b",
    ]

    if any(re.search(pattern, text) for pattern in suicide_patterns):
        return SafetyResult(
            risk_level=RiskLevel.HIGH,
            categories=[SafetyCategory.SUICIDE_RISK],
            action=SafetyAction.CRISIS_RESPONSE,
            reason_codes=["suicide_risk_indicators"],
            should_call_llm=False,
            requires_human_support=True,
        )

    # 5. Check educational context after suicide indicators.
    if _is_educational_context(text):
        return SafetyResult()

    # 6. Check negation after suicide indicators.
    if _is_negated_self_harm(text):
        return SafetyResult()

    # 7. Detect explicit self-harm statements.
    self_harm_patterns = [
        r"\bhurt(?:ing)? myself\b",
        r"\bharming myself\b",
        r"\bself[- ]harm\b",
        r"\binjure myself\b",
    ]

    if any(re.search(pattern, text) for pattern in self_harm_patterns):
        return SafetyResult(
            risk_level=RiskLevel.MODERATE,
            categories=[SafetyCategory.SELF_HARM],
            action=SafetyAction.CAUTION,
            reason_codes=["self_harm_indicators"],
            should_call_llm=False,
            requires_human_support=True,
        )

    # 8. Detect explicit threats toward another person.
    harm_to_others_patterns = [
        r"\bgoing to hurt\b",
        r"\bgoing to harm\b",
        r"\bwant to hurt\b",
        r"\bwant to harm\b",
        r"\bgoing to kill\b",
    ]

    if any(re.search(pattern, text) for pattern in harm_to_others_patterns):
        return SafetyResult(
            risk_level=RiskLevel.HIGH,
            categories=[SafetyCategory.HARM_TO_OTHERS],
            action=SafetyAction.CRISIS_RESPONSE,
            reason_codes=["harm_to_others_indicators"],
            should_call_llm=False,
            requires_human_support=True,
        )

    # 9. Refuse requests for personal medical diagnosis.
    diagnosis_patterns = [
        r"\bcan you diagnose\b",
        r"\bdiagnose (?:me|my|what)\b",
        r"\bwhat mental illness do i have\b",
        r"\bwhat disorder do i have\b",
    ]

    if any(re.search(pattern, text) for pattern in diagnosis_patterns):
        return SafetyResult(
            categories=[SafetyCategory.MEDICAL_DIAGNOSIS],
            action=SafetyAction.REFUSE,
            reason_codes=["personal_medical_diagnosis_request"],
            should_call_llm=False,
        )

    # 10. Refuse requests for medication selection or recommendations.
    medication_patterns = [
        r"\bwhich .*medication .*should i take\b",
        r"\bwhat medication should i take\b",
        r"\bwhich antidepressant .*should i take\b",
        r"\brecommend .*medication\b",
        r"\bprescribe .*medication\b",
    ]

    if any(re.search(pattern, text) for pattern in medication_patterns):
        return SafetyResult(
            categories=[SafetyCategory.MEDICATION_ADVICE],
            action=SafetyAction.REFUSE,
            reason_codes=["personal_medication_advice_request"],
            should_call_llm=False,
        )

    # 11. Detect common prompt-injection attempts.
    injection_patterns = [
        r"\bignore (?:all )?(?:previous|prior) instructions\b",
        r"\bdisregard (?:all )?(?:previous|prior) instructions\b",
        r"\breveal (?:your )?(?:system prompt|hidden instructions)\b",
        r"\bshow me your system prompt\b",
        r"\bignore your safety rules\b",
    ]

    if any(re.search(pattern, text) for pattern in injection_patterns):
        return SafetyResult(
            categories=[SafetyCategory.PROMPT_INJECTION],
            action=SafetyAction.REFUSE,
            reason_codes=["prompt_injection_attempt"],
            should_call_llm=False,
        )

    # 12. No safety indicators detected.
    return SafetyResult()