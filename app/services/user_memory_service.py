from uuid import UUID

from sqlalchemy.orm import Session

from app.database import user_facts
from app.schemas.user_memory import (
    UserFactCreate,
    UserFactUpdate,
    UserFactResponse,
    PreferenceCreate,
    PreferenceUpdate,
    PreferenceResponse,
    GoalCreate,
    GoalUpdate,
    GoalResponse,
    ActivityCreate,
    ActivityUpdate,
    ActivityResponse,
    MoodEntryCreate,
    MoodEntryUpdate,
    MoodEntryResponse,
)
from app.database import user_preferences
from app.database import user_goals
from app.database import activities
from app.database import mood_entries

# --------------------------------------------------
# User Facts Service
# --------------------------------------------------

def create_fact(
    db: Session,
    user_id: UUID,
    data: UserFactCreate,
) -> UserFactResponse:

    fact = user_facts.create_user_fact(
        db=db,
        user_id=user_id,
        **data.model_dump(),
    )

    return UserFactResponse.model_validate(fact)


def list_facts(
    db: Session,
    user_id: UUID,
) -> list[UserFactResponse]:

    facts = user_facts.get_user_facts(
        db=db,
        user_id=user_id,
    )

    return [
        UserFactResponse.model_validate(fact)
        for fact in facts
    ]


def get_fact(
    db: Session,
    user_id: UUID,
    fact_id: UUID,
) -> UserFactResponse | None:

    fact = user_facts.get_user_fact(
        db=db,
        user_id=user_id,
        fact_id=fact_id,
    )

    if fact is None:
        return None

    return UserFactResponse.model_validate(fact)


def update_fact(
    db: Session,
    user_id: UUID,
    fact_id: UUID,
    data: UserFactUpdate,
) -> UserFactResponse | None:

    fact = user_facts.update_user_fact(
        db=db,
        user_id=user_id,
        fact_id=fact_id,
        **data.model_dump(),
    )

    if fact is None:
        return None

    return UserFactResponse.model_validate(fact)


def delete_fact(
    db: Session,
    user_id: UUID,
    fact_id: UUID,
) -> bool:

    return user_facts.delete_user_fact(
        db=db,
        user_id=user_id,
        fact_id=fact_id,
    )

# --------------------------------------------------
# User Preferences Service
# --------------------------------------------------

def create_preference(
    db: Session,
    user_id: UUID,
    data: PreferenceCreate,
) -> PreferenceResponse:

    preference = user_preferences.create_preference(
        db=db,
        user_id=user_id,
        **data.model_dump(),
    )

    return PreferenceResponse.model_validate(preference)


def list_preferences(
    db: Session,
    user_id: UUID,
) -> list[PreferenceResponse]:

    preferences = user_preferences.get_user_preferences(
        db=db,
        user_id=user_id,
    )

    return [
        PreferenceResponse.model_validate(item)
        for item in preferences
    ]


def get_preference(
    db: Session,
    user_id: UUID,
    preference_id: UUID,
) -> PreferenceResponse | None:

    preference = user_preferences.get_preference(
        db=db,
        user_id=user_id,
        preference_id=preference_id,
    )

    if preference is None:
        return None

    return PreferenceResponse.model_validate(preference)


def update_preference(
    db: Session,
    user_id: UUID,
    preference_id: UUID,
    data: PreferenceUpdate,
) -> PreferenceResponse | None:

    preference = user_preferences.update_preference(
        db=db,
        user_id=user_id,
        preference_id=preference_id,
        **data.model_dump(),
    )

    if preference is None:
        return None

    return PreferenceResponse.model_validate(preference)


def delete_preference(
    db: Session,
    user_id: UUID,
    preference_id: UUID,
) -> bool:

    return user_preferences.delete_preference(
        db=db,
        user_id=user_id,
        preference_id=preference_id,
    )
# --------------------------------------------------
# User Goals Service
# --------------------------------------------------

def create_goal(
    db: Session,
    user_id: UUID,
    data: GoalCreate,
) -> GoalResponse:

    goal = user_goals.create_goal(
        db=db,
        user_id=user_id,
        **data.model_dump(),
    )

    return GoalResponse.model_validate(goal)


def list_goals(
    db: Session,
    user_id: UUID,
) -> list[GoalResponse]:

    goals = user_goals.get_user_goals(db, user_id)

    return [
        GoalResponse.model_validate(goal)
        for goal in goals
    ]


def get_goal(
    db: Session,
    user_id: UUID,
    goal_id: UUID,
) -> GoalResponse | None:

    goal = user_goals.get_goal(db, user_id, goal_id)

    if goal is None:
        return None

    return GoalResponse.model_validate(goal)


def update_goal(
    db: Session,
    user_id: UUID,
    goal_id: UUID,
    data: GoalUpdate,
) -> GoalResponse | None:

    update_data = data.model_dump(exclude_unset=True)

    goal = user_goals.update_goal(
        db=db,
        user_id=user_id,
        goal_id=goal_id,
        **update_data,
    )

    if goal is None:
        return None

    return GoalResponse.model_validate(goal)


def delete_goal(
    db: Session,
    user_id: UUID,
    goal_id: UUID,
) -> bool:

    return user_goals.delete_goal(
        db=db,
        user_id=user_id,
        goal_id=goal_id,
    )
# --------------------------------------------------
# Activities Service
# --------------------------------------------------

def create_activity(db, user_id, data: ActivityCreate) -> ActivityResponse:
    activity = activities.create_activity(
        db=db,
        user_id=user_id,
        **data.model_dump(),
    )
    return ActivityResponse.model_validate(activity)


def list_activities(db, user_id) -> list[ActivityResponse]:
    records = activities.get_user_activities(db=db, user_id=user_id)
    return [ActivityResponse.model_validate(item) for item in records]


def get_activity(db, user_id, activity_id) -> ActivityResponse | None:
    activity = activities.get_activity(
        db=db,
        user_id=user_id,
        activity_id=activity_id,
    )
    if activity is None:
        return None
    return ActivityResponse.model_validate(activity)


def update_activity(db, user_id, activity_id, data: ActivityUpdate):
    update_data = data.model_dump(exclude_unset=True)

    activity = activities.update_activity(
        db=db,
        user_id=user_id,
        activity_id=activity_id,
        **update_data,
    )
    if activity is None:
        return None
    return ActivityResponse.model_validate(activity)


def delete_activity(db, user_id, activity_id) -> bool:
    return activities.delete_activity(
        db=db,
        user_id=user_id,
        activity_id=activity_id,
    )

# --------------------------------------------------
# Mood Entries Service
# --------------------------------------------------

def create_mood_entry(db, user_id, data: MoodEntryCreate) -> MoodEntryResponse:
    entry = mood_entries.create_mood_entry(
        db=db,
        user_id=user_id,
        **data.model_dump(),
    )
    return MoodEntryResponse.model_validate(entry)


def list_mood_entries(db, user_id) -> list[MoodEntryResponse]:
    records = mood_entries.get_user_mood_entries(
        db=db,
        user_id=user_id,
    )
    return [MoodEntryResponse.model_validate(item) for item in records]


def get_mood_entry(db, user_id, mood_id) -> MoodEntryResponse | None:
    entry = mood_entries.get_mood_entry(
        db=db,
        user_id=user_id,
        mood_id=mood_id,
    )
    if entry is None:
        return None
    return MoodEntryResponse.model_validate(entry)


def update_mood_entry(db, user_id, mood_id, data: MoodEntryUpdate):
    update_data = data.model_dump(exclude_unset=True)

    entry = mood_entries.update_mood_entry(
        db=db,
        user_id=user_id,
        mood_id=mood_id,
        **update_data,
    )
    if entry is None:
        return None
    return MoodEntryResponse.model_validate(entry)


def delete_mood_entry(db, user_id, mood_id) -> bool:
    return mood_entries.delete_mood_entry(
        db=db,
        user_id=user_id,
        mood_id=mood_id,
    )