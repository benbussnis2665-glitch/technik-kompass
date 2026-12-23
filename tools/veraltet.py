#!/usr/bin/env python3
"""Findet veraltete Angaben: vergangene Termine unter „Bald“ und Preise älter als 30 Tage.

build.py nutzt die Regeln beim Bauen, der Pflegelauf die Liste als Arbeitsauftrag:
  python3 tools/veraltet.py          alle Termine, Preise der Top 10 (Startseite zuerst, dann älteste)
  python3 tools/veraltet.py --alle   dazu alle übrigen alten Preise
"""
import datetime, json, os, re, sys

MAX_AGE = 30  # Tage
PAST = "Termin vorbei, Ergebnis offen"
HOME = ("handys", "in-ear", "over-ear", "laptops", "tablets", "watches", "tvs", "consoles")
MON = "januar februar märz april mai juni juli august september oktober november dezember".split()

def _date(s):
    try: return datetime.date.fromisoformat(s or "")
    except (TypeError, ValueError): return None

def price_date(p):
    """Jüngstes Preisdatum aus ph und den Datumsangaben in pn (TT.MM.JJJJ)."""
    ds = [_date(x[0]) for x in (p.get("ph") or []) if x and isinstance(x[0], str)]
    ds += [_date(f"{y}-{int(m):02d}-{int(d):02d}") for d, m, y in re.findall(r"\b(\d{1,2})\.(\d{1,2})\.(20\d\d)\b", p.get("pn") or "")]
    ds = [d for d in ds if d]
    return max(ds) if ds else None

def price_is_old(p, today):
    d = price_date(p)
    return bool(d and (today - d).days > MAX_AGE)

MARKET = re.compile(r"Marktplatz|Marketplace|Verkäufer|\beBay\b|Kaufland|\bAmazon\b", re.I)

def shop_rule(p):
    """Verstoß gegen die Preisregeln (CLAUDE.md) in der Hauptquelle: „Marktplatz“, „OTTO ohne geprüften Verkäufer“ oder None.
    Geprüft wird nur der erste Teil von pn, weitere Angebote dahinter sind Zusatzinfo."""
    pn = p.get("pn") or ""
    head = re.split(r" · |; ", pn)[0]
    if MARKET.search(head) or "eBay-Händler" in pn: return "Marktplatz"
    if re.search(r"\bOTTO\b", head) and "Verkauf durch OTTO" not in pn: return "OTTO ohne geprüften Verkäufer"
    return None

def is_gone(p):
    """Nicht lieferbar: kein Preis oder nicht mehr regulär im Handel. Dafür gibt es keinen aktuellen Preis mehr."""
    return p.get("mp") is None or (p.get("pn") or "").startswith("Nicht mehr regulär im Handel")

def _month_end(y, m):
    return datetime.date(y + m // 12, m % 12 + 1, 1) - datetime.timedelta(1)

def news_end(n, today=None):
    """Letzter Tag des angekündigten Termins oder None, wenn er sich nicht bestimmen lässt.
    Reihenfolge: Feld bis (JJJJ-MM-TT), bei „bald“ das Datum d, sonst der Text w (z. B. „Januar 2027“)."""
    if n.get("bis"): return _date(n["bis"])
    if n.get("d"): return _date(n["d"]) if n.get("st") == "bald" else None  # sonst ist d das Datum der Meldung
    w = (n.get("w") or "").lower()
    years = [int(y) for y in re.findall(r"20\d\d", w)]
    ms = [i + 1 for i, m in enumerate(MON) if m in w]
    if ms:
        m = max(ms)
        if years: y = max(years)
        else:  # ohne Jahr: der Monat, der am nächsten an heute liegt
            t = today or datetime.date.today()
            y = min((t.year - 1, t.year, t.year + 1), key=lambda y: abs((datetime.date(y, m, 15) - t).days))
        return _month_end(y, m)
    if "dezemberhälfte" in w:
        t = today or datetime.date.today()
        return datetime.date(max(years) if years else t.year, 12, 15 if "erste" in w else 31)
    if years:
        y = max(years)
        if re.search(r"(erstes halbjahr|h1)", w): return _month_end(y, 6)
        if "anfang" in w.split("/")[-1]: return _month_end(y, 3)
        if "frühjahr" in w.split("/")[-1]: return _month_end(y, 5)
        return _month_end(y, 12)
    return None

def news_is_past(n, today):
    if n.get("st") not in ("bald", "geruecht"): return False
    d = news_end(n, today)
    return bool(d and d < today)

def news_end_iso(n):
    d = news_end(n) if n.get("st") in ("bald", "geruecht") else None
    return d.isoformat() if d else None

def report(data, scores, today, short=False, every=False):
    news = data.get("news", [])
    past = [n for n in news if news_is_past(n, today)]
    blind = [n for n in news if n.get("st") == "bald" and not news_end(n, today)]
    rows, n10, rest, shops = [], 0, 0, {}
    for g in data["groups"]:
        it = scores[g["id"]]["items"]
        for r, i in enumerate(sorted(range(len(it)), key=lambda i: -it[i]["tot"]), 1):
            p = g["products"][i]
            if is_gone(p): continue
            if v := shop_rule(p): shops.setdefault(v, []).append(f"{p['n']} ({g['id']} Platz {r})")
            if not price_date(p): shops.setdefault("ohne Datum", []).append(f"{p['n']} ({g['id']} Platz {r})")
            if not price_is_old(p, today): continue
            if r <= 10: n10 += 1
            else: rest += 1
            if r <= 10 or every: rows.append((not (r == 1 and g["id"] in HOME), r > 10, price_date(p), g["id"], r, p))
    print(f"Veraltet: {len(past)} Termine vorbei, {len(blind)} „Bald“-Meldungen ohne auswertbaren Termin, "
          f"{n10} Preise in den Top 10 und {rest} weitere älter als {MAX_AGE} Tage")
    for k, L in sorted(shops.items()): print(f"PREISREGEL verletzt, {k}: {len(L)} Preise: " + ", ".join(L))
    if short: return
    for n in past: print(f"  TERMIN  {n['id']}: {n['t']} ({n.get('d') or n.get('w')})")
    for n in blind: print(f"  FELD „bis“ FEHLT  {n['id']}: {n['t']} ({n.get('w')})")
    for later, _, d, gid, r, p in sorted(rows, key=lambda x: x[:5]):
        print(f"  PREIS  {d}  {gid} Platz {r}: {p['n']} {p['mp']} €" + ("" if later else "  [Startseite]"))

if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    load = lambda f: json.load(open(os.path.join(root, "src", f), encoding="utf-8"))
    report(load("data.json"), load("scores.json"), datetime.date.today(), every="--alle" in sys.argv)
