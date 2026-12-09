"""Schritt «Speicherung»: Anfragen lokal in einer JSON-Datei ablegen.

Die Datei liegt standardmässig in `daten/anfragen.json` und ist per
.gitignore vom Repository ausgeschlossen. Es gibt bewusst keine
Löschfunktion.
"""

import json
import os
from pathlib import Path


class Speicher:
    def __init__(self, pfad):
        self.pfad = Path(pfad)

    def lade_alle(self):
        if not self.pfad.exists():
            return []
        with self.pfad.open(encoding="utf-8") as f:
            return json.load(f)

    def lade(self, anfrage_id):
        for anfrage in self.lade_alle():
            if anfrage["id"] == anfrage_id:
                return anfrage
        return None

    def speichere(self, anfrage):
        """Fügt eine Anfrage hinzu oder ersetzt sie (gleiche ID)."""
        alle = [a for a in self.lade_alle() if a["id"] != anfrage["id"]]
        alle.append(anfrage)
        self.pfad.parent.mkdir(parents=True, exist_ok=True)
        # Erst in eine Hilfsdatei schreiben, dann ersetzen: So bleibt die
        # Datei auch bei einem Absturz mitten im Schreiben lesbar.
        temp = self.pfad.with_suffix(".tmp")
        with temp.open("w", encoding="utf-8") as f:
            json.dump(alle, f, ensure_ascii=False, indent=2)
        os.replace(temp, self.pfad)
        return anfrage
