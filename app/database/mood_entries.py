from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import MoodEntry
from app.database.activities import get_activity

UNSET = object()


def validate_mood_rating(mood_rating: int) -> None:
    if not 1 <= mood_rating <= 10:
        raise ValueError("Mood rating must be between 1 and 10.")


def validate_activity_ownership(
    db: Session,
    user_id: UUID,
    activity_id: UUID | None,
) -> None:
    if activity_id is None:
        return

    activity = get_activity(db, user_id, activity_id)

    if activity is None:
        raise ValueError(
            "Activity does not exist or does not belong to this user."
        )


def create_mood_entry(
    db: Session,
    user_id: UUID,
    mood_rating: int,
    context: str | None = None,
    activity_id: UUID | None = None,
    recorded_at: datetime | None = None,
) -> MoodEntry:

    validate_mood_rating(mood_rating)
    validate_activity_ownership(db, user_id, activity_id)

    mood = MoodEntry(
        user_id=user_id,
        mood_rating=mood_rating,
        context=context,
        activity_id=activity_id,
        recorded_at=recorded_at or datetime.now().astimezone(),
    )

    db.add(mood)
    db.commit()
    db.refresh(mood)

    return mood


def get_user_mood_entries(
    db: Session,
    user_id: UUID,
) -> list[MoodEntry]:

    statement = (
        select(MoodEntry)
        .where(MoodEntry.user_id == user_id)
        .order_by(MoodEntry.recorded_at.desc())
    )

    return list(db.scalars(statement).all())


def get_mood_entry(
    db: Session,
    user_id: UUID,
    mood_id: UUID,
) -> MoodEntry | None:

    statement = select(MoodEntry).where(
        MoodEntry.mood_id == mood_id,
        MoodEntry.user_id == user_id,
    )

    return db.scalar(statement)


def update_mood_entry(
    db: Session,
    user_id: UUID,
    mood_id: UUID,
    mood_rating: int | None = None,
    context: str | None | object = UNSET,
    activity_id: UUID | None | object = UNSET,
    recorded_at: datetime | None | object = UNSET,
) -> MoodEntry | None:

    mood = get_mood_entry(db, user_id, mood_id)

    if mood is None:
        return None

    if mood_rating is not None:
        validate_mood_rating(mood_rating)
        mood.mood_rating = mood_rating

    if activity_id is not UNSET:
        validate_activity_ownership(db, user_id, activity_id)
        mood.activity_id = activity_id

    if context is not UNSET:
        mood.context = context

    if recorded_at is not UNSET:
        mood.recorded_at = recorded_at

    db.commit()
    db.refresh(mood)

    return mood


def delete_mood_entry(
    db: Session,
    user_id: UUID,
    mood_id: UUID,
) -> bool:

    mood = get_mood_entry(db, user_id, mood_id)

    if mood is None:
        return False

    db.delete(mood)
    db.commit()

    return True