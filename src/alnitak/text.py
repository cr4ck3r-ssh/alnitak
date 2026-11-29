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
