# Architektur

## Ablauf des Anfragen-Assistenten

| Schritt | Aufgabe | Ausführung |
|---|---|---|
| Eingabe | Anfrage erfassen und prüfen | Deterministisch |
| KI-Schritt | Anfrage einordnen, Antwort entwerfen | KI (darf simuliert sein) |
| Prüfung | Kategorie und Struktur validieren | Deterministisch |
| Fallback | Bei unklarem Resultat oder Fehler an eine Person weiterleiten | Deterministisch |
| Freigabe | Entwurf prüfen, ändern oder verwerfen | Mensch |
| Speicherung | Status und Ergebnis speichern | Deterministisch |

## Fehlertypen im Fallback

Jede Anfrage, die in den Fallback läuft, wird ohne Entwurf an eine Person weitergeleitet. Der Fehlertyp zeigt den Grund:

| Fehlertyp | Grund |
|---|---|
| `ki_fehler` | Der KI-Schritt ist fehlgeschlagen (zum Beispiel `KI_MODUS=fehler`). |
| `schema_ungueltig` | Die Ausgabe des KI-Schritts entspricht nicht dem Schema. |
| `konfiguration` | Der KI_MODUS ist unbekannt, der KI-Schritt wurde nicht ausgeführt. Die App bricht in diesem Fall schon beim Start ab. |

## Muster

**Workflow mit KI-Schritt, kein Agent.**

Der Ablauf ist fest vorgegeben und immer gleich, die KI übernimmt nur einen klar abgegrenzten Schritt (Einordnen und Entwerfen), dessen Ergebnis anschliessend deterministisch geprüft wird. Ein Agent, der selbst über Schritte und Werkzeuge entscheidet, würde hier keinen Mehrwert bringen, aber Kontrolle, Nachvollziehbarkeit und Testbarkeit verschlechtern.
