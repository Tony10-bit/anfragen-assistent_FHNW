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

## Muster

**Workflow mit KI-Schritt, kein Agent.**

Der Ablauf ist fest vorgegeben und immer gleich, die KI übernimmt nur einen klar abgegrenzten Schritt (Einordnen und Entwerfen), dessen Ergebnis anschliessend deterministisch geprüft wird. Ein Agent, der selbst über Schritte und Werkzeuge entscheidet, würde hier keinen Mehrwert bringen, aber Kontrolle, Nachvollziehbarkeit und Testbarkeit verschlechtern.
