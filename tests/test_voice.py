from types import SimpleNamespace

from alnitak.assistant import Assistant
from alnitak.config import Config
from alnitak.voice import SAMPLE_RATE, VoiceIO, is_yes, pick_voice, run


def test_is_yes():
    assert is_yes("Sí, claro")
    assert is_yes("Oui.")
    assert is_yes("ja")
    assert is_yes("Yes please")
    assert not is_yes("no")
    assert not is_yes("nein danke")
    assert not is_yes("quizá más tarde")
    assert not is_yes("")


def _voice(name, voice_id, languages=()):
    return SimpleNamespace(name=name, id=voice_id, languages=list(languages))


def test_pick_voice():
    voices = [
        _voice("Microsoft David Desktop - English (United States)", "TTS_EN-US_DAVID"),
        _voice("Microsoft Sabina Desktop - Spanish (Mexico)", "TTS_ES-MX_SABINA"),
        _voice("Hedda", "de-voice", [b"de-DE"]),
        _voice("Amelie", "x", ["fr_CA"]),
    ]
    assert pick_voice(voices, "es").id == "TTS_ES-MX_SABINA"
    assert pick_voice(voices, "en").name.startswith("Microsoft David")
    assert pick_voice(voices, "de").name == "Hedda"
    assert pick_voice(voices, "fr").name == "Amelie"
    assert pick_voice(voices, "pt") is None


class FakeTalk:
    key_name = "F9"

    def __init__(self, clips):
        self.clips = list(clips)

    def get(self):
        return self.clips.pop(0) if self.clips else None


class FakeSpeaker:
    def __init__(self):
        self.spoken = []

    def say(self, text, lang):
        self.spoken.append((text, lang))


def _clip(seconds=1.0):
    return [0.0] * int(SAMPLE_RATE * seconds)


def _transcriber(script):
    queue = list(script)
    return lambda audio, hint: queue.pop(0)


def test_voice_loop_executes_commands_and_speaks(tmp_path, monkeypatch):
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path / "home"))
    speaker = FakeSpeaker()
    talk = FakeTalk([_clip(0.1), _clip(), _clip(), _clip()])  # first clip is too short
    io = VoiceIO(talk, _transcriber(["anota: llamar a Ana", "mis notas", "salir"]), speaker)
    bot = Assistant(Config(language="es", notes_dir=str(tmp_path / "notes")), io, catalog={})
    io.bind(bot)
    run(bot, io)
    assert speaker.spoken[0] == ("Nota guardada.", "es")
    assert any("llamar a Ana" in text for text, _ in speaker.spoken)
    assert speaker.spoken[-1] == ("Hasta luego.", "es")


def test_voice_confirmation_defaults_to_no(tmp_path):
    speaker = FakeSpeaker()
    io = VoiceIO(FakeTalk([_clip()]), _transcriber(["mmm quizá"]), speaker)
    assert io.confirm("¿Continúo? (sí/no) ") is False
    io = VoiceIO(FakeTalk([_clip()]), _transcriber(["sí"]), speaker)
    assert io.confirm("¿Continúo? (sí/no) ") is True
    io = VoiceIO(FakeTalk([]), _transcriber([]), speaker)  # no audio at all
    assert io.confirm("¿Continúo?") is False
