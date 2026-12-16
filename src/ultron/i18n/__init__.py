"""Internationalization: multi-language voice support."""

from ultron.i18n.languages import (
    DEFAULT_LANGUAGE,
    LANGUAGES,
    PHRASE_KEYS,
    Language,
    get_language,
    language_from_config,
    normalize_code,
    supported_codes,
)

__all__ = [
    "DEFAULT_LANGUAGE",
    "LANGUAGES",
    "PHRASE_KEYS",
    "Language",
    "get_language",
    "language_from_config",
    "normalize_code",
    "supported_codes",
]
