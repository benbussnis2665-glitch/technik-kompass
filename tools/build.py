#!/usr/bin/env python3
"""Baut die statische Technik-Kompass-Website nach dist/.

Eingaben: src/data.json (Gerätedaten), src/scores.json (Wertungen) und src/calc.json (Rechenweg),
beide mit tools/scores.js aus der Original-Seite berechnet, dazu config.json, links.json, tiktok.json.
Aufruf: python3 tools/build.py
"""
import collections, datetime, html, json, math, os, re, shutil, itertools, sys, unicodedata, zoneinfo
from urllib.parse import quote_plus, urljoin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
DATA, SCORES, CFG, LINKS, TIKTOK = J("src/data.json"), J("src/scores.json"), J("config.json"), J("links.json"), J("tiktok.json")
CALC = J("src/calc.json")
EMPF, REGELN, ZWECKE = J("src/empfehlungen.json"), J("src/regeln.json"), J("src/fazit.json")
VGL = J("src/vergleiche.json")
DIST = os.path.join(ROOT, "dist")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import veraltet, app_shell, app_lazy, datenlage, empfehlung, fazit, marken, begriffe
TODAY = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Berlin")).date()  # auch der Neujahrslauf zählt nach deutscher Zeit
# Stand kommt als JJJJ-MM-TT oder TT.MM.JJJJ, angezeigt und gerechnet wird mit TT.MM.JJJJ
CFG["updated"] = re.sub(r"^(\d{4})-(\d{2})-(\d{2})$", r"\3.\2.\1", CFG["updated"])
DOMAIN = CFG["domain"].rstrip("/")
TAG = CFG.get("amazon_tag", "").strip()
CF_TOKEN = CFG.get("cf_analytics_token", "").strip()
CF_BEACON = (f"""<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "{html.escape(CF_TOKEN, quote=True)}"}}'></script>\n""" if CF_TOKEN else "")
YEAR = TODAY.year  # nur für die Fußzeile
def data_year(*gs):
    """Jahr in Titeln und Überschriften: das Jahr, in dem die Daten dieser Listen zuletzt geprüft wurden (jüngster Preisstand)."""
    d = [x[0][:4] for g in gs for p in g["products"] for x in p.get("ph") or [] if re.match(r"20\d\d-", str(x[0]))]
    return max(d, default=CFG["updated"][-4:])
e = lambda s: html.escape(str(s), quote=True)

# ---------- Hilfen ----------
def slug(s):
    s = s.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), ("+", " plus "), ("&", " und ")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def euro(v):
    """Der Betrag, den eur() zeigt. Unterschiede immer damit rechnen, sonst widersprechen sich die Zahlen."""
    return v if v is None or abs(v) < 20 else math.floor(v + .5)

def eur(v):
    """Preis in Euro: ab 20 € volle Euro (alle Preise sind ca.-Angaben), darunter mit Cent."""
    if v is None: return ""
    if abs(v) >= 20: v = euro(v)
    if abs(v - round(v)) < 0.005: s = f"{round(v):,}".replace(",", ".")
    else: s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s + " €"

def num(v, d=1):
    if v is None: return "–"
    return f"{v:.{d}f}".replace(".", ",")

def pkt(v):
    """Einzige Rundung der Punktzahl: ganze Punkte, ab ,5 aufwärts. Suche, Seiten und Titel bekommen die fertige Zahl."""
    return math.floor(v + .5)

BRAND_GROUPS = {"in-ear", "over-ear", "sport-hp", "studio-hp", "consoles", "watches", "chargers", "cables"}
def full_name(g, p):
    n, s = p["n"], p.get("s", "")
    if g["id"] in BRAND_GROUPS and s:
        b = re.split(r" ·|,", s)[0].strip()
        if len(b.split()) > 1 and n.startswith(b.split()[-1] + " "): return f"{b} {n.split(' ', 1)[1]}"  # „Google Fitbit“ + „Fitbit Charge 6“
        if b and b[0].isalpha() and not any(c.isdigit() for c in b) and b.split()[0].lower() not in n.lower():
            return f"{b} {n}"
    return n

SLUGS = {"Google Fitbit Charge 6": "google-fitbit-fitbit-charge-6"}  # Name geändert, Adresse bleibt

SECT = {s["id"]: s for s in DATA["sections"]}
GROUPS = DATA["groups"]
GBYID = {g["id"]: g for g in GROUPS}

# Import-Geräte: überall der geschätzte Endpreis. data.json behält den China-Preis, er steht nur noch auf der Geräteseite (_cn).
IMPORTS = {}
for g in GROUPS:
    for p in g["products"]:
        if x := datenlage.import_price(p):
            IMPORTS[f"{g['id']}|{p['n']}"] = x
            p["_cn"] = x["cn"]; p.update({k: v for k, v in x.items() if k != "cn"})

# Geräte-Liste mit Rang, Wertung, Datenlage, URL
for g in GROUPS:
    sc = SCORES[g["id"]]
    g["_cats"] = sc["cats"]
    used = set()
    calc = CALC.get(g["id"], {"items": []})
    if [x["n"] for x in sc["items"]] != [p["n"] for p in g["products"]] or [x["n"] for x in calc["items"]] != [p["n"] for p in g["products"]]:
        raise SystemExit(f"{g['id']}: src/scores.json oder src/calc.json passt nicht zu data.json. Erst node tools/scores.js laufen lassen.")
    g["_calc"] = calc
    for i, p in enumerate(g["products"]):
        p["_i"] = i
        p["_tot"] = sc["items"][i]["tot"]  # gerundet, nur noch für die Adressen der Vergleichsseiten
        p["_x"] = sc["items"][i]["x"]  # ungerundet, für Rang, Gleichstand und jede Anzeige (wie im Berater)
        p["_calc"] = calc["items"][i]["c"]
        p["_dl"] = datenlage.rate(g, calc, i)
        p["_prov"] = p["_dl"]["prov"]
        p["_est"] = p["_dl"]["s"] > 0 or p["_dl"]["unk"]
        p["_ca"] = sc["items"][i]["ca"]
        p["_full"] = full_name(g, p)
        sl = SLUGS.get(p["_full"]) or slug(p["_full"]) or f"geraet-{i}"
        while sl in used: sl += "-2"
        used.add(sl)
        p["_slug"] = sl
        p["_key"] = f"{g['id']}/{sl}"
        p["_url"] = f"/{g['sect']}/{g['id']}/{sl}/"
    # Geräte ohne Wertung (alles geschätzt) stehen ohne Punkte am Ende, nach Preis
    order = sorted(g["products"], key=lambda p: (p["_dl"]["none"], (p.get("mp") or 1e9) if p["_dl"]["none"] else -p["_x"]))
    g["_none"] = all(p["_dl"]["none"] for p in order)
    g["_order"] = order
    # Feste Plätze nur für Geräte mit ausreichender Datenlage, vorläufige bleiben nach Punkten einsortiert
    firm = [p for p in order if not p["_prov"]]
    for i, p in enumerate(order): p["_pos"], p["_rank"] = i + 1, None
    for r, p in enumerate(firm, 1): p["_rank"] = r
    g["_firm"], g["_top"] = firm, firm[:3] or [p for p in order if not p["_dl"]["none"]][:3]
    g["_med"] = empfehlung.median(g)
    # Gleichstand: alle Geräte, die weniger als 1 Punkt hinter Platz 1 liegen (ungerundet)
    lead = [p for p in firm if firm[0]["_x"] - p["_x"] < 1]
    g["_tie"] = lead if len(lead) > 1 else []
    g["_url"] = f"/{g['sect']}/{g['id']}/"

def groups_of(sid): return [g for g in GROUPS if g["sect"] == sid]

def gtitle(g):
    """Lesbarer Titel einer Rangliste, z. B. 'In-Ear-Kopfhörer'."""
    return g.get("title") or g.get("variant")

# ---------- Bilder (aus tools/visuals.js) ----------
try:
    VIS = J("assets/gen/manifest.json")
except FileNotFoundError:
    VIS = {"products": {}, "sections": {}}

def vis(g, p): return VIS["products"].get(f"{g['id']}|{p['n']}")

def pic(g, p, size="", lazy=True, cls=""):
    """Gerätebild in einem hellen Rahmen. size: CSS-Klasse für Abmessungen."""
    v = vis(g, p)
    if not v: return f'<span class="ph none {cls}"></span>'
    ld = ' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"'
    if v["kind"] == "3d":
        return f'<span class="ph {cls}"><img src="/assets/{v["img"]}" width="640" height="800" alt="{e(p["_full"])}"{ld}></span>'
    return f'<span class="ph svg {cls}"><img src="/assets/{v["img"]}" width="400" height="400" alt="Zeichnung {e(p["_full"])}"{ld}></span>'

def spinner(g, p, lazy=False, loop=False):
    """3D-Modell zum Drehen (Handys) oder großes Bild."""
    v = vis(g, p)
    if not v: return '<span class="ph none"></span>'
    if v["kind"] != "3d":
        return f'<img src="/assets/{v["img"]}" width="400" height="400" alt="Zeichnung {e(p["_full"])}">'
    ld = ' loading="lazy"' if lazy else ' fetchpriority="high"'
    return (f'<div class="spin" data-sprite="{" ".join("/assets/" + x for x in (v["spin"] if isinstance(v["spin"], list) else [v["spin"]]))}" data-frames="{v["frames"]}" data-per="{v.get("per", v["frames"])}" data-cols="{v.get("cols", v["frames"])}"{" data-loop=\"1\"" if loop else ""} tabindex="0" role="img" '
            f'aria-label="3D-Modell {e(p["_full"])}, zum Drehen ziehen oder Pfeiltasten nutzen"><img src="/assets/{v["img"]}" width="640" height="800" alt=""{ld}></div>')

DRAG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 12h16M8 8l-4 4 4 4M16 8l4 4-4 4"/></svg>'

# ---------- Partner-Links ----------
def amazon_url(p):
    if not TAG: return None
    ov = LINKS.get(p["_key"], {})
    if ov.get("url"): return ov["url"]
    if ov.get("asin"): return f"https://www.amazon.de/dp/{ov['asin']}?tag={quote_plus(TAG)}"
    return f"https://www.amazon.de/s?k={quote_plus(p['_full'])}&tag={quote_plus(TAG)}"

def idealo_url(p):
    return "https://www.idealo.de/preisvergleich/MainSearchProductCategory.html?q=" + quote_plus(p["_full"])

def buy_buttons(p, small=False):
    cls = "btn sm" if small else "btn"
    out = []
    a = amazon_url(p)
    if a: out.append(f'<a class="{cls} amz" href="{e(a)}" rel="sponsored nofollow noopener" target="_blank">Bei Amazon ansehen*</a>')
    out.append(f'<a class="{cls}{" ghost" if a else ""}" href="{e(idealo_url(p))}" rel="nofollow noopener" target="_blank">Preise vergleichen</a>')
    return '<div class="actions">' + "".join(out) + "</div>"

DISCLOSURE = ('<p class="disc">* Werbung: Partner-Link. Kaufst du darüber, bekommt der Technik Kompass eine kleine Provision. '
              'Für dich ändert sich am Preis nichts, und die Wertung hängt nie davon ab. '
              + ('Als Amazon-Partner verdiene ich an qualifizierten Verkäufen. ' if TAG else '')
              + '<a href="/werbung/">Mehr dazu</a></p>') if TAG else ''

def price_old(p):
    """Hinweis, wenn der Preis älter als 30 Tage ist. Ist er noch frisch, steht nur das Datum als Attribut im HTML:
    site.js trägt den Text ein, sobald die Frist abläuft, auch wenn die Seite länger nicht neu gebaut wurde."""
    d = veraltet.price_date(p)
    if not d: return ""
    return f'<small class="pold" data-pd="{d.isoformat()}"{f">Preis vom {d:%d.%m.%Y}, veraltet" if veraltet.price_is_old(p, TODAY) else " hidden>"}</small>'

def price_marks(p):
    """Kennzeichnung am Preis: Import oder über UVP, dazu Versandkosten (Feld vk), wenn sie bekannt sind."""
    return _mark(p) + (f'<small class="vk">zzgl. {eur(p["vk"])} Versand</small>' if p.get("vk") and not is_gone(p) else "")

def _mark(p):
    if is_import(p): return '<small class="imp" title="China-Preis plus rund 25 % für Einfuhr und Versand">Import, geschätzt</small>'
    o = datenlage.over_uvp(p)
    return f'<small class="over">{o} % über UVP</small>' if o else ""

GONE = "Nicht lieferbar"
def amazon_only(p): return (p.get("pn") or "").startswith("Nur bei Amazon")
def gone_label(p): return "Nur bei Amazon" if amazon_only(p) else GONE
def gone_text(p): return "gibt es bei uns ohne Preis, wir haben es nur bei Amazon gefunden" if amazon_only(p) else "ist nicht mehr regulär im Handel"
def gone_mark(p): return f'<small class="gone">{gone_label(p)}</small>' if is_gone(p) else ""

def price_line(p):
    if is_gone(p):
        return f'<span class="muted">{gone_mark(p)}{f"zuletzt ca. {eur(p['mp'])}" if p.get("mp") else ""}</span>'
    return f'<span>ca. <b class="num">{eur(p["mp"])}</b>{price_marks(p)}{price_old(p)}</span>'

def price_home(p):
    """Preis für die Startseite: nur, solange er höchstens 30 Tage alt ist. Läuft die Frist später ab, blendet site.js ihn aus (data-hp)."""
    d = veraltet.price_date(p)
    if is_gone(p) or not d or veraltet.price_is_old(p, TODAY): return f'<span class="muted">{gone_mark(p) or "Kein aktueller Preis"}</span>'
    return f'<span data-hp="{d.isoformat()}">ca. <b class="num">{eur(p["mp"])}</b>{price_marks(p)}</span>'

SRCURL = json.load(open(os.path.join(ROOT, "src/preisquellen.json"), encoding="utf-8")) if os.path.isfile(os.path.join(ROOT, "src/preisquellen.json")) else {}

def price_src(g, p):
    """Preisquelle neben dem Preis, verlinkt, wenn die genaue Seite bekannt ist. Ohne bekannte Seite nur Name und Datum."""
    if is_gone(p) or not p.get("mp"): return ""
    pn = p.get("pn") or ""; d = veraltet.price_date(p)
    m = re.search(r"laut ([\w.-]+\.\w+)|\b([\w-]+(?:\.[\w-]+)*\.(?:de|com|eu))\b", pn)
    n = (m[1] or m[2]) if m else ""
    tb = (p.get("de") or {}).get("u") or ""
    u = SRCURL.get(f"{g['id']}|{p['n']}") if "billiger.de" in pn else None
    if u: n = "billiger.de"
    elif "testberichte.de" in pn and "testberichte.de/" in tb: u, n = tb, "testberichte.de"
    if not n: return ""
    t = f"Preis: {e(n)}" + (f", {d.day}.{d.month}.{d.year}" if d else "")
    return f'<small class="psrc">' + (f'<a href="{e(u)}" rel="nofollow noopener" target="_blank">{t}</a>' if u else t) + "</small>"

def tier(v, p=None):
    """Farbstufe. Vorläufige Wertungen (p) sind immer grau (0)."""
    return 0 if p and p["_prov"] else 1 if v >= 85 else 2 if v >= 70 else 3 if v >= 55 else 4

def note_of(v):
    """Schulnote wie in der Original-Seite (noteOf)."""
    g = round((6 - 5 * v / 100) * 10) / 10
    return num(g), ("sehr gut" if g <= 1.5 else "gut" if g <= 2.5 else "befriedigend" if g <= 3.5 else "ausreichend")

EST_T = "Teile der Wertung sind geschätzt. Welche, steht im Rechenweg auf der Geräteseite."
PROV = "Vorläufige Wertung"
def est(p):
    """Sichtbarer Hinweis neben der Punktzahl, wenn Teile der Wertung geschätzt sind oder sie nur vorläufig ist."""
    if p["_prov"]: return f'<small class="est pv" title="{PROV}: {e(datenlage.why_prov(p["_dl"]))}">vorläufig</small>'
    return f'<small class="est" title="{EST_T}">≈ teils geschätzt</small>' if p["_est"] else ""

def shares(p):
    """Datenlage neben der Punktzahl: Anteile an der gewichteten Wertung."""
    if p["_dl"]["none"]: return ""
    t = "Anteil an der gewichteten Wertung. Messwerte & Datenblatt: gemessen oder Angabe des Herstellers. Tests: Einstufung nach verlinkten Testberichten. Ohne verlinkten Test: unsere Einstufung, für die beim Gerät noch kein Test verlinkt ist."
    return f'<span class="dl" title="{e(t)}">' + "".join(f'<i{" class=g" if "eschätzt" in x else ""}>{e(x)}</i>' for x in datenlage.shares_text(p["_dl"], "|").split("|")) + "</span>"

def sc(p, small=True):
    v = p["_x"]
    if p["_dl"]["none"]: return f'<span class="scw"><span class="sc none t0" title="{datenlage.NONE_T}">Noch keine Wertung</span></span>'
    return f'<span class="scw"><span class="sc{" sm" if small else ""} t{tier(v, p)}" title="{pkt(v)} von 100 Punkten">{pkt(v)}</span>{est(p)}</span>'

def medal(r):
    if not r: return f'<span class="medal pv" title="{PROV}, kein fester Platz">≈</span>'
    return f'<span class="medal m{r}">{r}</span>' if r <= 3 else f'<span class="medal">{r}</span>'

# ---------- Gleichstand an der Spitze ----------
TIE = "Gleichauf an der Spitze"
def names(ps, link=False):
    ns = [f'<a href="{p["_url"]}">{e(p["_full"])}</a>' if link else e(p["_full"]) for p in ps]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " und " + ns[-1]

is_import = datenlage.is_import
is_gone = veraltet.is_gone  # solche Geräte behalten ihren Platz, werden aber nie beworben

def best_avail(g):
    """Bestplatziertes lieferbares Gerät mit fester Wertung, nur wenn der Platz 1 nicht lieferbar ist."""
    if not g["_firm"] or any(not is_gone(p) for p in g["_tie"] or g["_firm"][:1]): return None
    return next((p for p in g["_firm"] if not is_gone(p)), None)

def avail_text(g, link=False):
    p = best_avail(g)
    return f'Bestes lieferbares Gerät: {names([p], link)}, Platz {p["_rank"]} mit {pkt(p["_x"])} Punkten, {price_line(p)}' if p else ""

def price_tip(ps, link=False):
    """Preis-Tipp: das günstigste Gerät der Gruppe. Verglichen werden nur Preise, die höchstens 30 Tage alt sind, mindestens zwei.
    Ist das nur ein Import, steht das günstigste mit deutschem Preis dabei."""
    ps = [p for p in ps if not is_gone(p)]
    if not ps: return ""
    new = [p for p in ps if veraltet.price_date(p) and not veraltet.price_is_old(p, TODAY)]
    if len(new) < 2: return " Kein Preis-Tipp: Dafür fehlen Preise, die höchstens 30 Tage alt sind."
    lo = min(p["mp"] for p in new); best = [p for p in new if p["mp"] == lo]; used = best[:]
    s = f'<b>Preis-Tipp:</b> {names(best, link)} für {"je " if len(best) > 1 else ""}ca. {eur(lo)}'
    if is_import(best[0]):
        s += " (Import, geschätzt)"
        de = [p for p in new if not is_import(p)]
        if de:
            lo2 = min(p["mp"] for p in de); b2 = [p for p in de if p["mp"] == lo2]; used += b2
            s += f'. Mit deutschem Preis am günstigsten: {names(b2, link)} für ca. {eur(lo2)}'
    elif datenlage.over_uvp(best[0]): s += " (über UVP)"
    s += "."
    if len(new) < len(ps): s += f" Ohne {names([p for p in ps if p not in new])}, dort ist der Preis älter als 30 Tage."
    # site.js blendet den Tipp aus, sobald der älteste benutzte Preis die Frist überschreitet
    return f' <span data-tipd="{min(veraltet.price_date(p) for p in used).isoformat()}">{s}</span>'

def first_label(p):
    """Unser erster Platz heißt überall gleich. „Testsieger“ steht nur bei Geräten, die ein fremder Test so nennt (test_wins)."""
    return "Platz 1, nicht lieferbar" if is_gone(p) else FIRST

FIRST = "Platz 1 im Kompass"
def test_wins(g, p):
    """Zeile „Testsieger bei …“ mit Link, nur aus src/regeln.json und nur, wenn der Link auch beim Gerät steht."""
    L = [(n, u) for n, u in REGELN["testsieger"].get(f"{g['id']}|{p['n']}", []) if any(x[2] == u for x in p.get("ext") or [])]
    return "".join(f'<p class="src twin">Testsieger bei <a href="{e(u)}" rel="nofollow noopener" target="_blank">{e(n)}</a></p>' for n, u in L)

def top_label(g): return TIE if g["_tie"] else first_label(g["_top"][0])

def tie_text(g, link=False):
    """Hinweistext für Gleichstand: alle betroffenen Geräte und der Preis-Tipp."""
    return (f'<span>{names(g["_tie"], link)} trennt weniger als 1 Punkt.</span><span>{price_tip(g["_tie"], link)}</span>') if g["_tie"] else ""

def tie_box(g):
    """Kasten für Übersichtsseiten, nur bei Gleichstand."""
    return f'<div class="tiebox"><b>≈ {TIE}</b>{tie_text(g, True)}</div>' if g["_tie"] else ""

def rank_text(g, p, of=False):
    """„Platz 3 (gleichauf)“, mit of=True samt Größe der Liste. Vorläufige Wertungen haben keinen festen Platz."""
    if p["_dl"]["none"]: return "Noch keine Wertung"
    if p["_prov"]: return f"{PROV}, ohne festen Platz" if of else PROV
    return f'Platz {p["_rank"]}' + (" (gleichauf)" if p in g["_tie"] else "") + ((f' von {len(g["_firm"])}' + (" mit fester Wertung" if len(g["_firm"]) < len(g["_order"]) else "")) if of else "")

# ---------- Layout ----------
CSS_V = "20"
ICON_SEARCH = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>'

def price_stand(*ps):
    """Datum des jüngsten Preises als JJJJ-MM-TT, für lastmod in der Sitemap."""
    return max((x[0] for p in ps for x in p.get("ph") or []), default=None)

def fit_title(t, n=65):
    """Titel für Google kürzen: erst der Seitenname weg, dann der Zusatz."""
    for cut in (lambda x: x, lambda x: x.removesuffix(f" | {CFG['site_name']}"), lambda x: x.replace(": Wertung, Daten & Preis", ": Wertung & Preis"),
                lambda x: x.replace(": Rangliste & Vergleich", ""), lambda x: x.replace(": Wertung & Preis", ""), lambda x: x.replace(": Welches ist besser?", "")):
        t = cut(t)
        if len(t) <= n: break
    return t

def fit_desc(t, n=160):
    """Beschreibung für Google auf n Zeichen kürzen: ganze Sätze behalten, sonst am letzten Wort trennen."""
    if len(t) <= n: return t
    cut = t[:n + 1]
    i = max(cut.rfind(". "), cut.rfind("! "))
    return cut[:i + 1] if i > n * .6 else cut[:n - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"

ICON_THEME = ('<svg class="i-sun" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/></svg>'
              '<svg class="i-moon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg>')

def page(path, title, desc, body, crumbs=None, jsonld=None, noindex=False, sect=None, back=None, after="", img=None, lastmod=None):
    canon = DOMAIN + path
    ld = []
    if crumbs:
        ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + u} for i, (n, u) in enumerate(crumbs)]})
    if jsonld: ld.append(jsonld)
    ldh = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    bc = ""
    if crumbs and len(crumbs) > 1:
        bc = '<nav class="crumbs" aria-label="Brotkrumen">' + '<span class="sep" aria-hidden="true">›</span>'.join(
            f'<a href="{e(u)}">{e(n)}</a>' if i < len(crumbs) - 1 else f'<span aria-current="page">{e(n)}</span>' for i, (n, u) in enumerate(crumbs)) + "</nav>"
    nav = "".join(f'<a href="/{s["id"]}/"{" aria-current=\"page\"" if sect == s["id"] else ""}>{e(s["n"])}</a>' for s in DATA["sections"])
    title, desc = fit_title(title), fit_desc(desc)
    og = img or f"/assets/og/{sect if sect and os.path.exists(os.path.join(ROOT, 'assets/og', sect + '.jpg')) else 'start'}.jpg"
    ogi = f'<meta property="og:image" content="{e(DOMAIN + og)}"><meta name="twitter:card" content="summary_large_image">' 
    doc = f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">{'<meta name="robots" content="noindex">' if noindex else ''}
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{e(canon)}">{ogi}
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme:light)"><meta name="theme-color" content="#0a0f1a" media="(prefers-color-scheme:dark)">
<script>try{{var t=JSON.parse(localStorage.getItem("tk-theme"));if(t==="dark"||t==="light"){{document.documentElement.setAttribute("data-theme",t);document.querySelectorAll("meta[name=theme-color]").forEach(function(m){{m.content=t==="dark"?"#0a0f1a":"#ffffff"}})}}}}catch(e){{}}</script>
<link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" href="/assets/icon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="stylesheet" href="/assets/style.css?v={CSS_V}">{ldh}
</head><body>
<a class="skip" href="#inhalt">Zum Inhalt springen</a>
<header class="top"><div class="top-in"><a class="logo" href="/" aria-label="{e(CFG['site_name'])}, zur Startseite"><i><img src="/assets/icon.svg" width="20" height="20" alt=""></i><span>{e(CFG['site_name'])}</span></a>
<div class="srch" role="search"><label class="sr" for="q">Gerät suchen</label>{ICON_SEARCH}<input id="q" type="search" placeholder="Gerät oder Marke suchen, z. B. iPhone" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="q-res"><div class="srch-res" id="q-res" role="listbox"></div></div>
<button class="s-btn" type="button" aria-label="Suche öffnen" aria-expanded="false">{ICON_SEARCH}</button>
<button class="t-btn" type="button" aria-label="Zwischen hellem und dunklem Design wechseln" title="Hell oder dunkel">{ICON_THEME}</button>
<a class="cta" href="/app/#test" title="Persönliche Empfehlung in 2 Minuten"><i aria-hidden="true">✦</i> Berater</a></div>
<nav class="cats" aria-label="Bereiche"><div class="cats-in">{nav}<a href="/vergleich/">Vergleiche</a></div></nav></header>
<main id="inhalt"><div class="wrap">{bc}{back or ''}</div>{body}</main>
{after}
<footer class="foot"><div class="foot-in">
<div><a class="logo" href="/"><i><img src="/assets/icon.svg" width="20" height="20" alt=""></i><span>{e(CFG['site_name'])}</span></a><p>Unabhängige Geräte-Ranglisten mit offener Formel. {HONEST} Stand {e(CFG['updated'])}.</p></div>
<div><h2>Beliebt</h2><a href="/handys/handys/">Beste Handys</a><a href="/kopfhoerer/in-ear/">Beste In-Ear-Kopfhörer</a><a href="/laptops/laptops/">Beste Laptops</a><a href="/tv/tvs/">Beste Fernseher</a></div>
<div><h2>Werkzeuge</h2><a href="/app/#test">Persönlicher Berater</a><a href="/vergleich/">Vergleiche</a><a href="/methode/">So wird bewertet</a><a href="/tiktok/">Aus den Videos</a><a href="/ueber/">Über den Kompass</a></div>
<div><h2>Rechtliches</h2><a href="/impressum/">Impressum</a><a href="/datenschutz/">Datenschutz</a><a href="/werbung/">Werbung{" &amp; Partner-Links" if TAG else ""}</a></div>
</div><div class="foot-b"><span>Preise sind Richtwerte und können sich ändern.{" Links mit * sind Partner-Links." if TAG else ""}</span><span>© {YEAR} {e(CFG['site_name'])}</span></div></footer>
<button class="totop" type="button" aria-label="Nach oben"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg></button>
<script src="/assets/suche.js?v={CSS_V}" defer></script><script src="/assets/site.js?v={CSS_V}" defer></script><script src="/assets/fx.js?v={CSS_V}" defer></script>
{CF_BEACON}</body></html>"""
    out = os.path.join(DIST, path.strip("/"), "index.html") if path != "/404.html" else os.path.join(DIST, "404.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(begriffe.seite(doc))
    if not noindex: SITEMAP.append((canon, lastmod or re.sub(r"(\d\d)\.(\d\d)\.(\d{4})", r"\3-\2-\1", CFG["updated"])))

SITEMAP = []

# Anteil der Einzelpunkte, die aus einem Messwert oder Datenblattwert berechnet sind
_all = [s["k"] for g in GROUPS for i in g["_calc"]["items"] for c in i["c"] for s in c["s"]]
PCT_CALC = round(sum(k in "ma" for k in _all) / len(_all) * 100)
HONEST = f"Die Wertung besteht aus Messwerten, Testurteilen und markierten Schätzungen. Wir machen keine eigenen Labortests. Rund {PCT_CALC} % der Einzelpunkte sind aus Mess- und Datenblattwerten berechnet. Der Rechenweg steht bei jedem Gerät."
NOLAB = "Der Technik Kompass macht keine eigenen Labortests."
PROV_RULE = f"Sind mehr als {datenlage.MAX_EST} % einer Wertung geschätzt oder ohne verlinkten Test, gilt sie als vorläufig und bekommt keinen festen Platz. Das gilt auch, wenn eine Kategorie mit mindestens {datenlage.CAT_MIN} % Gewicht komplett geschätzt ist. Ist alles geschätzt, zeigen wir gar keine Punktzahl."

def bar(v, p=None):
    pct = max(0, min(100, v * 10))
    t = tier(pct, p)
    return f'<i class="bar"><u class="b{t}" style="width:{pct:.0f}%"></u></i>'

def back_link(url, label):
    return f'<a class="back" href="{url}">← {e(label)}</a>'

# ---------- Karten ----------
def product_card(g, p, cat=False, rank=True, first=False, top=False, home=False):
    tie = f'<span class="tietx">{tie_text(g)}</span>' if top and g["_tie"] else f'<span class="tietx">{avail_text(g)}</span>' if top and best_avail(g) else ""
    return (f'<a class="pc{" first" if first else ""}" href="{p["_url"]}">{medal(p["_rank"]) if rank else ""}{pic(g, p)}'
            + (f'<span class="cat">{e(gtitle(g))}</span>' if cat else "")
            + (f'<span class="toplb{" tie" if g["_tie"] else ""}">{top_label(g)}</span>' if top else "")
            + f'<b>{e(p["_full"])}</b>{sub_list(g, p)}{tie}<span class="row"><span class="pr">{price_home(p) if home else price_line(p)}</span>{sc(p)}</span>{shares(p)}</a>')

def sub_list(g, p):
    """Teilwertungen als kurze Liste (Punkte von 10), für Karten."""
    cats = g.get("_cats") or []
    if not cats or not p.get("_ca") or p["_dl"]["none"]: return ""
    return ('<span class="psub" aria-label="Teilwertungen von 10">'
            + "".join(f'<span><em>{e(c)}</em><b class="v{tier(p["_ca"][ci] * 10, p)}">{num(p["_ca"][ci])}</b></span>' for ci, c in enumerate(cats)) + '</span>')

def sec_art(sid, cls="art"):
    src = VIS["sections"].get(sid)
    return f'<div class="{cls}"><img src="/assets/{src}" width="960" height="600" alt=""></div>' if src else ""

def group_art(g, cls="art"):
    """Eigenes Titelbild einer Rangliste (assets/art/<gruppe>.svg), sonst das Bild des Bereichs."""
    if os.path.isfile(os.path.join(ROOT, "assets", "art", g["id"] + ".svg")):
        return f'<div class="{cls}"><img src="/assets/art/{g["id"]}.svg" width="960" height="600" alt=""></div>'
    return sec_art(g["sect"], cls)

# ---------- Rangliste ----------
# Titel, die sich nicht mit „Die besten …“ verbinden lassen: (nach „Die besten“, nach einer Zahl)
BEST = {"wireless": ("kabellosen Ladegeräte", "kabellose Ladegeräte"), "ssds": ("externen SSDs", "externe SSDs"),
        "laptops": ("Allround-Laptops und Ultrabooks", "Allround-Laptops und Ultrabooks"), "creator": ("Creator-Laptops", "Creator-Laptops"),
        "budget-laptops": ("Laptops bis 700 €", "Laptops bis 700 €")}

PL_K = 12  # „mittel“, Voreinstellung im Berater
def pl_scores(g):
    """Preis-Leistung wie plScores() im Berater: Wertung minus 12 Punkte je Verdopplung gegenüber dem mittleren Preis, höchstens 30."""
    ps = [p["mp"] if p.get("mp") is not None else p.get("uvp") for p in g["products"]]
    v = sorted(x for x in ps if x)
    med = v[len(v) // 2] if v else None
    return [p["_x"] - max(-2.5 * PL_K, min(2.5 * PL_K, PL_K * math.log2(x / med))) if x and med else p["_x"] - 5 for p, x in zip(g["products"], ps)]

for g in GROUPS:
    if g["id"] not in EMPF: raise SystemExit(f"src/empfehlungen.json: Liste {g['id']} fehlt")
    g["_emp"] = empfehlung.build(g, EMPF[g["id"]], pl_scores(g))
    if g["id"] not in ZWECKE: raise SystemExit(f"src/fazit.json: Liste {g['id']} fehlt")
    fazit.prepare(g, ZWECKE[g["id"]])
    for p in g["products"]: p["_faz"] = fazit.build(g, p, eur, euro)

def build_group(g):
    s = SECT[g["sect"]]
    order = g["_order"]
    listed = g["_firm"] + [p for p in order if p["_prov"]]  # feste Plätze zuerst, vorläufige darunter
    t = gtitle(g)
    year = data_year(g)
    h1 = f"Die besten {BEST.get(g['id'], (t, t))[0]} {year}"
    many = BEST.get(g["id"], (t, t))[1]
    top, firm = g["_top"], g["_firm"]
    nprov = len(order) - len(firm)
    above = [p for p in order if p["_prov"] and not p["_dl"]["none"] and firm and p["_x"] > firm[0]["_x"]]
    lead = (f"{len(order)} {many} im Vergleich" + (". " if g["_none"] else ", bewertet nach fester Formel aus Messwerten, Testurteilen und markierten Schätzungen. ")
            + (f"{TIE}: {', '.join(p['_full'] for p in g['_tie'])}. Sie trennt weniger als 1 Punkt." if g["_tie"]
               else f"Platz 1 hat {top[0]['_full']} mit {pkt(top[0]['_x'])} von 100 Punkten, ist aber nicht lieferbar. Bestes lieferbares Gerät ist {best_avail(g)['_full']} mit {pkt(best_avail(g)['_x'])} Punkten." if best_avail(g)
               else f"{first_label(top[0])} ist {top[0]['_full']} mit {pkt(top[0]['_x'])} von 100 Punkten." if firm
               else "Es gibt noch keine Wertung, weil Tests fehlen. Die Geräte sind nach Preis sortiert." if g["_none"]
               else f"Alle Wertungen sind noch vorläufig, deshalb gibt es keinen festen Platz 1. Die meisten Punkte hat derzeit {top[0]['_full']} ({pkt(top[0]['_x'])} von 100).")
            + (f" {len(above)} {'Gerät hat' if len(above) == 1 else 'Geräte haben'} mehr Punkte, aber nur eine vorläufige Wertung." if above else ""))
    cats = g["_cats"]
    pf = g["profiles"][0]
    sw = sum(pf["w"]) or 1
    wi = sorted(range(len(cats)), key=lambda i: -pf["w"][i])[:3] if len(pf["w"]) == len(cats) else list(range(min(3, len(cats))))
    prices = sorted(p["mp"] for p in order if p.get("mp"))
    rows, pl = [], pl_scores(g)
    weak = lambda p: p["_x"] < g["_med"]  # unter dem mittleren Punktwert: in der Sortierung nach Preis-Leistung unter „Schwächere Wertung“
    # Filter nach Marke, bei Handys auch System und Größe. Nur anbieten, wo es etwas zu wählen gibt
    bc = collections.Counter(marken.marke(p["_full"]) for p in order)
    brands = sorted((b for b, n in bc.items() if n > 1), key=str.lower) if len(order) >= 12 else []
    if len(brands) < 2: brands = []
    phone = g["id"] == "handys"
    def size(p):
        fx = p.get("fx") or {}
        return "f" if fx.get("fold") else "" if not fx.get("inch") else "k" if round(fx["inch"], 1) <= 6.3 else "m" if round(fx["inch"], 1) <= 6.6 else "g"
    fattr = lambda p: (f' data-b="{e(marken.marke(p["_full"]))}"' if brands else "") + (f' data-o="{(p.get("tags") or {}).get("os", "")}" data-z="{size(p)}"' if phone else "")
    for n, p in enumerate(listed, 1):
        if firm and nprov and n == len(firm) + 1:
            rows.append(f'<li class="rl-div" data-div><b>Vorläufige Wertungen ({nprov}\u00a0{"Gerät" if nprov == 1 else "Geräte"})</b><span>Bei diesen Geräten ist zu viel geschätzt oder noch kein Test verlinkt. Sobald Messwerte oder Tests da sind, rücken sie mit festem Platz nach oben.</span></li>')
        mini = "".join(f'<span class="sub"><em>{e(cats[ci])}</em><b class="v{tier(p["_ca"][ci] * 10, p)}">{num(p["_ca"][ci])}</b>{bar(p["_ca"][ci], p)}</span>' for ci in range(len(cats))) if not p["_dl"]["none"] else ""
        mp = p.get("mp")
        val = f"{pl[p['_i']]:.3f}" if not is_gone(p) else "-999"  # nicht lieferbar: ans Ende
        rows.append(f'<li class="rr" data-r="{n}"{" data-pv" if p["_prov"] else ""}{" data-gone" if is_gone(p) else ""}{" data-weak" if weak(p) else ""}{fattr(p)} data-p="{mp or ""}" data-v="{val}"><a href="{p["_url"]}"><span class="rk{" pv" if p["_prov"] else ""}">{p["_rank"] or "Vor­läufig"}</span>{pic(g, p)}'
                    f'<span class="nm"><b>{e(p["_full"])}</b><small>{e(p.get("s",""))}{(" · " + str(p["y"])) if p.get("y") else ""}</small></span>'
                    f'<span class="pr">{eur(mp) if mp else "–"}{(price_marks(p) + gone_mark(p) + ("" if is_gone(p) else price_old(p)) + ("" if is_gone(p) or veraltet.price_is_old(p, TODAY) or _mark(p) else "<small data-mp>ca. Marktpreis</small>")) if mp else gone_mark(p)}</span>{sc(p, False)}{shares(p)}{f'<span class="subs" style="--n:{len(cats)}" aria-label="Teilwertungen von 10">{mini}</span>' if mini else ""}</a></li>')
    if any(map(weak, listed)): rows.append('<li class="rl-div" data-divw hidden><b>Schwächere Wertung</b><span>Diese Geräte liegen unter dem mittleren Punktwert der Liste. Ein kleiner Preis allein macht sie nicht zum guten Kauf.</span></li>')
    # Preis-Filter: sinnvolle Stufen aus den vorhandenen Preisen
    steps = []
    if len(prices) >= 5:
        for q in (0.25, 0.5, 0.75):
            v = prices[int(len(prices) * q)]
            mag = 10 ** max(1, len(str(int(v))) - 2)
            v = int((v + mag - 1) // mag * mag)
            if v not in steps: steps.append(v)
    flt = ('<label>Bis <select aria-label="Höchstpreis"><option value="">jeder Preis</option>'
           + "".join(f'<option value="{v}">{eur(v)}</option>' for v in steps) + '</select></label>') if steps else ""
    sel = lambda k, name, opts: f'<select data-f="{k}" aria-label="{name}">' + "".join(f'<option value="{e(v)}">{e(t)}</option>' for v, t in opts) + "</select>"
    flt2 = sel("b", "Marke", [("", "Alle Marken")] + [(b, f"{b} ({bc[b]})") for b in brands]) if brands else ""
    if phone: flt2 += (sel("o", "System", [("", "iPhone und Android"), ("ios", "Nur iPhone"), ("android", "Nur Android")])
                       + sel("z", "Größe", [("", "Jede Größe"), ("k", "Klein, bis 6,3 Zoll"), ("m", "Mittel, 6,4 bis 6,6 Zoll"), ("g", "Groß, ab 6,7 Zoll"), ("f", "Falt-Handy")]))
    ranking = f"""<div data-rank><div class="tools"><div class="seg" role="group" aria-label="Sortieren"><button type="button" data-sort="score" aria-pressed="true">{"Standard" if g["_none"] else "Punkte"}</button><button type="button" data-sort="price" aria-pressed="false">Preis</button>{"" if g["_none"] else '<button type="button" data-sort="value" aria-pressed="false">Preis-Leistung</button>'}</div>
<div class="flt">{flt}{flt2}</div>{f'<label class="ck"><input type="checkbox" data-firm checked> Nur feste Wertungen</label>' if firm and nprov else ""}<span class="small muted" data-cnt>{len(order)} von {len(order)}</span></div>{'<p class="pvn" data-pvn hidden><span></span> <button type="button" class="btn ghost sm"></button></p>' if firm and nprov else ""}
<ol class="rl">{''.join(rows)}</ol><p class="empty" hidden>Mit dieser Auswahl gibt es hier kein Gerät.</p></div>"""
    trows = []
    for p in listed:
        if p["_dl"]["none"]: continue
        cells = "".join(f'<td class="n">{num(p["_ca"][ci])}</td>' for ci, c in enumerate(cats))
        trows.append(f'<tr><td class="n">{p["_rank"] or "vorl."}</td><th scope="row"><a href="{p["_url"]}">{e(p["_full"])}</a></th><td class="n tot">{pkt(p["_x"])}</td>{cells}<td class="n">{eur(p.get("mp")) or "–"}</td></tr>')
    table = (f'<div class="tbox" tabindex="0" role="region" aria-label="Tabelle, seitlich scrollbar"><table class="rank"><thead><tr><th class="n">#</th><th>Gerät</th><th class="n">Punkte</th>'
             + "".join(f'<th class="n">{e(c)}</th>' for c in cats) + '<th class="n">Preis</th></tr></thead><tbody>' + "".join(trows) + "</tbody></table></div>")
    uses = ""
    if g["_emp"]:
        items = [f'<a class="use" href="{o["p"]["_url"]}">{pic(g, o["p"])}<span><span class="k">{e(" · ".join(o["fuer"]))}</span><b>{e(o["p"]["_full"])}</b><span class="d">{e(" ".join(o["text"]))}</span><span class="d">{pkt(o["p"]["_x"])} Punkte · {price_line(o["p"])}</span></span></a>' for o in g["_emp"]]
        uses = f'<section class="sec wrap" id="wofuer"><div class="sec-h"><div><h2>Am besten für …</h2><p>Bei jedem Update neu berechnet: jeweils das beste lieferbare Gerät mit fester Wertung.</p></div></div><div class="uses">{"".join(items)}</div></section>'
    method = "".join(f'<div class="mth"><b>{e(c["n"])}<span>{round(w / sw * 100)} %</span></b><p>{e(c.get("m",""))}</p></div>' for c, w in zip(g["cats"], pf["w"]))
    notes = "".join(f"<li>{e(n)}</li>" for n in g.get("notes", []))
    srcs = "".join(f'<li><a href="{e(u)}" rel="nofollow noopener" target="_blank">{e(n)}</a></li>' for n, u in g.get("sources", [])[:40])
    duels = [f'<a href="{duel_url(a, b)}">{e(a["_full"])} vs. {e(b["_full"])}</a>' for a, b in shown_pairs(g)]
    others = [x for x in groups_of(g["sect"]) if x is not g]
    w = top[0] if top else None
    jump = '<a href="#top3">' + ('Überblick' if g["_none"] else 'Top 3') + '</a><a href="#rangliste">Rangliste</a>' + ('<a href="#wofuer">Am besten für</a>' if uses else '') + ('<a href="#vergleiche">Vergleiche</a>' if duels else '') + '<a href="#methode">So wird gewertet</a>'
    if g["_tie"]:
        win_box = (f'<div class="winner tie"><span class="tr" aria-hidden="true">≈</span><div><b>{TIE}</b>'
                   + "".join(f'<span class="tr-i"><a href="{p["_url"]}">{e(p["_full"])}</a> · {pkt(p["_x"])} Punkte{" · ≈ teils geschätzt" if p["_est"] else ""} · {price_line(p)}</span>' for p in g["_tie"])
                   + f'<span class="tip">{price_tip(g["_tie"], True)}</span></div></div>')
    elif g["_none"]: win_box = f'<div class="tiebox"><b>{datenlage.NONE_T}</b><span>Für diese Geräte haben wir noch keine Messwerte und keine verlinkten Tests. Darum gibt es hier keine Punkte und keine Plätze.</span></div>'
    elif not firm:
        win_box = f'<div class="tiebox"><b>≈ {PROV}</b><span>{e(datenlage.why_prov(w["_dl"]))} Das betrifft hier alle Geräte, darum gibt es keine festen Plätze.</span></div>'
    else:
        w = best_avail(g) or w
        win_box = (f'<div class="tiebox"><b>{e(top[0]["_full"])}: {first_label(top[0])}</b><span>Das Gerät hat die meisten Punkte ({pkt(top[0]["_x"])}), ist aber nicht mehr regulär im Handel.</span></div>' if w is not top[0] else "")
        win_box += f"""<div class="winner"><span class="tr" aria-hidden="true">🏆</span><div><b>{first_label(w) if w is top[0] else "Bestes lieferbares Gerät"}: {e(w['_full'])}</b><span>{pkt(w['_x'])} von 100 Punkten{" · ≈ teils geschätzt" if w["_est"] else ""} · {price_line(w)}</span></div>{buy_buttons(w, True)}</div>"""
    body = f"""<div class="wrap"><header class="phead"><div><p class="kicker">{e(s['n'])} · Rangliste {year}</p><h1>{e(h1)}</h1><p class="lead">{e(lead)}</p>
<div class="facts"><span>{len(order)} Geräte</span><span>{len(cats)} Kriterien</span>{f'<span>{eur(prices[0])} bis {eur(prices[-1])}</span>' if prices else ''}<span>Stand {e(CFG['updated'])}</span></div></div>{group_art(g)}</header></div>
<nav class="jump" aria-label="Abschnitte"><div class="wrap jump-in">{jump}</div></nav>
<section class="sec wrap" id="top3">{"" if g["_none"] else f"""<div class="sec-h"><div><h2>Die Top 3</h2><p>{'Die drei Geräte mit den meisten Punkten' + (' und fester Wertung' if nprov else '') if firm else 'Die meisten Punkte, alle Wertungen noch vorläufig'}.</p></div></div>
<div class="podium">{''.join(product_card(g, p, first=(i == 0)) for i, p in enumerate(top))}</div>"""}
{win_box}</section>
<section class="sec wrap" id="rangliste"><div class="sec-h"><div><h2>Komplette Rangliste</h2><p>{"Sortiert nach Preis." if g["_none"] else "Sortiere nach Wertung, Preis oder Preis-Leistung."} Tippe ein Gerät an für alle Details.</p></div></div>
{f'<div class="tiebox"><b>≈ {nprov} von {len(order)} {"Geräten haben" if nprov != 1 else "Geräten hat"} nur vorläufige Punkte</b><span>{PROV_RULE} {"Die Liste zeigt zuerst nur feste Wertungen, vorläufige kannst du einblenden." if firm else "Sortiert sind alle nach Punkten."}</span></div>' if nprov and not g["_none"] else ''}{ranking}
{f'<details class="box"><summary>Alle Teilnoten als Tabelle</summary><div><p class="small muted">Teilnoten von 1 bis 10. Die Gesamtpunkte gewichten sie wie unter „So wird gewertet“.</p>{table}</div></details>' if trows else ""}</section>
{uses}
{('<section class="sec wrap" id="vergleiche"><div class="sec-h"><div><h2>Beliebte Vergleiche</h2><p>Die Top-Geräte im direkten Duell.</p></div></div><div class="chips">' + ''.join(duels) + '</div></section>') if duels else ''}
<section class="sec wrap" id="methode"><div class="sec-h"><div><h2>So wird gewertet</h2><p>Feste Kategorien mit festen Gewichten. <a href="/methode/">Mehr zur Formel</a></p></div></div><div class="method">{method}</div>
{('<details class="box"><summary>Hinweise zur Rangliste</summary><div><ul class="notes">' + notes + '</ul></div></details>') if notes else ''}
{('<details class="box"><summary>Quellen</summary><div><ul class="notes">' + srcs + '</ul></div></details>') if srcs else ''}</section>
{('<section class="sec wrap"><div class="sec-h"><h2>Mehr ' + e(s['n']) + '</h2></div><div class="chips">' + ''.join(f'<a href="{x["_url"]}">{e(gtitle(x))}</a>' for x in others) + '</div></section>') if others else ''}
<div class="wrap">{DISCLOSURE}</div>"""
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": h1, "itemListElement": [
        {"@type": "ListItem", "position": i, "url": DOMAIN + p["_url"], "name": p["_full"]} for i, p in enumerate((firm or order)[:10], 1)]}
    page(g["_url"], f"{h1}: Rangliste & Vergleich | {CFG['site_name']}",
         (f"{h1} im Vergleich: {', '.join(p['_full'] for p in g['_tie'])} gleichauf an der Spitze. " if g["_tie"] else f"{h1} im Vergleich. " if len(top) < 2 else f"{h1} im Vergleich: {top[0]['_full']} vor {top[1]['_full']}. ") + f"Offene Formel, aktuelle Preise, Stand {CFG['updated']}."[:158],
         body, crumbs=[("Start", "/"), (s["n"], f"/{s['id']}/"), (t, g["_url"])], jsonld=ld, sect=s["id"], lastmod=price_stand(*order))

# ---------- Preisverlauf ----------
def price_chart(p):
    ph = [x for x in (p.get("ph") or []) if x and x[1]]
    if len(ph) < 2: return ""
    vs = [x[1] for x in ph]
    lo, hi = min(vs), max(vs)
    if hi == lo: hi = lo + 1
    pad = (hi - lo) * 0.25
    lo2, hi2 = lo - pad, hi + pad
    n = len(ph)
    pts = [(i / (n - 1) * 100, 100 - (v - lo2) / (hi2 - lo2) * 100) for i, v in enumerate(vs)]
    line = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    area = f"0,100 {line} 100,100"
    d0, d1 = ph[0][0], ph[-1][0]
    fd = lambda d: f"{d[8:10]}.{d[5:7]}.{d[0:4]}" if len(d) >= 10 else d
    trend = euro(vs[-1]) - euro(vs[0])
    if abs(vs[-1] - vs[0]) < max(1, .01 * vs[0]): trend = 0  # unter 1 € oder 1 % ist keine Änderung
    tr = (f'<span class="save">{eur(abs(trend))} günstiger seit {fd(d0)}</span>' if trend < 0 else
          f'<span class="muted small">{eur(trend)} teurer seit {fd(d0)}</span>' if trend > 0 else '<span class="muted small">Preis unverändert</span>')
    return f"""<div class="card"><h3>Preisverlauf</h3><svg class="pchart" viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="Preisverlauf von {eur(vs[0])} auf {eur(vs[-1])}">
<defs><linearGradient id="pg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1f5eff" stop-opacity=".18"/><stop offset="1" stop-color="#1f5eff" stop-opacity="0"/></linearGradient></defs>
<polygon class="ar" points="{area}"/><polyline class="ln" points="{line}"/></svg>
<div class="pleg"><span>{fd(d0)}: {eur(vs[0])}</span><span>{fd(d1)}: {eur(vs[-1])}</span></div><p class="small" style="margin:10px 0 0">{tr} · Tiefster Wert {eur(lo)}</p></div>"""

# ---------- Rechenweg ----------
def calc_html(g, p):
    """Rechenweg je Kategorie aus src/calc.json. Gerechnet wird mit ungerundeten Werten, angezeigt gerundet."""
    if p["_dl"]["none"]: return f'<div class="tiebox"><b>{datenlage.NONE_T}</b><span>Bisher gibt es weder Messwerte noch einen verlinkten Test. Darum zeigen wir keine Punkte und keinen Rechenweg.</span></div>'
    C = g["_calc"]; sw = sum(C["w"]) or 1
    out, parts = [], []
    for ci, (c, r) in enumerate(zip(C["cats"], p["_calc"])):
        wsum = sum(w for _, w in c["subs"]) or 1
        rows = []
        for (n, w), s in zip(c["subs"], r["s"]):
            if not w: continue  # zählt nicht mit
            ap = "≈ " if s.get("e") else ""
            src = "Quelle fehlt"; val = ""; how = ""
            if s["k"] == "m" and s["l"] == "Schutzklasse":  # der Rechenwert (z. B. 48 für IPX8) ist keine Schutzklasse
                val = f'{e((p.get("sp") or {}).get("Schutz") or "fehlt")}<small>Schutzklasse</small>'; src = "Datenblatt"
                how = f'Einstufung der Schutzklasse: {num(s["v"])} Punkte'
            elif s["k"] == "m":
                val = f'{ap}{de(s["m"])} {e(s["u"])}'.strip() + f'<small>{e(s["l"])}</small>'
                if s.get("q"): src = f'<a href="{e(s["q"][1])}" rel="nofollow noopener" target="_blank">{e(s["q"][0])}</a>' if s["q"][1] else e(s["q"][0])
                elif s.get("n"): src = e(s["n"])
                how = ("Geschätzt: " if s.get("e") else "Formel: ") + e(s["txt"])
            elif s["k"] == "a": val, src, how = "abgeleitet", "andere Unterpunkte", "Rechnung: " + e(s["txt"])
            elif s["k"] == "f": val, how = "Geschätzt" if s.get("e") else "Fester Wert", e(s["txt"])
            elif s.get("e"): val, how = "Geschätzt", re.sub("^geschätzt ", "", e(s["txt"]))
            else: val = "Einstufung nach Tests" if p["_dl"]["linked"] else "Einstufung ohne verlinkten Test"
            cells = f'<td data-l="Messwert">{val}</td><td data-l="Quelle">{src}</td>' if s["k"] in "ma" else f'<td class="ein" colspan="2">{val}</td>'
            rows.append(f'<tr><th scope="row">{e(n)}{f"<small>{how}</small>" if how else ""}</th>{cells}'
                        f'<td class="n" data-l="Messpunkte" data-v="{s["v"]}">{ap}{num(s["v"])}</td><td class="n" data-l="Gewicht" data-w="{w / wsum:.6f}">{de(w / wsum * 100)} %</td>'
                        f'<td class="n" data-l="Ergebnis">{num(s["v"] * w / wsum, 2)}</td></tr>')
        cw = C["w"][ci] / sw; e_ = [bool(s.get("e")) for (_, w), s in zip(c["subs"], r["s"]) if w]
        parts.append((c["n"], r["r"], cw))
        if c["best"] is not None:
            lin = 10 - (c["best"] - r["raw"]) * c["kk"]
            norm = (f'<li><b>Marktvergleich</b> (bestes Gerät dieser Art = 10): 10 − ({num(c["best"], 3)} − {num(r["raw"], 3)}) × {num(c["kk"], 3)} = {num(min(10, lin), 2)}'
                    + (f'. Unter 4 Punkten zählt nur der halbe Abstand: 4 − (4 − {num(lin, 2)}) ÷ 2 = {num(r["r"], 2)}' if lin < 4 else "") + (" (mindestens 1)" if lin < 4 and r["r"] <= 1 else "") + '</li>')
        else: norm = ""
        out.append(f'<details class="box calc" data-raw="{r["raw"]}" data-best="{c["best"]}" data-k="{c["kk"]}" data-r="{r["r"]}" data-cw="{cw:.6f}"><summary><span class="mrow"><span class="l">{e(c["n"])}<small>zählt {de(cw * 100)} %{" · ≈ geschätzt" if e_ and all(e_) else " · ≈ teils geschätzt" if any(e_) else ""}</small></span><span class="v">{num(r["r"])}</span>{bar(r["r"], p)}</span></summary>'
                   f'<div><table class="ct"><thead><tr><th>Unterpunkt</th><th>Messwert</th><th>Quelle</th><th class="n">Messpunkte</th><th class="n">Gewicht</th><th class="n">Ergebnis</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'
                   f'<ul class="cs"><li><b>Summe der Unterpunkte</b>: {num(r["raw"], 3)}</li>{norm}<li><b>Anteil an der Gesamtwertung</b>: {num(r["r"], 2)} × {de(cw * 100)} % × 10 = {num(r["r"] * cw * 10, 2)} Punkte</li></ul></div></details>')
    total = " + ".join(f'{num(r * w * 10, 2)}' for _, r, w in parts)
    # Genau genug, damit die ganze Zahl oben dazu passt (95,496 ergibt 95, „95,50“ sähe nach 96 aus)
    nk = next((k for k in (2, 3, 4) if pkt(round(p["_x"], k)) == pkt(p["_x"])), 5)
    return (f'<div class="calcs">{"".join(out)}</div><div class="card csum" data-tot="{p["_x"]}"><b>Gesamt: {total} = {num(p["_x"], nk)} von 100 Punkten</b>'
            f'<p>Oben auf der Seite steht der gerundete Wert {pkt(p["_x"])}. Gerechnet wird mit ungerundeten Zahlen, deshalb kann beim Nachrechnen die letzte Stelle abweichen.</p>'
            f'<p>≈ heißt geschätzt. „Einstufung nach Tests“ heißt: Für diesen Punkt ist kein einzelner Messwert hinterlegt, die Note beruht auf den verlinkten Tests und dem Datenblatt. „Einstufung ohne verlinkten Test“ heißt: Beim Gerät ist noch kein Test verlinkt, der Punkt ist also nicht belegt. Alle Quellen der Liste stehen unter <a href="{g["_url"]}#methode">So wird gewertet</a>.</p></div>')

def de(v):
    """Zahl in deutscher Schreibweise ohne überflüssige Nullen."""
    s = f"{v:,.3f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

# ---------- Geräteseite ----------
def fazit_html(g, p):
    """Fazit ganz oben auf der Geräteseite (tools/fazit.py)."""
    f = p["_faz"]
    if not f:
        return (f'<section class="faz" aria-label="Fazit"><p class="fz-s">{e(p["_full"])}: {datenlage.NONE_T} Vergleiche hier Preis und Daten, eine Empfehlung geben wir noch nicht.</p></section>')
    leer = '<li class="leer">Aus den Daten ist hier nichts belegt.</li>'
    li = lambda L: "".join(f"<li>{e(x)}</li>" for x in L) or leer
    pt = lambda L: "".join(f'<li>{e(a)}{f"<small>{e(b)}</small>" if b else ""}</li>' for a, b in L) or leer
    alt = f["alt"]
    os_ = lambda x: (x.get("tags") or {}).get("os")
    if alt:
        dx = pkt(p["_x"]) - pkt(alt["_x"])
        diff = "gleich viele Punkte" if dx == 0 else f"{abs(dx)} {'Punkt' if abs(dx) == 1 else 'Punkte'} {'weniger' if dx > 0 else 'mehr'}"
        a = (f'<p class="fz-a"><b>Beste günstigere Alternative:</b> <a href="{alt["_url"]}">{e(alt["_full"])}</a>{" (Android)" if os_(p) == "ios" and os_(alt) != "ios" else ""}, '
             f'ca. {eur(alt["mp"])}, {diff}</p>')
    else: a = '<p class="fz-a"><b>Günstigere Alternative:</b> Mit fester Wertung und lieferbar gibt es in dieser Liste keine.</p>' if p.get("mp") and not is_gone(p) else ""
    return (f'<section class="faz" aria-label="Fazit"><p class="fz-s">{e(" ".join(f["s"]))}</p>'
            f'<div class="fz-g"><div class="ja"><h2>Gut für</h2><ul>{li(f["gut"])}</ul></div><div class="nein"><h2>Nicht gut für</h2><ul>{li(f["nicht"])}</ul></div>'
            f'<div class="ja"><h2>Stärken</h2><ul>{pt(f["plus"])}</ul></div><div class="nein"><h2>Schwächen</h2><ul>{pt(f["minus"])}</ul></div></div>'
            f'{a}{f"""<p class="fz-t"><b>Tests und Kompass:</b> {e(f["tests"])}</p>""" if f["tests"] else ""}</section>')

def twins(g, p):
    """Dasselbe Gerät in anderen Ranglisten: [(Rangliste, Gerät)]."""
    return [(h, q) for h in GROUPS if h is not g for q in h["products"] if q["_full"] == p["_full"]]

def twin_html(g, p):
    """Erklärt, warum dasselbe Gerät in einer anderen Rangliste andere Punkte haben kann."""
    out = ""
    for h, q in twins(g, p):
        pts = "noch keine Punkte" if q["_dl"]["none"] else f"{pkt(q['_x'])} Punkte"
        out += (f'<p class="src twin2">Dieses Gerät steht auch in der Rangliste <a href="{q["_url"]}">{e(gtitle(h))}</a> und hat dort {pts}. '
                f'Hier zählen {e(datenlage.und(g["_cats"]))}, dort {e(datenlage.und(h["_cats"]))}. Darum können sich die Punkte unterscheiden.</p>')
    return out

def build_product(g, p):
    s = SECT[g["sect"]]
    t = gtitle(g)
    order = g["_order"]
    calc = calc_html(g, p)
    spec = "".join(f'<div><span>{e(k)}</span><span>{e(v)}</span></div>' for k, v in (p.get("sp") or {}).items() if v not in ("–", "", None))
    de = p.get("de")
    tests = []
    sw = (de or {}).get("sw")
    if sw:
        tests.append(f'<li><span>{e(sw.get("src","Stiftung Warentest"))}</span><span class="v">{e(sw.get("w",""))}{(" (" + num(sw["n"]) + ")") if sw.get("n") is not None else ""}</span>'
                     f'<small>{e(sw.get("h",""))} · <a href="{e(sw["u"])}" rel="nofollow noopener" target="_blank">Quelle</a></small></li>')
    if de and "n" in de:
        tests.append(f'<li><span>Deutsche Testnote <small style="display:inline">({f"Schnitt aus {de['c']} Test{'' if de['c'] == 1 else 's'}" if de.get("c") else "Schnitt, Zahl der Tests: keine Angabe"})</small></span><span class="v">{num(de.get("n"))} · {e(de.get("w",""))}</span>'
                     f'<small><a href="{e(urljoin("https://www.testberichte.de/", de["u"]))}" rel="nofollow noopener" target="_blank">testberichte.de</a></small></li>')
        for m in de.get("m", [])[:5]: tests.append(f'<li><span>{e(m[0])}</span><span class="v">{e(m[1])}</span></li>')
    for x in (p.get("ext") or [])[:6]:
        tests.append(f'<li><span>{e(x[0])}</span><span class="v">{e(x[1])}</span><small><a href="{e(x[2])}" rel="nofollow noopener" target="_blank">Test lesen</a>{f' · <b class="wk">zählt nicht mit: {e(wr)}</b>' if (wr := datenlage.weak_reason(p, x)) else ""}</small></li>')
    vids = "".join(f'<li><a href="{e(u)}" rel="nofollow noopener" target="_blank">{e(n)}</a></li>' for n, u in (p.get("vid") or [])[:3])
    dq = p.get("dq")
    idx = order.index(p)
    neigh = sorted((x for x in order if x is not p), key=lambda x: (abs(x["_pos"] - p["_pos"]), x["_pos"]))[:4]
    neigh.sort(key=lambda x: x["_pos"])
    duels = [(a, b) for a, b in shown_pairs(g) if p in (a, b)]
    vs = "".join(f'<a href="{duel_url(a, b)}">{e(a["_full"])} vs. {e(b["_full"])}</a>' for a, b in duels)
    var = ", ".join(p.get("var") or [])
    pn = p.get("pn", "")
    if p.get("vk"): pn = re.sub(r" · zzgl\. [\d.,]+ € Versand", "", pn)  # steht schon neben dem Preis
    if "_cn" in p: pn = f"Import, geschätzt: China-Preis plus rund 25 % für Einfuhr und Versand. Zusatzinfo: Der China-Preis liegt umgerechnet bei ca. {eur(p['_cn'])}. " + pn
    pn = re.sub(r"UVP (\d[\d.]*,\d\d) €", lambda m: "UVP " + eur(float(m[1].replace(".", "").replace(",", "."))), pn)  # gleiche Rundung wie neben dem Preis
    big = datenlage.storage_hint(p)
    big = f'<p class="hint2"><b>Speicher-Tipp:</b> {e(big[0]["l"])} kostet mit ca. {eur(big[0]["p"])} weniger als {e(big[1]["l"])} mit ca. {eur(big[1]["p"])}. Prüfe beide Preise vor dem Kauf.</p>' if big else ""
    dl = p["_dl"]
    h1 = p["_full"]
    v = p["_x"]
    lead_box = (f'<div class="tiebox"><b>≈ {TIE}</b>{tie_text(g, True)}</div>' if p in g["_tie"]
                else f'<div class="tiebox win"><b>{"" if is_gone(p) else "🏆 "}{first_label(p)}</b><span>Mindestens 1 Punkt Vorsprung vor Platz 2. {avail_text(g, True)}</span></div>' if p["_rank"] == 1 and len(g["_firm"]) > 1
                else "" if dl["none"] else f'<div class="tiebox"><b>≈ {PROV}</b><span>{e(datenlage.why_prov(dl))} Deshalb gibt es keinen festen Platz.</span></div>' if p["_prov"] else "")
    ng, nl = note_of(v)
    uv, mp = p.get("uvp"), p.get("mp")
    save = f'<span class="save">{round((1 - mp / uv) * 100)} % unter UVP</span>' if uv and mp and mp < uv * 0.97 else ""
    score = (f'<div class="tiebox"><b>{datenlage.NONE_T}</b><span>Sobald Messwerte oder Tests da sind, bekommt das Gerät Punkte und einen Platz.</span></div>' if dl["none"] else
             f'<div class="scorebox"><div class="ring t{tier(v, p)}" style="--p:{v:.1f}"><div><b class="num">{pkt(v)}</b><span>von 100</span></div></div>'
             f'<p>{f"<b>{PROV}</b>" if p["_prov"] else f"<b>{rank_text(g, p, True)}</b>{est(p)}"} {"ohne festen Platz · " if p["_prov"] else "· " if p["_est"] else ""}{e(t)}{"" if p["_prov"] else f"<small class=nt> · Schulnote {ng} ({nl})</small>"} {shares(p)}<a href="#wertung">So setzt sich die Wertung zusammen</a></p></div>')
    is3d = (vis(g, p) or {}).get("kind") == "3d"
    stage = (f'<div class="stage"><span class="rk">{medal(p["_rank"])}{rank_text(g, p) if p["_prov"] else rank_text(g, p) + f' von {len(g["_firm"])}'}</span>{spinner(g, p)}'
             + (f'<span class="hint">{DRAG} Ziehen zum Drehen</span>' if is3d else "") + '</div>')
    chart = price_chart(p)
    jump = '<a href="#wertung">Wertung</a>' + ('<a href="#tests">Tests</a>' if tests else '') + ('<a href="#daten">Daten</a>' if spec else '') + '<a href="#alternativen">Alternativen</a>'
    body = f"""<div class="wrap"><section class="pd">{stage}
<div class="pinfo"><div class="pi-h"><p class="kicker">{e(t)}</p><h1>{e(h1)}</h1><p class="sub">{e(p.get('s',''))}{(' · ' + str(p['y'])) if p.get('y') else ''}{' · ' + (gone_label(p) if is_gone(p) else 'ca. ' + eur(p['mp'])) if is_gone(p) or p.get('mp') else ''}</p></div>
<div class="pi-s">{score}</div>{fazit_html(g, p)}{twin_html(g, p)}
<div class="buybox"><div class="pr">{f'<b>{gone_label(p)}</b>' if is_gone(p) else f'<b class="num">{eur(mp)}</b>'}{f'<span class="uv">zuletzt ca. {eur(mp)}</span>' if is_gone(p) and mp else f'<s class="num">UVP {eur(uv)}</s>' if uv and mp and mp < uv else f'<span class="uv">UVP {eur(uv)}</span>' if mp and datenlage.over_uvp(p) else ''}{"" if is_gone(p) else save + price_marks(p) + price_old(p) + price_src(g, p)}</div>
{f'<p class="src">Varianten: {e(var)}</p>' if var else ''}{big}{buy_buttons(p)}<p class="src">{e(pn)}</p></div>{test_wins(g, p)}{lead_box}</div></section></div>
<nav class="jump" aria-label="Abschnitte"><div class="wrap jump-in">{jump}</div></nav>
<section class="sec wrap" id="wertung"><div class="sec-h"><div><h2>Rechenweg der Wertung</h2><p>Tippe eine Kategorie an: Unterpunkte, Messwerte, Quellen und Gewichte. {NOLAB}</p></div></div>{calc}
<p class="muted small" style="margin:16px 0 0">Grundlage: {e("Schätzungen" if dl["none"] else datenlage.basis_text(dl))}. {e((dq or {}).get("note",""))}</p>
<div class="two" style="margin-top:20px">{chart}<div class="card"><h3>In der Rangliste</h3><p class="small muted" style="margin:0 0 12px">Teilnoten von 1 bis 10, gewichtet wie in der <a href="{g['_url']}#methode">Formel für {e(t)}</a>.</p><a class="btn ghost sm" href="{g['_url']}">Alle {len(order)} {e(BEST.get(g["id"], (t, t))[1])} ansehen</a></div></div></section>
{('<section class="sec wrap" id="tests"><div class="two"><div class="card"><h3>Was fremde Tests sagen</h3><ul class="tests">' + ''.join(tests) + '</ul></div>' + (('<div class="card"><h3>Videos</h3><ul class="vids">' + vids + '</ul></div>') if vids else '') + '</div></section>') if tests else ''}
{('<section class="sec wrap" id="daten"><div class="sec-h"><h2>Technische Daten</h2></div><div class="spec" data-fold="10" data-more="Alle technischen Daten anzeigen">' + spec + '</div></section>') if spec else ''}
<section class="sec wrap" id="alternativen"><div class="sec-h"><div><h2>Direkt daneben in der Rangliste</h2><p>Ähnlich gute Geräte zum Vergleichen.</p></div><a class="more" href="{g['_url']}">Ganze Rangliste</a></div>
<div class="grid">{''.join(product_card(g, x) for x in neigh)}</div>{('<h3 style="margin:28px 0 12px">Direkte Vergleiche</h3><div class="chips">' + vs + '</div>') if vs else ''}</section>
<div class="wrap">{DISCLOSURE}</div>"""
    after = (f'<div class="sticky-buy"><div><b>{e(h1)}</b><span>{"Noch keine Wertung" if dl["none"] else f"{pkt(v)} Punkte"}{"" if dl["none"] else " (vorläufig)" if p["_prov"] else " (≈)" if p["_est"] else ""} · {("nur bei Amazon" if amazon_only(p) else "nicht lieferbar") if is_gone(p) else eur(mp)}</span></div>'
             f'<a class="btn sm{" amz" if amazon_url(p) else ""}" href="{e(amazon_url(p) or idealo_url(p))}" rel="{"sponsored " if amazon_url(p) else ""}nofollow noopener" target="_blank">{"Bei Amazon*" if amazon_url(p) else "Preise"}</a></div>')
    desc = (f"{h1} ({t}): noch keine Wertung, es fehlen Tests. " if dl["none"] else f"{h1} im Vergleich: {pkt(v)} von 100 Punkten, {rank_text(g, p) if p["_prov"] else rank_text(g, p) + f" von {len(g['_firm'])}"} ({t}). "
            + (("Nur bei Amazon gefunden. " if amazon_only(p) else "Derzeit nicht lieferbar. ") if is_gone(p) else f"Preis ca. {eur(mp)}. ") + ("Daten, Rechenweg und verlinkte Tests." if dl["linked"] else "Daten und Rechenweg der Wertung."))[:158]
    vv = vis(g, p)
    page(p["_url"], f"{h1}{f' ({t})' if twins(g, p) else ''}: Wertung, Daten & Preis | {CFG['site_name']}", desc, body,
         crumbs=[("Start", "/"), (s["n"], f"/{s['id']}/"), (t, g["_url"]), (h1, p["_url"])], sect=s["id"], after=after,
         img=("/assets/" + vv["img"]) if vv and vv["kind"] == "3d" else None, lastmod=price_stand(p))

# ---------- Duelle ----------
def duel_pairs(g):
    if len(g["products"]) < 4: return []
    # Reihenfolge nach gerundeten Punkten: Daran hängen die Adressen der Vergleichsseiten, sie sollen sich nicht ändern
    return list(itertools.combinations(sorted(g["products"], key=lambda p: -p["_tot"])[:5], 2))

def asked_pairs(g):
    """Gefragte Paare aus src/vergleiche.json. Gibt es die Seite schon andersherum, bleibt deren Adresse."""
    N = {p["n"]: p for p in g["products"]}; top = duel_pairs(g); out = []
    for gid, x, y in VGL["gefragt"]:
        if gid != g["id"]: continue
        if x not in N or y not in N: raise SystemExit(f"src/vergleiche.json: {x!r} oder {y!r} gibt es in {gid} nicht")
        a, b = N[x], N[y]
        out.append((b, a) if any(b is s and a is t for s, t in top) else (a, b))
    return out

def shown_pairs(g):
    """Verlinkte Vergleiche: die gefragten Paare und die ersten automatischen (Top 3 gegeneinander)."""
    A = asked_pairs(g); L = sorted(g["products"], key=lambda p: -p["_tot"])[:3]
    auto = [t for t in duel_pairs(g) if t[0] in L and t[1] in L][:VGL["auto"]]
    return A + [t for t in auto if not any(t[0] is a and t[1] is b for a, b in A)]

def duel_url(a, b): return f"/vergleich/{a['_slug']}-vs-{b['_slug']}/"

DUELS = []
def build_duel(g, a, b, rest=False):
    t = gtitle(g)
    win = a if a["_x"] >= b["_x"] else b
    lose = b if win is a else a
    diff = win["_x"] - lose["_x"]
    none = a["_dl"]["none"] or b["_dl"]["none"]
    tie = diff < 1 and not none; both_top = tie and a in g["_tie"] and b in g["_tie"]
    # Steht dieselbe Zahl da, gibt es keinen Sieger
    def best(x, y, ci): return " best" if x["_ca"][ci] > y["_ca"][ci] and num(x["_ca"][ci]) != num(y["_ca"][ci]) else ""
    rows = "".join(
        f'<tr><th scope="row">{e(c)}</th><td class="n{best(a, b, ci)}">{num(a["_ca"][ci])}</td>'
        f'<td class="n{best(b, a, ci)}">{num(b["_ca"][ci])}</td></tr>' for ci, c in enumerate(g["_cats"]))
    keys = [k for k in (a.get("sp") or {}) if k in (b.get("sp") or {})][:12]
    srows = "".join(f'<tr><th scope="row">{e(k)}</th><td>{e(a["sp"][k])}</td><td>{e(b["sp"][k])}</td></tr>' for k in keys)
    kurz = ""
    if not none:
        nimm, extra = fazit.vs(g, a, b, eur, euro)
        li = "".join(f"<li><b>Nimm {e(x['_full'])}</b>, wenn {e(w)}.</li>" for x, w in nimm if w)
        for x in (a, b):
            if is_gone(x): li += f"<li>{e(x['_full'])} {gone_text(x)}.</li>"
        kurz = (li or "<li>In den belegten Punkten liegen beide gleichauf.</li>") + (f"<li>{e(extra)}</li>" if extra else "")
    pv = [x for x in (a, b) if x["_prov"]]
    pvs = f" Vorläufig: Die Punkte von {' und '.join(x['_full'] for x in pv)} sind zu großen Teilen geschätzt oder ohne verlinkten Test." if pv else ""
    verdict = datenlage.NONE_T + " Hier stehen Preis und Daten nebeneinander." if none else (f"{TIE if both_top else 'Gleichauf'}: {pkt(a['_x'])} zu {pkt(b['_x'])} Punkte, weniger als 1 Punkt Unterschied." if tie
               else f"{win['_full']} {'liegt vorläufig vorn' if pv else 'gewinnt'} mit {pkt(win['_x'])} zu {pkt(lose['_x'])} Punkten.") + pvs
    if none: rows = ""
    h1 = f"{a['_full']} vs. {b['_full']}"
    def vc(x):
        w = x is win and not tie and not none
        return (f'<div class="vc{" win" if w else ""}">{f"<span class=wl>{'Vorläufig vorn' if pv else 'Gewinner'}</span>" if w else ""}<a href="{x["_url"]}">{pic(g, x, lazy=False)}</a><a href="{x["_url"]}"><b>{e(x["_full"])}</b></a>'
                f'{sc(x, False)}{shares(x)}<span class="small muted">{rank_text(g, x)} · {price_line(x)}</span>{buy_buttons(x, True)}</div>')
    body = f"""<div class="wrap"><header class="phead" style="grid-template-columns:1fr"><div><p class="kicker">Vergleich · {e(t)}</p><h1>{e(h1)}</h1><p class="lead">{e(verdict)}</p></div></header>
{('<div class="verdict kurz"><b>Kurz gesagt</b><ul class="notes">' + kurz + '</ul></div>') if kurz else ''}
<section class="vs" style="margin-top:20px">{vc(a)}<div class="mid"><span>vs.</span></div>{vc(b)}</section>
{f'<div class="tiebox"><b>≈ {TIE if both_top else "Gleichauf"}</b><span>{names([a, b])} trennt weniger als 1 Punkt.</span><span>{price_tip([a, b], True)}</span></div>' if tie else ''}
<section class="sec"><div class="sec-h"><h2>{"Preis" if none else "Teilnoten"}</h2></div><div class="tbox" tabindex="0" role="region" aria-label="Tabelle, seitlich scrollbar"><table class="cmp"><thead><tr><th>Kriterium</th><th class="n">{e(a['_full'])}</th><th class="n">{e(b['_full'])}</th></tr></thead><tbody>
{"" if none else f"""<tr><th scope="row">Gesamt</th><td class="n"><b>{pkt(a['_x'])}</b> {est(a)}</td><td class="n"><b>{pkt(b['_x'])}</b> {est(b)}</td></tr>"""}{rows}
<tr><th scope="row">Preis</th><td class="n">{(eur(a['mp']) + price_marks(a) + price_old(a) + price_src(g, a)) if a.get('mp') else '–'}</td><td class="n">{(eur(b['mp']) + price_marks(b) + price_old(b) + price_src(g, b)) if b.get('mp') else '–'}</td></tr></tbody></table></div></section>
{('<section class="sec"><div class="sec-h"><h2>Daten nebeneinander</h2></div><div class="tbox" tabindex="0" role="region" aria-label="Tabelle, seitlich scrollbar"><table class="cmp"><thead><tr><th>Merkmal</th><th class="n">' + e(a["_full"]) + '</th><th class="n">' + e(b["_full"]) + '</th></tr></thead><tbody>' + srows + '</tbody></table></div></section>') if srows else ''}
<p style="margin-top:28px"><a class="btn ghost" href="{g['_url']}">Alle {e(t)} in der Rangliste</a></p>{DISCLOSURE}</div>"""
    url = duel_url(a, b)
    if not rest: DUELS.append((g, a, b, url))
    page(url, f"{h1}: Welches ist besser? | {CFG['site_name']}",
         f"{h1} im direkten Vergleich: {verdict} Teilnoten, Preise und Daten nebeneinander."[:158], body,
         crumbs=[("Start", "/"), ("Vergleiche", "/vergleich/"), (h1, url)], back=back_link(g["_url"], f"Zurück zu {t}"),
         img=f"/assets/og/{g['sect']}.jpg", lastmod=price_stand(a, b), noindex=rest and VGL["noindex_rest"])

def cmp_widget():
    """Freier Vergleich: zwei Geräte eintippen (assets/site.js). Gibt es die Seite schon, öffnet sie sich, sonst der freie Vergleich in /app/."""
    f = lambda n, t: (f'<div class="fw"><label for="fv{n}">{t}</label><div class="fw-i"><input id="fv{n}" type="search" placeholder="z. B. {"iPhone 17" if n == 1 else "Galaxy S26"}" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="fv{n}-res" aria-autocomplete="list">'
                      f'<div class="srch-res" id="fv{n}-res" role="listbox" aria-label="Vorschläge"></div></div></div>')
    return (f'<section class="wrap"><form class="fv" data-fv><h2>Beliebige Geräte vergleichen</h2><div class="fv-g">{f(1, "Erstes Gerät")}{f(2, "Zweites Gerät")}'
            '<button class="btn" type="submit" disabled>Vergleichen</button></div><p class="small muted" data-fvm role="status">Tippe zwei Geräte aus demselben Bereich ein, zum Beispiel zwei Handys.</p></form></section>')

def build_duel_index():
    by, ask = {}, []
    for g, a, b, u in DUELS:
        by.setdefault(g["id"], []).append((a, b, u))
        if [g["id"], a["n"], b["n"]] in VGL["gefragt"] or [g["id"], b["n"], a["n"]] in VGL["gefragt"]: ask.append((a, b, u))
    ln = lambda L: "".join(f'<a href="{u}">{e(a["_full"])} vs. {e(b["_full"])}</a>' for a, b, u in L)
    def box(g):
        return (f'<details class="box"><summary>{e(gtitle(g))}<span class="num">{len(by[g["id"]])}</span></summary>'
                f'<div><div class="chips">{ln(by[g["id"]])}</div><a class="more" href="{g["_url"]}">Zur Rangliste</a></div></details>')
    secs = f'<section class="sec wrap"><div class="sec-h"><div><h2>Oft gefragt</h2><p>Mit kurzer Antwort, für wen sich welches Gerät lohnt.</p></div></div><div class="chips">{ln(ask)}</div></section>'
    for s in DATA["sections"]:
        gs = [g for g in groups_of(s["id"]) if g["id"] in by]
        if gs: secs += f'<section class="sec wrap dgrp"><h2>{e(s["n"])}</h2>{"".join(map(box, gs))}</section>'
    page("/vergleich/", f"Geräte-Vergleiche: Welches ist besser? | {CFG['site_name']}",
         "Zwei Geräte frei vergleichen oder die gefragtesten Duelle ansehen: Handys, Kopfhörer, Laptops, Fernseher und mehr. Teilnoten, Preise und Daten nebeneinander.",
         f'<div class="wrap"><header class="phead" style="grid-template-columns:1fr"><div><p class="kicker">Vergleiche</p><h1>Welches ist besser?</h1><p class="lead">Vergleiche zwei Geräte deiner Wahl oder sieh dir die gefragtesten Duelle an.</p></div></header></div>{cmp_widget()}{secs}',
         crumbs=[("Start", "/"), ("Vergleiche", "/vergleich/")])

# ---------- Kategorie- und Startseite ----------
def build_section(s):
    gs = groups_of(s["id"])
    n = sum(len(g["products"]) for g in gs)
    # Viele Ranglisten: am Handy zeigt jede erst nur Platz 1
    fold = ' data-fold="1" data-more="Platz 2 und 3 anzeigen"' if len(gs) > 3 else ""
    blocks = []
    for g in gs:
        blocks.append(f'<section class="sec wrap"><div class="sec-h"><div><h2>{e(gtitle(g))}</h2><p>{len(g["products"])} Geräte in der Rangliste</p></div><a class="more" href="{g["_url"]}">Ganze Rangliste</a></div>{tie_box(g)}'
                      f'<div class="podium"{fold}>{"".join(product_card(g, p, first=(i == 0)) for i, p in enumerate(g["_top"]))}</div></section>')
    chips = "".join(f'<a href="{g["_url"]}">{e(gtitle(g))} <span class="num">{len(g["products"])}</span></a>' for g in gs)
    page(f"/{s['id']}/", f"{s['n']} {data_year(*gs)}: die besten Geräte im Vergleich | {CFG['site_name']}",
         f"{s['n']}: {s.get('d','')}. Ranglisten mit offener Formel, aktuelle Preise und Vergleiche.",
         f'<div class="wrap"><header class="phead"><div><p class="kicker">Bereich</p><h1>{e(s["n"])}</h1><p class="lead">{e(s.get("d",""))}. {n} Geräte, bewertet nach fester Formel aus Messwerten, Testurteilen und markierten Schätzungen.</p>'
         f'{("<div class=facts style=margin-top:22px></div><div class=chips>" + chips + "</div>") if len(gs) > 1 else ""}</div>{sec_art(s["id"])}</header></div>{"".join(blocks)}<div class="wrap">{DISCLOSURE}</div>',
         crumbs=[("Start", "/"), (s["n"], f"/{s['id']}/")], sect=s["id"],
         img=("/assets/" + VIS["sections"][s["id"]]) if s["id"] in VIS["sections"] else None)

NEWS_ST = {"neu": "Neu", "bald": "Bald", "geruecht": "Gerücht", "vorbei": veraltet.PAST}


MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")

def news_when(n):
    """Datum einer Meldung in Worten: Tag, Zeitraum („6. bis 9. Januar“) oder der Text aus w."""
    if not n.get("d"): return n.get("w") or "Termin offen"
    d = datetime.date.fromisoformat(n["d"]); b = n.get("bis")
    b = datetime.date.fromisoformat(b) if b and n.get("st") in ("bald", "vorbei") and b > n["d"] else None
    y = f" {d.year}" if d.year != TODAY.year else ""
    if not b: return f"{d.day}. {MONATE[d.month - 1]}{y}"
    return f"{d.day}. {'' if b.month == d.month else MONATE[d.month - 1] + ' '}bis {b.day}. {MONATE[b.month - 1]}{y}"

def news_list():
    """News und Termine: erst die nächsten Termine, dann die neuesten Meldungen, alles Weitere aufklappbar."""
    L = []
    for n in DATA.get("news", []):
        if not n.get("t"): continue
        n = dict(n, st="vorbei" if veraltet.news_is_past(n, TODAY) else n.get("st") or "neu")
        g = GBYID.get(n.get("g") or "")
        n["_u"] = next((p["_url"] for p in g["products"] if n.get("p") and n["p"] in (p["n"], p["_full"])), g["_url"]) if g else ""
        L.append(n)
    if not L: return ""
    def card(n):
        lk = (f'<a href="{n["_u"]}">Im Kompass ansehen</a>' if n["_u"] else "") + "".join(f'<a href="{e(u)}" target="_blank" rel="noopener nofollow">{e(t)}</a>' for t, u in (n.get("links") or [])[:2])
        end = f' data-end="{veraltet.news_end_iso(n)}"' if n["st"] == "bald" and veraltet.news_end_iso(n) else ""
        cat = (n.get("cat") or "").replace("Technik-Kompass", "Technik Kompass")
        return (f'<li class="nc-i"{end}><span class="m"><em class="st-{n["st"]}">{NEWS_ST.get(n["st"], "News")}</em>{e(news_when(n))}{" · " + e(cat) if cat else ""}</span><b>{e(n["t"])}</b>'
                f'<details><summary>Mehr dazu</summary><p>{e(n.get("s") or "")}</p>{f"""<p class="tag">{e(n["tag"])}</p>""" if n.get("tag") else ""}<p class="lk">{lk}</p></details></li>')
    ul = lambda X: '<ul class="nc-l">' + "".join(map(card, X)) + "</ul>"
    box = lambda t, X: f'<details class="box"><summary>{t} <span class="num">{len(X)}</span></summary><div>{ul(X)}</div></details>' if X else ""
    bald = sorted((n for n in L if n["st"] == "bald"), key=lambda n: (n.get("d") or veraltet.news_end_iso(n) or "9", n["t"]))
    neu = sorted((n for n in L if n["st"] == "neu"), key=lambda n: n.get("d") or "", reverse=True)
    return (f'<h3 class="nc-h">Nächste Termine</h3>{ul(bald) if bald else """<p class="muted">Gerade ist kein Termin angekündigt.</p>"""}'
            f'<h3 class="nc-h">Zuletzt gemeldet</h3>{ul(neu[:4])}{box("Ältere Meldungen", neu[4:])}{box("Gerüchte", [n for n in L if n["st"] == "geruecht"])}'
            f'{box("Termin vorbei, Ergebnis offen", [n for n in L if n["st"] == "vorbei"])}')

START = json.load(open(os.path.join(ROOT, "src/startseite.json"), encoding="utf-8"))

def home_asked():
    """„Gerade gefragt“ und Einstiege mit Preisgrenze (src/startseite.json). Das beste Gerät je Einstieg rechnet der Build aus."""
    cards = []
    for gid, n in START["gefragt"]:
        g = GBYID[gid]; p = next((x for x in g["products"] if x["n"] == n), None)
        if not p: sys.exit(f"src/startseite.json: „{n}“ gibt es in {gid} nicht (mehr).")
        cards.append(f'<a class="use" href="{p["_url"]}">{pic(g, p)}<span><b>{e(p["_full"])}</b><span class="d">{"Noch keine Wertung" if p["_dl"]["none"] else f"{pkt(p["_x"])} Punkte"} · {price_home(p)}</span></span></a>')
    ways = []
    for w in START["einstiege"]:
        g = GBYID[w["g"]]
        c = [p for p in g["_firm"] if not is_gone(p) and p.get("mp") and p["mp"] <= w["bis"] and not is_import(p)]
        if not c: continue
        ways.append(f'<a class="way" href="{g["_url"]}?bis={w["bis"]}#rangliste"><b>{e(w["t"])}</b><span>Vorn: {e(c[0]["_full"])}, {pkt(c[0]["_x"])} Punkte</span></a>')
    return (f'<section class="sec wrap" id="gefragt"><div class="sec-h"><div><h2>Gerade gefragt</h2><p>Bekannte Geräte und schnelle Wege nach Preis.</p></div></div>'
            f'<div class="uses">{"".join(cards)}</div><div class="ways">{"".join(ways)}</div></section>')

COMPASS = ('<svg class="compass" viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="57" fill="var(--card)" stroke="var(--line-2)" stroke-width="2"/>'
           '<circle cx="60" cy="60" r="49" fill="none" stroke="#1f5eff" stroke-opacity=".35" stroke-width="5" stroke-dasharray="1.2 11.63" stroke-dashoffset=".6"/>'
           '<g class="needle"><path d="M60 18l9 42H51z" fill="#1f5eff"/><path d="M60 102l9-42H51z" fill="#c9d0db"/></g><circle cx="60" cy="60" r="5" fill="var(--card)" stroke="var(--ink)" stroke-width="2.5"/></svg>')

def build_home():
    total = f"{sum(len(g['products']) for g in GROUPS):,}".replace(",", ".")
    tiles = "".join(
        f'<a class="tile" href="/{s["id"]}/">{sec_art(s["id"])}<span class="tx"><b>{e(s["n"])}</b><span>{e(s.get("d",""))}</span>'
        f'<span class="cnt">{sum(len(g["products"]) for g in groups_of(s["id"]))} Geräte →</span></span></a>' for s in DATA["sections"])
    picks = []
    for gid in ("handys", "in-ear", "over-ear", "laptops", "tablets", "watches", "tvs", "consoles"):
        g = GBYID.get(gid)
        if g and g["_firm"]: picks.append(product_card(g, g["_firm"][0], cat=True, rank=False, top=True, home=True))
    hg = GBYID["handys"]; hp = hg["_top"][0]
    nh = news_list()
    body = f"""<section class="hero-home"><div class="wrap hh"><div><p class="kicker">Unabhängige Ranglisten {data_year(*GROUPS)}</p>
<h1>Finde das Gerät, das <em>wirklich</em> zu dir passt.</h1>
<p class="lead">{total} Geräte im Vergleich: Handys, Kopfhörer, Laptops, Fernseher und mehr, bewertet nach einer festen Formel. Die Wertung besteht aus Messwerten, Testurteilen und markierten Schätzungen. {"Provisionen spielen keine Rolle." if TAG else "Es gibt keine Werbung und keine Provisionen."}</p>
<div class="actions"><a class="btn" href="/app/#test">Persönliche Empfehlung holen</a><a class="btn ghost" href="#kategorien">Ranglisten ansehen</a></div>
<ul class="trust"><li>Offener Rechenweg</li><li>Preise mit Quelle und Datum</li><li>Ohne Werbebanner</li></ul></div>
<a class="spot" href="{hp['_url']}"><span class="lbl">{top_label(hg)}: Handys</span>{spinner(hg, hp, loop=True)}<span class="spin-hint">{DRAG} Ziehen zum Drehen</span><b>{e(hp['_full'])}</b><span class="meta">{sc(hp)} {price_home(hp)}</span>{f'<span class="tietx">{tie_text(hg)}</span>' if hg["_tie"] else ""}</a></div></section>
{home_asked()}
<section class="sec wrap" id="kategorien"><div class="sec-h"><div><h2>Alle Bereiche</h2><p>Wähle aus, was du suchst. Jeder Bereich hat eigene Ranglisten.</p></div></div><div class="tiles">{tiles}</div></section>
<section class="sec wrap"><div class="sec-h"><div><h2>An der Spitze</h2><p>Platz 1 in den beliebtesten Ranglisten. Liegt Platz 2 weniger als 1 Punkt dahinter, gilt das als Gleichstand. Geräte mit vorläufiger Wertung stehen hier nicht.</p></div><a class="more" href="/vergleich/">Alle Vergleiche</a></div><div class="grid">{''.join(picks)}</div></section>
<section class="sec wrap"><div class="sec-h"><div><h2>So funktioniert der Kompass</h2></div></div><div class="steps">
<div class="step"><i>1</i><h3>Feste Formel</h3><p>Jede Rangliste hat feste Kategorien und Gewichte. Gibt es eine Formel, wird jeder Messwert gleich in Punkte umgerechnet. Eigene Labortests machen wir nicht.</p></div>
<div class="step"><i>2</i><h3>Offene Datenlage</h3><p>Neben jeder Punktzahl steht, wie viel aus Messwerten, Testurteilen und Schätzungen kommt. Ist zu viel geschätzt oder ohne verlinkten Test, heißt die Wertung „vorläufig“ und bekommt keinen festen Platz.</p></div>
<div class="step"><i>3</i><h3>Deine Wahl</h3><p>Im Berater sagst du, was dir wichtig ist und was es kosten darf. Du bekommst drei passende Geräte mit Begründung.</p></div></div></section>
{('<section class="sec wrap" id="news"><div class="sec-h"><div><h2>News und Termine</h2><p>Was bald kommt und was gerade vorgestellt wurde.</p></div></div>' + nh + '</section>') if nh else ''}
<section class="sec wrap"><div class="band"><div><h2>Unsicher, was du brauchst?</h2><p>Beantworte ein paar kurze Fragen und bekomm drei passende Geräte mit Begründung. Dauert etwa zwei Minuten.</p></div><div class="band-r">{COMPASS}<a class="btn" href="/app/#test">Berater starten</a></div></div></section>
<div class="wrap">{DISCLOSURE}</div>"""
    page("/", f"{CFG['site_name']}: unabhängige Geräte-Ranglisten {data_year(*GROUPS)}",
         f"{total} Geräte mit offener Formel bewertet: die besten Handys, Kopfhörer, Laptops, Fernseher und mehr im Vergleich. Aktuelle Preise, ehrliche Wertung.",
         body, jsonld={"@context": "https://schema.org", "@type": "WebSite", "name": CFG["site_name"], "url": DOMAIN + "/"})

# ---------- TikTok ----------
def alt_card(g, p, label):
    return (f'<a class="alt" href="{p["_url"]}">{pic(g, p)}<span><small>{label} · {rank_text(g, p)}</small><b>{e(p["_full"])}</b>'
            f'<small>{e(p.get("s", ""))}</small><span>{price_line(p)}</span></span>{sc(p)}</a>')

def build_tiktok():
    items, seen = [], {it["id"] for it in TIKTOK}  # diese Kennungen trägt schon die Karte selbst
    for it in TIKTOK:
        g = GBYID[it["group"]]
        p = next(x for x in g["products"] if x["n"] == it["product"])
        vids = "".join(f'<span class="vtag"{"" if v in seen or seen.add(v) else f' id="{e(v)}"'}>Video {e(v[1:])}</span>' for v in it.get("videos", []))  # Sprungziel nur beim ersten Gerät eines Videos
        use = next((o for o in g["_emp"] if o["p"] is p), None)
        use_h = f'<p class="tip"><b>Tipp im Kompass: {e(" · ".join(use["fuer"]))}.</b> {e(" ".join(use["text"]))}</p>' if use else ""
        # Schwächer platziert als die Besten: ehrlich sagen, warum es trotzdem gezeigt wird, und die beste Alternative nennen
        honest = ""
        if is_gone(p):
            alt = next((x for x in g["_firm"] or g["_order"] if not is_gone(x)), None)
            honest = f'<div class="tiebox"><b>{gone_label(p)}</b><span>{e(p["_full"])} {gone_text(p)}.</span></div>' + (alt_card(g, alt, "Bestes lieferbares Gerät") if alt else "")
        elif it.get("trotzdem") and p not in g["_tie"] and p["_rank"] != 1:
            alt = [x for x in (g["_tie"] or g["_firm"] or g["_order"]) if not is_gone(x)][0]
            cheap = min((x for x in g["products"] if not is_gone(x)), key=lambda x: x["mp"]) is p
            honest = (f'<div class="tiebox"><b>Ehrlich gesagt: {("nur " + rank_text(g, p, True)) if p["_rank"] else f"{pkt(p["_x"])} Punkte, vorläufige Wertung"}</b><span>{e(it["trotzdem"])}{" Es ist außerdem das günstigste Gerät der Liste." if cheap else ""}</span></div>'
                      + alt_card(g, alt, "Bestplatzierte Alternative" if alt["_rank"] == 1 else "Beste lieferbare Alternative"))
        items.append(f"""<article class="tk" id="{e(it['id'])}"><a href="{p['_url']}">{pic(g, p)}</a><div>{vids}<p class="kicker" style="margin:0 0 6px">{e(it['title'])}</p>
<h2><a href="{p['_url']}">{e(p['_full'])}</a></h2><div class="tkm">{sc(p)}{shares(p)}<span>{rank_text(g, p, True)} · {e(gtitle(g))}</span><span>{price_line(p)}</span></div>
<p>{e(it['why'])}</p>{honest}{use_h}{f'<p class="tip">{e(it["tip"])}</p>' if it.get('tip') else ''}{buy_buttons(p)}</div></article>""")
    body = f"""<div class="wrap"><header class="phead" style="grid-template-columns:1fr"><div><p class="kicker">Aus den TikTok-Videos</p><h1>Alles aus den Videos</h1><p class="lead">Jedes Produkt aus den TikToks an einem Ort, mit Wertung und Preis. Jedes steht auch in der Rangliste mit offener Wertung.</p></div></header>
<div class="tkl" style="margin-top:24px">{''.join(items)}</div>{DISCLOSURE}</div>"""
    page("/tiktok/", f"Aus den Videos | {CFG['site_name']}", "Die Produkte aus den Videos von Technik Kompass mit Wertung, Preis und Link.", body,
         crumbs=[("Start", "/"), ("Aus den Videos", "/tiktok/")])

# ---------- Suchindex ----------
def app_key(n):
    """Kurzname wie slug() in src/original.html, für Links in den freien Vergleich (/app/#c=…)."""
    n = "".join(c for c in unicodedata.normalize("NFD", n.lower()) if not 0x300 <= ord(c) <= 0x36f).replace("ß", "ss")
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", n))

def build_search():
    out = []
    for g in GROUPS:
        for p in g["_order"]:
            v = vis(g, p)
            out.append({"n": p["_full"], "g": gtitle(g), "u": p["_url"], "s": None if p["_dl"]["none"] else pkt(p["_x"]), "r": p["_rank"], "c": g["id"], "p": p.get("mp"), **({"k": k} if (k := app_key(p["n"])) != p["_slug"] else {}), **({"x": 1} if is_gone(p) else {}), **({"v": 1} if p["_prov"] else {"e": 1} if p["_est"] else {}),
                        "b": p.get("s", ""), **({"i": "/assets/" + v["img"]} if v else {})})
    out.sort(key=lambda x: -(x["s"] or 0))
    os.makedirs(os.path.join(DIST, "assets"), exist_ok=True)
    json.dump(out, open(os.path.join(DIST, "assets/search.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# ---------- Rechtliches und Methode ----------
# Texte aus DATA.learn, die Bedienelemente beschreiben, die es nur im Berater gibt
METHODE_TXT = {
    "Testurteil und ≈": "Gibt es keinen Messwert, zählt eine Einstufung nach Tests. Ist beim Gerät kein Test verlinkt, steht dort „Einstufung ohne verlinkten Test“. Ein „≈“ heißt: geschätzt.",
    "P/L-Punkte": "Wertung − 12 × log2(Preis ÷ mittlerer Preis der Liste), höchstens 30 Punkte Unterschied. Einfach gesagt: Doppelt so teuer kostet 12 Punkte, halb so teuer bringt 12. So sortieren auch die Ranglisten nach „Preis-Leistung“. Im Berater kannst du auf 6 oder 18 Punkte umstellen.",
}

def example_calc():
    """Beispielrechnung mit echten Zahlen: bestplatziertes Handy mit fester Wertung, immer auf dem Stand des Builds."""
    g = GBYID["handys"]; p = g["_top"][0]; C = g["_calc"]; sw = sum(C["w"]) or 1
    ci = max(range(len(C["w"])), key=lambda i: (any(s["k"] == "m" and not s.get("e") for s in p["_calc"][i]["s"]), C["w"][i]))
    cat, r = C["cats"][ci], p["_calc"][ci]
    (sn, _), s = next(((x, y) for x, y in zip(cat["subs"], r["s"]) if y["k"] == "m" and not y.get("e")), (cat["subs"][0], r["s"][0]))
    ws = sum(w for _, w in cat["subs"]) or 1
    parts = " + ".join(f'{num(x["v"])} × {de(w / ws * 100)} %' for (_, w), x in zip(cat["subs"], r["s"]) if w)
    rows = "".join(f'<tr><th scope="row">{e(c["n"])}</th><td class="n">{num(x["r"], 2)}</td><td class="n">{de(w / sw * 100)} %</td><td class="n">{num(x["r"] * w / sw * 10, 2)}</td></tr>' for c, x, w in zip(C["cats"], p["_calc"], C["w"]))
    step1 = f'<b>{e(sn)}</b>: {e(s["txt"])} Messpunkte.' if s["k"] == "m" else f'<b>{e(sn)}</b>: {num(s["v"])} Messpunkte.'
    market = (f' Das beste Gerät der Klasse kommt auf {num(cat["best"], 2)}. Der Abstand zählt mal {num(cat["kk"], 2)}: 10 − ({num(cat["best"], 2)} − {num(r["raw"], 2)}) × {num(cat["kk"], 2)} = <b>{num(r["r"], 2)}</b>.'
              if cat["best"] is not None and 10 - (cat["best"] - r["raw"]) * cat["kk"] >= 4 else f' Nach dem Marktvergleich sind das <b>{num(r["r"], 2)}</b> von 10.')
    return (f'<section class="sec wrap"><h2>Beispiel: {e(p["_full"])}</h2><ol class="notes ex"><li>{step1}</li>'
            f'<li><b>{e(cat["n"])}</b>, alle Unterpunkte mit Gewicht: {parts} = {num(r["raw"], 2)}.{market}</li>'
            f'<li>Alle Kategorien zusammen ergeben die Wertung:</li></ol>'
            f'<div class="tbox" tabindex="0" role="region" aria-label="Tabelle, seitlich scrollbar"><table class="cmp"><thead><tr><th>Kriterium</th><th class="n">Punkte</th><th class="n">Gewicht</th><th class="n">Anteil</th></tr></thead><tbody>{rows}'
            f'<tr><th scope="row">Gesamt</th><td></td><td></td><td class="n"><b>{num(p["_x"], 2)}</b></td></tr></tbody></table></div>'
            f'<p class="small muted">Gerechnet wird ungerundet, deshalb kann die letzte Stelle abweichen. <a href="{p["_url"]}#wertung">Ganzer Rechenweg</a></p></section>')

def build_legal():
    im = CFG["impressum"]
    page("/impressum/", f"Impressum | {CFG['site_name']}", "Impressum des Technik Kompass.", f"""<div class="wrap prose"><h1>Impressum</h1>
<h2>Angaben gemäß § 5 DDG</h2><p>{e(im['name'])}<br>{e(im['street'])}<br>{e(im['city'])}</p>
<h2>Kontakt</h2><p>E-Mail: {e(im['email'])}{('<br>Telefon: ' + e(im['phone'])) if im.get('phone') else ''}</p>
<h2>Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV</h2><p>{e(im['name'])}, Anschrift wie oben</p>
<h2>Verbraucherstreitbeilegung</h2><p>Ich bin nicht bereit und nicht verpflichtet, an Streitbeilegungsverfahren vor einer Verbraucherschlichtungsstelle teilzunehmen.</p>
<h2>Haftung für Links</h2><p>Diese Seite enthält Links zu externen Websites. Auf deren Inhalte habe ich keinen Einfluss, dafür ist der jeweilige Anbieter verantwortlich. Werden mir Rechtsverstöße bekannt, entferne ich solche Links umgehend.</p></div>""",
         crumbs=[("Start", "/"), ("Impressum", "/impressum/")])
    # Aussagen zu Partner-Links nur, wenn es welche gibt (amazon_tag in config.json)
    partner = """<h2>4. Partner-Links</h2><p>Links mit * führen zu Partnerprogrammen wie dem Amazon-Partnerprogramm oder Awin. Erst wenn du einen solchen Link anklickst, setzt der Shop auf seiner eigenen Seite Cookies, um den Kauf zuzuordnen. Dafür ist der jeweilige Shop verantwortlich, Details stehen in dessen Datenschutzerklärung. Auf dieser Seite selbst werden dafür keine Daten erhoben.</p>""" if TAG else ""
    n0 = 5 if TAG else 4
    page("/datenschutz/", f"Datenschutz | {CFG['site_name']}", "Datenschutzerklärung des Technik Kompass.", f"""<div class="wrap prose"><h1>Datenschutzerklärung</h1>
<p>Kurz gesagt: Diese Seite setzt keine Cookies, nutzt kein Google Analytics und keine Werbe-Tracker. Es gibt keine Anmeldung und kein Kontaktformular.</p>
<h2>1. Verantwortlicher</h2><p>{e(im['name'])}, {e(im['street'])}, {e(im['city'])}, E-Mail: {e(im['email'])}</p>
<h2>2. Hosting</h2><p>Die Seite wird bei GitHub Pages (GitHub Inc., USA) gehostet. Beim Aufruf verarbeitet der Anbieter technisch notwendige Daten wie IP-Adresse, Datum und Uhrzeit, aufgerufene Seite und Browser-Typ, um die Seite auszuliefern und vor Angriffen zu schützen. Rechtsgrundlage ist Art. 6 Abs. 1 lit. f DSGVO (berechtigtes Interesse an einer sicheren, funktionierenden Website). Der Anbieter ist unter dem EU-US Data Privacy Framework zertifiziert.</p>
<h2>3. Besucherstatistik</h2><p>{'Ich nutze Cloudflare Web Analytics (Cloudflare Inc., USA). Beim Seitenaufruf lädt dein Browser ein kleines Skript von Cloudflare, das zählt, welche Seite wie oft aufgerufen wird und wie schnell sie lädt. Das Tool setzt keine Cookies, nutzt keinen Local Storage und erstellt keine Profile; dabei wird technisch deine IP-Adresse an Cloudflare übertragen, aber laut Cloudflare nicht für die Statistik gespeichert. Rechtsgrundlage ist Art. 6 Abs. 1 lit. f DSGVO (berechtigtes Interesse, die Seite zu verbessern). Cloudflare ist unter dem EU-US Data Privacy Framework zertifiziert.' if CF_TOKEN else 'Diese Seite nutzt derzeit keine Besucherstatistik.'}</p>
{partner}
<h2>{n0}. Lokaler Speicher im Berater</h2><p>Der interaktive Berater unter /app/ speichert Einstellungen wie deine Merkliste nur in deinem eigenen Browser (Local Storage). Diese Daten verlassen dein Gerät nicht und lassen sich jederzeit über die Browser-Einstellungen löschen. Deine Antworten im Berater bleiben nur bis zum Schließen des Tabs gespeichert (Session Storage) und verlassen dein Gerät nicht. Deine Wahl für hell oder dunkel wird auf der ganzen Website nur in deinem Browser gespeichert (Local Storage).</p>
<h2>{n0 + 1}. Deine Rechte</h2><p>Du hast das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch (Art. 15 bis 21 DSGVO). Schreib dazu einfach an die oben genannte E-Mail-Adresse. Außerdem kannst du dich bei einer Datenschutz-Aufsichtsbehörde beschweren.</p>
<p class="muted small">Stand: {e(CFG['updated'])}</p></div>""", crumbs=[("Start", "/"), ("Datenschutz", "/datenschutz/")])
    page("/ueber/", f"Über den Kompass | {CFG['site_name']}", "Wer hinter dem Technik Kompass steht, wie oft die Daten aktualisiert werden und wo du Fehler melden kannst.", f"""<div class="wrap prose"><h1>Über den Kompass</h1>
<p>Hallo, ich bin Ben. Ich betreibe den Technik Kompass, weil die Suche nach dem richtigen Gerät oft in zehn offenen Tabs endet. Hier siehst du auf einer Seite, welches Gerät zu dir passt und warum.</p>
<h2>Keine eigenen Tests</h2><p>Ich habe kein Labor und teste die Geräte nicht selbst. Die Punkte entstehen nach einer festen Formel aus Messwerten, Urteilen aus fremden Tests und markierten Schätzungen. Quellen und Rechenweg stehen bei jedem Gerät. <a href="/methode/">So wird bewertet</a></p>
<h2>Wie oft aktualisiert wird</h2><p>Mehrmals pro Woche werden Preise geprüft, neue Geräte ergänzt und Meldungen eingetragen. Der letzte Stand ist vom {e(CFG['updated'])}. An jedem Preis steht sein eigenes Datum. Ist er älter als 30 Tage, wird er als veraltet markiert.</p>
<h2>Hilfe durch KI</h2><p>Recherche, Texte und Programmierung entstehen mit Hilfe von KI. Dabei können Fehler passieren. Darum gilt: Jede Zahl braucht eine Quelle, sonst ist sie als Schätzung markiert oder bleibt leer. Vor jeder Veröffentlichung läuft außerdem eine automatische Prüfung über alle Seiten.</p>
<h2>Werbung</h2><p>{"Der Kompass finanziert sich über markierte Partner-Links. Auf die Punkte haben sie keinen Einfluss." if TAG else "Es gibt derzeit keine Werbung und keine Provisionen."} <a href="/werbung/">Mehr dazu</a></p>
<h2>Fehler gefunden?</h2><p>Dann schreib mir bitte, am besten mit dem Namen des Geräts und einem Link zur richtigen Angabe. Die E-Mail-Adresse steht im <a href="/impressum/">Impressum</a>.</p></div>""", crumbs=[("Start", "/"), ("Über den Kompass", "/ueber/")])
    wt = "Werbung & Partner-Links" if TAG else "Werbung"
    wx = """<p>Der Technik Kompass ist kostenlos und ohne Werbebanner. Finanziert wird er über Partner-Links. Sie sind mit einem Sternchen (*) markiert.</p>
<p>Kaufst du nach einem Klick auf so einen Link etwas, bekommt der Technik Kompass vom Shop eine kleine Provision. Für dich ändert sich am Preis nichts.</p>
<p><b>Die Wertung hängt nie davon ab.</b> Alle Punkte kommen aus derselben festen Formel, egal ob es für ein Gerät einen Partner-Link gibt oder nicht. Den Rechenweg siehst du bei jedem Gerät.</p>""" if TAG else """<p>Der Technik Kompass ist kostenlos. Derzeit gibt es hier keine Werbung, keine Partner-Links und keine Provisionen.</p>
<p>Sollte sich das ändern, steht es auf dieser Seite, und jeder Partner-Link bekommt ein Sternchen (*).</p>
<p><b>Die Wertung hängt nie davon ab.</b> Alle Punkte kommen aus derselben festen Formel. Den Rechenweg siehst du bei jedem Gerät.</p>"""
    page("/werbung/", f"{wt} | {CFG['site_name']}", "Ob und wie der Technik Kompass Geld verdient.", f"""<div class="wrap prose"><h1>{e(wt)}</h1>
{wx}
{'<p>Als Amazon-Partner verdiene ich an qualifizierten Verkäufen.</p>' if TAG else ''}
<p>Die Links „Preise vergleichen“ führen zu idealo und sind keine Partner-Links.</p></div>""", crumbs=[("Start", "/"), ("Werbung", "/werbung/")])
    learn = "".join(f'<section class="sec wrap"><h2>{e(l["t"])}</h2><p class="lead">{e(l.get("x",""))}</p><ul class="notes">'
                    + "".join(f'<li><b>{e(i["t"])}</b>: {e(METHODE_TXT.get(i["t"], i.get("x","")))}</li>' for i in l.get("it", [])) + "</ul></section>"
                    for l in DATA.get("learn", [])[:4])
    page("/methode/", f"So wird bewertet | {CFG['site_name']}", "Wie der Technik Kompass aus Messwerten, Testurteilen und markierten Schätzungen Punkte macht: feste Formel, offener Rechenweg.",
         f'<div class="wrap"><header class="phead" style="grid-template-columns:1fr"><div><p class="kicker">Methode</p><h1>So wird bewertet</h1><p class="lead">Jede Rangliste hat feste Kategorien mit festen Gewichten. Messwerte werden immer nach derselben Formel in Punkte umgerechnet. Fehlt ein Messwert, zählt ein Testurteil; Schätzungen sind mit ≈ markiert. {HONEST} {PROV_RULE} Liegen Geräte weniger als 1 Punkt hinter Platz 1, gelten sie als gleichauf und keines steht allein auf Platz 1. Unser erster Platz heißt „Platz 1 im Kompass“. „Testsieger“ schreiben wir nur, wenn ein verlinkter fremder Test das Gerät so nennt. In der Sortierung nach Preis-Leistung stehen oben nur Geräte ab dem mittleren Punktwert ihrer Liste.</p></div></header></div>{example_calc()}{learn}',
         crumbs=[("Start", "/"), ("Methode", "/methode/")])
    page("/404.html", f"Seite nicht gefunden | {CFG['site_name']}", "Diese Seite gibt es nicht.",
         '<div class="wrap"><header class="phead" style="grid-template-columns:1fr"><div><p class="kicker">Fehler 404</p><h1>Seite nicht gefunden</h1><p class="lead">Vielleicht wurde das Gerät umbenannt. Nutze oben die Suche oder geh hier weiter:</p><div class="actions" style="margin-top:20px"><a class="btn" href="/">Zur Startseite</a><a class="btn ghost" href="/vergleich/">Vergleiche</a></div></div></header></div>', noindex=True)

# ---------- Ausgabe ----------
def main():
    if os.path.isdir(DIST): shutil.rmtree(DIST)
    os.makedirs(DIST)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(DIST, "assets"))
    for f in ("favicon.ico", "apple-touch-icon.png"): shutil.move(os.path.join(DIST, "assets", f), os.path.join(DIST, f))  # Browser suchen sie im Hauptordner
    # Interaktive Original-Seite als /app/
    app = open(os.path.join(ROOT, "src/original.html"), encoding="utf-8").read()
    app = app.replace('<meta charset=utf8>', f'<meta charset=utf8><meta name="robots" content="noindex"><link rel="canonical" href="{DOMAIN}/"><link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" href="/assets/icon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><script>try{{var t=JSON.parse(localStorage.getItem("tk-theme"));if(t==="dark"||t==="light")document.documentElement.setAttribute("data-theme",t)}}catch(e){{}}</script>', 1)
    app = app_shell.apply(app, DATA, CSS_V, HONEST, IMPORTS)
    i = app.rfind('</body>'); app = app[:i] + f'<script src="/assets/suche.js?v={CSS_V}" defer></script><script src="/assets/fx.js?v={CSS_V}" defer></script>' + app[i:]
    if CF_BEACON:
        i = app.rfind('</body>'); app = app[:i] + CF_BEACON + app[i:]
    app_lazy.write(app, os.path.join(DIST, "app"))
    # Dreh-Videos der Top-Handys (Kopie aus dem Artifact), sonst 404 unter /app/assets/video/
    vsrc = os.path.join(ROOT, "src/app-video")
    if os.path.isdir(vsrc):
        shutil.copytree(vsrc, os.path.join(DIST, "app/assets/video"))
    build_home()
    for s in DATA["sections"]: build_section(s)
    for g in GROUPS:
        build_group(g)
        for p in g["products"]: build_product(g, p)
        S = shown_pairs(g)
        for a, b in S: build_duel(g, a, b)
        for a, b in duel_pairs(g):  # übrige Paare bleiben erreichbar, werden aber nicht mehr verlinkt
            if not any(a is x and b is y for x, y in S): build_duel(g, a, b, rest=True)
    build_duel_index(); build_tiktok(); build_legal(); build_search()
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{e(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in SITEMAP) + "</urlset>\n"
    open(os.path.join(DIST, "sitemap.xml"), "w").write(sm)
    open(os.path.join(DIST, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n")
    open(os.path.join(DIST, ".nojekyll"), "w").write("")
    if "DEINE-DOMAIN" not in DOMAIN:
        open(os.path.join(DIST, "CNAME"), "w").write(DOMAIN.split("://", 1)[1] + "\n")
    veraltet.report(DATA, SCORES, TODAY, short=True)
    import pruefen
    if pruefen.run(sys.modules[__name__], DIST): raise SystemExit("Abbruch: Fehler aus tools/pruefen.py zuerst beheben, die Seite wird so nicht veröffentlicht.")
    print(f"{len(SITEMAP)} Seiten gebaut, Partner-Tag {'aktiv' if TAG else 'noch leer'}")

if __name__ == "__main__":
    main()
