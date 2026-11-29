"""Find files by name in a few folders. Read-only."""

from __future__ import annotations

import os
from pathlib import Path

from .text import fold, words

SKIP_DIRS = {"node_modules", "__pycache__", "venv", "site-packages"}


def search(roots, query: str, limit: int = 8, max_scan: int = 30000, max_depth: int = 4) -> list:
    """Return up to ``limit`` files whose name contains every word of ``query``, newest first."""
    needles = words(fold(query))
    if not needles:
        return []
    found, scanned, seen = [], 0, set()
    for root in roots:
        root = Path(root)
        if not root.is_dir() or root.resolve() in seen:
            continue
        seen.add(root.resolve())
        base_depth = len(root.parts)
        for directory, subdirs, files in os.walk(root):
            depth = len(Path(directory).parts) - base_depth
            subdirs[:] = [d for d in subdirs
                          if not d.startswith(".") and d not in SKIP_DIRS and depth < max_depth]
            for name in files:
                scanned += 1
                if scanned > max_scan:
                    break
                if name.startswith("."):
                    continue
                lowered = fold(name)
                if all(needle in lowered for needle in needles):
                    found.append(Path(directory) / name)
            if scanned > max_scan:
                break

    def modified(path: Path) -> float:
        try:
            return path.stat().st_mtime
        except OSError:
            return 0.0

    return sorted(found, key=modified, reverse=True)[:limit]
