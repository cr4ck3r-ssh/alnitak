"""Wake-word self-test with synthetic speech (Windows voices) and the real Whisper model.

Feeds audio through the same path as the microphone (segmenter -> Whisper -> gate) and prints
what was heard and what Alnitak decided. WAV files come from scripts/make_wake_audio.ps1.
Usage: python -u scripts/wake_selftest.py AUDIO_DIR
"""

import sys
import time
import wave
from pathlib import Path

import numpy as np

from alnitak.voice import SAMPLE_RATE, Transcriber, rms_to_level
from alnitak.wake import BLOCK, WakeGate, WakeListener

folder = Path(sys.argv[1])


def load(name):
    with wave.open(str(folder / f"{name}.wav")) as wav:
        rate, channels = wav.getframerate(), wav.getnchannels()
        data = np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.int16)
    audio = data.reshape(-1, channels)[:, 0].astype("float32") / 32768.0
    if rate != SAMPLE_RATE:
        audio = np.interp(np.linspace(0, len(audio), int(len(audio) * SAMPLE_RATE / rate)),
                          np.arange(len(audio)), audio).astype("float32")
    return audio


transcriber = Transcriber("base")
started = time.time()
transcriber(np.zeros(SAMPLE_RATE, dtype="float32"), "en")  # load the model once
print(f"model ready in {time.time() - started:.1f}s", flush=True)


def run(names, label):
    heard, commands, events = [], [], []

    def spy(audio, hint, prompt=None):
        text = transcriber(audio, hint, prompt=prompt)
        heard.append(text)
        return text

    listener = WakeListener(spy, commands.append, lambda kind, text="": events.append(kind),
                            gate=WakeGate())
    quiet = np.full(SAMPLE_RATE, 1e-4, dtype="float32")
    for name in names:
        audio = np.concatenate([quiet, load(name), quiet, quiet])
        for i in range(0, len(audio) - BLOCK, BLOCK):
            block = audio[i:i + BLOCK].reshape(-1, 1)
            level = rms_to_level(float(np.sqrt((block.astype("float64") ** 2).mean())))
            listener.step(block, level)
    print(f"\n== {label}")
    for text in heard:
        print(f"   heard: {text!r}")
    print(f"   events: {events} | commands run: {commands}", flush=True)


run(["a1", "a2"], "wake word + command in one sentence (David, Zira)")
run(["b1", "b2"], "wake word alone, then the command")
run(["c1", "c2", "c3", "c4"], "no wake word / look-alikes: nothing may run")
print(f"\ntotal {time.time() - started:.1f}s")
