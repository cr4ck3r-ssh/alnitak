import os
import time
from datetime import datetime
from pathlib import Path

import pytest

from alnitak import finder
from alnitak.assistant import Assistant
from alnitak.config import Config
from alnitak.intents import parse, parse_duration
from alnitak.platform_ops import is_risky_file


@pytest.mark.parametrize(
    "text, name, arg",
    [
        # natural phrasing
        ("quiero abrir la calculadora", "open_app", "calculadora"),
        ("oye Alnitak, ¿me puedes abrir Spotify?", "open_app", "spotify"),
        ("¡abre la calculadora!", "open_app", "calculadora"),
        ("anota: ¿quién trae el pastel? ¡yo", "note_add", "¿quién trae el pastel? ¡yo"),
        ("recuérdame en 10 minutos: ¡llamar a Ana!", "timer", "600|¡llamar a Ana"),
        ("busca en internet ¿cuánto mide el Everest?", "web_search", "¿cuánto mide el Everest"),
        ("¿me puedes abrir Spotify?", "open_app", "spotify"),
        ("hey Alnitak, abre Chrome", "open_app", "chrome"),
        ("can you open the calculator for me", "open_app", "calculator"),
        ("I would like to open Spotify", "open_app", "spotify"),
        ("je voudrais ouvrir le navigateur", "open_app", "navigateur"),
        ("quero abrir o navegador", "open_app", "navegador"),
        ("ich möchte den Rechner öffnen", "open_app", "rechner"),
        ("ve a descargas", "open_folder", "downloads"),
        ("go to my documents", "open_folder", "documents"),
        ("quiero anotar: pagar la luz", "note_add", "pagar la luz"),
        # time and date
        ("qué hora es", "time", ""),
        ("what time is it now", "time", ""),
        ("quelle heure est-il", "time", ""),
        ("wie spät ist es", "time", ""),
        ("qué día es hoy", "date", ""),
        ("what's the date", "date", ""),
        ("welches Datum ist heute", "date", ""),
        # files
        ("busca el archivo informe final", "find", "informe final"),
        ("find my tax return", "find", "tax return"),
        ("cherche le fichier facture", "find", "facture"),
        ("procura o arquivo relatório", "find", "relatorio"),
        ("suche die Datei Rechnung", "find", "rechnung"),
        ("abre el primero", "open_result", "1"),
        ("open the second one", "open_result", "2"),
        ("öffne das erste", "open_result", "1"),
        ("abre el 3", "open_result", "3"),
        # web
        ("busca en google recetas de pollo", "web_search", "recetas de pollo"),
        ("search the web for Python tutorials", "web_search", "Python tutorials"),
        ("search cats on google", "web_search", "cats"),
        ("cherche sur internet météo Paris", "web_search", "météo Paris"),
        ("pesquisa na internet receitas", "web_search", "receitas"),
        ("suche im internet nach Wetter Berlin", "web_search", "Wetter Berlin"),
        ("googlea cuánto mide el Everest", "web_search", "cuánto mide el Everest"),
        ("abre github.com", "open_url", "https://github.com"),
        ("open https://example.org/docs", "open_url", "https://example.org/docs"),
        # folders
        ("crea una carpeta Proyecto Final", "make_folder", "documents|Proyecto Final"),
        ("crea una carpeta Fotos en descargas", "make_folder", "downloads|Fotos"),
        ("create a folder called Taxes in my documents", "make_folder", "documents|Taxes"),
        ("nouveau dossier Vacances sur le bureau", "make_folder", "desktop|Vacances"),
        ("cria uma pasta Contas", "make_folder", "documents|Contas"),
        ("erstelle einen Ordner Urlaub", "make_folder", "documents|Urlaub"),
        # timers and reminders
        ("pon un temporizador de 10 minutos", "timer", "600|"),
        ("set a timer for 5 minutes", "timer", "300|"),
        ("minuteur de 2 heures", "timer", "7200|"),
        ("timer de 30 segundos", "timer", "30|"),
        ("stelle einen Timer auf 15 Minuten", "timer", "900|"),
        ("temporizador de una hora y 30 minutos", "timer", "5400|"),
        ("recuérdame en 10 minutos llamar a Ana", "timer", "600|llamar a Ana"),
        ("remind me in 1 hour to call Ana", "timer", "3600|call Ana"),
        ("rappelle-moi dans 20 minutes d'appeler Paul", "timer", "1200|appeler Paul"),
        ("lembra-me em 5 minutos de ligar para Ana", "timer", "300|ligar para Ana"),
        ("erinnere mich in 10 Minuten Ana anzurufen", "timer", "600|Ana anzurufen"),
        ("recuérdame comprar pan", "note_add", "comprar pan"),
        ("cancela los temporizadores", "cancel_timers", ""),
        ("cancel the timer", "cancel_timers", ""),
        ("annule le minuteur", "cancel_timers", ""),
        # notes of yesterday
        ("notas de ayer", "notes_read", "yesterday"),
        ("yesterday's notes", "notes_read", "yesterday"),
        ("notizen von gestern", "notes_read", "yesterday"),
    ],
)
def test_new_phrases(text, name, arg):
    intent = parse(text, "en")
    assert intent is not None, text
    assert (intent.name, intent.arg) == (name, arg), text


@pytest.mark.parametrize(
    "text",
    [
        "qué hora es en Tokio",
        "what time is it in Tokyo",
        "abre Second Life",
        "abre notepad.exe",
        "open the third door game",
    ],
)
def test_phrases_that_must_not_trigger_new_skills(text):
    intent = parse(text, "en")
    assert intent is None or intent.name in ("open_app",), (text, intent)
    if intent is not None:
        assert intent.name == "open_app" and "tokyo" not in intent.arg


def test_parse_duration():
    assert parse_duration("en 10 minutos")[0] == 600
    assert parse_duration("media hora")[0] == 1800
    assert parse_duration("dentro de media hora")[0] == 1800
    assert parse_duration("1 hour 15 min")[0] == 4500
    assert parse_duration("2h")[0] == 7200
    assert parse_duration("dentro de diez minutos")[0] == 600
    assert parse_duration("sin tiempo") is None


class FakeIO:
    def __init__(self):
        self.out = []

    def say(self, message):
        self.out.append(message)

    def confirm(self, prompt):
        return True


def _bot(tmp_path, monkeypatch, lang="es", clock=None, **cfg):
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path / "home"))
    folders = {k: str(tmp_path / k) for k in ("downloads", "desktop", "documents")}
    for folder in folders.values():
        Path(folder).mkdir(exist_ok=True)
    config = Config(language=lang, notes_dir=str(tmp_path / "notes"), folders=folders, **cfg)
    kwargs = {"clock": clock} if clock else {}
    io = FakeIO()
    return Assistant(config, io, catalog={}, min_age=0, **kwargs), io


FIXED = lambda: datetime(2026, 11, 28, 21, 5)  # noqa: E731 - Saturday


@pytest.mark.parametrize(
    "lang, text, expected",
    [
        ("es", "qué hora es", "La hora es 21:05."),
        ("en", "what time is it", "It is 9:05 PM."),
        ("es", "qué día es hoy", "Hoy es sábado 28 de noviembre de 2026."),
        ("en", "what's the date", "Today is Saturday, November 28, 2026."),
        ("fr", "quelle date", "Nous sommes samedi 28 novembre 2026."),
        ("de", "welches Datum", "Heute ist Samstag, 28. November 2026."),
        ("pt", "que dia é hoje", "Hoje é sábado, 28 de novembro de 2026."),
    ],
)
def test_time_and_date_replies(tmp_path, monkeypatch, lang, text, expected):
    bot, io = _bot(tmp_path, monkeypatch, lang, clock=FIXED)
    bot.handle(text)
    assert io.out == [expected]


def test_find_then_open_result_and_block_programs(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr("alnitak.platform_ops.open_path", lambda p: opened.append(p))
    bot, io = _bot(tmp_path, monkeypatch)
    docs = tmp_path / "documents"
    (docs / "informe final.pdf").write_bytes(b"x")
    (docs / "informe.exe").write_bytes(b"x")
    (docs / "otro.txt").write_bytes(b"x")
    bot.handle("busca informe")
    assert any("informe final.pdf" in line for line in io.out)
    assert not any("otro.txt" in line for line in io.out)
    order = [p.name for p in bot.last_results]
    bot.handle(f"abre el {'primero' if order[0].endswith('.pdf') else 'segundo'}")
    assert [p.name for p in opened] == ["informe final.pdf"]
    bot.handle(f"abre el {'primero' if order[0].endswith('.exe') else 'segundo'}")
    assert len(opened) == 1 and "No abro programas" in io.out[-1]
    bot.handle("abre el tercero")
    assert "No hay un resultado" in io.out[-1]


def test_finder_limits_and_skips(tmp_path):
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "informe.txt").write_bytes(b"x")
    (tmp_path / ".hidden").mkdir()
    (tmp_path / ".hidden" / "informe.txt").write_bytes(b"x")
    (tmp_path / "Informe Ñandú.doc").write_bytes(b"x")
    deep = tmp_path / "a" / "b" / "c" / "d" / "e"
    deep.mkdir(parents=True)
    (deep / "informe.txt").write_bytes(b"x")
    names = [p.name for p in finder.search([tmp_path], "informe")]
    assert names == ["Informe Ñandú.doc"]
    assert finder.search([tmp_path], "   ") == []


def test_risky_files():
    assert is_risky_file(Path("setup.EXE")) and is_risky_file(Path("run.ps1"))
    assert not is_risky_file(Path("tesis.pdf"))


def test_web_and_url_only_http(tmp_path, monkeypatch):
    urls = []
    monkeypatch.setattr("alnitak.platform_ops.webbrowser.open", lambda u: urls.append(u))
    bot, io = _bot(tmp_path, monkeypatch)
    bot.handle("busca en google recetas de pollo & más")
    bot.handle("abre github.com")
    assert urls == ["https://www.google.com/search?q=recetas+de+pollo+%26+m%C3%A1s",
                    "https://github.com"]
    from alnitak import platform_ops
    with pytest.raises(ValueError):
        platform_ops.open_url("file:///etc/passwd")
    with pytest.raises(ValueError):
        platform_ops.open_url("javascript:alert(1)")


def test_make_folder(tmp_path, monkeypatch):
    bot, io = _bot(tmp_path, monkeypatch)
    bot.handle("crea una carpeta Proyecto Final en descargas")
    assert (tmp_path / "downloads" / "Proyecto Final").is_dir()
    bot.handle("crea una carpeta Proyecto Final en descargas")
    assert "ya existe" in io.out[-1]
    bot.handle("crea una carpeta ../../escape")
    assert not (tmp_path / "escape").exists()
    assert (tmp_path / "documents" / "escape").is_dir()  # separators are stripped, not followed
    bot.handle("crea una carpeta")
    assert "¿Cómo se llamará" in io.out[-1]


class FakeTimer:
    created = []

    def __init__(self, seconds, function, args=()):
        self.seconds, self.function, self.args = seconds, function, args
        self.daemon, self.started, self.cancelled = False, False, False
        FakeTimer.created.append(self)

    def start(self):
        self.started = True

    def cancel(self):
        self.cancelled = True

    def is_alive(self):
        return self.started and not self.cancelled


def test_timers_and_reminders(tmp_path, monkeypatch):
    FakeTimer.created = []
    monkeypatch.setattr("alnitak.assistant.threading.Timer", FakeTimer)
    bot, io = _bot(tmp_path, monkeypatch)
    bot.handle("recuérdame en 10 minutos llamar a Ana")
    bot.handle("pon un temporizador de 1 hora y 30 minutos")
    assert io.out[0] == "Listo, en 10 min te recuerdo: llamar a Ana"
    assert io.out[1] == "Listo, te aviso en 1 h 30 min."
    first, second = FakeTimer.created
    assert (first.seconds, second.seconds) == (600, 5400)
    first.function(*first.args)
    second.function(*second.args)
    assert io.out[2:] == ["Recordatorio: llamar a Ana", "Se cumplió el tiempo."]
    bot.handle("cancela los temporizadores")
    assert io.out[-1] == "Cancelé 2 temporizador(es)."
    bot.handle("cancela los temporizadores")
    assert io.out[-1] == "No hay temporizadores activos."


def test_timer_is_capped_at_24h(tmp_path, monkeypatch):
    FakeTimer.created = []
    monkeypatch.setattr("alnitak.assistant.threading.Timer", FakeTimer)
    bot, _ = _bot(tmp_path, monkeypatch)
    bot.handle("temporizador de 500 horas")
    assert FakeTimer.created[0].seconds == 24 * 3600


def test_yesterdays_notes(tmp_path, monkeypatch):
    from alnitak import notes

    bot, io = _bot(tmp_path, monkeypatch, clock=FIXED)
    notes.add(Path(bot.cfg.notes_dir), "idea de ayer", now=datetime(2026, 11, 27, 8, 0))
    bot.handle("notas de ayer")
    assert io.out == ["Notas de hoy (2026-11-27):", "- 08:00 idea de ayer"]
    bot.handle("mis notas")
    assert io.out[-1] == "No hay notas de hoy."


def test_help_lists_new_skills_in_every_language(tmp_path, monkeypatch):
    for lang, hint in [("es", "temporizador"), ("en", "timer"), ("fr", "minuteur"),
                       ("pt", "timer"), ("de", "timer")]:
        bot, io = _bot(tmp_path, monkeypatch, lang)
        bot.handle({"es": "ayuda", "en": "help", "fr": "aide", "pt": "ajuda", "de": "hilfe"}[lang])
        assert hint in "\n".join(io.out)


def _age(path, seconds=3600):
    stamp = time.time() - seconds
    os.utime(path, (stamp, stamp))
