# Alnitak

Open-source desktop assistant for Windows, Linux and macOS. It opens applications, organizes files and takes notes from short commands in **Spanish, English, French, Portuguese and German**.

> Status: **v0.1, text commands only.** Voice input is planned for v0.2. Only Windows has been tested by hand so far; the Linux and macOS code paths are covered by unit tests and CI but need real-world testing. Reports are welcome.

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

The assistant answers in the language of your last command. Type `help` (`ayuda`, `aide`, `ajuda`, `hilfe`) for the list.

## Install and run

```bash
git clone <repository-url> alnitak
cd alnitak
python -m pip install -e .
alnitak                       # interactive
alnitak "open calculator"     # one command
alnitak --list-apps           # applications Alnitak can open
alnitak --add-app "My Editor" "code --new-window"
```

Requires Python 3.9 or newer. There are no runtime dependencies.

## Safety

- **Applications:** only your own list (`--add-app`), a few built-in aliases and applications the OS reports as installed. Sentences are never run as shell commands.
- **File organizing:** moves files and never deletes them. It always shows a preview and asks for confirmation. Files modified in the last two minutes, unknown file types, shortcuts and subfolders are left alone. `undo` reverses the last run.
- **Privacy:** everything runs locally. No network access, no telemetry.

## Where data lives

`~/.alnitak/` (override with `ALNITAK_HOME`): `config.json`, `notes/YYYY-MM-DD.md` and the undo log.

```json
{
  "language": "auto",
  "apps": { "My Editor": "code --new-window" },
  "folders": { "downloads": "D:\\Downloads" },
  "notes_dir": ""
}
```

## Development

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
```

Code layout: `intents.py` (language rules), `assistant.py` (actions), `platform_ops.py` (everything OS-specific), `i18n.py` (messages). To add a language, extend the word tables in `intents.py` and the messages in `i18n.py`.

## Roadmap

- v0.2: voice input with a push-to-talk key (`faster-whisper`), voice replies.
- v0.3: optional local LLM (Ollama) for sentences the rules do not understand.
- Later: tray icon, plugins, installers.

## License

Apache-2.0. See [LICENSE](LICENSE).

---

## Resumen en español

Alnitak es un asistente de escritorio de código abierto para Windows, Linux y macOS. Con órdenes cortas en español, inglés, francés, portugués o alemán abre aplicaciones y carpetas, organiza archivos por tipo (con vista previa, confirmación y opción de deshacer), toma notas en Markdown y ajusta el volumen. Todo corre localmente. La v0.1 usa texto; la voz llega en la v0.2.
