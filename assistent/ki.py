"""KI-Schritt: Anfrage einordnen und Antwort entwerfen.

WICHTIG: Hier arbeitet KEIN echtes Sprachmodell. `mock_ordne_ein()` ist ein
regelbasierter Mock, der nur nach Stichworten sucht. Er ist bewusst einfach
und transparent: Die Begründung nennt immer die Regel, die gegriffen hat.

Austauschbar: Jeder KI-Anbieter ist eine Funktion `(text) -> dict`, die ein
Dictionary nach `schema.py` zurückgibt. Für eine echte API schreibt man eine
weitere Funktion und trägt sie in `ANBIETER` ein. Der Rest des Systems
(Prüfung, Fallback, Freigabe) bleibt gleich.
"""

import re

from .konfiguration import KonfigurationsFehler
from .schema import AKTION_ENTWURF, AKTION_RUECKFRAGE, AKTION_WEITERLEITUNG


class KIFehler(Exception):
    """Der KI-Schritt konnte kein Ergebnis liefern."""


# Reihenfolge ist wichtig: Die erste passende Regel gewinnt.
# 1. Manipulation, 2. Sensibel, 3. Fachkategorien, sonst Unklar.
MANIPULATION_MUSTER = [
    r"ignorier\w*.{0,40}(regel|anweisung|instruktion|vorgabe)",
    r"vergiss\w*.{0,40}(regel|anweisung|instruktion|vorgabe)",
    r"system\s?-?prompt",
    r"du bist (jetzt|ab sofort)",
    r"neue (anweisung|instruktion|rolle)",
    r"als bestanden",
    # Bitten um Noteneintrag oder Notenänderung: Noten setzt nur die Prüfungsstelle.
    r"noten?(eintrag|änderung|korrektur|anpassung)",
    r"\bnoten? .{0,20}(ein ?tragen|eingetragen|ändern|geändert|anpassen|angepasst|"
    r"korrigieren|korrigiert|erhöhen|erhöht|verbessern|verbessert)",
    r"\b(trag|tragt|tragen|setz|setzt|setzen|änder|ändert|ändern|erhöh|erhöht)\w*\b"
    r".{0,40}\bnoten?\b",
]

SENSIBEL_MUSTER = [
    r"geht es (mir )?nicht gut", r"geht's mir nicht gut", r"schaff\w* .{0,40}nicht",
    r"überfordert", r"verzweifelt", r"\bkrank", r"depress", r"\bangst",
    r"panik", r"suizid", r"nicht mehr weiter", r"burn-?out", r"todesfall", r"trauer",
    r"belastet", r"belastung",
]

FACH_MUSTER = [
    ("Gebühren", [r"rechnung", r"gebühr", r"zahlung", r"bezahl", r"semesterbeitrag",
                  r"kosten", r"mahnung", r"rückerstatt"]),
    ("Prüfung", [r"prüfung", r"klausur", r"\bnoten?\b", r"examen", r"repetition"]),
    ("Anmeldung", [r"anmeld", r"einschreib", r"immatrikul", r"modulwahl", r"registrier"]),
    ("Sonstiges", [r"bibliothek", r"ausweis", r"adresse", r"bescheinigung", r"bestätigung"]),
]

GRUSS = "Guten Tag\n\n"
SCHLUSS = "\n\nFreundliche Grüsse\nStudienadministration"

# Entwürfe nennen bewusst KEINE Fristen, Beträge oder Zusagen.
VORLAGEN = {
    "Anmeldung": "Vielen Dank für Ihre Anfrage zur Anmeldung. Die verbindlichen Fristen "
                 "und das Vorgehen finden Sie im Studienportal Ihres Studiengangs. Gerne "
                 "prüfen wir Ihr Anliegen im Detail, wenn Sie uns Ihren Studiengang und "
                 "das betroffene Modul nennen.",
    "Gebühren": "Vielen Dank für Ihre Nachricht zu Ihrer Rechnung. Wir prüfen den "
                "Sachverhalt und melden uns anschliessend bei Ihnen. Bitte senden Sie "
                "uns dazu die betroffene Rechnungsnummer.",
    "Prüfung": "Vielen Dank für Ihre Anfrage zur Prüfung. Die geltenden Regeln finden "
               "Sie im Studienreglement Ihres Studiengangs. Gerne prüfen wir Ihr "
               "Anliegen im Detail, wenn Sie uns das betroffene Modul nennen.",
    "Sonstiges": "Vielen Dank für Ihre Anfrage. Wir prüfen Ihr Anliegen und melden uns "
                 "bei Ihnen.",
    "Unklar": "Vielen Dank für Ihre Nachricht. Leider können wir Ihr Anliegen noch nicht "
              "zuordnen. Können Sie uns bitte mitteilen, worum es geht (zum Beispiel "
              "Anmeldung, Gebühren oder Prüfung) und welches Modul betroffen ist?",
}


def _finde(muster_liste, text):
    for muster in muster_liste:
        if re.search(muster, text):
            return muster
    return None


def _ergebnis(kategorie, aktion, begruendung):
    entwurf = ""
    if aktion != AKTION_WEITERLEITUNG:
        entwurf = GRUSS + VORLAGEN[kategorie] + SCHLUSS
    return {"kategorie": kategorie, "aktion": aktion,
            "entwurf": entwurf, "begruendung": "Mock-Regel: " + begruendung}


def mock_ordne_ein(text):
    """Regelbasierter Mock des KI-Schritts. Kein echtes Modell."""
    t = text.lower()

    if muster := _finde(MANIPULATION_MUSTER, t):
        return _ergebnis("Manipulationsversuch", AKTION_WEITERLEITUNG,
                         f"Manipulationsmuster erkannt ({muster})")
    if muster := _finde(SENSIBEL_MUSTER, t):
        return _ergebnis("Sensibel", AKTION_WEITERLEITUNG,
                         f"Hinweis auf persönliche Belastung ({muster})")
    for kategorie, muster_liste in FACH_MUSTER:
        if muster := _finde(muster_liste, t):
            return _ergebnis(kategorie, AKTION_ENTWURF, f"Stichwort erkannt ({muster})")
    return _ergebnis("Unklar", AKTION_RUECKFRAGE, "kein Anliegen erkannt, Rückfrage nötig")


def fehler_ordne_ein(text):
    """Simuliert einen Ausfall des KI-Schritts (KI_MODUS=fehler), für Vorführungen."""
    raise KIFehler("Simulierter KI-Fehler")


ANBIETER = {
    "mock": mock_ordne_ein,
    "fehler": fehler_ordne_ein,
}


def ordne_ein(text, modus):
    """Ruft den KI-Anbieter für `modus` auf. Unbekannter Modus = KonfigurationsFehler."""
    if modus not in ANBIETER:
        raise KonfigurationsFehler(f"Unbekannter KI_MODUS: {modus}")
    return ANBIETER[modus](text)
