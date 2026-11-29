## What this changes

<!-- One change per pull request. -->

## How I tested it

- [ ] `pytest -q` passes
- [ ] `ruff check .` is clean
- [ ] `python scripts/pentest.py` prints no `[VULN]` line
- Tried by hand on: <!-- Windows / Linux / macOS, and the mode: text, HUD, voice, wake word -->

## Safety checklist

- [ ] No shell is built from user text (no `shell=True`, `os.system`, `eval`, `exec`)
- [ ] Everything printed goes through `text.clean`
- [ ] Anything that moves, closes or changes things asks for confirmation, and never accepts it from the wake-word path
- [ ] New messages exist in all five languages
- [ ] No secrets, personal paths or names
- [ ] `CHANGELOG.md` updated under "Unreleased"
