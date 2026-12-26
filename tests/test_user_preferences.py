from app.database.user_preferences import (
    create_preference,
    get_user_preferences,
    get_preference,
    update_preference,
    delete_preference,
)


def test_preferences_crud_and_isolation(db, test_user):

    preference = create_preference(
        db,
        test_user.user_id,
        "communication_style",
        "simple explanations",
    )

    assert preference.preference_value == "simple explanations"

    preferences = get_user_preferences(db, test_user.user_id)
    assert len(preferences) == 1

    retrieved = get_preference(
        db,
        test_user.user_id,
        preference.preference_id,
    )
    assert retrieved.preference_type == "communication_style"

    updated = update_preference(
        db,
        test_user.user_id,
        preference.preference_id,
        preference_value="step-by-step explanations",
    )
    assert updated.preference_value == "step-by-step explanations"

    from uuid import uuid4
    other_user_id = uuid4()

    assert get_user_preferences(db, other_user_id) == []
    assert get_preference(
        db,
        other_user_id,
        preference.preference_id,
    ) is None

    assert delete_preference(
        db,
        test_user.user_id,
        preference.preference_id,
    ) is True

    assert get_preference(
        db,
        test_user.user_id,
        preference.preference_id,
    ) is None
