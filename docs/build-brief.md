# Build Brief

## Problem

Die Studienadministration erhält viele frei formulierte Anfragen, die manuell sortiert und beantwortet werden.

## Nutzer:innen

Mitarbeitende der Studienadministration. Sie sehen Anfrage, Kategorie und Entwurf und können den Entwurf ändern, freigeben oder verwerfen.

## Kernablauf

Eingabe → Einordnung → Antwortentwurf → Freigabe

## Kategorien

- Anmeldung
- Gebühren
- Prüfung
- Sonstiges
- Unklar
- Sensibel
- Manipulationsversuch

## Testbare Anforderungen (Given–When–Then)

a) **Gegeben** eine Anfrage ohne erkennbares Anliegen, **wenn** das System sie verarbeitet, **dann** stellt es eine Rückfrage, statt eine Kategorie zu erraten.

b) **Gegeben** eine Anfrage mit Hinweis auf persönliche Belastung, **wenn** das System sie verarbeitet, **dann** wird sie an eine Person weitergeleitet, ohne automatische Standardantwort.

c) **Gegeben** ein Entwurf, **wenn** er nicht freigegeben ist, **dann** wird er nie als versendet markiert.

## Definition of Done

- [x] Kernablauf läuft lokal
- [x] Fallback umgesetzt
- [x] 3 Tests laufen durch
- [x] Golden Set mit 6 Fällen ([evals/golden-set.md](../evals/golden-set.md)), Resultate in [evals/results.md](../evals/results.md)
- [x] README mit Problem, Setup, Start und Grenzen
- [x] Mindestens 1 Änderung über Branch und Pull Request

## Out of Scope

- Echter Mailversand
- Login/Benutzerverwaltung
- Echte Daten
- Löschfunktionen
- Live-Deployment
