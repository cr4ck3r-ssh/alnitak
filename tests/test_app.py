"""Desktop launcher and Settings window logic (no window is opened here)."""

import json
import sys

import pytest

from alnitak import app, config
from alnitak.settings_window import apply_form, form_from_config


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path / "home"))
    return tmp_path / "home"


def test_clean_startup_defaults_and_bad_values():
    assert config.clean_startup(None) == config.DEFAULT_STARTUP
    cleaned = config.clean_startup({"voice": "yes", "talk_key": "ESC", "whisper_model": "large",
                                    "wake_sensitivity": 9, "solid": 1, "speak": False})
    assert cleaned["voice"] is True and cleaned["talk_key"] == "f9"
    assert cleaned["whisper_model"] == "base" and cleaned["wake_sensitivity"] == 1.0
    assert cleaned["solid"] is False and cleaned["speak"] is False


def test_clean_startup_accepts_valid_values():
    cleaned = config.clean_startup({"talk_key": "F8", "whisper_model": "small",
                                    "wake_sensitivity": 0.5, "voice": False, "wake": True})
    assert cleaned["talk_key"] == "f8" and cleaned["whisper_model"] == "small"
    assert cleaned["wake_sensitivity"] == 0.5
    assert cleaned["voice"] is True  # the wake word needs the voice stack


def test_bool_is_not_a_sensitivity():
    assert config.clean_startup({"wake_sensitivity": True})["wake_sensitivity"] == 1.0


def test_settings_survive_save_and_load(home):
    cfg = config.Config()
    cfg.startup = dict(config.DEFAULT_STARTUP, talk_key="f7", wake=True)
    config.save(cfg)
    loaded = config.load()
    assert loaded.startup["talk_key"] == "f7" and loaded.startup["wake"] is True


def test_load_rejects_hostile_values(home):
    home.mkdir(parents=True)
    (home / "config.json").write_text(json.dumps({
        "language": "xx; rm", "wake_word": "a b\nc", "apps": ["not", "a", "dict"],
        "llm": {"enabled": "true", "model": "qwen 2\n--evil"},
        "startup": {"talk_key": "f9; calc", "whisper_model": "../../x"},
    }), encoding="utf-8")
    cfg = config.load()
    assert cfg.language == "auto" and cfg.wake_word == "alnitak" and cfg.apps == {}
    assert cfg.llm["enabled"] is False and "model" not in cfg.llm
    assert cfg.startup == config.DEFAULT_STARTUP


def _form(**changes):
    form = form_from_config(config.Config())
    form.update(changes)
    return form


def test_apply_form_valid():
    cfg = config.Config()
    error = apply_form(cfg, _form(language="fr", wake=True, wake_word="Jarvis", llm=True,
                                  llm_model="llama3.2:3b", talk_key="f8", speak=False))
    assert error is None
    assert cfg.language == "fr" and cfg.wake_word == "jarvis"
    assert cfg.llm["enabled"] is True and cfg.llm["model"] == "llama3.2:3b"
    assert cfg.startup["talk_key"] == "f8" and cfg.startup["speak"] is False
    assert cfg.startup["wake"] is True and cfg.startup["voice"] is True


@pytest.mark.parametrize("changes, error", [
    ({"wake": True, "wake_word": "ab"}, "set_bad_word"),
    ({"wake": True, "wake_word": "hola mundo"}, "set_bad_word"),
    ({"llm": True, "llm_model": "qwen; calc"}, "set_bad_model"),
    ({"llm": True, "llm_model": ""}, "set_bad_model"),
])
def test_apply_form_refuses_and_changes_nothing(changes, error):
    cfg = config.Config()
    before = (cfg.language, cfg.wake_word, dict(cfg.llm), dict(cfg.startup))
    assert apply_form(cfg, _form(language="de", **changes)) == error
    assert (cfg.language, cfg.wake_word, dict(cfg.llm), dict(cfg.startup)) == before


def test_bad_word_is_ignored_while_wake_is_off():
    cfg = config.Config()
    assert apply_form(cfg, _form(wake=False, wake_word="x")) is None
    assert cfg.wake_word == "alnitak"


def test_startup_args_follow_settings():
    cfg = config.Config()
    cfg.startup = dict(config.DEFAULT_STARTUP, voice=False, wake=True, talk_key="f6",
                       whisper_model="tiny", speak=False, solid=True)
    args = app.startup_args(cfg)
    assert args.hud and args.voice and args.wake and args.solid and args.no_speak
    assert args.key == "f6" and args.model == "tiny" and not args.enter_to_talk
    assert not args.llm and args.llm_model is None  # the model comes from cfg.llm


def test_missing_voice_modules(monkeypatch):
    present = {"numpy", "pynput"}
    monkeypatch.setattr(app.importlib.util, "find_spec",
                        lambda name: object() if name in present else None)
    assert app.missing_voice_modules(speak=False) == ["sounddevice", "faster_whisper"]
    assert app.missing_voice_modules(speak=True)[-1] == "pyttsx3"


def test_relaunch_command(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert app.relaunch_command() == [sys.executable]
    monkeypatch.setattr(sys, "frozen", False)
    command = app.relaunch_command()
    assert command[1:] == ["-m", "alnitak.app"]


def test_single_instance(home):
    first = app.SingleInstance(home / "app.lock")
    second = app.SingleInstance(home / "app.lock")
    assert first.acquire()
    try:
        assert not second.acquire()
    finally:
        first.release()
    assert second.acquire()
    second.release()


def test_second_copy_only_says_already_running(home, monkeypatch):
    shown = []
    monkeypatch.setattr(app, "_message", lambda title, text, error=False: shown.append(text))
    holder = app.SingleInstance(home / "app.lock")
    assert holder.acquire()
    try:
        assert app.main() == 0
    finally:
        holder.release()
    assert len(shown) == 1 and "Alnitak" in shown[0]



def test_no_message_placeholder_collides_with_t_parameters():
    """t(key, lang, **kwargs): a "{key}" or "{lang}" placeholder can never be filled (it crashed
    the desktop app at startup with "got multiple values for argument 'key'")."""
    import string

    from alnitak.i18n import M

    for name, table in M.items():
        for text in table.values():
            fields = {field for _, field, _, _ in string.Formatter().parse(text) if field}
            assert not fields & {"key", "lang"}, name


def test_startup_notice_renders_in_every_language(home, monkeypatch):
    """Run main() up to the HUD and render the notice it would show, in all five languages."""
    from alnitak import cli
    from alnitak.intents import LANGS

    monkeypatch.setattr(app, "missing_voice_modules", lambda speak: [])
    seen = []

    def fake_run_hud(cfg, args, on_settings=None, notice=None):
        seen.extend(notice(lang) for lang in LANGS)
        return 0

    monkeypatch.setattr(cli, "_run_hud", fake_run_hud)
    assert app.main() == 0
    assert len(seen) == 5 and all("F9" in text for text in seen)



def test_selftest_reports_every_check(tmp_path, monkeypatch):
    """The CI self-check of the frozen app: all imports load, and a failure is reported."""
    report = tmp_path / "selftest.txt"
    assert app.main(["--selftest", str(report)]) in (0, 1)  # CI has no voice extras installed
    lines = report.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 10 and all(line[:5] in ("ok   ", "FAIL ") for line in lines)
    assert "ok   icon" in lines

    def broken():
        raise ModuleNotFoundError("No module named 'yaml'")

    monkeypatch.setattr(app, "_check_model_download", broken)
    second = tmp_path / "selftest2.txt"
    assert app.selftest(second) == 1
    assert "FAIL model download: ModuleNotFoundError" in second.read_text(encoding="utf-8")


def test_release_workflow_is_least_privilege():
    from pathlib import Path

    workflow = (Path(__file__).resolve().parent.parent / ".github" / "workflows"
                / "release.yml").read_text(encoding="utf-8")
    assert "permissions:\n  contents: read" in workflow  # default for every job
    assert "persist-credentials: false" in workflow
    assert "--selftest" in workflow and "attest-build-provenance" in workflow
    assert "pull_request_target" not in workflow
