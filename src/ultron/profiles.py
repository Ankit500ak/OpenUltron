"""Multi-user voice profiles.

Ultron originally learns one owner's voice. Households need several: each
person gets a named profile with their own language, voiceprint file and
preferences, and the voice loop resolves the speaker to a profile before
answering.

Profiles persist as JSON at ``~/.openjarvis/profiles.json`` (path injectable
for tests). Voiceprint files themselves stay wherever enrollment put them;
the profile only records the path.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Union

from ultron.core.paths import get_config_dir
from ultron.i18n import normalize_code


def default_profiles_path() -> Path:
    return get_config_dir() / "profiles.json"


@dataclass
class VoiceProfile:
    """One household member's voice profile."""

    name: str
    language: str = "en"
    voiceprint_path: Optional[str] = None
    preferences: Dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.name = str(self.name).strip()
        if not self.name:
            raise ValueError("profile name must not be empty")
        self.language = normalize_code(self.language)

    @property
    def key(self) -> str:
        """Case-insensitive lookup key."""
        return self.name.lower()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict) -> "VoiceProfile":
        return cls(
            name=raw["name"],
            language=raw.get("language", "en"),
            voiceprint_path=raw.get("voiceprint_path"),
            preferences=dict(raw.get("preferences") or {}),
        )


class DuplicateProfileError(ValueError):
    """Raised when adding a profile whose name already exists."""


class ProfileStore:
    """CRUD + JSON persistence for voice profiles."""

    def __init__(self, path: Optional[Union[str, Path]] = None) -> None:
        self._path = Path(path) if path is not None else default_profiles_path()
        self._lock = threading.Lock()
        self._profiles: Dict[str, VoiceProfile] = {}
        self._load()

    @property
    def path(self) -> Path:
        return self._path

    # -- persistence -----------------------------------------------------

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return  # corrupt file: start empty rather than crash startup
        for entry in raw.get("profiles", []) if isinstance(raw, dict) else []:
            try:
                profile = VoiceProfile.from_dict(entry)
            except (KeyError, TypeError, ValueError):
                continue
            self._profiles[profile.key] = profile

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"profiles": [p.to_dict() for p in self.list()]}
        tmp = self._path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self._path)

    # -- CRUD ------------------------------------------------------------

    def add(self, profile: VoiceProfile) -> VoiceProfile:
        """Add a profile; duplicate names (any case) are rejected."""
        with self._lock:
            if profile.key in self._profiles:
                raise DuplicateProfileError(f"profile already exists: {profile.name}")
            self._profiles[profile.key] = profile
            self._save()
            return profile

    def get(self, name: str) -> Optional[VoiceProfile]:
        return self._profiles.get(str(name).strip().lower())

    def list(self) -> List[VoiceProfile]:
        return [self._profiles[key] for key in sorted(self._profiles)]

    def remove(self, name: str) -> bool:
        """Remove by name; True if a profile was removed."""
        with self._lock:
            removed = self._profiles.pop(str(name).strip().lower(), None)
            if removed is None:
                return False
            self._save()
            return True

    def __len__(self) -> int:
        return len(self._profiles)

    def __contains__(self, name: str) -> bool:
        return self.get(name) is not None
