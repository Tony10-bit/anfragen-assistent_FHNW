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
