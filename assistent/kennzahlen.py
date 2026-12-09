"""Kennzahlen für die Übersicht der Mitarbeitenden.

Rein lesend und deterministisch: berechnet Werte aus den gespeicherten
Anfragen. Für die Prüfzeit werden nur Zeitstempel und das Feld `geaendert`
verwendet, keine Inhalte.
"""

from datetime import datetime
from statistics import median

from .schema import KATEGORIEN
from .workflow import FREIGEGEBEN, VERWORFEN, WARTET, WEITERGELEITET

# Freigaben ohne Änderung, die schneller als das erfolgen, gelten als Hinweis
# auf ungeprüftes Durchwinken.
SCHWELLE_DURCHWINKEN_S = 10

OHNE_KATEGORIE = "Ohne Kategorie (Fallback)"


def normalisiere(text):
    """Vergleichbare Form eines Entwurfs: einheitliche Zeilenenden, ohne Rand-Leerraum."""
    return (text or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def ist_geaendert(original, bearbeitet):
    return normalisiere(original) != normalisiere(bearbeitet)


def zeitstempel():
    return datetime.now().isoformat(timespec="milliseconds")


def pruefzeit_s(anfrage):
    """Sekunden zwischen Öffnen der Detailansicht und Freigabe, sonst None."""
    start, ende = anfrage.get("geoeffnet_um"), anfrage.get("freigegeben_um")
    if not start or not ende:
        return None
    try:
        dauer = (datetime.fromisoformat(ende) - datetime.fromisoformat(start)).total_seconds()
    except ValueError:
        return None
    return dauer if dauer >= 0 else None


def _anteil(teil, ganzes):
    return teil / ganzes if ganzes else None


def berechne(anfragen):
    anfragen = list(anfragen)
    freigaben = [a for a in anfragen if a.get("status") == FREIGEGEBEN]
    # Ältere Datensätze ohne Feld `geaendert` zählen bei Anteil und Durchwinken nicht mit.
    mit_info = [a for a in freigaben if isinstance(a.get("geaendert"), bool)]
    zeiten = [z for z in map(pruefzeit_s, freigaben) if z is not None]

    durchgewinkt = [a for a in mit_info if a["geaendert"] is False
                    and (z := pruefzeit_s(a)) is not None and z < SCHWELLE_DURCHWINKEN_S]

    weitergeleitet = sum(a.get("status") == WEITERGELEITET for a in anfragen)
    verteilung = [(k, sum(a.get("kategorie") == k for a in anfragen)) for k in KATEGORIEN]
    ohne = sum(a.get("kategorie") is None for a in anfragen)
    if ohne:
        verteilung.append((OHNE_KATEGORIE, ohne))

    return {
        "gesamt": len(anfragen),
        "zu_pruefen": sum(a.get("status") == WARTET for a in anfragen),
        "weitergeleitet": weitergeleitet,
        "anteil_weitergeleitet": _anteil(weitergeleitet, len(anfragen)),
        "freigaben": len(freigaben),
        "verworfen": sum(a.get("status") == VERWORFEN for a in anfragen),
        "anteil_angepasst": _anteil(sum(a["geaendert"] for a in mit_info), len(mit_info)),
        "median_pruefzeit_s": median(zeiten) if zeiten else None,
        "schnell_ohne_aenderung": len(durchgewinkt),
        "schwelle_s": SCHWELLE_DURCHWINKEN_S,
        "verteilung": verteilung,
    }
