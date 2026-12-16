"""Tests for the multi-language voice registry."""

from ultron.i18n import (
    LANGUAGES,
    PHRASE_KEYS,
    get_language,
    language_from_config,
    normalize_code,
    supported_codes,
)

REQUIRED = {"en", "hi", "es", "ja", "fr", "de", "pt", "ko", "zh", "ar"}


def test_registry_covers_required_languages():
    assert REQUIRED <= set(LANGUAGES)
    assert set(supported_codes()) == set(LANGUAGES)
    assert supported_codes()[0] == "en"


def test_every_language_is_complete():
    for code, lang in LANGUAGES.items():
        assert lang.code == code
        assert lang.name and lang.native_name
        assert lang.stt_code == code
        assert lang.tts_voice_hint
        assert lang.wake_word_variants
        assert "ultron" in lang.wake_word_variants
        for key in PHRASE_KEYS:
            assert lang.phrases[key].strip(), f"{code} missing phrase {key}"


def test_unknown_code_falls_back_to_english():
    assert get_language("xx").code == "en"
    assert get_language(None).code == "en"
    assert get_language("").code == "en"
    assert normalize_code("klingon") == "en"


def test_locale_forms_normalize():
    assert get_language("hi-IN").code == "hi"
    assert get_language("pt_BR").code == "pt"
    assert get_language("JA").code == "ja"
    assert get_language(" es ").code == "es"


def test_phrase_lookup_and_fallback():
    assert get_language("hi").phrase("listening") == "Sun raha hoon."
    assert get_language("ja").phrase("greeting").startswith("こんにちは")
    # Unknown phrase key falls back to the key itself, never raises.
    assert get_language("fr").phrase("no_such_key") == "no_such_key"


def test_arabic_is_rtl_others_are_not():
    assert get_language("ar").rtl is True
    assert get_language("en").rtl is False
    assert get_language("hi").rtl is False


def test_language_from_config():
    assert language_from_config({"voice": {"language": "hi"}}).code == "hi"
    assert language_from_config({"voice": {"language": "xx"}}).code == "en"
    assert language_from_config({}).code == "en"
    assert language_from_config(None).code == "en"
    assert language_from_config({"voice": "oops"}).code == "en"
