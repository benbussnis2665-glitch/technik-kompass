"""Fazit ganz oben auf jeder Geräteseite, bei jedem Bau neu aus den Daten berechnet.

Zwei Sätze, „Gut für“, „Nicht gut für“, drei Stärken, zwei Schwächen und die beste günstigere Alternative.
Die Einsatzzwecke stehen je Unterpunkt in src/fazit.json. Geschätzte Unterpunkte zählen hier nie mit. Verglichen wird
mit allen Geräten der Liste und mit denen, die ähnlich viel kosten (30 % günstiger bis 43 % teurer, mindestens 6 Geräte).
"""
import math, re
import datenlage, empfehlung, veraltet

def _num(v): return f"{v:.1f}".replace(".", ",")

def und(L): return L[0] if len(L) == 1 else ", ".join(L[:-1]) + " und " + L[-1]

def _share(v, vals):
    """Anteil der Vergleichsgeräte, die schlechter sind (gleich gute zählen halb)."""
    n = len(vals) - 1
    return 0.5 if n < 1 else (sum(x < v for x in vals) + (sum(x == v for x in vals) - 1) / 2) / n

def prepare(g, zwecke):
    """Vergleichswerte der Liste einmal berechnen."""
    P = [p for p in g["products"] if not p["_dl"]["none"]]
    cats = g["_calc"]["cats"]; w = g["profiles"][0]["w"]; sw = sum(w) or 1
    pts = {}
    for ci, c in enumerate(cats):
        ssw = sum(s[1] for s in c["subs"]) or 1
        for si, s in enumerate(c["subs"]):
            vals = {p["_i"]: p["_calc"][ci]["s"][si]["v"] for p in P if not p["_calc"][ci]["s"][si].get("e") and p["_calc"][ci]["s"][si]["v"] is not None}
            if len(vals) >= 4 and len(set(vals.values())) > 1 and s[1] > 0: pts[ci, si] = {"n": s[0], "vals": vals, "w": w[ci] / sw * s[1] / ssw}
    use = {}
    for k, t in zwecke.items():
        ci, si = empfehlung._find(g, k)
        if si is None: si = max(range(len(cats[ci]["subs"])), key=lambda i: cats[ci]["subs"][i][1])
        if (ci, si) in pts: use[ci, si] = t
    g["_fz"] = {"P": P, "pts": pts, "use": use, "cats": [c["n"] for c in cats]}

def _peers(g, p):
    mp = p.get("mp")
    L = [q for q in g["_fz"]["P"] if q is p or (mp and q.get("mp") and 0.7 * mp <= q["mp"] <= mp / 0.7 and not veraltet.is_gone(q))]
    return L if len(L) >= 6 else None

def _fact(p, at, name):
    s = p["_calc"][at[0]]["s"][at[1]]
    if s["k"] == "m" and s.get("m") is not None and s.get("u") and not str(s["u"]).startswith("Punkt"):
        u = str(s["u"]); return re.sub(r"\s+", " ", f"{name}: {empfehlung._de(s['m'])}{'' if u[0] == '-' else ' '}{u}")
    return f"{name}: {_num(s['v'])} von 10"

def build(g, p, eur, euro):
    """dict mit s (Sätze), gut, nicht, plus, minus, alt oder None ohne Wertung."""
    if p["_dl"]["none"]: return None
    F = g["_fz"]; i = p["_i"]; peers = _peers(g, p); pid = {q["_i"] for q in peers} if peers else set()
    mp = p.get("mp") if not veraltet.is_gone(p) else None
    prices = sorted(q["mp"] for q in F["P"] if q.get("mp") and not veraltet.is_gone(q))
    pq = _share(mp, prices) if mp and mp in prices and len(prices) > 3 else None  # Anteil der günstigeren Geräte
    R = []
    for at, x in F["pts"].items():
        if i not in x["vals"]: continue
        v = x["vals"][i]; q = _share(v, list(x["vals"].values()))
        pv = [x["vals"][k] for k in x["vals"] if k in pid]
        R.append({"at": at, "n": x["n"], "v": v, "q": q, "qp": _share(v, pv) if len(pv) >= 6 else q, "w": math.sqrt(x["w"])})
    if not R: return None

    def take(L, n, per):
        out, c = [], {}
        for r in L:
            if len(out) == n: break
            if c.get(r["at"][0], 0) >= per: continue
            c[r["at"][0]] = c.get(r["at"][0], 0) + 1; out.append(r)
        return out
    U = [r for r in R if r["at"] in F["use"]]
    good = lambda r: (0.5 * r["q"] + 0.5 * r["qp"]) * (0.6 + r["w"])
    gl = next((L for lo, a, b in ((8, .6, .75), (7, .5, .65), (6.5, .4, .55)) if (L := [r for r in U if r["v"] >= lo and (r["q"] >= a or r["qp"] >= b)])), [])
    gl = take(sorted(gl, key=lambda r: -good(r)), 3, 1 if len({r["at"][0] for r in gl}) >= 3 else 2)
    bl = [r for r in U if r not in gl and r["q"] < .5 and (r["v"] < 6.5 or r["q"] <= .25 and r["v"] < 8.6)]
    bl = take(sorted(bl, key=lambda r: (r["q"] - .5) * r["w"] + (r["v"] - 8) * .02), 2, 1)
    gut = [F["use"][r["at"]] for r in gl]; nicht = [F["use"][r["at"]] for r in bl]
    upd = (p.get("fx") or {}).get("upd") if g["id"] == "handys" else None
    if upd and upd >= 6 and len(gut) < 3: gut.append("viele Jahre mit Updates")
    if upd and upd <= 3 and len(nicht) < 2: nicht.append("viele Jahre mit Updates")
    if pq is not None and pq <= .25 and len(gut) < 3: gut.append("ein kleines Budget")
    if pq is not None and pq >= .75 and len(nicht) < 2: nicht.append("ein kleines Budget")
    if len(gut) < 2:
        r = max((r for r in U if r not in gl + bl and r["v"] >= 7), key=lambda r: (r["qp"], r["v"]), default=None)
        if r: gut.append(F["use"][r["at"]]); gl.append(r)
    if not gut: gut = ["ein kleines Budget"] if pq is not None and pq < .5 else [F["use"][max(U, key=lambda r: r["v"])["at"]]] if U else []
    if not nicht and U:
        r = min((r for r in U if r not in gl), key=lambda r: (r["q"], r["v"]), default=None)
        if r: nicht = [F["use"][r["at"]]]

    no = {F["use"].get(r["at"]) for r in R} & set(nicht); ja = {F["use"].get(r["at"]) for r in R} & set(gut)
    pl = take(sorted((r for r in R if (r["q"] >= .5 or r["v"] >= 8) and F["use"].get(r["at"]) not in no), key=lambda r: -(r["q"] - .3) * r["w"]), 3, 1)
    if len(pl) < 3: pl += [r for r in sorted(R, key=lambda r: -r["v"]) if r not in pl and F["use"].get(r["at"]) not in no][:3 - len(pl)]
    mi = take(sorted((r for r in R if r not in pl and r["q"] < .42 and F["use"].get(r["at"]) not in ja), key=lambda r: (r["q"] - .7) * r["w"]), 2, 1)
    def besser(q): return f"besser als {min(99, round(q * 100))} % der Liste" if q >= .5 else ""
    def schwach(q): return f"schwächer als {min(99, round((1 - q) * 100))} % der Liste" if q < .5 else ""
    plus = [(_fact(p, r["at"], r["n"]), besser(r["q"])) for r in pl]
    minus = [(_fact(p, r["at"], r["n"]), schwach(r["q"])) for r in mi]
    if len(minus) < 2 and pq is not None and pq >= .5: minus.append((f"Preis: ca. {eur(mp)}", f"teurer als {min(99, round(pq * 100))} % der Liste"))
    if len(minus) < 2:
        r = min((r for r in R if r not in pl and r not in mi and F["use"].get(r["at"]) not in ja), key=lambda r: r["v"], default=None)
        if r: minus.append((_fact(p, r["at"], r["n"]), "niedrigster Unterpunkt"))

    firm = [q for q in g["_firm"] if not veraltet.is_gone(q)]
    ch = [q for q in firm if q is not p and mp and q.get("mp") and q["mp"] <= mp * .9]
    alt = max(ch, key=lambda q: (q["_x"], -q["mp"]), default=None)

    # Satz 1: Einordnung in der Liste, stärkste und schwächste Kategorien
    pos = sum(q["_x"] > p["_x"] for q in F["P"]) / len(F["P"])
    # „am stärksten bei Akku“ und „nicht gut für lange Tage ohne Steckdose“ dürfen nie zusammen stehen, umgekehrt genauso
    bad, fine = {F["cats"][r["at"][0]] for r in bl}, {F["cats"][r["at"][0]] for r in gl}
    ca = [(sum(r["q"] * r["w"] ** 2 for r in R if r["at"][0] == ci) / sum(r["w"] ** 2 for r in R if r["at"][0] == ci), c)
          for ci, c in enumerate(F["cats"]) if any(r["at"][0] == ci for r in R)]
    ca.sort(reverse=True)
    top = p["_rank"] and p["_rank"] <= max(3, round(len(g["_firm"]) * .05))
    wo = "ist eines der besten Geräte der Liste" if top else "steht im oberen Drittel der Liste" if pos < 1 / 3 else "steht im Mittelfeld der Liste" if pos < 2 / 3 else "steht im unteren Drittel der Liste"
    if p["_prov"]: wo = wo.replace("steht", "steht vorläufig").replace("ist eines", "ist vorläufig eines")
    st = [c for q, c in ca if q >= .5 and c not in bad][:2]
    sw_ = next((c for q, c in reversed(ca) if q < .6 and c not in fine and c not in st), None) if len(ca) > 2 else None
    s1 = f"{p['_full']} {wo}" + (f", am stärksten bei {und(st)}" if st and pos < 2 / 3 or st and not sw_ else "") + (f", am schwächsten bei {sw_}" if sw_ else "") + "."
    # Satz 2: Lohnt sich der Preis?
    pf = [q for q in (peers or []) if not q["_prov"]]
    bp = max((q for q in pf if q is not p and q["mp"] <= mp * 1.02), key=lambda q: q["_x"], default=None) if mp else None
    rp = 1 + sum(q["_x"] > p["_x"] for q in pf)
    if veraltet.is_gone(p):
        b = max((q for q in firm if q is not p and p.get("mp") and q.get("mp") and q["mp"] <= p["mp"] * 1.1), key=lambda q: q["_x"], default=None) or (max((q for q in firm if q is not p), key=lambda q: q["_x"], default=None))
        s2 = ("Wir haben es nur bei Amazon gefunden" if (p.get("pn") or "").startswith("Nur bei Amazon") else "Es ist nicht mehr regulär im Handel") + (f", eine gute lieferbare Wahl ist {b['_full']}." if b else ".")
    elif alt and alt["_x"] >= p["_x"] - 1 and not p["_prov"]:
        s2 = f"{alt['_full']} hat {'mehr' if (d := _d(alt, p)) > 0 else 'gleich viele' if d == 0 else 'fast gleich viele'} Punkte und kostet ca. {eur(euro(mp) - euro(alt['mp']))} weniger."
    elif pf and not p["_prov"] and rp <= max(1, round(len(pf) * .15)):
        s2 = f"Für ca. {eur(mp)} bekommst du " + ("nichts Besseres" if rp == 1 else "kaum etwas Besseres") + f": Platz {rp} von {len(pf)} in dieser Preisklasse."
    elif bp and bp["_x"] - p["_x"] >= 3:
        s2 = f"Fürs gleiche Geld oder weniger schneidet {bp['_full']} besser ab."
    elif alt and pq is not None and pq >= .5: s2 = f"Mit {alt['_full']} sparst du ca. {eur(euro(mp) - euro(alt['mp']))}, verlierst aber {_pts(p, alt)}." if _d(p, alt) > 0 else f"{alt['_full']} ist günstiger und hat genauso viele Punkte."
    elif pq is not None: s2 = f"Mit ca. {eur(mp)} ist es das günstigste Gerät der Liste." if mp == prices[0] else f"Mit ca. {eur(mp)} ist es günstiger als {min(99, round((1 - pq) * 100))} % der Liste." if pq < .5 else f"Der Preis von ca. {eur(mp)} ist für die gebotene Leistung angemessen."
    elif mp: s2 = f"Es kostet ca. {eur(mp)}."
    else: s2 = "Für dieses Gerät fehlt noch ein Preis."
    return {"s": [s1, s2], "gut": gut, "nicht": nicht, "plus": plus, "minus": minus[:2], "alt": alt, "tests": tests_line(g, p)}

def _d(a, b): return math.floor(a["_x"] + .5) - math.floor(b["_x"] + .5)
def _pts(a, b): d = _d(a, b); return f"{d} {'Punkt' if d == 1 else 'Punkte'}"

def tests_line(g, p):
    """Ein Satz, wenn fremde Tests das Gerät deutlich anders sehen als unsere Rangliste."""
    dev = datenlage.deviation(p["_x"], g["_cats"], p["_ca"], p["_dl"], p)
    if dev: return dev["head"] + ". " + dev["why"]
    avg = lambda q: (lambda t: sum(v for _, v in t) / len(t) if len(t) >= 3 else None)(datenlage.tests(q))
    a = avg(p)
    if a is None or not p["_rank"] or p["_rank"] <= max(5, len(g["_firm"]) * .05): return ""
    rest = [x for q in g["_firm"] if (x := avg(q)) is not None]
    if len(rest) < 8 or _share(a, rest) < .85: return ""
    b = max(g["_firm"], key=lambda q: q["_x"]); w = g["profiles"][0]["w"]
    lost = sorted(range(len(g["_cats"])), key=lambda c: -(b["_ca"][c] - p["_ca"][c]) * w[c])[:2]
    lost = [c for c in lost if b["_ca"][c] - p["_ca"][c] > .15]
    if not lost: return ""
    return (f"Viele Tests sehen es weiter vorn (Schnitt umgerechnet {round(a)} von 100). In unserer Rangliste fehlen Punkte vor allem bei "
            + und([f"{g['_cats'][c]} ({_num(p['_ca'][c])}, Platz 1 hat {_num(b['_ca'][c])})" for c in lost]) + ".")

def vs(g, a, b, eur, euro):
    """„Kurz gesagt“ eines Vergleichs: [Nimm A, wenn …, Nimm B, wenn …, Aufpreis]. Nur aus belegten Unterpunkten."""
    F = g["_fz"]; D = []
    for at, t in F["use"].items():
        x = F["pts"][at]["vals"]
        if a["_i"] in x and b["_i"] in x: D.append((x[a["_i"]] - x[b["_i"]], math.sqrt(F["pts"][at]["w"]), at, t))
    def best(sign):
        out, seen = [], set()
        for d, w, at, t in sorted(D, key=lambda r: -sign * r[0] * r[1]):
            if sign * d < .3 or at[0] in seen: continue
            seen.add(at[0]); out.append(t)
            if len(out) == 3: break
        return out
    up = {q["_i"]: (q.get("fx") or {}).get("upd") if g["id"] == "handys" else None for q in (a, b)}
    A, B = best(1), best(-1)
    ua, ub = up[a["_i"]], up[b["_i"]]
    if ua and ub and ua - ub >= 2 and len(A) < 3: A.append("viele Jahre mit Updates")
    if ua and ub and ub - ua >= 2 and len(B) < 3: B.append("viele Jahre mit Updates")
    pa, pb = ((q.get("mp") if not veraltet.is_gone(q) else None) for q in (a, b))
    d = euro(pa) - euro(pb) if pa and pb else 0
    big = pa and pb and abs(d) >= max(5, .03 * min(pa, pb))
    out = []
    for p, L, cheap in ((a, A, big and d < 0), (b, B, big and d > 0)):
        teil = ([f"es dir um {und(L)} geht"] if L else []) + ([f"du ca. {eur(abs(d))} sparen willst"] if cheap else [])
        out.append((p, ", oder wenn ".join(teil)))
    if big:
        hi, lo, L = (a, b, A) if d > 0 else (b, a, B)
        dx = _d(hi, lo)
        if L and hi["_x"] >= lo["_x"] - 3: ex = f"Der Aufpreis von ca. {eur(abs(d))} für {hi['_full']} lohnt sich, wenn es dir vor allem um {und(L[:2])} geht."
        elif L: ex = f"Der Aufpreis von ca. {eur(abs(d))} für {hi['_full']} lohnt sich nur, wenn es dir genau um {und(L[:2])} geht: Insgesamt hat {lo['_full']} {_pts(lo, hi)} mehr."
        else: ex = f"Der Aufpreis von ca. {eur(abs(d))} für {hi['_full']} lohnt sich nicht: In keinem belegten Punkt ist es klar besser."
    elif pa and pb: ex = "Der Preis ist fast gleich, er entscheidet hier nicht."
    else: ex = ""
    return out, ex
