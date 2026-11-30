import pytest

from alnitak import cli
from alnitak.assistant import Assistant
from alnitak.config import Config
from alnitak.wake import (CARRIERS, FOLLOWUP_SECONDS, MAX_COMMANDS_PER_MINUTE, Segmenter,
                          WakeGate, WakeListener, match_wake, valid_word)


@pytest.mark.parametrize("text, rest", [
    ("Alnitak, open the calculator", "open the calculator"),
    ("alnitak abre la calculadora", "abre la calculadora"),
    ("Hey Alnitak what time is it?", "what time is it"),
    ("Oye Alnitak, qué hora es", "qué hora es"),
    ("Al Nitak, ouvre le navigateur", "ouvre le navigateur"),
    ("Al-itak, open the calculator.", "open the calculator"),
    ("Alnitac: mach den Rechner auf", "mach den Rechner auf"),
    ("ALNITAK!", ""),
    ("Alnitak", ""),
    ("alnitack abre o navegador", "abre o navegador"),
    ("Hola alnitak", ""),
])
def test_wake_word_variants_are_recognised(text, rest):
    assert match_wake(text) == (True, rest)


@pytest.mark.parametrize("text", [
    "Alnico, open the calculator", "An analytic close the window", "open the calculator",
    "what time is it", "Alice open the calculator", "Al Nico", "Italiano abre calculadora",
    "I said alnitak earlier but now open the door", "", "   ", "alarm at six", "anything alnitak",
    "please alnitak open it",
])
def test_look_alikes_and_normal_speech_are_not_wake_words(text):
    assert match_wake(text)[0] is False


def test_custom_wake_word():
    assert match_wake("Jarvis abre Chrome", "jarvis") == (True, "abre Chrome")
    assert match_wake("Alnitak abre Chrome", "jarvis")[0] is False
    assert valid_word("nova") and valid_word("Ñandú") and not valid_word("ab")
    assert not valid_word("a" * 21) and not valid_word("two words") and not valid_word("x;rm")
    assert "hey" in CARRIERS


# ------------------------------------------------------------ loudness segmentation

def _feed(segmenter, levels):
    out = []
    for i, level in enumerate(levels):
        done = segmenter.feed(i, level)
        if done is not None:
            out.append(done)
    return out


def test_segmenter_returns_one_utterance_with_a_little_context_before_it():
    segmenter = Segmenter()
    utterances = _feed(segmenter, [0.05] * 20 + [0.8] * 15 + [0.05] * 20)
    assert len(utterances) == 1
    blocks = utterances[0]
    assert blocks[0] < 20 and 20 in blocks and 34 in blocks  # pre-roll + the speech
    assert len(blocks) < 40


def test_segmenter_ignores_clicks_and_keeps_short_words():
    segmenter = Segmenter()
    assert _feed(segmenter, [0.05] * 10 + [0.9] * 2 + [0.05] * 20) == []  # 128 ms: a click
    assert len(_feed(segmenter, [0.05] * 10 + [0.8] * 6 + [0.05] * 20)) == 1  # 384 ms: a word


def test_segmenter_cuts_very_long_speech():
    segmenter = Segmenter(max_s=2.0)
    done = _feed(segmenter, [0.05] * 5 + [0.8] * 200)
    assert done and len(done[0]) * segmenter.block_s <= 2.2


def test_constant_background_noise_stops_triggering():
    segmenter = Segmenter()
    first = _feed(segmenter, [0.3] * 300)  # a fan: loud but never changing
    later = _feed(segmenter, [0.3] * 600)
    assert len(first) <= 2 and later == []


# ------------------------------------------------------------ what an utterance means

class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_gate_one_sentence_and_follow_up_flow():
    clock = Clock()
    gate = WakeGate(clock=clock)
    assert gate.process("open the calculator") is None          # not for Alnitak: forgotten
    assert gate.process("Alnitak, open the calculator") == ("command", "open the calculator")
    assert gate.process("Alnitak") == ("ack", "")
    clock.now += 3
    assert gate.process("what time is it") == ("command", "what time is it")
    assert gate.process("and now this") is None  # the window closed after one command


def test_gate_follow_up_window_expires():
    clock = Clock()
    gate = WakeGate(clock=clock)
    gate.process("Alnitak")
    clock.now += FOLLOWUP_SECONDS + 1
    assert gate.process("what time is it") is None


def test_gate_pause_and_rate_limit():
    clock = Clock()
    gate = WakeGate(clock=clock)
    gate.paused = True
    assert gate.process("Alnitak, what time is it") is None and gate.process("Alnitak") is None
    gate.paused = False
    results = [gate.process("Alnitak, what time is it")
               for _ in range(MAX_COMMANDS_PER_MINUTE + 2)]
    assert [r[0] for r in results] == ["command"] * MAX_COMMANDS_PER_MINUTE + ["limit"] * 2
    clock.now += 61
    assert gate.process("Alnitak, what time is it")[0] == "command"


# ------------------------------------------------------------ the listener (no microphone)

np = pytest.importorskip("numpy")


class Speaker:
    busy = False


def _make(transcript, **kwargs):
    heard_by_model, commands, events = [], [], []

    def transcriber(audio, hint, prompt=None):
        heard_by_model.append((len(audio), hint, prompt))
        return transcript

    listener = WakeListener(transcriber, commands.append, lambda k, t="": events.append(k),
                            gate=WakeGate(), **kwargs)
    return listener, heard_by_model, commands, events


def _speak_through(listener, levels):
    for level in levels:
        block = np.full((1024, 1), 0.1 if level > 0.5 else 1e-4, dtype="float32")
        listener.step(block, level)


UTTERANCE = [0.05] * 12 + [0.8] * 14 + [0.05] * 16


def test_listener_runs_a_wake_command_and_biases_the_spelling():
    listener, model, commands, events = _make("Alnitak, abre la calculadora")
    _speak_through(listener, UTTERANCE)
    assert commands == ["abre la calculadora"] and events == ["command"]
    assert model and model[0][2] == "Alnitak"


def test_listener_drops_speech_that_is_not_for_it_without_a_trace():
    secret = "my password is hunter2 and my bank is trusted"
    listener, model, commands, events = _make(secret)
    _speak_through(listener, UTTERANCE * 3)
    assert commands == [] and events == [] and len(model) == 3
    assert secret not in repr(vars(listener)) and secret not in repr(vars(listener.gate))


def test_listener_is_deaf_while_alnitak_speaks_and_while_the_talk_key_is_down():
    speaker = Speaker()
    listener, model, commands, _ = _make("Alnitak, what time is it", speaker=speaker)
    speaker.busy = True
    _speak_through(listener, UTTERANCE)
    assert model == [] and commands == []                 # it must not hear itself
    speaker.busy = False
    listener._quiet_until = 0
    listener.suspend(True)
    _speak_through(listener, UTTERANCE)
    assert model == []                                     # push-to-talk has priority
    listener.suspend(False)
    listener._quiet_until = 0
    _speak_through(listener, UTTERANCE)
    assert commands == ["what time is it"]


def test_pause_stops_everything_until_the_key_resumes():
    listener, model, commands, events = _make("Alnitak, what time is it")
    listener.pause()
    _speak_through(listener, UTTERANCE)
    assert model == [] and commands == [] and listener.paused
    listener.resume()
    _speak_through(listener, UTTERANCE)
    assert commands == ["what time is it"] and events[:2] == ["paused", "resumed"]


def test_bare_wake_word_acknowledges_then_takes_the_next_utterance():
    texts = iter(["Alnitak", "what time is it"])
    commands, events = [], []
    listener = WakeListener(lambda audio, hint, prompt=None: next(texts), commands.append,
                            lambda k, t="": events.append(k), gate=WakeGate())
    _speak_through(listener, UTTERANCE)
    _speak_through(listener, UTTERANCE)
    assert events == ["ack", "command"] and commands == ["what time is it"]


# ------------------------------------------------------------ glue

class FakeControl:
    key_name = "F9"

    def __init__(self):
        self.calls = []

    def pause(self):
        self.calls.append("pause")

    def resume(self):
        self.calls.append("resume")


class FakeIO:
    def __init__(self):
        self.out = []

    def say(self, message):
        self.out.append(message)

    def confirm(self, prompt):
        return False


def test_stop_listening_command(tmp_path, monkeypatch):
    monkeypatch.setenv("ALNITAK_HOME", str(tmp_path))
    io = FakeIO()
    bot = Assistant(Config(language="es"), io, catalog={})
    bot.handle("deja de escuchar")
    assert "no está activa" in io.out[-1]
    bot.wake_control = FakeControl()
    bot.handle("deja de escuchar")
    bot.handle("empieza a escuchar")
    assert bot.wake_control.calls == ["pause", "resume"]
    assert "F9" in io.out[-2] and io.out[-1] == "Escuchando de nuevo."


def test_wake_requires_the_physical_key():
    args = cli.build_parser().parse_args(["--wake", "--enter-to-talk"])
    with pytest.raises(ValueError, match="physical key"):
        cli._check_wake(args)
    args = cli.build_parser().parse_args(["--wake"])
    cli._check_wake(args)
    assert args.voice is True and args.wake_sensitivity == 1.0


def test_a_short_pause_after_the_wake_word_does_not_split_the_sentence():
    """'Alnitak, ... abre la calculadora' with a natural 0.8 s pause must stay one utterance."""
    segmenter = Segmenter()
    pause_blocks = int(0.8 / segmenter.block_s)
    levels = [0.05] * 10 + [0.8] * 8 + [0.05] * pause_blocks + [0.8] * 15 + [0.05] * 25
    assert len(_feed(segmenter, levels)) == 1


def test_bare_wake_word_is_acknowledged_without_speaking(monkeypatch):
    """Speaking 'Yes?' muted the microphone while the person went on with the command."""
    import queue as queue_module

    spoken = []

    class FakeSpeaker:
        busy = False

        def say(self, *args):
            spoken.append(args)

    class FakeTalk:
        key_name = "F9"
        on_state = None

    class FakeVoiceIO:
        transcriber = staticmethod(lambda *a, **k: "")
        speaker = FakeSpeaker()
        talk = FakeTalk()

    class FakeWindow:
        def __init__(self):
            self.posts = []
            self.wake_word = "alnitak"

        def post(self, kind, value=None):
            self.posts.append((kind, value))

    monkeypatch.setattr(WakeListener, "start", lambda self: None)
    args = cli.build_parser().parse_args(["--wake"])
    io = FakeIO()
    bot = Assistant(Config(language="es"), io, catalog={})
    window = FakeWindow()
    listener = cli._start_wake(Config(), args, FakeVoiceIO(), bot, queue_module.Queue(), window)
    listener.interpret("Alnitak")
    assert ("text", "Dime.") in window.posts and ("state", "listening") in window.posts
    assert spoken == [] and io.out == []  # nothing was said aloud
