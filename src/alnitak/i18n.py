"""User-facing messages in the five supported languages."""

from __future__ import annotations

import locale

from .intents import LANGS

M = {
    "banner": {
        "es": "Alnitak {version}. Escribe una orden (por ejemplo: abre calculadora). "
              "'ayuda' muestra lo que sé hacer y 'salir' termina.",
        "en": "Alnitak {version}. Type a command (for example: open calculator). "
              "'help' lists what I can do and 'exit' quits.",
        "fr": "Alnitak {version}. Tapez une commande (par exemple : ouvre la calculatrice). "
              "'aide' liste mes capacités et 'quitter' termine.",
        "pt": "Alnitak {version}. Digite um comando (por exemplo: abre a calculadora). "
              "'ajuda' mostra o que sei fazer e 'sair' encerra.",
        "de": "Alnitak {version}. Gib einen Befehl ein (zum Beispiel: öffne Rechner). "
              "'hilfe' zeigt meine Fähigkeiten und 'beenden' schließt.",
    },
    "help": {
        "es": "Puedo hacer esto:\n"
              "  abre <aplicación>        abrir una aplicación\n"
              "  abre descargas           abrir una carpeta (descargas, escritorio, documentos)\n"
              "  ordena descargas         organizar archivos por tipo, con vista previa\n"
              "  deshaz                   revertir la última organización\n"
              "  anota: <texto>           guardar una nota\n"
              "  mis notas                leer las notas de hoy\n"
              "  sube/baja el volumen, silencia\n"
              "  salir",
        "en": "I can do this:\n"
              "  open <app>               open an application\n"
              "  open downloads           open a folder (downloads, desktop, documents)\n"
              "  organize downloads       sort files by type, with a preview\n"
              "  undo                     revert the last organize\n"
              "  note: <text>             save a note\n"
              "  my notes                 read today's notes\n"
              "  volume up/down, mute\n"
              "  exit",
        "fr": "Voici ce que je sais faire :\n"
              "  ouvre <application>      ouvrir une application\n"
              "  ouvre téléchargements    ouvrir un dossier (téléchargements, bureau, documents)\n"
              "  range téléchargements    trier les fichiers par type, avec aperçu\n"
              "  annule                   annuler le dernier rangement\n"
              "  note : <texte>           enregistrer une note\n"
              "  mes notes                lire les notes du jour\n"
              "  monte/baisse le son, muet\n"
              "  quitter",
        "pt": "Posso fazer isto:\n"
              "  abre <aplicativo>        abrir um aplicativo\n"
              "  abre transferências      abrir uma pasta (transferências, área de trabalho, "
              "documentos)\n"
              "  organiza transferências  organizar arquivos por tipo, com pré-visualização\n"
              "  desfaz                   reverter a última organização\n"
              "  anota: <texto>           guardar uma nota\n"
              "  minhas notas             ler as notas de hoje\n"
              "  sobe/baixa o volume, silencia\n"
              "  sair",
        "de": "Das kann ich:\n"
              "  öffne <Anwendung>        eine Anwendung öffnen\n"
              "  öffne downloads          einen Ordner öffnen (downloads, schreibtisch, dokumente)\n"
              "  sortiere downloads       Dateien nach Typ sortieren, mit Vorschau\n"
              "  rückgängig               die letzte Sortierung zurücknehmen\n"
              "  notiere: <Text>          eine Notiz speichern\n"
              "  meine notizen            die heutigen Notizen lesen\n"
              "  lauter/leiser, stumm\n"
              "  beenden",
    },
    "unknown": {
        "es": "No entendí esa orden. Escribe 'ayuda' para ver lo que sé hacer.",
        "en": "I did not understand that. Type 'help' to see what I can do.",
        "fr": "Je n'ai pas compris. Tapez 'aide' pour voir ce que je sais faire.",
        "pt": "Não entendi o comando. Digite 'ajuda' para ver o que sei fazer.",
        "de": "Das habe ich nicht verstanden. Tippe 'hilfe', um meine Fähigkeiten zu sehen.",
    },
    "app_opened": {
        "es": "Abriendo {app}.", "en": "Opening {app}.", "fr": "J'ouvre {app}.",
        "pt": "Abrindo {app}.", "de": "Öffne {app}.",
    },
    "app_missing_name": {
        "es": "¿Qué aplicación abro?", "en": "Which application should I open?",
        "fr": "Quelle application dois-je ouvrir ?", "pt": "Qual aplicativo devo abrir?",
        "de": "Welche Anwendung soll ich öffnen?",
    },
    "app_unknown": {
        "es": "No encontré la aplicación '{app}'. Puedes añadirla con: "
              "alnitak --add-app \"{app}\" \"<comando>\"",
        "en": "I could not find the application '{app}'. You can add it with: "
              "alnitak --add-app \"{app}\" \"<command>\"",
        "fr": "Je n'ai pas trouvé l'application '{app}'. Ajoutez-la avec : "
              "alnitak --add-app \"{app}\" \"<commande>\"",
        "pt": "Não encontrei o aplicativo '{app}'. Você pode adicioná-lo com: "
              "alnitak --add-app \"{app}\" \"<comando>\"",
        "de": "Ich habe die Anwendung '{app}' nicht gefunden. Du kannst sie hinzufügen mit: "
              "alnitak --add-app \"{app}\" \"<Befehl>\"",
    },
    "note_saved": {
        "es": "Nota guardada.", "en": "Note saved.", "fr": "Note enregistrée.",
        "pt": "Nota guardada.", "de": "Notiz gespeichert.",
    },
    "notes_none": {
        "es": "No hay notas de hoy.", "en": "No notes for today.",
        "fr": "Aucune note pour aujourd'hui.", "pt": "Não há notas de hoje.",
        "de": "Keine Notizen für heute.",
    },
    "notes_header": {
        "es": "Notas de hoy ({date}):", "en": "Today's notes ({date}):",
        "fr": "Notes du jour ({date}) :", "pt": "Notas de hoje ({date}):",
        "de": "Notizen von heute ({date}):",
    },
    "folder_opened": {
        "es": "Abriendo la carpeta {folder}.", "en": "Opening the {folder} folder.",
        "fr": "J'ouvre le dossier {folder}.", "pt": "Abrindo a pasta {folder}.",
        "de": "Öffne den Ordner {folder}.",
    },
    "org_nothing": {
        "es": "No hay nada que organizar en {folder}.",
        "en": "There is nothing to organize in {folder}.",
        "fr": "Il n'y a rien à ranger dans {folder}.",
        "pt": "Não há nada para organizar em {folder}.",
        "de": "In {folder} gibt es nichts zu sortieren.",
    },
    "org_preview": {
        "es": "En {folder} movería {n} archivos a subcarpetas por tipo:",
        "en": "In {folder} I would move {n} files into subfolders by type:",
        "fr": "Dans {folder}, je déplacerais {n} fichiers vers des sous-dossiers par type :",
        "pt": "Em {folder} eu moveria {n} arquivos para subpastas por tipo:",
        "de": "In {folder} würde ich {n} Dateien in Unterordner nach Typ verschieben:",
    },
    "org_confirm": {
        "es": "¿Continúo? (sí/no) ", "en": "Continue? (yes/no) ",
        "fr": "Je continue ? (oui/non) ", "pt": "Continuo? (sim/não) ",
        "de": "Fortfahren? (ja/nein) ",
    },
    "org_done": {
        "es": "Listo: moví {n} archivos. Di 'deshaz' para revertirlo.",
        "en": "Done: moved {n} files. Say 'undo' to revert.",
        "fr": "Terminé : {n} fichiers déplacés. Dites 'annule' pour revenir en arrière.",
        "pt": "Pronto: movi {n} arquivos. Diga 'desfaz' para reverter.",
        "de": "Fertig: {n} Dateien verschoben. Sage 'rückgängig', um es zurückzunehmen.",
    },
    "org_cancel": {
        "es": "Cancelado. No moví nada.", "en": "Cancelled. Nothing was moved.",
        "fr": "Annulé. Rien n'a été déplacé.", "pt": "Cancelado. Nada foi movido.",
        "de": "Abgebrochen. Es wurde nichts verschoben.",
    },
    "undo_done": {
        "es": "Revertí {n} archivos.", "en": "Reverted {n} files.",
        "fr": "{n} fichiers remis en place.", "pt": "Reverti {n} arquivos.",
        "de": "{n} Dateien zurückgelegt.",
    },
    "undo_none": {
        "es": "No hay nada que deshacer.", "en": "There is nothing to undo.",
        "fr": "Il n'y a rien à annuler.", "pt": "Não há nada para desfazer.",
        "de": "Es gibt nichts zurückzunehmen.",
    },
    "vol_up": {
        "es": "Volumen subido.", "en": "Volume up.", "fr": "Volume augmenté.",
        "pt": "Volume aumentado.", "de": "Lauter gestellt.",
    },
    "vol_down": {
        "es": "Volumen bajado.", "en": "Volume down.", "fr": "Volume diminué.",
        "pt": "Volume diminuído.", "de": "Leiser gestellt.",
    },
    "vol_mute": {
        "es": "Silencio alternado.", "en": "Mute toggled.", "fr": "Sourdine basculée.",
        "pt": "Mudo alternado.", "de": "Stummschaltung umgeschaltet.",
    },
    "bye": {
        "es": "Hasta luego.", "en": "Goodbye.", "fr": "Au revoir.", "pt": "Até logo.",
        "de": "Tschüss.",
    },
    "error": {
        "es": "Algo salió mal: {err}", "en": "Something went wrong: {err}",
        "fr": "Une erreur est survenue : {err}", "pt": "Algo deu errado: {err}",
        "de": "Etwas ist schiefgelaufen: {err}",
    },
}

YES = {"si", "yes", "y", "oui", "o", "sim", "s", "ja", "j", "ok", "vale", "dale", "claro"}


def t(key: str, lang: str, **kwargs) -> str:
    table = M[key]
    template = table.get(lang) or table["en"]
    return template.format(**kwargs) if kwargs else template


def system_lang() -> str:
    try:
        locale.setlocale(locale.LC_ALL, "")
        current = (locale.getlocale()[0] or "").lower()
    except (locale.Error, ValueError):
        return "en"
    names = {"es": "es", "spanish": "es", "fr": "fr", "french": "fr", "pt": "pt",
             "portuguese": "pt", "de": "de", "german": "de", "en": "en", "english": "en"}
    head = current.replace("-", "_").split("_")[0]
    lang = names.get(head, "en")
    return lang if lang in LANGS else "en"
