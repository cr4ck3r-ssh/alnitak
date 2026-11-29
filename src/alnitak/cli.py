"""Command-line entry point: interactive loop or one-shot command."""

from __future__ import annotations

import argparse
import sys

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


def _run_voice(cfg, args) -> int:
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
    io = voice.VoiceIO(talk, voice.Transcriber(args.model), speaker)
    assistant = Assistant(cfg, io)
    io.bind(assistant)
    print(banner(assistant.lang))
    print("The first run downloads the speech model (needs internet once).")
    voice.run(assistant, io)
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

    if args.list_mics or args.voice:
        from .voice import MissingVoiceDeps

        try:
            return _list_mics() if args.list_mics else _run_voice(cfg, args)
        except (MissingVoiceDeps, ValueError, OSError) as exc:
            print(f"Voice mode error: {exc}", file=sys.stderr)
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
