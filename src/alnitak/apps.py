"""Resolve a spoken or typed application name to something we may launch.

Only three sources are allowed: the user's own config, a few built-in aliases and
the applications the OS reports as installed. Free-form text is never run as a
command, so a mis-heard sentence cannot execute arbitrary code.
"""

from __future__ import annotations

from .platform_ops import BUILTIN_ALIASES, AppEntry
from .text import fold, words


def resolve(query: str, user_apps: dict, catalog: dict):
    q = fold(query).strip()
    if not q:
        return None

    for name, command in user_apps.items():
        if fold(name).strip() == q:
            return AppEntry(name, "cmd", command)

    for key, aliases in BUILTIN_ALIASES.items():
        if q in aliases:
            return AppEntry(key, "builtin", key)

    if q in catalog:
        return catalog[q]

    for tier in (
        lambda name: name.startswith(q),
        lambda name: all(w in words(name) for w in words(q)),
    ):
        if len(q) < 3:
            break  # a one- or two-letter guess must not launch whatever matches first
        matches = [entry for name, entry in catalog.items() if tier(name)]
        if matches:
            return min(matches, key=lambda entry: len(entry.name))
    return None
