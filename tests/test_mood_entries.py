from uuid import uuid4

import pytest

from app.database.activities import create_activity, delete_activity
from app.database.mood_entries import (
    create_mood_entry,
    get_user_mood_entries,
    get_mood_entry,
    update_mood_entry,
    delete_mood_entry,
)


def test_mood_entries_crud_and_isolation(db, test_user):

    activity = create_activity(
        db,
        test_user.user_id,
        "Morning walk",
    )

    mood = create_mood_entry(
        db,
        test_user.user_id,
        mood_rating=7,
        context="Felt relaxed",
        activity_id=activity.activity_id,
    )

    assert mood.mood_rating == 7

    entries = get_user_mood_entries(db, test_user.user_id)
    assert len(entries) == 1

    retrieved = get_mood_entry(
        db, test_user.user_id, mood.mood_id
    )
    assert retrieved.context == "Felt relaxed"

    # Preserve optional values
    update_mood_entry(db, test_user.user_id, mood.mood_id)
    assert mood.context == "Felt relaxed"
    assert mood.activity_id == activity.activity_id

    original_recorded_at = mood.recorded_at

    update_mood_entry(
        db,
        test_user.user_id,
        mood.mood_id,
        context=None,
        activity_id=None,
    )

    assert mood.context is None
    assert mood.activity_id is None
    assert mood.recorded_at == original_recorded_at

    print("OPTIONAL FIELD CLEARING: PASSED")
    print("REQUIRED TIMESTAMP PRESERVATION: PASSED")
        # Update mood
    updated = update_mood_entry(
        db,
        test_user.user_id,
        mood.mood_id,
        mood_rating=9,
        context="Enjoyed the day",
    )

    assert updated.mood_rating == 9
    assert updated.context == "Enjoyed the day"

    # Reject invalid ratings
    with pytest.raises(ValueError):
        update_mood_entry(
            db, test_user.user_id, mood.mood_id,
            mood_rating=11,
        )

    with pytest.raises(ValueError):
        create_mood_entry(
            db, test_user.user_id, mood_rating=0
        )

    # Reject another user's activity
    other_user_id = uuid4()

    with pytest.raises(ValueError):
        create_mood_entry(
            db,
            test_user.user_id,
            mood_rating=5,
            activity_id=uuid4(),
        )

    # User isolation
    assert get_user_mood_entries(db, other_user_id) == []
    assert get_mood_entry(
        db, other_user_id, mood.mood_id
    ) is None

    # Delete
    assert delete_mood_entry(
        db, test_user.user_id, mood.mood_id
    ) is True

    assert get_mood_entry(
        db, test_user.user_id, mood.mood_id
    ) is None

    assert delete_activity(
        db, test_user.user_id, activity.activity_id
    ) is True
