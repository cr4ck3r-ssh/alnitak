import os
import time
from datetime import datetime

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
