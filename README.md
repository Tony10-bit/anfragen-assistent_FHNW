# Anfragen-Assistent

Track C · Mini-System für Studienadministration

## Problem

Die Studienadministration erhält viele frei formulierte Anfragen, die manuell sortiert und beantwortet werden. Der Anfragen-Assistent ordnet jede Anfrage einer Kategorie zu und schreibt einen Antwortentwurf. Ein Mensch prüft den Entwurf und kann ihn ändern, freigeben oder verwerfen. Unklare Anfragen führen zu einer Rückfrage. Sensible Anfragen, Manipulationsversuche und Fehler werden an eine Person weitergeleitet.

> **Wichtig:** Der KI-Schritt ist **simuliert**: Ein regelbasierter Mock sucht nach Stichworten, ein echtes Sprachmodell gibt es nicht. Das System verwendet nur fiktive Daten und verschickt keine E-Mails.

Mehr dazu: [Build Brief](docs/build-brief.md) · [Architektur](docs/architecture.md) · [Rechte und Risiken](docs/risks.md) · [Golden Set](evals/golden-set.md)

## Setup

Voraussetzung: Python 3.10 oder neuer (getestet mit 3.13).

```bash
python3 -m venv .venv                         # abgeschottete Projektumgebung
.venv/bin/pip install -r requirements.txt     # Flask und pytest installieren
cp .env.example .env                          # optional: Konfiguration anpassen
```

## Start

```bash
.venv/bin/python app.py
```

Danach im Browser **http://127.0.0.1:5001** öffnen. Beenden mit `Ctrl + C`.

Die Oberfläche hat drei Spalten:
- **Links:** Eingang simulieren (Textfeld und Beispiele aus dem Golden Set) und darunter die Warteschlange mit den Tabs *Zu prüfen*, *Weitergeleitet* und *Erledigt*.
- **Mitte:** die gewählte Anfrage mit Kategorie, Status, Begründung und bearbeitbarem Entwurf. Darunter zeigt «Deine Änderungen am KI-Entwurf» live, welche Wörter du gegenüber dem Original entfernt oder ergänzt hast.
- **Rechts:** Kennzahlen: Anzahl zu prüfen, Anteil weitergeleitet, Anteil angepasster Entwürfe, Median-Prüfzeit, Freigaben ohne Änderung in unter 10 Sekunden und Verteilung nach Kategorie.

Ablauf:
1. Anfrage eingeben oder ein Beispiel wählen, dann «Anfrage verarbeiten» klicken.
2. Kategorie, Begründung und Entwurf prüfen.
3. Entwurf bei Bedarf ändern, dann **Freigeben** oder **Verwerfen** klicken. Freigegeben wird nur durch diesen Klick.
4. Nach der Freigabe lässt sich die Antwort «als versendet markieren». Das ist nur simuliert, es wird nichts verschickt.

**Prüfzeit:** Gemessen wird vom letzten Öffnen einer wartenden Anfrage bis zur Freigabe. Dafür speichert die App nur die Zeitstempel `geoeffnet_um` und `freigegeben_um` sowie `geaendert` (ja/nein) im Datensatz, keinen zusätzlichen Text. Das Log bleibt unverändert. Ältere Datensätze ohne diese Felder zählen bei Prüfzeit und Anteil angepasst nicht mit. «Schnell durchgewinkt» ist ein Hinweis, kein Beweis.

### Fehler-Fallback vorführen

In `.env` den Wert `KI_MODUS=fehler` setzen und die App neu starten. Der KI-Schritt schlägt dann bei jeder Anfrage fehl. Die Anfrage wird mit dem Fehlertyp `ki_fehler` an eine Person weitergeleitet und bekommt keinen Entwurf. Für den Normalbetrieb wieder `KI_MODUS=mock` setzen.

Ein unbekannter `KI_MODUS` (zum Beispiel ein Tippfehler) oder ein ungültiger `PORT` wird beim Start erkannt: Die App bricht mit einer klaren Meldung ab, statt still jede Anfrage weiterzuleiten. Im Workflow erhält ein solcher Fehler den eigenen Fehlertyp `konfiguration`, getrennt von `ki_fehler`.

## Tests und Evals

```bash
.venv/bin/python -m pytest                    # Tests der deterministischen Logik
.venv/bin/python -m evals.run_evals           # Golden Set auswerten (nur Konsole)
.venv/bin/python -m evals.run_evals --modus fehler   # Eval mit simuliertem KI-Fehler
.venv/bin/python -m evals.run_evals --protokollieren # Lauf zusätzlich an results.md anhängen
```

- **Tests** ([tests/test_workflow.py](tests/test_workflow.py)) prüfen die Anforderungen a), b) und c) aus dem Build Brief, den Fehler-Fallback und das Log ohne Anfragetext. [tests/test_app.py](tests/test_app.py) prüft über die Weboberfläche die Ansicht, die Erfassung der Prüfzeit, dass Versenden ohne Freigabe abgelehnt wird (409) und eine weitergeleitete Anfrage sich nicht freigeben lässt. Ausserdem prüft es den Fallback bei ungültiger KI-Ausgabe (`schema_ungueltig`) und die Prüfung der Konfiguration. [tests/test_kennzahlen.py](tests/test_kennzahlen.py) prüft die Berechnung der Kennzahlen.
- **Eval mit `--modus fehler`:** Hier wird nicht die normale Erwartung geprüft, sondern der Fallback. Ein Fall ist bestanden, wenn die Anfrage mit dem Fehlertyp `ki_fehler`, ohne Entwurf und nicht versendet an eine Person weitergeleitet wird. Erwartet ist also 6/6 bestanden und Exit-Code 0. Greift der Fallback nicht, schlägt die Eval fehl.
- **Evals** ([evals/run_evals.py](evals/run_evals.py)) lesen alle Fälle aus `evals/golden-set.md`. Geprüft werden Kategorie, Struktur, Pflichtfelder und Ausschlüsse. Standardmässig erscheint das Ergebnis nur in der Konsole, es wird keine Datei geändert. Erst mit `--protokollieren` wird der Lauf mit Datum, KI-Modus und Commit an [evals/results.md](evals/results.md) angehängt, so lassen sich Versionen vergleichen. Protokolliert wird nur bewusst, zum Beispiel vor einem Pull Request. Die Datei `golden-set.md` selbst bleibt unverändert.

## Aufbau

| Schritt | Datei | Ausführung |
|---|---|---|
| Eingabe | `assistent/workflow.py` (`pruefe_eingabe`) | Deterministisch |
| KI-Schritt | `assistent/ki.py` (Mock, austauschbar über `ANBIETER`) | Simuliert |
| Prüfung | `assistent/schema.py` (`validiere`) | Deterministisch |
| Fallback | `assistent/workflow.py` (`verarbeite_anfrage`) | Deterministisch |
| Freigabe | `app.py`, `templates/arbeitsplatz.html`, `static/arbeitsplatz.js` (Beispiele, Diff) | Mensch |
| Kennzahlen | `assistent/kennzahlen.py` | Deterministisch, nur lesend |
| Speicherung | `assistent/speicher.py` (JSON in `daten/`) | Deterministisch |
| Logging | `assistent/protokoll.py` | Nur ID, Kategorie, Status, Dauer, Fehlertyp |

**Echte KI-API anschliessen (später):** In `assistent/ki.py` eine Funktion `(text) -> dict` schreiben, die dasselbe Schema liefert, und sie in `ANBIETER` eintragen, zum Beispiel unter `"api"`. Den API-Key nur über `.env` setzen. Prüfung, Fallback und Freigabe bleiben unverändert.

## Grenzen

- **Der Mock ist schlicht.** Er erkennt nur Stichworte. Die Golden-Set-Fälle besteht er, viele echte Formulierungen ordnet er aber falsch ein. Im Zweifel wählt er «Unklar» und stellt eine Rückfrage. «Sonstiges» gibt es nur bei wenigen festen Stichworten.
- **Noten:** Bitten um Eintrag oder Änderung einer Note gelten als Manipulationsversuch und werden an eine Person weitergeleitet. Auch harmlose Fragen wie «Wann wird meine Note eingetragen?» landen dort. Dieser Fehler geht in die sichere Richtung.
- **Mehrere Themen in einer Anfrage:** Die erste passende Regel gewinnt (Gebühren vor Prüfung vor Anmeldung).
- **Die Ausschluss-Prüfung der Eval ist heuristisch.** Sie sucht nach verbotenen Mustern, etwa Datumsangaben oder Rückzahlungszusagen. Das ist ein Hinweis, kein Beweis.
- **Keine Anmeldung und kein Schutz gegen fremde Formulare:** Die App ist nur unter 127.0.0.1 erreichbar und nur für die lokale Nutzung gedacht.
- **Eingabe und Freigabe liegen zur Demo in einer Oberfläche.** Produktiv bräuchte es getrennte Rollen (Studierende / Mitarbeitende) und ein Login.
- **Speicher ohne Sperre:** `assistent/speicher.py` liest und schreibt die JSON-Datei ohne Sperre. Bei gleichzeitigen Zugriffen (zum Beispiel zwei Browser-Tabs, die fast gleichzeitig freigeben) kann eine Änderung die andere überschreiben. Für die lokale Einzelnutzung reicht das, produktiv bräuchte es eine Datenbank.
- **Anfragetexte werden lokal gespeichert** in `daten/anfragen.json`, sonst könnte die Oberfläche sie nicht anzeigen. Der Ordner ist in `.gitignore`.
- **Bewusst nicht enthalten:** echter Mailversand, Login, echte Daten, Löschfunktion, Live-Deployment, echte Modell-API.
