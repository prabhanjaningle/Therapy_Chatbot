from app.database.models import User
from app.schemas.user_memory import UserFactCreate, UserFactUpdate
from app.services import user_memory_service
from app.schemas.user_memory import PreferenceCreate, PreferenceUpdate
from app.schemas.user_memory import GoalCreate, GoalUpdate
from app.schemas.user_memory import (
    ActivityCreate,
    ActivityUpdate,
    MoodEntryCreate,
    MoodEntryUpdate,
)

def test_user_facts_service(db, test_user):

    user_id = test_user.user_id

    # CREATE
    created = user_memory_service.create_fact(
        db,
        user_id,
        UserFactCreate(
            fact_key="preferred_activity",
            fact_value="Walking",
        ),
    )

    assert created.fact_value == "Walking"
    assert created.user_id == user_id

    # LIST
    facts = user_memory_service.list_facts(db, user_id)
    assert len(facts) == 1

    # GET
    retrieved = user_memory_service.get_fact(
        db, user_id, created.fact_id
    )
    assert retrieved.fact_key == "preferred_activity"

    # UPDATE
    updated = user_memory_service.update_fact(
        db,
        user_id,
        created.fact_id,
        UserFactUpdate(fact_value="Cycling"),
    )
    assert updated.fact_value == "Cycling"

    # USER ISOLATION
    another_user = User()
    db.add(another_user)
    db.commit()
    db.refresh(another_user)

    inaccessible = user_memory_service.get_fact(
        db,
        another_user.user_id,
        created.fact_id,
    )
    assert inaccessible is None

    # DELETE
    deleted = user_memory_service.delete_fact(
        db, user_id, created.fact_id
    )
    assert deleted is True

    # VERIFY DELETE
    assert user_memory_service.get_fact(
        db, user_id, created.fact_id
    ) is None

    db.delete(another_user)
    db.commit()
def test_preferences_service(db, test_user):

    user_id = test_user.user_id

    # CREATE
    created = user_memory_service.create_preference(
        db,
        user_id,
        PreferenceCreate(
            preference_type="communication_style",
            preference_value="Simple explanations",
        ),
    )

    assert created.preference_value == "Simple explanations"
    assert created.user_id == user_id

    # LIST
    preferences = user_memory_service.list_preferences(db, user_id)
    assert len(preferences) == 1

    # GET
    retrieved = user_memory_service.get_preference(
        db, user_id, created.preference_id
    )
    assert retrieved.preference_type == "communication_style"

    # UPDATE
    updated = user_memory_service.update_preference(
        db,
        user_id,
        created.preference_id,
        PreferenceUpdate(preference_value="Step-by-step explanations"),
    )
    assert updated.preference_value == "Step-by-step explanations"

    # USER ISOLATION
    from app.database.models import User

    another_user = User()
    db.add(another_user)
    db.commit()
    db.refresh(another_user)

    inaccessible = user_memory_service.get_preference(
        db, another_user.user_id, created.preference_id
    )
    assert inaccessible is None

    # DELETE
    assert user_memory_service.delete_preference(
        db, user_id, created.preference_id
    ) is True

    assert user_memory_service.get_preference(
        db, user_id, created.preference_id
    ) is None

    db.delete(another_user)
    db.commit()
def test_goals_service(db, test_user):

    user_id = test_user.user_id

    # CREATE
    created = user_memory_service.create_goal(
        db,
        user_id,
        GoalCreate(
            goal_description="Build a consistent daily routine",
            category="Personal development",
        ),
    )

    assert created.goal_description == "Build a consistent daily routine"
    assert created.status == "active"

    # LIST
    goals = user_memory_service.list_goals(db, user_id)
    assert len(goals) == 1

    # GET
    retrieved = user_memory_service.get_goal(
        db, user_id, created.goal_id
    )
    assert retrieved.goal_id == created.goal_id

    # UPDATE
    updated = user_memory_service.update_goal(
        db,
        user_id,
        created.goal_id,
        GoalUpdate(
            goal_description="Maintain a healthy daily routine",
            status="completed",
        ),
    )

    assert updated.goal_description == "Maintain a healthy daily routine"
    assert updated.status == "completed"

    # CLEAR OPTIONAL CATEGORY
    updated = user_memory_service.update_goal(
        db,
        user_id,
        created.goal_id,
        GoalUpdate(category=None),
    )

    assert updated.category is None

    # USER ISOLATION
    from app.database.models import User

    another_user = User()
    db.add(another_user)
    db.commit()
    db.refresh(another_user)

    inaccessible = user_memory_service.get_goal(
        db, another_user.user_id, created.goal_id
    )
    assert inaccessible is None

    # DELETE
    assert user_memory_service.delete_goal(
        db, user_id, created.goal_id
    ) is True

    assert user_memory_service.get_goal(
        db, user_id, created.goal_id
    ) is None

    db.delete(another_user)
    db.commit()

def test_activities_service(db, test_user):
    user_id = test_user.user_id

    # CREATE
    created = user_memory_service.create_activity(
        db,
        user_id,
        ActivityCreate(
            activity_name="Morning walk",
            category="Exercise",
            duration_minutes=30,
            notes="Walk in the park",
        ),
    )

    assert created.activity_name == "Morning walk"
    assert created.status == "planned"

    # LIST
    records = user_memory_service.list_activities(db, user_id)
    assert len(records) == 1

    # GET
    retrieved = user_memory_service.get_activity(
        db, user_id, created.activity_id
    )
    assert retrieved.activity_id == created.activity_id

    # UPDATE
    updated = user_memory_service.update_activity(
        db,
        user_id,
        created.activity_id,
        ActivityUpdate(
            activity_name="Evening walk",
            status="completed",
        ),
    )

    assert updated.activity_name == "Evening walk"
    assert updated.status == "completed"

    # CLEAR OPTIONAL FIELD
    updated = user_memory_service.update_activity(
        db,
        user_id,
        created.activity_id,
        ActivityUpdate(category=None),
    )

    assert updated.category is None

    # USER ISOLATION
    from app.database.models import User

    another_user = User()
    db.add(another_user)
    db.commit()
    db.refresh(another_user)

    assert user_memory_service.get_activity(
        db, another_user.user_id, created.activity_id
    ) is None

    # DELETE
    assert user_memory_service.delete_activity(
        db, user_id, created.activity_id
    ) is True

    assert user_memory_service.get_activity(
        db, user_id, created.activity_id
    ) is None

    db.delete(another_user)
    db.commit()
def test_mood_entries_service(db, test_user):
    user_id = test_user.user_id

    # CREATE
    created = user_memory_service.create_mood_entry(
        db,
        user_id,
        MoodEntryCreate(
            mood_rating=7,
            context="Feeling positive today",
        ),
    )

    assert created.mood_rating == 7

    # LIST
    records = user_memory_service.list_mood_entries(db, user_id)
    assert len(records) == 1

    # GET
    retrieved = user_memory_service.get_mood_entry(
        db, user_id, created.mood_id
    )
    assert retrieved.mood_id == created.mood_id

    # UPDATE
    updated = user_memory_service.update_mood_entry(
        db,
        user_id,
        created.mood_id,
        MoodEntryUpdate(
            mood_rating=8,
            context="Had a productive day",
        ),
    )

    assert updated.mood_rating == 8
    assert updated.context == "Had a productive day"

    # CLEAR OPTIONAL FIELD
    updated = user_memory_service.update_mood_entry(
        db,
        user_id,
        created.mood_id,
        MoodEntryUpdate(context=None),
    )

    assert updated.context is None

    # USER ISOLATION
    from app.database.models import User

    another_user = User()
    db.add(another_user)
    db.commit()
    db.refresh(another_user)

    assert user_memory_service.get_mood_entry(
        db, another_user.user_id, created.mood_id
    ) is None

    # DELETE
    assert user_memory_service.delete_mood_entry(
        db, user_id, created.mood_id
    ) is True

    assert user_memory_service.get_mood_entry(
        db, user_id, created.mood_id
    ) is None

    db.delete(another_user)
    db.commit()