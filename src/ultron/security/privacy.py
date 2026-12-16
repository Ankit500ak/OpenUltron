"""Privacy dashboard data layer.

Answers "what has Ultron done, and what left this machine?" from the local
action log (``ultron.db`` / ``actions`` table written by
:mod:`ultron.server.ultron_safety`), and lets the user wipe it.

Everything here is local and read-only except :func:`purge_logs`, which
only ever touches the action-log rows and ``*.log`` / ``*.jsonl`` files in
the config directory — never memory, reminders, config, or keys.
"""

from __future__ import annotations

import re
import sqlite3
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
from urllib.parse import urlparse

from ultron.core.paths import get_config_dir

LOG_FILE_SUFFIXES = (".log", ".jsonl")
_URL_RE = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)


def default_db_path() -> Path:
    return get_config_dir() / "ultron.db"


@dataclass
class PrivacySummary:
    """Aggregate view of the local action log for the dashboard."""

    total_actions: int = 0
    by_tool: Dict[str, int] = field(default_factory=dict)
    by_channel: Dict[str, int] = field(default_factory=dict)
    destinations: Dict[str, int] = field(default_factory=dict)
    first_action_at: Optional[datetime] = None
    last_action_at: Optional[datetime] = None
    log_files: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "total_actions": self.total_actions,
            "by_tool": dict(self.by_tool),
            "by_channel": dict(self.by_channel),
            "destinations": dict(self.destinations),
            "first_action_at": _iso(self.first_action_at),
            "last_action_at": _iso(self.last_action_at),
            "log_files": list(self.log_files),
        }


def _iso(moment: Optional[datetime]) -> Optional[str]:
    return moment.astimezone(timezone.utc).isoformat() if moment else None


def _destinations_from(text: str) -> List[str]:
    """External hosts mentioned in an action's args/result text."""
    hosts = []
    for url in _URL_RE.findall(text or ""):
        host = urlparse(url).hostname
        if host and host not in ("localhost", "127.0.0.1", "::1"):
            hosts.append(host)
    return hosts


def _read_actions(db_path: Path) -> List[Tuple[float, str, str, str, str]]:
    if not db_path.exists():
        return []
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=10)
        try:
            return con.execute(
                "SELECT ts, channel, tool, args, result FROM actions ORDER BY ts"
            ).fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        return []


def log_files_in(config_dir: Union[str, Path]) -> List[Path]:
    """Plain-text log files in the config directory (not the database)."""
    directory = Path(config_dir)
    if not directory.is_dir():
        return []
    return sorted(
        p for p in directory.iterdir() if p.is_file() and p.suffix in LOG_FILE_SUFFIXES
    )


def summarize(
    db_path: Optional[Union[str, Path]] = None,
    config_dir: Optional[Union[str, Path]] = None,
) -> PrivacySummary:
    """Summarize the local action log. Missing log = empty summary."""
    db = Path(db_path) if db_path is not None else default_db_path()
    directory = Path(config_dir) if config_dir is not None else db.parent
    rows = _read_actions(db)

    summary = PrivacySummary(total_actions=len(rows))
    summary.by_tool = dict(Counter(tool for _, _, tool, _, _ in rows).most_common())
    summary.by_channel = dict(
        Counter(channel for _, channel, _, _, _ in rows).most_common()
    )
    destinations: Counter = Counter()
    for _, _, _, args, result in rows:
        destinations.update(_destinations_from(f"{args} {result}"))
    summary.destinations = dict(destinations.most_common())
    if rows:
        summary.first_action_at = datetime.fromtimestamp(rows[0][0], timezone.utc)
        summary.last_action_at = datetime.fromtimestamp(rows[-1][0], timezone.utc)
    summary.log_files = [p.name for p in log_files_in(directory)]
    return summary


@dataclass
class PurgeResult:
    actions_deleted: int = 0
    files_deleted: List[str] = field(default_factory=list)


def purge_logs(
    db_path: Optional[Union[str, Path]] = None,
    config_dir: Optional[Union[str, Path]] = None,
) -> PurgeResult:
    """Delete the action log: all ``actions`` rows + ``*.log``/``*.jsonl``.

    The database file itself is kept (it also holds memory and reminders);
    only the action history is wiped. Missing files are not an error.
    """
    db = Path(db_path) if db_path is not None else default_db_path()
    directory = Path(config_dir) if config_dir is not None else db.parent
    result = PurgeResult()

    if db.exists():
        try:
            con = sqlite3.connect(db, timeout=10)
            try:
                cursor = con.execute("DELETE FROM actions")
                result.actions_deleted = max(cursor.rowcount, 0)
                con.commit()
            finally:
                con.close()
        except sqlite3.Error:
            pass

    for path in log_files_in(directory):
        try:
            path.unlink()
            result.files_deleted.append(path.name)
        except OSError:
            continue
    return result
