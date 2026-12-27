"""„Am besten für …“: berechnet jede Empfehlung aus src/empfehlungen.json bei jedem Bau neu.

Ergebnis ist immer das beste lieferbare Gerät mit fester Wertung nach dem festgelegten Kriterium. Geschätzte Werte zählen
für das Kriterium nicht. Wird ein Gerät unlieferbar, rückt von selbst das nächste nach. Preise stehen nie im Text,
sie kommen auf der Seite aus dem Preisfeld. Eine bewusste Abweichung (geraet) ist nur mit Begründung (grund) erlaubt.
"""
import re, statistics
import veraltet
from datenlage import und

def _num(v): return f"{v:.1f}".replace(".", ",")
def _de(v):
    s = f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def median(g):
    """Mittlerer Punktwert der Liste: Median der festen Wertungen, ohne feste der aller Geräte mit Punkten."""
    v = [p["_x"] for p in g["products"] if not p["_prov"]] or [p["_x"] for p in g["products"] if not p["_dl"]["none"]]
    return statistics.median(v) if v else 0

def _find(g, name):
    """Kriterium „Kategorie“ oder „Kategorie/Unterpunkt“ (beide Namen dürfen selbst / enthalten): (Kategorie, Unterpunkt oder None)."""
    cats = g["_calc"]["cats"]
    for ci, c in enumerate(cats):
        if c["n"] == name: return ci, None
    for ci, c in enumerate(cats):
        if name.startswith(c["n"] + "/"):
            for si, s in enumerate(c["subs"]):
                if s[0] == name[len(c["n"]) + 1:]: return ci, si
    raise SystemExit(f"src/empfehlungen.json, {g['id']}: Kriterium {name!r} gibt es nicht")

def _val(p, at):
    """Teilnote für das Kriterium, None wenn sie geschätzt ist."""
    ci, si = at
    if si is None: return None if all(s.get("e") for s in p["_calc"][ci]["s"]) else p["_ca"][ci]
    s = p["_calc"][ci]["s"][si]
    return None if s.get("e") else s["v"]

def _field(p, k):
    if k.startswith("sp."): return str((p.get("sp") or {}).get(k[3:], ""))
    if k.startswith("fx."): return str((p.get("fx") or {}).get(k[3:], ""))
    return str(p.get(k, ""))

def _meas(ps, at):
    """Gemeinsamer Messwert des Unterpunkts: (Richtung, Einheit), wenn alle Geräte dieselbe Größe mit Einheit haben, sonst None."""
    ci, si = at
    if si is None: return None
    L = [p["_calc"][ci]["s"][si] for p in ps]
    if any(s["k"] != "m" or not s["u"] for s in L) or len({(s["l"], s["u"]) for s in L}) != 1: return None
    a, b = min(L, key=lambda s: s["m"]), max(L, key=lambda s: s["m"])
    return (1 if b["v"] >= a["v"] else -1), L[0]["u"]

def pick(g, r, pl):
    """(Gerät, Begründung) für eine Empfehlung oder None. pl: Preis-Leistungs-Werte in Gerätereihenfolge."""
    if r.get("geraet"):
        if not r.get("grund"): raise SystemExit(f"src/empfehlungen.json, {g['id']}: {r['geraet']!r} braucht einen Grund")
        p = next((p for p in g["products"] if r["geraet"] in (p["n"], p["_full"])), None)
        if p and not veraltet.is_gone(p): return p, "Bewusst gewählt: " + r["grund"]
    A = [p for p in g["products"] if not p["_dl"]["none"]]  # alle, die zur Beschreibung passen
    for k, rx in (r.get("wo") or {}).items(): A = [p for p in A if re.search(rx, _field(p, k))]
    for k, rx in (r.get("nicht") or {}).items(): A = [p for p in A if not re.search(rx, _field(p, k))]
    for k, lo in (r.get("ab") or {}).items():
        at = _find(g, k); A = [p for p in A if (_val(p, at) or 0) >= lo]
    if r.get("bis"): A = [p for p in A if p.get("mp") and p["mp"] <= r["bis"]]
    C = [p for p in A if not p["_prov"] and not veraltet.is_gone(p)]  # davon lieferbar und mit fester Wertung
    wo = " ".join(filter(None, [f'unter allen {r["unter"]}' if r.get("unter") else "", f'bis {_de(r["bis"])} €' if r.get("bis") else ""])) or "der Liste"
    k = r["nach"][0]
    if k in ("pl", "preis"): C = [p for p in C if p["_x"] >= g["_med"]]
    if k not in ("gesamt", "pl", "preis"):
        at = [_find(g, n) for n in r["nach"]]
        C = [p for p in C if all(_val(p, a) is not None for a in at)]
    if not C: return None
    # Schneidet ein vorläufiges oder nicht lieferbares Gerät besser ab, sagt der Text, worauf sich „beste“ bezieht
    def lim(p, key): return ", lieferbar und mit fester Wertung" if any(key(q) is not None and key(q) > key(p) for q in A) else ""
    if k == "gesamt": p = max(C, key=lambda p: p["_x"]); return p, f"Höchste Wertung {wo}{lim(p, lambda q: q['_x'])}."
    if k == "pl": return max(C, key=lambda p: pl[p["_i"]]), f"Beste Preis-Leistung {wo}, gerechnet ab mittlerer Wertung."
    if k == "preis": return min(C, key=lambda p: (p["mp"], -p["_x"])), f"Günstigstes Gerät {wo} mit mindestens mittlerer Wertung."
    names = [(g["_calc"]["cats"][ci]["subs"][si][0] if si is not None else g["_calc"]["cats"][ci]["n"]) for ci, si in at]
    if len(at) == 1 and (m := _meas(C, at[0])):
        raw = lambda p: p["_calc"][at[0][0]]["s"][at[0][1]]["m"]
        p = max(C, key=lambda p: (m[0] * raw(p), p["_x"]))
        val = lambda q: (lambda s: m[0] * s["m"] if s["k"] == "m" else None)(q["_calc"][at[0][0]]["s"][at[0][1]])
        return p, f"{names[0]}: {_de(raw(p))}{'' if m[1][0] == '-' else ' '}{m[1]}, bester Wert {wo}{lim(p, val)}."
    avg = lambda q: None if any(_val(q, a) is None for a in at) else round(sum(_val(q, a) for a in at) / len(at), 4)
    p = max(C, key=lambda p: (avg(p), p["_x"]))
    vals = [_num(_val(p, a)) for a in at]
    if len(at) == 1: return p, f"{names[0]}: {vals[0]} von 10, bester Wert {wo}{lim(p, avg)}."
    return p, und([f"{n} {v}" for n, v in zip(names, vals)]) + f" von 10, zusammen der beste Wert {wo}{lim(p, avg)}."

def build(g, rules, pl):
    """Empfehlungen einer Liste: [{fuer, p, text, abw}]. Gewinnt ein Gerät mehrfach, stehen die Punkte zusammen."""
    out = []
    for r in rules:
        if not (x := pick(g, r, pl)): continue
        same = next((o for o in out if o["p"] is x[0]), None)
        if same: same["fuer"].append(r["fuer"]); same["text"].append(x[1])
        else: out.append({"fuer": [r["fuer"]], "p": x[0], "text": [x[1]], "abw": bool(r.get("geraet"))})
    return out
