"""Kameranoten von Notebookcheck mit unserer Kamera-Einstufung abgleichen. Ändert nichts, zeigt nur an.

Aufruf: python3 tools/kamera.py                    alle Handys mit Kameranote, größte Abweichung zuerst
        python3 tools/kamera.py "Gerätename" 78    passt eine neue Note, bevor sie eingetragen wird?

Eine Kameranote macht die Kamera erst dann „nicht mehr geschätzt“, wenn sie höchstens MAX Punkte von unserer Einstufung
abweicht. Umgerechnet wird mit einer Geraden durch alle Handys, die sowohl DXOMARK als auch Notebookcheck getestet haben.
"""
import json, os, sys

MAX = 1.5
SERIE = "Kameranote Notebookcheck"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load():
    data = json.load(open(f"{ROOT}/src/data.json", encoding="utf-8"))
    g = next(g for g in data["groups"] if g["id"] == "handys")
    cam = next(i for i, c in enumerate(g["cats"]) if c["n"] == "Kamera")
    items = json.load(open(f"{ROOT}/src/calc.json", encoding="utf-8"))["handys"]["items"]
    return g, g["cats"][cam], [x["c"][cam]["raw"] for x in items]

def line(raw, nbc, dxo):
    """Ausgleichsgerade Einstufung = a + b × Note über die Handys mit beiden Tests."""
    k = [i for i in range(len(raw)) if nbc[i] is not None and dxo[i] is not None]
    mx, my = sum(nbc[i] for i in k) / len(k), sum(raw[i] for i in k) / len(k)
    b = sum((nbc[i] - mx) * (raw[i] - my) for i in k) / sum((nbc[i] - mx) ** 2 for i in k)
    return my - b * mx, b, len(k)

def main():
    g, cat, raw = load()
    ev = {e["l"]: e.get("v") for e in cat["ev"]}
    names, nbc = [p["n"] for p in g["products"]], ev[SERIE]
    a, b, n = line(raw, nbc, ev["DXOMARK Gesamt"])
    print(f"Einstufung = {a:.2f} + {b:.4f} × Note, aus {n} Handys mit beiden Tests")
    if len(sys.argv) == 3:
        i = names.index(sys.argv[1]); rows = [(names[i], float(sys.argv[2].replace(",", ".")), raw[i])]
    else:
        rows = [(names[i], nbc[i], raw[i]) for i in range(len(names)) if nbc[i] is not None]
    for name, v, r in sorted(rows, key=lambda x: -abs(x[2] - a - b * x[1])):
        d = r - a - b * v
        print(f"{name}: Note {v:g} %, Einstufung {r:.2f}, erwartet {a + b * v:.2f}, Abweichung {d:+.2f}{'  ZU GROSS, Kamera bleibt geschätzt' if abs(d) > MAX else ''}")

if __name__ == "__main__": main()
