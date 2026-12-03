"""Desktop launcher: open Alnitak with a double click, no terminal.

The settings come from the Settings window (saved in config.json) instead of command-line flags.
Only one copy runs at a time, so two microphones listeners or two talk-key hooks never compete.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

from . import config
from .i18n import system_lang, t
from .intents import LANGS

LOG_NAME = "app.log"


class SingleInstance:
    """An exclusive lock on a file in the Alnitak folder, released when the process ends."""

    def __init__(self, path: Path):
        self.path, self._fd = path, None

    def acquire(self) -> bool:
        config.ensure_private_dir(self.path.parent)
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self._fd = fd
        return True

    def release(self) -> None:
        if self._fd is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                os.lseek(self._fd, 0, os.SEEK_SET)
                msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(self._fd, fcntl.LOCK_UN)
        except OSError:
            pass
        os.close(self._fd)
        self._fd = None


def startup_args(cfg: config.Config):
    """The same options the command line would build, taken from the saved settings."""
    from .cli import build_parser

    startup = config.clean_startup(cfg.startup)
    args = build_parser().parse_args([])
    args.hud = True
    args.voice = startup["voice"] or startup["wake"]
    args.wake = startup["wake"]
    args.key = startup["talk_key"]
    args.model = startup["whisper_model"]
    args.no_speak = not startup["speak"]
    args.wake_sensitivity = startup["wake_sensitivity"]
    args.solid = startup["solid"]
    args.enter_to_talk = False  # the wake word needs the physical key; Enter is the text box here
    return args


def missing_voice_modules(speak: bool) -> list:
    """Voice packages that are not installed (found without importing them, so startup is fast)."""
    modules = ["sounddevice", "numpy", "faster_whisper", "pynput"] + (["pyttsx3"] if speak else [])
    return [name for name in modules if importlib.util.find_spec(name) is None]


def relaunch_command() -> list:
    """How to start this app again: the frozen .exe, or this Python without a console window."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    python = Path(sys.executable)
    windowless = python.with_name("pythonw.exe")
    if os.name == "nt" and python.name.lower() == "python.exe" and windowless.exists():
        python = windowless
    return [str(python), "-m", "alnitak.app"]


def _quiet_streams() -> None:
    """A windowless process has no console: send stray output to a private log, not to None."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")  # lives as long as the process
    if sys.stderr is None:
        path = config.home_dir() / LOG_NAME
        config.write_private(path, "")
        sys.stderr = open(path, "a", encoding="utf-8", buffering=1)  # line by line: survives a kill


def _message(title: str, text: str, error: bool = False) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        (messagebox.showerror if error else messagebox.showinfo)(title, text, parent=root)
        root.destroy()
    except Exception:  # noqa: BLE001 - no display at all: the log is the last resort
        print(text, file=sys.stderr)


def main(argv=None) -> int:
    _quiet_streams()
    cfg = config.load()
    lang = cfg.language if cfg.language in LANGS else system_lang()
    lock = SingleInstance(config.home_dir() / "app.lock")
    if not lock.acquire():
        _message("Alnitak", t("already_running", lang))
        return 0

    restart = []
    try:
        from .assistant import banner
        from .cli import _run_hud
        from .settings_window import SettingsWindow

        args = startup_args(cfg)
        missing = missing_voice_modules(not args.no_speak) if args.voice else []
        if missing:
            args.voice = args.wake = False
            reason = ", ".join(missing)

            def notice(language):
                return t("voice_unavailable", language, reason=reason)
        elif args.voice:
            def notice(language):
                return f"{banner(language)}\n{t('talk_hint', language, hotkey=args.key.upper())}"
        else:
            notice = None

        def on_settings(hud) -> None:
            def saved(_cfg) -> None:
                restart.append(True)
                hud.close()

            SettingsWindow(hud.root, cfg, hud.lang(), saved, fonts=hud.fonts)

        _run_hud(cfg, args, on_settings=on_settings, notice=notice)
    except Exception as exc:  # noqa: BLE001 - shown to the person instead of a silent exit
        print(f"start failed: {exc!r}", file=sys.stderr)
        _message("Alnitak", t("start_failed", lang, error=exc), error=True)
        return 1
    finally:
        lock.release()
    if restart:
        subprocess.Popen(relaunch_command(), close_fds=True)  # noqa: S603 - fixed argv, no shell
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
