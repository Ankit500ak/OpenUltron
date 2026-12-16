"""Multi-language voice registry.

A single source of truth for the languages Ultron can listen and speak in.
Each entry carries everything the voice pipeline needs to switch language
without code changes elsewhere:

- ``stt_code``: language code handed to the speech-to-text engine
  (faster-whisper / Whisper style ISO 639-1 codes).
- ``tts_voice_hint``: a voice-name hint for TTS engines that pick voices by
  locale (e.g. Edge neural TTS voice names). It is a hint, not a hard
  requirement — engines may substitute their closest local voice.
- ``wake_word_variants``: spoken forms of the wake word a native speaker is
  likely to produce, so wake-word matching can accept local pronunciation.
- ``phrases``: localized canned phrases for the fixed assistant utterances
  (greeting, listening prompt, error, goodbye).

Select a language in config::

    [voice]
    language = "hi"

Unknown or missing codes fall back to English so a typo in config can never
silence the assistant.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Mapping, Tuple

DEFAULT_LANGUAGE = "en"

PHRASE_KEYS = ("greeting", "listening", "error", "goodbye")


@dataclass(frozen=True)
class Language:
    """One supported voice language."""

    code: str
    name: str
    native_name: str
    stt_code: str
    tts_voice_hint: str
    wake_word_variants: Tuple[str, ...]
    phrases: Mapping[str, str] = field(default_factory=dict)
    rtl: bool = False

    def phrase(self, key: str) -> str:
        """Return a canned phrase, falling back to English, then the key."""
        if key in self.phrases:
            return self.phrases[key]
        english = LANGUAGES[DEFAULT_LANGUAGE]
        return english.phrases.get(key, key)


def _lang(**kwargs) -> Language:
    return Language(**kwargs)


LANGUAGES: Dict[str, Language] = {
    "en": _lang(
        code="en",
        name="English",
        native_name="English",
        stt_code="en",
        tts_voice_hint="en-US-AriaNeural",
        wake_word_variants=("ultron",),
        phrases={
            "greeting": "Hello, I am Ultron. How can I help?",
            "listening": "Listening.",
            "error": "Sorry, something went wrong.",
            "goodbye": "Goodbye.",
        },
    ),
    "hi": _lang(
        code="hi",
        name="Hindi / Hinglish",
        native_name="हिन्दी",
        stt_code="hi",
        tts_voice_hint="hi-IN-SwaraNeural",
        wake_word_variants=("ultron", "altron", "ultran"),
        phrases={
            "greeting": "Namaste, main Ultron hoon. Main aapki kya madad kar sakta hoon?",
            "listening": "Sun raha hoon.",
            "error": "Maaf kijiye, kuch galat ho gaya.",
            "goodbye": "Alvida.",
        },
    ),
    "es": _lang(
        code="es",
        name="Spanish",
        native_name="Español",
        stt_code="es",
        tts_voice_hint="es-ES-ElviraNeural",
        wake_word_variants=("ultron", "ultrón"),
        phrases={
            "greeting": "Hola, soy Ultron. ¿En qué puedo ayudar?",
            "listening": "Escuchando.",
            "error": "Lo siento, algo salió mal.",
            "goodbye": "Adiós.",
        },
    ),
    "ja": _lang(
        code="ja",
        name="Japanese",
        native_name="日本語",
        stt_code="ja",
        tts_voice_hint="ja-JP-NanamiNeural",
        wake_word_variants=("ultron", "ウルトラン", "urutoran"),
        phrases={
            "greeting": "こんにちは、ウルトランです。何かお手伝いしましょうか？",
            "listening": "聞いています。",
            "error": "すみません、エラーが発生しました。",
            "goodbye": "さようなら。",
        },
    ),
    "fr": _lang(
        code="fr",
        name="French",
        native_name="Français",
        stt_code="fr",
        tts_voice_hint="fr-FR-DeniseNeural",
        wake_word_variants=("ultron",),
        phrases={
            "greeting": "Bonjour, je suis Ultron. Comment puis-je aider ?",
            "listening": "Je vous écoute.",
            "error": "Désolé, quelque chose s'est mal passé.",
            "goodbye": "Au revoir.",
        },
    ),
    "de": _lang(
        code="de",
        name="German",
        native_name="Deutsch",
        stt_code="de",
        tts_voice_hint="de-DE-KatjaNeural",
        wake_word_variants=("ultron",),
        phrases={
            "greeting": "Hallo, ich bin Ultron. Wie kann ich helfen?",
            "listening": "Ich höre zu.",
            "error": "Entschuldigung, etwas ist schiefgelaufen.",
            "goodbye": "Auf Wiedersehen.",
        },
    ),
    "pt": _lang(
        code="pt",
        name="Portuguese",
        native_name="Português",
        stt_code="pt",
        tts_voice_hint="pt-BR-FranciscaNeural",
        wake_word_variants=("ultron",),
        phrases={
            "greeting": "Olá, eu sou o Ultron. Como posso ajudar?",
            "listening": "Ouvindo.",
            "error": "Desculpe, algo deu errado.",
            "goodbye": "Adeus.",
        },
    ),
    "ko": _lang(
        code="ko",
        name="Korean",
        native_name="한국어",
        stt_code="ko",
        tts_voice_hint="ko-KR-SunHiNeural",
        wake_word_variants=("ultron", "울트론", "ulteulon"),
        phrases={
            "greeting": "안녕하세요, 울트론입니다. 무엇을 도와드릴까요?",
            "listening": "듣고 있습니다.",
            "error": "죄송합니다, 오류가 발생했습니다.",
            "goodbye": "안녕히 가세요.",
        },
    ),
    "zh": _lang(
        code="zh",
        name="Chinese (Mandarin)",
        native_name="中文",
        stt_code="zh",
        tts_voice_hint="zh-CN-XiaoxiaoNeural",
        wake_word_variants=("ultron", "奥创", "aochuang"),
        phrases={
            "greeting": "你好，我是奥创。有什么可以帮你的吗？",
            "listening": "正在聆听。",
            "error": "抱歉，出了点问题。",
            "goodbye": "再见。",
        },
    ),
    "ar": _lang(
        code="ar",
        name="Arabic",
        native_name="العربية",
        stt_code="ar",
        tts_voice_hint="ar-SA-ZariyahNeural",
        wake_word_variants=("ultron", "ألترون"),
        phrases={
            "greeting": "مرحبًا، أنا ألترون. كيف يمكنني المساعدة؟",
            "listening": "أستمع إليك.",
            "error": "عذرًا، حدث خطأ ما.",
            "goodbye": "إلى اللقاء.",
        },
        rtl=True,
    ),
}


def normalize_code(code: str | None) -> str:
    """Normalize a config language value to a registry key.

    Accepts locale forms like ``hi-IN`` / ``pt_BR`` and any case; returns
    :data:`DEFAULT_LANGUAGE` for empty or unknown values.
    """
    if not code:
        return DEFAULT_LANGUAGE
    base = str(code).strip().lower().replace("_", "-").split("-")[0]
    return base if base in LANGUAGES else DEFAULT_LANGUAGE


def get_language(code: str | None) -> Language:
    """Look up a language by code/locale, falling back to English."""
    return LANGUAGES[normalize_code(code)]


def supported_codes() -> Tuple[str, ...]:
    """All supported language codes, English first."""
    return tuple(sorted(LANGUAGES, key=lambda c: (c != DEFAULT_LANGUAGE, c)))


def language_from_config(config: Mapping | None) -> Language:
    """Resolve the configured voice language.

    Reads ``config["voice"]["language"]`` (the ``[voice]`` TOML section);
    any missing/malformed value falls back to English.
    """
    try:
        code = (config or {}).get("voice", {}).get("language")
    except AttributeError:
        code = None
    return get_language(code)
