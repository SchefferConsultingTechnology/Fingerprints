# SPDX-License-Identifier: GPL-3.0-or-later
"""Translations for the core (gettext domain ``fingerprints``).

Strings are marked with ``N_()`` in tables and translated with ``_()`` when they are
looked up, never at import time, so the language can be chosen after import.
"""

import gettext

DOMAIN = "fingerprints"

_translation: gettext.NullTranslations = gettext.NullTranslations()


def N_(message: str) -> str:  # noqa: N802 - gettext convention
    """Mark a string for extraction without translating it."""
    return message


def _(message: str) -> str:
    return _translation.gettext(message)


def setup(localedir: str | None = None, languages: list[str] | None = None) -> None:
    """Load translations. Without a catalog, messages stay in English."""
    global _translation
    _translation = gettext.translation(DOMAIN, localedir, languages=languages, fallback=True)


def reset() -> None:
    """Go back to untranslated (English) messages."""
    global _translation
    _translation = gettext.NullTranslations()
