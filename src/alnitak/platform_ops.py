"""Everything that differs between Windows, macOS and Linux lives here."""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
import webbrowser
from dataclasses import dataclass
from pathlib import Path

from .text import fold

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")


@dataclass(frozen=True)
class AppEntry:
    name: str  # display name
    kind: str  # lnk | desktop | app | cmd | builtin
    target: str


# ---------------------------------------------------------------- folders

def user_folder(key: str) -> Path:
    home = Path.home()
    names = {"downloads": "Downloads", "desktop": "Desktop", "documents": "Documents"}
    if IS_WIN and key in ("desktop", "documents"):
        try:
            import ctypes

            buf = ctypes.create_unicode_buffer(260)
            csidl = 0x10 if key == "desktop" else 0x05
            if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) == 0:
                return Path(buf.value)
        except Exception:  # noqa: BLE001 - fall back to the plain home path
            pass
    if IS_LINUX:
        variable = {"downloads": "XDG_DOWNLOAD_DIR", "desktop": "XDG_DESKTOP_DIR",
                    "documents": "XDG_DOCUMENTS_DIR"}[key]
        config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config") / "user-dirs.dirs"
        try:
            for line in config.read_text(encoding="utf-8").splitlines():
                if line.startswith(variable + "="):
                    value = line.split("=", 1)[1].strip().strip('"')
                    return Path(value.replace("$HOME", str(home)))
        except OSError:
            pass
    return home / names[key]


RISKY_EXTENSIONS = {".exe", ".msi", ".bat", ".cmd", ".com", ".scr", ".ps1", ".psm1", ".vbs",
                    ".vbe", ".js", ".jse", ".wsf", ".jar", ".sh", ".command", ".app", ".appimage",
                    ".pkg", ".dmg", ".deb", ".rpm", ".lnk", ".reg", ".dll", ".py", ".apk"}


def is_risky_file(path: Path) -> bool:
    """Programs and scripts are never launched through a search result."""
    return path.suffix.lower() in RISKY_EXTENSIONS


def open_url(url: str) -> None:
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("only http and https addresses can be opened")
    webbrowser.open(url)


def open_path(path: Path) -> None:
    if IS_WIN:
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif IS_MAC:
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)


# ------------------------------------------------------------------- apps

BUILTIN_ALIASES = {
    "calculator": ["calculadora", "calculator", "calculatrice", "rechner", "taschenrechner"],
    "notepad": ["bloc de notas", "notepad", "editor de texto", "text editor", "bloc notes",
                "editeur de texte", "bloco de notas", "texteditor"],
    "browser": ["navegador", "browser", "navigateur", "webbrowser"],
}


def launch_builtin(key: str) -> None:
    if key == "browser":
        webbrowser.open("about:blank")
        return
    if IS_WIN:
        command = {"calculator": ["calc.exe"], "notepad": ["notepad.exe"]}[key]
    elif IS_MAC:
        command = ["open", "-a", {"calculator": "Calculator", "notepad": "TextEdit"}[key]]
    else:
        candidates = {
            "calculator": ["gnome-calculator", "kcalc", "galculator", "mate-calc", "xcalc"],
            "notepad": ["gnome-text-editor", "gedit", "kate", "mousepad", "xed", "pluma"],
        }[key]
        found = next((c for c in candidates if shutil.which(c)), None)
        if not found:
            raise OSError("no matching program is installed")
        command = [found]
    subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _desktop_entry(path: Path):
    name = exec_line = None
    hidden = False
    in_main = False
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return None
    for line in lines:
        line = line.strip()
        if line.startswith("["):
            in_main = line == "[Desktop Entry]"
        elif in_main and line.startswith("Name=") and name is None:
            name = line[5:]
        elif in_main and line.startswith("Exec=") and exec_line is None:
            exec_line = line[5:]
        elif in_main and line in ("NoDisplay=true", "Hidden=true"):
            hidden = True
    if hidden or not name or not exec_line:
        return None
    return name


def discover_apps() -> dict:
    """Index of installed applications, keyed by accent-folded name."""
    found = {}

    def add(name: str, kind: str, target: str) -> None:
        low = fold(name)
        if low and low not in found and "uninstall" not in low and "desinstal" not in low:
            found[low] = AppEntry(name, kind, target)

    if IS_WIN:
        roots = [
            Path(os.environ.get("ProgramData", "")) / "Microsoft/Windows/Start Menu/Programs",
            Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        ]
        for root in roots:
            if root.is_dir():
                for shortcut in root.rglob("*.lnk"):
                    add(shortcut.stem, "lnk", str(shortcut))
    elif IS_MAC:
        for root in ("/Applications", "/System/Applications", "/System/Applications/Utilities",
                     str(Path.home() / "Applications")):
            base = Path(root)
            if base.is_dir():
                for bundle in base.glob("*.app"):
                    add(bundle.stem, "app", str(bundle))
    else:
        roots = [Path("/usr/share/applications"), Path("/usr/local/share/applications"),
                 Path.home() / ".local/share/applications",
                 Path("/var/lib/flatpak/exports/share/applications"),
                 Path.home() / ".local/share/flatpak/exports/share/applications"]
        for root in roots:
            if root.is_dir():
                for desktop in root.glob("*.desktop"):
                    display = _desktop_entry(desktop)
                    if display:
                        add(display, "desktop", str(desktop))
    return found


def _exec_from_desktop(path: Path) -> list:
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("Exec="):
            cleaned = re.sub(r"%[a-zA-Z]", "", line[5:]).strip()
            return shlex.split(cleaned)
    raise OSError("no Exec line in desktop file")


def launch(entry: AppEntry) -> None:
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if entry.kind == "builtin":
        launch_builtin(entry.target)
    elif entry.kind == "lnk":
        os.startfile(entry.target)  # type: ignore[attr-defined]
    elif entry.kind == "app":
        subprocess.Popen(["open", entry.target])
    elif entry.kind == "desktop":
        if shutil.which("gtk-launch"):
            subprocess.Popen(["gtk-launch", Path(entry.target).name], **quiet)
        else:
            subprocess.Popen(_exec_from_desktop(Path(entry.target)), **quiet)
    elif entry.kind == "cmd":
        subprocess.Popen(shlex.split(entry.target, posix=not IS_WIN), **quiet)
    else:
        raise OSError(f"unknown launcher kind: {entry.kind}")


# ----------------------------------------------------------------- volume

def _run(command: list) -> None:
    subprocess.run(command, check=True, timeout=10, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


def volume(action: str) -> None:
    """action: up | down | mute (mute toggles)."""
    if IS_WIN:
        import ctypes

        key = {"up": 0xAF, "down": 0xAE, "mute": 0xAD}[action]
        presses = 1 if action == "mute" else 5  # each press moves 2%
        for _ in range(presses):
            ctypes.windll.user32.keybd_event(key, 0, 0, 0)
            ctypes.windll.user32.keybd_event(key, 0, 2, 0)
    elif IS_MAC:
        script = {
            "up": "set volume output volume ((output volume of (get volume settings)) + 10)",
            "down": "set volume output volume ((output volume of (get volume settings)) - 10)",
            "mute": "set volume output muted (not (output muted of (get volume settings)))",
        }[action]
        _run(["osascript", "-e", script])
    elif shutil.which("pactl"):
        if action == "mute":
            _run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"])
        else:
            change = "+10%" if action == "up" else "-10%"
            _run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", change])
    elif shutil.which("amixer"):
        step = {"up": "10%+", "down": "10%-", "mute": "toggle"}[action]
        _run(["amixer", "-q", "sset", "Master", step])
    else:
        raise OSError("neither pactl nor amixer is available")
