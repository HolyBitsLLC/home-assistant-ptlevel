"""Tests for parsing PTDevices ``updated_at`` timestamp strings."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.ptlevel.timestamp import parse_timestamp

EASTERN = ZoneInfo("America/New_York")


def test_ordinal_suffix_is_parsed_in_the_instance_time_zone():
    """The vendor form is account-local time with an English ordinal."""
    assert parse_timestamp("Feb 3rd 2026, 9:05 AM", EASTERN) == datetime(
        2026, 2, 3, 14, 5, tzinfo=UTC
    )


@pytest.mark.parametrize("suffix", ["st", "nd", "rd", "th"])
def test_all_ordinal_suffixes_are_stripped(suffix):
    """1st/2nd/3rd/4th all parse."""
    assert parse_timestamp(
        f"Mar 1{suffix} 2026, 12:00 AM", UTC
    ) == datetime(2026, 3, 1, 0, 0, tzinfo=UTC)


def test_iso_zulu_is_utc():
    assert parse_timestamp("2026-02-03T14:05:00Z") == datetime(
        2026, 2, 3, 14, 5, tzinfo=UTC
    )


def test_iso_with_offset_is_converted_to_utc():
    assert parse_timestamp("2026-02-03T09:05:00-05:00") == datetime(
        2026, 2, 3, 14, 5, tzinfo=UTC
    )


def test_naive_iso_uses_the_supplied_zone():
    assert parse_timestamp("2026-02-03 09:05:00", EASTERN) == datetime(
        2026, 2, 3, 14, 5, tzinfo=UTC
    )


def test_explicit_utc_suffix_is_not_reinterpreted_as_local_time():
    assert parse_timestamp("Feb 3rd 2026, 9:05 AM UTC", EASTERN) == datetime(
        2026, 2, 3, 9, 5, tzinfo=UTC
    )


def test_epoch_seconds():
    moment = datetime(2026, 2, 3, 14, 5, tzinfo=UTC)

    assert parse_timestamp(moment.timestamp()) == moment


def test_epoch_milliseconds():
    moment = datetime(2026, 2, 3, 14, 5, tzinfo=UTC)

    assert parse_timestamp(int(moment.timestamp() * 1000)) == moment


def test_naive_datetime_object_gets_the_supplied_zone():
    naive = datetime(2026, 2, 3, 9, 5)

    assert parse_timestamp(naive, EASTERN) == datetime(
        2026, 2, 3, 14, 5, tzinfo=UTC
    )


def test_aware_datetime_object_is_converted_to_utc():
    aware = datetime(2026, 2, 3, 9, 5, tzinfo=EASTERN)

    assert parse_timestamp(aware) == datetime(
        2026, 2, 3, 14, 5, tzinfo=UTC
    )


@pytest.mark.parametrize(
    "value",
    [None, "", "   ", "not a timestamp", "2026-13-45", True, {}, []],
)
def test_unparseable_values_return_none(value):
    """The entity must degrade to unavailable, not raise."""
    assert parse_timestamp(value) is None
