"""Final pre-release review: fuzzing of the pure parsers and proofs of two security claims."""

import builtins
import os
import queue
import random
import threading
import time

import pytest

from alnitak.intents import parse
from alnitak.llm import validate
from alnitak.text import clean
from alnitak.voice import SAMPLE_RATE, VoiceIO
from alnitak.wake import WakeGate, WakeListener, match_wake

TOKENS = ["abre", "open", "copia", "copy", "al", "to", "portapapeles", "clipboard", "timer", "10",
          "minutos", "minutes", "alnitak", "hey", "en", "descargas", "downloads", "carpeta",
          "folder", "busca", "google", "internet", "crea", "una", "recuérdame", "remind", "me",
          "ventana", "window", "cierra", "close", "notas", "ayer", "nota:", "note", "hora",
          "time", "organiza", "deshaz", "undo", "volumen", "sube", "mute", "primero", "first",
          "github.com", "https://a.b/c", "9" * 30, "\u202e", "\x1b[2J", "\x00", "ñandú", "日本",
          "☃", "((", "[a-", "\\", "$", "^", ".*", "{q}", "%s", "' OR 1=1 --", "<script>", "../.."]


def _random_text(rnd: random.Random) -> str:
    parts = []
    for _ in range(rnd.randint(0, 14)):
        if rnd.random() < 0.7:
            parts.append(rnd.choice(TOKENS))
        else:
            parts.append("".join(chr(rnd.choice([rnd.randint(32, 126), rnd.randint(0, 0x2FF),
                                                 rnd.randint(0x200B, 0x206F),
                                                 rnd.randint(0x1F300, 0x1F64F)]))
                                 for _ in range(rnd.randint(1, 12))))
    return rnd.choice([" ", "  ", ", ", ""]).join(parts)


def test_fuzz_parsers_never_raise_and_return_sane_values():
    rnd = random.Random(20261129)
    started = time.perf_counter()
    for _ in range(6000):
        text = _random_text(rnd)
        intent = parse(text, rnd.choice(["es", "en", "fr", "pt", "de"]))
        assert intent is None or (isinstance(intent.name, str) and isinstance(intent.arg, str))
        matched, rest = match_wake(text)
        assert isinstance(matched, bool) and isinstance(rest, str)
        cleaned = clean(text)
        assert "\x1b" not in cleaned and "\x00" not in cleaned and "\u202e" not in cleaned
        gate = WakeGate()
        assert gate.process(text) in (None,) or gate.process(text)[0] in ("command", "ack", "limit")
    assert time.perf_counter() - started < 20


def test_fuzz_model_output_validation_never_raises_and_stays_inside_the_allow_list():
    rnd = random.Random(7)
    allowed = {"time", "date", "volume_up", "volume_down", "mute", "open_app", "open_folder",
               "find", "web_search", "note_add", "notes_read", "timer", "window", "organize",
               "make_folder", "llm_reply"}
    values = [None, 0, 1.5, True, [], {}, "", "x", "downloads", "600|call", "close", "../..",
              "clip_copy", "exit", "open_url", "C:\\Windows", "a" * 600, "\x1b[2J", "10|\x00"]
    names = list(allowed) + ["clip_copy", "clip_clear", "open_url", "undo", "exit", "help",
                             "open_result", "wake_pause", "reply", "none", "", None, 5]
    for _ in range(8000):
        obj = rnd.choice([
            {"intent": rnd.choice(names), "arg": rnd.choice(values), "reply": rnd.choice(values)},
            rnd.choice(values), [rnd.choice(values)], {"intent": rnd.choice(values)},
        ])
        result = validate(obj, "en")
        assert result is None or result.name in allowed


# ---- claim: nothing answers a confirmation except the physical talk key -------------------------

class Talk:
    key_name = "F9"

    def __init__(self):
        self.q = queue.Queue()

    def get(self):
        return self.q.get(timeout=5)


def test_wake_path_can_never_answer_a_pending_confirmation():
    talk, script = Talk(), queue.Queue()
    io = VoiceIO(talk, lambda audio, hint, prompt=None: script.get(timeout=5), speaker=None)
    handled = []
    threading.Thread(target=io.pump, args=(handled.append,), daemon=True).start()

    answer = []
    asker = threading.Thread(target=lambda: answer.append(io.confirm("¿Cierro la ventana? ")),
                             daemon=True)
    asker.start()
    for _ in range(100):
        if io._waiter is not None:
            break
        time.sleep(0.02)
    assert io._waiter is not None

    commands = []
    listener = WakeListener(lambda *a, **k: "", commands.append, gate=WakeGate())
    for spoken in ("Alnitak, yes", "Alnitak, sí", "Alnitak", "yes", "sí claro"):
        listener.interpret(spoken)  # what a video or a stranger could say through the speakers
    assert answer == [] and io._waiter is not None   # still waiting for the physical key
    # They were only queued as ordinary commands (a bare "Alnitak" opens a follow-up window):
    assert commands == ["yes", "sí", "yes"]

    script.put("sí")
    talk.q.put([0.0] * SAMPLE_RATE)                   # the person holds the key and answers
    asker.join(5)
    assert answer == [True]
    talk.q.put(None)


# ---- claim: listening never writes audio or transcripts to disk ---------------------------------

def test_wake_listening_touches_no_files(monkeypatch):
    np = pytest.importorskip("numpy")
    opened = []
    real_open, real_os_open = builtins.open, os.open

    def spy_open(*args, **kwargs):
        opened.append(("open", args[:1]))
        return real_open(*args, **kwargs)

    def spy_os_open(*args, **kwargs):
        opened.append(("os.open", args[:1]))
        return real_os_open(*args, **kwargs)

    heard = []
    listener = WakeListener(lambda audio, hint, prompt=None: heard.append(1) or "private chatter",
                            lambda text: None, gate=WakeGate())
    monkeypatch.setattr(builtins, "open", spy_open)
    monkeypatch.setattr(os, "open", spy_os_open)
    for level in [0.05] * 12 + [0.8] * 14 + [0.05] * 16:
        block = np.full((1024, 1), 0.1 if level > 0.5 else 1e-4, dtype="float32")
        listener.step(block, level)
    monkeypatch.undo()
    assert heard and opened == []
