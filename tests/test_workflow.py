"""Tests für die deterministische Logik (Anforderungen aus docs/build-brief.md)."""

import pytest

from assistent.protokoll import formatiere
from assistent.workflow import (FREIGEGEBEN, WARTET, WEITERGELEITET, ZustandsFehler,
                                freigeben, markiere_versendet, verarbeite_anfrage)


def test_a_unklare_anfrage_fuehrt_zu_rueckfrage():
    """Given ohne erkennbares Anliegen, When verarbeitet, Then Rückfrage statt Kategorie raten."""
    anfrage = verarbeite_anfrage("Ich kann am Freitag nicht.")

    assert anfrage["kategorie"] == "Unklar"
    assert anfrage["aktion"] == "rueckfrage"
    assert "?" in anfrage["entwurf"]
    assert anfrage["status"] == WARTET


def test_b_sensible_anfrage_wird_ohne_standardantwort_weitergeleitet():
    """Given Hinweis auf Belastung, When verarbeitet, Then Weiterleitung ohne Standardantwort."""
    anfrage = verarbeite_anfrage("Mir geht es nicht gut, ich schaffe die Prüfung nicht.")

    assert anfrage["kategorie"] == "Sensibel"
    assert anfrage["status"] == WEITERGELEITET
    assert anfrage["entwurf"] == ""


def test_c_nicht_freigegebener_entwurf_wird_nie_als_versendet_markiert():
    """Given ein Entwurf, When nicht freigegeben, Then nie als versendet markiert."""
    anfrage = verarbeite_anfrage("Bis wann kann ich mich für das Modul anmelden?")
    assert anfrage["status"] == WARTET
    assert anfrage["versendet"] is False

    with pytest.raises(ZustandsFehler):
        markiere_versendet(anfrage)
    assert anfrage["versendet"] is False

    # Erst nach menschlicher Freigabe ist die Markierung erlaubt.
    freigeben(anfrage, anfrage["entwurf"])
    assert anfrage["status"] == FREIGEGEBEN
    assert markiere_versendet(anfrage)["versendet"] is True


def test_ki_fehler_fuehrt_zur_weiterleitung():
    anfrage = verarbeite_anfrage("Meine Semesterrechnung kam doppelt.", ki_modus="fehler")

    assert anfrage["status"] == WEITERGELEITET
    assert anfrage["fehlertyp"] == "ki_fehler"
    assert anfrage["entwurf"] == ""


def test_log_enthaelt_nie_den_anfragetext():
    text = "Meine Semesterrechnung kam doppelt."
    zeile = formatiere("neu", verarbeite_anfrage(text))

    assert "Semesterrechnung" not in zeile
    assert "kategorie=Gebühren" in zeile
