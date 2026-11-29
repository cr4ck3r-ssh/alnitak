import math
import queue
import threading

import pytest

from alnitak import hud
from alnitak.assistant import Assistant
from alnitak.config import Config
from alnitak.intents import parse
from alnitak.voice import SAMPLE_RATE, VoiceIO


@pytest.mark.parametrize(
    "text, name, arg",
    [
        ("minimiza la ventana", "window", "minimize"),
        ("minimize", "window", "minimize"),
        ("réduis la fenêtre", "window", "minimize"),
        ("minimiere das Fenster", "window", "minimize"),
        ("maximiza esta ventana", "window", "maximize"),
        ("maximize the window", "window", "maximize"),
        ("cierra la ventana", "window", "close"),
        ("close this window please", "window", "close"),
        ("ferme la fenêtre", "window", "close"),
        ("fecha a janela", "window", "close"),
        ("schließe das Fenster", "window", "close"),
        ("cambia de ventana", "window", "switch"),
        ("switch window", "window", "switch"),
        ("muestra el escritorio", "window", "show_desktop"),
        ("show desktop", "window", "show_desktop"),
        ("minimiza todo", "window", "show_desktop"),
        ("zeige den Desktop", "window", "show_desktop"),
        ("pon la ventana a la izquierda", "window", "snap_left"),
        ("snap right", "window", "snap_right"),
        ("fenêtre à droite", "window", "snap_right"),
        ("Fenster nach links", "window", "snap_left"),
        ("quiero que cierres la ventana", None, None),  # not a supported phrasing, stays unknown
        ("qué hay en el portapapeles", "clip_read", ""),
        ("what's in the clipboard", "clip_read", ""),
        ("lis le presse-papiers", "clip_read", ""),
        ("o que tem na área de transferência", "clip_read", ""),
        ("was ist in der Zwischenablage", "clip_read", ""),
        ("copia hola mundo al portapapeles", "clip_copy", "hola mundo"),
        ("copia al portapapeles: Hola Mundo", "clip_copy", "Hola Mundo"),
        ("copy Hello World to the clipboard", "clip_copy", "Hello World"),
        ("copie bonjour dans le presse-papiers", "clip_copy", "bonjour"),
        ("copia olá para a área de transferência", "clip_copy", "olá"),
        ("kopiere Hallo in die Zwischenablage", "clip_copy", "Hallo"),
        ("limpia el portapapeles", "clip_clear", ""),
        ("clear the clipboard", "clip_clear", ""),
        ("vide le presse-papiers", "clip_clear", ""),
        ("leere die Zwischenablage", "clip_clear", ""),
        ("guarda el portapapeles en una nota", "clip_note", ""),
        ("save the clipboard as a note", "clip_note", ""),
        ("speichere die Zwischenablage als Notiz", "clip_note", ""),
    ],
)
def test_window_and_clipboard_phrases(text, name, arg):
    intent = parse(text, "en")
    if name is None:
        assert intent is None or intent.name not in ("window", "clip_copy"), intent
        return
    assert intent is not None, text
    assert (intent.name, intent.arg) == (name, arg), text


def test_window_phrases_do_not_swallow_app_names():
    intent = parse("abre Minimize Window Pro", "en")
    assert intent.name == "open_app"
    assert parse("close the door", "en") is None


class FakeIO:
    def __init__(self, answer=True):
        self.out, self.answer, self.prompts = [], answer, []

    def say(self, message):
        self.out.append(message)

    def confirm(self, prompt):
        self.prompts.append(prompt)
        return self.answer


def _bot(tmp_path, monkeypatch, io, lang="es"):
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path / "home"))
    return Assistant(Config(language=lang, notes_dir=str(tmp_path / "notes")), io, catalog={})


def test_window_actions_and_close_needs_confirmation(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr("alnitak.platform_ops.window_action", calls.append)
    monkeypatch.setattr("alnitak.platform_ops.active_window_title", lambda: "Informe.docx")
    io = FakeIO(answer=False)
    bot = _bot(tmp_path, monkeypatch, io)
    bot.handle("minimiza la ventana")
    bot.handle("pon la ventana a la izquierda")
    assert calls == ["minimize", "snap_left"]
    bot.handle("cierra la ventana")
    assert calls == ["minimize", "snap_left"]  # declined
    assert io.prompts == ["¿Cierro «Informe.docx»? (sí/no) "] and io.out[-1] == "Cancelado."
    io.answer = True
    bot.handle("cierra la ventana")
    assert calls[-1] == "close" and io.out[-1] == "Cerrando la ventana."


def test_clipboard_skills(tmp_path, monkeypatch):
    store = {"text": ""}
    monkeypatch.setattr("alnitak.platform_ops.clipboard_get", lambda: store["text"])
    monkeypatch.setattr("alnitak.platform_ops.clipboard_set",
                        lambda text: store.update(text=text))
    io = FakeIO()
    bot = _bot(tmp_path, monkeypatch, io)
    bot.handle("qué hay en el portapapeles")
    assert "vacío" in io.out[-1]
    bot.handle("copia comprar pan al portapapeles")
    assert store["text"] == "comprar pan"
    bot.handle("lee el portapapeles")
    assert io.out[-1] == "En el portapapeles:\ncomprar pan"  # content on its own line
    bot.handle("guarda el portapapeles en una nota")
    bot.handle("mis notas")
    assert any("comprar pan" in line for line in io.out[-2:])
    bot.handle("limpia el portapapeles")
    assert store["text"] == ""
    bot.handle("guarda el portapapeles en una nota")
    assert "vacío" in io.out[-1]


def test_long_clipboard_is_truncated(tmp_path, monkeypatch):
    monkeypatch.setattr("alnitak.platform_ops.clipboard_get", lambda: "x" * 5000)
    io = FakeIO()
    _bot(tmp_path, monkeypatch, io).handle("lee el portapapeles")
    assert len(io.out[-1]) < 1100 and io.out[-1].endswith("...")


# ------------------------------------------------------------------- HUD maths

def test_mix_and_easing():
    assert hud.mix((0, 0, 0), (255, 100, 50), 0) == "#000000"
    assert hud.mix((0, 0, 0), (255, 100, 50), 1) == "#ff6432"
    assert hud.mix((0, 0, 0), (255, 100, 50), 7) == "#ff6432"  # clamped
    assert hud.ease_out_cubic(0) == 0 and hud.ease_out_cubic(1) == 1
    assert hud.ease_out_cubic(0.5) > 0.5


def test_rotations_preserve_length():
    m = hud.matmul(hud.rot_x(0.7), hud.matmul(hud.rot_y(1.3), hud.rot_z(-0.4)))
    x, y, z = hud.apply(m, (1.0, 2.0, 3.0))
    assert math.isclose(math.sqrt(x * x + y * y + z * z), math.sqrt(14), rel_tol=1e-9)


def test_split_front_back_covers_the_loop():
    n = 40
    loop = [(math.cos(2 * math.pi * i / n), 0.0, math.sin(2 * math.pi * i / n)) for i in range(n)]
    front, back = hud.split_front_back(loop)
    assert all(p[2] > 0 for p in front[:-1]) and front[-1][2] <= 0
    assert back[0] == front[-1] and back[-1] == front[0]
    assert len(front) + len(back) == n + 2
    edge_on = [(math.cos(2 * math.pi * i / n), 1.0, 0.5) for i in range(n)]
    assert hud.split_front_back(edge_on)[1] == []
    assert hud.split_front_back([(p[0], p[1], -1.0) for p in edge_on])[0] == []


def test_scene_geometry():
    curves = hud.build_curves(samples=30)
    assert len(curves) == 12 + 5 + 4
    assert all(len(c["pts"]) == 30 and len(c["tilt_m"]) == 3 for c in curves)
    sphere = [c for c in curves if c["radius"] == 1.0]
    for curve in sphere:
        for x, y, z in curve["pts"]:
            assert math.isclose(math.sqrt(x * x + y * y + z * z), 1.0, rel_tol=1e-9)


class FakeHud:
    def __init__(self, answer=True):
        self.posts, self.answer = [], answer

    def post(self, kind, value=None):
        self.posts.append((kind, value))

    def ask(self, prompt):
        self.posts.append(("ask", prompt))
        return self.answer


def test_gui_io_routes_text_and_confirmation():
    window = FakeHud(answer=False)
    io = hud.GuiIO(window)
    io.say("Hola\nsegunda línea")
    assert window.posts[0] == ("text", "Hola\nsegunda línea") and window.posts[1][0] == "speak"
    assert io.confirm("¿Continúo? ") is False
    assert ("ask", "¿Continúo? ") in window.posts


# ------------------------------------------------ voice listener with confirmations

class QueueTalk:
    key_name = "F9"

    def __init__(self):
        self.q = queue.Queue()

    def get(self):
        return self.q.get(timeout=5)


def test_pump_routes_confirmation_answers_away_from_commands():
    talk, script = QueueTalk(), queue.Queue()
    io = VoiceIO(talk, lambda audio, hint: script.get(timeout=5), speaker=None)
    handled, clip = [], [0.0] * SAMPLE_RATE
    thread = threading.Thread(target=io.pump, args=(handled.append,), daemon=True)
    thread.start()

    script.put("mis notas")
    talk.q.put(clip)
    for _ in range(100):
        if handled:
            break
        threading.Event().wait(0.02)
    assert handled == ["mis notas"]

    answer = []
    asker = threading.Thread(target=lambda: answer.append(io.confirm("¿Cierro? ")), daemon=True)
    asker.start()
    for _ in range(100):
        if io._waiter is not None:
            break
        threading.Event().wait(0.02)
    script.put("sí")
    talk.q.put(clip)
    asker.join(5)
    assert answer == [True] and handled == ["mis notas"]  # "sí" was not run as a command

    script.put("hora")
    talk.q.put(clip)
    for _ in range(100):
        if len(handled) == 2:
            break
        threading.Event().wait(0.02)
    assert handled == ["mis notas", "hora"]
    talk.q.put(None)
    thread.join(5)
