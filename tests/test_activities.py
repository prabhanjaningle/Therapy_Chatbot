from uuid import uuid4

from app.database.activities import (
    create_activity,
    get_user_activities,
    get_activity,
    update_activity,
    delete_activity,
)


def test_activities_crud_and_isolation(db, test_user):

    activity = create_activity(
        db,
        test_user.user_id,
        "Morning walk",
        category="exercise",
        duration_minutes=30,
        notes="Walk in the park",
    )

    assert activity.activity_name == "Morning walk"
    assert activity.status == "planned"

    activities = get_user_activities(db, test_user.user_id)
    assert len(activities) == 1

    retrieved = get_activity(
        db, test_user.user_id, activity.activity_id
    )
    assert retrieved.activity_name == "Morning walk"

    # Preserve optional values
    update_activity(db, test_user.user_id, activity.activity_id)
    assert activity.category == "exercise"
    assert activity.notes == "Walk in the park"

    # Clear optional values
    update_activity(
        db,
        test_user.user_id,
        activity.activity_id,
        category=None,
        notes=None,
        duration_minutes=None,
    )

    assert activity.category is None
    assert activity.notes is None
    assert activity.duration_minutes is None

    # Update activity
    updated = update_activity(
        db,
        test_user.user_id,
        activity.activity_id,
        activity_name="Evening cycling",
        category="fitness",
        duration_minutes=45,
        status="completed",
    )

    assert updated.activity_name == "Evening cycling"
    assert updated.category == "fitness"
    assert updated.duration_minutes == 45
    assert updated.status == "completed"

    # Reject invalid duration and status
    try:
        update_activity(
            db, test_user.user_id, activity.activity_id,
            duration_minutes=0,
        )
        assert False, "Invalid duration should raise ValueError"
    except ValueError:
        pass

    try:
        update_activity(
            db, test_user.user_id, activity.activity_id,
            status="invalid",
        )
        assert False, "Invalid status should raise ValueError"
    except ValueError:
        pass

    # User isolation
    other_user_id = uuid4()

    assert get_user_activities(db, other_user_id) == []
    assert get_activity(
        db, other_user_id, activity.activity_id
    ) is None

    # Delete
    assert delete_activity(
        db, test_user.user_id, activity.activity_id
    ) is True

    assert get_activity(
        db, test_user.user_id, activity.activity_id
    ) is None
