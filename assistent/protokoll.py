"""Logging ohne sensible Inhalte.

Ins Log kommen NUR die Felder aus `ERLAUBTE_FELDER`. Der Anfragetext und
der Entwurf werden nie geloggt, auch nicht bei Fehlern.
"""

import logging
from pathlib import Path

ERLAUBTE_FELDER = ("id", "kategorie", "status", "dauer_ms", "fehlertyp")

logger = logging.getLogger("anfragen")


def richte_ein(log_datei):
    """Schreibt das Log in eine Datei und auf die Konsole."""
    Path(log_datei).parent.mkdir(parents=True, exist_ok=True)
    for alter_handler in list(logger.handlers):  # nicht doppelt einrichten
        logger.removeHandler(alter_handler)
        alter_handler.close()
    format_ = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    for handler in (logging.FileHandler(log_datei, encoding="utf-8"), logging.StreamHandler()):
        handler.setFormatter(format_)
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def formatiere(ereignis, anfrage):
    felder = " ".join(f"{feld}={anfrage.get(feld)}" for feld in ERLAUBTE_FELDER)
    return f"ereignis={ereignis} {felder}"


def log_ereignis(ereignis, anfrage):
    logger.info(formatiere(ereignis, anfrage))
