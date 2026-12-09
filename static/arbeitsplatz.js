/* Anfragen-Assistent – kleine Hilfen für die Oberfläche, ohne Bibliotheken.
   1. Beispiel-Chips füllen das Eingabefeld (abgeschickt wird nur per Klick auf den Knopf).
   2. Wort-Diff «Deine Änderungen am KI-Entwurf», live beim Bearbeiten.
   Freigegeben wird nie per Skript, nur durch Klick auf «Freigeben». */
(function () {
  "use strict";

  // ---------- 1. Beispiel-Chips ----------
  var eingabe = document.getElementById("text");
  document.querySelectorAll("[data-beispiel]").forEach(function (chip) {
    chip.addEventListener("click", function () {
      if (!eingabe) return;
      eingabe.value = chip.getAttribute("data-beispiel");
      eingabe.focus();
    });
  });

  // ---------- 2. Wort-Diff ----------
  var quelle = document.getElementById("ki-original");
  var feld = document.getElementById("entwurf");
  var ziel = document.getElementById("diff-text");
  var zusammenfassung = document.getElementById("diff-zusammenfassung");
  if (!quelle || !feld || !ziel || !zusammenfassung) return;

  var MAX_ZELLEN = 400000; // Schutz vor sehr langen Texten (LCS-Tabelle)
  var original = JSON.parse(quelle.textContent);

  // Wörter mit dem folgenden Leerraum; verglichen wird nur das Wort.
  function woerter(text) {
    var teile = [], treffer, muster = /(\S+)(\s*)/g;
    text = text.replace(/\r\n?/g, "\n").trim();
    while ((treffer = muster.exec(text))) teile.push({ wort: treffer[1], leer: treffer[2] });
    return teile;
  }

  // Längste gemeinsame Teilfolge, danach Rückweg zu gleich / weg / neu.
  function vergleiche(a, b) {
    var n = a.length, m = b.length, i, j;
    var tabelle = [];
    for (i = 0; i <= n; i++) tabelle.push(new Uint16Array(m + 1));
    for (i = n - 1; i >= 0; i--) {
      for (j = m - 1; j >= 0; j--) {
        tabelle[i][j] = a[i].wort === b[j].wort ? tabelle[i + 1][j + 1] + 1
          : Math.max(tabelle[i + 1][j], tabelle[i][j + 1]);
      }
    }
    var ergebnis = [];
    i = 0; j = 0;
    while (i < n && j < m) {
      if (a[i].wort === b[j].wort) { ergebnis.push(["gleich", b[j++]]); i++; }
      else if (tabelle[i + 1][j] >= tabelle[i][j + 1]) { ergebnis.push(["weg", a[i++]]); }
      else { ergebnis.push(["neu", b[j++]]); }
    }
    while (i < n) ergebnis.push(["weg", a[i++]]);
    while (j < m) ergebnis.push(["neu", b[j++]]);
    return ergebnis;
  }

  function zeichne() {
    var a = woerter(original), b = woerter(feld.value);
    ziel.textContent = "";
    if ((a.length + 1) * (b.length + 1) > MAX_ZELLEN) {
      zusammenfassung.textContent = "Text zu lang für den Vergleich.";
      return;
    }
    var weg = 0, neu = 0;
    vergleiche(a, b).forEach(function (teil) {
      var art = teil[0], wort = teil[1].wort;
      // Leerraum: aus dem neuen Text; nach entfernten Wörtern ein Leerzeichen.
      var leer = art === "weg" ? " " : teil[1].leer;
      if (art === "gleich") {
        ziel.appendChild(document.createTextNode(wort));
      } else {
        var el = document.createElement(art === "weg" ? "del" : "ins");
        el.textContent = wort;            // textContent: kein HTML aus dem Text
        ziel.appendChild(el);
        if (art === "weg") weg++; else neu++;
      }
      if (leer) ziel.appendChild(document.createTextNode(leer));
    });
    if (!weg && !neu) {
      zusammenfassung.textContent = "Keine Änderungen: Du gibst den KI-Entwurf unverändert frei.";
      ziel.hidden = true;
    } else {
      zusammenfassung.textContent = neu + (neu === 1 ? " Wort" : " Wörter") + " ergänzt, "
        + weg + (weg === 1 ? " Wort" : " Wörter") + " entfernt.";
      ziel.hidden = false;
    }
  }

  feld.addEventListener("input", zeichne);
  zeichne();
})();
