"""Gemeinsame Fehlerklassen, ohne Abhängigkeit zu anderen Modulen."""


class KonfigurationsFehler(ValueError):
    """Ein Konfigurationswert ist ungültig."""
