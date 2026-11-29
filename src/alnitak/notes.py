"""Plain-Markdown notes, one file per day."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path


def _file_for(notes_dir: Path, when: datetime) -> Path:
    return notes_dir / f"{when:%Y-%m-%d}.md"


def add(notes_dir: Path, text: str, now=None) -> Path:
    when = now or datetime.now()
    notes_dir.mkdir(parents=True, exist_ok=True)
    path = _file_for(notes_dir, when)
    line = " ".join(text.split())
    header = f"# {when:%Y-%m-%d}\n\n" if not path.exists() else ""
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"{header}- {when:%H:%M} {line}\n")
    return path


def today(notes_dir: Path, now=None) -> list:
    path = _file_for(notes_dir, now or datetime.now())
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    return [line for line in lines if line.startswith("- ")]
