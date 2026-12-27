import re
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo


INDIA_TIMEZONE = ZoneInfo("Asia/Kolkata")


WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


def _resolve_date(expression: str | None):
    if not expression:
        return None

    expression = expression.strip().lower()
    expression = expression.replace("tomarrow", "tomorrow")

    today = datetime.now(INDIA_TIMEZONE).date()

    if expression == "today":
        return today

    if expression == "tomorrow":
        return today + timedelta(days=1)

    if expression == "day after tomorrow":
        return today + timedelta(days=2)

    weekday = WEEKDAYS.get(expression)

    if weekday is not None:
        days_ahead = (weekday - today.weekday()) % 7

        if days_ahead == 0:
            days_ahead = 7

        return today + timedelta(days=days_ahead)

    return None


def resolve_activity_date(date_expression: str | None):
    """
    Resolve a date expression into a timezone-aware datetime.
    Date-only values use midnight as a storage convention.
    """
    target_date = _resolve_date(date_expression)

    if target_date is None:
        return None

    return datetime.combine(
        target_date,
        time.min,
        tzinfo=INDIA_TIMEZONE,
    )


def _extract_time(message: str):
    """
    Extract only unambiguous time expressions.

    Examples:
        9 AM   -> 09:00
        9 PM   -> 21:00
        14:30  -> 14:30
        at 9   -> None (ambiguous)
    """

    message = message.lower()

    # 12-hour time with AM/PM
    match = re.search(
        r"\b(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b",
        message,
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        period = match.group(3)

        if not 1 <= hour <= 12 or minute > 59:
            return None

        if period == "am":
            hour = 0 if hour == 12 else hour
        else:
            hour = 12 if hour == 12 else hour + 12

        return time(hour, minute)

    # 24-hour time, such as 14:30
    match = re.search(
        r"\b(?:at\s+)?([01]?\d|2[0-3]):([0-5]\d)\b",
        message,
    )

    if match:
        return time(
            int(match.group(1)),
            int(match.group(2)),
        )

    # Do not infer AM or PM from expressions such as "at 9".
    return None


def resolve_activity_datetime(message: str):
    """
    Extract a date and an unambiguous time from the original message.

    Date-only or ambiguous-time expressions are stored at midnight.
    Returns None when no supported date is found.
    """

    if not message or not message.strip():
        return None

    normalized = message.lower().replace("tomarrow", "tomorrow")

    date_expression = None

    if re.search(r"\bday after tomorrow\b", normalized):
        date_expression = "day after tomorrow"

    elif re.search(r"\btomorrow\b", normalized):
        date_expression = "tomorrow"

    elif re.search(r"\btoday\b", normalized):
        date_expression = "today"

    else:
        for weekday in WEEKDAYS:
            if re.search(rf"\b{weekday}\b", normalized):
                date_expression = weekday
                break

    target_date = _resolve_date(date_expression)

    if target_date is None:
        return None

    target_time = _extract_time(normalized)

    if target_time is None:
        target_time = time.min

    return datetime.combine(
        target_date,
        target_time,
        tzinfo=INDIA_TIMEZONE,
    )
