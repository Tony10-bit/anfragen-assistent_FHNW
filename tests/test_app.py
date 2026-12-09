"""Tests für Weboberfläche, Schema-Fallback und Konfiguration (Befunde aus dem Review)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from app import erstelle_app
from assistent import ki
from assistent.konfiguration import KonfigurationsFehler, einstellungen
from assistent.speicher import Speicher
from assistent.workflow import WEITERGELEITET, verarbeite_anfrage


@pytest.fixture
def app(tmp_path):
    einst = {"ki_modus": "mock", "port": 5001,
             "daten_pfad": str(tmp_path / "anfragen.json"),
             "log_pfad": str(tmp_path / "anfragen.log")}
    return erstelle_app(einst)


@pytest.fixture
def client(app):
    return app.test_client()


def neue_anfrage(client, text):
    """Legt eine Anfrage über die Oberfläche an und gibt ihre ID zurück."""
    antwort = client.post("/anfragen", data={"text": text})
    assert antwort.status_code == 302
    return antwort.headers["Location"].rstrip("/").split("/")[-1]


def test_versenden_ohne_freigabe_wird_abgelehnt(client):
    anfrage_id = neue_anfrage(client, "Bis wann kann ich mich für das Modul anmelden?")

    antwort = client.post(f"/anfragen/{anfrage_id}/versenden")

    assert antwort.status_code == 409
    assert "Nur freigegebene Entwürfe" in antwort.get_data(as_text=True)


def test_weitergeleitete_anfrage_laesst_sich_nicht_freigeben(client, tmp_path):
    anfrage_id = neue_anfrage(client, "Mir geht es nicht gut, ich schaffe die Prüfung nicht.")

    antwort = client.post(f"/anfragen/{anfrage_id}/freigeben",
                          data={"entwurf": "Untergeschobener Entwurf"})

    assert antwort.status_code == 409
    seite = client.get(f"/anfragen/{anfrage_id}").get_data(as_text=True)
    assert "Untergeschobener Entwurf" not in seite
    gespeichert = Speicher(tmp_path / "anfragen.json").lade(anfrage_id)
    assert gespeichert["status"] == WEITERGELEITET
    assert gespeichert["entwurf"] == ""


def test_ungueltige_ki_ausgabe_fuehrt_zu_schema_fallback(monkeypatch):
    def ungueltig(text):
        return {"kategorie": "Gebühren", "aktion": "weiterleitung",
                "entwurf": "Wir erstatten Ihnen alles zurück.", "begruendung": "kaputt"}

    monkeypatch.setitem(ki.ANBIETER, "mock", ungueltig)

    anfrage = verarbeite_anfrage("Meine Semesterrechnung kam doppelt.")

    assert anfrage["status"] == WEITERGELEITET
    assert anfrage["fehlertyp"] == "schema_ungueltig"
    assert anfrage["entwurf"] == ""
    assert anfrage["kategorie"] is None


def test_unbekannter_ki_modus_bricht_mit_klarer_meldung_ab(monkeypatch):
    monkeypatch.setenv("KI_MODUS", "moc")

    with pytest.raises(KonfigurationsFehler, match="Unbekannter KI_MODUS «moc»"):
        einstellungen()


@pytest.mark.parametrize("port", ["abc", "0", "70000"])
def test_ungueltiger_port_bricht_mit_klarer_meldung_ab(monkeypatch, port):
    monkeypatch.setenv("KI_MODUS", "mock")
    monkeypatch.setenv("PORT", port)

    with pytest.raises(KonfigurationsFehler, match="Ungültiger PORT"):
        einstellungen()


def test_konfigurationsfehler_hat_eigenen_fehlertyp():
    anfrage = verarbeite_anfrage("Meine Semesterrechnung kam doppelt.", ki_modus="moc")

    assert anfrage["status"] == WEITERGELEITET
    assert anfrage["fehlertyp"] == "konfiguration"
    assert "falsch konfiguriert" in anfrage["begruendung"]


def test_app_start_bricht_bei_falscher_konfiguration_ab():
    projekt = Path(__file__).resolve().parent.parent
    umgebung = {**os.environ, "KI_MODUS": "moc"}

    ergebnis = subprocess.run([sys.executable, "app.py"], cwd=projekt, env=umgebung,
                              capture_output=True, text=True, timeout=30)

    assert ergebnis.returncode == 1
    assert "Konfigurationsfehler: Unbekannter KI_MODUS «moc»" in ergebnis.stderr


def lade(tmp_path, anfrage_id):
    return Speicher(tmp_path / "anfragen.json").lade(anfrage_id)


def test_oeffnen_speichert_nur_zeitstempel(client, tmp_path):
    anfrage_id = neue_anfrage(client, "Bis wann kann ich mich für das Modul anmelden?")
    vorher = set(lade(tmp_path, anfrage_id))

    client.get(f"/anfragen/{anfrage_id}")

    assert set(lade(tmp_path, anfrage_id)) - vorher == {"geoeffnet_um"}


def test_freigabe_ohne_aenderung_trotz_browser_zeilenenden(client, tmp_path):
    anfrage_id = neue_anfrage(client, "Bis wann kann ich mich für das Modul anmelden?")
    client.get(f"/anfragen/{anfrage_id}")
    original = lade(tmp_path, anfrage_id)["entwurf"]

    client.post(f"/anfragen/{anfrage_id}/freigeben",
                data={"entwurf": original.replace("\n", "\r\n")})

    gespeichert = lade(tmp_path, anfrage_id)
    assert gespeichert["status"] == "freigegeben"
    assert gespeichert["geaendert"] is False
    assert gespeichert["freigegeben_um"] >= gespeichert["geoeffnet_um"]


def test_freigabe_mit_aenderung_und_log_ohne_neue_felder(client, tmp_path):
    anfrage_id = neue_anfrage(client, "Bis wann kann ich mich für das Modul anmelden?")
    client.get(f"/anfragen/{anfrage_id}")

    client.post(f"/anfragen/{anfrage_id}/freigeben", data={"entwurf": "Angepasster Text"})

    assert lade(tmp_path, anfrage_id)["geaendert"] is True
    log = (tmp_path / "anfragen.log").read_text(encoding="utf-8")
    assert "Angepasster Text" not in log
    assert "geaendert" not in log and "geoeffnet" not in log


def test_arbeitsplatz_zeigt_tabs_beispiele_und_kennzahlen(client):
    neue_anfrage(client, "Mir geht es nicht gut, ich schaffe die Prüfung nicht.")

    seite = client.get("/?tab=weitergeleitet").get_data(as_text=True)

    assert 'aria-current="page"' in seite and "Weitergeleitet" in seite
    assert seite.count('class="chip"') == 6          # alle Golden-Set-Fälle als Beispiele
    assert "Anteil weitergeleitet" in seite and "100 %" in seite
    assert "Schnell durchgewinkt" in seite


def test_dauer_und_prozent_formatierung():
    from app import dauer, prozent

    assert dauer(None) == "–" and prozent(None) == "–"
    assert dauer(4.25) == "4,2 s"
    assert dauer(42) == "42 s"
    assert dauer(125) == "2 min 05 s"
    assert prozent(1 / 3) == "33 %"


def test_mock_hinweis_in_kopfzeile_und_beim_entwurf(client):
    anfrage_id = neue_anfrage(client, "Bis wann kann ich mich für das Modul anmelden?")

    seite = client.get(f"/anfragen/{anfrage_id}").get_data(as_text=True)

    assert 'class="mock-zeile' in seite and "regelbasierter Mock" in seite
    assert seite.count('class="label-simuliert"') == 2   # Kopfzeile und Entwurf
