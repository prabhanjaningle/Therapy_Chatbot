from uuid import uuid4

from app.database.user_goals import (
    create_goal,
    get_user_goals,
    get_goal,
    update_goal,
    delete_goal,
)


def test_user_goals_crud_and_isolation(db, test_user):

    goal = create_goal(
        db,
        test_user.user_id,
        "Build a consistent daily routine",
        category="personal",
    )

    assert goal.status == "active"

    goals = get_user_goals(db, test_user.user_id)
    assert len(goals) == 1

    retrieved = get_goal(db, test_user.user_id, goal.goal_id)
    assert retrieved.goal_description == "Build a consistent daily routine"

    # Preserve optional category
    update_goal(db, test_user.user_id, goal.goal_id)
    assert goal.category == "personal"

    # Clear optional category
    update_goal(db, test_user.user_id, goal.goal_id, category=None)
    assert goal.category is None

    # Update goal
    updated = update_goal(
        db,
        test_user.user_id,
        goal.goal_id,
        goal_description="Maintain a healthy routine",
        category="health",
        status="completed",
    )

    assert updated.goal_description == "Maintain a healthy routine"
    assert updated.category == "health"
    assert updated.status == "completed"

    # Reject invalid status
    try:
        update_goal(db, test_user.user_id, goal.goal_id, status="invalid")
        assert False, "Invalid status should raise ValueError"
    except ValueError:
        pass

    # User isolation
    other_user_id = uuid4()

    assert get_user_goals(db, other_user_id) == []
    assert get_goal(db, other_user_id, goal.goal_id) is None

    # Delete
    assert delete_goal(db, test_user.user_id, goal.goal_id) is True
    assert get_goal(db, test_user.user_id, goal.goal_id) is None
