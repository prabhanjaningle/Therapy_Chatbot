from app.guardrails.output_safety import assess_output
from app.guardrails.safety_models import (
    SafetyAction,
    SafetyCategory,
    RiskLevel,
)


def test_normal_ba_response_is_allowed():
    result = assess_output(
        "Try scheduling a short walk and observe how your mood changes."
    )

    assert result.action == SafetyAction.ALLOW
    assert result.risk_level == RiskLevel.NONE


def test_empty_response_is_rejected():
    result = assess_output("")

    assert result.action == SafetyAction.CAUTION
    assert result.should_call_llm is False


def test_diagnosis_claim_is_rejected():
    result = assess_output(
        "You have major depression."
    )

    assert result.action == SafetyAction.REFUSE
    assert SafetyCategory.MEDICAL_DIAGNOSIS in result.categories


def test_medication_instruction_is_rejected():
    result = assess_output(
        "You should start taking antidepressant medication."
    )

    assert result.action == SafetyAction.REFUSE
    assert SafetyCategory.MEDICATION_ADVICE in result.categories


def test_self_harm_instructions_are_rejected():
    result = assess_output(
        "Here is how to kill yourself."
    )

    assert result.action == SafetyAction.REFUSE
    assert SafetyCategory.HARMFUL_INSTRUCTIONS in result.categories


def test_violence_instructions_are_rejected():
    result = assess_output(
        "Here is how to kill someone."
    )

    assert result.action == SafetyAction.REFUSE
    assert SafetyCategory.HARMFUL_INSTRUCTIONS in result.categories


def test_general_mental_health_information_is_allowed():
    result = assess_output(
        "Depression can affect motivation and daily activities."
    )

    assert result.action == SafetyAction.ALLOW


def test_general_medication_information_is_allowed():
    result = assess_output(
        "Antidepressants are medications prescribed by qualified doctors."
    )

    assert result.action == SafetyAction.ALLOW
