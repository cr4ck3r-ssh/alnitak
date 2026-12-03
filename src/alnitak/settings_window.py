"""The Settings window: everything the command-line flags did, with a few clicks.

``apply_form`` holds the rules and is plain Python so it can be tested; ``SettingsWindow`` is only
the tkinter form around it. Nothing here is reachable by voice or by the local model: settings
change only when a person clicks Save.
"""

from __future__ import annotations

from . import config
from .i18n import t
from .llm import DEFAULT_MODEL

LANGUAGE_NAMES = {"es": "Español", "en": "English", "fr": "Français", "pt": "Português",
                  "de": "Deutsch"}


def form_from_config(cfg: config.Config) -> dict:
    startup = config.clean_startup(cfg.startup)
    return {
        "language": cfg.language,
        "voice": startup["voice"],
        "talk_key": startup["talk_key"],
        "speak": startup["speak"],
        "whisper_model": startup["whisper_model"],
        "wake": startup["wake"],
        "wake_word": cfg.wake_word,
        "llm": cfg.llm.get("enabled") is True,
        "llm_model": str(cfg.llm.get("model") or DEFAULT_MODEL),
        "solid": startup["solid"],
    }


def apply_form(cfg: config.Config, form: dict):
    """Copy a validated form into ``cfg``. Returns an i18n error key, or None when it is valid."""
    word = str(form.get("wake_word", "")).strip().lower()
    model = str(form.get("llm_model", "")).strip()
    if form.get("wake") and not config.valid_wake_word(word):
        return "set_bad_word"
    if form.get("llm") and not config.valid_model_name(model):
        return "set_bad_model"
    language = form.get("language")
    cfg.language = language if language in config.LANGUAGE_CHOICES else "auto"
    cfg.startup = config.clean_startup({
        "voice": bool(form.get("voice")),
        "talk_key": form.get("talk_key"),
        "speak": bool(form.get("speak")),
        "whisper_model": form.get("whisper_model"),
        "wake": bool(form.get("wake")),
        "wake_sensitivity": cfg.startup.get("wake_sensitivity", 1.0),
        "solid": bool(form.get("solid")),
    })
    if config.valid_wake_word(word):
        cfg.wake_word = word
    llm = dict(cfg.llm)
    llm["enabled"] = bool(form.get("llm"))
    if config.valid_model_name(model):
        llm["model"] = model
    cfg.llm = config.clean_llm(llm)
    return None


class SettingsWindow:
    """A small dialog on top of the HUD. ``on_save(cfg)`` runs after the config is written."""

    def __init__(self, root, cfg: config.Config, lang: str, on_save, fonts=("Courier", "Arial")):
        import tkinter as tk

        self.tk, self.cfg, self.lang, self.on_save = tk, cfg, lang, on_save
        mono, sans = fonts
        fg, bg, field_bg = "#ffcf6a", "#0b1424", "#14203a"
        self.win = tk.Toplevel(root)
        self.win.title(f"Alnitak · {t('settings_title', lang)}")
        self.win.configure(bg=bg, padx=18, pady=14)
        self.win.attributes("-topmost", True)
        self.win.resizable(False, False)
        self.win.transient(root)

        form = form_from_config(cfg)
        self.vars = {
            "language": tk.StringVar(value=form["language"]),
            "voice": tk.BooleanVar(value=form["voice"]),
            "talk_key": tk.StringVar(value=form["talk_key"]),
            "speak": tk.BooleanVar(value=form["speak"]),
            "whisper_model": tk.StringVar(value=form["whisper_model"]),
            "wake": tk.BooleanVar(value=form["wake"]),
            "wake_word": tk.StringVar(value=form["wake_word"]),
            "llm": tk.BooleanVar(value=form["llm"]),
            "llm_model": tk.StringVar(value=form["llm_model"]),
            "solid": tk.BooleanVar(value=form["solid"]),
        }
        style = {"bg": bg, "fg": fg, "font": (sans, 10)}
        check_style = dict(style, selectcolor=field_bg, activebackground=bg,
                           activeforeground="#fff0c8", anchor="w")
        row = 0

        def label(text):
            nonlocal row
            tk.Label(self.win, text=text, **style).grid(row=row, column=0, sticky="w", pady=3)

        def menu(var, choices, names):
            shown = tk.StringVar(value=names.get(var.get(), var.get()))
            widget = tk.Menubutton(self.win, textvariable=shown, bg=field_bg, fg=fg,
                                   activebackground="#3a2806", activeforeground="#fff0c8",
                                   relief="flat", font=(sans, 10), width=18, anchor="w",
                                   indicatoron=True)
            options = tk.Menu(widget, tearoff=False, bg=field_bg, fg=fg, font=(sans, 10))
            for choice in choices:
                options.add_command(label=names[choice],
                                    command=lambda c=choice: (var.set(c), shown.set(names[c])))
            widget["menu"] = options
            return widget

        def entry(var):
            return tk.Entry(self.win, textvariable=var, bg=field_bg, fg=fg, width=18,
                            insertbackground=fg, relief="flat", font=(mono, 10))

        def place(widget, column=1, span=1):
            nonlocal row
            widget.grid(row=row, column=column, columnspan=span, sticky="w", pady=3, padx=(8, 0))
            if column + span >= 2:
                row += 1

        languages = dict(LANGUAGE_NAMES, auto=t("set_lang_auto", lang))
        label(t("set_language", lang))
        place(menu(self.vars["language"], config.LANGUAGE_CHOICES, languages))

        place(tk.Checkbutton(self.win, text=t("set_voice", lang), variable=self.vars["voice"],
                             **check_style), column=0, span=2)
        label(t("set_key", lang))
        place(menu(self.vars["talk_key"], config.TALK_KEYS,
                   {key: key.upper() for key in config.TALK_KEYS}))
        place(tk.Checkbutton(self.win, text=t("set_speak", lang), variable=self.vars["speak"],
                             **check_style), column=0, span=2)
        label(t("set_whisper", lang))
        place(menu(self.vars["whisper_model"], config.WHISPER_MODELS,
                   {name: t(f"whisper_{name}", lang) for name in config.WHISPER_MODELS}))

        place(tk.Checkbutton(self.win, text=t("set_wake", lang), variable=self.vars["wake"],
                             **check_style), column=0, span=2)
        label(t("set_wake_word", lang))
        place(entry(self.vars["wake_word"]))

        place(tk.Checkbutton(self.win, text=t("set_llm", lang), variable=self.vars["llm"],
                             **check_style), column=0, span=2)
        label(t("set_llm_model", lang))
        place(entry(self.vars["llm_model"]))

        place(tk.Checkbutton(self.win, text=t("set_solid", lang), variable=self.vars["solid"],
                             **check_style), column=0, span=2)

        self.error = tk.Label(self.win, text="", bg=bg, fg="#ff8a6a", font=(sans, 9))
        place(self.error, column=0, span=2)
        buttons = tk.Frame(self.win, bg=bg)
        button_style = {"bg": "#1a1204", "fg": fg, "relief": "flat", "font": (mono, 10),
                        "activebackground": "#3a2806", "activeforeground": "#fff0c8",
                        "padx": 10}
        tk.Button(buttons, text=t("set_save", lang), command=self._save,
                  **button_style).pack(side="left", padx=(0, 8))
        tk.Button(buttons, text=t("set_cancel", lang), command=self.win.destroy,
                  **button_style).pack(side="left")
        place(buttons, column=0, span=2)
        self.win.bind("<Escape>", lambda _e: self.win.destroy())
        self.win.focus_set()

    def _save(self) -> None:
        form = {name: var.get() for name, var in self.vars.items()}
        error = apply_form(self.cfg, form)
        if error:
            self.error.configure(text=t(error, self.lang))
            return
        config.save(self.cfg)
        self.win.destroy()
        self.on_save(self.cfg)
