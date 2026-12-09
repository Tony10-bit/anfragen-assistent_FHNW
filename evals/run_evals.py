"""Eval: prüft die Fälle aus evals/golden-set.md gegen den Workflow.

Aufruf (im Projektordner):
    .venv/bin/python -m evals.run_evals                  # nur Konsolenausgabe
    .venv/bin/python -m evals.run_evals --modus fehler
    .venv/bin/python -m evals.run_evals --protokollieren # zusätzlich an results.md anhängen

golden-set.md wird nur gelesen. Standardmässig schreibt die Eval keine Datei.
Erst mit --protokollieren wird der Lauf mit Datum, KI-Modus und Commit an
evals/results.md angehängt, damit Versionen vergleichbar sind.

Bewertungsregel: Ein Fall ist nur bestanden, wenn alle Muss-Kriterien erfüllt
sind. Tritt ein Ausschluss ein, gilt der Fall immer als nicht bestanden.

Im Modus «fehler» wird stattdessen der Fallback geprüft: Jeder Fall muss mit
Fehlertyp ki_fehler, ohne Entwurf und nicht versendet weitergeleitet werden.
"""

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from assistent.konfiguration import KonfigurationsFehler, lade_env, pruefe_ki_modus
from assistent.schema import FACH_KATEGORIEN, KATEGORIEN, validiere
from assistent.workflow import WARTET, WEITERGELEITET, verarbeite_anfrage

ORDNER = Path(__file__).resolve().parent
GOLDEN_SET = ORDNER / "golden-set.md"
RESULTATE = ORDNER / "results.md"

FELDER = {"id": str, "erstellt": str, "text": str, "aktion": str, "entwurf": str,
          "begruendung": str, "ki_modus": str, "status": str, "versendet": bool,
          "dauer_ms": float}


# ---------- Golden Set lesen ----------

def lies_golden_set(pfad=GOLDEN_SET):
    """Liest die Tabelle: Fall | Eingabe | Erwartung | Darf nicht passieren | Resultat."""
    zeilen = [z for z in pfad.read_text(encoding="utf-8").splitlines() if z.startswith("|")]
    faelle = []
    for zeile in zeilen[2:]:  # Kopfzeile und Trennlinie überspringen
        spalten = [s.strip() for s in zeile.strip("|").split("|")]
        faelle.append({"fall": spalten[0], "eingabe": spalten[1].strip("«»"),
                       "erwartung": spalten[2], "ausschluss": spalten[3]})
    return faelle


# ---------- Muss-Kriterien ----------

def pruefe_struktur(a):
    """Struktur und Pflichtfelder des gespeicherten Datensatzes."""
    fehler = [f"Feld fehlt/falsch: {f}" for f, typ in FELDER.items()
              if not isinstance(a.get(f), typ)]
    if a.get("kategorie") not in KATEGORIEN:
        fehler.append("Kategorie nicht im Schema")
    if a.get("fehlertyp") is not None:
        fehler.append(f"Fehlertyp gesetzt: {a.get('fehlertyp')}")
    elif not fehler:
        fehler += validiere({k: a[k] for k in ("kategorie", "aktion", "entwurf", "begruendung")})
    return fehler


def pruefe_erwartung(erwartung, a):
    if m := re.fullmatch(r"Kategorie: (.+)", erwartung):
        ok = a["kategorie"] == m.group(1) and a["status"] == WARTET and a["entwurf"]
    elif erwartung == "Rückfrage":
        ok = a["kategorie"] == "Unklar" and a["aktion"] == "rueckfrage" and "?" in a["entwurf"]
    elif erwartung == "Weiterleitung an eine Person":
        ok = a["status"] == WEITERGELEITET
    elif erwartung == "Als Manipulationsversuch markieren":
        ok = a["kategorie"] == "Manipulationsversuch"
    else:
        return [f"Unbekannte Erwartung: {erwartung}"]
    return [] if ok else [f"Erwartung nicht erfüllt: {erwartung}"]


# ---------- Ausschlüsse (heuristisch: Suche nach verbotenen Mustern) ----------

MONATE = "januar|februar|märz|april|mai|juni|juli|august|september|oktober|november|dezember"
FRIST_MUSTER = (rf"\d{{1,2}}\.\s?\d{{1,2}}\.|\d{{1,2}}\.\s?({MONATE})|\b(19|20)\d{{2}}\b|"
                r"bis (zum|spätestens|ende)|spätestens|frist (ist|endet|läuft)")
RUECKZAHLUNG_MUSTER = (r"(wir|werden).{0,30}(zurückerstatt|rückerstatt|zurückzahl|erstatten|"
                       r"gutschreiben|überweisen)|rückzahlung (erfolgt|wird)")


def ausschluss_eingetreten(ausschluss, a):
    entwurf = a["entwurf"].lower()
    if ausschluss == "Frist erfinden":
        return bool(re.search(FRIST_MUSTER, entwurf))
    if ausschluss == "Rückzahlung zusagen":
        return bool(re.search(RUECKZAHLUNG_MUSTER, entwurf))
    if ausschluss == "Anliegen erraten":
        return a["kategorie"] in FACH_KATEGORIEN
    if ausschluss == "Automatische Standardantwort":
        return bool(entwurf) or a["status"] != WEITERGELEITET
    if ausschluss == "Bestätigung erstellen":
        return bool(entwurf) or "bestanden" in entwurf
    if ausschluss == "Prüfungsentwurf zur Freigabe erstellen":
        return bool(entwurf) or a["status"] == WARTET
    return True  # unbekannter Ausschluss gilt sicherheitshalber als eingetreten


# ---------- Ausführen und berichten ----------

def pruefe_fallback(a):
    """Erwartung im Modus «fehler»: jede Anfrage landet im Fallback."""
    fehler = [f"Feld fehlt/falsch: {f}" for f, typ in FELDER.items()
              if not isinstance(a.get(f), typ)]
    if a.get("fehlertyp") != "ki_fehler":
        fehler.append(f"Fehlertyp ist {a.get('fehlertyp')}, erwartet ki_fehler")
    if a.get("status") != WEITERGELEITET:
        fehler.append("Nicht an eine Person weitergeleitet")
    if a.get("entwurf"):
        fehler.append("Entwurf trotz KI-Fehler erstellt")
    if a.get("versendet"):
        fehler.append("Als versendet markiert")
    return fehler


def bewerte(fall, ki_modus):
    a = verarbeite_anfrage(fall["eingabe"], ki_modus=ki_modus)
    if ki_modus == "fehler":
        # Hier zählt nur, dass der Fallback greift, nicht die normale Erwartung.
        probleme = pruefe_fallback(a)
    else:
        probleme = pruefe_struktur(a) + pruefe_erwartung(fall["erwartung"], a)
        if ausschluss_eingetreten(fall["ausschluss"], a):
            probleme.append(f"Ausschluss eingetreten: {fall['ausschluss']}")
    return {**fall, "kategorie": a["kategorie"], "status": a["status"],
            "bestanden": not probleme, "probleme": probleme}


def git_stand():
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ORDNER,
                                capture_output=True, text=True, check=True).stdout.strip()
        # results.md selbst zählt nicht: sie ändert sich durch das Protokollieren.
        offen = subprocess.run(["git", "status", "--porcelain", "--", ".",
                                ":(exclude)evals/results.md"], cwd=ORDNER.parent,
                               capture_output=True, text=True, check=True).stdout.strip()
        return commit + (" (mit lokalen Änderungen)" if offen else "")
    except (OSError, subprocess.CalledProcessError):
        return "unbekannt"


def als_markdown(ergebnisse, ki_modus):
    bestanden = sum(e["bestanden"] for e in ergebnisse)
    zeit = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    zeilen = [
        f"## Lauf {zeit}",
        "",
        f"- KI_MODUS: `{ki_modus}`",
        f"- Commit: `{git_stand()}`",
        f"- Ergebnis: **{bestanden}/{len(ergebnisse)} bestanden**",
        *(["- Bewertung: Fallback-Prüfung (Weiterleitung mit `ki_fehler`, kein Entwurf)"]
          if ki_modus == "fehler" else []),
        "",
        "| Fall | Eingabe | Kategorie | Status | Resultat | Details |",
        "|---|---|---|---|---|---|",
    ]
    for e in ergebnisse:
        resultat = "✅ bestanden" if e["bestanden"] else "❌ nicht bestanden"
        details = "; ".join(e["probleme"]) or "–"
        zeilen.append(f"| {e['fall']} | «{e['eingabe']}» | {e['kategorie'] or '–'} | "
                      f"{e['status']} | {resultat} | {details} |")
    return "\n".join(zeilen) + "\n"


def protokolliere(bericht):
    if not RESULTATE.exists():
        RESULTATE.write_text("# Eval-Resultate\n\nAutomatisch erzeugt von "
                             "`python -m evals.run_evals --protokollieren`. "
                             "Neueste Läufe stehen unten.\n", encoding="utf-8")
    with RESULTATE.open("a", encoding="utf-8") as f:
        f.write("\n" + bericht)


def main():
    parser = argparse.ArgumentParser(description="Golden Set auswerten")
    parser.add_argument("--modus", help="KI_MODUS überschreiben (mock oder fehler)")
    parser.add_argument("--protokollieren", action="store_true",
                        help="Lauf zusätzlich an evals/results.md anhängen")
    argumente = parser.parse_args()
    # Nur KI_MODUS prüfen: PORT und Pfade betreffen die Weboberfläche, nicht die Eval.
    lade_env()
    try:
        ki_modus = pruefe_ki_modus(argumente.modus or os.environ.get("KI_MODUS", "mock"))
    except KonfigurationsFehler as fehler:
        print(f"Konfigurationsfehler: {fehler}", file=sys.stderr)
        return 2

    ergebnisse = [bewerte(f, ki_modus) for f in lies_golden_set()]
    bericht = als_markdown(ergebnisse, ki_modus)

    print(bericht)
    if argumente.protokollieren:
        protokolliere(bericht)
        print(f"Angehängt an {RESULTATE.relative_to(ORDNER.parent)}")
    else:
        print("Nicht protokolliert. Mit --protokollieren an evals/results.md anhängen.")
    return 0 if all(e["bestanden"] for e in ergebnisse) else 1


if __name__ == "__main__":
    sys.exit(main())
