"""Teilt den Berater (/app/) beim Bauen auf, damit am Anfang nur wenig geladen wird.

Ergebnis in dist/app/: index.html (Aussehen, Startdaten), app.js (Programm), 3d.js (3D-Handys), d/<bereich>.json
(Geräte und Fragen je Bereich) und d/extra.json (News, Lexikon, Ranglisten-Bewegungen, 3D-Maße).
Zwei Wege: Der Berater startet ohne Gerätedaten und lädt nur den gewählten Bereich (needSec). Alles andere,
z. B. Ranglisten, Suche oder Merkliste, lädt vorher den Rest (needAll). Links wie /app/#handys laden sofort alles.
"""
import hashlib, json, os
import begriffe

FULL_FN = r"""
/* ---------- Daten nachladen (tools/app_lazy.py) ---------- */
let BUSY=0;
const NEEDS={heimkino:["heimkino","sound"]}; /* der Heimkino-Berater vergleicht auch Soundbars und Lautsprecher */
function busy(d){BUSY=Math.max(0,BUSY+d);let b=$("#tkload");if(!b){b=document.createElement("div");b.id="tkload";b.className="tkload";b.setAttribute("role","status");document.body.appendChild(b)}b.textContent=BUSY?"Daten werden geladen …":"";b.classList.toggle("on",BUSY>0)}
function loadErr(e){console.warn("Daten",e);let b=$("#tkerr");if(!b){b=document.createElement("div");b.id="tkerr";b.className="tkload err";b.setAttribute("role","alert");document.body.appendChild(b)}b.textContent="Die Daten konnten nicht geladen werden. Prüfe deine Verbindung und versuch es noch einmal.";b.classList.add("on");clearTimeout(b._t);b._t=setTimeout(()=>b.classList.remove("on"),6000)}
function addSec(F,sid){if(HAVE.has(sid))return;HAVE.add(sid);const L=F.groups;prepG(L);L.forEach(g=>{DATA.groups.push(g);GR[g.id]=g});
  try{FX.apply({groups:L})}catch(e){console.error("Formel-Rechner",e)}genProf(L);gofAdd(L);normAdd(L);ADV[sid]=F.adv;Object.assign(DATA,F.more||{})}
function needSec(sid){if(FULL||(NEEDS[sid]||[sid]).every(k=>HAVE.has(k)))return Promise.resolve();busy(1);return Promise.all((NEEDS[sid]||[sid]).map(k=>TKB.get(k).then(F=>addSec(F,k)))).finally(()=>busy(-1))}
let ALLP=null;
function needAll(fn){if(FULL){fn();return}
  if(!ALLP){busy(1);ALLP=Promise.all([Promise.all(DATA.sections.map(s=>TKB.get(s.id))),TKB.get("extra"),TKB.txt("3d.js")]).then(([S,X,J])=>{
      if(FULL)return;DATA.sections.forEach((s,k)=>addSec(S[k],s.id));
      const o={};TKB.data.stub.forEach((g,k)=>o[g.id]=k);DATA.groups.sort((a,b)=>o[a.id]-o[b.id]);
      const ch=X.changelog;delete X.changelog;Object.assign(DATA,X);DATA.meta.changelog=ch;prepN(DATA.news||[]);FULL=true;initFull();
      TKB.p3d=J;load3d();cmpBadge(st.cmp.k.length);navCount()}).catch(e=>{ALLP=null;throw e}).finally(()=>busy(-1))}
  ALLP.then(fn).catch(loadErr)}
const groupsN=sid=>TKB.data.stub.filter(g=>g.sect===sid);
"""

# (alte Stelle, neue Stelle) im fertigen Programm. Fehlt eine, bricht der Build ab.
SUBS = [
    ('const DATA=JSON.parse(document.getElementById("ranking-data").textContent);',
     'const TKB=window.TKB,DATA=TKB.data;let FULL=!!TKB.full;const HAVE=new Set(FULL?DATA.sections.map(s=>s.id):[]);'),
    ('DATA.groups.forEach(g=>{if(!g.cats||!g.cats.length||!g.profiles||', 'const genProf=L=>L.forEach(g=>{if(!g.cats||!g.cats.length||!g.profiles||'),
    ('p:pl?pl.p:40,k:"pl"});g.profiles=L});', 'p:pl?pl.p:40,k:"pl"});g.profiles=L});genProf(DATA.groups);'),
    ('const GOF=new Map();DATA.groups.forEach(g=>g.products.forEach((p,i)=>GOF.set(p,{g,i})));',
     'const GOF=new Map();const gofAdd=L=>L.forEach(g=>g.products.forEach((p,i)=>GOF.set(p,{g,i})));gofAdd(DATA.groups);'),
    ('(function(){const cl={};DATA.groups.forEach(g=>{', 'function normAdd(L){const cl={};L.forEach(g=>{'),
    ('gs.forEach(g=>NORM[g.id]=par)}})();', 'gs.forEach(g=>NORM[g.id]=par)}}normAdd(DATA.groups);'),
    ('const INDEX=[];DATA.groups.forEach(', 'const INDEX=[];const indexAdd=()=>DATA.groups.forEach('),
    ('t:(p.n+" "+p.s+" "+g.title).toLowerCase()})));', 't:(p.n+" "+p.s+" "+g.title).toLowerCase()})));indexAdd();'),
    ('INDEX.forEach(x=>{const g=x.g,p=g.products[x.i];x.n=', 'const indexMore=()=>INDEX.forEach(x=>{const g=x.g,p=g.products[x.i];x.n='),
    ('x.toks=x.t.split(/[\\s·,()/"+]+/).filter(Boolean)});', 'x.toks=x.t.split(/[\\s·,()/"+]+/).filter(Boolean)});indexMore();'),
    ('const GL=(DATA.glossary||[])', 'const mkGL=()=>(DATA.glossary||[])'),
    ('catch(_){return null}}).filter(Boolean);\n', 'catch(_){return null}}).filter(Boolean);let GL=mkGL();\n'),
    ('const ALLKEYS=[];DATA.groups', 'const ALLKEYS=[];const seenInit=()=>{DATA.groups'),
    ('!s.prev.includes(k)))}}\n', '!s.prev.includes(k)))}}};if(FULL)seenInit();\n'),
    ('let NEWK=new Set();\n', ''),
    ('const NAME_IDX=(()=>{', 'const mkNames=()=>{'),
    ('return {m,re,names}})();', 'return {m,re,names}};let NAME_IDX=mkNames();'),
    ('st.fav=store.get("tk-fav",[]).filter(', 'const savedInit=()=>{st.fav=store.get("tk-fav",[]).filter('),
    ('GR[st.cmp.g].sect:null)}delete st.cmp.g;', 'GR[st.cmp.g].sect:null)}delete st.cmp.g};if(FULL)savedInit();else{st.fav=[];st.cmp={s:null,k:[]}}'),
    ('st.alarm=store.get("tk-alarm",{});for(const k in st.alarm)if(!fromKey(k))delete st.alarm[k];',
     'const alarmInit=()=>{st.alarm=store.get("tk-alarm",{});for(const k in st.alarm)if(!fromKey(k))delete st.alarm[k]};if(FULL)alarmInit();else st.alarm={};'),
    # Anzahl der Geräte und Listen steht auch ohne Gerätedaten fest
    ('<b>Kategorien</b><span class="muted small">${DATA.groups.reduce((s,g)=>s+g.products.length,0)} Geräte', '<b>Kategorien</b><span class="muted small">${TKB.data.total} Geräte'),
    ('const gs=groupsOf(s.id);const n=gs.reduce((a,g)=>a+g.products.length,0);\n', 'const gs=groupsN(s.id);const n=gs.reduce((a,g)=>a+g.c,0);\n'),
    ('" · "+DATA.groups.reduce((s,g)=>s+g.products.length,0)+" Geräte in "+DATA.groups.length+" Kategorien";', '" · "+TKB.data.total+" Geräte in "+TKB.data.stub.length+" Kategorien";'),
    # Was mehr als den gewählten Bereich braucht, wartet auf alle Daten
    ('function go(v,push,dir,fromX){\n', 'function go(v,push,dir,fromX){\n  if(!FULL&&v!=="test"&&!siteOf(v)){needAll(()=>go(v,push,dir,fromX));return}\n'),
    ('function openProduct(g,i,tab){\n', 'function openProduct(g,i,tab){\n  if(!FULL){needAll(()=>openProduct(g,i,tab));return}\n'),
    ('function openDevices(){\n', 'function openDevices(){\n  if(!FULL){needAll(openDevices);return}\n'),
    ('function openGlossary(){\n', 'function openGlossary(){\n  if(!FULL){needAll(openGlossary);return}\n'),
    ('let selIdx=-1;\nfunction search(){\n', 'let selIdx=-1;\nfunction search(){\n  if(!FULL){if($("#q").value.trim().length>1)needAll(search);return}\n'),
    ('b.addEventListener("click",()=>{Q.sec=b.dataset.sec;Q.adv=null;', 'b.addEventListener("click",()=>{if(!FULL&&!(NEEDS[b.dataset.sec]||[b.dataset.sec]).every(k=>HAVE.has(k))){if(b.classList.contains("wait"))return;b.classList.add("wait");needSec(b.dataset.sec).then(()=>{if(b.isConnected)b.click()}).catch(loadErr).finally(()=>b.classList.remove("wait"));return}Q.sec=b.dataset.sec;Q.adv=null;'),
    ('window.addEventListener("hashchange",()=>{const x=location.hash.slice(1);if(routeHash(x))return;', 'window.addEventListener("hashchange",function hc(){const x=location.hash.slice(1);if(!FULL&&x&&x!=="test"){needAll(hc);return}if(routeHash(x))return;'),
    ('go(valid.includes(h)?h:"start",false);', 'go(valid.includes(h)?h:"test",false);'),
    ('const SELF_DATA=document.getElementById("ranking-data").textContent;', 'const SELF_DATA="";'),
    ('/* =================== v7: Berater', FULL_FN + '/* =================== v7: Berater'),
    ('\nrenderNav();footerApp();', '\nfunction initFull(){INDEX.length=0;indexAdd();indexMore();TKI=null;GL=mkGL();NAME_IDX=mkNames();savedInit();alarmInit();seenInit()}\nrenderNav();footerApp();'),
]

LOADER = '''<script>
(function(){var B=window.TKB={data:__BASE__};var C={};
function f(n){var u="/app/"+n+"?v="+B.data.ver[n];return C[n]=C[n]||fetch(u).then(function(r){if(!r.ok)throw new Error(n+" "+r.status);return r.text()}).catch(function(e){delete C[n];throw e})}
B.txt=f;B.get=function(s){return f("d/"+s+".json").then(JSON.parse)};
function run(){var s=document.createElement("script");s.src="/app/app.js?v="+B.data.ver["app.js"];document.body.appendChild(s)}
var h=location.hash.slice(1);if((!h||h==="test")&&location.search!=="?voll"){run();return}
Promise.all([Promise.all(B.data.sections.map(function(s){return B.get(s.id)})),B.get("extra"),f("3d.js")]).then(function(R){var D=B.data,G={};
R[0].forEach(function(F){F.groups.forEach(function(g){G[g.id]=g});for(var k in F.more||{})D[k]=F.more[k];D.advisors.push(F.adv)});
D.groups=D.stub.map(function(g){return G[g.id]});D.meta.changelog=R[1].changelog;delete R[1].changelog;for(var k in R[1])D[k]=R[1][k];B.p3d=R[2];B.full=true;run()
}).catch(function(e){console.warn(e);var m=document.getElementById("main");m.innerHTML='<p class="lderr" role="alert">Die Daten konnten nicht geladen werden. Prüfe deine Verbindung und lade die Seite neu.</p>'})})();
</script>'''

WAIT = '<main id="main"><div class="ldw" role="status"><span></span>Der Berater wird geladen …</div></main>'
P3_A, P3_B = ";/* ==== 30-p3d.js ==== */", ";/* ==== 40-advisor.js ==== */"
DATA_TAG = '<script type="application/json" id="ranking-data">'

dumps = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))


def write(app, out):
    """app: fertige Seite aus app_shell.apply. Schreibt index.html, app.js, 3d.js und d/*.json nach out."""
    a = app.index(DATA_TAG); b = app.index("</script>", a)
    D = json.loads(app[a + len(DATA_TAG):b])
    c = app.index("<script>", b); d = app.index("</script>", app.rindex("window.__tk=function"))
    js = app[c + 8:d]

    def sub(old, new):
        nonlocal js
        n = js.count(old)
        if n != 1: raise SystemExit(f"app_lazy.py: Stelle {n}-mal statt 1-mal gefunden, bitte anpassen: {old[:90]!r}")
        js = js.replace(old, new)
    for old, new in SUBS: sub(old, new)
    # NEWK wird schon vor seiner alten Stelle gebraucht, wenn seenInit läuft
    sub("const ALLKEYS=[];", "let NEWK=new Set();\nconst ALLKEYS=[];")
    # 3D-Technik nur laden, wenn alle Daten da sind. eval läuft im selben Gültigkeitsbereich wie vorher
    i, j = js.index(P3_A), js.index(P3_B)
    p3d = js[i:j]
    js = js[:i] + "\nfunction load3d(){if(TKB.p3d){eval(TKB.p3d);TKB.p3d=null}}\nload3d();\n" + js[j:]

    # Preise wie auf der Website: ab 20 € volle Euro, darunter mit Cent
    sub('const eur=x=>x==null?"–":Number(x).toLocaleString("de-DE",{maximumFractionDigits:0})+" €";',
        'const eur=x=>{if(x==null)return "–";const v=Number(x),k=Math.abs(v)<20&&Math.abs(v-Math.round(v))>=.005?2:0;return v.toLocaleString("de-DE",{minimumFractionDigits:k,maximumFractionDigits:k})+"\u00a0€"};')
    js = begriffe.app(js)
    files = {"app.js": js, "3d.js": p3d}
    adv = {x["sect"]: x for x in D["advisors"]}
    for s in D["sections"]:
        F = {"groups": [g for g in D["groups"] if g["sect"] == s["id"]], "adv": adv[s["id"]]}
        if s["id"] == "heimkino": F["more"] = {k: D[k] for k in ("hkSeries", "hkSets") if k in D}
        files[f"d/{s['id']}.json"] = dumps(F)
    meta = dict(D["meta"]); log = meta.pop("changelog", [])
    known = {"meta", "sections", "groups", "advisors", "hkSeries", "hkSets"}
    files["d/extra.json"] = dumps({"changelog": log, **{k: v for k, v in D.items() if k not in known}})
    ver = {n: hashlib.sha1(t.encode()).hexdigest()[:10] for n, t in files.items()}
    stub = [{"id": g["id"], "sect": g["sect"], "variant": g["variant"], "title": g["title"], "c": len(g["products"])} for g in D["groups"]]
    base = {"meta": meta, "sections": D["sections"], "groups": [], "advisors": [], "stub": stub, "total": sum(g["c"] for g in stub), "ver": ver}
    html = app[:a] + LOADER.replace("__BASE__", dumps(base).replace("</", "<\\/")) + app[d + 9:]
    if html.count('<main id="main"></main>') != 1: raise SystemExit("app_lazy.py: <main> nicht gefunden")
    html = html.replace('<main id="main"></main>', WAIT)
    os.makedirs(os.path.join(out, "d"), exist_ok=True)
    for n, t in {**files, "index.html": html}.items():
        with open(os.path.join(out, n), "w", encoding="utf-8") as fh: fh.write(t)
