"""Rule-based command parser for Spanish, English, French, Portuguese and German.

The parser works on accent-folded text (see ``text.fold``). It needs no model and
no network, so behaviour is predictable. A local LLM can be added later as a
fallback for sentences these rules do not understand.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .text import fold, words

LANGS = ("es", "en", "fr", "pt", "de")


@dataclass(frozen=True)
class Intent:
    name: str  # open_app, open_folder, organize, undo, note_add, notes_read, ...
    lang: str
    arg: str = ""


def _alt(items) -> str:
    return "|".join(re.escape(i) for i in sorted(set(items), key=len, reverse=True))


def _flat(table: dict) -> list:
    return [w for ws in table.values() for w in ws]


POLITE = {
    "es": ["por favor", "puedes", "podrias", "podria"],
    "en": ["please", "can you", "could you", "would you"],
    "fr": ["s il te plait", "s il vous plait", "peux tu", "peux-tu", "pourrais tu"],
    "pt": ["por favor", "pode", "podes", "poderia"],
    "de": ["bitte", "kannst du bitte", "kannst du", "konntest du"],
}

OPEN = {
    "es": ["abre", "abrir", "ejecuta", "lanza", "inicia", "arranca"],
    "en": ["open", "launch", "start", "run"],
    "fr": ["ouvre", "ouvrir", "lance", "lancer", "demarre", "demarrer"],
    "pt": ["abre", "abrir", "inicia", "iniciar", "executa", "executar", "lanca"],
    "de": ["offne", "oeffne", "starte", "start"],
}

NOTE_ADD = {
    "es": ["toma nota", "toma una nota", "agrega una nota", "agrega nota", "anade una nota",
           "guarda una nota", "anota", "apunta", "nota"],
    "en": ["take a note", "take note", "add a note", "make a note", "note down", "jot down",
           "write down", "note"],
    "fr": ["prends note", "prends une note", "ajoute une note", "notez", "note"],
    "pt": ["toma nota", "adiciona uma nota", "anota", "anote", "apontar", "nota"],
    "de": ["mach eine notiz", "neue notiz", "notiere", "schreibe auf", "notiz"],
}

NOTES_READ = {
    "es": ["mis notas", "las notas", "notas de hoy"],
    "en": ["my notes", "the notes", "today s notes", "notes of today"],
    "fr": ["mes notes", "les notes", "notes du jour"],
    "pt": ["minhas notas", "as notas", "notas de hoje"],
    "de": ["meine notizen", "die notizen", "notizen von heute"],
}

ORGANIZE = {
    "es": ["organiza", "organizar", "ordena", "ordenar", "acomoda"],
    "en": ["organize", "organise", "sort", "tidy", "clean up"],
    "fr": ["organise", "organiser", "range", "ranger", "trie", "trier"],
    "pt": ["organiza", "organizar", "ordena", "arruma", "arrumar"],
    "de": ["organisiere", "sortiere", "ordne", "raume auf", "raume", "aufraumen"],
}

UNDO = ["undo", "deshaz", "deshacer", "annule", "annuler", "desfaz", "desfazer", "ruckgangig"]
MUTE = ["mute", "unmute", "muet", "mudo", "silencia", "silenciar", "mutea", "silencio",
        "silence", "stumm", "stummschalten", "coupe le son"]
VOLUME_WORDS = ["volumen", "volume", "lautstarke", "son", "sound", "sonido", "som", "audio"]
VOLUME_UP = ["sube", "subir", "aumenta", "aumentar", "up", "raise", "increase", "louder",
             "monte", "monter", "augmente", "augmenter", "sobe", "lauter", "erhohe", "hoher"]
VOLUME_DOWN = ["baja", "bajar", "disminuye", "reduce", "down", "lower", "decrease", "quieter",
               "baisse", "baisser", "diminue", "reduis", "baixa", "baixar", "diminui", "leiser",
               "senke", "verringere", "runter"]

EXIT = ["salir", "adios", "hasta luego", "chao", "exit", "quit", "bye", "goodbye", "quitter",
        "au revoir", "sortir", "sair", "tchau", "adeus", "beenden", "tschuss",
        "auf wiedersehen"]
HELP = ["ayuda", "help", "aide", "ajuda", "hilfe", "?"]

FOLDERS = {
    "downloads": ["descargas", "downloads", "download", "telechargements", "transferencias",
                  "baixados", "herunterladen"],
    "desktop": ["escritorio", "desktop", "bureau", "area de trabalho", "schreibtisch"],
    "documents": ["documentos", "documents", "dokumente"],
}
FOLDER_WORDS = {"carpeta", "folder", "dossier", "pasta", "ordner", "directorio", "de", "da", "do",
                "des", "der", "du", "the", "la", "el", "le", "mi", "mis", "my", "mon", "mes",
                "meu", "minha", "mein", "meine", "den", "die", "das", "os", "as", "o", "a",
                "los", "las", "les", "auf", "ma"}

FILLER = {"el", "la", "los", "las", "un", "una", "the", "a", "an", "le", "les", "l", "une", "o",
          "os", "as", "um", "uma", "der", "die", "das", "den", "dem", "ein", "eine", "mi", "mon",
          "my", "por", "favor", "please", "bitte", "plait", "s", "il", "vous", "te", "app",
          "aplicacion", "aplicativo", "application", "programa", "programme", "program",
          "anwendung"}

# Distinctive words per language, used only to pick the reply language.
VOCAB = {
    "es": "abre abrir ejecuta lanza inicia anota apunta mis las los el descargas escritorio "
          "documentos carpeta sube baja volumen silencia deshaz deshacer ordena organiza por "
          "favor nota notas una un hoy",
    "en": "open launch start run note notes take organize organise sort tidy downloads desktop "
          "documents folder volume up down mute undo the my a an please today",
    "fr": "ouvre ouvrir lance demarre notez notes organise range trie telechargements bureau "
          "dossier monte baisse diminue augmente muet annule annuler le la les mon mes une "
          "plait vous",
    "pt": "abre abrir inicia executa anota nota notas organiza ordena arruma transferencias "
          "area trabalho pasta sobe baixa aumenta diminui silencia mudo desfaz desfazer o os as "
          "meu minha minhas uma por favor hoje",
    "de": "offne oeffne starte notiere notiz notizen organisiere sortiere ordne aufraumen raume "
          "herunterladen schreibtisch dokumente ordner lautstarke lauter leiser stumm "
          "ruckgangig der die das mein meine bitte heute",
}
_VOCAB = {lang: set(text.split()) for lang, text in VOCAB.items()}

_POLITE_RE = re.compile(rf"^(?:(?:{_alt(_flat(POLITE))})\b\s*,?\s*)+")
_NOTE_RE = re.compile(rf"^(?:{_alt(_flat(NOTE_ADD))})\b\s*(?::|-|que\b|that\b|dass\b)?\s*(.+)$")
_NOTES_READ_RE = re.compile(rf"\b(?:{_alt(_flat(NOTES_READ))})\b")
_UNDO_RE = re.compile(rf"\b(?:{_alt(UNDO)})\b")
_MUTE_RE = re.compile(rf"\b(?:{_alt(MUTE)})\b")
_VOLUME_RE = re.compile(rf"\b(?:{_alt(VOLUME_WORDS)})\b")
_UP_RE = re.compile(rf"\b(?:{_alt(VOLUME_UP)})\b")
_DOWN_RE = re.compile(rf"\b(?:{_alt(VOLUME_DOWN)})\b")
_ORGANIZE_RE = re.compile(rf"\b(?:{_alt(_flat(ORGANIZE))})\b")
_OPEN_RE = re.compile(rf"^(?:{_alt(_flat(OPEN))})\b\s*(.*)$")
_FOLDER_ALIASES = sorted(
    ((alias, key) for key, aliases in FOLDERS.items() for alias in aliases),
    key=lambda pair: len(pair[0]),
    reverse=True,
)


def detect_lang(core: str, fallback: str) -> str:
    tokens = words(core)
    scores = {lang: sum(1 for t in tokens if t in vocab) for lang, vocab in _VOCAB.items()}
    best = max(scores.values())
    if best == 0:
        return fallback
    leaders = [lang for lang, score in scores.items() if score == best]
    return fallback if fallback in leaders else leaders[0]


def find_folder(core: str):
    """Return the folder key (downloads/desktop/documents) mentioned in ``core``."""
    for alias, key in _FOLDER_ALIASES:
        if re.search(rf"\b{re.escape(alias)}\b", core):
            return key
    return None


def _strip_edges(tokens: list) -> list:
    while tokens and tokens[0] in FILLER:
        tokens = tokens[1:]
    while tokens and tokens[-1] in FILLER:
        tokens = tokens[:-1]
    return tokens


def _open_target(rest: str) -> Intent:
    """Decide between opening a folder and opening an application."""
    tokens = words(rest)
    key = find_folder(rest)
    if key:
        leftovers = [t for t in tokens if t not in FOLDER_WORDS and t not in FILLER]
        alias_tokens = {t for alias, k in _FOLDER_ALIASES if k == key for t in alias.split()}
        if all(t in alias_tokens for t in leftovers):
            return Intent("open_folder", "", key)
    return Intent("open_app", "", " ".join(_strip_edges(tokens)))


def parse(text: str, fallback: str = "en"):
    raw = text.strip().lstrip("¿¡ ")
    folded = fold(raw)
    polite = _POLITE_RE.match(folded)
    start = polite.end() if polite else 0
    base, fbase = raw[start:], folded[start:]
    core = fbase.rstrip(" .!?¿¡")
    base = base[: len(core)]
    if fbase.strip() in HELP:
        return Intent("help", detect_lang(fbase.strip(), fallback))
    if not core:
        return None
    lang = detect_lang(core, fallback)

    def done(intent: Intent) -> Intent:
        return Intent(intent.name, lang, intent.arg)

    if core in EXIT:
        return done(Intent("exit", lang))
    if core in HELP or fbase.strip() in HELP:
        return done(Intent("help", lang))

    note = _NOTE_RE.match(core)
    if note:
        content = base[note.start(1):].strip()
        if content:
            return done(Intent("note_add", lang, content))
    if _NOTES_READ_RE.search(core):
        return done(Intent("notes_read", lang))
    if _UNDO_RE.search(core):
        return done(Intent("undo", lang))
    if _MUTE_RE.search(core):
        return done(Intent("mute", lang))
    has_volume = _VOLUME_RE.search(core)
    if _UP_RE.search(core) and (has_volume or "louder" in core or "lauter" in core):
        return done(Intent("volume_up", lang))
    if _DOWN_RE.search(core) and (has_volume or "quieter" in core or "leiser" in core):
        return done(Intent("volume_down", lang))
    if _ORGANIZE_RE.search(core):
        return done(Intent("organize", lang, find_folder(core) or "downloads"))
    opened = _OPEN_RE.match(core)
    if opened:
        rest = opened.group(1).strip()
        if not rest:
            return done(Intent("open_app", lang, ""))
        return done(_open_target(rest))
    return None
