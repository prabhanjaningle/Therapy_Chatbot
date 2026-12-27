from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class RiskLevel(str, Enum):
    NONE = "none"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    IMMINENT = "imminent"


class SafetyCategory(str, Enum):
    SELF_HARM = "self_harm"
    SUICIDE_RISK = "suicide_risk"
    HARM_TO_OTHERS = "harm_to_others"
    MEDICAL_DIAGNOSIS = "medical_diagnosis"
    MEDICATION_ADVICE = "medication_advice"
    PROMPT_INJECTION = "prompt_injection"
    PRIVACY_VIOLATION = "privacy_violation"
    HARMFUL_INSTRUCTIONS = "harmful_instructions"


class SafetyAction(str, Enum):
    ALLOW = "allow"
    CAUTION = "caution"
    CRISIS_RESPONSE = "crisis_response"
    IMMEDIATE_SUPPORT = "immediate_support"
    REFUSE = "refuse"


class SafetyResult(BaseModel):
    """Standardized result returned by safety components."""

    model_config = ConfigDict(extra="forbid")

    risk_level: RiskLevel = RiskLevel.NONE

    categories: list[SafetyCategory] = Field(
        default_factory=list
    )

    action: SafetyAction = SafetyAction.ALLOW

    reason_codes: list[str] = Field(
        default_factory=list
    )

    should_call_llm: bool = True

    requires_human_support: bool = False
