"""Windows packaging: speech model preload, icon assets and the installer recipe."""

import re
from pathlib import Path

from alnitak import cli, voice

ROOT = Path(__file__).resolve().parent.parent


class FakeWindow:
    def __init__(self):
        self.events = []

    def post(self, kind, value=None):
        self.events.append((kind, value))


class FakeAssistant:
    lang = "es"


class FakeArgs:
    key = "f9"


def _transcriber(monkeypatch, cached, fail=False):
    transcriber = voice.Transcriber("tiny")
    loads = []

    def load():
        if fail:
            raise OSError("no network")
        loads.append(True)
        transcriber._model = object()
        return transcriber._model

    monkeypatch.setattr(transcriber, "_load", load)
    monkeypatch.setattr(voice.Transcriber, "is_cached", staticmethod(lambda size: cached))
    return transcriber, loads


def test_preload_announces_a_download_only_when_needed(monkeypatch):
    transcriber, loads = _transcriber(monkeypatch, cached=False)
    calls = []
    transcriber.preload(lambda: calls.append(True))
    transcriber.preload(lambda: calls.append(True))  # already loaded: nothing happens
    assert calls == [True] and loads == [True]

    transcriber, loads = _transcriber(monkeypatch, cached=True)
    transcriber.preload(lambda: calls.append("again"))
    assert calls == [True] and loads == [True]


class FakeVoiceIO:
    def __init__(self, transcriber):
        self.transcriber = transcriber
        self.talk = type("Talk", (), {"key_name": "f9"})()


def test_hud_says_downloading_then_ready(monkeypatch):
    transcriber, _ = _transcriber(monkeypatch, cached=False)
    window = FakeWindow()
    cli._preload_speech(FakeVoiceIO(transcriber), window, FakeAssistant(), FakeArgs())
    texts = [value for kind, value in window.events if kind == "text"]
    assert "75 MB" in texts[0] and "F9" in texts[-1]
    assert window.events[-2:] == [("state", "idle"), ("text", texts[-1])]


def test_hud_explains_a_failed_download_without_details(monkeypatch, capsys):
    transcriber, _ = _transcriber(monkeypatch, cached=False, fail=True)
    window = FakeWindow()
    cli._preload_speech(FakeVoiceIO(transcriber), window, FakeAssistant(), FakeArgs())
    last = window.events[-1][1]
    assert "OSError" in last and "no network" not in last  # the details go to the log only
    assert "no network" in capsys.readouterr().err


def test_no_download_message_when_cached(monkeypatch):
    transcriber, _ = _transcriber(monkeypatch, cached=True)
    window = FakeWindow()
    cli._preload_speech(FakeVoiceIO(transcriber), window, FakeAssistant(), FakeArgs())
    assert window.events == []


def test_hugging_face_telemetry_is_off():
    import os

    assert os.environ.get("HF_HUB_DISABLE_TELEMETRY") == "1"


def test_icons_are_shipped_with_the_package():
    assets = ROOT / "src" / "alnitak" / "assets"
    assert (assets / "alnitak.ico").stat().st_size > 1000
    assert (assets / "alnitak.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert '"assets/*.ico"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_installer_never_asks_for_administrator_rights():
    iss = (ROOT / "packaging" / "alnitak.iss").read_text(encoding="utf-8")
    assert re.search(r"^PrivilegesRequired=lowest$", iss, re.M)
    assert "AppId={{DB6951E7-B051-4019-97B6-070E80BA33D5}" in iss  # never change: upgrades
    assert "UninstallDelete" not in iss  # notes and settings survive an uninstall


def test_frozen_app_has_no_console_and_no_upx():
    spec = (ROOT / "packaging" / "alnitak.spec").read_text(encoding="utf-8")
    assert "console=False" in spec and "upx=True" not in spec
