"""Push-to-talk voice front end: hold a key, speak, release.

Heavy dependencies (sounddevice, faster-whisper, pyttsx3, pynput) are imported lazily
so the text-only assistant keeps working without them. Install them with
``pip install -e ".[voice]"``.
"""

from __future__ import annotations

import math
import os
import queue
import re
import sys
import threading
import time

from .i18n import YES
from .intents import LANGS
from .text import clean, fold, words

# The speech model is downloaded once from Hugging Face. Do not send their usage telemetry, and
# do not fill the log with the "no symlinks on Windows" notice. A person can still override both.
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

SAMPLE_RATE = 16000
MIN_SECONDS = 0.3
NO_WORDS = {"no", "non", "nao", "nein", "nope", "cancela", "cancel", "annule", "abbrechen"}
LANG_NAMES = {
    "es": ("spanish", "espanol"),
    "en": ("english",),
    "fr": ("french", "francais"),
    "pt": ("portuguese", "portugues"),
    "de": ("german", "deutsch"),
}


class MissingVoiceDeps(RuntimeError):
    pass


def require(*modules: str) -> None:
    import importlib

    missing = []
    for name in modules:
        try:
            importlib.import_module(name)
        except ImportError:
            missing.append(name)
    if missing:
        raise MissingVoiceDeps(
            "Missing voice dependencies: " + ", ".join(missing)
            + '. Install them with: python -m pip install -e ".[voice]"'
        )


def rms_to_level(rms: float) -> float:
    """Map a microphone RMS (0..1) to 0..1 on a decibel scale: -50 dB is silence, -10 dB is full."""
    if rms <= 1e-6:
        return 0.0
    return max(0.0, min(1.0, (20 * math.log10(rms) + 50) / 40))


def is_yes(text: str) -> bool:
    tokens = set(words(fold(text)))
    if tokens & NO_WORDS:
        return False
    return bool(tokens & {y for y in YES if len(y) > 1})


def pick_voice(voices, lang: str):
    """Return the first installed TTS voice that speaks ``lang`` (or None)."""
    names = LANG_NAMES.get(lang, ())
    code = re.compile(rf"(?<![a-z]){lang}[-_]")
    for voice in voices:
        langs = getattr(voice, "languages", None) or []
        decoded = " ".join(
            item.decode("utf-8", "ignore") if isinstance(item, bytes) else str(item)
            for item in langs
        )
        haystack = fold(f"{voice.name} {voice.id} {decoded}")
        if code.search(haystack) or any(name in haystack for name in names):
            return voice
    return None


class Recorder:
    def __init__(self):
        self._chunks = []
        self._stream = None
        self.level = 0.0  # 0..1, updated from the audio thread while recording

    def start(self) -> None:
        import sounddevice as sd

        self._chunks = []
        self.level = 0.0
        self._stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                      callback=self._callback)
        self._stream.start()

    def _callback(self, indata, frames, time_info, status) -> None:
        self._chunks.append(indata.copy())
        self.level = rms_to_level(float((indata.astype("float64") ** 2).mean() ** 0.5))

    def stop(self):
        import numpy as np

        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        self.level = 0.0
        if not self._chunks:
            return np.zeros(0, dtype="float32")
        return np.concatenate(self._chunks)[:, 0]


MAX_RECORD_SECONDS = 30  # a stuck key or button never leaves the microphone open


class PushTalk:
    """Record while something is held: ``begin()`` on press, ``end()`` on release.

    Both may be called from any thread (the pynput hook, the HUD's button). The HUD's ● button
    uses this directly, so voice works where global hotkeys do not (Wayland, or macOS without
    the Input Monitoring permission)."""

    key_name = "●"

    def __init__(self, recorder=None):
        self._recorder = recorder or Recorder()
        self._queue = queue.Queue()
        self._recording = False
        self._expired = False  # the cap stopped it: wait for a real release before recording
        self._lock = threading.Lock()
        self._timer = None
        self.on_state = None  # optional callback: "listening" / "thinking"

    @property
    def recording(self) -> bool:
        return self._recording

    def begin(self) -> None:
        with self._lock:
            # A held key keeps sending "pressed" (auto-repeat): after the cap, those must not
            # reopen the microphone until the key or button actually comes up.
            if self._recording or self._expired:
                return
            try:
                self._recorder.start()
            except Exception as exc:  # noqa: BLE001 - surface microphone errors to the reader
                self._queue.put(exc)
                return
            self._recording = True
            self._timer = threading.Timer(MAX_RECORD_SECONDS, self._finish, args=(True,))
            self._timer.daemon = True
            self._timer.start()
        if self.on_state:
            self.on_state("listening")

    def end(self) -> None:
        """The key or button was released."""
        self._finish(False)

    def _finish(self, expired: bool) -> None:
        with self._lock:
            if not self._recording:
                if not expired:
                    self._expired = False  # the release that re-arms after the cap
                return
            self._recording = False
            self._expired = expired
            if self._timer is not None:
                if not expired:
                    self._timer.cancel()
                self._timer = None
            try:
                audio = self._recorder.stop()
            except Exception as exc:  # noqa: BLE001
                audio = exc
        if self.on_state:
            self.on_state("thinking")
        self._queue.put(audio)

    @property
    def level(self) -> float:
        return self._recorder.level

    def get(self):
        while True:
            try:
                item = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue
            if isinstance(item, Exception):
                raise item
            return item


ButtonTalk = PushTalk  # only the HUD button, no global hook


def global_hotkeys_available() -> bool:
    """False where a global key hook cannot work: a Wayland session (Linux) or no display."""
    if sys.platform.startswith("linux"):
        if os.environ.get("XDG_SESSION_TYPE") == "wayland" or os.environ.get("WAYLAND_DISPLAY"):
            return False
        return bool(os.environ.get("DISPLAY"))
    return True


class HotkeyTalk(PushTalk):
    """Hold ``key`` anywhere on the system to record (global hotkey via pynput)."""

    def __init__(self, key: str = "f9", recorder=None):
        from pynput import keyboard

        super().__init__(recorder)
        self.key_name = key
        self._key = self._parse(keyboard, key)
        self._listener = keyboard.Listener(on_press=self._press, on_release=self._release)
        self._listener.daemon = True
        self._listener.start()

    @staticmethod
    def _parse(keyboard, name: str):
        if len(name) == 1:
            return keyboard.KeyCode.from_char(name.lower())
        try:
            return keyboard.Key[name.lower()]
        except KeyError:
            raise ValueError(f"unknown key '{name}' (examples: f9, f8, space, caps_lock)") from None

    def _press(self, key) -> None:
        if key == self._key:
            self.begin()

    def _release(self, key) -> None:
        if key == self._key:
            self.end()


class EnterTalk:
    """Fallback without global hotkeys: Enter starts recording, Enter stops it."""

    key_name = "Enter"

    def __init__(self, recorder=None):
        self._recorder = recorder or Recorder()

    @property
    def level(self) -> float:
        return self._recorder.level

    def get(self):
        try:
            input("[Enter] to start recording... ")
            self._recorder.start()
            input("[Enter] to stop. ")
        except EOFError:
            return None
        return self._recorder.stop()


class Transcriber:
    """Speech to text with faster-whisper; language is auto-detected within our five."""

    # Exact Hugging Face commits of the Systran/faster-whisper-* models. Downloading a fixed
    # commit means a changed or replaced model upstream is never picked up silently. Other
    # names (e.g. --model large-v3 on the command line) fall back to the latest version.
    REVISIONS = {
        "tiny": "d90ca5fe260221311c53c58e660288d3deb8d356",
        "base": "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66",
        "small": "536b0662742c02347bc0e980a01041f333bce120",
        "medium": "08e178d48790749d25932bbc082711ddcfdfbc4f",
    }

    def __init__(self, model_size: str = "base"):
        self.model_size = model_size
        self._model = None
        self._lock = threading.Lock()  # push-to-talk and the wake word share one model

    def _load(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8",
                                       revision=self.REVISIONS.get(self.model_size))
        return self._model

    @classmethod
    def is_cached(cls, model_size: str) -> bool:
        """True when the model is already on this computer (no network is used to check)."""
        try:
            from faster_whisper.utils import download_model

            download_model(model_size, local_files_only=True,
                           revision=cls.REVISIONS.get(model_size))
            return True
        except Exception:  # noqa: BLE001 - not cached, or the cache is unreadable
            return False

    def preload(self, on_download=None) -> None:
        """Load the model now instead of on the first command. ``on_download()`` is called first
        when it must be downloaded (once, needs internet), so the window can say so."""
        with self._lock:
            if self._model is not None:
                return
            if on_download is not None and not self.is_cached(self.model_size):
                on_download()
            self._load()

    def __call__(self, audio, hint: str = "en", prompt=None) -> str:
        """Transcribe ``audio``. ``prompt`` biases how a word is spelled (the wake word)."""
        with self._lock:
            model = self._load()
            options = {"beam_size": 1, "vad_filter": True}
            if prompt:
                options["initial_prompt"] = prompt
            segments, info = model.transcribe(audio, language=None, **options)
            if info.language not in LANGS or info.language_probability < 0.5:
                segments, info = model.transcribe(audio, language=hint, **options)
            return " ".join(segment.text.strip() for segment in segments).strip()


class Speaker:
    """Text to speech on one dedicated thread, so timers and replies never overlap or clash."""

    def __init__(self):
        self._queue = queue.Queue()
        self._thread = None

    def say(self, text: str, lang: str) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._worker, daemon=True)
            self._thread.start()
        self._queue.put((text, lang))

    def _worker(self) -> None:
        engine = None
        while True:
            text, lang = self._queue.get()
            try:
                if engine is None:
                    import pyttsx3

                    engine = pyttsx3.init()
                voice = pick_voice(engine.getProperty("voices"), lang)
                if voice is not None:
                    engine.setProperty("voice", voice.id)
                # SAPI reads <tags> as markup; spoken text must never be interpreted as such
                engine.say(text.replace("<", " ").replace(">", " "))
                engine.runAndWait()
            except Exception as exc:  # noqa: BLE001 - speech is best effort
                print(f"(speech error: {exc})", file=sys.stderr)
            finally:
                self._queue.task_done()

    @property
    def busy(self) -> bool:
        return self._queue.unfinished_tasks > 0

    def drain(self, timeout: float = 20.0) -> None:
        """Wait until everything queued has been spoken."""
        deadline = time.monotonic() + timeout
        while self._queue.unfinished_tasks and time.monotonic() < deadline:
            time.sleep(0.05)

class VoiceIO:
    """Same two methods as ``ConsoleIO`` (say, confirm), driven by voice."""

    def __init__(self, talk, transcriber, speaker=None):
        self.talk = talk
        self.transcriber = transcriber
        self.speaker = speaker
        self._lang = lambda: "en"
        self.threaded = False  # True while pump() owns the microphone queue
        self._waiter = None

    def bind(self, assistant) -> None:
        self._lang = lambda: assistant.lang

    def listen(self):
        """Block until one utterance is transcribed. Returns None on Ctrl+C or end of input."""
        while True:
            try:
                audio = self.talk.get()
            except (KeyboardInterrupt, EOFError):
                return None
            if audio is None:
                return None
            if len(audio) < MIN_SECONDS * SAMPLE_RATE:
                continue
            text = self.transcriber(audio, self._lang())
            if text:
                return text

    def say(self, message: str) -> None:
        message = clean(message)
        print(message)
        if self.speaker is not None:
            spoken = message.strip().splitlines()[0] if message.strip() else ""
            if spoken:
                self.speaker.say(spoken, self._lang())

    def drain(self) -> None:
        drain = getattr(self.speaker, "drain", None)
        if drain:
            drain()

    def pump(self, handle) -> None:
        """Listener-thread loop: the only reader of the microphone while ``threaded`` is set.

        A pending confirmation takes the next utterance; everything else goes to ``handle``.
        """
        self.threaded = True
        while True:
            text = self.listen()
            if text is None:
                return
            waiter, self._waiter = self._waiter, None
            if waiter is not None:
                waiter[1].append(is_yes(text))
                waiter[0].set()
            else:
                handle(text)

    def confirm(self, prompt: str) -> bool:
        self.say(prompt.strip())
        self.drain()  # do not record our own voice
        print(f"(hold {self.talk.key_name} and answer yes or no)")
        if self.threaded:
            done, box = threading.Event(), []
            self._waiter = (done, box)
            done.wait(60)
            self._waiter = None
            return bool(box and box[0])
        answer = self.listen()
        if answer:
            print(f"> {answer}")
        return bool(answer) and is_yes(answer)


def run(assistant, io: VoiceIO) -> None:
    print(f"Hold {io.talk.key_name} to talk. Say 'exit' or press Ctrl+C to quit.")
    while True:
        text = io.listen()
        if text is None:
            break
        print(f"> {text}")
        if not assistant.handle(text):
            break
    io.drain()
    assistant.close()
