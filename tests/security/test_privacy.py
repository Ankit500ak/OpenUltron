"""Tests for the privacy dashboard data layer."""

import sqlite3
import time

from ultron.security.privacy import purge_logs, summarize


def make_db(path, rows):
    con = sqlite3.connect(path)
    con.execute(
        "CREATE TABLE actions (ts REAL, channel TEXT, tool TEXT, args TEXT, result TEXT)"
    )
    con.execute("CREATE TABLE memory (id INTEGER PRIMARY KEY, fact TEXT UNIQUE, ts REAL)")
    con.execute("INSERT INTO memory (fact, ts) VALUES ('keep me', 1.0)")
    con.executemany("INSERT INTO actions VALUES (?,?,?,?,?)", rows)
    con.commit()
    con.close()


def sample_rows():
    now = time.time()
    return [
        (now - 300, "voice", "web_search", '{"q": "weather"}', "sunny"),
        (now - 200, "voice", "open_app", '{"app": "chrome"}', "opened"),
        (now - 100, "telegram", "web_search", '{"url": "https://example.com/x"}', "ok"),
        (now, "voice", "fetch", '{"url": "http://127.0.0.1:8000/local"}', "local only"),
    ]


def test_summary_counts(tmp_path):
    db = tmp_path / "ultron.db"
    make_db(db, sample_rows())
    (tmp_path / "desktop.log").write_text("log line")

    summary = summarize(db_path=db, config_dir=tmp_path)
    assert summary.total_actions == 4
    assert summary.by_tool == {"web_search": 2, "open_app": 1, "fetch": 1}
    assert summary.by_channel == {"voice": 3, "telegram": 1}
    # External host counted; localhost is not a destination.
    assert summary.destinations == {"example.com": 1}
    assert summary.first_action_at < summary.last_action_at
    assert summary.log_files == ["desktop.log"]
    assert summary.to_dict()["total_actions"] == 4


def test_missing_log_is_empty_summary(tmp_path):
    summary = summarize(db_path=tmp_path / "nope.db", config_dir=tmp_path)
    assert summary.total_actions == 0
    assert summary.by_tool == {} and summary.destinations == {}
    assert summary.first_action_at is None and summary.last_action_at is None


def test_purge_removes_only_logs(tmp_path):
    db = tmp_path / "ultron.db"
    make_db(db, sample_rows())
    (tmp_path / "desktop.log").write_text("x")
    (tmp_path / "events.jsonl").write_text("{}")
    (tmp_path / "config.toml").write_text("[voice]")
    (tmp_path / "cloud-keys.env").write_text("KEY=secret")

    result = purge_logs(db_path=db, config_dir=tmp_path)
    assert result.actions_deleted == 4
    assert sorted(result.files_deleted) == ["desktop.log", "events.jsonl"]

    # Database, config and keys survive; memory rows untouched.
    assert db.exists()
    assert (tmp_path / "config.toml").exists()
    assert (tmp_path / "cloud-keys.env").exists()
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM actions").fetchone()[0] == 0
    assert con.execute("SELECT fact FROM memory").fetchone()[0] == "keep me"
    con.close()

    assert summarize(db_path=db, config_dir=tmp_path).total_actions == 0


def test_purge_missing_log_is_not_an_error(tmp_path):
    result = purge_logs(db_path=tmp_path / "nope.db", config_dir=tmp_path)
    assert result.actions_deleted == 0
    assert result.files_deleted == []
