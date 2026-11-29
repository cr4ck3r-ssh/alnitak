"""Sort the files of one folder into subfolders by type. Never deletes anything."""

from __future__ import annotations

import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic", ".tiff"},
    "Documents": {".pdf", ".doc", ".docx", ".odt", ".txt", ".rtf", ".md", ".xls", ".xlsx",
                  ".csv", ".ppt", ".pptx", ".epub"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "Programs": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".appimage", ".apk"},
}
IN_PROGRESS = {".crdownload", ".part", ".tmp", ".download", ".partial", ".opdownload"}
SKIP_NAMES = {"desktop.ini", ".ds_store", "thumbs.db"}
SKIP_SUFFIXES = {".lnk", ".url", ".webloc", ".desktop"}


@dataclass(frozen=True)
class Move:
    src: Path
    dest: Path

    @property
    def category(self) -> str:
        return self.dest.parent.name


def _category(path: Path):
    suffix = path.suffix.lower()
    for name, extensions in CATEGORIES.items():
        if suffix in extensions:
            return name
    return None


def _free_name(dest: Path, taken: set) -> Path:
    candidate, n = dest, 1
    while candidate.exists() or candidate in taken:
        candidate = dest.with_name(f"{dest.stem} ({n}){dest.suffix}")
        n += 1
    return candidate


def plan(folder: Path, min_age: float = 120, now=None) -> list:
    """List the moves that would be made. Skips unknown types, shortcuts and recent files."""
    clock = now if now is not None else time.time()
    moves, taken = [], set()
    for item in sorted(folder.iterdir()):
        if not item.is_file() or item.is_symlink():
            continue
        lower = item.name.lower()
        if (lower in SKIP_NAMES or item.suffix.lower() in IN_PROGRESS | SKIP_SUFFIXES
                or lower.startswith(".")):
            continue
        category = _category(item)
        if category is None:
            continue
        try:
            if clock - item.stat().st_mtime < min_age:
                continue
        except OSError:
            continue
        target_dir = folder / category
        if target_dir.exists() and not target_dir.is_dir():
            continue
        dest = _free_name(target_dir / item.name, taken)
        taken.add(dest)
        moves.append(Move(item, dest))
    return moves


def apply(moves: list, log_path: Path) -> int:
    """Perform the moves and record them so they can be undone."""
    done = []
    for move in moves:
        move.dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(move.src), str(move.dest))
        done.append({"src": str(move.src), "dest": str(move.dest)})
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(done, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(done)


def undo(log_path: Path) -> int:
    try:
        entries = json.loads(log_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    restored = 0
    for entry in reversed(entries):
        src, dest = Path(entry["src"]), Path(entry["dest"])
        if dest.exists() and not src.exists():
            shutil.move(str(dest), str(src))
            restored += 1
            try:
                dest.parent.rmdir()  # removes the category folder only when empty
            except OSError:
                pass
    log_path.unlink(missing_ok=True)
    return restored
