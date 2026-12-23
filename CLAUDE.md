# Hinweise für automatische Läufe

- Lies zuerst README.md (Aufbau und Datenfluss).
- Wertungslogik nie ändern: Punkte kommen ausschließlich aus `src/scores.json` (berechnet aus der Original-Seite).
- Nach jeder Änderung an `src/original.html`: erst `node tools/scores.js …`, dann `node tools/visuals.js` (rendert nur geänderte Handys neu; `--alle` nur nach Änderungen am 3D-Renderer), dann `python3 tools/build.py`. `assets/gen/` mit committen.
- Design liegt in `assets/style.css`, `assets/site.js` und den HTML-Vorlagen in `tools/build.py`. Läufe, die nur Daten pflegen, ändern diese Dateien nicht.
- Farben nur als Variablen in `assets/style.css` (hell in `:root`, dunkel im Block darunter, gleiche Werte wie `DARK` in `tools/app_shell.py`). Nie `#fff` als Fläche schreiben, sonst bricht der Dunkelmodus. Kontrast mindestens 4,5.
- Farbtabelle von Ben (23.12.2026): Karten weiß mit Rand, Buttons `--btn` mit weißer Schrift, Blau nur für Hauptbutton und Links, Grün für gute Noten, Gold für Platz 1. Links im Fließtext unterstrichen, Schrift mindestens 12 px, Fehlermeldungen in `--err` immer mit Text.
- Punkte nur aus `_x` (ungerundet) anzeigen, nie aus schon gerundeten Werten, sonst zeigen Seite und Berater verschiedene Zahlen.
- Ranglisten zeigen anfangs nur feste Wertungen und die Zahl der ausgeblendeten vorläufigen (Website und Berater). Bei CSS- oder JS-Änderung `CSS_V` in `tools/build.py` erhöhen.
- Vor dem Push prüfen: `python3 tools/build.py` läuft ohne Fehler und meldet mindestens 1.200 Seiten.
- Gleichstand: Liegt Platz 2 weniger als 1 Punkt hinter Platz 1 (ungerundet), heißt niemand „Testsieger“, sondern alle Betroffenen „Gleichauf an der Spitze“. Das macht der Build. Auch in Texten (News, `uses`, `tiktok.json`) so schreiben.
- Das Jahr in Titeln setzt der Build selbst, `pages.yml` baut dafür am 1. Januar neu. In eigenen Texten kein Jahr fest eintragen. Seitentitel kürzt `fit_title()` auf möglichst 65 Zeichen.
- Neuer Bereich oder neues Bereichsbild: `node tools/og.js` (Vorschaubilder in `assets/og/`). Neue Rangliste, deren Name nicht zu „Die besten …“ passt: in `BEST` (`tools/build.py`) eintragen.
- `src/calc.json` entsteht mit `tools/scores.js` und wird immer mitcommittet.
- Meldet der Build „app_shell.py: Stelle … gefunden“, hat sich `src/original.html` an dieser Stelle geändert: Suchtext in `tools/app_shell.py` anpassen, nicht die Prüfung entfernen.

## Veraltetes (jeder Pflegelauf, zuerst)

- `python3 tools/veraltet.py` zeigt vergangene Termine und Preise älter als 30 Tage (`--alle`: auch unter den Top 10).
- TERMIN: Ergebnis mit Quelle suchen und die Meldung auf `st:"neu"` mit neuem Text und Link setzen. Ohne Quelle nichts ändern, die Seite zeigt dann „Termin vorbei, Ergebnis offen“.
- FELD „bis“ FEHLT: „Bald“-Meldung ohne Datum bekommt `bis: "JJJJ-MM-TT"` (letzter Tag des angekündigten Zeitraums).
- PREIS: von oben nach unten neu recherchieren, nur mit Quelle und Datum in `pn` und `ph`. Nicht gefunden: Preis stehen lassen, die Seite markiert ihn als veraltet.

## Preise (Regeln von Ben, 22.12.2026)

- Hauptpreis = günstigstes Neuware-Angebot eines seriösen Händlers mit deutschem Shop, gesucht in mindestens 2 Preisvergleichen (abrufbar: billiger.de ohne `/search`, testberichte.de). Ist nur einer abrufbar, Händler- oder Herstellershop als zweite Quelle nehmen. Klappt das nicht, im Bericht an Ben nennen.
- Marktplatz-, Privat-, Miet- und Gebrauchtangebote zählen nicht (eBay, Amazon, Kaufland, „Marktplatz“/„Verkäufer: …“). testberichte.de zeigt bei OTTO den Verkäufer nicht: solche Angebote nicht verwenden.
- `pn` nennt Quelle, Händler, Datum und Variante. `cfg` enthält den Preis genau der Ausführung, `mp` den günstigsten davon.
- Änderung über 25 %: vor dem Veröffentlichen mit zweiter Quelle prüfen und Ben mit altem Preis, neuem Preis und beiden Quellen melden. Ohne zweite Quelle alten Preis stehen lassen.
- Größere Speicherversion günstiger als die kleinere: beide Preise prüfen, bevor sie eingetragen werden.
- Shopify-Shops (z. B. hifi.shop) zeigen je nach Land andere Preise: immer mit Cookie `localization=DE; cart_currency=EUR` abrufen.
- Nicht lieferbar oder ausverkauft ist kein Preis. Sperren nicht umgehen.
- Versandkosten des angezeigten Preises als Zahl in `vk` (z. B. `59.9`). Die Seite zeigt sie am Preis. Neuer Preis: `vk` mit ändern oder entfernen.
- Der Build meldet „PREISREGEL verletzt“ (Marktplatz, OTTO ohne geprüften Verkäufer, ohne Datum). Diese Preise zuerst ersetzen. Verkauft OTTO selbst, „Verkauf durch OTTO“ in `pn` schreiben.
- Import-Geräte (`fx.eu` = 0): in `mp`, `cfg` und `ph` nur den umgerechneten China-Preis eintragen, den Aufschlag rechnet die Anzeige dazu.

## Datenlage und Anzeige (Regeln von Ben, 22.12.2026)

- `tools/datenlage.py` berechnet beim Build je Gerät den Anteil aus Messwerten, Testurteilen und Schätzungen. Punkte bleiben unverändert.
- „Vorläufige Wertung“ ohne festen Platz: über 25 % geschätzt, eine Kategorie ab 20 % Gewicht komplett geschätzt oder 100 % „ohne verlinkten Test“. Einen Test nur verlinken, wenn die Seite genau dieses Modell und mindestens einen Test nennt (testberichte.de: „aus … Tests“, nicht nur Kundenmeinungen). Auch in Texten (News, `uses`, `tiktok.json`) solche Geräte nicht „Platz 1“ oder „an der Spitze“ nennen.
- Neue Schätzung immer am Unterpunkt mit `e` markieren (Gerätename und Grund), sonst stimmt der Anteil nicht. Kommt ein Messwert oder Test dazu, `e` entfernen.
- Kamera der Handys gilt als belegt mit DXOMARK-Wert oder „Kameranote Notebookcheck“ (Prozent aus dem Test genau dieses Modells, Link in `es`). Vorher `python3 tools/kamera.py "Gerätename" Note` aufrufen: über 1,5 Punkte Abweichung nicht eintragen, Kamera bleibt geschätzt, Grund in `dq.note`. Kameranoten von netzwelt, CHIP und LabFnac nicht nutzen, sie passen kaum zu DXOMARK (geprüft 23.12.2026).
- Gerät ohne verlinkten Test (kein `ext` mit URL, `WEAK` zählt nicht): Unterpunkte heißen „ohne verlinkten Test“ statt „Tests“. „Testsieger“ gibt es nur mit verlinktem Test, sonst „Platz 1“. Das macht der Build, eigene Texte genauso schreiben.
- Gruppen `cases` und `wireless`: alles ist geschätzt, neue Geräte dort in jedem Unterpunkt mit `e` markieren.
- Messwert nur für das Gerät eintragen, an dem er gemessen wurde. Vom Schwestermodell oder Chip übernommen: `e` mit Grund. Herstellerangaben (z. B. nits) nie als Messung ausgeben, `GOF`/`evSrc` in `src/original.html` nennt die Quelle je Gerät. Stammt ein Messwert aus einem anderen Test als die übrige Messreihe, an der Reihe `es: {"Gerätename": ["netzwelt-Messung", "https://…"]}` eintragen.
- Wir haben keine eigenen Labortests: nirgends „von uns getestet“ oder „aus echten Tests“ schreiben. Partner-Texte erscheinen nur, wenn `amazon_tag` gesetzt ist.
- Weicht eine Wertung mehr als 15 Punkte vom Schnitt der verlinkten Tests ab, zeigt die Geräteseite einen Hinweis. Schwache Testquellen stehen mit Grund in `WEAK` (`tools/datenlage.py`), sie zählen dabei nicht mit.
- Import-Geräte zeigen überall China-Preis × 1,25 als „Import, geschätzt“. „Über UVP“, der Speicher-Hinweis und das Alter für den Preis-Tipp entstehen ebenfalls beim Build.
- Nicht lieferbar (`mp` leer oder `pn` beginnt mit „Nicht mehr regulär im Handel“): Platz bleibt, aber kein „Testsieger“, kein Preis-Leistungs-Sieger und keine Berater-Empfehlung. Seite und /tiktok/ zeigen daneben das beste lieferbare Gerät. Der Text in `pn` muss genau so beginnen.
- „Preis-Leistung“ rechnet `pl_scores()` in `tools/build.py` wie `plScores()` im Berater. Nur gemeinsam ändern.
- Berater: Der Update-Wunsch (`fx.upd`) ist eine feste Grenze. Chromebooks haben `fx.os` = `chrome`, nie `win`.
- Der Berater empfiehlt ein vorläufig bewertetes Gerät nur, wenn im Budget kein passendes mit fester Wertung bleibt, und sagt es dann direkt an der Empfehlung (`WEB` in `tools/app_berater.py`). Antworten liegen nur in sessionStorage, so steht es im Datenschutz.
- `/app/` lädt am Anfang unter 300 KB: Gerätedaten kommen je Bereich (`tools/app_lazy.py`). Neuer Code im Berater, der Geräte aus anderen Bereichen braucht, muss über `needAll()` laufen. Vergleich mit allen Daten sofort: `/app/?voll`.
- Suche: `assets/suche.js` gilt für Seite und Berater. Neue Rangliste: dort in `KW` andere Wörter eintragen. Neue Kurznamen in `SYN`.
- Meldet der Build eine fehlende Stelle aus `tools/app_berater.py` oder `tools/app_lazy.py` (Berater und Listen in `/app/`), dort den Suchtext anpassen.

## Sparsam arbeiten (Caveman-Regeln, gelten für jeden Lauf)

- Erst suchen (`grep -n`, `jq`), dann nur die nötigen Zeilen lesen. `src/data.json`, `src/original.html` und `assets/gen/` nie komplett ausgeben.
- Gezielt ändern statt ganze Dateien neu schreiben. Nichts doppelt lesen.
- Lange Ausgaben filtern: Build und Skripte mit `2>&1 | tail -20` laufen lassen, nur Fehler und das Ende zeigen.
- Keine Subagenten für Kleinigkeiten. Größere Änderung: erst Plan in höchstens 5 Zeilen, dann bauen, dann einmal testen.
- Antworten, PR-Texte und Commit-Nachrichten knapp: was geändert, mit welcher Quelle, Build-Ergebnis. Keine Einleitung, keine Wiederholung.
- Nie kürzen: Quellen und Datum bei Preisen, Warnungen, Annahmen, Fehlermeldungen (exakt zitieren) und Rückfragen vor unumkehrbaren Schritten.
- Keine Ersparnis in Prozent behaupten, die nicht gemessen wurde.
