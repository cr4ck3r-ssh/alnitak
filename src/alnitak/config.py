"""User configuration, stored as JSON in ~/.alnitak (or $ALNITAK_HOME)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


def home_dir() -> Path:
    override = os.environ.get("ALNITAK_HOME")
    return Path(override) if override else Path.home() / ".alnitak"


def config_path() -> Path:
    return home_dir() / "config.json"


def ensure_private_dir(path: Path, force: bool = False) -> None:
    """Create ``path``; on POSIX make it owner-only when we created it (or ``force``)."""
    existed = path.exists()
    path.mkdir(parents=True, exist_ok=True)
    if os.name == "posix" and (force or not existed):
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass


def write_private(path: Path, text: str, append: bool = False) -> None:
    """Write a file readable only by its owner (mode 600 on POSIX; the profile ACL on Windows)."""
    ensure_private_dir(path.parent, force=path.parent == home_dir())
    flags = os.O_WRONLY | os.O_CREAT | (os.O_APPEND if append else os.O_TRUNC)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "a" if append else "w", encoding="utf-8") as handle:
        handle.write(text)


@dataclass
class Config:
    language: str = "auto"  # auto | es | en | fr | pt | de
    apps: dict = field(default_factory=dict)  # spoken name -> command line
    folders: dict = field(default_factory=dict)  # downloads/desktop/documents -> path
    notes_dir: str = ""
    search_url: str = "https://www.google.com/search?q={q}"
    llm: dict = field(default_factory=dict)  # enabled, url, model, timeout
    wake_word: str = "alnitak"

    @property
    def notes_path(self) -> Path:
        return Path(self.notes_dir) if self.notes_dir else home_dir() / "notes"


def load() -> Config:
    path = config_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Config()
    if not isinstance(data, dict):
        return Config()
    defaults = Config()
    search_url = str(data.get("search_url", defaults.search_url))
    if not search_url.lower().startswith(("http://", "https://")) or "{q}" not in search_url:
        search_url = defaults.search_url
    return Config(
        language=str(data.get("language", defaults.language)),
        apps=dict(data.get("apps", {})),
        folders=dict(data.get("folders", {})),
        notes_dir=str(data.get("notes_dir", "")),
        search_url=search_url,
        wake_word=str(data.get("wake_word", defaults.wake_word)),
        llm=dict(data.get("llm", {})) if isinstance(data.get("llm", {}), dict) else {},
    )


def save(cfg: Config) -> None:
    path = config_path()
    payload = {
        "language": cfg.language,
        "apps": cfg.apps,
        "folders": cfg.folders,
        "notes_dir": cfg.notes_dir,
        "search_url": cfg.search_url,
        "llm": cfg.llm,
        "wake_word": cfg.wake_word,
    }
    write_private(path, json.dumps(payload, indent=2, ensure_ascii=False))
