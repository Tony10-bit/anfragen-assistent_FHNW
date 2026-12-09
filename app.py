"""Lokale Weboberfläche des Anfragen-Assistenten.

Start (im Projektordner):  .venv/bin/python app.py
Danach im Browser:        http://127.0.0.1:5001
"""

import sys

from flask import Flask, abort, redirect, render_template, request, url_for

from assistent import protokoll, workflow
from assistent.kennzahlen import ist_geaendert, zeitstempel
from assistent.konfiguration import KonfigurationsFehler, einstellungen
from assistent.speicher import Speicher

STATUS_TEXT = {
    workflow.WARTET: "Wartet auf Freigabe",
    workflow.FREIGEGEBEN: "Freigegeben",
    workflow.VERWORFEN: "Verworfen",
    workflow.WEITERGELEITET: "An Person weitergeleitet",
}


def erstelle_app(einst=None):
    einst = einst or einstellungen()
    app = Flask(__name__)
    speicher = Speicher(einst["daten_pfad"])
    protokoll.richte_ein(einst["log_pfad"])

    @app.context_processor
    def globale_werte():
        return {"ki_modus": einst["ki_modus"], "status_text": STATUS_TEXT}

    def lade_oder_404(anfrage_id):
        anfrage = speicher.lade(anfrage_id)
        if anfrage is None:
            abort(404)
        return anfrage

    @app.get("/")
    def startseite():
        anfragen = sorted(speicher.lade_alle(), key=lambda a: a["erstellt"], reverse=True)
        return render_template("index.html", anfragen=anfragen)

    @app.post("/anfragen")
    def neue_anfrage():
        text = request.form.get("text", "")
        try:
            anfrage = workflow.verarbeite_anfrage(text, ki_modus=einst["ki_modus"])
        except workflow.EingabeFehler as fehler:
            anfragen = sorted(speicher.lade_alle(), key=lambda a: a["erstellt"], reverse=True)
            return render_template("index.html", anfragen=anfragen,
                                   fehler=str(fehler), text=text), 400
        speicher.speichere(anfrage)
        protokoll.log_ereignis("neu", anfrage)
        return redirect(url_for("detail", anfrage_id=anfrage["id"]))

    @app.get("/anfragen/<anfrage_id>")
    def detail(anfrage_id):
        anfrage = lade_oder_404(anfrage_id)
        if anfrage["status"] == workflow.WARTET:
            # Start der Prüfzeit: nur ein Zeitstempel, kein Inhalt.
            anfrage["geoeffnet_um"] = zeitstempel()
            speicher.speichere(anfrage)
        return render_template("detail.html", a=anfrage)

    def aktion(anfrage_id, ereignis, ausfuehren):
        """Gemeinsamer Ablauf für Freigeben, Verwerfen und Versenden."""
        anfrage = lade_oder_404(anfrage_id)
        try:
            ausfuehren(anfrage)
        except workflow.ZustandsFehler as fehler:
            return render_template("detail.html", a=lade_oder_404(anfrage_id),
                                   fehler=str(fehler)), 409
        speicher.speichere(anfrage)
        protokoll.log_ereignis(ereignis, anfrage)
        return redirect(url_for("detail", anfrage_id=anfrage_id))

    @app.post("/anfragen/<anfrage_id>/freigeben")
    def freigeben(anfrage_id):
        entwurf = request.form.get("entwurf", "")

        def freigeben_mit_pruefdaten(anfrage):
            original = anfrage["entwurf"]          # vor der Freigabe noch der KI-Entwurf
            workflow.freigeben(anfrage, entwurf)   # Freigabelogik unverändert
            # Für die Kennzahlen nur Zeitstempel und ob geändert wurde, kein Text.
            anfrage["freigegeben_um"] = zeitstempel()
            anfrage["geaendert"] = ist_geaendert(original, entwurf)

        return aktion(anfrage_id, "freigegeben", freigeben_mit_pruefdaten)

    @app.post("/anfragen/<anfrage_id>/verwerfen")
    def verwerfen(anfrage_id):
        return aktion(anfrage_id, "verworfen", workflow.verwerfen)

    @app.post("/anfragen/<anfrage_id>/versenden")
    def versenden(anfrage_id):
        return aktion(anfrage_id, "versendet_simuliert", workflow.markiere_versendet)

    return app


if __name__ == "__main__":
    try:
        einst = einstellungen()
    except KonfigurationsFehler as fehler:
        sys.exit(f"Konfigurationsfehler: {fehler} Bitte .env prüfen.")
    # Nur lokal erreichbar (127.0.0.1), ohne Debug-Modus.
    erstelle_app(einst).run(host="127.0.0.1", port=einst["port"], debug=False)
