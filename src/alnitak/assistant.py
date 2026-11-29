"""Turns a parsed intent into an action and a reply in the user's language."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path

from . import __version__, notes, organizer, platform_ops
from .apps import resolve
from .config import Config, home_dir
from .i18n import YES, system_lang, t
from .intents import LANGS, Intent, parse
from .text import fold


class ConsoleIO:
    """Terminal front end. A voice front end can implement the same two methods."""

    def say(self, message: str) -> None:
        print(message)

    def confirm(self, prompt: str) -> bool:
        try:
            answer = input(prompt)
        except EOFError:
            return False
        return fold(answer).strip(" .!") in YES


class Assistant:
    def __init__(self, cfg: Config, io, catalog=None, min_age: float = 120):
        self.cfg = cfg
        self.io = io
        self.min_age = min_age
        self._catalog = catalog
        self._auto_lang = cfg.language not in LANGS
        self.lang = cfg.language if cfg.language in LANGS else system_lang()

    @property
    def catalog(self) -> dict:
        if self._catalog is None:
            self._catalog = platform_ops.discover_apps()
        return self._catalog

    def say(self, key: str, **kwargs) -> None:
        self.io.say(t(key, self.lang, **kwargs))

    def handle(self, text: str) -> bool:
        """Process one command. Returns False when the user asked to quit."""
        if not text.strip():
            return True
        intent = parse(text, self.lang)
        if intent is None:
            self.say("unknown")
            return True
        if self._auto_lang:
            self.lang = intent.lang
        try:
            return self._dispatch(intent)
        except Exception as exc:  # noqa: BLE001 - report every failure to the user
            self.say("error", err=exc)
            return True

    # ------------------------------------------------------------ dispatch

    def _dispatch(self, intent: Intent) -> bool:
        name = intent.name
        if name == "exit":
            self.say("bye")
            return False
        if name == "help":
            self.say("help")
        elif name == "open_app":
            self._open_app(intent.arg)
        elif name == "open_folder":
            folder = self._folder(intent.arg)
            platform_ops.open_path(folder)
            self.say("folder_opened", folder=folder.name or str(folder))
        elif name == "organize":
            self._organize(intent.arg)
        elif name == "undo":
            restored = organizer.undo(self._log_path)
            self.say("undo_done", n=restored) if restored else self.say("undo_none")
        elif name == "note_add":
            notes.add(self.cfg.notes_path, intent.arg)
            self.say("note_saved")
        elif name == "notes_read":
            lines = notes.today(self.cfg.notes_path)
            if not lines:
                self.say("notes_none")
            else:
                self.say("notes_header", date=datetime.now().strftime("%Y-%m-%d"))
                for line in lines:
                    self.io.say(line)
        elif name in ("volume_up", "volume_down", "mute"):
            platform_ops.volume({"volume_up": "up", "volume_down": "down", "mute": "mute"}[name])
            self.say({"volume_up": "vol_up", "volume_down": "vol_down", "mute": "vol_mute"}[name])
        return True

    # ------------------------------------------------------------- actions

    @property
    def _log_path(self) -> Path:
        return home_dir() / "last_organize.json"

    def _folder(self, key: str) -> Path:
        override = self.cfg.folders.get(key)
        return Path(override) if override else platform_ops.user_folder(key)

    def _open_app(self, name: str) -> None:
        if not name:
            self.say("app_missing_name")
            return
        entry = resolve(name, self.cfg.apps, self.catalog)
        if entry is None:
            self.say("app_unknown", app=name)
            return
        platform_ops.launch(entry)
        self.say("app_opened", app=entry.name)

    def _organize(self, key: str) -> None:
        folder = self._folder(key)
        moves = organizer.plan(folder, min_age=self.min_age)
        if not moves:
            self.say("org_nothing", folder=folder)
            return
        self.say("org_preview", folder=folder, n=len(moves))
        for category, count in Counter(m.category for m in moves).most_common():
            self.io.say(f"  {category}: {count}")
        if not self.io.confirm(t("org_confirm", self.lang)):
            self.say("org_cancel")
            return
        self.say("org_done", n=organizer.apply(moves, self._log_path))


def banner(lang: str) -> str:
    return t("banner", lang, version=__version__)
