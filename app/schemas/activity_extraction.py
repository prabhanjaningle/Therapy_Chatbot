from pydantic import BaseModel, ConfigDict, Field


class ActivityExtraction(BaseModel):
    """
    Structured activity information extracted
    from an explicit user commitment.
    """

    model_config = ConfigDict(extra="forbid")

    explicit_commitment: bool

    activity_name: str | None = Field(
        default=None,
        max_length=200,
    )

    category: str | None = Field(
        default=None,
        max_length=100,
    )

    duration_minutes: int | None = Field(
        default=None,
        gt=0,
    )

    date_expression: str | None = None

    notes: str | None = None
