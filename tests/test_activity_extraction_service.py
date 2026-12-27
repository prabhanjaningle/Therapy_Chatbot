from datetime import datetime, timedelta

from app.database.activities import get_user_activities
from app.schemas.activity_extraction import ActivityExtraction
from app.services import activity_extraction_service as extraction_service
from app.services.activity_date_resolver import INDIA_TIMEZONE


def test_extracts_and_saves_activity_with_date_and_time(
    db, test_user, monkeypatch
):
    extraction = ActivityExtraction(
        explicit_commitment=True,
        activity_name="read a book",
        category="personal",
        duration_minutes=20,
    )

    monkeypatch.setattr(
        extraction_service.llm_service,
        "extract_activity",
        lambda user_message: extraction,
    )

    result = extraction_service.extract_and_save_activity(
        db,
        test_user.user_id,
        "I plan to read a book for 20 minutes tomorrow at 9 AM.",
    )

    assert result is not None
    assert result.activity_name == "read a book"
    assert result.duration_minutes == 20

    expected_date = (
        datetime.now(INDIA_TIMEZONE).date() + timedelta(days=1)
    )

    assert result.planned_datetime.date() == expected_date
    assert result.planned_datetime.hour == 9

    saved_activities = get_user_activities(db, test_user.user_id)

    assert len(saved_activities) == 1
    assert saved_activities[0].activity_name == "read a book"


def test_does_not_save_non_commitment(db, test_user, monkeypatch):
    extraction = ActivityExtraction(
        explicit_commitment=False,
        activity_name=None,
    )

    monkeypatch.setattr(
        extraction_service.llm_service,
        "extract_activity",
        lambda user_message: extraction,
    )

    result = extraction_service.extract_and_save_activity(
        db,
        test_user.user_id,
        "Reading books is a pleasant activity.",
    )

    assert result is None
    assert get_user_activities(db, test_user.user_id) == []


def test_does_not_save_when_activity_name_is_missing(
    db, test_user, monkeypatch
):
    extraction = ActivityExtraction(
        explicit_commitment=True,
        activity_name=None,
    )

    monkeypatch.setattr(
        extraction_service.llm_service,
        "extract_activity",
        lambda user_message: extraction,
    )

    result = extraction_service.extract_and_save_activity(
        db,
        test_user.user_id,
        "I will do something tomorrow.",
    )

    assert result is None
    assert get_user_activities(db, test_user.user_id) == []


def test_returns_none_for_empty_message(db, test_user, monkeypatch):
    def unexpected_llm_call(user_message):
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(
        extraction_service.llm_service,
        "extract_activity",
        unexpected_llm_call,
    )

    result = extraction_service.extract_and_save_activity(
        db,
        test_user.user_id,
        "   ",
    )

    assert result is None
