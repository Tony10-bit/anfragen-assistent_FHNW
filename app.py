"""Lokale Weboberfläche des Anfragen-Assistenten.

Start (im Projektordner):  .venv/bin/python app.py
Danach im Browser:        http://127.0.0.1:5001
"""

import sys

from flask import Flask, abort, redirect, render_template, request, url_for

from assistent import protokoll, workflow
from assistent.kennzahlen import berechne, ist_geaendert, pruefzeit_s, zeitstempel
from assistent.konfiguration import KonfigurationsFehler, einstellungen
from assistent.speicher import Speicher
from evals.run_evals import lies_golden_set

STATUS_TEXT = {
    workflow.WARTET: "Wartet auf Freigabe",
    workflow.FREIGEGEBEN: "Freigegeben",
    workflow.VERWORFEN: "Verworfen",
    workflow.WEITERGELEITET: "An Person weitergeleitet",
}

# Tabs der Warteschlange: Schlüssel, Titel, Statuswerte, neueste zuerst?
TABS = [
    ("zu_pruefen", "Zu prüfen", [workflow.WARTET], False),
    ("weitergeleitet", "Weitergeleitet", [workflow.WEITERGELEITET], False),
    ("erledigt", "Erledigt", [workflow.FREIGEGEBEN, workflow.VERWORFEN], True),
]


def tab_fuer(anfrage):
    for schluessel, _, stati, _ in TABS:
        if anfrage["status"] in stati:
            return schluessel
    return TABS[0][0]


def prozent(wert):
    return "–" if wert is None else f"{round(wert * 100)} %"


def dauer(sekunden):
    if sekunden is None:
        return "–"
    if sekunden < 60:
        text = f"{sekunden:.0f}" if sekunden >= 10 else f"{sekunden:.1f}".replace(".", ",")
        return f"{text} s"
    minuten, rest = divmod(round(sekunden), 60)
    return f"{minuten} min {rest:02d} s"


def erstelle_app(einst=None):
    einst = einst or einstellungen()
    app = Flask(__name__)
    speicher = Speicher(einst["daten_pfad"])
    protokoll.richte_ein(einst["log_pfad"])

    app.add_template_filter(prozent)
    app.add_template_filter(dauer)
    app.add_template_global(pruefzeit_s)
    beispiele = lies_golden_set()  # Beispiel-Chips: die Fälle aus dem Golden Set

    @app.context_processor
    def globale_werte():
        return {"ki_modus": einst["ki_modus"], "status_text": STATUS_TEXT}

    def arbeitsplatz(auswahl=None, fehler=None, text="", code=200):
        """Dreispaltige Ansicht: Eingang + Warteschlange, Detail, Übersicht."""
        alle = speicher.lade_alle()
        tab = request.args.get("tab")
        if tab not in {t[0] for t in TABS}:
            tab = tab_fuer(auswahl) if auswahl else TABS[0][0]
        tabs = []
        for schluessel, titel, stati, neueste_zuerst in TABS:
            eintraege = sorted((a for a in alle if a["status"] in stati),
                               key=lambda a: a["erstellt"], reverse=neueste_zuerst)
            tabs.append({"schluessel": schluessel, "titel": titel, "eintraege": eintraege})
        aktiv = next(t for t in tabs if t["schluessel"] == tab)
        return render_template("arbeitsplatz.html", tabs=tabs, aktiv=aktiv, a=auswahl,
                               kennzahlen=berechne(alle), beispiele=beispiele,
                               fehler=fehler, text=text), code

    def lade_oder_404(anfrage_id):
        anfrage = speicher.lade(anfrage_id)
        if anfrage is None:
            abort(404)
        return anfrage

    @app.get("/")
    def startseite():
        return arbeitsplatz()

    @app.post("/anfragen")
    def neue_anfrage():
        text = request.form.get("text", "")
        try:
            anfrage = workflow.verarbeite_anfrage(text, ki_modus=einst["ki_modus"])
        except workflow.EingabeFehler as fehler:
            return arbeitsplatz(fehler=str(fehler), text=text, code=400)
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
        return arbeitsplatz(auswahl=anfrage)

    def aktion(anfrage_id, ereignis, ausfuehren):
        """Gemeinsamer Ablauf für Freigeben, Verwerfen und Versenden."""
        anfrage = lade_oder_404(anfrage_id)
        try:
            ausfuehren(anfrage)
        except workflow.ZustandsFehler as fehler:
            return arbeitsplatz(auswahl=lade_oder_404(anfrage_id), fehler=str(fehler), code=409)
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
