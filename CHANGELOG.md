# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/)
and the project uses [Semantic Versioning](https://semver.org/). Versions before 1.0 may still change
how commands are understood.

## [Unreleased]

## [0.8.0] - 2026-12-03

### Security
Audit of everything added in this version, before publishing it.
- **A held key reopened the microphone after the 30-second cap**: Windows repeats "key down"
  while a key is held, and each repeat started a new recording, so a stuck key recorded in
  30-second pieces for ever. After the cap, recording now needs the key or button to come up.
- **The release build ran third-party code with the right to publish.** pip packages and
  PyInstaller hooks ran in jobs that could write the release and sign attestations. Building is
  now read-only; a separate publish job checks every file's hash, attests and uploads, and runs
  no third-party Python. A test enforces the split.

### Added
- **Linux and macOS apps (experimental).** Each release now also carries
  `Alnitak-<version>-x86_64.AppImage` (Linux, glibc 2.39 or newer: Ubuntu 24.04, Debian 13,
  Fedora 40) and `Alnitak-<version>-macOS-arm64.dmg` (Apple silicon, macOS 12 or newer), built
  by GitHub Actions like the Windows installer: `pip-audit` first, a self-check of the frozen
  app, SHA-256 files and build attestations. They are experimental because they have only been
  checked on GitHub's machines, not used on a real desktop yet.
- **The ● talk button** next to the HUD's text box: hold it with the mouse to talk, like the
  talk key. When a global key cannot be used (a Wayland session on Linux, no Input Monitoring
  permission on macOS, or no pynput), the app falls back to the button instead of failing, and
  says so when it opens.
- A recording that is never released (a stuck key or button) stops after 30 seconds.

### Changed
- The self-check of the frozen app now also proves that PortAudio is the copy bundled in the
  app; the Linux build runs it on the AppImage itself after removing the system PortAudio.

## [0.7.1] - 2026-12-02

Security audit of everything added in 0.7.0 (desktop app, Settings, installer, release workflow).
Each finding has a regression test in `tests/test_security.py`.

### Security
- `Alnitak.exe --selftest <file>` overwrote an existing file, so a crafted shortcut could destroy
  a document. It now only creates a new file.
- The speech models offered in Settings are pinned to exact Hugging Face commits, so a changed or
  replaced model is never downloaded silently.
- The GitHub Actions used by CI and by the release build are pinned to commit hashes instead of
  tags, and the release build runs `pip-audit` before building the installer.

### Fixed
- A `config.json` nested thousands of levels deep stopped Alnitak at startup (`RecursionError`).
- `"model": null` in `config.json` was sent to Ollama as a model called "None".
- A lock file that could not be opened stopped the desktop app without any message.

### Added
- `scripts/pentest_app.py`: offensive probes for the desktop app (`config.json` and Settings
  fuzzing, the launcher's options, the lock and the restart command).

## [0.7.0] - 2026-12-02

Alnitak is now a desktop app: a Windows installer that needs no Python, opened from the Start
menu with a double click and configured from a Settings window instead of command-line flags.

### Added
- Release workflow (`.github/workflows/release.yml`): when a release is published, GitHub builds
  the installer on its own Windows machines, checks the frozen app (`Alnitak.exe --selftest`
  imports everything it loads late), attaches the installer and its SHA-256 to the release and
  signs a build provenance attestation (`gh attestation verify`).
- Desktop app without a terminal: `alnitak-app` opens the HUD with no console window, using the
  settings saved in `config.json` (`startup` section). Only one copy runs at a time; if the voice
  packages are missing it still opens, says so and accepts typed commands. Startup errors are
  shown in a dialog and written to `~/.alnitak/app.log`.
- Settings window in the HUD (gear button or `Ctrl+,`): language, push-to-talk and its key,
  reading replies aloud, speech recognition quality, wake word, local LLM and opaque background.
  Every value is validated before it is saved, and saving restarts the app.
- Full Spanish README (`README.es.md`), linked from the top of the English one.
- Windows installer: `packaging/build_windows.ps1` freezes the app with PyInstaller
  (`Alnitak.exe`, no console) and wraps it with Inno Setup into `Alnitak-Setup-<version>.exe`
  plus a `.sha256` file. It installs per user without administrator rights, adds Start menu and
  optional desktop shortcuts and an uninstaller, and keeps `~/.alnitak` on uninstall.
- App icon (`src/alnitak/assets`, drawn by `scripts/make_icon.py`), used by the window, the
  taskbar and the installer. The borderless HUD now shows in the taskbar and in Alt+Tab.
- The speech model loads in the background when the app starts. On the first run the HUD says
  it is downloading (with its size) and when it is ready, instead of freezing on the first
  command. A failed download is explained and typing keeps working.

### Changed
- Hugging Face telemetry is turned off for the one-time speech model download.

### Fixed
- `config.json` with a wrong type for `apps` or `folders`, an unknown language or an invalid wake
  word or model name is now ignored field by field instead of stopping Alnitak.
- "oye Alnitak, ¿me puedes abrir Spotify?" was not understood: inverted question and exclamation
  marks were only ignored at the very start of a sentence. They are now ignored anywhere for
  understanding, and kept in notes, reminders, searches and copied text.
- A reminder such as "recuérdame en 10 minutos: ¡llamar a Ana!" kept the leading colon.
- README: the privacy note said "no network access", which was not exact (web search opens the
  browser, and the LLM talks to Ollama on the same computer).

## [0.6.2]

First regular (non-pre-release) version: the voice, the wake word and the local LLM have now been
tested by hand with a real microphone on Windows.

### Changed
- Built-in applications are named in the user's language ("Abriendo la calculadora", "J'ouvre la
  calculatrice") instead of the internal English key ("Abriendo calculator").

### Fixed (found in the first real voice test)
- Saying "Alnitak" and then the command often lost the command: the spoken "Yes?" muted the
  microphone exactly while the person went on. The acknowledgement is now visual only, and a
  natural pause of up to about one second no longer splits "Alnitak, ... open the calculator".
- Replies came in English on a Windows set to English even when the user spoke Spanish. The
  language of the sentence now decides, also for the local LLM, and language detection knows more
  everyday words (and no longer counts the ambiguous "a" as English).
- The local model answered "the calculator cannot be opened" instead of opening it. Its prompt now
  says to open any app the user names, with examples.
- A typo or mis-heard app name ("calcualtor", "spotfy") now finds the app, but only among names
  that were already allowed, only for 5+ letters and never when two apps are equally close.
  "navigator" is a browser alias.
- An occasional HTTP 500 from Ollama right after it reloads an idle model is retried once, and
  Ollama's own error text is shown.

## [0.6.1]

### Added
- Screenshots and an animation of the HUD in the README (`scripts/capture_readme.py` regenerates them).

### Changed
- The local LLM was tested with a real model (qwen2.5:3b). Few-shot examples in its prompt raised the right-action rate from 10/21 to 19/21 on sentences the rules miss. Its answer fields are now length-bounded so a model that starts repeating itself still returns valid JSON, folder names in any of the five languages are normalised to the canonical key, and the default timeout is 90 s. The line printed before a model-chosen action now shows timers in minutes.

### Added
- scripts/llm_eval.py: accuracy, latency and prompt-injection check for any Ollama model.

## [0.6.0]

### Added
- Hands-free **wake word** (`--wake`, opt-in): say "Alnitak, open the calculator" or "Alnitak" and then
  the command. Fuzzy matching tolerates how speech recognition spells the name. Custom word with
  `--wake-word`, sensitivity with `--wake-sensitivity`.
- "Stop listening" pauses the microphone; only the physical talk key resumes it.
- `● MIC` indicator in the HUD whenever the microphone is watched continuously.

### Security
- Confirmations are never accepted from the wake-word path; they need the physical talk key.
- Alnitak ignores the microphone while it speaks, accepts at most ten spoken commands per minute and
  discards speech that is not addressed to it (nothing is shown, logged or written to disk).
- `--wake` refuses to start without the global talk key.

## [0.5.0]

### Added
- Optional **local LLM** through Ollama (`--llm`, `--llm-check`) for sentences the rules do not
  understand. The chosen action is shown before it runs.

### Security
- The model sees only what the user said, can only pick from a fixed list of low-impact tools with
  validated arguments, and is limited to a loopback address with proxies and redirects ignored.

## [0.4.0]

### Added
- **Holographic HUD** (`--hud`): rotating golden wireframe sphere, rings, particles and a pulsing core
  that follows the assistant state. The ring and sphere react to the loudness of your voice.
- Window control: minimize, maximize, close (with confirmation), snap left/right, switch window, show
  desktop.
- Clipboard: read, copy, clear and save to a note. Alnitak never pastes into other programs.

## [0.3.0]

### Added
- File search with "open the first one", web search and opening sites, creating folders, timers and
  reminders, time and date, yesterday's notes.
- Natural phrasing ("I would like to open...", "hey Alnitak, can you...", "ich möchte ... öffnen").

## [0.2.0]

### Added
- **Push-to-talk voice** (`--voice`): faster-whisper speech recognition and the operating system's
  voices for replies, with spoken confirmations.

## [0.1.0]

### Added
- First release: open applications and folders, organize files by type (with preview, confirmation and
  undo), take and read notes, change the volume. Spanish, English, French, Portuguese and German.

## Security audit (before the first public release)

Fixed and covered by regression tests in `tests/test_security.py`:

- Organizing could move files through a symbolic link or junction named like a category folder.
- Text from the clipboard, notes or file names could carry terminal escape sequences or
  bidirectional-override characters.
- Files found by search were opened with a block-list of dangerous types; it is now an allow-list.
- A huge number in a timer made the assistant crash; input size and durations are now bounded.
- Folders named like Windows devices (`CON`, `COM1`, `aux.txt`) could be created.
- The undo log was trusted without validation.
- One- and two-letter guesses could launch an arbitrary application.
- Web addresses are validated strictly; the search template can no longer read object attributes.
- Data files are owner-only on Linux and macOS.

[Unreleased]: https://github.com/cr4ck3r-ssh/alnitak/compare/v0.8.0...HEAD
[0.8.0]: https://github.com/cr4ck3r-ssh/alnitak/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/cr4ck3r-ssh/alnitak/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/cr4ck3r-ssh/alnitak/compare/v0.6.2...v0.7.0
[0.6.2]: https://github.com/cr4ck3r-ssh/alnitak/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/cr4ck3r-ssh/alnitak/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/cr4ck3r-ssh/alnitak/releases/tag/v0.6.0
