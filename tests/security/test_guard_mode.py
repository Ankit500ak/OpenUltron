"""Tests for exam/focus guard mode quiet windows."""

from datetime import datetime, time, timedelta, timezone

import pytest

from ultron.security.guard_mode import (
    GuardWindow,
    active_window,
    is_guard_active,
    parse_time,
    windows_from_config,
)

EXAM = GuardWindow(time(9, 0), time(12, 0), "Amazon OA")
SLEEP = GuardWindow(time(23, 0), time(7, 0), "Sleep")


def at(hour, minute=0, second=0):
    return datetime(2026, 12, 17, hour, minute, second)


def test_inside_and_outside_window():
    assert is_guard_active(at(10, 30), [EXAM])
    assert not is_guard_active(at(8, 59), [EXAM])
    assert not is_guard_active(at(12, 1), [EXAM])
    assert not is_guard_active(at(20, 0), [EXAM])


def test_boundary_times_start_inclusive_end_exclusive():
    assert is_guard_active(at(9, 0, 0), [EXAM])
    assert not is_guard_active(at(12, 0, 0), [EXAM])
    assert is_guard_active(at(11, 59, 59), [EXAM])


def test_overnight_window_spans_midnight():
    assert SLEEP.overnight
    assert is_guard_active(at(23, 30), [SLEEP])
    assert is_guard_active(at(0, 0), [SLEEP])
    assert is_guard_active(at(6, 59), [SLEEP])
    assert not is_guard_active(at(7, 0), [SLEEP])
    assert not is_guard_active(at(22, 59), [SLEEP])
    assert not is_guard_active(at(12, 0), [SLEEP])


def test_empty_window_list_never_active():
    assert not is_guard_active(at(10, 0), [])
    assert active_window(at(10, 0), []) is None


def test_all_day_window():
    whole = GuardWindow(time(0, 0), time(0, 0), "Exam day")
    assert whole.all_day
    assert is_guard_active(at(0, 0), [whole])
    assert is_guard_active(at(23, 59), [whole])


def test_active_window_returns_label():
    found = active_window(at(10, 0), [SLEEP, EXAM])
    assert found is not None and found.label == "Amazon OA"
    assert active_window(at(15, 0), [SLEEP, EXAM]) is None


def test_timezone_aware_datetime_uses_local_wall_clock():
    ist = timezone(timedelta(hours=5, minutes=30))
    assert is_guard_active(datetime(2026, 12, 17, 10, 0, tzinfo=ist), [EXAM])
    assert not is_guard_active(datetime(2026, 12, 17, 20, 0, tzinfo=ist), [EXAM])


def test_parse_time():
    assert parse_time("09:30") == time(9, 30)
    assert parse_time("23:59:58") == time(23, 59, 58)
    assert parse_time(time(8, 15)) == time(8, 15)
    for bad in ("9am", "25:00", "12:60", "", "12"):
        with pytest.raises(ValueError):
            parse_time(bad)


def test_windows_from_config():
    config = {
        "guard": {
            "enabled": True,
            "windows": [
                {"start": "09:00", "end": "12:00", "label": "OA"},
                {"start": "23:00", "end": "07:00"},
                {"start": "bad", "end": "07:00"},  # skipped, not fatal
            ],
        }
    }
    windows = windows_from_config(config)
    assert len(windows) == 2
    assert windows[0].label == "OA" and windows[1].overnight


def test_windows_from_config_disabled_or_missing():
    cfg = {"guard": {"enabled": False, "windows": [{"start": "09:00", "end": "12:00"}]}}
    assert windows_from_config(cfg) == ()
    assert windows_from_config({}) == ()
    assert windows_from_config(None) == ()
