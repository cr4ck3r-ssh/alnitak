# Contributing to Alnitak

Thank you for helping. Alnitak runs on people's own computers and can open programs, move files
and listen to a microphone, so changes are reviewed with security in mind. This page tells you how
to get set up and what a good contribution looks like.

## Set up

```bash
git clone https://github.com/cr4ck3r-ssh/alnitak.git
cd alnitak
python -m venv .venv
# Windows: .venv\Scripts\activate     Linux/macOS: source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
ruff check .
```

The voice extras are optional (`python -m pip install -e ".[voice]"`). The tests do not need a
microphone, speakers, Ollama or an internet connection, and neither should yours.

## What to run before opening a pull request

```bash
ruff check .          # style, line length 100
pytest -q             # everything must pass
python scripts/pentest.py   # offensive probes: must print no [VULN] line
```

CI repeats this on Windows, Linux and macOS with Python 3.9 and 3.12. Python 3.9 is the minimum,
so avoid newer syntax (`match`, `X | Y` types at runtime, quotes nested inside f-strings).

## Where things live

| File | What it does |
|---|---|
| `src/alnitak/intents.py` | Understands sentences with rules, in five languages |
| `src/alnitak/assistant.py` | Runs an intent and answers |
| `src/alnitak/i18n.py` | Every message the user sees, in all five languages |
| `src/alnitak/platform_ops.py` | Everything that differs between Windows, Linux and macOS |
| `src/alnitak/voice.py`, `wake.py` | Push-to-talk and the wake word |
| `src/alnitak/hud.py` | The holographic window |
| `src/alnitak/llm.py` | The optional local model |
| `tests/` | One file per area. `test_security.py` has one test per audit finding |

## Adding a language

1. Add the language code to `LANGS` in `intents.py` and its words to every table there (verbs,
   folders, number words, units, polite phrases, `VOCAB` for language detection).
2. Add its text to **every** message in `i18n.py` (there is a test that fails if one is missing).
3. Add the month and weekday names to `i18n.py`.
4. Add example sentences to `tests/test_intents.py` and `tests/test_skills.py`.

Words are matched after accents are removed, so write the tables without accents (`telechargements`,
not `téléchargements`).

## Adding a skill (a new thing Alnitak can do)

1. Parse it in `intents.py` and give it an `Intent` name.
2. Run it in `assistant.py` (`_dispatch`). Put anything OS-specific in `platform_ops.py` with a
   Windows, a macOS and a Linux branch, or an honest error where one cannot exist.
3. Add its messages to `i18n.py` in all five languages and a line to the help text.
4. Test it, including how it fails.

## Security rules for contributions

These are not style preferences. A pull request that breaks them will be asked to change.

- **Never build a shell command from user text.** No `shell=True`, no `os.system`, no `eval`/`exec`.
  Applications come only from the user's own list, the built-in aliases or the OS's installed-app
  index.
- **Anything printed goes through `text.clean`.** File names, clipboard text and notes are untrusted.
- **Risky actions ask for confirmation** (moving or closing things) and **never** accept it from the
  wake-word path. Confirmation comes from the physical talk key or a click.
- **Files are opened only from the allow-list** in `platform_ops.SAFE_OPEN_EXTENSIONS`. Do not add
  executable or script types.
- **The optional LLM may only choose from the tools in `llm.TOOLS`**, with validated arguments. It
  never sees clipboard, notes, file names or web content, and it must not be offered tools that write
  the clipboard, open arbitrary addresses, close windows, undo or exit.
- **Nothing leaves the machine** except the browser the user asked for. No telemetry, no analytics.
  Audio is never written to disk.
- **No secrets in the repository**, and no personal paths or names in code or tests.

Found a vulnerability? Please do not open a public issue. See [SECURITY.md](SECURITY.md).

## Pull requests

- Keep each pull request to one change, with tests.
- Say what you tested by hand and on which operating system. Linux and macOS code is the least
  tested part of the project, so reports from those systems are especially valuable.
- Update `CHANGELOG.md` under "Unreleased".

By contributing you agree that your work is released under the [Apache License 2.0](LICENSE).
