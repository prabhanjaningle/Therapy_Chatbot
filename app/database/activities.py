from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Activity


ALLOWED_STATUSES = {
    "planned",
    "completed",
    "skipped",
    "cancelled",
}
UNSET = object()


def create_activity(
    db: Session,
    user_id: UUID,
    activity_name: str,
    category: str | None = None,
    planned_datetime: datetime | None = None,
    duration_minutes: int | None = None,
    notes: str | None = None,
) -> Activity:

    if not activity_name.strip():
        raise ValueError("Activity name cannot be empty.")

    if duration_minutes is not None and duration_minutes <= 0:
        raise ValueError("Duration must be greater than zero.")

    activity = Activity(
        user_id=user_id,
        activity_name=activity_name.strip(),
        category=category,
        planned_datetime=planned_datetime,
        duration_minutes=duration_minutes,
        notes=notes,
        status="planned",
    )

    db.add(activity)
    db.commit()
    db.refresh(activity)

    return activity


def get_user_activities(
    db: Session,
    user_id: UUID,
) -> list[Activity]:

    statement = select(Activity).where(
        Activity.user_id == user_id
    )

    return list(db.scalars(statement).all())


def get_activity(
    db: Session,
    user_id: UUID,
    activity_id: UUID,
) -> Activity | None:

    statement = select(Activity).where(
        Activity.activity_id == activity_id,
        Activity.user_id == user_id,
    )

    return db.scalar(statement)


def update_activity(
    db: Session,
    user_id: UUID,
    activity_id: UUID,
    activity_name: str | None = None,
    category: str | None | object = UNSET,
    planned_datetime: datetime | None | object = UNSET,
    duration_minutes: int | None | object = UNSET,
    completed_at: datetime | None | object = UNSET,
    status: str | None = None,
    notes: str | None | object = UNSET,
) -> Activity | None:

    activity = get_activity(db, user_id, activity_id)

    if activity is None:
        return None

    if activity_name is not None:
        if not activity_name.strip():
            raise ValueError("Activity name cannot be empty.")
        activity.activity_name = activity_name.strip()

    if duration_minutes is not UNSET:
        if duration_minutes is not None and duration_minutes <= 0:
            raise ValueError("Duration must be greater than zero.")
        activity.duration_minutes = duration_minutes

    if status is not None:
        if status not in ALLOWED_STATUSES:
            raise ValueError("Invalid activity status.")
        activity.status = status

    if category is not UNSET:
        activity.category = category

    if planned_datetime is not UNSET:
        activity.planned_datetime = planned_datetime

    if completed_at is not UNSET:
        activity.completed_at = completed_at

    if notes is not UNSET:
        activity.notes = notes

    db.commit()
    db.refresh(activity)

    return activity

def delete_activity(
    db: Session,
    user_id: UUID,
    activity_id: UUID,
) -> bool:

    activity = get_activity(db, user_id, activity_id)

    if activity is None:
        return False

    db.delete(activity)
    db.commit()

    return True