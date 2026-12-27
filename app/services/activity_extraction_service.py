from app.schemas.activity_extraction import ActivityExtraction
from app.schemas.user_memory import ActivityCreate
from app.services.llm_service import llm_service
from app.services.user_memory_service import create_activity
from app.services.activity_date_resolver import (
    resolve_activity_date,
    resolve_activity_datetime,
)


def extract_and_save_activity(db, user_id, user_message: str):
    """
    Extract an explicit activity commitment and save it
    to the User Facts Database.
    """

    if not user_message or not user_message.strip():
        return None

    # Step 1: Extract structured activity information
    extraction: ActivityExtraction = llm_service.extract_activity(
        user_message=user_message
    )

    # Step 2: Ignore messages without explicit commitments
    if not extraction.explicit_commitment:
        return None

    if not extraction.activity_name:
        return None

    # Step 3: Resolve date and time from the original message
    planned_datetime = resolve_activity_datetime(user_message)

    # Step 4: Use LLM date extraction as a fallback
    if planned_datetime is None:
        planned_datetime = resolve_activity_date(
            extraction.date_expression
        )

    # Step 5: Preserve unresolved date expressions
    notes = extraction.notes

    if extraction.date_expression and planned_datetime is None:
        date_note = (
            f"Date mentioned by user: {extraction.date_expression}"
        )
        notes = f"{notes}. {date_note}" if notes else date_note

    # Step 6: Validate activity data
    activity_data = ActivityCreate(
        activity_name=extraction.activity_name.strip(),
        category=extraction.category,
        planned_datetime=planned_datetime,
        duration_minutes=extraction.duration_minutes,
        notes=notes,
    )

    # Step 7: Save activity
    return create_activity(
        db=db,
        user_id=user_id,
        data=activity_data,
    )