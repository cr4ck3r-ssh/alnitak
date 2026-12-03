"""User configuration, stored as JSON in ~/.alnitak (or $ALNITAK_HOME)."""

from __future__ import annotations

import json
import os
import re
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


LANGUAGE_CHOICES = ("auto", "es", "en", "fr", "pt", "de")
TALK_KEYS = tuple(f"f{n}" for n in range(1, 13))
WHISPER_MODELS = ("tiny", "base", "small")
_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,63}")
_WAKE_WORD = re.compile(r"[a-zñáéíóúü]{3,20}")

# How the desktop app starts. The command line keeps its own flags; these are what the
# Settings window edits, so a person never has to type them.
DEFAULT_STARTUP = {
    "voice": True,             # push-to-talk: hold the talk key to speak
    "speak": True,             # read replies aloud
    "talk_key": "f9",
    "whisper_model": "base",
    "wake": False,             # hands-free wake word: the microphone listens all the time, opt-in
    "wake_sensitivity": 1.0,
    "solid": False,
}


def clean_startup(data) -> dict:
    """Return valid startup settings: anything unknown or out of range falls back to the default."""
    data = data if isinstance(data, dict) else {}
    out = dict(DEFAULT_STARTUP)
    for key in ("voice", "speak", "wake", "solid"):
        if isinstance(data.get(key), bool):
            out[key] = data[key]
    if str(data.get("talk_key", "")).lower() in TALK_KEYS:
        out["talk_key"] = str(data["talk_key"]).lower()
    if data.get("whisper_model") in WHISPER_MODELS:
        out["whisper_model"] = data["whisper_model"]
    sensitivity = data.get("wake_sensitivity")
    if isinstance(sensitivity, (int, float)) and not isinstance(sensitivity, bool) \
            and 0.5 <= sensitivity <= 2.0:
        out["wake_sensitivity"] = float(sensitivity)
    if out["wake"]:
        out["voice"] = True  # the wake word needs the voice stack (and the physical talk key)
    return out


def clean_llm(data) -> dict:
    if not isinstance(data, dict):
        return {}
    out = dict(data)
    if "enabled" in data:
        out["enabled"] = data["enabled"] is True
    model = data.get("model")
    if "model" in data and not (isinstance(model, str) and _MODEL_NAME.fullmatch(model)):
        out.pop("model", None)  # also null: it became the model name "None"
    return out


def valid_model_name(name: str) -> bool:
    return bool(_MODEL_NAME.fullmatch(name or ""))


def valid_wake_word(word: str) -> bool:
    return bool(_WAKE_WORD.fullmatch((word or "").lower()))


@dataclass
class Config:
    language: str = "auto"  # auto | es | en | fr | pt | de
    apps: dict = field(default_factory=dict)  # spoken name -> command line
    folders: dict = field(default_factory=dict)  # downloads/desktop/documents -> path
    notes_dir: str = ""
    search_url: str = "https://www.google.com/search?q={q}"
    llm: dict = field(default_factory=dict)  # enabled, url, model, timeout
    wake_word: str = "alnitak"
    startup: dict = field(default_factory=lambda: dict(DEFAULT_STARTUP))

    @property
    def notes_path(self) -> Path:
        return Path(self.notes_dir) if self.notes_dir else home_dir() / "notes"


def load() -> Config:
    path = config_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):  # RecursionError: absurdly nested JSON
        return Config()
    if not isinstance(data, dict):
        return Config()
    defaults = Config()
    search_url = str(data.get("search_url", defaults.search_url))
    if not search_url.lower().startswith(("http://", "https://")) or "{q}" not in search_url:
        search_url = defaults.search_url
    language = str(data.get("language", defaults.language))
    wake_word = str(data.get("wake_word", defaults.wake_word))
    return Config(
        language=language if language in LANGUAGE_CHOICES else defaults.language,
        apps=dict(data.get("apps", {})) if isinstance(data.get("apps", {}), dict) else {},
        folders=dict(data.get("folders", {})) if isinstance(data.get("folders", {}), dict)
        else {},
        notes_dir=str(data.get("notes_dir", "")),
        search_url=search_url,
        wake_word=wake_word if valid_wake_word(wake_word) else defaults.wake_word,
        llm=clean_llm(data.get("llm", {})),
        startup=clean_startup(data.get("startup", {})),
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
        "startup": clean_startup(cfg.startup),
    }
    write_private(path, json.dumps(payload, indent=2, ensure_ascii=False))
