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
        try:
            config.ensure_private_dir(self.path.parent)
            fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        except OSError as exc:
            # The lock is a convenience (no two talk-key hooks), not a security boundary: a lock
            # that cannot even be opened must not keep the person from using the app.
            print(f"single-instance lock unavailable: {exc!r}", file=sys.stderr)
            return True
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
    """Voice packages that are not installed (found without importing them, so startup is fast).
    pynput is optional: without it the HUD's ● button is used instead of the global key."""
    modules = ["sounddevice", "numpy", "faster_whisper"] + (["pyttsx3"] if speak else [])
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


def selftest(report: Path) -> int:
    """Import everything the frozen app loads late, so CI catches a module PyInstaller missed
    (the first build lacked ``yaml``: the speech model could not download). Writes one line per
    check to ``report`` and returns 0 only when all of them pass. Opens no window."""
    checks = {
        "tkinter": lambda: __import__("tkinter"),
        "hud": lambda: __import__("alnitak.hud"),
        "numpy": lambda: __import__("numpy"),
        "sounddevice (PortAudio)": _check_portaudio,
        "ctranslate2": lambda: __import__("ctranslate2"),
        "faster_whisper": lambda: __import__("faster_whisper"),
        "model download": _check_model_download,
        "text to speech": _check_speech_driver,
        "pynput keyboard": lambda: __import__("pynput.keyboard"),
        "icon": lambda: (Path(__file__).resolve().parent / "assets" / "alnitak.ico").stat(),
    }
    lines, failed = [], 0
    for name, check in checks.items():
        try:
            check()
            lines.append(f"ok   {name}")
        except Exception as exc:  # noqa: BLE001 - reported, not raised
            failed += 1
            lines.append(f"FAIL {name}: {exc!r}")
    try:
        # "x": create only. A crafted shortcut aiming --selftest at an existing document must
        # not be able to overwrite it.
        with open(report, "x", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    except OSError:
        return 2
    return 1 if failed else 0


def _check_portaudio() -> None:
    """PortAudio loads, and in a frozen app it is the bundled copy, not the system's."""
    import sounddevice

    bundle = getattr(sys, "_MEIPASS", None)
    library = str(getattr(sounddevice, "_libname", ""))
    if getattr(sys, "frozen", False) and bundle and not library.startswith(bundle):
        raise RuntimeError(f"PortAudio comes from outside the app: {library}")


def _check_speech_driver() -> None:
    """The text-to-speech driver of this system is bundled. On Linux it is only located, not
    imported: importing it loads the system's eSpeak, which the person may not have installed
    (replies are then shown but not read aloud)."""
    if sys.platform == "win32":
        __import__("pyttsx3.drivers.sapi5")
    elif sys.platform == "darwin":
        __import__("pyttsx3.drivers.nsss")
    elif importlib.util.find_spec("pyttsx3.drivers.espeak") is None:
        raise ModuleNotFoundError("pyttsx3.drivers.espeak")


def _check_model_download() -> None:
    """Run the download code path offline: "not cached" is fine, a missing module is not."""
    from faster_whisper.utils import download_model

    try:
        download_model("tiny", local_files_only=True)
    except (ImportError, NameError, AttributeError):
        raise
    except Exception:  # noqa: BLE001 - the model is simply not on this machine
        pass


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == "--selftest":
        return selftest(Path(argv[1]))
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
