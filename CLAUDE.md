# Hinweise für automatische Läufe

- Lies zuerst README.md (Aufbau und Datenfluss).
- Wertungslogik nie ändern: Punkte kommen ausschließlich aus `src/scores.json` (berechnet aus der Original-Seite).
- Nach jeder Änderung an `src/original.html`: erst `node tools/scores.js …`, dann `node tools/visuals.js` (rendert nur geänderte Handys neu; `--alle` nur nach Änderungen am 3D-Renderer), dann `python3 tools/build.py`. `assets/gen/` mit committen.
- Design liegt in `assets/style.css`, `assets/site.js` und den HTML-Vorlagen in `tools/build.py`. Läufe, die nur Daten pflegen, ändern diese Dateien nicht.
- Vor dem Push prüfen: `python3 tools/build.py` läuft ohne Fehler und meldet mindestens 1.200 Seiten.
- Gleichstand: Liegt Platz 2 weniger als 1 Punkt hinter Platz 1 (ungerundet), heißt niemand „Testsieger“, sondern alle Betroffenen „Gleichauf an der Spitze“. Das macht der Build. Auch in Texten (News, `uses`, `tiktok.json`) so schreiben.
- `src/calc.json` entsteht mit `tools/scores.js` und wird immer mitcommittet.
- Meldet der Build „app_shell.py: Stelle … gefunden“, hat sich `src/original.html` an dieser Stelle geändert: Suchtext in `tools/app_shell.py` anpassen, nicht die Prüfung entfernen.

## Veraltetes (jeder Pflegelauf, zuerst)

- `python3 tools/veraltet.py` zeigt vergangene Termine und Preise älter als 30 Tage (`--alle`: auch unter den Top 10).
- TERMIN: Ergebnis mit Quelle suchen und die Meldung auf `st:"neu"` mit neuem Text und Link setzen. Ohne Quelle nichts ändern, die Seite zeigt dann „Termin vorbei, Ergebnis offen“.
- FELD „bis“ FEHLT: „Bald“-Meldung ohne Datum bekommt `bis: "JJJJ-MM-TT"` (letzter Tag des angekündigten Zeitraums).
- PREIS: von oben nach unten neu recherchieren, nur mit Quelle und Datum in `pn` und `ph`. Nicht gefunden: Preis stehen lassen, die Seite markiert ihn als veraltet.

## Sparsam arbeiten (Caveman-Regeln, gelten für jeden Lauf)

- Erst suchen (`grep -n`, `jq`), dann nur die nötigen Zeilen lesen. `src/data.json`, `src/original.html` und `assets/gen/` nie komplett ausgeben.
- Gezielt ändern statt ganze Dateien neu schreiben. Nichts doppelt lesen.
- Lange Ausgaben filtern: Build und Skripte mit `2>&1 | tail -20` laufen lassen, nur Fehler und das Ende zeigen.
- Keine Subagenten für Kleinigkeiten. Größere Änderung: erst Plan in höchstens 5 Zeilen, dann bauen, dann einmal testen.
- Antworten, PR-Texte und Commit-Nachrichten knapp: was geändert, mit welcher Quelle, Build-Ergebnis. Keine Einleitung, keine Wiederholung.
- Nie kürzen: Quellen und Datum bei Preisen, Warnungen, Annahmen, Fehlermeldungen (exakt zitieren) und Rückfragen vor unumkehrbaren Schritten.
- Keine Ersparnis in Prozent behaupten, die nicht gemessen wurde.
