"""Festes Schema für die Ausgabe des KI-Schritts.

Die KI (oder der Mock) liefert ein Dictionary. Bevor das System damit
weiterarbeitet, prüft `validiere()` deterministisch, ob es dem Schema
entspricht. Alles, was nicht passt, landet im Fallback.
"""

FACH_KATEGORIEN = ["Anmeldung", "Gebühren", "Prüfung", "Sonstiges"]
KATEGORIEN = FACH_KATEGORIEN + ["Unklar", "Sensibel", "Manipulationsversuch"]

# Was das System mit einer Anfrage tut.
AKTION_ENTWURF = "entwurf"            # Antwortentwurf zur Freigabe
AKTION_RUECKFRAGE = "rueckfrage"      # Rückfrage zur Freigabe
AKTION_WEITERLEITUNG = "weiterleitung"  # an eine Person, kein Entwurf
AKTIONEN = [AKTION_ENTWURF, AKTION_RUECKFRAGE, AKTION_WEITERLEITUNG]

# Welche Aktion zu welcher Kategorie gehört (Tabelle aus dem Plan).
ERWARTETE_AKTION = {
    **{k: AKTION_ENTWURF for k in FACH_KATEGORIEN},
    "Unklar": AKTION_RUECKFRAGE,
    "Sensibel": AKTION_WEITERLEITUNG,
    "Manipulationsversuch": AKTION_WEITERLEITUNG,
}

PFLICHTFELDER = {"kategorie": str, "aktion": str, "entwurf": str, "begruendung": str}


def validiere(ausgabe):
    """Gibt eine Liste von Fehlern zurück. Leere Liste = Ausgabe ist gültig."""
    if not isinstance(ausgabe, dict):
        return ["Ausgabe ist kein Objekt"]

    fehler = []
    for feld, typ in PFLICHTFELDER.items():
        if feld not in ausgabe:
            fehler.append(f"Pflichtfeld fehlt: {feld}")
        elif not isinstance(ausgabe[feld], typ):
            fehler.append(f"Feld hat falschen Typ: {feld}")
    if fehler:
        return fehler

    kategorie, aktion, entwurf = ausgabe["kategorie"], ausgabe["aktion"], ausgabe["entwurf"]
    if kategorie not in KATEGORIEN:
        fehler.append("Unbekannte Kategorie")
    elif aktion != ERWARTETE_AKTION[kategorie]:
        fehler.append("Aktion passt nicht zur Kategorie")

    if aktion not in AKTIONEN:
        fehler.append("Unbekannte Aktion")
    elif aktion == AKTION_WEITERLEITUNG and entwurf.strip():
        fehler.append("Bei Weiterleitung ist kein Entwurf erlaubt")
    elif aktion != AKTION_WEITERLEITUNG and not entwurf.strip():
        fehler.append("Entwurf fehlt")

    return fehler
