from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import UserGoal


ALLOWED_STATUSES = {"active", "completed", "paused", "cancelled"}
UNSET = object()


def create_goal(
    db: Session,
    user_id: UUID,
    goal_description: str,
    category: str | None = None,
) -> UserGoal:
    goal = UserGoal(
        user_id=user_id,
        goal_description=goal_description,
        category=category,
        status="active",
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


def get_user_goals(
    db: Session,
    user_id: UUID,
) -> list[UserGoal]:
    statement = select(UserGoal).where(
        UserGoal.user_id == user_id
    )
    return list(db.scalars(statement).all())


def get_goal(
    db: Session,
    user_id: UUID,
    goal_id: UUID,
) -> UserGoal | None:
    statement = select(UserGoal).where(
        UserGoal.goal_id == goal_id,
        UserGoal.user_id == user_id,
    )
    return db.scalar(statement)

def update_goal(
    db: Session,
    user_id: UUID,
    goal_id: UUID,
    goal_description: str | None = None,
    category: str | None | object = UNSET,
    status: str | None = None,
) -> UserGoal | None:

    goal = get_goal(db, user_id, goal_id)

    if goal is None:
        return None

    if status is not None and status not in ALLOWED_STATUSES:
        raise ValueError("Invalid goal status.")

    if goal_description is not None:
        if not goal_description.strip():
            raise ValueError("Goal description cannot be empty.")
        goal.goal_description = goal_description.strip()

    if category is not UNSET:
        goal.category = category

    if status is not None:
        goal.status = status

    db.commit()
    db.refresh(goal)

    return goal

def delete_goal(
    db: Session,
    user_id: UUID,
    goal_id: UUID,
) -> bool:
    goal = get_goal(db, user_id, goal_id)

    if goal is None:
        return False

    db.delete(goal)
    db.commit()
    return True