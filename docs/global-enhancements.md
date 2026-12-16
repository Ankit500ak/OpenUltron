# Global enhancements

Five additions that take Ultron from a single-user, English-first desktop
assistant toward a household product anyone can install and trust. All of
them are local-only: no new network calls, no telemetry, no cloud keys.

## 1. Multi-language voice (`ultron.i18n`)

A language registry covering English, Hindi/Hinglish, Spanish, Japanese,
French, German, Portuguese, Korean, Mandarin Chinese and Arabic. Each
language carries its speech-to-text code, a TTS voice hint, wake-word
pronunciation variants (e.g. ウルトラン, 울트론, 奥创) and localized canned
phrases (greeting, listening, error, goodbye).

Enable it in config:

```toml
[voice]
language = "hi"   # en hi es ja fr de pt ko zh ar; locales like hi-IN work too
```

Unknown codes fall back to English, so a typo can never silence Ultron.
Code: `src/ultron/i18n/languages.py` — `get_language()`,
`language_from_config()`, `supported_codes()`.

## 2. Exam / focus guard mode (`ultron.security.guard_mode`)

Scheduled quiet windows during which the wake word and PC control stay
off — proctored exams, interviews, focus blocks, sleep. Overnight windows
wrap past midnight; start is inclusive, end exclusive.

```toml
[guard]
enabled = true

[[guard.windows]]
start = "09:00"
end = "12:00"
label = "Amazon OA"

[[guard.windows]]
start = "23:00"
end = "07:00"   # overnight
label = "Sleep"
```

`is_guard_active(now, windows)` is pure logic; the desktop orb / voice
loop / desktop control check it before listening or acting. Malformed
config entries are skipped, never fatal.

## 3. Privacy dashboard data layer (`ultron.security.privacy`)

Answers "what has Ultron done, and what left this machine?" from the local
action log (`~/.openjarvis/ultron.db`, `actions` table):

- `summarize()` — total actions, counts by tool and channel, external
  destinations contacted (hosts found in action args/results; localhost
  excluded), first/last action time, plain-text log files present.
- `purge_logs()` — wipes the action history and deletes `*.log` /
  `*.jsonl` files in the config directory. The database file, memory,
  reminders, config and keys are never touched.

A missing log yields an empty summary, not an error.

## 4. Multi-user voice profiles (`ultron.profiles`)

Named household profiles — each with their own language, voiceprint file
and preferences — persisted to `~/.openjarvis/profiles.json`:

```python
from ultron.profiles import ProfileStore, VoiceProfile

store = ProfileStore()
store.add(VoiceProfile("Ankit", language="hi", voiceprint_path="ankit.npy"))
store.add(VoiceProfile("Yuki", language="ja"))
store.get("ankit")        # case-insensitive
store.list()
store.remove("Yuki")
```

Duplicate names are rejected; a corrupt profiles file starts empty rather
than crashing startup. Profile languages are validated against the i18n
registry.

## 5. One-click Windows installer (`Install Ultron.bat`)

Double-click installer for non-developers. It checks Python 3.11+,
Node.js 22+ and Git; clones or updates the repo; creates the environment
with `uv`; installs dependencies and the HUD frontend; then prints next
steps (Ollama, optional free cloud keys, `Start Ultron.cmd`).

Safety rules baked in: it never downloads installers by itself — missing
prerequisites print the official download page (python.org, nodejs.org,
git-scm.com) and stop. It never asks for or stores API keys.
