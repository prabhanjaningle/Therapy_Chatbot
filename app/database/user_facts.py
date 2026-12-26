from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import UserFact


def create_user_fact(
    db: Session,
    user_id: UUID,
    fact_key: str,
    fact_value: str,
    source: str = "user_stated",
) -> UserFact:

    fact = UserFact(
        user_id=user_id,
        fact_key=fact_key,
        fact_value=fact_value,
        source=source,
    )

    db.add(fact)
    db.commit()
    db.refresh(fact)

    return fact


def get_user_facts(
    db: Session,
    user_id: UUID,
) -> list[UserFact]:

    statement = select(UserFact).where(
        UserFact.user_id == user_id
    )

    return list(db.scalars(statement).all())


def get_user_fact(
    db: Session,
    user_id: UUID,
    fact_id: UUID,
) -> UserFact | None:

    statement = select(UserFact).where(
        UserFact.fact_id == fact_id,
        UserFact.user_id == user_id,
    )

    return db.scalar(statement)


def update_user_fact(
    db: Session,
    user_id: UUID,
    fact_id: UUID,
    fact_value: str,
) -> UserFact | None:

    fact = get_user_fact(db, user_id, fact_id)

    if fact is None:
        return None

    fact.fact_value = fact_value

    db.commit()
    db.refresh(fact)

    return fact


def delete_user_fact(
    db: Session,
    user_id: UUID,
    fact_id: UUID,
) -> bool:

    fact = get_user_fact(db, user_id, fact_id)

    if fact is None:
        return False

    db.delete(fact)
    db.commit()

    return True