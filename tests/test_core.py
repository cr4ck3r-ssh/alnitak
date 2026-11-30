import os
import time
from datetime import datetime

import pytest

from alnitak import notes, organizer
from alnitak.apps import resolve
from alnitak.assistant import Assistant
from alnitak.config import Config
from alnitak.platform_ops import AppEntry


class FakeIO:
    def __init__(self, answer=True):
        self.out, self.answer = [], answer

    def say(self, message):
        self.out.append(message)

    def confirm(self, prompt):
        return self.answer


def test_notes_roundtrip(tmp_path):
    when = datetime(2026, 11, 28, 9, 5)
    notes.add(tmp_path, "comprar   leche", now=when)
    notes.add(tmp_path, "llamar a Ana", now=when)
    assert notes.today(tmp_path, now=when) == ["- 09:05 comprar leche", "- 09:05 llamar a Ana"]
    assert notes.today(tmp_path, now=datetime(2026, 11, 29)) == []


def _touch(path, age=3600):
    path.write_bytes(b"x")
    stamp = time.time() - age
    os.utime(path, (stamp, stamp))


def test_organize_and_undo(tmp_path):
    for name in ("a.jpg", "b.PDF", "c.zip", "readme", "d.crdownload"):
        _touch(tmp_path / name)
    _touch(tmp_path / "fresh.png", age=5)
    (tmp_path / "Images").mkdir()
    _touch(tmp_path / "Images" / "a.jpg")  # name collision

    moves = organizer.plan(tmp_path, min_age=120)
    assert {m.src.name for m in moves} == {"a.jpg", "b.PDF", "c.zip"}
    log = tmp_path / "log.json"
    assert organizer.apply(moves, log) == 3
    assert (tmp_path / "Images" / "a (1).jpg").exists()
    assert (tmp_path / "Documents" / "b.PDF").exists()
    assert (tmp_path / "readme").exists() and (tmp_path / "fresh.png").exists()

    assert organizer.undo(log) == 3
    assert (tmp_path / "a.jpg").exists() and not (tmp_path / "Documents").exists()
    assert organizer.undo(log) == 0


def test_resolve_priority():
    catalog = {
        "google chrome": AppEntry("Google Chrome", "lnk", "chrome.lnk"),
        "visual studio code": AppEntry("Visual Studio Code", "lnk", "code.lnk"),
        "steam": AppEntry("Steam", "lnk", "steam.lnk"),
    }
    user = {"Vimmer": "vim"}
    assert resolve("vimmer", user, catalog).kind == "cmd"
    assert resolve("calculadora", user, catalog).kind == "builtin"
    assert resolve("Chrome", user, catalog).name == "Google Chrome"
    assert resolve("studio code", user, catalog).name == "Visual Studio Code"
    assert resolve("rm -rf /", user, catalog) is None


def _assistant(tmp_path, monkeypatch, io=None, **cfg_kwargs):
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path / "home"))
    cfg = Config(language="es", notes_dir=str(tmp_path / "notes"), **cfg_kwargs)
    return Assistant(cfg, io or FakeIO(), catalog={}, min_age=0)


def test_assistant_notes_and_unknown(tmp_path, monkeypatch):
    io = FakeIO()
    bot = _assistant(tmp_path, monkeypatch, io)
    bot.handle("anota: probar Alnitak")
    bot.handle("mis notas")
    bot.handle("qué hora es en Tokio")
    assert io.out[0] == "Nota guardada."
    assert any("probar Alnitak" in line for line in io.out)
    assert "No entendí" in io.out[-1]


def test_assistant_organize_requires_confirmation(tmp_path, monkeypatch):
    target = tmp_path / "dl"
    target.mkdir()
    _touch(target / "foto.png")
    io = FakeIO(answer=False)
    bot = _assistant(tmp_path, monkeypatch, io, folders={"downloads": str(target)})
    bot.handle("ordena descargas")
    assert (target / "foto.png").exists()
    assert "Cancelado" in io.out[-1]

    io.answer = True
    bot.handle("ordena descargas")
    assert (target / "Images" / "foto.png").exists()
    bot.handle("deshaz")
    assert (target / "foto.png").exists()


def test_assistant_launches_only_known_apps(tmp_path, monkeypatch):
    launched = []
    monkeypatch.setattr("alnitak.platform_ops.launch", lambda entry: launched.append(entry))
    io = FakeIO()
    bot = _assistant(tmp_path, monkeypatch, io, apps={"Vimmer": "vim"})
    bot.handle("abre vimmer")
    bot.handle("abre formatear el disco")
    assert [e.target for e in launched] == ["vim"]
    assert "No encontré" in io.out[-1]


def test_assistant_replies_in_user_language(tmp_path, monkeypatch):
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path / "home"))
    io = FakeIO()
    bot = Assistant(Config(notes_dir=str(tmp_path / "n")), io, catalog={})
    bot.handle("notiere: Milch kaufen")
    bot.handle("take a note: buy milk")
    assert io.out == ["Notiz gespeichert.", "Note saved."]


# ---- found in the first real voice test ------------------------------------------------------

@pytest.mark.parametrize("typed, expected", [
    ("calcualtor", "calculator"),   # typo seen in the test
    ("calculadra", "calculator"),
    ("navigator", "browser"),       # now a built-in alias
    ("navegdor", "browser"),
    ("spotfy", "Spotify"),
    ("Google Chrom", "Google Chrome"),
])
def test_typos_and_mishearings_resolve_to_an_allowed_app(typed, expected):
    catalog = {"spotify": AppEntry("Spotify", "lnk", "s.lnk"),
               "google chrome": AppEntry("Google Chrome", "lnk", "c.lnk")}
    entry = resolve(typed, {}, catalog)
    assert entry is not None and expected in (entry.name, entry.target), typed


@pytest.mark.parametrize("typed", ["xyzzyx", "formatear el disco", "cmd.exe /c del",
                                   "powershell -enc abc"])
def test_fuzzy_matching_never_invents_an_app(typed):
    catalog = {"spotify": AppEntry("Spotify", "lnk", "s.lnk")}
    assert resolve(typed, {}, catalog) is None


def test_fuzzy_matching_needs_five_letters():
    assert resolve("calc", {}, {}) is None  # too short to guess from


def test_fuzzy_matching_refuses_when_two_apps_are_equally_close():
    catalog = {"notes one": AppEntry("Notes One", "lnk", "1"),
               "notes two": AppEntry("Notes Two", "lnk", "2")}
    assert resolve("notes onx", {}, catalog).name == "Notes One"  # clearly closer to one of them
    tie = {"pinta": AppEntry("Pinta", "lnk", "a"), "pinto": AppEntry("Pinto", "lnk", "b")}
    assert resolve("pintx", {}, tie) is None  # equally close to both: do not guess



@pytest.mark.parametrize("lang, text, expected", [
    ("es", "abre la calculadora", "Abriendo la calculadora."),
    ("en", "open calculator", "Opening the calculator."),
    ("fr", "ouvre la calculatrice", "J'ouvre la calculatrice."),
    ("pt", "abre o bloco de notas", "Abrindo o bloco de notas."),
    ("de", "öffne den Browser", "Öffne den Browser."),
])
def test_built_in_apps_are_named_in_the_users_language(tmp_path, monkeypatch, lang, text, expected):
    monkeypatch.setattr("alnitak.platform_ops.launch", lambda entry: None)
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path))
    io = FakeIO()
    Assistant(Config(language=lang), io, catalog={}).handle(text)
    assert io.out == [expected]


def test_installed_apps_keep_their_own_name(tmp_path, monkeypatch):
    monkeypatch.setattr("alnitak.platform_ops.launch", lambda entry: None)
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path))
    io = FakeIO()
    catalog = {"spotify": AppEntry("Spotify", "lnk", "s.lnk")}
    Assistant(Config(language="es"), io, catalog=catalog).handle("abre spotify")
    assert io.out == ["Abriendo Spotify."]
