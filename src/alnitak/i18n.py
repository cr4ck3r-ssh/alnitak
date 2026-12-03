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
    "help_more": {
        "es": "Y también:\n"
              "  busca <archivo>          buscar archivos (descargas, escritorio, documentos)\n"
              "  abre el primero          abrir un resultado de la búsqueda\n"
              "  busca en internet <algo> buscar en la web  |  abre ejemplo.com\n"
              "  crea una carpeta <nombre> [en documentos]\n"
              "  temporizador de 10 minutos  |  recuérdame en 1 hora llamar a Ana\n"
              "  qué hora es  |  qué día es hoy  |  notas de ayer",
        "en": "And also:\n"
              "  find <file>              search files (downloads, desktop, documents)\n"
              "  open the first one       open a search result\n"
              "  search the web for <x>   web search  |  open example.com\n"
              "  create a folder <name> [in documents]\n"
              "  timer for 10 minutes  |  remind me in 1 hour to call Ana\n"
              "  what time is it  |  what day is it  |  yesterday's notes",
        "fr": "Et aussi :\n"
              "  cherche <fichier>        chercher des fichiers (téléchargements, bureau, documents)\n"
              "  ouvre le premier         ouvrir un résultat de la recherche\n"
              "  cherche sur internet <x> recherche web  |  ouvre exemple.com\n"
              "  crée un dossier <nom> [dans documents]\n"
              "  minuteur de 10 minutes  |  rappelle-moi dans 1 heure d'appeler Ana\n"
              "  quelle heure est-il  |  quelle date  |  notes d'hier",
        "pt": "E também:\n"
              "  procura <arquivo>        procurar arquivos (transferências, área de trabalho, "
              "documentos)\n"
              "  abre o primeiro          abrir um resultado da busca\n"
              "  pesquisa na internet <x> pesquisa na web  |  abre exemplo.com\n"
              "  cria uma pasta <nome> [em documentos]\n"
              "  timer de 10 minutos  |  lembra-me em 1 hora de ligar para Ana\n"
              "  que horas são  |  que dia é hoje  |  notas de ontem",
        "de": "Außerdem:\n"
              "  suche <Datei>            Dateien suchen (downloads, schreibtisch, dokumente)\n"
              "  öffne das erste          ein Suchergebnis öffnen\n"
              "  suche im internet <x>    Websuche  |  öffne beispiel.com\n"
              "  erstelle einen ordner <Name> [in dokumente]\n"
              "  timer auf 10 minuten  |  erinnere mich in 1 stunde Ana anzurufen\n"
              "  wie spät ist es  |  welches datum  |  notizen von gestern",
    },
    "time_is": {
        "es": "La hora es {time}.", "en": "It is {time}.", "fr": "Il est {time}.",
        "pt": "A hora é {time}.", "de": "Es ist {time} Uhr.",
    },
    "date_is": {
        "es": "Hoy es {date}.", "en": "Today is {date}.", "fr": "Nous sommes {date}.",
        "pt": "Hoje é {date}.", "de": "Heute ist {date}.",
    },
    "find_none": {
        "es": "No encontré archivos con '{query}'.", "en": "I found no files matching '{query}'.",
        "fr": "Je n'ai trouvé aucun fichier pour '{query}'.",
        "pt": "Não encontrei arquivos com '{query}'.",
        "de": "Ich habe keine Dateien zu '{query}' gefunden.",
    },
    "find_header": {
        "es": "Encontré {n} (los más recientes primero):",
        "en": "Found {n} (newest first):",
        "fr": "J'en ai trouvé {n} (les plus récents d'abord) :",
        "pt": "Encontrei {n} (os mais recentes primeiro):",
        "de": "{n} gefunden (neueste zuerst):",
    },
    "find_hint": {
        "es": "Di 'abre el primero' (o el segundo, el tercero) para abrir uno.",
        "en": "Say 'open the first one' (or second, third) to open one.",
        "fr": "Dites 'ouvre le premier' (ou deuxième, troisième) pour en ouvrir un.",
        "pt": "Diga 'abre o primeiro' (ou segundo, terceiro) para abrir um.",
        "de": "Sage 'öffne das erste' (oder zweite, dritte), um eines zu öffnen.",
    },
    "no_results": {
        "es": "No hay un resultado con ese número. Primero haz una búsqueda.",
        "en": "There is no result with that number. Run a search first.",
        "fr": "Aucun résultat avec ce numéro. Faites d'abord une recherche.",
        "pt": "Não há resultado com esse número. Faça uma busca primeiro.",
        "de": "Es gibt kein Ergebnis mit dieser Nummer. Suche zuerst etwas.",
    },
    "result_blocked": {
        "es": "No abro programas ni scripts desde una búsqueda ({name}). Ábrelo tú si confías en él.",
        "en": "I do not launch programs or scripts from a search ({name}). Open it yourself if you trust it.",
        "fr": "Je n'ouvre pas de programmes ni de scripts depuis une recherche ({name}). Ouvrez-le vous-même si vous lui faites confiance.",
        "pt": "Não abro programas nem scripts a partir de uma busca ({name}). Abra você mesmo se confiar nele.",
        "de": "Ich starte keine Programme oder Skripte aus einer Suche ({name}). Öffne es selbst, wenn du ihm vertraust.",
    },
    "result_opened": {
        "es": "Abriendo {name}.", "en": "Opening {name}.", "fr": "J'ouvre {name}.",
        "pt": "Abrindo {name}.", "de": "Öffne {name}.",
    },
    "web_opened": {
        "es": "Buscando '{query}' en la web.", "en": "Searching the web for '{query}'.",
        "fr": "Recherche web de '{query}'.", "pt": "Pesquisando '{query}' na web.",
        "de": "Suche im Web nach '{query}'.",
    },
    "url_opened": {
        "es": "Abriendo {url}.", "en": "Opening {url}.", "fr": "J'ouvre {url}.",
        "pt": "Abrindo {url}.", "de": "Öffne {url}.",
    },
    "folder_created": {
        "es": "Carpeta creada: {path}", "en": "Folder created: {path}",
        "fr": "Dossier créé : {path}", "pt": "Pasta criada: {path}",
        "de": "Ordner erstellt: {path}",
    },
    "folder_exists": {
        "es": "Esa carpeta ya existe: {path}", "en": "That folder already exists: {path}",
        "fr": "Ce dossier existe déjà : {path}", "pt": "Essa pasta já existe: {path}",
        "de": "Dieser Ordner existiert bereits: {path}",
    },
    "folder_need_name": {
        "es": "¿Cómo se llamará la carpeta?", "en": "What should the folder be called?",
        "fr": "Comment s'appellera le dossier ?", "pt": "Qual será o nome da pasta?",
        "de": "Wie soll der Ordner heißen?",
    },
    "timer_set": {
        "es": "Listo, te aviso en {when}.", "en": "Done, I will let you know in {when}.",
        "fr": "C'est noté, je vous préviens dans {when}.", "pt": "Pronto, aviso você em {when}.",
        "de": "Okay, ich melde mich in {when}.",
    },
    "timer_set_msg": {
        "es": "Listo, en {when} te recuerdo: {msg}", "en": "Done, in {when} I will remind you: {msg}",
        "fr": "C'est noté, dans {when} je vous rappelle : {msg}",
        "pt": "Pronto, em {when} lembro você: {msg}", "de": "Okay, in {when} erinnere ich dich: {msg}",
    },
    "timer_due": {
        "es": "Se cumplió el tiempo.", "en": "Time is up.", "fr": "Le temps est écoulé.",
        "pt": "O tempo acabou.", "de": "Die Zeit ist um.",
    },
    "reminder_due": {
        "es": "Recordatorio: {msg}", "en": "Reminder: {msg}", "fr": "Rappel : {msg}",
        "pt": "Lembrete: {msg}", "de": "Erinnerung: {msg}",
    },
    "timers_cancelled": {
        "es": "Cancelé {n} temporizador(es).", "en": "Cancelled {n} timer(s).",
        "fr": "{n} minuteur(s) annulé(s).", "pt": "Cancelei {n} timer(s).",
        "de": "{n} Timer abgebrochen.",
    },
    "timers_none": {
        "es": "No hay temporizadores activos.", "en": "There are no active timers.",
        "fr": "Aucun minuteur actif.", "pt": "Não há timers ativos.",
        "de": "Keine aktiven Timer.",
    },
    "yes_label": {"es": "Sí", "en": "Yes", "fr": "Oui", "pt": "Sim", "de": "Ja"},
    "no_label": {"es": "No", "en": "No", "fr": "Non", "pt": "Não", "de": "Nein"},
    "state_idle": {"es": "en espera", "en": "standing by", "fr": "en veille", "pt": "em espera",
                   "de": "bereit"},
    "state_listening": {"es": "escuchando", "en": "listening", "fr": "à l'écoute",
                        "pt": "ouvindo", "de": "hört zu"},
    "state_thinking": {"es": "procesando", "en": "processing", "fr": "traitement",
                       "pt": "processando", "de": "verarbeitet"},
    "state_speaking": {"es": "respondiendo", "en": "responding", "fr": "répond",
                       "pt": "respondendo", "de": "antwortet"},
    "settings_title": {"es": "Ajustes", "en": "Settings", "fr": "Réglages", "pt": "Configurações",
                       "de": "Einstellungen"},
    "set_language": {"es": "Idioma", "en": "Language", "fr": "Langue", "pt": "Idioma",
                     "de": "Sprache"},
    "set_lang_auto": {"es": "Automático", "en": "Automatic", "fr": "Automatique",
                      "pt": "Automático", "de": "Automatisch"},
    "set_voice": {"es": "Hablar manteniendo pulsada una tecla",
                  "en": "Talk while holding a key",
                  "fr": "Parler en maintenant une touche",
                  "pt": "Falar segurando uma tecla",
                  "de": "Sprechen, solange eine Taste gedrückt ist"},
    "set_key": {"es": "Tecla", "en": "Key", "fr": "Touche", "pt": "Tecla", "de": "Taste"},
    "set_speak": {"es": "Leer las respuestas en voz alta", "en": "Read replies aloud",
                  "fr": "Lire les réponses à voix haute", "pt": "Ler as respostas em voz alta",
                  "de": "Antworten vorlesen"},
    "set_whisper": {"es": "Reconocimiento de voz", "en": "Speech recognition",
                    "fr": "Reconnaissance vocale", "pt": "Reconhecimento de voz",
                    "de": "Spracherkennung"},
    "whisper_tiny": {"es": "rápido", "en": "fast", "fr": "rapide", "pt": "rápido",
                     "de": "schnell"},
    "whisper_base": {"es": "equilibrado", "en": "balanced", "fr": "équilibré",
                     "pt": "equilibrado", "de": "ausgewogen"},
    "whisper_small": {"es": "preciso (más lento)", "en": "accurate (slower)",
                      "fr": "précis (plus lent)", "pt": "preciso (mais lento)",
                      "de": "genau (langsamer)"},
    "set_wake": {"es": "Palabra de activación (el micrófono escucha siempre)",
                 "en": "Wake word (the microphone is always listening)",
                 "fr": "Mot d'activation (le micro écoute en permanence)",
                 "pt": "Palavra de ativação (o microfone escuta sempre)",
                 "de": "Aktivierungswort (das Mikrofon hört ständig zu)"},
    "set_wake_word": {"es": "Palabra", "en": "Word", "fr": "Mot", "pt": "Palavra",
                      "de": "Wort"},
    "set_llm": {"es": "Entender frases libres con un modelo local (Ollama)",
                "en": "Understand free-form sentences with a local model (Ollama)",
                "fr": "Comprendre les phrases libres avec un modèle local (Ollama)",
                "pt": "Entender frases livres com um modelo local (Ollama)",
                "de": "Freie Sätze mit einem lokalen Modell verstehen (Ollama)"},
    "set_llm_model": {"es": "Modelo", "en": "Model", "fr": "Modèle", "pt": "Modelo",
                      "de": "Modell"},
    "set_solid": {"es": "Fondo opaco", "en": "Opaque background", "fr": "Fond opaque",
                  "pt": "Fundo opaco", "de": "Undurchsichtiger Hintergrund"},
    "set_save": {"es": "Guardar y reiniciar", "en": "Save and restart",
                 "fr": "Enregistrer et redémarrer", "pt": "Salvar e reiniciar",
                 "de": "Speichern und neu starten"},
    "set_cancel": {"es": "Cancelar", "en": "Cancel", "fr": "Annuler", "pt": "Cancelar",
                   "de": "Abbrechen"},
    "set_bad_word": {"es": "La palabra de activación debe tener de 3 a 20 letras.",
                     "en": "The wake word must be 3 to 20 letters.",
                     "fr": "Le mot d'activation doit avoir de 3 à 20 lettres.",
                     "pt": "A palavra de ativação deve ter de 3 a 20 letras.",
                     "de": "Das Aktivierungswort muss 3 bis 20 Buchstaben haben."},
    "set_bad_model": {"es": "El nombre del modelo no es válido.",
                      "en": "The model name is not valid.",
                      "fr": "Le nom du modèle n'est pas valide.",
                      "pt": "O nome do modelo não é válido.",
                      "de": "Der Modellname ist ungültig."},
    "voice_unavailable": {
        "es": "La voz no está disponible ({reason}). Puedes escribir las órdenes.",
        "en": "Voice is not available ({reason}). You can type your commands.",
        "fr": "La voix n'est pas disponible ({reason}). Vous pouvez taper vos commandes.",
        "pt": "A voz não está disponível ({reason}). Você pode digitar os comandos.",
        "de": "Sprache ist nicht verfügbar ({reason}). Du kannst Befehle eintippen.",
    },
    "model_downloading": {
        "es": "Descargando el modelo de voz ({size}). Solo pasa la primera vez y tarda unos "
              "minutos. Mientras tanto puedes escribir.",
        "en": "Downloading the speech model ({size}). This only happens the first time and takes "
              "a few minutes. You can type in the meantime.",
        "fr": "Téléchargement du modèle vocal ({size}). Cela n'arrive que la première fois et "
              "prend quelques minutes. Vous pouvez écrire en attendant.",
        "pt": "Baixando o modelo de voz ({size}). Isso só acontece na primeira vez e leva alguns "
              "minutos. Enquanto isso, você pode digitar.",
        "de": "Das Sprachmodell wird heruntergeladen ({size}). Das passiert nur beim ersten Mal "
              "und dauert ein paar Minuten. Du kannst inzwischen tippen.",
    },
    "model_ready": {"es": "Modelo de voz listo. Mantén {hotkey} para hablar.",
                    "en": "Speech model ready. Hold {hotkey} to talk.",
                    "fr": "Modèle vocal prêt. Maintenez {hotkey} pour parler.",
                    "pt": "Modelo de voz pronto. Segure {hotkey} para falar.",
                    "de": "Sprachmodell bereit. Halte {hotkey} gedrückt, um zu sprechen."},
    "model_failed": {
        "es": "No se pudo cargar el modelo de voz ({error}). Revisa la conexión a internet y "
              "vuelve a abrir Alnitak. Puedes escribir las órdenes.",
        "en": "The speech model could not be loaded ({error}). Check the internet connection and "
              "open Alnitak again. You can type your commands.",
        "fr": "Le modèle vocal n'a pas pu être chargé ({error}). Vérifiez la connexion internet "
              "et rouvrez Alnitak. Vous pouvez taper vos commandes.",
        "pt": "Não foi possível carregar o modelo de voz ({error}). Verifique a conexão com a "
              "internet e abra o Alnitak de novo. Você pode digitar os comandos.",
        "de": "Das Sprachmodell konnte nicht geladen werden ({error}). Prüfe die "
              "Internetverbindung und öffne Alnitak erneut. Du kannst Befehle eintippen.",
    },
    "talk_hint": {"es": "Mantén {hotkey} para hablar.", "en": "Hold {hotkey} to talk.",
                  "fr": "Maintenez {hotkey} pour parler.", "pt": "Segure {hotkey} para falar.",
                  "de": "Halte {hotkey} gedrückt, um zu sprechen."},
    "already_running": {"es": "Alnitak ya está abierto.", "en": "Alnitak is already open.",
                        "fr": "Alnitak est déjà ouvert.", "pt": "O Alnitak já está aberto.",
                        "de": "Alnitak ist bereits geöffnet."},
    "start_failed": {"es": "Alnitak no pudo arrancar: {error}",
                     "en": "Alnitak could not start: {error}",
                     "fr": "Alnitak n'a pas pu démarrer : {error}",
                     "pt": "O Alnitak não conseguiu iniciar: {error}",
                     "de": "Alnitak konnte nicht starten: {error}"},
    "help_more2": {
        "es": "Ventanas y portapapeles:\n"
              "  minimiza / maximiza / cierra la ventana  |  ventana a la izquierda (derecha)\n"
              "  cambia de ventana  |  muestra el escritorio\n"
              "  qué hay en el portapapeles  |  copia hola al portapapeles\n"
              "  guarda el portapapeles en una nota  |  limpia el portapapeles\n"
              "  deja de escuchar  (pausa la palabra de activación)",
        "en": "Windows and clipboard:\n"
              "  minimize / maximize / close the window  |  snap left (right)\n"
              "  switch window  |  show desktop\n"
              "  what is in the clipboard  |  copy hello to the clipboard\n"
              "  save the clipboard as a note  |  clear the clipboard\n"
              "  stop listening  (pauses the wake word)",
        "fr": "Fenêtres et presse-papiers :\n"
              "  réduis / maximise / ferme la fenêtre  |  fenêtre à gauche (droite)\n"
              "  change de fenêtre  |  affiche le bureau\n"
              "  que contient le presse-papiers  |  copie bonjour dans le presse-papiers\n"
              "  enregistre le presse-papiers comme note  |  vide le presse-papiers\n"
              "  arrête d'écouter  (met le mot d'activation en pause)",
        "pt": "Janelas e área de transferência:\n"
              "  minimiza / maximiza / fecha a janela  |  janela à esquerda (direita)\n"
              "  muda de janela  |  mostra a área de trabalho\n"
              "  o que tem na área de transferência  |  copia olá para a área de transferência\n"
              "  salva a área de transferência como nota  |  limpa a área de transferência\n"
              "  para de ouvir  (pausa a palavra de ativação)",
        "de": "Fenster und Zwischenablage:\n"
              "  minimiere / maximiere / schließe das Fenster  |  Fenster nach links (rechts)\n"
              "  wechsle das Fenster  |  zeige den Desktop\n"
              "  was ist in der Zwischenablage  |  kopiere hallo in die Zwischenablage\n"
              "  speichere die Zwischenablage als Notiz  |  leere die Zwischenablage\n"
              "  hör auf zuzuhören  (pausiert das Aktivierungswort)",
    },
    "cancelled": {
        "es": "Cancelado.", "en": "Cancelled.", "fr": "Annulé.", "pt": "Cancelado.",
        "de": "Abgebrochen.",
    },
    "win_active": {
        "es": "la ventana activa", "en": "the active window", "fr": "la fenêtre active",
        "pt": "a janela ativa", "de": "das aktive Fenster",
    },
    "win_close_confirm": {
        "es": "¿Cierro «{title}»? (sí/no) ", "en": "Close \"{title}\"? (yes/no) ",
        "fr": "Je ferme « {title} » ? (oui/non) ", "pt": "Fecho \"{title}\"? (sim/não) ",
        "de": "„{title}“ schließen? (ja/nein) ",
    },
    "win_show_desktop": {
        "es": "Mostrando el escritorio.", "en": "Showing the desktop.",
        "fr": "J'affiche le bureau.", "pt": "Mostrando a área de trabalho.",
        "de": "Zeige den Desktop.",
    },
    "win_minimize": {
        "es": "Ventana minimizada.", "en": "Window minimized.", "fr": "Fenêtre réduite.",
        "pt": "Janela minimizada.", "de": "Fenster minimiert.",
    },
    "win_maximize": {
        "es": "Ventana maximizada.", "en": "Window maximized.", "fr": "Fenêtre agrandie.",
        "pt": "Janela maximizada.", "de": "Fenster maximiert.",
    },
    "win_close": {
        "es": "Cerrando la ventana.", "en": "Closing the window.", "fr": "Je ferme la fenêtre.",
        "pt": "Fechando a janela.", "de": "Schließe das Fenster.",
    },
    "win_switch": {
        "es": "Cambiando de ventana.", "en": "Switching window.", "fr": "Je change de fenêtre.",
        "pt": "Mudando de janela.", "de": "Wechsle das Fenster.",
    },
    "win_snap_left": {
        "es": "Ventana a la izquierda.", "en": "Window snapped left.",
        "fr": "Fenêtre à gauche.", "pt": "Janela à esquerda.", "de": "Fenster links angedockt.",
    },
    "win_snap_right": {
        "es": "Ventana a la derecha.", "en": "Window snapped right.",
        "fr": "Fenêtre à droite.", "pt": "Janela à direita.", "de": "Fenster rechts angedockt.",
    },
    "clip_header": {
        "es": "En el portapapeles:", "en": "On the clipboard:", "fr": "Dans le presse-papiers :",
        "pt": "Na área de transferência:", "de": "In der Zwischenablage:",
    },
    "clip_empty": {
        "es": "El portapapeles está vacío (o no contiene texto).",
        "en": "The clipboard is empty (or holds no text).",
        "fr": "Le presse-papiers est vide (ou ne contient pas de texte).",
        "pt": "A área de transferência está vazia (ou não tem texto).",
        "de": "Die Zwischenablage ist leer (oder enthält keinen Text).",
    },
    "clip_copied": {
        "es": "Copiado al portapapeles.", "en": "Copied to the clipboard.",
        "fr": "Copié dans le presse-papiers.", "pt": "Copiado para a área de transferência.",
        "de": "In die Zwischenablage kopiert.",
    },
    "clip_cleared": {
        "es": "Portapapeles limpio.", "en": "Clipboard cleared.",
        "fr": "Presse-papiers vidé.", "pt": "Área de transferência limpa.",
        "de": "Zwischenablage geleert.",
    },
    "clip_noted": {
        "es": "Portapapeles guardado como nota.", "en": "Clipboard saved as a note.",
        "fr": "Presse-papiers enregistré comme note.",
        "pt": "Área de transferência salva como nota.",
        "de": "Zwischenablage als Notiz gespeichert.",
    },
    "llm_understood": {
        "es": "→ {what}", "en": "→ {what}", "fr": "→ {what}", "pt": "→ {what}", "de": "→ {what}",
    },
    "llm_said": {
        "es": "(respuesta del modelo, no se ejecutó ninguna acción) {text}",
        "en": "(model reply, no action was taken) {text}",
        "fr": "(réponse du modèle, aucune action effectuée) {text}",
        "pt": "(resposta do modelo, nenhuma ação foi executada) {text}",
        "de": "(Antwort des Modells, es wurde nichts ausgeführt) {text}",
    },
    "llm_failed": {
        "es": "No pude consultar el modelo local: {err}",
        "en": "I could not reach the local model: {err}",
        "fr": "Impossible de joindre le modèle local : {err}",
        "pt": "Não consegui consultar o modelo local: {err}",
        "de": "Das lokale Modell ist nicht erreichbar: {err}",
    },
    "state_waiting": {"es": "esperando «{word}»", "en": "waiting for «{word}»",
                      "fr": "attend « {word} »", "pt": "aguardando «{word}»",
                      "de": "wartet auf „{word}“"},
    "wake_ack": {"es": "Dime.", "en": "Yes?", "fr": "Oui ?", "pt": "Pois não.", "de": "Ja?"},
    "wake_paused": {
        "es": "Dejo de escuchar. Mantén {hotkey} pulsada para reactivarme.",
        "en": "I stopped listening. Hold {hotkey} to wake me up again.",
        "fr": "J'arrête d'écouter. Maintenez {hotkey} pour me réactiver.",
        "pt": "Parei de ouvir. Mantenha {hotkey} pressionada para me reativar.",
        "de": "Ich höre nicht mehr zu. Halte {hotkey} gedrückt, um mich zu reaktivieren.",
    },
    "wake_resumed": {
        "es": "Escuchando de nuevo.", "en": "Listening again.", "fr": "J'écoute de nouveau.",
        "pt": "Ouvindo de novo.", "de": "Ich höre wieder zu.",
    },
    "wake_off": {
        "es": "La palabra de activación no está activa (inicia con --wake).",
        "en": "The wake word is not active (start with --wake).",
        "fr": "Le mot d'activation n'est pas actif (lancez avec --wake).",
        "pt": "A palavra de ativação não está ativa (inicie com --wake).",
        "de": "Das Aktivierungswort ist nicht aktiv (mit --wake starten).",
    },
    "wake_limit": {
        "es": "Demasiadas órdenes por voz seguidas; ignoro las siguientes un momento.",
        "en": "Too many spoken commands in a row; ignoring the next ones for a moment.",
        "fr": "Trop de commandes vocales d'affilée ; j'ignore les suivantes un instant.",
        "pt": "Muitos comandos de voz seguidos; ignoro os próximos por um momento.",
        "de": "Zu viele Sprachbefehle hintereinander; ich ignoriere die nächsten kurz.",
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


WEEKDAYS = {
    "es": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
    "pt": ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira",
           "sábado", "domingo"],
    "de": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
}
MONTHS = {
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
           "septiembre", "octubre", "noviembre", "diciembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
           "septembre", "octobre", "novembre", "décembre"],
    "pt": ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
           "setembro", "outubro", "novembro", "dezembro"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September",
           "Oktober", "November", "Dezember"],
}


def format_date(when, lang: str) -> str:
    day, month, year = when.day, MONTHS[lang][when.month - 1], when.year
    weekday = WEEKDAYS[lang][when.weekday()]
    if lang == "es":
        return f"{weekday} {day} de {month} de {year}"
    if lang == "fr":
        return f"{weekday} {day} {month} {year}"
    if lang == "pt":
        return f"{weekday}, {day} de {month} de {year}"
    if lang == "de":
        return f"{weekday}, {day}. {month} {year}"
    return f"{weekday}, {month} {day}, {year}"


def format_time(when, lang: str) -> str:
    if lang == "en":
        return f"{when.hour % 12 or 12}:{when.minute:02d} {'AM' if when.hour < 12 else 'PM'}"
    return f"{when.hour:02d}:{when.minute:02d}"


BUILTIN_APP_NAMES = {
    "calculator": {"es": "la calculadora", "en": "the calculator", "fr": "la calculatrice",
                   "pt": "a calculadora", "de": "den Rechner"},
    "notepad": {"es": "el bloc de notas", "en": "the text editor", "fr": "l'éditeur de texte",
                "pt": "o bloco de notas", "de": "den Texteditor"},
    "browser": {"es": "el navegador", "en": "the browser", "fr": "le navigateur",
                "pt": "o navegador", "de": "den Browser"},
}


def app_name(entry, lang: str) -> str:
    """Name to show for an application: built-in ones in the user's language, the rest as is."""
    if getattr(entry, "kind", "") == "builtin" and entry.target in BUILTIN_APP_NAMES:
        names = BUILTIN_APP_NAMES[entry.target]
        return names.get(lang, names["en"])
    return entry.name


def format_duration(seconds: int) -> str:
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    parts = [f"{hours} h" if hours else "", f"{minutes} min" if minutes else "",
             f"{secs} s" if secs else ""]
    return " ".join(p for p in parts if p)
