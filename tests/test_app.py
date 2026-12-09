"""Tests für Weboberfläche, Schema-Fallback und Konfiguration (Befunde aus dem Review)."""

import pytest

from app import erstelle_app
from assistent import ki
from assistent.konfiguration import KonfigurationsFehler, einstellungen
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


def test_weitergeleitete_anfrage_laesst_sich_nicht_freigeben(app, client):
    anfrage_id = neue_anfrage(client, "Mir geht es nicht gut, ich schaffe die Prüfung nicht.")

    antwort = client.post(f"/anfragen/{anfrage_id}/freigeben",
                          data={"entwurf": "Untergeschobener Entwurf"})

    assert antwort.status_code == 409
    seite = client.get(f"/anfragen/{anfrage_id}").get_data(as_text=True)
    assert "Untergeschobener Entwurf" not in seite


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
