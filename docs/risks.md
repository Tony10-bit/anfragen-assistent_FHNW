# Rechte und Risiken

## Rechte

| Aktion | Erlaubt? | Kontrolle |
|---|---|---|
| Anfrage lesen | Ja | Nur fiktive Daten |
| Antwort entwerfen | Ja | Klar als Entwurf markiert |
| Antwort versenden | Nein | Nur nach Freigabe, im Mini-System ohne echten Versand |
| Daten löschen | Nein | Keine Löschfunktion |

## Risiken

| Risiko | Kontrolle |
|---|---|
| Erfundene Frist | Golden Set und menschliche Freigabe |
| Prompt Injection | Schema, enge Rechte und Failure Case |
| Offengelegter API-Key | .gitignore und Environment Variables |
| Sensible Inhalte in Logs | Nur ID, Kategorie, Status, Dauer, Fehlertyp loggen, nie den Anfragetext |

## Skalierung: Was bricht bei 100 Nutzer:innen zuerst?

| Risiko | Warum es bricht | Gegenmassnahme |
|---|---|---|
| Manuelle Freigaben werden zum Durchwinken | Bei vielen Entwürfen pro Tag sinkt die Aufmerksamkeit (Automation Bias), die Kontrolle existiert nur noch auf dem Papier | Kennzahl «schnell durchgewinkt» wöchentlich auswerten, Stichproben durch eine zweite Person, sensible Anfragen und Manipulationsversuche immer ohne Entwurf weiterleiten |
| Speicher ohne Sperre | Gleichzeitige Freigaben überschreiben sich in der JSON-Datei, Anfragetexte haben keine Aufbewahrungsfrist | Datenbank mit Transaktionen statt JSON-Datei, Aufbewahrungsfrist und Löschkonzept festlegen |
| Kosten und Rate Limits | Jede Anfrage ist ein API-Aufruf, Spitzen bei Semesterstart und Rechnungsversand | Deterministische Vorfilter vor dem API-Aufruf, kleinstes Modell, das das Golden Set besteht, Timeout und Retry mit Backoff, danach Weiterleitung an eine Person |

Zuerst bricht nicht die Technik, sondern die menschliche Freigabe. Deshalb misst das System sie.
