"""The ● talk button and the global-hotkey fallback (Linux Wayland, macOS)."""

import threading

import pytest

from alnitak import cli, voice


class FakeRecorder:
    def __init__(self, fail=False):
        self.level, self.started, self.fail = 0.0, 0, fail

    def start(self):
        if self.fail:
            raise OSError("no microphone")
        self.started += 1

    def stop(self):
        return [0.5] * 16000  # stands in for the audio array; CI has no numpy


def test_hold_records_once_and_delivers_audio():
    talk = voice.ButtonTalk(FakeRecorder())
    states = []
    talk.on_state = states.append
    talk.begin()
    talk.begin()  # a second press while held is ignored
    assert talk.recording and talk._recorder.started == 1
    talk.end()
    talk.end()  # a second release too
    assert not talk.recording and states == ["listening", "thinking"]
    assert len(talk.get()) == 16000


def test_microphone_error_reaches_the_reader():
    talk = voice.ButtonTalk(FakeRecorder(fail=True))
    talk.begin()
    assert not talk.recording
    with pytest.raises(OSError):
        talk.get()


def test_a_stuck_button_closes_the_microphone(monkeypatch):
    monkeypatch.setattr(voice, "MAX_RECORD_SECONDS", 0.05)
    talk = voice.ButtonTalk(FakeRecorder())
    done = threading.Event()
    talk.on_state = lambda state: state == "thinking" and done.set()
    talk.begin()
    assert done.wait(2) and not talk.recording


@pytest.mark.parametrize("platform, env, expected", [
    ("linux", {"XDG_SESSION_TYPE": "wayland", "DISPLAY": ":0"}, False),
    ("linux", {"WAYLAND_DISPLAY": "wayland-0"}, False),
    ("linux", {}, False),  # no display at all
    ("linux", {"DISPLAY": ":0", "XDG_SESSION_TYPE": "x11"}, True),
    ("win32", {}, True),
    ("darwin", {}, True),
])
def test_global_hotkeys_available(monkeypatch, platform, env, expected):
    monkeypatch.setattr(voice.sys, "platform", platform)
    for name in ("XDG_SESSION_TYPE", "WAYLAND_DISPLAY", "DISPLAY"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert voice.global_hotkeys_available() is expected


class Args:
    enter_to_talk, no_speak, key, model = False, True, "f9", "tiny"


@pytest.fixture
def voice_stack(monkeypatch):
    monkeypatch.setattr(voice, "require", lambda *names: None)
    monkeypatch.setattr(voice, "Recorder", FakeRecorder)
    monkeypatch.setattr(voice, "global_hotkeys_available", lambda: True)


def test_hud_falls_back_to_the_button_when_the_hook_fails(voice_stack, monkeypatch):
    def broken(*_a, **_k):
        raise ImportError("this platform is not supported")

    monkeypatch.setattr(voice, "HotkeyTalk", broken)
    io = cli._make_voice_io(Args(), button_ok=True)
    assert type(io.talk) is voice.ButtonTalk and io.talk.key_name == "●"
    with pytest.raises(ImportError):  # the terminal voice mode has no button: say so
        cli._make_voice_io(Args())


def test_wayland_uses_the_button_without_trying_the_hook(voice_stack, monkeypatch):
    monkeypatch.setattr(voice, "global_hotkeys_available", lambda: False)
    monkeypatch.setattr(voice, "HotkeyTalk", lambda *_a: pytest.fail("hook was tried"))
    assert type(cli._make_voice_io(Args(), button_ok=True).talk) is voice.ButtonTalk


def test_an_unknown_key_is_still_reported(voice_stack, monkeypatch):
    def bad_key(*_a):
        raise ValueError("unknown key 'f99'")

    monkeypatch.setattr(voice, "HotkeyTalk", bad_key)
    with pytest.raises(ValueError):
        cli._make_voice_io(Args(), button_ok=True)
