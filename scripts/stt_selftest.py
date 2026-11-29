import os
import sys
import time
import wave

import numpy as np
import pyttsx3

from alnitak.intents import parse
from alnitak.voice import Transcriber, pick_voice

scratch = os.environ["KIROCREW_SCRATCH"]
engine = pyttsx3.init()
voices = engine.getProperty("voices")
print("voices:", [v.name for v in voices])

phrases = {
    "en": "Open calculator",
    "es": "Anota: comprar leche mañana",
    "fr": "Ouvre le navigateur",
    "pt": "Organiza as transferências",
    "de": "Öffne den Rechner",
}
transcriber = Transcriber("base")
for lang, phrase in phrases.items():
    voice = pick_voice(voices, lang)
    if voice is None:
        print(f"[{lang}] no installed voice, skipped")
        continue
    engine.setProperty("voice", voice.id)
    path = os.path.join(scratch, f"tts_{lang}.wav")
    engine.save_to_file(phrase, path)
    engine.runAndWait()
    with wave.open(path) as wav:
        rate, channels = wav.getframerate(), wav.getnchannels()
        data = np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.int16)
    audio = data.reshape(-1, channels)[:, 0].astype("float32") / 32768.0
    if rate != 16000:  # naive resample is enough for a speech test
        audio = np.interp(np.linspace(0, len(audio), int(len(audio) * 16000 / rate)),
                          np.arange(len(audio)), audio).astype("float32")
    start = time.time()
    text = transcriber(audio, "en")
    intent = parse(text, "en")
    print(f"[{lang}] voice={voice.name!r}\n   said:  {phrase}\n   heard: {text}\n"
          f"   intent: {intent}  ({time.time() - start:.1f}s)")
    sys.stdout.flush()
