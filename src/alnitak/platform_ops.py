"""Everything that differs between Windows, macOS and Linux lives here."""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
import time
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


SAFE_OPEN_EXTENSIONS = {
    ".pdf", ".txt", ".md", ".rtf", ".csv", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".odt", ".ods", ".odp", ".epub", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".heic",
    ".tiff", ".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".mp4", ".mkv", ".avi", ".mov",
    ".webm", ".zip",
}


def is_risky_file(path: Path) -> bool:
    """True unless the file is a plain document, image, audio, video or archive.

    This is an allow-list on purpose: a block-list always misses something (.url, .hta, .msc,
    .cpl, .chm, macro-enabled Office files, .iso, .svg with scripts, ...). Anything not listed
    is never launched from a search result.
    """
    return path.suffix.lower() not in SAFE_OPEN_EXTENSIONS


def open_url(url: str) -> None:
    from urllib.parse import urlsplit

    if len(url) > 2000 or any(ch.isspace() or ord(ch) < 32 or ch == "\\" for ch in url):
        raise ValueError("that address contains characters I will not open")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or "@" in parts.netloc:
        raise ValueError("only plain http and https addresses can be opened")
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
    "browser": ["navegador", "browser", "navigateur", "webbrowser", "navigator", "web browser",
                "navegador web", "navegador de internet"],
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


# -------------------------------------------------------------- clipboard

_CLIP_TOOLS_GET = [["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"],
                   ["xsel", "--clipboard", "--output"]]
_CLIP_TOOLS_SET = [["wl-copy"], ["xclip", "-selection", "clipboard", "-i"],
                   ["xsel", "--clipboard", "--input"]]


def _win_clipboard_api():
    import ctypes
    from ctypes import wintypes

    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = ctypes.c_void_p
    user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalSize.argtypes = [ctypes.c_void_p]
    kernel32.GlobalSize.restype = ctypes.c_size_t
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    return user32, kernel32


def _win_open_clipboard(user32) -> None:
    for _ in range(10):  # another program may hold it for a moment
        if user32.OpenClipboard(None):
            return
        time.sleep(0.05)
    raise OSError("the clipboard is busy")


def clipboard_get() -> str:
    if IS_WIN:
        import ctypes

        user32, kernel32 = _win_clipboard_api()
        _win_open_clipboard(user32)
        try:
            handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
            if not handle:
                return ""
            pointer = kernel32.GlobalLock(handle)
            try:
                # Never trust the terminating NUL: read at most the size of the block.
                limit = min(kernel32.GlobalSize(handle) // 2, 1_000_000)
                return ctypes.wstring_at(pointer, limit).split("\0", 1)[0]
            finally:
                kernel32.GlobalUnlock(handle)
        finally:
            user32.CloseClipboard()
    if IS_MAC:
        return subprocess.run(["pbpaste"], capture_output=True, timeout=5).stdout.decode(
            "utf-8", "replace")
    for command in _CLIP_TOOLS_GET:
        if shutil.which(command[0]):
            result = subprocess.run(command, capture_output=True, timeout=5)
            return result.stdout.decode("utf-8", "replace")
    raise OSError("install wl-clipboard, xclip or xsel to use the clipboard")


def clipboard_set(text: str) -> None:
    if IS_WIN:
        import ctypes

        user32, kernel32 = _win_clipboard_api()
        data = (text + "\0").encode("utf-16-le")
        _win_open_clipboard(user32)
        try:
            user32.EmptyClipboard()
            if not text:
                return
            handle = kernel32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
            pointer = kernel32.GlobalLock(handle)
            ctypes.memmove(pointer, data, len(data))
            kernel32.GlobalUnlock(handle)
            if not user32.SetClipboardData(13, handle):
                raise OSError("could not write to the clipboard")
        finally:
            user32.CloseClipboard()
        return
    if IS_MAC:
        subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True, timeout=5)
        return
    for command in _CLIP_TOOLS_SET:
        if shutil.which(command[0]):
            subprocess.run(command, input=text.encode("utf-8"), check=True, timeout=5)
            return
    raise OSError("install wl-clipboard, xclip or xsel to use the clipboard")


# ---------------------------------------------------------------- windows

def _win_user32():
    from ctypes import wintypes
    import ctypes

    u = ctypes.windll.user32
    u.IsWindowVisible.argtypes = [wintypes.HWND]
    u.IsIconic.argtypes = [wintypes.HWND]
    u.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    u.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    u.GetWindow.restype = wintypes.HWND
    u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                               ctypes.c_int, ctypes.c_int, wintypes.UINT]
    u.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    u.MonitorFromWindow.restype = wintypes.HANDLE
    return u


def _win_target_window():
    """Topmost normal window that is not Alnitak's own (so typing in the HUD does not hit it)."""
    import ctypes
    from ctypes import wintypes

    user32 = _win_user32()
    own = os.getpid()
    skip_classes = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
                    "Windows.UI.Core.CoreWindow", "XamlExplorerHostIslandWindow"}
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == own or user32.GetWindowTextLengthW(hwnd) == 0:
            return True
        if user32.GetWindow(hwnd, 4):  # GW_OWNER: dialogs belong to their parent window
            return True
        if user32.GetWindowLongW(hwnd, -20) & 0x80:  # WS_EX_TOOLWINDOW
            return True
        cloaked = ctypes.c_int(0)
        try:
            if ctypes.windll.dwmapi.DwmGetWindowAttribute(
                    hwnd, 14, ctypes.byref(cloaked), 4) == 0 and cloaked.value:
                return True
        except OSError:
            pass
        name = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, name, 256)
        if name.value in skip_classes:
            return True
        found.append(hwnd)
        return False

    user32.EnumWindows(visit, 0)
    return found[0] if found else None


def _win_keys(*virtual_keys: int) -> None:
    import ctypes

    keybd = ctypes.windll.user32.keybd_event
    for key in virtual_keys:
        keybd(key, 0, 0, 0)
        time.sleep(0.03)
    for key in reversed(virtual_keys):
        keybd(key, 0, 2, 0)


def _win_snap(hwnd, side: str) -> None:
    import ctypes
    from ctypes import wintypes

    class MonitorInfo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    user32 = _win_user32()
    user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MonitorInfo)]
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    info = MonitorInfo()
    info.cbSize = ctypes.sizeof(MonitorInfo)
    user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(info))
    work = info.rcWork
    width = (work.right - work.left) // 2
    left = work.left if side == "left" else work.left + width
    user32.SetWindowPos(hwnd, None, left, work.top, width, work.bottom - work.top, 0x0014)


def _win_window_action(action: str) -> None:
    if action == "show_desktop":
        _win_keys(0x5B, 0x44)  # Win+D
        return
    if action == "switch":
        _win_keys(0x12, 0x09)  # Alt+Tab
        return
    hwnd = _win_target_window()
    if not hwnd:
        raise OSError("there is no window to act on")
    user32 = _win_user32()
    if action == "minimize":
        user32.ShowWindow(hwnd, 6)
    elif action == "maximize":
        user32.ShowWindow(hwnd, 3)
    elif action == "close":
        user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE: the app may ask to save first
    elif action in ("snap_left", "snap_right"):
        _win_snap(hwnd, action.split("_")[1])
    else:
        raise OSError(f"unknown window action: {action}")


def _linux_window_action(action: str) -> None:
    if os.environ.get("XDG_SESSION_TYPE") == "wayland":
        raise OSError("window control needs an X11 session (Wayland does not allow it)")
    xdotool, wmctrl = shutil.which("xdotool"), shutil.which("wmctrl")
    commands = {
        "show_desktop": (wmctrl, ["wmctrl", "-k", "on"]),
        "minimize": (xdotool, ["xdotool", "getactivewindow", "windowminimize"]),
        "maximize": (wmctrl, ["wmctrl", "-r", ":ACTIVE:", "-b",
                              "add,maximized_vert,maximized_horz"]),
        "close": (wmctrl, ["wmctrl", "-c", ":ACTIVE:"]),
        "switch": (xdotool, ["xdotool", "key", "alt+Tab"]),
        "snap_left": (xdotool, ["xdotool", "key", "super+Left"]),
        "snap_right": (xdotool, ["xdotool", "key", "super+Right"]),
    }
    tool, command = commands[action]
    if not tool:
        raise OSError(f"install {command[0]} to control windows (sudo apt install {command[0]})")
    _run(command)


def _mac_window_action(action: str) -> None:
    tell = 'tell application "System Events" to '
    scripts = {
        "minimize": tell + 'keystroke "m" using command down',
        "close": tell + 'keystroke "w" using command down',
        "switch": tell + 'keystroke "`" using command down',
        "show_desktop": tell + "key code 103",
        "maximize": tell + 'tell (first process whose frontmost is true) to click '
                    '(first button of window 1 whose subrole is "AXZoomButton")',
    }
    if action not in scripts:
        raise OSError("this window action is not supported on macOS")
    _run(["osascript", "-e", scripts[action]])


def window_action(action: str) -> None:
    """action: show_desktop | minimize | maximize | close | switch | snap_left | snap_right."""
    if IS_WIN:
        _win_window_action(action)
    elif IS_MAC:
        _mac_window_action(action)
    else:
        _linux_window_action(action)


def active_window_title() -> str:
    """Title of the window a window action would hit; empty when unknown."""
    try:
        if IS_WIN:
            import ctypes

            hwnd = _win_target_window()
            if not hwnd:
                return ""
            buffer = ctypes.create_unicode_buffer(256)
            _win_user32().GetWindowTextW(hwnd, buffer, 256)
            return buffer.value
        if IS_MAC:
            script = ('tell application "System Events" to get name of first process '
                      "whose frontmost is true")
            return subprocess.run(["osascript", "-e", script], capture_output=True, timeout=5,
                                  text=True).stdout.strip()
        if shutil.which("xdotool"):
            return subprocess.run(["xdotool", "getactivewindow", "getwindowname"],
                                  capture_output=True, timeout=5, text=True).stdout.strip()
    except Exception:  # noqa: BLE001 - the title is only decoration for a confirmation
        pass
    return ""
