"""Hands-free activation: say "Alnitak, open the calculator" without touching a key.

How it works, and why it is built this way:

* The microphone is watched with a simple loudness detector. Only when someone speaks is that
  short utterance transcribed (locally, by the same Whisper model as push-to-talk).
* If the utterance starts with the wake word, the rest is the command. If it is only the wake
  word, the next utterance (within a few seconds) is the command. Everything else is thrown
  away on the spot: it is not shown, logged or kept. Audio is never written to disk.
* Alnitak ignores the microphone while it is speaking, so it cannot trigger itself.
* Confirmations (organize files, close a window) are never answered through this path. They
  need the physical talk key, so a video or another person cannot say "yes" for you.
* Saying "stop listening" pauses it. Only holding the talk key resumes it.
* At most ten spoken commands per minute are accepted.
"""

from __future__ import annotations

import difflib
import queue
import re
import threading
import time
from collections import deque

from .text import fold
from .voice import SAMPLE_RATE, rms_to_level

DEFAULT_WORD = "alnitak"
CARRIERS = {"hey", "hi", "hello", "ok", "okay", "oye", "hola", "ola", "oi", "hallo", "salut",
            "bonjour", "ei", "eh"}
FOLLOWUP_SECONDS = 7.0
MAX_COMMANDS_PER_MINUTE = 10
BLOCK = 1024  # samples per audio block (64 ms at 16 kHz)
_PUNCTUATION = " ,.:;!?¿¡-—…\"'"


def valid_word(word: str) -> bool:
    return bool(re.fullmatch(r"[a-zñáéíóúü]{3,20}", word.lower()))


def match_wake(text: str, word: str = DEFAULT_WORD, threshold: float = 0.72):
    """Return ``(True, command)`` if ``text`` starts with the wake word, else ``(False, text)``.

    Speech recognition spells a made-up name many ways ("Alnitak", "Al Nitak", "Alnitac"), so the
    first one or two words are compared with the wake word by similarity.
    """
    word = fold(word)
    folded = fold(text)
    tokens = [(m.group(), m.end()) for m in re.finditer(r"[a-z0-9]+", folded)]
    start = 1 if tokens and tokens[0][0] in CARRIERS else 0
    for take in (1, 2):
        group = tokens[start:start + take]
        if len(group) < take:
            continue
        candidate = "".join(token for token, _ in group)
        if abs(len(candidate) - len(word)) > 3:
            continue
        if difflib.SequenceMatcher(None, candidate, word).ratio() >= threshold:
            return True, text[group[-1][1]:].strip(_PUNCTUATION)
    return False, text


class Segmenter:
    """Cuts a stream of audio blocks into utterances using loudness only (no model)."""

    def __init__(self, block_s: float = BLOCK / SAMPLE_RATE, min_level: float = 0.25,
                 rise: float = 0.2, min_speech: float = 0.25, end_silence: float = 0.7,
                 max_s: float = 8.0, preroll: float = 0.3):
        self.block_s, self.min_level, self.rise = block_s, min_level, rise
        self.min_speech, self.end_silence, self.max_s = min_speech, end_silence, max_s
        self._pre = deque(maxlen=max(1, int(preroll / block_s)))
        self.floor = 0.0
        self.reset()

    def reset(self) -> None:
        self._pre.clear()
        self._blocks, self._speaking = [], False
        self._speech_s = self._silence_s = 0.0
        self._level_sum = 0.0

    def feed(self, block, level: float):
        """Return the list of blocks of a finished utterance, or None."""
        if not self._speaking:
            if level > max(self.min_level, self.floor + self.rise):
                self._speaking = True
                self._blocks = list(self._pre) + [block]
                self._pre.clear()
                self._speech_s, self._silence_s = self.block_s, 0.0
                self._level_sum = level
            else:
                self.floor += (level - self.floor) * 0.05  # follow the room's background noise
                self._pre.append(block)
            return None
        self._blocks.append(block)
        self._level_sum += level
        if level > max(0.2, self.floor + 0.1):
            self._speech_s += self.block_s
            self._silence_s = 0.0
        else:
            self._silence_s += self.block_s
        too_long = len(self._blocks) * self.block_s >= self.max_s
        if self._silence_s >= self.end_silence or too_long:
            done = self._blocks if self._speech_s >= self.min_speech else None
            if too_long and self._silence_s == 0.0:
                # Never-ending sound is the room, not a person: raise the baseline above it.
                self.floor = max(self.floor, 0.9 * self._level_sum / len(self._blocks))
            self.reset()
            return done
        return None


class WakeGate:
    """Decides what a transcribed utterance means. Pure logic with an injectable clock."""

    def __init__(self, word: str = DEFAULT_WORD, clock=time.monotonic,
                 followup: float = FOLLOWUP_SECONDS, per_minute: int = MAX_COMMANDS_PER_MINUTE):
        self.word, self.clock = word, clock
        self.followup, self.per_minute = followup, per_minute
        self.paused = False
        self._until = 0.0
        self._history = deque()

    @property
    def following(self) -> bool:
        return self.clock() < self._until

    def _allowed(self) -> bool:
        now = self.clock()
        while self._history and now - self._history[0] > 60:
            self._history.popleft()
        if len(self._history) >= self.per_minute:
            return False
        self._history.append(now)
        return True

    def process(self, text: str):
        """Return ("command", text), ("ack", ""), ("limit", "") or None (ignore, forget)."""
        if self.paused or not text.strip():
            return None
        matched, rest = match_wake(text, self.word)
        if matched and not rest:
            self._until = self.clock() + self.followup
            return ("ack", "")
        if matched or self.following:
            command = rest if matched else text.strip()
            self._until = 0.0
            if len(command) < 2:
                return None
            return ("command", command) if self._allowed() else ("limit", "")
        return None


class WakeListener:
    """Runs the always-on microphone. ``on_command(text)`` is called for accepted commands."""

    def __init__(self, transcriber, on_command, on_event=None, word: str = DEFAULT_WORD,
                 speaker=None, lang=lambda: "en", sensitivity: float = 1.0, gate=None):
        self.transcriber, self.on_command = transcriber, on_command
        self.on_event, self.word, self.speaker, self.lang = on_event, word, speaker, lang
        self.gate = gate or WakeGate(word)
        self.segmenter = Segmenter(min_level=0.25 / max(0.25, sensitivity),
                                   rise=0.2 / max(0.25, sensitivity))
        self.level = 0.0
        self.key_name = "F9"  # the physical key that resumes a paused listener
        self._suspended, self._quiet_until, self._was_following = False, 0.0, False
        self._queue = queue.Queue(maxsize=300)
        self._stop = threading.Event()
        self._stream = None

    # --- controls -------------------------------------------------------------------------
    @property
    def paused(self) -> bool:
        return self.gate.paused

    def pause(self) -> None:
        self.gate.paused = True
        self._emit("paused")

    def resume(self) -> None:
        """Only the physical talk key calls this."""
        if self.gate.paused:
            self.gate.paused = False
            self._emit("resumed")

    def suspend(self, value: bool) -> None:
        """Held while the talk key is down, so push-to-talk and wake word never double up."""
        self._suspended = value
        if value:
            self.segmenter.reset()
        else:
            self._quiet_until = time.monotonic() + 0.5

    def _emit(self, kind: str, text: str = "") -> None:
        if self.on_event:
            try:
                self.on_event(kind, text)
            except Exception:  # noqa: BLE001 - UI problems must not stop listening
                pass

    # --- audio ------------------------------------------------------------------------------
    def start(self) -> None:
        import sounddevice as sd

        self._stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                      blocksize=BLOCK, callback=self._callback)
        self._stream.start()
        threading.Thread(target=self._worker, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def _callback(self, indata, frames, time_info, status) -> None:
        level = rms_to_level(float((indata.astype("float64") ** 2).mean() ** 0.5))
        self.level = level
        try:
            self._queue.put_nowait((indata.copy(), level))
        except queue.Full:
            pass  # transcription is behind: drop audio rather than grow without bound

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                block, level = self._queue.get(timeout=0.2)
            except queue.Empty:
                self.step(None, 0.0)
                continue
            self.step(block, level)

    def _muted(self) -> bool:
        busy = getattr(self.speaker, "busy", False)
        if busy:
            self._quiet_until = time.monotonic() + 0.6  # its own voice must not be heard
        return self._suspended or self.gate.paused or time.monotonic() < self._quiet_until

    def step(self, block, level: float) -> None:
        """Process one audio block (``None`` is a heartbeat used to expire the follow-up window)."""
        following = self.gate.following
        if self._was_following and not following:
            self._emit("followup_end")
        self._was_following = following
        if block is None:
            return
        if self._muted():
            self.segmenter.reset()
            return
        utterance = self.segmenter.feed(block, level)
        if utterance is not None:
            self._handle(utterance)

    def _handle(self, blocks) -> None:
        import numpy as np

        audio = np.concatenate(blocks)[:, 0] if getattr(blocks[0], "ndim", 1) == 2 \
            else np.concatenate(blocks)
        try:
            text = self.transcriber(audio, self.lang(), prompt=self.word.capitalize())
        except Exception:  # noqa: BLE001 - a failed transcription is simply a missed utterance
            return
        self.interpret(text)

    def interpret(self, text: str) -> None:
        """Apply the gate to a transcript. Text that is not for Alnitak is dropped here."""
        result = self.gate.process(text)
        if result is None:
            return
        kind, command = result
        if kind == "command":
            self._was_following = False
            self._emit("command", command)
            self.on_command(command)
        else:
            self._was_following = kind == "ack"
            self._emit(kind)
