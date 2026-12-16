"""Tests for multi-user voice profiles."""

import pytest

from ultron.profiles import DuplicateProfileError, ProfileStore, VoiceProfile


def test_crud(tmp_path):
    store = ProfileStore(tmp_path / "profiles.json")
    store.add(VoiceProfile("Ankit", language="hi", voiceprint_path="ankit.npy"))
    store.add(VoiceProfile("Suman", language="hi"))
    store.add(VoiceProfile("Guest"))

    assert len(store) == 3
    assert [p.name for p in store.list()] == ["Ankit", "Guest", "Suman"]
    assert store.get("ankit").language == "hi"  # case-insensitive
    assert store.get("ANKIT").voiceprint_path == "ankit.npy"
    assert "suman" in store
    assert store.get("nobody") is None

    assert store.remove("Guest") is True
    assert store.remove("Guest") is False
    assert len(store) == 2


def test_duplicate_name_rejected(tmp_path):
    store = ProfileStore(tmp_path / "profiles.json")
    store.add(VoiceProfile("Ankit"))
    with pytest.raises(DuplicateProfileError):
        store.add(VoiceProfile("ankit", language="ja"))
    assert len(store) == 1


def test_persistence_round_trip(tmp_path):
    path = tmp_path / "nested" / "profiles.json"
    store = ProfileStore(path)
    store.add(
        VoiceProfile(
            "Ankit",
            language="hi-IN",
            voiceprint_path="~/.openjarvis/ankit.npy",
            preferences={"city": "Gurugram", "brief_at": "08:00"},
        )
    )
    store.add(VoiceProfile("Yuki", language="ja"))

    reloaded = ProfileStore(path)
    ankit = reloaded.get("Ankit")
    assert ankit is not None
    assert ankit.language == "hi"  # normalized from hi-IN
    assert ankit.preferences == {"city": "Gurugram", "brief_at": "08:00"}
    assert reloaded.get("Yuki").language == "ja"

    reloaded.remove("Yuki")
    assert ProfileStore(path).get("Yuki") is None


def test_unknown_language_falls_back_and_empty_name_rejected(tmp_path):
    store = ProfileStore(tmp_path / "profiles.json")
    profile = store.add(VoiceProfile("Test", language="klingon"))
    assert profile.language == "en"
    with pytest.raises(ValueError):
        VoiceProfile("   ")


def test_corrupt_file_starts_empty(tmp_path):
    path = tmp_path / "profiles.json"
    path.write_text("{not json")
    store = ProfileStore(path)
    assert len(store) == 0
    store.add(VoiceProfile("Ankit"))  # and can still save over it
    assert ProfileStore(path).get("Ankit") is not None
