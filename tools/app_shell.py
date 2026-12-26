"""Passt den Berater (/app/) beim Bauen an die Hauptseite an.

src/original.html bleibt unverändert, weil der Pflegelauf sie aus dem Artifact kopiert.
Jede Ersetzung sucht eine exakte Stelle. Fehlt sie, bricht der Build ab, statt still die alte Fassung auszuliefern.
Reihenfolge: Kopfzeile, Farben und Schrift, Gleichstand, vergangene Termine, Datenlage und Preise, Berater, Texte.
"""
import json, re
import datenlage, veraltet
import app_regeln, app_wege
from app_berater import DATA_JS, LISTS, ADVISOR, WEB

TIE = "Gleichauf an der Spitze"
DATA_TAG = '<script type="application/json" id="ranking-data">'

HEADER_OLD_START = '<header class="bar">\n  <div class="bar-in">\n    <button class="logo"'
HEADER = '''<header class="bar">
  <div class="bar-in">
    <a class="logo" id="logo" href="/" aria-label="Technik Kompass, zur Hauptseite"><i><img src="/assets/icon.svg" width="20" height="20" alt=""></i><span>Technik Kompass</span></a>
    <div class="search"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><input id="q" type="search" placeholder="Gerät oder Marke suchen …" autocomplete="off" aria-label="Suche"><div class="results" id="results" hidden></div></div>
    <button class="testbtn" id="testbtn" type="button" aria-pressed="false">✦ Berater</button><button class="devbtn" id="devbtn" type="button" title="Meine Geräte"><span class="dot"></span><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="7" y="3" width="10" height="18" rx="2.5"/><path d="M11 18h2"/></svg><span id="devlabel">Meine Geräte</span></button>
  </div>
  <nav class="nav" id="nav" aria-label="Kategorien"></nav>
</header>'''

CSS = '''
/* ==== Technik Kompass: Marke der Hauptseite (aus tools/app_shell.py) ==== */
:root{
  --f:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",system-ui,sans-serif;--fd:var(--f);
  --bg:#fff;--card:#fff;--card-2:#eef1f6;--ink:#0d1526;--muted:#5d677a;--faint:#5d677a;--line:#e3e7ee;--edge:#e3e7ee;
  --blue:#1647c4;--btn:#1f5eff;--btn-h:#1647c4;--blue-soft:#eef3ff;--best:#eef3ff;--hdr:rgba(255,255,255,.9);--glass-line:#e3e7ee;
  --a1:#08703d;--a2:#3f6e0a;--a3:#8a5200;--a4:#b02e25;--t1:#08703d;--t2:#3f6e0a;--t3:#8a5200;--t4:#b02e25;--track:#eef1f6;--err:#b42318;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){__DARK__}}
:root[data-theme="dark"]{__DARK__}
.bar-in,nav.nav,.wrap{max-width:1200px}
.bar-in{padding:0 24px;height:64px;gap:20px;flex-wrap:nowrap}
a.logo{gap:10px;font-weight:700;font-size:19px;letter-spacing:-.02em;white-space:nowrap;text-decoration:none;flex:none}
a.logo:hover{text-decoration:none;color:var(--ink)}
a.logo i{display:grid;place-items:center;width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,#1f5eff,#5b8cff 60%,#00b3a4);box-shadow:0 4px 12px -4px rgba(31,94,255,.6)}
a.logo i img{display:block;filter:brightness(0) invert(1)}
.dz-scrolled a.logo{transform:none}
.bar-in .search{max-width:520px}
.bar-in .search input{height:44px;border:1px solid var(--line);border-radius:999px;padding:0 16px 0 44px;font-size:15px}
.bar-in .search input:focus{border-color:var(--blue);box-shadow:0 0 0 4px var(--blue-soft)}
.bar-in .search svg{left:16px}
.testbtn{height:44px;padding:0 18px;font-size:15px;font-weight:600;background:var(--btn);color:#fff;flex:none}
.testbtn:hover{background:var(--btn-h)}
.testbtn[aria-pressed="true"]{background:var(--btn);color:#fff}
.vt[aria-selected="true"]{opacity:1;font-weight:600;color:var(--ink)}
.rr .rk{text-align:center}
.devbtn{height:44px;min-width:0}
.devbtn svg{display:none;flex:none}
nav.nav{padding:0 24px;border-top:1px solid var(--line);max-width:none}
@media (min-width:1200px){nav.nav{padding:0 calc((100% - 1152px)/2)}}
.nl{font-size:14.5px;font-weight:500;padding:11px 12px}
.nl[aria-current="true"]{color:var(--blue)}
.nbar{background:var(--blue)}
.nlx{margin-left:auto;padding:11px 12px;font-size:14.5px;font-weight:600;white-space:nowrap}
h1{font-weight:750;letter-spacing:-.035em}h2,h3{letter-spacing:-.02em}
.swipehint2{opacity:1!important}.xpi{background:var(--btn)!important;color:#fff!important}.rr .rk{color:var(--ink)!important}
.st-past{background:var(--card-2);color:var(--muted)}
.dlx{display:block;margin-top:2px;font-size:12px;line-height:1.4;color:var(--muted);font-weight:400}.dlx i{font-style:normal;white-space:nowrap}.dlx i:not(:last-child)::after{content:"·";margin-left:4px}.pod .dlx{white-space:normal}.rr .pold{white-space:normal}.rr .dlx i{display:block}.rr .dlx i:not(:last-child)::after{content:none}.dlx .g,.pvx{color:var(--a3)}.pvx{font-weight:600}
.rr .rk.pvr{font-size:12px;line-height:1.2;color:var(--muted)}.t5why{margin:10px 0 0;padding:10px 14px;border-radius:12px;background:var(--blue-soft);font-size:14.5px;line-height:1.5}
/* Farbtabelle vom 23.12.2026: weiße Karten mit Rand, Blau nur für Hauptbutton und Links */
.search input,.devbtn,.thbtn,.btn.ghost,.hero-s,.card,.vtabs,.pod,.chip,.panel,.rlist,.mcard,.tbox,details.acc,.use,.adv,.dtabs,.pd-hero,.pricebox,.spec,.mv .it,.opt,.qc,.winner,.mini,.pu,.howto div,.nx,details.ng,.nw,.needs,.pkg,.hkg details,.cmpw,.lin,.dqbox,.amp,.alb,.extl,.accr,.fyou.empty,.fyc,.fdbox,.fdres,.aa,.expr,.wl,.mg,.mgm,.t5,.blc,.mgt,.pd-hero2,.d6,.szw,.drop,.cal,.deph>div,.vidr,.pollc,.pollnew,.lrc,.lraz,.altr,.pkc,.plr,.dqd2,.cyr div,footer .about,.empty,.note,.an{border:1px solid var(--line)}
.results button:hover,.results button.sel,.cbo:hover,.cbo.sel,.mgt:hover{background:var(--card-2)}
.pkg-emp{border:2px solid var(--btn);background:var(--card);box-shadow:none}
.btn:hover{background:var(--btn-h)}.btn.ghost:hover{background:var(--card-2)}
main p a,main li a,main .note a,.db p a,.db li a,footer a,.lderr a{text-decoration:underline;text-underline-offset:2px}.nlx,a.logo{text-decoration:none}
.nl[aria-current="true"]{color:var(--ink)}.nbar{background:var(--ink)}
.pvw{margin:10px 0 0;border-color:var(--a3)}.pvw b{color:var(--a3)}.rr.pvh{display:none}
.rr .dlx,.rr .dlx i{white-space:normal;overflow-wrap:anywhere}.rr .nm,.blp .nm{white-space:normal;overflow:visible;text-overflow:clip}.pkg-ob{color:var(--a4)}
.pod .dlx i{white-space:normal}.pod{min-width:0}.pod .seal,.rr .seal{white-space:normal}.rr .cell .cl{white-space:normal;overflow:visible;text-overflow:clip;overflow-wrap:anywhere}small{font-size:max(12px,.8333em)}.devbtn{max-width:none}@media (min-width:761px){#devlabel{overflow:visible}.bar-in .search{min-width:120px}}
@media (max-width:400px){.bbar{padding-left:4px;padding-right:4px}.bn{min-width:0;padding-left:0;padding-right:0;letter-spacing:-.01em}}
.pvn{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;font-size:14.5px;color:var(--muted)}
.tkload{position:fixed;left:50%;bottom:calc(84px + env(safe-area-inset-bottom,0px));transform:translate(-50%,20px);z-index:80;max-width:calc(100vw - 32px);padding:10px 18px;border-radius:14px;background:var(--ink);color:var(--bg);font-size:14.5px;opacity:0;visibility:hidden;transition:opacity .2s,transform .2s,visibility .2s}.tkload.on{opacity:1;visibility:visible;transform:translate(-50%,0)}
.tkload.err{background:var(--card);color:var(--err);border:1px solid var(--err)}.lderr{color:var(--err);font-size:16px}
.wait{opacity:.6;cursor:progress}
.nurvor{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.hlpb{display:block;width:100%;text-align:left;margin-top:8px;padding:12px 14px;min-height:48px;border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--ink);font:inherit;cursor:pointer}.hlpb:hover{background:var(--card-2)}.hlpb b{display:block}.hlpb span{display:block;margin-top:2px;font-size:14px;color:var(--muted)}.hlp{border-color:var(--btn)}
/* Platz freihalten, damit beim Laden nichts springt */
main{min-height:100vh}nav.nav{min-height:46px}.ldw{display:grid;place-items:center;align-content:center;gap:14px;min-height:60vh;color:var(--muted)}.ldw span{width:28px;height:28px;border-radius:50%;border:3px solid var(--line);border-top-color:var(--btn);animation:ldw 1s linear infinite}@keyframes ldw{to{transform:rotate(1turn)}}@media (prefers-reduced-motion:reduce){.ldw span{animation:none}}
.oldx,.impx,.ovx,.vkx{display:block;font-size:12px;font-weight:500;color:var(--muted)}.impx{color:var(--a3)}.ovx{color:var(--a4)}
.tieb b{display:block}.tieb .tn{display:block;margin-top:2px;color:var(--ink)}
@media (max-width:760px){
  .bar-in{padding:0 16px;gap:10px;height:60px}
  a.logo{font-size:17px;gap:8px}
  .testbtn{display:none}
  .bar-in .search{min-width:0}.bar-in .search input{padding:0 10px 0 36px;height:42px;font-size:16px}.bar-in .search svg{left:12px}
  .devbtn{width:42px;height:42px;padding:0;justify-content:center;position:relative;flex:none}
  .devbtn svg{display:block}.devbtn #devlabel{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
  .devbtn .dot{position:absolute;right:6px;top:6px;display:none}.devbtn.on .dot{display:block}
}
'''
DARK = ('--bg:#0a0f1a;--card:#131b2b;--card-2:#1d2740;--surf:#1d2740;--sheet:#131b2b;--ink:#f3f6fb;--muted:#a9b4c8;--faint:#8f9bb1;'
        '--line:#26314a;--edge:#26314a;--blue:#9dbbff;--btn:#1f5eff;--btn-h:#1647c4;--blue-soft:#14264f;--best:#14264f;--hdr:rgba(10,15,26,.88);'
        '--glass-line:#26314a;--track:#26314a;--a1:#34c98a;--a2:#9ccc5a;--a3:#f0b04a;--a4:#ff8a80;--t1:#34c98a;--t2:#9ccc5a;--t3:#f0b04a;--t4:#ff8a80;--err:#ff9b8f')

# Gleichstand: unter 1 Punkt Abstand gibt es keinen alleinigen Testsieger
SEAL_OLD = 'put(w,g.cats.some((c,ci)=>isEst(g,ci,w))?"Testsieger (vorläufig)":R.tot[w]-second<1?"Testsieger (knapp)":"Testsieger")}put(top(plScores(g,R.tot)),"Preis-Leistungs-Sieger");'
SEAL_NEW = ('const buy=av.filter(i=>!goneP(g.products[i]));const pl=plScores(g,R.tot);if(R.tot[w]-second<1)av.filter(i=>R.tot[w]-R.tot[i]<1).forEach(i=>put(i,"' + TIE + '"));'
            'else if(w>=0){put(w,goneP(g.products[w])?"Platz 1, nicht lieferbar":linkedT(g,w)?"Testsieger":"Platz 1");if(goneP(g.products[w])&&buy.length)put(buy.reduce((b,i)=>R.tot[i]>R.tot[b]?i:b),"Bestes lieferbares Gerät")}'
            'put(buy.length?buy.reduce((b,i)=>pl[i]>pl[b]?i:b):-1,"Preis-Leistungs-Sieger")}')

TIEBOX_OLD = ('te.innerHTML=tieSet.size?`<b>≈ Praktisch gleichauf:</b> Die ersten ${tieSet.size+1} trennt weniger als 1 Punkt (Messunsicherheit). '
              'Entscheide nach deinem Schwerpunkt.`:""')
TIEBOX_NEW = ('te.classList.add("tieb");te.innerHTML=tieSet.size?(()=>{const T=[lead,...tieSet];const N=T.filter(i=>priceOf(g.products[i])!=null&&!oldP(g.products[i]));const c=(N.length>1?N:[]).sort((a,b)=>priceOf(g.products[a])-priceOf(g.products[b]))[0];'
              'return `<b>≈ ' + TIE + '</b><span class="tn">${T.map(i=>esc(g.products[i].n)).join(", ")}</span>Weniger als 1 Punkt Abstand, das liegt innerhalb der Messunsicherheit.'
              '${c!=null?` Preis-Tipp: <b style="display:inline">${esc(g.products[c].n)}</b> für ca. ${eur(priceOf(g.products[c]))}${isImp(g,c)?" (Import, geschätzt)":g.products[c].uvp&&g.products[c].mp>g.products[c].uvp*1.01?" (über UVP)":""}.`:" Kein Preis-Tipp: Dafür fehlen Preise, die höchstens 30 Tage alt sind."}`})():""')

BUY_OLD = 'if(nx.st==="neu"){up(1);why.push(`Der Nachfolger'
BUY_NEW = 'if(nx.st==="vorbei")why.push(`${nx.n} war für ${nx.w} erwartet. Termin vorbei, Ergebnis offen.`);\n    else if(nx.st==="neu"){up(1);why.push(`Der Nachfolger'


def apply(app, DATA, css_v, honest, imports):
    def sub(old, new, count=1):
        nonlocal app
        n = app.count(old)
        if n != count:
            raise SystemExit(f"app_shell.py: Stelle {n}-mal statt {count}-mal in src/original.html gefunden, bitte anpassen: {old[:90]!r}")
        app = app.replace(old, new)

    # Kopfzeile
    a = app.find(HEADER_OLD_START); b = app.find("</header>", a)
    if a < 0 or b < 0: raise SystemExit("app_shell.py: Kopfzeile in src/original.html nicht gefunden")
    app = app[:a] + HEADER + app[b + 9:]
    sub('  $("#logo").addEventListener("click",()=>{closeMega();go("start",true)});\n', '')
    sub('const items=[["cmp","Vergleich"],["fav","Merkliste"],["news","News"]];', 'const items=[["start","Übersicht"],["cmp","Vergleich"],["fav","Merkliste"],["news","News"]];')
    sub('stroke-width="2" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>`;\n  $("#bbar")', 'stroke-width="2" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button><a class="nlx" href="/">Zu den Ranglisten →</a>`;\n  $("#bbar")')

    # Farben und Schrift
    h = app.find('<style id="tk-style">'); i = app.find("</style>", h)
    # Schrift mindestens 12 px, Flächen im Blau des Hauptbuttons (das Link-Blau ist im Dunkelmodus zu hell für weiße Schrift)
    css = re.sub(r"font-size:(?:8|9|10|11)(?:\.\d+)?px", "font-size:12px", app[h:i])
    # Graue Flächen des Dunkelmodus in den Farben der Hauptseite
    for old, new in {"#1c1c1e": "#131b2b", "#161617": "#131b2b", "#1d1d22": "#131b2b", "#2c2c2e": "#1d2740", "#232326": "#1d2740", "#3a3a3c": "#26314a", "#35353c": "#26314a", "#38383a": "#26314a"}.items():
        css = css.replace(old, new)
    app = app[:h] + css.replace("background:var(--blue)", "background:var(--btn)") + app[i:]
    i = app.find("</style>", h)
    app = app[:i] + CSS.replace("__DARK__", DARK) + app[i:]

    # Farbe der Browserleiste, Beschreibung mit höchstens 160 Zeichen
    sub('<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">', '<meta name="theme-color" content="#0a0f1a" media="(prefers-color-scheme: dark)">')
    app = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="Beantworte ein paar kurze Fragen und bekomm drei passende Geräte mit Begründung, Preis und offenem Rechenweg.">', app, count=1)

    # Gleichstand
    sub(SEAL_OLD, SEAL_NEW)
    sub('.slice(0,4):[]);\n  {const te=$("#tie")', ':[]);\n  {const te=$("#tie")')
    sub(TIEBOX_OLD, TIEBOX_NEW)
    sub('const lab=k==="all"?(gid==="handys"?"Bestes Handy":"Testsieger"):pf.n;',
        f'const lab=k==="all"?(ord.length>1&&key[ord[0]]-key[ord[1]]<1?"{TIE}":goneP(g.products[ord[0]])?"Platz 1, nicht lieferbar":linkedT(g,ord[0])?"Testsieger":"Platz 1"):pf.n;')
    sub('/^Testsieger/i.test(t)||/^Gesamt$/i', f'/^(Testsieger|{TIE})/i.test(t)||/^Gesamt$/i')
    sub('title:/^Testsieger/i.test(t)?"Testsieger":"Gesamtwertung",seal:/^Testsieger/i.test(t)', f'title:/^Testsieger/i.test(t)?"Testsieger":/^{TIE}/i.test(t)?"{TIE}":"Gesamtwertung",seal:/^(Testsieger|{TIE})/i.test(t)')
    sub('`„Testsieger“ heißt: Platz 1 in der normalen Gesamtwertung aller ${n} ${esc(g.title)}. `',
        f'(res.title==="{TIE}"?`„{TIE}“ heißt: weniger als 1 Punkt Abstand zu Platz 1 in der normalen Gesamtwertung aller ${{n}} ${{esc(g.title)}}. Das liegt innerhalb der Messunsicherheit. `'
        ':`„Testsieger“ heißt: Platz 1 mit mindestens 1 Punkt Vorsprung in der normalen Gesamtwertung aller ${n} ${esc(g.title)}. `)')
    sub('<span class="spk">Aktuell auf Platz 1 der Handys</span>', f'<span class="spk">${{(sealsOf(g)[i]||[]).includes("{TIE}")?"{TIE}: Handys":"Aktuell auf Platz 1 der Handys"}}</span>')

    # Vergangene Termine: Enddatum mitgeben, der Browser prüft gegen das heutige Datum
    end = {n["id"]: d for n in DATA.get("news", []) if (d := veraltet.news_end_iso(n))}
    nxt = {}
    for g in DATA["groups"]:
        for p in g["products"]:
            x = (p.get("lin") or {}).get("next")
            d = veraltet.news_end_iso(x) if x else None
            if d: nxt[g["id"] + "|" + p["n"]] = d
    sub('const DATA=JSON.parse(document.getElementById("ranking-data").textContent);',
        'const DATA=JSON.parse(document.getElementById("ranking-data").textContent);\n'
        'const TODAY_L=(()=>{const d=new Date();return new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10)})();\n'
        'const prepN=L=>L.forEach(n=>{if(n.ende&&n.ende<TODAY_L)n.st="vorbei"});\n'
        'const prepG=L=>L.forEach(g=>g.products.forEach(p=>{const x=p.lin&&p.lin.next;if(x&&x.ende&&x.ende<TODAY_L)x.st="vorbei"}));\n'
        'prepN(DATA.news||[]);prepG(DATA.groups);')
    sub('geruecht:["Gerücht","st-ger"]};', f'geruecht:["Gerücht","st-ger"],vorbei:["{veraltet.PAST}","st-past"]}};')
    sub('all.filter(n=>n.st!=="neu"&&(', 'all.filter(n=>n.st!=="neu"&&n.st!=="vorbei"&&(')
    sub('rest.filter(n=>!r(n))],', 'rest.filter(n=>!r(n)&&n.st!=="vorbei")],')
    sub('["ger","Gerüchte","Noch nicht vom Hersteller bestätigt",[...up,...rest].filter(r)]]}',
        f'["ger","Gerüchte","Noch nicht vom Hersteller bestätigt",[...up,...rest].filter(r)],\n  ["past","{veraltet.PAST}","Angekündigt, aber noch nicht bestätigt",rest.filter(n=>n.st==="vorbei")]]}}')
    sub(BUY_OLD, BUY_NEW)

    # Datenlage und Preise: Anteile in Gerätereihenfolge, Import-Geräte mit geschätztem Endpreis
    dl = {g["id"]: [[*p["_dl"]["pct"][:3], int(p["_dl"]["prov"]), int(p["_dl"]["unk"]), [g["_cats"].index(c) for c in p["_dl"]["full"]], p["_dl"]["pct"][3], int(p["_dl"]["linked"]), int(p["_dl"]["none"])] for p in g["products"]] for g in DATA["groups"]}
    why = {g["id"] + "|" + p["n"]: datenlage.why_prov(p["_dl"]) for g in DATA["groups"] for p in g["products"] if p["_prov"]}
    sub('function avail(){return true}', DATA_JS)
    # Alles, was der Build berechnet, kommt in die Daten: Datenlage je Gerät (dl, dw), Importpreise, Enddaten (ende)
    a = app.index(DATA_TAG) + len(DATA_TAG); b = app.index("</script>", a)
    D = json.loads(app[a:b])
    for n in D.get("news", []):
        if n["id"] in end: n["ende"] = end[n["id"]]
    for g in D["groups"]:
        g["dl"] = dl[g["id"]]
        G = next(x for x in DATA["groups"] if x["id"] == g["id"])
        g["med"] = G["_med"]  # mittlerer Punktwert für „Preis-Leistung“
        g["uses"] = [[" · ".join(o["fuer"]), o["p"]["n"], " ".join(o["text"])] for o in G["_emp"]]  # berechnete Empfehlungen (tools/empfehlung.py)
        g["dw"] = {p["n"]: w for p in g["products"] if (w := why.get(g["id"] + "|" + p["n"]))}
        for p, q in zip(g["products"], G["products"]):
            if q["_full"] != p["n"]: p["vn"] = q["_full"]  # Name mit Marke, nur zum Anzeigen
            k = g["id"] + "|" + p["n"]
            p.update(imports.get(k, {}))
            if k in nxt: p["lin"]["next"]["ende"] = nxt[k]
    app = app[:a] + json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + app[b:]
    sub("const IMPX=1.25;", "const IMPX=1; /* Aufschlag steckt schon in mp, cfg und ph, siehe tools/datenlage.py */")
    for old, new in LISTS: sub(old, new)
    for old, new in ADVISOR: sub(old, new)

    # „Frei fragen“, Wunschliste, Abstimmungen und Erfahrungen brauchen Claude und laufen auf der Website nicht
    sub('["wish","Wünsche","Geräte für den Kompass vorschlagen"],', '')
    sub(',["umfrage","Abstimmen","Freunde entscheiden lassen"]);', ');')
    sub('["finder","Selbst filtern"],["ask","Frei fragen"]]', '["finder","Selbst filtern"]]')
    # Reiter: aria-selected statt aria-pressed
    sub('role="tab" data-hub="${x[0]}" aria-pressed="${x[0]===v}"', 'role="tab" data-hub="${x[0]}" aria-selected="${x[0]===v}"')
    sub("""pillify(vw.querySelector(".hubt"),'.vt[aria-pressed="true"]',null)}""", """pillify(vw.querySelector(".hubt"),'.vt[aria-selected="true"]',null)}""")
    sub("""from:b.parentElement.querySelector('[aria-pressed="true"]')}""", """from:b.parentElement.querySelector('[aria-selected="true"]')}""")
    # Feste Wertungen zuerst, vorläufige darunter
    sub('sort((a,b)=>(ok[b]-ok[a])||(K[b]-K[a]));\n  const nc=g.cats.length;', 'sort((a,b)=>(ok[b]-ok[a])||(prov(g,a)-prov(g,b))||(K[b]-K[a]));\n  const nc=g.cats.length;')
    sub('"fav","cmp","finder","ask","wish","umfrage","erklaert",...', '"fav","cmp","finder","erklaert",...')
    sub('+(q.split(/\\s+/).length>=2||!hits.length?`<button type="button" data-ask="1">', '+(0?`<button type="button" data-ask="1">')
    sub('<button class="linkbtn small" type="button" id="ftwish">Gerät fehlt? Wunschliste</button>', '')
    sub('$("#ftwish").addEventListener("click",()=>go("wish",true))', '')
    sub('<button class="btn blue" type="button" id="cmpoll">Freunde abstimmen lassen</button><button class="btn ghost" type="button" id="cmshare">', '<button class="btn blue" type="button" id="cmshare">')
    sub('  $("#cmpoll").addEventListener("click",()=>{st.pollDraft=its.map(x=>keyOf(x.g,x.i));st.pollFocus=null;go("umfrage",true)});\n', '')
    sub('${fold("exp","Erfahrungen von Nutzern",expN?expN+" Erfahrung"+(expN>1?"en":""):"",expHTML(g,i))}', '')
    sub('{st.pollFocus=x.slice(8);go("umfrage",false);return true}', '{go("cmp",false);return true}')
    sub('Wähl das ähnlichste Gerät oder schreib es auf die Wunschliste.', 'Wähl das ähnlichste Gerät.')
    sub('Versuch ein anderes Wort oder schreib es auf die Wunschliste.', 'Versuch ein anderes Wort.')
    sub('Über „Gerät fehlt? Wunschliste“ kannst du Hinweise hinterlassen.', 'Schreib an die Adresse im <a href="/impressum/">Impressum</a>.')

    # Funde vom 23.12.2026, nach „Feste Wertungen zuerst“
    for old, new in WEB: sub(old, new)

    # Gleiche Suche wie auf der Hauptseite (assets/suche.js), die alte bleibt als Reserve
    sub('function smartHits0(q){\n', 'let TKI=null;\nfunction smartHits0(q){\n'
        '  if(window.TKSuche){const f=q.trim();if(!f)return [];\n'
        '    TKI=TKI||INDEX.map(x=>{const g=x.g,p=g.products[x.i];const R=SEALR[g.id]||(SEALR[g.id]=scoreAll(g,dispW(g),[]));return {...x,n:fullN(p),p:goneP(p)?null:priceOf(p),c:g.id,g0:g,g:g.title,b:p.s||"",s:R.tot[x.i]}});\n'
        '    const H=TKSuche(f,TKI);if(H.length)return H.map(x=>({g:x.g0,i:x.i,t:x.t,tk:1}))}\n')
    sub('function smartHits(q){', 'const SEALR={};\nfunction smartHits(q){')
    sub('L=H.slice().sort((a,b)=>tv(b)-tv(a)).filter(', 'L=(H[0].tk?H.slice():H.slice().sort((a,b)=>tv(b)-tv(a))).filter(')

    # Gleiche Punktzahl, Namen und Farben wie auf den Seiten
    def sub2(old, new): sub(old, new); return app
    app = app_regeln.apply(app, sub2)
    app = app_wege.apply(app, sub2)

    # Texte
    sub('Diese Seite setzt selbst keine Cookies, nutzt kein Tracking und keine Analyse-Dienste und lädt keine Schriften oder Skripte von Drittanbietern.',
        'Diese Seite setzt keine Cookies. Welche Besucherstatistik läuft, steht in der <a href="/datenschutz/">Datenschutzerklärung</a>.')
    sub('Es gibt keine Werbung, keine bezahlten Platzierungen und keine Provisionen.', 'Wie es mit Werbung und Partner-Links aussieht, steht unter <a href="/werbung/">Werbung</a>. Die Wertung hängt nie davon ab.')
    sub('Ausnahmen, nur wenn du sie selbst nutzt: Einträge in Wunschliste, Erfahrungen und Abstimmungen landen im gemeinsamen Speicher der Seite und sind für andere Besucher mit deinem claude.ai-Anzeigenamen sichtbar; Preisalarme werden zusätzlich privat für dein Konto gespeichert; Fragen an die KI-Beratung gehen an Claude. Die Seite läuft auf claude.ai; dafür gelten die Datenschutzhinweise von Anthropic. ', '')
    sub("Jeder Rechenweg ist offen. Stell", honest + " Stell")
    return app.replace("Technik-Kompass", "Technik Kompass")
