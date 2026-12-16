"""Exam / focus guard mode — scheduled quiet windows.

During a guard window the wake word listener and PC control must stay off:
proctored exams, interviews, focus blocks, sleep. This module is pure
logic — it decides *whether* the guard is active; callers (desktop orb,
voice loop, desktop control) enforce it.

Config (``[guard]`` section)::

    [guard]
    enabled = true

    [[guard.windows]]
    start = "09:00"
    end = "12:00"
    label = "Amazon OA"

    [[guard.windows]]
    start = "23:00"
    end = "07:00"          # overnight windows wrap past midnight
    label = "Sleep"

Times are local wall-clock ``HH:MM`` (24h). A window whose end is earlier
than its start spans midnight. ``start == end`` means the whole day.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from typing import Iterable, Mapping, Optional, Sequence, Tuple, Union


@dataclass(frozen=True)
class GuardWindow:
    """One quiet window in local wall-clock time."""

    start: time
    end: time
    label: str = ""

    @property
    def overnight(self) -> bool:
        return self.end < self.start

    @property
    def all_day(self) -> bool:
        return self.start == self.end

    def contains(self, moment: time) -> bool:
        """True if ``moment`` (local time of day) is inside the window.

        Start is inclusive, end is exclusive, so back-to-back windows do
        not overlap and a window ending at 12:00 frees the assistant at
        exactly 12:00.
        """
        if self.all_day:
            return True
        if self.overnight:
            return moment >= self.start or moment < self.end
        return self.start <= moment < self.end


def parse_time(value: Union[str, time]) -> time:
    """Parse ``"HH:MM"`` / ``"HH:MM:SS"`` (or pass a ``time`` through)."""
    if isinstance(value, time):
        return value.replace(tzinfo=None)
    text = str(value).strip()
    parts = text.split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"guard window time must be HH:MM, got {value!r}")
    try:
        hour, minute = int(parts[0]), int(parts[1])
        second = int(parts[2]) if len(parts) == 3 else 0
    except ValueError:
        raise ValueError(f"guard window time must be HH:MM, got {value!r}") from None
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        raise ValueError(f"guard window time out of range: {value!r}")
    return time(hour, minute, second)


def window_from_mapping(raw: Mapping) -> GuardWindow:
    """Build a :class:`GuardWindow` from a config mapping."""
    return GuardWindow(
        start=parse_time(raw["start"]),
        end=parse_time(raw["end"]),
        label=str(raw.get("label", "")),
    )


def windows_from_config(config: Optional[Mapping]) -> Tuple[GuardWindow, ...]:
    """Read guard windows from a parsed config mapping.

    Returns an empty tuple when the guard is disabled or unconfigured, so
    callers can treat "no windows" as "guard never active". Malformed
    entries are skipped rather than crashing the assistant at startup.
    """
    try:
        guard = (config or {}).get("guard", {}) or {}
        if not guard.get("enabled", True):
            return ()
        raw_windows = guard.get("windows", []) or []
    except AttributeError:
        return ()
    windows = []
    for raw in raw_windows:
        try:
            windows.append(window_from_mapping(raw))
        except (KeyError, TypeError, ValueError):
            continue
    return tuple(windows)


def active_window(
    now: datetime, windows: Iterable[GuardWindow]
) -> Optional[GuardWindow]:
    """The window covering ``now`` (local wall-clock), or ``None``.

    ``now`` may be timezone-aware or naive; only its local time-of-day is
    compared, matching how users write windows in config. Aware datetimes
    should already be expressed in the user's local timezone.
    """
    moment = now.timetz().replace(tzinfo=None) if now.tzinfo else now.time()
    for window in windows:
        if window.contains(moment):
            return window
    return None


def is_guard_active(now: datetime, windows: Sequence[GuardWindow]) -> bool:
    """True while any guard window covers ``now``.

    While this returns True the wake word listener and PC control must be
    disabled. An empty window list means the guard is never active.
    """
    if not windows:
        return False
    return active_window(now, windows) is not None
