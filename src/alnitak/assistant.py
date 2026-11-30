"""Turns a parsed intent into an action and a reply in the user's language."""

from __future__ import annotations

import re
import threading
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote_plus

from . import __version__, finder, notes, organizer, platform_ops
from .apps import resolve
from .config import Config, home_dir
from .i18n import YES, app_name, format_date, format_duration, format_time, system_lang, t
from .intents import LANGS, Intent, detect_lang, parse, parse_duration
from .llm import LLMError
from .text import clean, fold

MAX_TIMER_SECONDS = 24 * 3600
MAX_TIMERS = 50
MAX_INPUT_CHARS = 2000
_RESERVED = {"con", "prn", "aux", "nul", *(f"com{n}" for n in range(1, 10)),
             *(f"lpt{n}" for n in range(1, 10))}
_BAD_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class ConsoleIO:
    """Terminal front end. A voice front end can implement the same two methods."""

    def say(self, message: str) -> None:
        print(clean(message))

    def confirm(self, prompt: str) -> bool:
        try:
            answer = input(clean(prompt))
        except EOFError:
            return False
        return fold(answer).strip(" .!") in YES


class Assistant:
    def __init__(self, cfg: Config, io, catalog=None, min_age: float = 120, clock=datetime.now,
                 llm=None):
        self.llm = llm  # optional local model; consulted only when the rules find nothing
        self.wake_control = None  # the always-on listener, when --wake is active
        self.cfg = cfg
        self.io = io
        self.min_age = min_age
        self.clock = clock
        self._catalog = catalog
        self._auto_lang = cfg.language not in LANGS
        self.lang = cfg.language if cfg.language in LANGS else system_lang()
        self.last_results: list = []
        self._timers: list = []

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
        try:
            intent = parse(text, self.lang) if len(text) <= MAX_INPUT_CHARS else None
            if intent is None and self.llm is not None and len(text) <= MAX_INPUT_CHARS:
                if self._auto_lang:  # answer in the language spoken, not the Windows language
                    self.lang = detect_lang(fold(text), self.lang)
                try:
                    intent = self.llm.interpret(text, self.lang)
                except LLMError as exc:
                    self.say("llm_failed", err=clean(str(exc)))
                    return True
                intent = self._check_model_numbers(intent, text)
                if intent is not None and intent.name != "llm_reply":
                    self.say("llm_understood", what=self._describe(intent))
            if intent is None:
                self.say("unknown")
                return True
            if self._auto_lang:
                self.lang = intent.lang
            return self._dispatch(intent)
        except Exception as exc:  # noqa: BLE001 - report every failure, never crash the loop
            self.say("error", err=clean(str(exc)))
            return True

    def close(self) -> None:
        for timer in self._timers:
            timer.cancel()
        self._timers.clear()

    # ------------------------------------------------------------ dispatch

    def _dispatch(self, intent: Intent) -> bool:
        name, arg = intent.name, intent.arg
        if name == "exit":
            self.say("bye")
            return False
        if name == "help":
            self.say("help")
            self.say("help_more")
            self.say("help_more2")
        elif name == "llm_reply":
            # Marked as the model's words: a reply never performed an action, whatever it claims.
            self.say("llm_said", text=clean(arg))
        elif name == "open_app":
            self._open_app(arg)
        elif name == "open_folder":
            folder = self._folder(arg)
            platform_ops.open_path(folder)
            self.say("folder_opened", folder=folder.name or str(folder))
        elif name == "open_url":
            platform_ops.open_url(arg)
            self.say("url_opened", url=arg)
        elif name == "web_search":
            url = self.cfg.search_url.replace("{q}", quote_plus(arg))
            platform_ops.open_url(url)
            self.say("web_opened", query=arg)
        elif name == "find":
            self._find(arg)
        elif name == "open_result":
            self._open_result(int(arg))
        elif name == "organize":
            self._organize(arg)
        elif name == "make_folder":
            self._make_folder(arg)
        elif name == "undo":
            restored = organizer.undo(self._log_path)
            self.say("undo_done", n=restored) if restored else self.say("undo_none")
        elif name == "note_add":
            notes.add(self.cfg.notes_path, arg)
            self.say("note_saved")
        elif name == "notes_read":
            self._read_notes(yesterday=arg == "yesterday")
        elif name == "timer":
            self._timer(arg)
        elif name == "cancel_timers":
            self._cancel_timers()
        elif name == "time":
            self.say("time_is", time=format_time(self.clock(), self.lang))
        elif name == "date":
            self.say("date_is", date=format_date(self.clock(), self.lang))
        elif name == "window":
            self._window(arg)
        elif name in ("wake_pause", "wake_resume"):
            self._wake(name)
        elif name == "clip_read":
            text = platform_ops.clipboard_get()
            if text.strip():
                shown = text if len(text) <= 1000 else text[:1000] + "..."
                self.io.say(f"{t('clip_header', self.lang)}\n{shown}")
            else:
                self.say("clip_empty")
        elif name == "clip_copy":
            platform_ops.clipboard_set(arg[:10000])
            self.say("clip_copied")
        elif name == "clip_clear":
            platform_ops.clipboard_set("")
            self.say("clip_cleared")
        elif name == "clip_note":
            text = platform_ops.clipboard_get()
            if text.strip():
                notes.add(self.cfg.notes_path, text[:2000])
                self.say("clip_noted")
            else:
                self.say("clip_empty")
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
        self.say("app_opened", app=app_name(entry, self.lang))

    def _read_notes(self, yesterday: bool) -> None:
        when = self.clock() - timedelta(days=1) if yesterday else self.clock()
        lines = notes.today(self.cfg.notes_path, now=when)
        if not lines:
            self.say("notes_none")
            return
        self.say("notes_header", date=when.strftime("%Y-%m-%d"))
        for line in lines:
            self.io.say(line)

    def _find(self, query: str) -> None:
        roots = [self._folder(key) for key in ("downloads", "desktop", "documents")]
        self.last_results = finder.search(roots, query)
        if not self.last_results:
            self.say("find_none", query=query)
            return
        self.say("find_header", n=len(self.last_results))
        for number, path in enumerate(self.last_results, 1):
            self.io.say(clean(f"  {number}. {path.name}   ({path.parent})"))
        self.say("find_hint")

    def _open_result(self, number: int) -> None:
        if not 1 <= number <= len(self.last_results):
            self.say("no_results")
            return
        path = self.last_results[number - 1]
        if platform_ops.is_risky_file(path):
            self.say("result_blocked", name=path.name)
            return
        platform_ops.open_path(path)
        self.say("result_opened", name=path.name)

    def _make_folder(self, arg: str) -> None:
        key, _, raw_name = arg.partition("|")
        name = _BAD_NAME_CHARS.sub("", clean(raw_name)).strip(" .")[:100]
        if not name or name.split(".")[0].strip().lower() in _RESERVED:
            self.say("folder_need_name")
            return
        path = self._folder(key) / name
        if path.exists():
            self.say("folder_exists", path=path)
            return
        path.mkdir()
        self.say("folder_created", path=path)

    @staticmethod
    def _check_model_numbers(intent, text: str):
        """Small models choose well but count badly. When the user's own words contain a
        duration the rules can read ("media hora", "20 minutos"), that value wins over the
        model's arithmetic."""
        if intent is None or intent.name != "timer":
            return intent
        measured = parse_duration(fold(text))
        if measured is None:
            return intent
        seconds = max(1, min(measured[0], MAX_TIMER_SECONDS))
        message = intent.arg.partition("|")[2]
        return Intent(intent.name, intent.lang, f"{seconds}|{message}")

    @staticmethod
    def _describe(intent: Intent) -> str:
        """What the model chose, in words a person can check (a timer shows minutes)."""
        if intent.name == "timer":
            seconds, _, message = intent.arg.partition("|")
            return f"timer {format_duration(int(seconds))} {message}".strip()
        return f"{intent.name} {intent.arg}".strip()

    def _wake(self, name: str) -> None:
        control = self.wake_control
        if control is None:
            self.say("wake_off")
        elif name == "wake_pause":
            control.pause()
            self.say("wake_paused", hotkey=getattr(control, "key_name", "F9"))
        else:
            control.resume()
            self.say("wake_resumed")

    def _window(self, action: str) -> None:
        if action == "close":
            title = platform_ops.active_window_title() or t("win_active", self.lang)
            if not self.io.confirm(t("win_close_confirm", self.lang, title=title)):
                self.say("cancelled")
                return
        platform_ops.window_action(action)
        self.say(f"win_{action}")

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

    def _timer(self, arg: str) -> None:
        seconds_text, _, message = arg.partition("|")
        seconds = max(1, min(int(seconds_text), MAX_TIMER_SECONDS))
        self._timers = [timer for timer in self._timers if timer.is_alive()]
        if len(self._timers) >= MAX_TIMERS:
            raise OSError("too many active timers")
        timer = threading.Timer(seconds, self._fire, args=(message,))
        timer.daemon = True
        timer.start()
        self._timers.append(timer)
        when = format_duration(seconds)
        if message:
            self.say("timer_set_msg", when=when, msg=message)
        else:
            self.say("timer_set", when=when)

    def _fire(self, message: str) -> None:
        try:
            if message:
                self.say("reminder_due", msg=message)
            else:
                self.say("timer_due")
        except Exception:  # noqa: BLE001 - a notification must never crash the timer thread
            pass

    def _cancel_timers(self) -> None:
        active = [timer for timer in self._timers if timer.is_alive()]
        for timer in active:
            timer.cancel()
        self._timers.clear()
        self.say("timers_cancelled", n=len(active)) if active else self.say("timers_none")


def banner(lang: str) -> str:
    return t("banner", lang, version=__version__)
