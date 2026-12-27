import pytest
from pydantic import ValidationError

from app.schemas.user_memory import (
    UserFactCreate,
    UserFactUpdate,
    PreferenceCreate,
    PreferenceUpdate,
    GoalCreate,
    GoalUpdate,
    ActivityCreate,
    ActivityUpdate,
    MoodEntryCreate,
    MoodEntryUpdate,
)


def test_user_fact_schemas():
    fact = UserFactCreate(
        fact_key="preferred_activity",
        fact_value="Walking",
    )
    assert fact.fact_value == "Walking"

    with pytest.raises(ValidationError):
        UserFactCreate(fact_key="test", fact_value="   ")

    update = UserFactUpdate(fact_value="Cycling")
    assert update.fact_value == "Cycling"


def test_preference_schemas():
    preference = PreferenceCreate(
        preference_type="communication_style",
        preference_value="Simple explanations",
    )
    assert preference.preference_value == "Simple explanations"

    with pytest.raises(ValidationError):
        PreferenceCreate(
            preference_type="",
            preference_value="Simple",
        )

    assert PreferenceUpdate(
        preference_value="Step-by-step"
    ).preference_value == "Step-by-step"


def test_goal_schemas():
    goal = GoalCreate(goal_description="Build a daily routine")
    assert goal.goal_description == "Build a daily routine"

    with pytest.raises(ValidationError):
        GoalUpdate(status="invalid")

    with pytest.raises(ValidationError):
        GoalCreate(goal_description="   ")

    update = GoalUpdate(category=None)
    assert "category" in update.model_fields_set


def test_activity_schemas():
    activity = ActivityCreate(
        activity_name="Walking",
        duration_minutes=30,
    )
    assert activity.duration_minutes == 30

    with pytest.raises(ValidationError):
        ActivityCreate(
            activity_name="Walking",
            duration_minutes=0,
        )

    with pytest.raises(ValidationError):
        ActivityUpdate(status="unknown")

    update = ActivityUpdate(category=None)
    assert "category" in update.model_fields_set


def test_mood_entry_schemas():
    mood = MoodEntryCreate(mood_rating=7)
    assert mood.mood_rating == 7

    for rating in (0, 11):
        with pytest.raises(ValidationError):
            MoodEntryCreate(mood_rating=rating)

    with pytest.raises(ValidationError):
        MoodEntryUpdate(recorded_at=None)

    update = MoodEntryUpdate(context=None)
    assert "context" in update.model_fields_set

def test_update_schemas_reject_null_required_fields():
    # Goal required fields
    with pytest.raises(ValidationError):
        GoalUpdate(goal_description=None)

    with pytest.raises(ValidationError):
        GoalUpdate(status=None)

    # Activity required fields
    with pytest.raises(ValidationError):
        ActivityUpdate(activity_name=None)

    with pytest.raises(ValidationError):
        ActivityUpdate(status=None)

    # Mood required fields
    with pytest.raises(ValidationError):
        MoodEntryUpdate(mood_rating=None)

    with pytest.raises(ValidationError):
        MoodEntryUpdate(recorded_at=None)


def test_update_schemas_allow_clearing_optional_fields():
    goal = GoalUpdate(category=None)
    assert "category" in goal.model_fields_set

    activity = ActivityUpdate(
        category=None,
        planned_datetime=None,
        duration_minutes=None,
        completed_at=None,
        notes=None,
    )
    assert "notes" in activity.model_fields_set

    mood = MoodEntryUpdate(
        context=None,
        activity_id=None,
    )
    assert "context" in mood.model_fields_set
    assert "activity_id" in mood.model_fields_set