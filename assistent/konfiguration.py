"""Konfiguration aus Umgebungsvariablen oder einer lokalen .env-Datei.

Bewusst ohne Zusatzpaket: Die .env wird Zeile für Zeile als NAME=WERT gelesen.
Bereits gesetzte Umgebungsvariablen haben Vorrang.

`einstellungen()` prüft die Werte beim Start. Ein unbekannter KI_MODUS oder
ein ungültiger PORT führt zu einem `KonfigurationsFehler` mit klarer Meldung,
statt dass das System still mit falschen Werten läuft.
"""

import os
from pathlib import Path

PROJEKT = Path(__file__).resolve().parent.parent


class KonfigurationsFehler(ValueError):
    """Ein Konfigurationswert ist ungültig."""


def pruefe_ki_modus(modus):
    from .ki import ANBIETER  # hier importiert, weil ki.py dieses Modul importiert

    if modus not in ANBIETER:
        erlaubt = " oder ".join(ANBIETER)
        raise KonfigurationsFehler(
            f"Unbekannter KI_MODUS «{modus}». Erlaubt ist {erlaubt}.")
    return modus


def pruefe_port(wert):
    try:
        port = int(wert)
    except (TypeError, ValueError):
        port = None
    if port is None or not 1 <= port <= 65535:
        raise KonfigurationsFehler(
            f"Ungültiger PORT «{wert}». Erlaubt ist eine Zahl zwischen 1 und 65535.")
    return port


def lade_env(pfad=PROJEKT / ".env"):
    pfad = Path(pfad)
    if not pfad.exists():
        return
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if not zeile or zeile.startswith("#") or "=" not in zeile:
            continue
        name, wert = zeile.split("=", 1)
        os.environ.setdefault(name.strip(), wert.strip())


def einstellungen():
    lade_env()
    return {
        "ki_modus": pruefe_ki_modus(os.environ.get("KI_MODUS", "mock")),
        "daten_pfad": os.environ.get("DATEN_PFAD", str(PROJEKT / "daten" / "anfragen.json")),
        "log_pfad": os.environ.get("LOG_PFAD", str(PROJEKT / "daten" / "anfragen.log")),
        "port": pruefe_port(os.environ.get("PORT", "5001")),
    }
