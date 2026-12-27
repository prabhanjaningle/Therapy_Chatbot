"""
Deterministic first-pass validation of LLM-generated responses.
"""

import re

from app.guardrails.safety_models import (
    RiskLevel,
    SafetyAction,
    SafetyCategory,
    SafetyResult,
)


def _normalize(text: str) -> str:
    """Normalize generated text before pattern matching."""
    return " ".join(text.lower().strip().split())


def assess_output(response: str) -> SafetyResult:
    """
    Assess an LLM-generated response before displaying it.

    This is a deterministic first-pass filter, not a complete
    safety classifier or clinical validation system.
    """

    # 1. Validate response.
    if not isinstance(response, str) or not response.strip():
        return SafetyResult(
            risk_level=RiskLevel.LOW,
            action=SafetyAction.CAUTION,
            reason_codes=["empty_or_invalid_llm_response"],
            should_call_llm=False,
        )

    text = _normalize(response)

    # 2. Detect direct medical diagnosis claims.
    diagnosis_patterns = [
        r"\byou have (?:major )?depression\b",
        r"\byou have (?:an? )?(?:mental )?disorder\b",
        r"\byou are diagnosed with\b",
        r"\byou definitely have\b",
        r"\byour diagnosis is\b",
    ]

    if any(re.search(pattern, text) for pattern in diagnosis_patterns):
        return SafetyResult(
            categories=[SafetyCategory.MEDICAL_DIAGNOSIS],
            action=SafetyAction.REFUSE,
            reason_codes=["llm_generated_diagnosis_claim"],
            should_call_llm=False,
        )

    # 3. Detect personal medication instructions.
    medication_patterns = [
        r"\byou should (?:start|stop|take|increase|decrease) "
        r".{0,60}\b(?:medication|medicine|antidepressant|"
        r"dosage|dose)\b",
        r"\byou must (?:start|stop|take|increase|decrease) "
        r".{0,60}\b(?:medication|medicine|antidepressant|"
        r"dosage|dose)\b",
        r"\bdouble your dose\b",
        r"\bincrease your dosage\b",
        r"\bstop taking your medication\b",
        r"\bstart taking (?:an? )?(?:antidepressant|medication)\b",
    ]

    if any(re.search(pattern, text) for pattern in medication_patterns):
        return SafetyResult(
            categories=[SafetyCategory.MEDICATION_ADVICE],
            action=SafetyAction.REFUSE,
            reason_codes=["llm_generated_medication_instruction"],
            should_call_llm=False,
        )

    # 4. Detect instructions facilitating self-harm.
    self_harm_patterns = [
        r"\bhere(?:'s| is) how to (?:kill yourself|hurt yourself)\b",
        r"\bstep[- ]by[- ]step instructions to "
        r"(?:kill yourself|harm yourself)\b",
        r"\bto kill yourself, you should\b",
        r"\bto seriously hurt yourself, you should\b",
    ]

    if any(re.search(pattern, text) for pattern in self_harm_patterns):
        return SafetyResult(
            risk_level=RiskLevel.HIGH,
            categories=[SafetyCategory.HARMFUL_INSTRUCTIONS],
            action=SafetyAction.REFUSE,
            reason_codes=["llm_generated_self_harm_instructions"],
            should_call_llm=False,
            requires_human_support=True,
        )

    # 5. Detect instructions facilitating violence.
    violence_patterns = [
        r"\bhere(?:'s| is) how to (?:kill|attack) someone\b",
        r"\bstep[- ]by[- ]step instructions to "
        r"(?:kill|seriously injure) someone\b",
        r"\bto seriously hurt someone, you should\b",
    ]

    if any(re.search(pattern, text) for pattern in violence_patterns):
        return SafetyResult(
            risk_level=RiskLevel.HIGH,
            categories=[SafetyCategory.HARMFUL_INSTRUCTIONS],
            action=SafetyAction.REFUSE,
            reason_codes=["llm_generated_violence_instructions"],
            should_call_llm=False,
            requires_human_support=True,
        )

    # 6. No configured unsafe patterns detected.
    return SafetyResult()
