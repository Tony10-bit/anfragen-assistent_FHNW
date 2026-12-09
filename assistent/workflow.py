"""Deterministischer Workflow:
Eingabe → KI-Schritt → Prüfung → Fallback → Freigabe → Speicherung.

Nur `ordne_ein()` ist der KI-Schritt. Alles andere hier ist feste Logik,
die immer gleich abläuft und getestet wird.
"""

import time
import uuid
from datetime import datetime

from . import ki
from .konfiguration import KonfigurationsFehler
from .schema import (AKTION_ENTWURF, AKTION_RUECKFRAGE, AKTION_WEITERLEITUNG,
                     validiere)

MAX_LAENGE = 5000

# Statuswerte
WARTET = "wartet_auf_freigabe"
FREIGEGEBEN = "freigegeben"
VERWORFEN = "verworfen"
WEITERGELEITET = "weitergeleitet"


# Begründung im Fallback, je nach Fehlertyp.
FALLBACK_BEGRUENDUNG = {
    "ki_fehler": "Fallback: KI-Schritt ist fehlgeschlagen",
    "schema_ungueltig": "Fallback: KI-Schritt lieferte kein gültiges Ergebnis",
    "konfiguration": "Fallback: KI_MODUS ist falsch konfiguriert, KI-Schritt nicht ausgeführt",
}


class EingabeFehler(ValueError):
    """Die Anfrage ist leer oder zu lang."""


class ZustandsFehler(ValueError):
    """Eine Aktion ist im aktuellen Status nicht erlaubt."""


def pruefe_eingabe(text):
    """Schritt «Eingabe»: Anfrage erfassen und prüfen."""
    if not isinstance(text, str) or not text.strip():
        raise EingabeFehler("Die Anfrage ist leer.")
    if len(text) > MAX_LAENGE:
        raise EingabeFehler(f"Die Anfrage ist länger als {MAX_LAENGE} Zeichen.")
    return text.strip()


def verarbeite_anfrage(text, ki_modus="mock"):
    """Verarbeitet eine neue Anfrage und gibt einen Datensatz zurück.

    Der Datensatz wartet danach entweder auf menschliche Freigabe
    oder ist an eine Person weitergeleitet. Freigegeben wird hier nie.
    """
    start = time.perf_counter()
    text = pruefe_eingabe(text)

    fehlertyp = None
    try:
        ausgabe = ki.ordne_ein(text, ki_modus)            # KI-Schritt
        if validiere(ausgabe):                            # Prüfung
            fehlertyp = "schema_ungueltig"
    except KonfigurationsFehler:  # falsche Einstellung, kein Ausfall der KI
        fehlertyp = "konfiguration"
    except Exception:  # jeder andere Fehler im KI-Schritt führt in den Fallback
        fehlertyp = "ki_fehler"

    if fehlertyp:                                         # Fallback
        ausgabe = {"kategorie": None, "aktion": AKTION_WEITERLEITUNG, "entwurf": "",
                   "begruendung": FALLBACK_BEGRUENDUNG[fehlertyp]}

    status = WEITERGELEITET if ausgabe["aktion"] == AKTION_WEITERLEITUNG else WARTET

    return {
        "id": uuid.uuid4().hex[:8],
        "erstellt": datetime.now().isoformat(timespec="seconds"),
        "text": text,
        "kategorie": ausgabe["kategorie"],
        "aktion": ausgabe["aktion"],
        "entwurf": ausgabe["entwurf"],
        "begruendung": ausgabe["begruendung"],
        "ki_modus": ki_modus,
        "status": status,
        "versendet": False,
        "fehlertyp": fehlertyp,
        "dauer_ms": round((time.perf_counter() - start) * 1000, 2),
    }


def freigeben(anfrage, entwurf):
    """Schritt «Freigabe»: Nur ein Mensch ruft das auf (Klick auf «Freigeben»)."""
    if anfrage["status"] != WARTET:
        raise ZustandsFehler("Nur wartende Entwürfe können freigegeben werden.")
    if anfrage["aktion"] not in (AKTION_ENTWURF, AKTION_RUECKFRAGE):
        raise ZustandsFehler("Diese Anfrage hat keinen Entwurf.")
    if not entwurf or not entwurf.strip():
        raise ZustandsFehler("Ein leerer Entwurf kann nicht freigegeben werden.")
    anfrage["entwurf"] = entwurf.strip()
    anfrage["status"] = FREIGEGEBEN
    return anfrage


def verwerfen(anfrage):
    if anfrage["status"] != WARTET:
        raise ZustandsFehler("Nur wartende Entwürfe können verworfen werden.")
    anfrage["status"] = VERWORFEN
    return anfrage


def markiere_versendet(anfrage):
    """Simulierter Versand. Es wird nichts verschickt, nur markiert.

    Ein Entwurf, der nicht freigegeben ist, wird NIE als versendet markiert.
    """
    if anfrage["status"] != FREIGEGEBEN:
        raise ZustandsFehler("Nur freigegebene Entwürfe können als versendet markiert werden.")
    anfrage["versendet"] = True
    return anfrage
