import pytest

from alnitak.intents import parse


@pytest.mark.parametrize(
    "text, name, arg",
    [
        ("abre la calculadora", "open_app", "calculadora"),
        ("Open calculator", "open_app", "calculator"),
        ("ouvre le navigateur", "open_app", "navigateur"),
        ("abre o navegador", "open_app", "navegador"),
        ("Öffne den Rechner", "open_app", "rechner"),
        ("por favor abre Spotify", "open_app", "spotify"),
        ("abre descargas", "open_folder", "downloads"),
        ("open the documents folder", "open_folder", "documents"),
        ("ouvre le dossier bureau", "open_folder", "desktop"),
        ("abre o bloco de notas", "open_app", "bloco de notas"),
        ("abre el bloc de notas", "open_app", "bloc de notas"),
        ("ordena mi carpeta de descargas", "organize", "downloads"),
        ("organize my desktop", "organize", "desktop"),
        ("Räume den Schreibtisch auf", "organize", "desktop"),
        ("range mes téléchargements", "organize", "downloads"),
        ("organiza as transferências", "organize", "downloads"),
        ("deshaz", "undo", ""),
        ("undo", "undo", ""),
        ("mach das rückgängig", "undo", ""),
        ("anota: comprar leche", "note_add", "comprar leche"),
        ("take a note: Buy Milk", "note_add", "Buy Milk"),
        ("notiere: Milch kaufen", "note_add", "Milch kaufen"),
        ("prends note : acheter du lait", "note_add", "acheter du lait"),
        ("anota que amanhã tenho aula", "note_add", "amanhã tenho aula"),
        ("mis notas", "notes_read", ""),
        ("show my notes", "notes_read", ""),
        ("meine Notizen", "notes_read", ""),
        ("sube el volumen", "volume_up", ""),
        ("volume down", "volume_down", ""),
        ("baisse le son", "volume_down", ""),
        ("mach lauter", "volume_up", ""),
        ("silencia", "mute", ""),
        ("mute", "mute", ""),
        ("salir", "exit", ""),
        ("goodbye", "exit", ""),
        ("ayuda", "help", ""),
        ("?", "help", ""),
    ],
)
def test_intents(text, name, arg):
    intent = parse(text, "en")
    assert intent is not None, text
    assert (intent.name, intent.arg) == (name, arg)


@pytest.mark.parametrize(
    "text, lang",
    [
        ("ouvre le navigateur", "fr"),
        ("open the calculator", "en"),
        ("öffne den Rechner", "de"),
        ("abre o navegador", "pt"),
        ("sube el volumen", "es"),
    ],
)
def test_language_detection(text, lang):
    assert parse(text, "en").lang == lang


@pytest.mark.parametrize(
    "text, lang",
    [
        # found in the first real voice test (Windows in English, user speaking Spanish)
        ("necesito la calculadora", "es"),
        ("una calculadora porfa", "es"),
        ("dame la hora", "es"),
        ("je voudrais la musique", "fr"),
        ("la musique est trop forte", "fr"),
        ("quero a calculadora", "pt"),
        ("preciso da calculadora", "pt"),
        ("ich brauche den Rechner", "de"),
    ],
)
def test_language_detection_for_sentences_the_rules_do_not_handle(text, lang):
    from alnitak.intents import detect_lang
    from alnitak.text import fold

    assert detect_lang(fold(text), "en") == lang


def test_unknown_sentence_returns_none():
    assert parse("qué tal el clima de mañana", "es") is None
    assert parse("   ", "es") is None
