"""Tests für die Kennzahlen der Übersicht."""

import pytest

from assistent.kennzahlen import (OHNE_KATEGORIE, berechne, ist_geaendert, pruefzeit_s)


def anfrage(status, kategorie="Anmeldung", geoeffnet=None, freigegeben=None, geaendert=None):
    a = {"status": status, "kategorie": kategorie}
    if geoeffnet:
        a["geoeffnet_um"] = f"2026-12-10T09:00:{geoeffnet}"
    if freigegeben:
        a["freigegeben_um"] = f"2026-12-10T09:00:{freigegeben}"
    if geaendert is not None:
        a["geaendert"] = geaendert
    return a


def test_leere_liste_ergibt_keine_anteile():
    k = berechne([])

    assert k["gesamt"] == 0
    assert k["zu_pruefen"] == 0
    assert k["anteil_weitergeleitet"] is None
    assert k["anteil_angepasst"] is None
    assert k["median_pruefzeit_s"] is None
    assert k["schnell_ohne_aenderung"] == 0


def test_zu_pruefen_und_anteil_weitergeleitet():
    k = berechne([
        anfrage("wartet_auf_freigabe"),
        anfrage("wartet_auf_freigabe"),
        anfrage("weitergeleitet", "Sensibel"),
        anfrage("verworfen"),
    ])

    assert k["zu_pruefen"] == 2
    assert k["anteil_weitergeleitet"] == pytest.approx(0.25)


def test_anteil_angepasst_zaehlt_nur_freigaben_mit_info():
    k = berechne([
        anfrage("freigegeben", geaendert=True),
        anfrage("freigegeben", geaendert=False),
        anfrage("freigegeben", geaendert=False),
        anfrage("freigegeben"),                    # alter Datensatz ohne Feld
        anfrage("verworfen", geaendert=True),      # keine Freigabe
    ])

    assert k["freigaben"] == 4
    assert k["anteil_angepasst"] == pytest.approx(1 / 3)


def test_median_pruefzeit():
    k = berechne([
        anfrage("freigegeben", geoeffnet="00.000", freigegeben="04.000", geaendert=False),
        anfrage("freigegeben", geoeffnet="00.000", freigegeben="20.000", geaendert=True),
        anfrage("freigegeben", geoeffnet="00.000", freigegeben="50.000", geaendert=True),
        anfrage("freigegeben", geaendert=True),    # ohne Zeitstempel: nicht im Median
    ])

    assert k["median_pruefzeit_s"] == pytest.approx(20)


def test_durchwinken_nur_ohne_aenderung_und_unter_schwelle():
    k = berechne([
        anfrage("freigegeben", geoeffnet="00.000", freigegeben="03.500", geaendert=False),  # zählt
        anfrage("freigegeben", geoeffnet="00.000", freigegeben="09.999", geaendert=False),  # zählt
        anfrage("freigegeben", geoeffnet="00.000", freigegeben="10.000", geaendert=False),  # Grenze
        anfrage("freigegeben", geoeffnet="00.000", freigegeben="02.000", geaendert=True),   # geändert
        anfrage("freigegeben", geaendert=False),                                            # ohne Zeit
    ])

    assert k["schnell_ohne_aenderung"] == 2


def test_verteilung_nach_kategorie_mit_fallback():
    k = berechne([
        anfrage("wartet_auf_freigabe", "Gebühren"),
        anfrage("wartet_auf_freigabe", "Gebühren"),
        anfrage("weitergeleitet", "Sensibel"),
        anfrage("weitergeleitet", None),
    ])
    verteilung = dict(k["verteilung"])

    assert verteilung["Gebühren"] == 2
    assert verteilung["Sensibel"] == 1
    assert verteilung["Anmeldung"] == 0
    assert verteilung[OHNE_KATEGORIE] == 1


def test_pruefzeit_negativ_oder_kaputt_ergibt_none():
    assert pruefzeit_s({"geoeffnet_um": "2026-12-10T09:00:10",
                        "freigegeben_um": "2026-12-10T09:00:05"}) is None
    assert pruefzeit_s({"geoeffnet_um": "kaputt", "freigegeben_um": "2026-12-10T09:00:05"}) is None


def test_zeilenenden_aus_dem_browser_gelten_nicht_als_aenderung():
    assert not ist_geaendert("Guten Tag\n\nText", "Guten Tag\r\n\r\nText  ")
    assert ist_geaendert("Guten Tag\n\nText", "Guten Tag\n\nAnderer Text")
