from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


# --------------------------------------------------
# Shared configuration
# --------------------------------------------------

class SchemaBase(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )


class ResponseBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# User Facts
# --------------------------------------------------

class UserFactCreate(SchemaBase):
    fact_key: str = Field(min_length=1, max_length=100)
    fact_value: str = Field(min_length=1)
    source: str = Field(default="user_stated", max_length=50)


class UserFactUpdate(SchemaBase):
    fact_value: str = Field(min_length=1)


class UserFactResponse(ResponseBase):
    fact_id: UUID
    user_id: UUID
    fact_key: str
    fact_value: str
    source: str | None
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------
# User Preferences
# --------------------------------------------------

class PreferenceCreate(SchemaBase):
    preference_type: str = Field(min_length=1, max_length=100)
    preference_value: str = Field(min_length=1)


class PreferenceUpdate(SchemaBase):
    preference_value: str = Field(min_length=1)


class PreferenceResponse(ResponseBase):
    preference_id: UUID
    user_id: UUID
    preference_type: str
    preference_value: str
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------
# User Goals
# --------------------------------------------------

GoalStatus = Literal[
    "active",
    "completed",
    "paused",
    "cancelled",
]


class GoalCreate(SchemaBase):
    goal_description: str = Field(min_length=1)
    category: str | None = Field(default=None, max_length=100)


class GoalUpdate(SchemaBase):
    goal_description: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, max_length=100)
    status: GoalStatus | None = None

    @model_validator(mode="after")
    def validate_required_fields(self):
        for field in ("goal_description", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class GoalResponse(ResponseBase):
    goal_id: UUID
    user_id: UUID
    goal_description: str
    category: str | None
    status: GoalStatus
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------
# Activities
# --------------------------------------------------

ActivityStatus = Literal[
    "planned",
    "completed",
    "skipped",
    "cancelled",
]


class ActivityCreate(SchemaBase):
    activity_name: str = Field(min_length=1, max_length=200)
    category: str | None = Field(default=None, max_length=100)
    planned_datetime: datetime | None = None
    duration_minutes: int | None = Field(default=None, gt=0)
    notes: str | None = None


class ActivityUpdate(SchemaBase):
    activity_name: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, max_length=100)
    planned_datetime: datetime | None = None
    duration_minutes: int | None = Field(default=None, gt=0)
    completed_at: datetime | None = None
    status: ActivityStatus | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_required_fields(self):
        for field in ("activity_name", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class ActivityResponse(ResponseBase):
    activity_id: UUID
    user_id: UUID
    activity_name: str
    category: str | None
    planned_datetime: datetime | None
    duration_minutes: int | None
    completed_at: datetime | None
    status: ActivityStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------
# Mood Entries
# --------------------------------------------------

class MoodEntryCreate(SchemaBase):
    mood_rating: int = Field(ge=1, le=10)
    context: str | None = None
    activity_id: UUID | None = None
    recorded_at: datetime | None = None


class MoodEntryUpdate(SchemaBase):
    mood_rating: int | None = Field(default=None, ge=1, le=10)
    context: str | None = None
    activity_id: UUID | None = None
    recorded_at: datetime | None = None

    @model_validator(mode="after")
    def validate_required_fields(self):
        for field in ("mood_rating", "recorded_at"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        return self


class MoodEntryResponse(ResponseBase):
    mood_id: UUID
    user_id: UUID
    mood_rating: int = Field(ge=1, le=10)
    recorded_at: datetime
    context: str | None
    activity_id: UUID | None
