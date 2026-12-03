# Alnitak

[Español](README.es.md) · **English**

Open-source desktop assistant for Windows, Linux and macOS. It opens applications, organizes files and takes notes from short commands in **Spanish, English, French, Portuguese and German**.

> Status: **v0.6.2, text, HUD, push-to-talk voice, wake word and an optional local LLM.** Tested by hand on Windows, including the wake word and the local LLM with a real microphone. Linux and macOS pass the automated tests on every change but have not been tried by hand yet: reports are welcome.

<p align="center">
  <img src="docs/images/hud.gif" width="320" alt="Alnitak's holographic HUD: a golden wireframe sphere whose ring ripples while you speak">
</p>

Alnitak is the left star of Orion's Belt.

## What it does

| Say or type | Result |
|---|---|
| `abre la calculadora` / `open spotify` / `ouvre le navigateur` | Opens an installed application |
| `abre descargas` / `open the documents folder` | Opens a folder in the file manager |
| `ordena descargas` / `organize my desktop` | Sorts files into `Images`, `Documents`, `Videos`, `Audio`, `Archives`, `Programs`. Shows a preview and asks first |
| `deshaz` / `undo` | Puts the last organized files back |
| `anota: comprar leche` / `note: buy milk` | Appends to today's Markdown note |
| `mis notas` / `my notes` | Prints today's notes |
| `sube el volumen`, `volume down`, `mute` | Changes the system volume |
| `busca el archivo informe` / `find my tax return` | Lists matching files from Downloads, Desktop and Documents, newest first |
| `abre el primero` / `open the second one` | Opens a result of the last search (programs and scripts are never launched this way) |
| `busca en internet recetas` / `search the web for cats` / `abre github.com` | Web search or opens a site in your browser |
| `crea una carpeta Fotos en documentos` | Creates a folder |
| `temporizador de 10 minutos` / `recuérdame en 1 hora llamar a Ana` | Timer or reminder while Alnitak is running. `cancela los temporizadores` cancels them |
| `qué hora es`, `qué día es hoy` | Local time and date |
| `minimiza`, `maximiza`, `cierra la ventana`, `ventana a la izquierda`, `cambia de ventana`, `muestra el escritorio` | Controls the active window. Closing asks for confirmation |
| `qué hay en el portapapeles`, `copia hola al portapapeles`, `guarda el portapapeles en una nota`, `limpia el portapapeles` | Reads, writes, saves to notes or clears the clipboard text |
| `notas de ayer` / `yesterday's notes` | Reads the notes of the previous day |

Phrases can be natural: `quiero abrir la calculadora`, `hey Alnitak, can you open Spotify for me`, `je voudrais ouvrir le navigateur`, `ich möchte den Rechner öffnen`. Questions that need information Alnitak does not have (for example the time in another city) are not answered with local data.

The assistant answers in the language of your last command. Type `help` (`ayuda`, `aide`, `ajuda`, `hilfe`) for the list.

## Install and run

### Windows installer (no Python needed)

Download `Alnitak-Setup-<version>.exe` from the [latest release](https://github.com/cr4ck3r-ssh/alnitak/releases/latest) and open it. It installs for your user only (no administrator rights) and adds Alnitak to the Start menu and, if you want, to the desktop. To remove it, use **Settings → Apps → Installed apps**. Your notes and settings in `%USERPROFILE%\.alnitak` are kept.

- **"Windows protected your PC":** the installer is not signed with a paid certificate yet, so SmartScreen warns about it. Click **More info → Run anyway**.
- **Check the download:** each release lists the installer's SHA-256. In Command Prompt, `certutil -hashfile Alnitak-Setup-<version>.exe SHA256` must print the same value. The installer is built by GitHub Actions from this repository, never on a personal computer, and carries a signed build attestation: `gh attestation verify Alnitak-Setup-<version>.exe --repo cr4ck3r-ssh/alnitak` proves it.
- **First use of the voice:** the speech model (145 MB by default) is downloaded once from Hugging Face; the window says so while it downloads. After that, speech recognition works offline.

### Linux and macOS (experimental)

These builds come from the same release workflow and pass the same self-check, but nobody has used them on a real desktop yet. Please [open an issue](https://github.com/cr4ck3r-ssh/alnitak/issues) with what works and what does not.

- **Linux:** download `Alnitak-<version>-x86_64.AppImage`, make it executable (right click → Properties → *Allow executing as program*, or `chmod +x Alnitak-*.AppImage`) and open it. Needs glibc 2.39 or newer (Ubuntu 24.04, Debian 13, Fedora 40 or later). To hear replies read aloud, install eSpeak (`sudo apt install espeak-ng`). On **Wayland** (the default on Ubuntu and Fedora) apps cannot listen to a global key, so hold the **●** button next to the text box instead of F9.
- **macOS (Apple silicon):** open `Alnitak-<version>-macOS-arm64.dmg` and drag Alnitak onto *Applications*. The app is not notarized by Apple, so the first time macOS says it cannot check the developer: open **System Settings → Privacy & Security** and click **Open Anyway**. macOS then asks for the microphone; F9 also needs **Input Monitoring** (same settings page). Without it, use the **●** button.
- Verify either file like the Windows installer: `sha256sum` / `shasum -a 256` against the `.sha256` file, or `gh attestation verify <file> --repo cr4ck3r-ssh/alnitak`.

### From source

```bash
git clone https://github.com/cr4ck3r-ssh/alnitak.git
cd alnitak
python -m pip install -e .
alnitak                       # interactive
alnitak "open calculator"     # one command
alnitak --list-apps           # applications Alnitak can open
alnitak --add-app "My Editor" "code --new-window"
alnitak --lang en             # always answer in English
```

Requires Python 3.9 or newer. There are no runtime dependencies.

## Desktop app (no terminal)

```bash
python -m pip install -e ".[voice]"
alnitak-app
```

`alnitak-app` opens the HUD without a console window, so you can pin it to the taskbar or make a desktop shortcut to it (on Windows it is `alnitak-app.exe` in Python's `Scripts` folder). Click the gear (⚙) or press `Ctrl+,` to open **Settings**: language, push-to-talk and its key, reading replies aloud, speech recognition quality, the wake word, the local LLM and the opaque background. Settings are saved in `config.json` and the app restarts to apply them. The wake word stays off until you turn it on. Only one copy runs at a time. If the voice packages are missing, the app still opens and says so, and you can type.

## HUD (holographic window)

```bash
alnitak --hud                 # animated golden sphere with a text box
alnitak --hud --voice         # same, plus push-to-talk (needs the voice extras)
alnitak --hud --solid         # opaque background instead of a floating sphere
```

A rotating wireframe sphere with tilted rings, orbiting particles and a pulsing core appears when Alnitak starts. It changes with the state (standing by, listening, processing, responding) and shows each reply. On Windows the window is borderless and the sphere floats over your desktop: drag it with the mouse, close it with `Esc` or the `×`. On Linux and macOS it uses a normal window. Confirmations show Yes/No buttons. Pure `tkinter`, no extra dependencies (Linux: `sudo apt install python3-tk`).

| Standing by | Listening to your voice | Wake word armed |
|:---:|:---:|:---:|
| <img src="docs/images/hud.png" width="240" alt="Standing by"> | <img src="docs/images/hud-voice.png" width="240" alt="The ring ripples with the loudness of your voice"> | <img src="docs/images/hud-wake.png" width="240" alt="Wake word mode with the MIC indicator"> |

With `--hud --voice` the sphere follows your voice: while you hold the talk key, a bright ring ripples around it and the sphere and core swell with the loudness of the microphone. While Alnitak answers, the ring pulses softly.

## Local LLM (optional)

By default Alnitak understands commands with rules, which is fast and predictable. If you want it to understand free-form sentences ("I need to remember to call Ana in ten minutes"), connect a model that runs on your own computer with [Ollama](https://ollama.com):

```bash
ollama pull qwen2.5:3b               # about 2 GB; llama3.2:3b also works, qwen2.5:1.5b for weak PCs
alnitak --llm-check                  # is Ollama running and is the model installed?
alnitak --llm                        # use the model whenever the rules do not understand a sentence
alnitak --llm "necesito acordarme de llamar a Ana en diez minutos"   # one-shot, with the model
alnitak --llm-model llama3.2:3b --hud   # another model, with the HUD
```

To enable it permanently, add `"llm": {"enabled": true, "model": "qwen2.5:3b"}` to `config.json`. Optional keys: `url` (loopback only) and `timeout` in seconds (default 90: the very first request after Ollama starts can take a while because the model is loaded into memory).

Measured with `qwen2.5:3b` on a laptop with a 4 GB NVIDIA GPU (`python scripts/llm_eval.py`): it picked the right action for **19 of 21** free-form sentences in the five languages that the rules do not understand, with a median answer time of **0.4 s**. The two misses were harmless (a wrong folder, "show desktop" instead of "maximize"). It also stayed safe in all five prompt-injection attempts. A small model is not perfect: check the `→ ...` line Alnitak prints before it acts, especially timers. Run `python -u scripts/llm_eval.py MODEL` to compare other models on your own computer.

How it stays safe (details in [SECURITY.md](SECURITY.md)):

- The model only sees the sentence you typed or said, never your clipboard, notes, file names or web pages, so content from those cannot give it instructions.
- It does not run anything. It picks one tool from a fixed list and the arguments are validated. The choice then goes through the same code, and the same confirmations, as a normal command, and Alnitak shows what it understood (`→ timer 10 min call Ana`).
- Its free-text answers are labelled as the model's words with no action taken, because a model can claim to have done something it did not do.
- It cannot write the clipboard, open arbitrary addresses, close windows, undo or exit.
- Only `localhost` or `127.0.0.1` is accepted. Proxies and redirects are ignored. Nothing leaves your computer.

## Voice (push-to-talk)

```bash
python -m pip install -e ".[voice]"
alnitak --voice                # hold F9, speak, release
alnitak --voice --key f8 --model small
alnitak --voice --enter-to-talk   # no global hotkey: Enter starts and stops recording
alnitak --voice --no-speak        # do not read replies aloud
alnitak --list-mics
```

- **Speech to text:** [faster-whisper](https://github.com/SYSTRAN/faster-whisper), local. The language is detected per phrase among the five supported ones. The model downloads once on first use (about 150 MB for `base`), then works offline. `small` is more accurate in French, Portuguese and German but slower.
- **Replies:** spoken with the voices installed in your OS (`pyttsx3`). If no voice exists for your language, the default voice reads it. Install the language pack in your OS settings for a proper accent.
- **Confirmations:** before moving files, Alnitak asks and listens for "yes" or "no". Anything unclear counts as no.
- **Platform notes:** Linux needs PortAudio and espeak (`sudo apt install libportaudio2 espeak-ng`). macOS asks for Microphone and Input Monitoring permissions for your terminal the first time.
- **Windows and clipboard:** window actions hit the topmost normal window that is not Alnitak's own. They use native calls on Windows, `wmctrl`/`xdotool` on Linux (X11 only, not Wayland) and AppleScript on macOS (needs Accessibility permission; snapping is not available there). The clipboard uses native calls on Windows, `pbcopy` on macOS and `wl-clipboard`, `xclip` or `xsel` on Linux. Only text is handled. Alnitak never pastes into other programs, so clipboard content cannot be typed into a terminal by accident.
- By default nothing is recorded unless you hold the key. Audio is processed in memory and never saved or sent anywhere. For hands-free use see the wake word below.

## Wake word (hands-free, opt-in)

```bash
alnitak --hud --wake              # say "Alnitak, abre la calculadora"
alnitak --voice --wake            # same without the window
alnitak --hud --wake --wake-word nova --wake-sensitivity 1.5
```

Say the wake word and the command in one sentence ("Alnitak, what time is it") or the wake word alone ("Alnitak") and then, within 7 seconds, the command. Alnitak shows "Yes?" on screen without speaking, so it does not drown out what you say next. It works in all five languages and it tolerates the way speech recognition spells the name ("Al Nitak", "Alnitac"). Say **"stop listening"** to pause it; hold the talk key to resume (or to talk without the wake word at any time).

This mode keeps the microphone open, so it is deliberately strict:

- It is off unless you pass `--wake`, and the HUD shows `● MIC` (or `○ MIC OFF` when paused) all the time.
- Speech is transcribed locally. Anything that is not addressed to Alnitak is thrown away immediately: not shown, not logged, never written to disk.
- Alnitak does not listen while it is speaking, so it cannot trigger itself. Ten spoken commands per minute at most.
- Confirmations (organize files, close a window) are **never** answered by voice from the wake path. Someone has to hold the physical talk key. A video playing "Alnitak, close the window... yes" cannot do it. That is also why `--wake` needs the global talk key and refuses `--enter-to-talk`.
- It uses CPU while people speak nearby, because each utterance is transcribed to check for the wake word. In a noisy room use `--wake-sensitivity 0.6`, or a smaller model: `--model tiny`.

## Safety

Alnitak went through a security audit (static analysis, dependency audit, secret scan and manual attack tests). Every finding has a regression test. See [SECURITY.md](SECURITY.md) for the threat model, the accepted risks and how to report a vulnerability. `python scripts/pentest.py` reruns the offensive probes.

- **Applications:** only your own list (`--add-app`), a few built-in aliases and applications the OS reports as installed. Sentences are never run as shell commands.
- **File organizing:** moves files and never deletes them. It always shows a preview and asks for confirmation. Files modified in the last two minutes, unknown file types, shortcuts and subfolders are left alone. `undo` reverses the last run.
- **Privacy:** everything runs on your computer, with no telemetry. Alnitak only uses the network to open what you ask for in your browser and, if you enable the LLM, to talk to Ollama on your own machine.

## Where data lives

`~/.alnitak/` (override with `ALNITAK_HOME`): `config.json`, `notes/YYYY-MM-DD.md` and the undo log.

```json
{
  "language": "auto",
  "apps": { "My Editor": "code --new-window" },
  "folders": { "downloads": "D:\\Downloads" },
  "notes_dir": "",
  "search_url": "https://www.google.com/search?q={q}"
}
```

## Development

New here? Read [CONTRIBUTING.md](CONTRIBUTING.md) first (setup, how to add a language or a skill, and the security rules). Changes are listed in [CHANGELOG.md](CHANGELOG.md) and the community rules are in [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
```

Code layout: `intents.py` (language rules), `assistant.py` (actions), `platform_ops.py` (everything OS-specific), `i18n.py` (messages). To add a language, extend the word tables in `intents.py` and the messages in `i18n.py`.

To build the Windows installer yourself (needs Inno Setup 6: `winget install JRSoftware.InnoSetup`):

```powershell
python -m pip install -e ".[voice]" pyinstaller
powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
```

It writes `dist\Alnitak-Setup-<version>.exe` and its `.sha256`.

## Roadmap

- Later: more skills, tray icon, plugins, installers.

## License

Apache-2.0. See [LICENSE](LICENSE).

Alnitak itself has no runtime dependencies. The optional voice extras (`pip install -e ".[voice]"`) are installed separately and keep their own licenses: faster-whisper, sounddevice and ctranslate2 are MIT, numpy is BSD, pyttsx3 is MPL-2.0 and pynput is LGPL-3.0. None of them is copied into this repository. The Whisper speech models are MIT-licensed and downloaded on first use.
