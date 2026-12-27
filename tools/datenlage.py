"""Datenlage je Gerät: Anteile Messwert / Testurteil / Einstufung ohne verlinkten Test / Schätzung, vorläufige Wertung, Abgleich mit Tests, Importpreis.

Ändert keine Punkte. Eingaben sind src/data.json, src/calc.json und src/scores.json, benutzt wird das Ergebnis
von build.py (Seiten) und app_shell.py (Berater), damit beide immer dasselbe zeigen.

Vorläufig ist eine Wertung, wenn „geschätzt“ und „ohne verlinkten Test“ zusammen mehr als MAX_EST Prozent ausmachen
oder eine Kategorie mit mindestens CAT_MIN Prozent Gewicht komplett geschätzt ist (von Ben am 26.12.2026 so festgelegt).
Ist alles geschätzt, gibt es gar keine Punktzahl (Feld none).
"""
import re
from urllib.parse import urlparse

MAX_EST, CAT_MIN = 25, 20
IMPORT_FACTOR = 1.25  # Einfuhrumsatzsteuer, Versand, Händler; wie IMPX in src/original.html
MAX_DEV = 15          # Punkte Abstand zum Schnitt der Tests, ab dem ein Hinweis erscheint

# Quellen, die nicht in den Vergleich mit Tests eingehen. Der Link bleibt stehen, der Grund steht daneben.
WEAK = {
    "mobiledokan.com": "Handy-Datenbank mit Preisen, kein nachvollziehbares Testverfahren",
    "batista70phone.com": "kleiner Blog, kein nachvollziehbares Testverfahren",
    "newedgetimes.com": "kleine Nachrichtenseite, kein nachvollziehbares Testverfahren",
    "fiio.com": "Seite des Herstellers",
    "guenstiger.de": "Preisportal, gibt fremde Testnoten nur wieder",
}

LAPTOPS = ("laptops", "creator", "gaming-laptops", "budget-laptops")
ALL = None  # alle Unterpunkte der Kategorie

def note_marks(gid, dq):
    """Schätzungen, die nur im Text der Notiz stehen, den Unterpunkten zuordnen: [(Kategorie, [Unterpunkte] oder ALL)].
    "*" als Kategorie: alle Kategorien. Neue Schätzungen besser gleich am Unterpunkt markieren (Feld e)."""
    n, basis, m = dq.get("note") or "", dq.get("basis") or "", []
    has = lambda rx: re.search(rx, n)
    if gid in LAPTOPS:
        if has(r"Akku-?[Pp]unkte (aus .*?)?geschätzt|Akku (weiter )?aus Apples Angabe.*?geschätzt"): m.append(("Akku", ALL))
        if has(r"CPU/GPU-Punkte weiter aus Chip-Schätzung"): m.append(("Leistung", ["CPU Single-Core", "CPU Multi-Core", "Grafik/GPU"]))
        if has(r"Chip-Werte .*?vom Schwestermodell"): m.append(("Leistung", ALL))
        if has(r"Grafik und Creator-Apps vom Schwestermodell"): m.append(("Leistung", ["Grafik/GPU", "Creator-Apps"]))
    elif gid == "handys":
        if has(r"CPU Single-Core vom gleichen Chip"): m.append(("Chip", ["CPU Single-Core"]))
        if has(r"Kamera nach Tests geschätzt"): m.append(("Kamera", ALL))
    elif gid in ("in-ear", "over-ear"):
        if has(r"Gesamtlaufzeit mit (ANC|Case).*?geschätzt"): m.append(("Akku", ["Gesamt mit Case"]))
        if has(r"Akkupunkte sind geschätzt"): m.append(("Akku", ALL))
        if has(r"Mikrofon geschätzt"): m.append(("Mikrofon", ALL))
        if has(r"Transparenzmodus ohne Testmessung geschätzt"): m.append(("ANC", ["Transparenzmodus"]))
        if has(r"alle Punkte vorläufig"): m.append(("*", ALL))
    elif gid == "studio-hp":
        if has(r"Gewicht nicht belegt"): m.append(("Komfort", ["Gewicht"]))
    elif gid == "tablets":
        if has(r"Laden geschätzt"): m.append(("Akku", ["Laden"]))
    elif gid == "ereader":
        if has(r"Helligkeit .*?übertragen"): m.append(("Display", ["Kontrast & Helligkeit"]))
        if has(r"Display-Punkte .*?geschätzt|Display, Akku und Bedienung vorläufig"): m.append(("Display", ALL))
        if has(r"Akku geschätzt|Laufzeit .*?geschätzt"): m.append(("Akku", ALL))
        if has(r"Display, Akku und Bedienung vorläufig"): m.append(("Lesen & Komfort", ALL))
    elif gid == "watches":
        if has(r"GPS-Laufzeit [^;.]*geschätzt|GPS-Laufzeit und Schlafwertung|GPS-Laufzeit vom Hersteller widersprüchlich"): m.append(("Akku", ["Laufzeit mit GPS"]))
        if has(r"Schlafwertung .*?geschätzt"): m.append(("Gesundheit", ["Schlaf"]))
        if has(r"Displaypunkte geschätzt|Helligkeit und GPS-Laufzeit .*?geschätzt"): m.append(("Display & Tragen", ["Display"]))
        if has(r"Genauigkeit nach Preisklasse geschätzt|Werte für GPS und Puls geschätzt"): m.append(("Sport & GPS", ["GPS-Genauigkeit", "Pulsmessung"]))
        if has(r"Teilnoten .*?geschätzt"):  # Laufzeiten und Gewicht sind dort belegt
            m += [("Sport & GPS", ALL), ("Gesundheit", ALL), ("Smarte Funktionen", ALL), ("Display & Tragen", ["Display", "Robustheit"])]
    elif gid == "hk-atmos":
        if has(r"^Punkte .*?geschätzt"): m.append(("*", ALL))
    if "Klang geschätzt" in basis: m.append(("Klang", ALL))
    return m

def has_test(p):
    """Ist beim Gerät mindestens ein fremder Test verlinkt? Quellen aus WEAK sind keiner. Nur dann heißen Einstufungen „Tests“."""
    de = p.get("de") or {}
    return bool(de.get("n") is not None or de.get("sw") or de.get("m") or any(x[2] and domain(x[2]) not in WEAK for x in p.get("ext") or []))

def _round100(vals):
    """Ganze Prozente, die zusammen 100 ergeben."""
    out = [int(v) for v in vals]
    for i in sorted(range(len(vals)), key=lambda i: out[i] - vals[i])[:100 - sum(out)]: out[i] += 1
    return out

def rate(g, calc, i):
    """Anteile, geschätzte Kategorien und Vorläufig-Regel für Gerät i. Ergänzt fehlende Schätz-Markierungen im Rechenweg (nur im Speicher)."""
    p, items = g["products"][i], calc["items"][i]["c"]
    dq = p.get("dq") or {}
    marks = note_marks(g["id"], dq)
    sw = sum(calc["w"]) or 1
    M = T = S = 0.0
    linked = has_test(p)
    full, provcat = [], []
    for ci, (cat, r) in enumerate(zip(calc["cats"], items)):
        ws = sum(w for _, w in cat["subs"]) or 1
        cw, est = calc["w"][ci] / sw * 100, 0.0
        for (n, w), s in zip(cat["subs"], r["s"]):
            if not s.get("e") and s["k"] not in "ma" and any(c in ("*", cat["n"]) and (subs is ALL or n in subs) for c, subs in marks):
                s["e"], s["txt"] = 1, "Grund steht unter dem Rechenweg bei „Grundlage“"
            x = cw * w / ws
            if s.get("e"): S += x; est += w / ws
            elif s["k"] in "ma": M += x
            else: T += x
        if est > .999:
            full.append(cat["n"])
            if cw >= CAT_MIN - 1e-6: provcat.append(cat["n"])
    text = "geschätzt" in (dq.get("basis") or "")
    U = 0.0 if linked else T  # Einstufung ohne verlinkten Test
    T -= U
    return {"m": M, "t": T, "s": S, "u": U, "pct": _round100([M, T, S, U]), "linked": linked, "full": full, "provcat": provcat,
            "unk": bool(text and S < 1e-6),  # Notiz nennt Schätzungen, aber nicht welche
            "none": M + T + U < 1e-6,  # alles geschätzt: keine Punktzahl
            "prov": S + U > MAX_EST + 1e-6 or bool(provcat)}

def und(L): return L[0] if len(L) == 1 else ", ".join(L[:-1]) + " und " + L[-1]

def why_prov(d):
    """Begründung für „Vorläufige Wertung“ in einem Satz."""
    if d["none"]: return NONE_T
    a = [f'{und(d["provcat"])} {"sind" if len(d["provcat"]) > 1 or " & " in d["provcat"][0] else "ist"} komplett geschätzt'] if d["provcat"] else []
    if d["s"] + d["u"] > MAX_EST + 1e-6:
        what = "geschätzt" if d["u"] < 1e-6 else "Einstufungen ohne verlinkten Test" if d["s"] < 1e-6 else "geschätzt oder ohne verlinkten Test"
        a.append(f'{d["pct"][2] + d["pct"][3]} % der Wertung sind {what}')
    return ", ".join(a) + ", Messwerte oder Testurteile dafür fehlen noch."

NONE_T = "Noch keine Wertung, es fehlen Tests."
MESS, OHNE = "Messwerte & Datenblatt", "ohne verlinkten Test"
def shares_text(d, sep=" · "):
    if d["unk"]: return "Schätzanteil nicht genau erfasst"
    m, t, s, u = d["pct"]
    parts = [f"{m} % {MESS}"] if m else []
    if t: parts.append(f"{t} % Tests")
    if u: parts.append(f"{u} % {OHNE}")
    if s: parts.append(f"{s} % geschätzt")
    elif d["s"] > 0: parts.append("unter 1 % geschätzt")
    return sep.join(parts)

def basis_text(d):
    """Satz für die Geräteseite. „Messwerte“ allein steht nur da, wenn wirklich alles gemessen ist."""
    if d["unk"]: return f"Messwerte und {'Testurteile' if d['linked'] else 'Einstufungen ohne verlinkten Test'}, dazu Schätzungen. Welche Unterpunkte geschätzt sind, ist noch nicht genau erfasst"
    m, t, s = d["m"] > 0, d["t"] > 0, d["s"] > 0
    a = (["Mess- und Datenblattwerte"] if m else []) + (["Testurteile"] if t else []) + (["Einstufungen ohne verlinkten Test"] if d["u"] > 0 else []) + (["Schätzungen"] if s else [])
    return a[0] if len(a) == 1 else ", ".join(a[:-1]) + " und " + a[-1]

# ---------- Abgleich mit Tests ----------
def to_points(s):
    """Testnote als Punkte von 100. Schulnote wie in noteOf: Note 1 = 100, Note 6 = 0. None, wenn keine Zahl lesbar ist."""
    s = str(s).replace(",", ".").replace("–", "-")
    if m := re.search(r"(\d+(?:\.\d+)?)\s*(?:/|von)\s*(500|100|10|5|6)\b", s): return float(m[1]) / float(m[2]) * 100
    if m := re.search(r"(\d+(?:\.\d+)?)\s*%", s): return float(m[1])
    if m := re.search(r"(\d+(?:\.\d+)?)\s*(?:Sterne|★)", s): return float(m[1]) / 5 * 100
    if (m := re.search(r"\b([1-5]\.\d+)\b", s)) and re.search("gut|befr|ausr|Note", s): return (6 - float(m[1])) * 20
    return None

def domain(u): return re.sub(r"^(www|m)\.", "", urlparse(u or "").netloc)

def weak_reason(p, x):
    """Grund, warum ein verlinkter Test nicht mitzählt, sonst leer."""
    if r := WEAK.get(domain(x[2])): return r
    # Schnitt aus nur einer Wertung: Ist das ein Test aus der Liste oben, würde er doppelt zählen
    if re.search(r"aus 1 Wertung", x[1]) and any(domain(y[2]) in WEAK for y in p.get("ext") or [] if y is not x):
        return "beruht nur auf dieser einen Quelle"
    return ""

def tests(p):
    """Verlinkte Tests mit lesbarer Note, ohne schwache Quellen: [(Name, Punkte)]."""
    out, de = [], p.get("de") or {}
    if de.get("n") is not None: out.append(("testberichte.de", (6 - de["n"]) * 20))
    if (de.get("sw") or {}).get("n") is not None: out.append((de["sw"].get("src", "Stiftung Warentest"), (6 - de["sw"]["n"]) * 20))
    for x in p.get("ext") or []:
        v = to_points(x[1])
        if v is not None and not weak_reason(p, x): out.append((x[0], v))
    return out

def deviation(x, cats, ca, d, p):
    """Hinweis, wenn die Wertung mehr als MAX_DEV Punkte vom Schnitt der Tests abweicht. None, wenn nicht."""
    ts = tests(p)
    if not ts:  # nur schwache Quellen: sagen, dass ein Vergleich fehlt
        ws = [(y[0], to_points(y[1]), weak_reason(p, y)) for y in p.get("ext") or [] if domain(y[2]) in WEAK and to_points(y[1]) is not None]
        if ws and abs(x - ws[0][1]) > MAX_DEV:
            return {"d": round(x - ws[0][1]), "head": f"Kein seriöser Test zum Vergleichen (verlinkt sind nur {round(ws[0][1])} von 100 Punkten)",
                    "why": f"Unsere Wertung liegt {round(abs(x - ws[0][1]))} Punkte {'höher' if x > ws[0][1] else 'niedriger'}. Die Quelle zählt nicht mit: {ws[0][2]}."
                           + (f' Unsere Wertung ist selbst zu {d["pct"][2]} % geschätzt, behandle sie mit Vorsicht.' if d["pct"][2] else "")}
        return None
    avg = sum(v for _, v in ts) / len(ts); diff = x - avg
    if abs(diff) <= MAX_DEV: return None
    n = "der verlinkte Test" if len(ts) == 1 else f"der Schnitt der {len(ts)} verlinkten Testnoten"
    head = f"{round(abs(diff))} Punkte {'niedriger' if diff < 0 else 'höher'} als {n} (umgerechnet {round(avg)} von 100)"
    if diff < 0:
        lo = sorted(range(len(cats)), key=lambda i: ca[i])[:2]
        why = ("Testnoten bewerten ein Gerät meist für sich, wir vergleichen es mit dem besten der Liste. Am meisten verliert es bei "
               + " und ".join(f"{cats[i]} ({ca[i]:.1f})".replace(".", ",") for i in lo) + ".")
    else:
        why = "Unsere Formel zählt vor allem technische Daten im Vergleich zur Liste, die Tests werten den Gesamteindruck strenger."
        if d["s"] > 0: why += f' Außerdem sind {d["pct"][2]} % unserer Wertung geschätzt.'
    if len(ts) == 1: why += " Es gibt nur eine Testnote, die Aussage ist deshalb unsicher."
    return {"d": round(diff), "head": head, "why": why}

# ---------- Preise ----------
def is_import(p): return (p.get("fx") or {}).get("eu") == 0

def import_price(p):
    """Geschätzter Endpreis für Import-Geräte: China-Preis plus Einfuhr und Versand, auf 10 € gerundet.
    In data.json steht weiter nur der China-Preis. Liefert die Felder, die Seite und Berater statt der Rohwerte nutzen.
    Größere Ausführungen behalten ihren Abstand zur kleinsten, damit deren Preis dem Hauptpreis entspricht."""
    if not is_import(p) or p.get("mp") is None: return None
    f = lambda v: round(v * IMPORT_FACTOR / 10) * 10
    cfg = p.get("cfg") or []
    base = min((c["p"] for c in cfg), default=p["mp"])
    out = {"mp": f(p["mp"]), "cn": p["mp"], "ph": [[d, f(v)] if v else [d, v] for d, v in p.get("ph") or []]}
    if cfg:
        out["cfg"] = [{**c, "p": f(p["mp"] + c["p"] - base)} for c in cfg]
        out["var"] = [c["l"] for c in cfg]
    return out

def storage_hint(p):
    """Größere Speicherversion billiger als eine kleinere (bei mindestens gleichem Arbeitsspeicher): (groß, klein) oder None."""
    best = None
    for a in p.get("cfg") or []:
        for b in p.get("cfg") or []:
            sa, sb = a.get("st") or a.get("ssd"), b.get("st") or b.get("ssd")
            if sa and sb and sb > sa and (b.get("ram") or 0) >= (a.get("ram") or 0) and b["p"] < a["p"]:
                if best is None or a["p"] - b["p"] > best[1]["p"] - best[0]["p"]: best = (b, a)
    return best

def over_uvp(p):
    """Prozent über der unverbindlichen Preisempfehlung, sonst 0. Unter 1 % gilt als gleich."""
    uv, mp = p.get("uvp"), p.get("mp")
    if not uv or not mp or mp <= uv * 1.01: return 0
    return round((mp / uv - 1) * 100)
