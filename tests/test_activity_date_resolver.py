from datetime import datetime, timedelta

from app.services.activity_date_resolver import (
    INDIA_TIMEZONE,
    resolve_activity_datetime,
)


def test_resolves_tomorrow_at_9_am():
    result = resolve_activity_datetime("I will exercise tomorrow at 9 AM")

    expected_date = datetime.now(INDIA_TIMEZONE).date() + timedelta(days=1)

    assert result.date() == expected_date
    assert result.hour == 9
    assert result.minute == 0


def test_resolves_tomorrow_at_9_pm():
    result = resolve_activity_datetime("Tomorrow at 9 PM I will call a friend")

    assert result.hour == 21
    assert result.minute == 0


def test_resolves_24_hour_time():
    result = resolve_activity_datetime("I will study tomorrow at 14:30")

    assert result.hour == 14
    assert result.minute == 30


def test_does_not_assume_am_or_pm():
    result = resolve_activity_datetime("I will call a friend tomorrow at 9")

    assert result.hour == 0
    assert result.minute == 0


def test_recognizes_common_tomorrow_typo():
    result = resolve_activity_datetime("I will read tomarrow")

    expected_date = datetime.now(INDIA_TIMEZONE).date() + timedelta(days=1)

    assert result.date() == expected_date


def test_returns_none_without_date():
    assert resolve_activity_datetime("I will read a book") is None


def test_returns_timezone_aware_datetime():
    result = resolve_activity_datetime("I will exercise tomorrow")

    assert result.tzinfo == INDIA_TIMEZONE
