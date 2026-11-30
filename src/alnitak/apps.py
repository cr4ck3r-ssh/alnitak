"""Resolve a spoken or typed application name to something we may launch.

Only three sources are allowed: the user's own config, a few built-in aliases and
the applications the OS reports as installed. Free-form text is never run as a
command, so a mis-heard sentence cannot execute arbitrary code.
"""

from __future__ import annotations

import difflib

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
    return _close_match(q, user_apps, catalog)


def _close_match(q: str, user_apps: dict, catalog: dict):
    """Tolerate a typo or a mis-heard word ("calcualtor"), but only against names already
    allowed above, only for queries of 5+ letters and only when one name is clearly closest."""
    if len(q) < 5:
        return None
    candidates = {fold(name).strip(): AppEntry(name, "cmd", command)
                  for name, command in user_apps.items()}
    for key, aliases in BUILTIN_ALIASES.items():
        for alias in aliases:
            candidates.setdefault(alias, AppEntry(key, "builtin", key))
    for name, entry in catalog.items():
        candidates.setdefault(name, entry)
    best = difflib.get_close_matches(q, list(candidates), n=2, cutoff=0.8)
    if not best:
        return None
    if len(best) == 2 and candidates[best[0]] != candidates[best[1]]:
        first = difflib.SequenceMatcher(None, q, best[0]).ratio()
        second = difflib.SequenceMatcher(None, q, best[1]).ratio()
        if first - second < 0.05:
            return None  # two different apps are equally likely: do not guess
    return candidates[best[0]]
