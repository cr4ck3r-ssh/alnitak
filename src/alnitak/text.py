"""Text normalisation shared by the parser and the app matcher."""

from __future__ import annotations

import re
import unicodedata


def _fold_char(c: str) -> str:
    if c in "’'`´":
        return " "
    if c == "ß":
        return "s"
    low = c.lower()
    if len(low) != 1:
        low = c
    decomposed = unicodedata.normalize("NFKD", low)
    return decomposed[0] if decomposed else low


def fold(text: str) -> str:
    """Lower-case and strip accents, one output character per input character.

    Keeping the length identical means an index found in the folded text
    points at the same place in the original text.
    """
    return "".join(_fold_char(c) for c in text)


def words(text: str) -> list:
    return re.findall(r"[a-z0-9]+", text)

_CSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_OSC = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?")
_ESC = re.compile(r"\x1b[@-Z\\-_]?")
# C0/C1 controls (keeping newline and tab), zero-width and bidirectional override characters.
_CONTROL = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")


def clean(text: str) -> str:
    """Remove terminal escape sequences and invisible/spoofing characters from untrusted text.

    File names, clipboard contents and notes can carry ANSI/OSC sequences (which can rewrite the
    screen or even set the clipboard in some terminals) or bidirectional overrides that make
    ``invoice\u202Efdp.exe`` look like a PDF. Everything Alnitak prints goes through here.
    """
    text = _CSI.sub("", text)
    text = _OSC.sub("", text)
    text = _ESC.sub("", text)
    return _CONTROL.sub("", text)
