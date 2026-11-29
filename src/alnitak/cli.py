"""Command-line entry point: interactive loop, one-shot command, voice mode or HUD."""

from __future__ import annotations

import argparse
import queue
import sys
import threading

from . import __version__, config
from .assistant import Assistant, ConsoleIO, banner
from .intents import LANGS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="alnitak", description="Alnitak desktop assistant")
    parser.add_argument("command", nargs="*", help="a single command to run, then exit")
    parser.add_argument("--version", action="version", version=f"alnitak {__version__}")
    parser.add_argument("--lang", choices=LANGS, help="force the reply language")
    parser.add_argument("--add-app", nargs=2, metavar=("NAME", "COMMAND"),
                        help="register an application the assistant may open")
    parser.add_argument("--list-apps", action="store_true", help="list detected applications")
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
    return parser


def _make_voice_io(args):
    from . import voice

    voice.require("sounddevice", "numpy", "faster_whisper")
    if not args.no_speak:
        voice.require("pyttsx3")
    if args.enter_to_talk:
        talk = voice.EnterTalk()
    else:
        voice.require("pynput")
        talk = voice.HotkeyTalk(args.key)
    speaker = None if args.no_speak else voice.Speaker()
    return voice.VoiceIO(talk, voice.Transcriber(args.model), speaker)


def _run_voice(cfg, args) -> int:
    from . import voice

    io = _make_voice_io(args)
    assistant = Assistant(cfg, io)
    io.bind(assistant)
    print(banner(assistant.lang))
    print("The first run downloads the speech model (needs internet once).")
    voice.run(assistant, io)
    return 0


def _run_hud(cfg, args) -> int:
    from . import hud as hud_module

    commands = queue.Queue()
    window = hud_module.Hud(on_command=commands.put, on_close=lambda: commands.put(None),
                            solid=args.solid)
    voice_io = _make_voice_io(args) if args.voice else None
    io = hud_module.GuiIO(window, voice_io)
    assistant = Assistant(cfg, io)
    window.lang = lambda: assistant.lang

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

        def heard(text: str) -> None:
            window.post("text", f"> {text}")
            commands.put(text)

        threading.Thread(target=voice_io.pump, args=(heard,), daemon=True).start()
    window.post("text", banner(assistant.lang))
    window.run()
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

    if args.list_mics or args.voice or args.hud:
        from .voice import MissingVoiceDeps

        try:
            if args.list_mics:
                return _list_mics()
            return _run_hud(cfg, args) if args.hud else _run_voice(cfg, args)
        except (MissingVoiceDeps, ValueError, OSError, ImportError) as exc:
            print(f"Could not start: {exc}", file=sys.stderr)
            return 1

    assistant = Assistant(cfg, ConsoleIO())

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
