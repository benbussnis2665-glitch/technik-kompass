#!/usr/bin/env python3
"""Prüft die fertig gebaute Seite in dist/. Läuft am Ende von tools/build.py, also auch beim Pflegelauf und vor jeder Veröffentlichung.

Aufruf einzeln (nach dem Bauen): python3 tools/pruefen.py

Abbruch (Seite wird nicht veröffentlicht):
  1. toter interner Link oder fehlendes Sprungziel
  2. Suche, Rangliste und Geräteseite zeigen verschiedene Punkte oder Plätze
  3. Datenblatt und Rechenweg widersprechen sich
  4. fester Platz ohne ausreichende Belege, oder „Testsieger“ ohne verlinkten Test
Nur Meldung, der Build behebt es selbst:
  - Empfehlung nicht lieferbar: das nächste passende Gerät rückt nach (tools/empfehlung.py)
  - Preis älter als 30 Tage: wird auf der Seite als veraltet markiert
"""
import html, json, os, re, sys
from urllib.parse import unquote

def text_of(h): return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", h, flags=re.S))))

def numbers(s):
    """Alle Zahlen eines deutschen Textes als float: „3.600 nits, 0,8 l“ ergibt {3600, 0.8}."""
    return {float(x.replace(".", "").replace(",", ".")) for x in re.findall(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?", str(s))}

def check_links(pages, dist):
    err, ids = [], {}
    def target(u):
        p = os.path.join(dist, u.strip("/"))
        return os.path.join(p, "index.html") if u.endswith("/") or os.path.isdir(p) else p
    for path, h in pages.items(): ids[path] = set(re.findall(r'\bid="([^"]+)"', h))
    exist = {}
    for path, h in pages.items():
        for m in re.findall(r'(?:href|src|data-sprite)="(/[^"/][^"]*|/|#[^"]+)"', h):
            for u in html.unescape(m).split(" "):
                u, _, frag = u.partition("#"); u = unquote(u.split("?")[0])
                t = path if not u else target(u)
                if t not in exist: exist[t] = os.path.isfile(t)
                if not exist[t]: err.append(f"toter Link {u} auf {os.path.relpath(path, dist)}")
                elif frag and "/app/" not in "/" + os.path.relpath(t, dist) and t in ids and unquote(frag) not in ids[t] and frag != "inhalt":
                    err.append(f"Sprungziel #{frag} fehlt in {os.path.relpath(t, dist)} (Link auf {os.path.relpath(path, dist)})")
    return err

def check_points(B, pages, dist):
    err = []
    S = {x["u"]: x for x in json.load(open(os.path.join(dist, "assets/search.json"), encoding="utf-8"))}
    for g in B.GROUPS:
        lst = pages[os.path.join(dist, g["_url"].strip("/"), "index.html")]
        rows = {m[0]: m[1] for m in re.findall(r'<li class="rr"[^>]*><a href="([^"]+)">(.*?)</li>', lst, re.S)}
        for p in g["products"]:
            want = None if p["_dl"]["none"] else B.pkt(p["_x"])
            h = pages[os.path.join(dist, p["_url"].strip("/"), "index.html")]
            ring = re.search(r'<div class="ring [^>]*><div><b class="num">(\d+)</b>', h)
            row = re.search(r'<span class="sc[^"]*"[^>]*>([^<]*)</span>', rows.get(p["_url"], ""))
            got = {"Suche": S.get(p["_url"], {}).get("s", "fehlt"), "Geräteseite": int(ring[1]) if ring else None,
                   "Rangliste": int(row[1]) if row and row[1].isdigit() else None if row else "fehlt"}
            for k, v in got.items():
                if v != want: err.append(f"{p['_full']}: {k} zeigt {v}, richtig ist {want}")
            if S.get(p["_url"], {}).get("r") != p["_rank"]: err.append(f"{p['_full']}: Platz in der Suche weicht ab")
            rk = re.search(r'<span class="rk[^"]*">([^<]*)</span>', rows.get(p["_url"], ""))
            if p["_rank"] and (not rk or rk[1] != str(p["_rank"])): err.append(f"{p['_full']}: Platz in der Rangliste weicht ab")
    return err

def check_sheet(B):
    """Messwerte des Rechenwegs müssen im Datenblatt stehen, wenn sie von dort kommen oder dieselbe Größe beschreiben."""
    err = []
    for g in B.GROUPS:
        for p in g["products"]:
            sp = p.get("sp") or {}
            for cat, r in zip(g["_calc"]["cats"], p["_calc"]):
                for (n, w), s in zip(cat["subs"], r["s"]):
                    if s["k"] != "m" or s.get("e") or not w: continue
                    q = (s.get("q") or [""])[0]
                    k = q[12:] if q.startswith("Datenblatt: ") else "Helligkeit" if g["id"] == "handys" and s["l"] == "Spitzenhelligkeit" else None
                    if not k or sp.get(k) in (None, "", "–"): continue
                    N = numbers(sp[k]) | {int(a) * int(b) / 1e6 for a, b in re.findall(r"(\d{3,4}) × (\d{3,4})", sp[k])}  # Auflösung auch in Mio. Bildpunkten
                    if N and not any(abs(x - s["m"]) <= max(.006 * abs(s["m"]), .051) for x in N):
                        err.append(f"{p['_full']}, {n}: Rechenweg {s['m']} {s['u']}, Datenblatt {k}: {sp[k]}")
    return err

def check_proof(B, pages, dist):
    err = []
    for g in B.GROUPS:
        for p in g["products"]:
            d = p["_dl"]
            if p["_rank"] and (d["s"] + d["u"] > B.datenlage.MAX_EST + 1e-6 or d["provcat"]): err.append(f"{p['_full']}: Platz {p['_rank']} ohne ausreichende Belege")
            h = pages[os.path.join(dist, p["_url"].strip("/"), "index.html")]
            own = re.sub(r'<p class="src twin">.*?</p>', "", h.split('id="wertung"')[0])
            if "Testsieger" in text_of(own.split("<main")[1]): err.append(f"{p['_full']}: „Testsieger“ ohne verlinkten Test")
        for o in g["_emp"]:
            if o["p"]["_prov"] or B.is_gone(o["p"]): err.append(f"{g['id']}: Empfehlung {o['p']['_full']} ist nicht lieferbar oder nur vorläufig bewertet")
    return err

def check_form(pages, dist):
    """Jede Seite: genau eine H1, eigener Titel, kein leerer Tabellenkopf, einheitliche Begriffe."""
    err, titles = [], {}
    for path, h in pages.items():
        r = os.path.relpath(path, dist)
        t = re.search(r"<title>([^<]*)", h)[1]
        if t in titles: err.append(f"gleicher Titel „{html.unescape(t)}“: {titles[t]} und {r}")
        titles[t] = r
        if len(re.findall(r"<h1[ >]", h)) != 1: err.append(f"nicht genau eine H1: {r}")
        if re.search(r"<th[^>]*>\s*</th>", h): err.append(f"leerer Tabellenkopf: {r}")
        x = re.search(r"Vorläufige Wertung|feste Wertung|Teilnote|Coming Soon", text_of(h))
        if x: err.append(f"alter Begriff „{x[0]}“ (tools/begriffe.py): {r}")
    return err

def run(B, dist):
    pages = {}
    for d, _, fs in os.walk(dist):
        if os.path.relpath(d, dist).split(os.sep)[0] == "app": continue
        for f in fs:
            if f.endswith(".html"): pages[os.path.join(d, f)] = open(os.path.join(d, f), encoding="utf-8").read()
    res = [("tote interne Links", check_links(pages, dist)), ("verschiedene Punkte in Suche, Rangliste und Geräteseite", check_points(B, pages, dist)),
           ("Widerspruch zwischen Datenblatt und Rechenweg", check_sheet(B)), ("fester Platz oder „Testsieger“ ohne Beleg", check_proof(B, pages, dist)),
           ("doppelter Titel, fehlende H1, leerer Tabellenkopf oder alter Begriff", check_form(pages, dist))]
    print(f"Prüfung über {len(pages)} Seiten:")
    for n, L in res:
        L = list(dict.fromkeys(L))
        print(f"  {'FEHLER' if L else 'ok'}: {n}: {len(L)}")
        for x in L[:12]: print("     -", x)
    n = sum(len(L) for _, L in res)
    print(f"  {n} Fehler")
    return n

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build
    sys.exit(1 if run(build, build.DIST) else 0)
