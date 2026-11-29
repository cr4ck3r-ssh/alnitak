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
    return parser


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
