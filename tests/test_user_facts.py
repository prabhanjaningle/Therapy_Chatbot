from app.database.user_facts import (
    create_user_fact,
    get_user_facts,
    get_user_fact,
    update_user_fact,
    delete_user_fact,
)


def test_user_facts_crud_and_isolation(db, test_user):
    another_user = create_user_fact(
        db,
        test_user.user_id,
        "preferred_activity",
        "Walking",
    )

    assert another_user.fact_value == "Walking"

    facts = get_user_facts(db, test_user.user_id)
    assert len(facts) == 1

    fact = get_user_fact(
        db,
        test_user.user_id,
        another_user.fact_id,
    )
    assert fact.fact_key == "preferred_activity"

    updated = update_user_fact(
        db,
        test_user.user_id,
        another_user.fact_id,
        fact_value="Cycling",
    )
    assert updated.fact_value == "Cycling"

    other_user_id = __import__("uuid").uuid4()

    assert get_user_facts(db, other_user_id) == []
    assert get_user_fact(
        db,
        other_user_id,
        another_user.fact_id,
    ) is None

    assert delete_user_fact(
        db,
        test_user.user_id,
        another_user.fact_id,
    ) is True

    assert get_user_fact(
        db,
        test_user.user_id,
        another_user.fact_id,
    ) is None
