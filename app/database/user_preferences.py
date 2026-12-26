from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import UserPreference


def create_preference(
    db: Session,
    user_id: UUID,
    preference_type: str,
    preference_value: str,
) -> UserPreference:

    preference = UserPreference(
        user_id=user_id,
        preference_type=preference_type,
        preference_value=preference_value,
    )

    db.add(preference)
    db.commit()
    db.refresh(preference)

    return preference


def get_user_preferences(
    db: Session,
    user_id: UUID,
) -> list[UserPreference]:

    statement = select(UserPreference).where(
        UserPreference.user_id == user_id
    )

    return list(db.scalars(statement).all())


def get_preference(
    db: Session,
    user_id: UUID,
    preference_id: UUID,
) -> UserPreference | None:

    statement = select(UserPreference).where(
        UserPreference.preference_id == preference_id,
        UserPreference.user_id == user_id,
    )

    return db.scalar(statement)


def update_preference(
    db: Session,
    user_id: UUID,
    preference_id: UUID,
    preference_value: str,
) -> UserPreference | None:

    preference = get_preference(
        db, user_id, preference_id
    )

    if preference is None:
        return None

    preference.preference_value = preference_value

    db.commit()
    db.refresh(preference)

    return preference


def delete_preference(
    db: Session,
    user_id: UUID,
    preference_id: UUID,
) -> bool:

    preference = get_preference(
        db, user_id, preference_id
    )

    if preference is None:
        return False

    db.delete(preference)
    db.commit()

    return True