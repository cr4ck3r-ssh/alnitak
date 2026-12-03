"""Command-line entry point: interactive loop, one-shot command, voice mode or HUD."""

from __future__ import annotations

import argparse
import queue
import sys
import threading

from . import __version__, config
from .assistant import Assistant, ConsoleIO, banner
from .i18n import t
from .intents import LANGS
from .llm import DEFAULT_MODEL, DEFAULT_URL, LLMError, OllamaClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="alnitak", description="Alnitak desktop assistant")
    parser.add_argument("command", nargs="*", help="a single command to run, then exit")
    parser.add_argument("--version", action="version", version=f"alnitak {__version__}")
    parser.add_argument("--lang", choices=LANGS, help="force the reply language")
    parser.add_argument("--add-app", nargs=2, metavar=("NAME", "COMMAND"),
                        help="register an application the assistant may open")
    parser.add_argument("--list-apps", action="store_true", help="list detected applications")
    llm = parser.add_argument_group("local LLM (optional, needs Ollama running on this computer)")
    llm.add_argument("--llm", action="store_true",
                     help="understand free-form sentences with a local model")
    llm.add_argument("--llm-model", metavar="MODEL",
                     help=f"which Ollama model to use (default {DEFAULT_MODEL}); implies --llm")
    llm.add_argument("--llm-check", action="store_true", help="test the connection to Ollama")
    hud = parser.add_argument_group("HUD")
    hud.add_argument("--hud", action="store_true",
                     help="open the animated holographic window (add --voice to talk to it)")
    hud.add_argument("--solid", action="store_true",
                     help="opaque background instead of a floating sphere (Windows)")
    voice = parser.add_argument_group("voice (needs: pip install -e \".[voice]\")")
    voice.add_argument("--voice", action="store_true", help="push-to-talk voice mode")
    voice.add_argument("--key", default="f9", help="hold this key to talk (default: f9)")
    voice.add_argument("--model", default="base",
                       help="Whisper model: tiny, base, small, medium (default: base)")
    voice.add_argument("--no-speak", action="store_true", help="do not speak replies aloud")
    voice.add_argument("--enter-to-talk", action="store_true",
                       help="use Enter to start/stop recording instead of a global hotkey")
    voice.add_argument("--list-mics", action="store_true", help="list input devices and exit")
    wake = parser.add_argument_group("wake word (hands-free; the microphone listens continuously)")
    wake.add_argument("--wake", action="store_true",
                      help='say "Alnitak, <command>" without pressing a key (implies --voice)')
    wake.add_argument("--wake-word", metavar="WORD",
                      help="another wake word, 3 to 20 letters (default: alnitak)")
    wake.add_argument("--wake-sensitivity", type=float, default=1.0, metavar="X",
                      help="0.5 = needs louder speech, 2 = picks up quiet speech (default 1)")
    return parser


def _llm_client(cfg, args):
    settings = dict(cfg.llm)
    if args.llm or args.llm_model:
        settings["enabled"] = True
        if args.llm_model:
            settings["model"] = args.llm_model
    if not settings.get("enabled"):
        return None
    return OllamaClient(str(settings.get("url", DEFAULT_URL)),
                        str(settings.get("model", DEFAULT_MODEL)),
                        float(settings.get("timeout", 90)))


def _make_assistant(cfg, args, io):
    return Assistant(cfg, io, llm=_llm_client(cfg, args))


def _llm_check(cfg, args) -> int:
    settings = dict(cfg.llm)
    client = OllamaClient(str(settings.get("url", DEFAULT_URL)),
                          args.llm_model or str(settings.get("model", DEFAULT_MODEL)),
                          float(settings.get("timeout", 90)))
    names = client.models()
    listing = ", ".join(names) or "none"
    print(f"Ollama answers at {client.url}. Installed models: {listing}")
    if not any(n == client.model or n.split(":")[0] == client.model for n in names):
        print(f"Model '{client.model}' is not installed. Install it with: "
              f"ollama pull {client.model}")
        return 1
    print(f"Ready: model '{client.model}'. Try: alnitak --llm 'I need to call Ana in ten minutes'")
    return 0


def _make_voice_io(args, button_ok: bool = False):
    """``button_ok``: the HUD can offer its ● button, so a missing global hotkey (Wayland, no
    Input Monitoring permission on macOS) falls back to the button instead of failing."""
    from . import voice

    voice.require("sounddevice", "numpy", "faster_whisper")
    if not args.no_speak:
        voice.require("pyttsx3")
    if args.enter_to_talk:
        talk = voice.EnterTalk()
    elif button_ok and not voice.global_hotkeys_available():
        talk = voice.ButtonTalk()
    else:
        try:
            voice.require("pynput")
            talk = voice.HotkeyTalk(args.key)
        except ValueError:
            raise  # an unknown key name is the person's mistake: say so
        except Exception as exc:  # noqa: BLE001 - pynput cannot hook keys on this system
            if not button_ok:
                raise
            print(f"global talk key unavailable, using the button: {exc!r}", file=sys.stderr)
            talk = voice.ButtonTalk()
    speaker = None if args.no_speak else voice.Speaker()
    return voice.VoiceIO(talk, voice.Transcriber(args.model), speaker)


def _start_wake(cfg, args, voice_io, assistant, commands, window=None):
    """Start the always-on listener and connect it to the command queue (and the HUD)."""
    from . import wake as wake_module

    word = (args.wake_word or cfg.wake_word or wake_module.DEFAULT_WORD).strip().lower()
    if not wake_module.valid_word(word):
        raise ValueError("the wake word must be 3 to 20 letters")

    def on_command(text: str) -> None:
        if window is not None:
            window.post("text", f"> {text}")
        commands.put(text)

    def on_event(kind: str, text: str = "") -> None:
        if kind == "ack":
            # Visual only. Speaking "Yes?" muted the microphone exactly while the person went on
            # with the command ("Alnitak, ... open the calculator"), so the command was lost.
            if window is not None:
                window.post("state", "listening")
                window.post("text", t("wake_ack", assistant.lang))
            else:
                print(t("wake_ack", assistant.lang))
        elif kind == "followup_end" and window is not None:
            window.post("state", "idle")
        elif kind == "limit":
            assistant.say("wake_limit")
        elif kind in ("paused", "resumed") and window is not None:
            window.post("mic", "paused" if kind == "paused" else "on")

    listener = wake_module.WakeListener(
        voice_io.transcriber, on_command, on_event, word=word, speaker=voice_io.speaker,
        lang=lambda: assistant.lang, sensitivity=args.wake_sensitivity)
    listener.key_name = voice_io.talk.key_name
    assistant.wake_control = listener
    previous = voice_io.talk.on_state

    def on_talk_state(state: str) -> None:
        if previous:
            previous(state)
        if state == "listening":  # the physical key: resumes a paused listener, mutes it meanwhile
            listener.resume()
            listener.suspend(True)
        elif state == "thinking":
            listener.suspend(False)

    voice_io.talk.on_state = on_talk_state
    listener.start()
    if window is not None:
        window.wake_word = word
        window.post("armed", True)
    return listener


def _check_wake(args) -> None:
    if args.wake:
        if args.enter_to_talk:
            raise ValueError("--wake needs the global talk key: confirmations and resuming "
                             "after 'stop listening' must be done with a physical key")
        args.voice = True


def _run_voice(cfg, args) -> int:
    from . import voice

    io = _make_voice_io(args)
    assistant = _make_assistant(cfg, args, io)
    io.bind(assistant)
    print(banner(assistant.lang))
    print("The first run downloads the speech model (needs internet once).")
    if not args.wake:
        voice.run(assistant, io)
        return 0

    commands = queue.Queue()
    threading.Thread(target=io.pump, args=(commands.put,), daemon=True).start()
    listener = _start_wake(cfg, args, io, assistant, commands)
    print(f"Wake word active: say '{listener.word.capitalize()}, <command>'. The microphone is "
          f"listening continuously (nothing is stored). Say 'stop listening' to pause, hold "
          f"{io.talk.key_name} to talk or to resume. Ctrl+C quits.")
    try:
        while True:
            try:
                text = commands.get(timeout=0.3)
            except queue.Empty:
                continue
            print(f"> {text}")
            if not assistant.handle(text):
                break
    except KeyboardInterrupt:
        pass
    finally:
        listener.stop()
        io.drain()
        assistant.close()
    return 0


MODEL_SIZES = {"tiny": "75 MB", "base": "145 MB", "small": "485 MB", "medium": "1.5 GB"}


def _preload_speech(voice_io, window, assistant, args) -> None:
    """Load Whisper in the background so the first command does not freeze for minutes."""
    transcriber = voice_io.transcriber
    downloaded = []

    def on_download() -> None:
        downloaded.append(True)
        window.post("state", "thinking")
        window.post("text", t("model_downloading", assistant.lang,
                              size=MODEL_SIZES.get(transcriber.model_size, "?")))

    try:
        transcriber.preload(on_download)
    except Exception as exc:  # noqa: BLE001 - no internet, disk full...: keep typing working
        import traceback

        print(f"speech model: {exc!r}", file=sys.stderr)
        traceback.print_exc()
        window.post("state", "idle")
        window.post("text", t("model_failed", assistant.lang, error=type(exc).__name__))
        return
    if downloaded:
        window.post("state", "idle")
        window.post("text", t("model_ready", assistant.lang,
                              hotkey=voice_io.talk.key_name.upper()))


def _hotkey_class():
    from .voice import HotkeyTalk

    return HotkeyTalk


def _run_hud(cfg, args, on_settings=None, notice=None) -> int:
    from . import hud as hud_module

    commands = queue.Queue()
    window = hud_module.Hud(on_command=commands.put, on_close=lambda: commands.put(None),
                            solid=args.solid, on_settings=on_settings)
    voice_io = _make_voice_io(args, button_ok=True) if args.voice else None
    io = hud_module.GuiIO(window, voice_io)
    assistant = _make_assistant(cfg, args, io)
    window.lang = lambda: assistant.lang
    listener = None

    def worker() -> None:
        while True:
            text = commands.get()
            if text is None:
                break
            window.post("state", "thinking")
            keep_going = assistant.handle(text)
            window.post("state", "idle")
            if not keep_going:
                window.post("quit")
                break

    threading.Thread(target=worker, daemon=True).start()
    if voice_io is not None:
        voice_io.bind(assistant)
        voice_io.talk.on_state = lambda state: window.post("state", state)
        if hasattr(voice_io.talk, "begin"):  # the ● button: hold it with the mouse to talk
            window.enable_talk_button(voice_io.talk.begin, voice_io.talk.end)
            if not isinstance(voice_io.talk, _hotkey_class()):
                def notice(language):  # no global key here: point at the button
                    return f"{banner(language)}\n{t('talk_hint', language, hotkey='●')}"

        def heard(text: str) -> None:
            window.post("text", f"> {text}")
            commands.put(text)

        threading.Thread(target=voice_io.pump, args=(heard,), daemon=True).start()
        if args.wake:
            listener = _start_wake(cfg, args, voice_io, assistant, commands, window)
            window.post("mic", "on")
        window.level_source = lambda: max(
            getattr(voice_io.talk, "level", 0.0), listener.level if listener else 0.0)
    if callable(notice):
        notice = notice(assistant.lang)
    window.post("text", notice or banner(assistant.lang))
    if voice_io is not None:
        threading.Thread(target=_preload_speech, args=(voice_io, window, assistant, args),
                         daemon=True).start()
    window.run()
    if listener is not None:
        listener.stop()
    assistant.close()
    return 0


def _list_mics() -> int:
    from . import voice

    voice.require("sounddevice")
    import sounddevice as sd

    for index, device in enumerate(sd.query_devices()):
        if device["max_input_channels"] > 0:
            print(f"{index}: {device['name']}")
    return 0


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    cfg = config.load()
    if args.lang:
        cfg.language = args.lang

    if args.add_app:
        name, command = args.add_app
        cfg.apps[name] = command
        config.save(cfg)
        print(f"Saved: {name} -> {command}")
        return 0

    try:
        _check_wake(args)
    except ValueError as exc:
        print(f"Could not start: {exc}", file=sys.stderr)
        return 1

    if args.list_mics or args.voice or args.hud:
        from .voice import MissingVoiceDeps

        try:
            if args.list_mics:
                return _list_mics()
            return _run_hud(cfg, args) if args.hud else _run_voice(cfg, args)
        except (MissingVoiceDeps, ValueError, OSError, ImportError, LLMError) as exc:
            print(f"Could not start: {exc}", file=sys.stderr)
            return 1

    try:
        if args.llm_check:
            return _llm_check(cfg, args)
        assistant = _make_assistant(cfg, args, ConsoleIO())
    except LLMError as exc:
        print(f"Local model problem: {exc}", file=sys.stderr)
        return 1

    if args.list_apps:
        names = sorted({entry.name for entry in assistant.catalog.values()} | set(cfg.apps))
        print("\n".join(names))
        return 0

    if args.command:
        assistant.handle(" ".join(args.command))
        return 0

    print(banner(assistant.lang))
    while True:
        try:
            line = input("alnitak> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not assistant.handle(line):
            break
    assistant.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
