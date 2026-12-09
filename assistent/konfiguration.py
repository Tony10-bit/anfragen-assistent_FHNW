"""Konfiguration aus Umgebungsvariablen oder einer lokalen .env-Datei.

Bewusst ohne Zusatzpaket: Die .env wird Zeile für Zeile als NAME=WERT gelesen.
Bereits gesetzte Umgebungsvariablen haben Vorrang.
"""

import os
from pathlib import Path

PROJEKT = Path(__file__).resolve().parent.parent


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
        "ki_modus": os.environ.get("KI_MODUS", "mock"),
        "daten_pfad": os.environ.get("DATEN_PFAD", str(PROJEKT / "daten" / "anfragen.json")),
        "log_pfad": os.environ.get("LOG_PFAD", str(PROJEKT / "daten" / "anfragen.log")),
        "port": int(os.environ.get("PORT", "5001")),
    }
