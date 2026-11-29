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


@dataclass
class Config:
    language: str = "auto"  # auto | es | en | fr | pt | de
    apps: dict = field(default_factory=dict)  # spoken name -> command line
    folders: dict = field(default_factory=dict)  # downloads/desktop/documents -> path
    notes_dir: str = ""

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
    return Config(
        language=str(data.get("language", "auto")),
        apps=dict(data.get("apps", {})),
        folders=dict(data.get("folders", {})),
        notes_dir=str(data.get("notes_dir", "")),
    )


def save(cfg: Config) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "language": cfg.language,
        "apps": cfg.apps,
        "folders": cfg.folders,
        "notes_dir": cfg.notes_dir,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
