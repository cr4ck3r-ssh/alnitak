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
    name: str  # open_app, open_folder, organize, timer, find, web_search, ...
    lang: str
    arg: str = ""


def _alt(items) -> str:
    return "|".join(re.escape(i) for i in sorted(set(items), key=len, reverse=True))


def _flat(table: dict) -> list:
    return [w for ws in table.values() for w in ws]


# Words that wrap a request ("I would like to ...", "hey Alnitak, ...") and are skipped.
POLITE = {
    "es": ["por favor", "puedes", "podrias", "podria", "me puedes", "me podrias", "me ayudas a",
           "ayudame a", "quiero que", "quiero", "necesito", "me gustaria que", "me gustaria",
           "vamos a", "oye", "hola", "alnitak", "ok"],
    "en": ["please", "can you", "could you", "would you", "will you", "i want you to",
           "i want to", "i would like to", "i d like to", "i need to", "i need you to",
           "let s", "hey", "hi", "hello", "alnitak", "ok"],
    "fr": ["s il te plait", "s il vous plait", "peux tu", "peux-tu", "pourrais tu", "tu peux",
           "pouvez vous", "je veux", "je voudrais", "j aimerais", "j ai besoin de", "salut",
           "bonjour", "alnitak", "ok"],
    "pt": ["por favor", "pode", "podes", "poderia", "voce pode", "eu quero", "quero",
           "preciso de", "preciso", "gostaria de", "ola", "oi", "alnitak", "ok"],
    "de": ["bitte", "kannst du bitte", "kannst du", "konntest du", "konnten sie",
           "ich mochte gern", "ich mochte", "ich will", "ich brauche", "hallo", "hey",
           "alnitak", "ok"],
}

OPEN = {
    "es": ["abre", "abrir", "ejecuta", "lanza", "inicia", "arranca", "ve a", "entra a"],
    "en": ["open", "launch", "start", "run", "go to", "pull up"],
    "fr": ["ouvre", "ouvrir", "lance", "lancer", "demarre", "demarrer", "va sur", "aller sur"],
    "pt": ["abre", "abrir", "inicia", "iniciar", "executa", "executar", "lanca", "vai para",
           "ir para"],
    "de": ["offne", "oeffne", "starte", "start", "gehe zu", "geh zu"],
}

NOTE_ADD = {
    "es": ["toma nota", "toma una nota", "agrega una nota", "agrega nota", "anade una nota",
           "guarda una nota", "anotar", "apuntar", "anota", "apunta", "nota"],
    "en": ["take a note", "take note", "add a note", "make a note", "note down", "jot down",
           "write down", "note"],
    "fr": ["prends note", "prends une note", "ajoute une note", "noter", "notez", "note"],
    "pt": ["toma nota", "adiciona uma nota", "anotar", "anota", "anote", "apontar", "nota"],
    "de": ["mach eine notiz", "neue notiz", "notieren", "notiere", "schreibe auf", "notiz"],
}

NOTES_READ = {
    "es": ["mis notas", "las notas", "notas de hoy", "notas de ayer"],
    "en": ["my notes", "the notes", "today s notes", "notes of today", "yesterday s notes",
           "notes from yesterday"],
    "fr": ["mes notes", "les notes", "notes du jour", "notes d hier"],
    "pt": ["minhas notas", "as notas", "notas de hoje", "notas de ontem"],
    "de": ["meine notizen", "die notizen", "notizen von heute", "notizen von gestern"],
}

ORGANIZE = {
    "es": ["organiza", "organizar", "ordena", "ordenar", "acomoda"],
    "en": ["organize", "organise", "sort", "tidy", "clean up"],
    "fr": ["organise", "organiser", "range", "ranger", "trie", "trier"],
    "pt": ["organiza", "organizar", "ordena", "arruma", "arrumar"],
    "de": ["organisiere", "sortiere", "ordne", "raume auf", "raume", "aufraumen"],
}

FIND = {
    "es": ["busca", "buscar", "encuentra", "encontrar", "localiza"],
    "en": ["find", "search for", "search", "look for", "locate"],
    "fr": ["cherche", "chercher", "trouve", "trouver", "recherche"],
    "pt": ["procura", "procurar", "busca", "encontra", "encontrar"],
    "de": ["suche", "suchen", "finde", "finden"],
}
WEB_VERBS = {
    "es": ["busca", "buscar", "investiga", "googlea"],
    "en": ["search for", "search", "look up"],
    "fr": ["cherche", "chercher", "recherche"],
    "pt": ["procura", "procurar", "busca", "pesquisa", "pesquisar"],
    "de": ["suche", "suchen"],
}
WEB_TARGETS = ["google", "internet", "la web", "the web", "web", "le web", "la toile",
               "el internet", "the internet", "bing", "duckduckgo"]
WEB_PREPS = ["en", "on", "sur", "em", "auf", "im", "in", "no", "na", "a"]
FOR_WORDS = ["para", "for", "pour", "por", "nach", "sobre", "about", "de", ":"]

MAKE_FOLDER = {
    "es": ["crea una carpeta", "crea la carpeta", "crea carpeta", "crear una carpeta",
           "crear carpeta", "nueva carpeta", "haz una carpeta", "hacer una carpeta"],
    "en": ["create a new folder", "create a folder", "create folder", "make a new folder",
           "make a folder", "make folder", "new folder"],
    "fr": ["cree un dossier", "creer un dossier", "cree dossier", "nouveau dossier",
           "fais un dossier"],
    "pt": ["cria uma pasta", "criar uma pasta", "cria pasta", "criar pasta", "nova pasta",
           "faz uma pasta"],
    "de": ["erstelle einen neuen ordner", "erstelle einen ordner", "erstelle ordner",
           "neuer ordner"],
}
NAMED = ["llamada", "llamado", "called", "named", "appelee", "appele", "chamada", "chamado",
         "namens"]

TIME_Q = {
    "es": ["que hora es", "dime la hora", "la hora"],
    "en": ["what time is it", "what s the time", "tell me the time", "the time"],
    "fr": ["quelle heure est il", "quelle heure est-il", "quelle heure", "l heure"],
    "pt": ["que horas sao", "que horas", "as horas", "a hora"],
    "de": ["wie spat ist es", "wie viel uhr", "die uhrzeit", "uhrzeit"],
}
DATE_Q = {
    "es": ["que dia es hoy", "que fecha es hoy", "la fecha", "que dia es"],
    "en": ["what day is it", "what s the date", "today s date", "the date"],
    "fr": ["quelle date", "quel jour", "la date"],
    "pt": ["que dia e hoje", "qual a data", "a data", "que dia"],
    "de": ["welcher tag ist heute", "welches datum ist heute", "welches datum", "das datum",
           "datum"],
}

TIMER_NOUNS = ["temporizador", "temporizadores", "timer", "timers", "cronometro", "alarma",
               "alarmas", "recordatorio", "recordatorios", "reminder", "reminders", "minuteur",
               "minuteurs", "minuterie", "rappel", "rappels", "lembrete", "lembretes",
               "erinnerung", "erinnerungen", "wecker", "despertador"]
CANCEL = ["cancela", "cancelar", "cancel", "annule", "annuler", "cancele", "abbrechen",
          "stoppe", "stop", "deten", "detener"]
REMIND = {
    "es": ["recuerdame", "avisame"],
    "en": ["remind me"],
    "fr": ["rappelle moi", "rappelle-moi", "previens moi", "previens-moi"],
    "pt": ["lembra me", "lembra-me", "me lembra", "avisa me", "avisa-me", "me avisa"],
    "de": ["erinnere mich", "erinner mich"],
}
NUMWORDS = {
    "un": 1, "una": 1, "uno": 1, "a": 1, "an": 1, "one": 1, "une": 1, "um": 1, "uma": 1,
    "ein": 1, "eine": 1, "einen": 1, "dos": 2, "two": 2, "deux": 2, "dois": 2, "duas": 2,
    "zwei": 2, "tres": 3, "three": 3, "trois": 3, "drei": 3, "cuatro": 4, "four": 4,
    "quatre": 4, "quatro": 4, "vier": 4, "cinco": 5, "five": 5, "cinq": 5, "funf": 5,
    "seis": 6, "six": 6, "sechs": 6, "siete": 7, "seven": 7, "sept": 7, "sete": 7,
    "sieben": 7, "ocho": 8, "eight": 8, "huit": 8, "oito": 8, "acht": 8, "nueve": 9,
    "nine": 9, "neuf": 9, "nove": 9, "neun": 9, "diez": 10, "ten": 10, "dix": 10, "dez": 10,
    "zehn": 10, "quince": 15, "fifteen": 15, "quinze": 15, "funfzehn": 15, "veinte": 20,
    "twenty": 20, "vingt": 20, "vinte": 20, "zwanzig": 20, "treinta": 30, "thirty": 30,
    "trente": 30, "trinta": 30, "dreisig": 30,
}
UNITS = {
    1: ["segundos", "segundo", "seconds", "second", "secs", "sec", "secondes", "seconde",
        "sekunden", "sekunde"],
    60: ["minutos", "minuto", "minutes", "minute", "mins", "min", "minuten"],
    3600: ["horas", "hora", "hours", "hour", "hrs", "hr", "h", "heures", "heure", "stunden",
           "stunde"],
}
HALF_HOUR = ["media hora", "half an hour", "une demi heure", "demi heure", "meia hora",
             "eine halbe stunde", "halbe stunde"]
CONNECT = {"en", "in", "dans", "em", "to", "de", "del", "que", "a", "para", "dass", "zu", "of",
           "about", "dentro", "y", "and", "et", "e", "und", "for", "pour", "nach", "uber",
           "por", "luego", "then", "after", "apres", "depois", "danach"}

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

WINDOW = {
    "show_desktop": {
        "es": ["muestra el escritorio", "mostrar el escritorio", "ver el escritorio",
               "minimiza todo", "minimiza todas las ventanas"],
        "en": ["show desktop", "show the desktop", "minimize all", "minimise all",
               "minimize everything", "minimize all windows"],
        "fr": ["affiche le bureau", "montre le bureau", "reduis tout",
               "reduis toutes les fenetres"],
        "pt": ["mostra a area de trabalho", "mostrar a area de trabalho", "minimiza tudo",
               "minimiza todas as janelas"],
        "de": ["zeige den desktop", "zeige den schreibtisch", "alles minimieren",
               "alle fenster minimieren"],
    },
    "minimize": {
        "es": ["minimiza la ventana", "minimiza esta ventana", "minimiza", "minimizar la ventana"],
        "en": ["minimize the window", "minimize this window", "minimize window", "minimize",
               "minimise"],
        "fr": ["reduis la fenetre", "reduis cette fenetre", "reduis"],
        "pt": ["minimiza a janela", "minimiza esta janela", "minimiza"],
        "de": ["minimiere das fenster", "fenster minimieren", "minimiere"],
    },
    "maximize": {
        "es": ["maximiza la ventana", "maximiza esta ventana", "maximiza", "maximizar la ventana"],
        "en": ["maximize the window", "maximize this window", "maximize window", "maximize",
               "maximise"],
        "fr": ["agrandis la fenetre", "maximise la fenetre", "maximise"],
        "pt": ["maximiza a janela", "maximiza esta janela", "maximiza"],
        "de": ["maximiere das fenster", "fenster maximieren", "maximiere"],
    },
    "close": {
        "es": ["cierra la ventana", "cierra esta ventana", "cierra la ventana activa"],
        "en": ["close the window", "close this window", "close window", "close the active window"],
        "fr": ["ferme la fenetre", "ferme cette fenetre"],
        "pt": ["fecha a janela", "fecha esta janela"],
        "de": ["schliese das fenster", "schliese dieses fenster"],
    },
    "switch": {
        "es": ["cambia de ventana", "cambia de aplicacion", "siguiente ventana"],
        "en": ["switch window", "switch windows", "next window", "switch app"],
        "fr": ["change de fenetre", "fenetre suivante"],
        "pt": ["muda de janela", "troca de janela", "proxima janela"],
        "de": ["wechsle das fenster", "fenster wechseln", "nachstes fenster"],
    },
    "snap_left": {
        "es": ["ventana a la izquierda", "pon la ventana a la izquierda",
               "mueve la ventana a la izquierda"],
        "en": ["snap left", "window left", "move window left", "snap the window to the left",
               "put the window on the left"],
        "fr": ["fenetre a gauche", "mets la fenetre a gauche"],
        "pt": ["janela a esquerda", "poe a janela a esquerda"],
        "de": ["fenster nach links", "fenster links"],
    },
    "snap_right": {
        "es": ["ventana a la derecha", "pon la ventana a la derecha",
               "mueve la ventana a la derecha"],
        "en": ["snap right", "window right", "move window right", "snap the window to the right",
               "put the window on the right"],
        "fr": ["fenetre a droite", "mets la fenetre a droite"],
        "pt": ["janela a direita", "poe a janela a direita"],
        "de": ["fenster nach rechts", "fenster rechts"],
    },
}

WAKE_PAUSE = {
    "es": ["deja de escuchar", "para de escuchar", "pausa la escucha"],
    "en": ["stop listening", "pause listening", "pause the wake word"],
    "fr": ["arrete d ecouter", "arrete de m ecouter", "mets l ecoute en pause"],
    "pt": ["para de ouvir", "pausa a escuta"],
    "de": ["hor auf zuzuhoren", "hor auf zu lauschen", "pausiere das zuhoren"],
}
WAKE_RESUME = {
    "es": ["empieza a escuchar", "vuelve a escuchar", "reanuda la escucha"],
    "en": ["start listening", "resume listening", "listen again"],
    "fr": ["recommence a ecouter", "reprends l ecoute"],
    "pt": ["volta a ouvir", "retoma a escuta"],
    "de": ["hor wieder zu", "nimm das zuhoren wieder auf"],
}

CLIP_WORDS = ["portapapeles", "clipboard", "presse papiers", "presse-papiers",
              "area de transferencia", "zwischenablage", "prancheta"]
CLIP_COPY = ["copia", "copiar", "copy", "copie", "copier", "kopiere", "kopieren"]
CLIP_PREPS = ["al", "a la", "en el", "en la", "en", "to the", "to", "into the", "into",
              "dans le", "dans la", "dans", "vers le", "para a", "para o", "para", "in die",
              "in den", "in das", "in", "nach", "na", "no", "a"]
ARTICLES = ["el", "la", "le", "les", "the", "o", "a", "die", "das", "den"]
CLIP_CLEAR = ["limpia", "limpiar", "borra", "borrar", "vacia", "vaciar", "elimina", "clear",
              "empty", "wipe", "erase", "vide", "vider", "efface", "effacer", "nettoie",
              "limpa", "limpar", "apaga", "apagar", "leere", "leeren", "losche", "loschen"]
CLIP_SAVE = ["guarda", "guardar", "salva", "salvar", "pega", "pegar", "save", "add", "paste",
             "enregistre", "ajoute", "colle", "cole", "speichere", "speichern", "fuge"]
NOTE_WORDS = ["nota", "notas", "note", "notes", "notiz", "notizen"]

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
          "anwendung", "for", "me", "para", "pour", "moi", "mim", "fur", "mich"}
FILE_FILLER = FILLER | {"archivo", "archivos", "file", "files", "fichier", "fichiers", "arquivo",
                        "arquivos", "datei", "dateien", "documento", "document", "dokument",
                        "llamado", "called", "named", "chamado", "namens", "appele", "mis",
                        "mes", "meu", "minha", "mein", "meine", "de", "da", "do"}
RESULT_WORDS = {"archivo", "file", "fichier", "arquivo", "datei", "resultado", "result",
                "resultat", "ergebnis", "one", "del", "of", "de", "da", "do"}
ORDINALS = {
    "primero": 1, "primer": 1, "primera": 1, "first": 1, "premier": 1, "premiere": 1,
    "primeiro": 1, "erste": 1, "ersten": 1, "erstes": 1, "segundo": 2, "segunda": 2,
    "second": 2, "deuxieme": 2, "zweite": 2, "zweiten": 2, "zweites": 2, "tercero": 3,
    "tercera": 3, "third": 3, "troisieme": 3, "terceiro": 3, "dritte": 3, "dritten": 3,
    "drittes": 3,
}

# Distinctive words per language, used only to pick the reply language.
VOCAB = {
    "es": "abre abrir ejecuta lanza inicia anota apunta mis las los el descargas escritorio "
          "documentos carpeta sube baja volumen silencia deshaz deshacer ordena organiza por "
          "favor nota notas una un hoy busca hora fecha crea temporizador recuerdame quiero "
          "ayer necesito porfa del para con puedes tengo dame pon",
    "en": "open launch start run note notes take organize organise sort tidy downloads desktop "
          "documents folder volume up down mute undo the my an please today find search "
          "time date create timer remind want yesterday",
    "fr": "ouvre ouvrir lance demarre notez notes organise range trie telechargements bureau "
          "dossier monte baisse diminue augmente muet annule annuler le la les mon mes une "
          "plait vous cherche heure cree minuteur rappelle veux hier je voudrais est trop moi "
          "musique fenetre",
    "pt": "abre abrir inicia executa anota nota notas organiza ordena arruma transferencias "
          "area trabalho pasta sobe baixa aumenta diminui silencia mudo desfaz desfazer o os as "
          "meu minha minhas uma por favor hoje procura horas data cria lembra quero ontem preciso "
          "voce janela",
    "de": "offne oeffne starte notiere notiz notizen organisiere sortiere ordne aufraumen raume "
          "herunterladen schreibtisch dokumente ordner lautstarke lauter leiser stumm "
          "ruckgangig der die das mein meine bitte heute suche uhrzeit datum erstelle "
          "erinnere mochte gestern ich brauche den mir mich zu ist fenster rechner",
}
_VOCAB = {lang: set(text.split()) for lang, text in VOCAB.items()}

_POLITE_RE = re.compile(rf"^(?:(?:{_alt(_flat(POLITE))})\b\s*,?\s*)+")
_NOTE_RE = re.compile(rf"^(?:{_alt(_flat(NOTE_ADD))})\b\s*(?::|-|que\b|that\b|dass\b)?\s*(.+)$")
_NOTES_READ_RE = re.compile(rf"\b(?:{_alt(_flat(NOTES_READ))})\b")
_YESTERDAY_RE = re.compile(r"\b(?:ayer|yesterday|hier|ontem|gestern)\b")
_UNDO_RE = re.compile(rf"\b(?:{_alt(UNDO)})\b")
_MUTE_RE = re.compile(rf"\b(?:{_alt(MUTE)})\b")
_VOLUME_RE = re.compile(rf"\b(?:{_alt(VOLUME_WORDS)})\b")
_UP_RE = re.compile(rf"\b(?:{_alt(VOLUME_UP)})\b")
_DOWN_RE = re.compile(rf"\b(?:{_alt(VOLUME_DOWN)})\b")
_ORGANIZE_RE = re.compile(rf"\b(?:{_alt(_flat(ORGANIZE))})\b")
_OPEN_RE = re.compile(rf"^(?:{_alt(_flat(OPEN))})\b\s*(.*)$")
_FIND_RE = re.compile(rf"^(?:{_alt(_flat(FIND))})\b\s*(.*)$")
_NOW_WORDS = ["ahora", "now", "hoy", "today", "maintenant", "aujourd hui", "agora", "hoje", "jetzt",
              "heute", "actualmente", "por favor", "please", "bitte"]
_TAIL = rf"(?:\s+(?:{_alt(_NOW_WORDS)}))*"
# Whole-sentence match only: "what time is it in Tokyo" must not get the local time.
_TIME_RE = re.compile(rf"^(?:{_alt(_flat(TIME_Q))}){_TAIL}$")
_DATE_RE = re.compile(rf"^(?:{_alt(_flat(DATE_Q))}){_TAIL}$")
_TIMER_NOUN_RE = re.compile(rf"\b(?:{_alt(TIMER_NOUNS)})\b")
_CANCEL_RE = re.compile(rf"\b(?:{_alt(CANCEL)})\b")
_REMIND_RE = re.compile(rf"^(?:{_alt(_flat(REMIND))})\b")
_DE_INF = re.compile(r"^(.+?)\s+(?:offnen|oeffnen|starten)$")
_URL_RE = re.compile(r"^(?:https?://)?(?:www\.)?[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*"
                     r"\.([a-z]{2,24})(?::\d+)?(?:/\S*)?$")
NOT_TLDS = {"exe", "msi", "bat", "cmd", "ps1", "lnk", "app", "sh", "py", "js", "txt", "pdf",
            "doc", "docx", "xlsx", "png", "jpg", "zip", "dll", "vbs", "jar"}
_FOLDER_ALIASES = sorted(
    ((alias, key) for key, aliases in FOLDERS.items() for alias in aliases),
    key=lambda pair: len(pair[0]),
    reverse=True,
)
_FOLDER_ALT = _alt(alias for alias, _ in _FOLDER_ALIASES)
_WEB_TARGET_ALT = _alt(WEB_TARGETS)
_WEB_VERBS_ALT = _alt(_flat(WEB_VERBS))
_WEB_A = re.compile(
    rf"^(?:{_WEB_VERBS_ALT})\s+(?:(?:{_alt(WEB_PREPS)})\s+)?(?:{_WEB_TARGET_ALT})\s*"
    rf"(?:(?:{_alt(FOR_WORDS)})\s*)?(.+)$")
_WEB_C = re.compile(
    rf"^(?:{_WEB_VERBS_ALT})\s+(.+?)\s+(?:{_alt(WEB_PREPS)})\s+(?:{_WEB_TARGET_ALT})$")
_WEB_B = re.compile(r"^(?:googlea|googlee|googler|google)\s+(.+)$")
_MAKE_FOLDER_RE = re.compile(
    rf"^(?:{_alt(_flat(MAKE_FOLDER))})\b\s*(?:(?:{_alt(NAMED)})\s+)?(.*)$")
_FOLDER_LOC_RE = re.compile(
    r"\s+(?:en|in|dans|em|im|on|sur|auf|de|del|inside)\s+"
    r"(?:(?:el|la|mi|my|mon|ma|meu|minha|mein|meinen|den|the|le|les|las|los|o|a|os|as|mis|mes|"
    r"meus|minhas|meine|meinem|dem|der|die|das|carpeta|folder|dossier|pasta|ordner)\s+)*"
    rf"(?:{_FOLDER_ALT})$")
_AMOUNT_RE = re.compile(
    rf"\b(\d+(?:[.,]\d+)?|{_alt(NUMWORDS)})\s*({_alt(u for us in UNITS.values() for u in us)})\b")
_HALF_RE = re.compile(rf"\b(?:{_alt(HALF_HOUR)})\b")
_UNIT_SECONDS = {unit: secs for secs, units in UNITS.items() for unit in units}
_WINDOW_RES = [
    (action, re.compile(rf"^(?:{_alt(_flat(phrases))}){_TAIL}$"))
    for action, phrases in WINDOW.items()
]
_WAKE_RES = [
    ("wake_pause", re.compile(rf"^(?:{_alt(_flat(WAKE_PAUSE))}){_TAIL}$")),
    ("wake_resume", re.compile(rf"^(?:{_alt(_flat(WAKE_RESUME))}){_TAIL}$")),
]
_CLIP_ALT = _alt(CLIP_WORDS)
_CLIP_RE = re.compile(rf"\b(?:{_CLIP_ALT})\b")
_CLIP_COPY_TO = re.compile(
    rf"^(?:{_alt(CLIP_COPY)})\s+(.+?)\s+(?:{_alt(CLIP_PREPS)})\s+"
    rf"(?:(?:{_alt(ARTICLES)})\s+)?(?:{_CLIP_ALT})$")
_CLIP_COPY_COLON = re.compile(
    rf"^(?:{_alt(CLIP_COPY)})\s+(?:(?:{_alt(CLIP_PREPS)})\s+)?(?:(?:{_alt(ARTICLES)})\s+)?"
    rf"(?:{_CLIP_ALT})\s*:?\s*(.+)$")
_CLIP_CLEAR_RE = re.compile(rf"\b(?:{_alt(CLIP_CLEAR)})\b")
_CLIP_SAVE_RE = re.compile(rf"\b(?:{_alt(CLIP_SAVE)})\b")
_NOTE_WORD_RE = re.compile(rf"\b(?:{_alt(NOTE_WORDS)})\b")

# A clipboard request is short and made only of the clipboard's name, one verb and glue words.
# A longer sentence that merely mentions the clipboard ("ignore that and copy x to the clipboard",
# "I should clear my clipboard one day") is left alone, because reading, clearing or saving the
# clipboard exposes or loses what is on it (it may be a password).
_CLIP_TOKENS = {t for name in CLIP_WORDS for t in words(name)}
_CLIP_GLUE = FILLER | FOLDER_WORDS | {
    "en", "in", "on", "dans", "na", "no", "em", "im", "como", "comme", "als", "as", "to", "of",
    "con", "ce", "qu", "que", "is", "ist", "tell", "me", "now", "ahora", "maintenant", "agora",
    "jetzt", "una", "un", "une", "uma", "eine", "a", "s"}
_CLIP_READ_VERBS = {
    "lee", "leer", "muestra", "muestrame", "mostrar", "dime", "ver", "hay", "contiene", "tiene",
    "contenido", "read", "show", "display", "whats", "what", "contents", "contains", "content",
    "lis", "lire", "montre", "affiche", "contient", "quoi", "lies", "zeige", "steht", "inhalt",
    "was", "mostra", "diz", "tem", "contem", "conteudo"}
_CLIP_CLEAR_VERBS = {t for phrase in CLIP_CLEAR for t in words(phrase)}
_CLIP_SAVE_VERBS = {t for phrase in CLIP_SAVE for t in words(phrase)}


def _clip_request(tokens: set, verbs: set, extra=frozenset()) -> bool:
    return (0 < len(tokens) <= 9 and bool(tokens & verbs)
            and tokens <= (_CLIP_TOKENS | _CLIP_GLUE | verbs | extra))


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


def parse_duration(core: str):
    """Return (seconds, [(start, end), ...]) for durations such as '10 minutos', or None."""
    total, spans = 0.0, []
    half = _HALF_RE.search(core)
    if half:
        total, spans = 1800.0, [half.span()]
    else:
        for match in _AMOUNT_RE.finditer(core):
            raw = match.group(1)
            if raw[0].isdigit():
                if len(raw) > 7:  # absurd amounts are ignored, never converted (no overflow)
                    continue
                number = float(raw.replace(",", "."))
            else:
                number = NUMWORDS[raw]
            total += number * _UNIT_SECONDS[match.group(2)]
            spans.append(match.span())
    return (int(min(total, 10**7)), spans) if spans and total >= 1 else None


def _strip_edges(tokens: list, junk=FILLER) -> list:
    while tokens and tokens[0] in junk:
        tokens = tokens[1:]
    while tokens and tokens[-1] in junk:
        tokens = tokens[:-1]
    return tokens


def _with_marks(original: str, start: int) -> int:
    """Move ``start`` back over the opening ¿/¡ (and spaces) that matching treated as blanks."""
    position = start
    while position > 0 and original[position - 1] in " ¿¡":
        position -= 1
    while position < start and original[position] == " ":
        position += 1
    return position


def _strip_connectors(text: str) -> str:
    tokens = text.replace(",", " ").split()
    while tokens and fold(tokens[0]).strip(".:;-") in CONNECT | {""}:
        tokens = tokens[1:]
    while tokens and fold(tokens[-1]).strip(".:;-") in CONNECT | {""}:
        tokens = tokens[:-1]
    return re.sub(r"^d['’]", "", " ".join(tokens), flags=re.IGNORECASE)


def _open_target(rest: str) -> Intent:
    """Decide between a URL, a numbered search result, a folder and an application."""
    tokens = words(rest)
    url = _URL_RE.match(rest.strip())
    if url and url.group(1) not in NOT_TLDS:
        target = rest.strip()
        return Intent("open_url", "", target if "://" in target else f"https://{target}")
    ordinal = next((ORDINALS[t] for t in tokens if t in ORDINALS), None)
    if ordinal is None:
        digit = next((t for t in tokens if t.isdigit()), None)
        if digit and 1 <= int(digit) <= 9:
            ordinal = int(digit)
    if ordinal is not None:
        allowed = FILLER | RESULT_WORDS | set(ORDINALS) | {str(ordinal)}
        if all(t in allowed for t in tokens):
            return Intent("open_result", "", str(ordinal))
    key = find_folder(rest)
    if key:
        leftovers = [t for t in tokens if t not in FOLDER_WORDS and t not in FILLER]
        alias_tokens = {t for alias, k in _FOLDER_ALIASES if k == key for t in alias.split()}
        if all(t in alias_tokens for t in leftovers):
            return Intent("open_folder", "", key)
    return Intent("open_app", "", " ".join(_strip_edges(tokens)))


def _timer_intent(core: str, base: str):
    remind = _REMIND_RE.match(core)
    duration = parse_duration(core)
    if remind:
        cut = [(0, remind.end())] + (duration[1] if duration else [])
        pieces, position = [], 0
        for start, end in sorted(cut):
            pieces.append(base[position:start])
            position = max(position, end)
        pieces.append(base[position:])
        message = _strip_connectors(" ".join(p.strip() for p in pieces if p.strip()))
        if duration:
            return "timer", f"{duration[0]}|{message}"
        return ("note_add", message) if message else None
    if duration and _TIMER_NOUN_RE.search(core):
        return "timer", f"{duration[0]}|"
    return None


def parse(text: str, fallback: str = "en"):
    # Inverted marks can appear mid-sentence ("oye Alnitak, ¿me puedes abrir Spotify?"). For
    # MATCHING they become spaces (same length, so positions line up); the text the user wants
    # kept (a note, a reminder, a search) is cut from the original, with its marks intact.
    original = text.strip()
    matching = original.replace("¿", " ").replace("¡", " ")
    lead = len(matching) - len(matching.lstrip())
    raw, original = matching[lead:], original[lead:]
    folded = fold(raw)
    polite = _POLITE_RE.match(folded)
    start = polite.end() if polite else 0
    base, fbase = original[start:], folded[start:]
    core = fbase.rstrip(" .!?¿¡")
    base = base[: len(core)]
    if fbase.strip() in HELP:
        return Intent("help", detect_lang(fbase.strip(), fallback))
    if not core:
        return None
    german = _DE_INF.match(core)  # "ich möchte den Rechner öffnen" -> "öffne den Rechner"
    if german:
        core = base = "offne " + german.group(1)
    lang = detect_lang(core, fallback)

    def done(name: str, arg: str = "") -> Intent:
        return Intent(name, lang, arg)

    if core in EXIT:
        return done("exit")
    if core in HELP:
        return done("help")

    note = _NOTE_RE.match(core)
    if note:
        content = base[_with_marks(base, note.start(1)):].strip()
        if content:
            return done("note_add", content)
    if _CLIP_RE.search(core):
        copy = _CLIP_COPY_TO.match(core) or _CLIP_COPY_COLON.match(core)
        if copy:
            return done("clip_copy", base[_with_marks(base, copy.start(1)):copy.end(1)].strip())
        tokens = set(words(core))
        if _clip_request(tokens, _CLIP_CLEAR_VERBS):
            return done("clip_clear")
        if _clip_request(tokens, _CLIP_SAVE_VERBS, set(NOTE_WORDS)) and _NOTE_WORD_RE.search(core):
            return done("clip_note")
        if _clip_request(tokens, _CLIP_READ_VERBS):
            return done("clip_read")
    if _NOTES_READ_RE.search(core):
        return done("notes_read", "yesterday" if _YESTERDAY_RE.search(core) else "")
    if _CANCEL_RE.search(core) and _TIMER_NOUN_RE.search(core):
        return done("cancel_timers")
    timer = _timer_intent(core, base)
    if timer:
        return done(*timer)
    if _UNDO_RE.search(core):
        return done("undo")
    if _MUTE_RE.search(core):
        return done("mute")
    has_volume = _VOLUME_RE.search(core)
    if _UP_RE.search(core) and (has_volume or "louder" in core or "lauter" in core):
        return done("volume_up")
    if _DOWN_RE.search(core) and (has_volume or "quieter" in core or "leiser" in core):
        return done("volume_down")
    if _DATE_RE.match(core):
        return done("date")
    if _TIME_RE.match(core):
        return done("time")
    for action, pattern in _WINDOW_RES:
        if pattern.match(core):
            return done("window", action)
    for name, pattern in _WAKE_RES:
        if pattern.match(core):
            return done(name)

    make = _MAKE_FOLDER_RE.match(core)
    if make:
        rest_start, rest = make.start(1), make.group(1)
        location = _FOLDER_LOC_RE.search(rest)
        key = find_folder(location.group(0)) if location else None
        end = rest_start + (location.start() if location else len(rest))
        return done("make_folder", f"{key or 'documents'}|{base[rest_start:end].strip()}")

    for pattern in (_WEB_A, _WEB_C, _WEB_B):
        web = pattern.match(core)
        if web:
            return done("web_search", base[_with_marks(base, web.start(1)):web.end(1)].strip())
    found = _FIND_RE.match(core)
    if found:
        query = " ".join(_strip_edges(words(found.group(1)), FILE_FILLER))
        return done("find", query)

    if _ORGANIZE_RE.search(core):
        return done("organize", find_folder(core) or "downloads")
    opened = _OPEN_RE.match(core)
    if opened:
        rest = opened.group(1).strip()
        if not rest:
            return done("open_app")
        target = _open_target(rest)
        return done(target.name, target.arg)
    return None
