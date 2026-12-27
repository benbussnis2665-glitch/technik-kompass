"""Berater (/app/): nur noch Berater, freier Vergleich und Merkliste.

Start, Bereiche, Ranglisten, News und Lexikon führen auf die normalen Seiten. Dazu: volle Namen mit Marke,
drei Vorschläge mit passender Überschrift und Hilfe, wenn nichts ins Budget passt.
Läuft in app_shell.apply() als letzter Schritt, jede Stelle in EXACT muss genau einmal vorkommen.
"""
import re

HELP = r"""
/* ---------- Nichts im Budget oder nichts passend: nächster Schritt ----------
   Rechnet das Ergebnis still mit geänderten Antworten durch und zeigt, was wirklich hilft. */
let DRY=false;
function tryAnswers(a,A){
  const keep=[Q.adv.A,PICK,ADVX];Q.adv.A=A;PICK=null;ADVX=null;DRY=true;let r=null;
  try{const {V}=advState(a);if(a.mode==="simple")simpleResult(a,V);else if(a.id==="heimkino")hkResult(a,V);else genResult(a,V);r=PICK&&PICK.r}catch(e){console.warn("Hilfe",e)}
  DRY=false;[Q.adv.A,PICK,ADVX]=keep;return r&&r.emp?r:null}
let HELPS=[];
function helpHTML(a){
  const r=PICK&&PICK.r;if(r&&r.emp&&!r.over)return "";
  const {qs}=advState(a),A=Q.adv.A;HELPS=[];
  const bq=qs.find(q=>(q.a||[]).some(o=>o.s&&o.s.max&&o.s.max.budget));
  if(bq&&r&&r.emp){const have=(bq.a.find(o=>o.v===A[bq.id])||{s:{max:{budget:0}}}).s.max.budget;
    const up=bq.a.filter(o=>o.s.max.budget>have).sort((x,y)=>x.s.max.budget-y.s.max.budget).find(o=>{const t=tryAnswers(a,{...A,[bq.id]:o.v});return t&&!t.over});
    if(up)HELPS.push({A:{...A,[bq.id]:up.v},t:`Budget erhöhen: ${up.l}`,d:`Das günstigste passende Gerät kostet ca. ${eur(r.emp.price)}.`,p:-1})}
  qs.forEach(q=>{if(q===bq||q.type==="decide"||A[q.id]==null)return;
    (Array.isArray(A[q.id])?A[q.id]:[A[q.id]]).forEach(v=>{const o=(q.a||[]).find(x=>x.v===v);if(!o)return;
      const B={...A};if(Array.isArray(A[q.id])&&A[q.id].length>1)B[q.id]=A[q.id].filter(x=>x!==v);else delete B[q.id];
      const t=tryAnswers(a,B);if(t&&!t.over)HELPS.push({A:B,t:`„${o.l}“ weglassen`,d:`Dann passt zum Beispiel ${nameP(t.emp)} für ca. ${eur(t.emp.price)}.`,p:t.emp.price})})});
  const L=HELPS.sort((x,y)=>x.p-y.p).slice(0,4);HELPS=L;
  return `<div class="t5 hlp"><h3>So findest du etwas Passendes</h3><p class="muted small">${L.length?"Lockere eine Antwort. Wir haben nachgerechnet, was hilft:":"Eine einzelne Antwort zu lockern reicht hier nicht. Ändere deine Antworten, am besten zuerst Budget, Größe oder System."}</p>${L.map((h,k)=>`<button type="button" class="hlpb" data-hlp="${k}"><b>${esc(h.t)}</b><span>${esc(h.d)}</span></button>`).join("")}${L.length?"":`<button type="button" class="hlpb" data-hlp="x"><b>Antworten ändern</b><span>Von vorn durchgehen, deine Auswahl bleibt markiert.</span></button>`}</div>`}
const nameP=c=>c.items?c.items.map(x=>x.n).join(" + "):fullN(c.p);
/* Freie Plätze bei den Vorschlägen: das nächstbeste passende Gerät im Budget, ehrlich als „Auch gut“ */
function altPicks(C,r,budget,objective,diff){const S=[r.spar,r.emp,r.prem].filter(Boolean),out=[];if(!r.emp||r.over)return out;
  const lim=budget?budget:r.emp.price*1.3;let L=C.filter(c=>c.price<=lim);const f=L.filter(c=>!provC(c));if(!provC(r.emp))L=f;
  L.sort((x,y)=>objective(y)-objective(x));for(const c of L){if(S.length+out.length>=3)break;if(S.concat(out).every(o=>diff(c,o)&&o.key!==c.key))out.push(c)}return out}
"""

SITE = r"""/* Diese Ansichten gibt es als normale Seite */
const SITE={start:"/",news:"/#news",erklaert:"/methode/",wish:"/",umfrage:"/",ask:"/app/#test"};
const siteOf=v=>SITE[v]||(SEC[v]?"/"+v+"/":null);
function go(v,push,dir,fromX){
  if(!v)return;const to=siteOf(v);if(to){if(push===false&&!st.view)location.replace(to);else location.href=to;return}
"""

EXACT = [
    ('const items=[["start","Übersicht"],["cmp","Vergleich"],["fav","Merkliste"],["news","News"]];', 'const items=[["test","Berater"],["cmp","Vergleich"],["fav","Merkliste"]];'),
    ('<a class="nlx" href="/">Zu den Ranglisten →</a>`;', '`;$("#nav").querySelectorAll(".catb,.catb2m").forEach(b=>b.remove());$("#nav").insertAdjacentHTML("afterbegin",`<a class="nl" href="/">Start</a><a class="nl" href="/#kategorien">Bereiche</a>`);'),
    ('[["start","Start","home"],["cats","Kategorien","grid"],["test","Finden","test"],["cmp","Vergleich","cmp"],["more","Mehr","more"]].map(b=>`<button',
     '[["/","Start","home"],["/#kategorien","Bereiche","grid"],["test","Berater","test"],["cmp","Vergleich","cmp"],["fav","Merkliste","fav"]].map(b=>b[0][0]==="/"?`<a class="nl bn" href="${b[0]}">${nsvg(b[2])}<span>${b[1]}</span></a>`:`<button'),
    ('const onNav=e=>{const b=e.target.closest(".nl");if(!b)return;', 'const onNav=e=>{const b=e.target.closest(".nl");if(!b||!b.dataset.v)return;'),
    ("function go(v,push,dir,fromX){\n", SITE),
    ("function pickThree(", HELP + "function pickThree("),
    ("const R0={spar,emp,prem,over};", "const R0={spar,emp,prem,over};R0.alt=altPicks(C,R0,budget,objective,diff);"),
    ('prem:["Premium","Das Beste für deine Wünsche"]}', 'prem:["Premium","Das Beste für deine Wünsche"],alt:["Auch gut","Das nächstbeste Gerät für deine Antworten"]}'),
    ("function advShell(a,needs,cards,notes){\n", 'function advShell(a,needs,cards,notes){\n  if(DRY)return;const nC=(cards.match(/class="pkg /g)||[]).length,hlp=helpHTML(a);\n'),
    ("    ${topFive()}\n", "    ${hlp}\n    ${topFive()}\n"),
    ('<h3 style="margin:8px 0 -6px">Deine drei Pakete</h3>', '${nC?`<h3 style="margin:8px 0 -6px">${nC>=3?"Deine drei Pakete":nC===2?"Deine zwei Pakete":"Unser Vorschlag"}</h3>`:""}'),
    ('  $("#rshare").addEventListener("click",()=>shareHash(advHash()', '  document.querySelectorAll("[data-hlp]").forEach(b=>b.addEventListener("click",()=>{const h=HELPS[+b.dataset.hlp];if(!h){Q.dir=-1;Q.adv.i=0;renderQuiz();return}Q.adv.A=h.A;Q.adv._last=null;Q.adv.i=999;renderQuiz()}));\n  $("#rshare").addEventListener("click",()=>shareHash(advHash()'),
    ("const shown=new Set([r.spar,r.emp,r.prem].filter(Boolean)", "const shown=new Set([r.spar,r.emp,r.prem,...(r.alt||[])].filter(Boolean)"),
    # Jede Seite des Beraters hat eine Hauptüberschrift, sichtbar nur für Vorleseprogramme
    ('renderQuiz=function(){_rq.apply(null,arguments);if(st.view==="test")hubTabs("test")}', 'renderQuiz=function(){_rq.apply(null,arguments);if(st.view!=="test")return;hubTabs("test");const m=$("#main");if(m&&!m.querySelector("h1"))m.insertAdjacentHTML("afterbegin",`<h1 class="nurvor">Berater: Welches Gerät passt zu dir?</h1>`)}'),
    # Vergleich: Steht dieselbe Zahl da, gibt es keinen Sieger
    ("const b=best(vals,hi);const mx=Math.max(...vals.filter(v=>v!=null),0);", "let b=best(vals,hi);const FT=vals.filter(v=>v!=null).map(fmtf);if(b!=null&&FT.every(t=>t===FT[0]))b=null;const mx=Math.max(...vals.filter(v=>v!=null),0);"),
    ("best:vals.map(v=>v!=null&&v===b),same:vals.every(v=>v===vals[0])", "best:vals.map(v=>v!=null&&b!=null&&fmtf(v)===fmtf(b)),same:vals.every(v=>v===vals[0])"),
    ("const v=its.map(x=>catV(x,cn));const b=best(v);", "const v=its.map(x=>{const y=catV(x,cn);return y==null?null:fmt(y)}).map(t=>t==null?null:+t.replace(',','.'));const b=best(v);"),
    # Namen mit Marke
    ("items:[{n:c.p.n,d:cfgTxt", "items:[{n:fullN(c.p),d:cfgTxt"),
    ("items:[{n:c.p.n,d:c.g.variant", "items:[{n:fullN(c.p),d:c.g.variant"),
    ('const name=c=>c.items?c.items.map(x=>x.n).join(" + "):c.p.n;', "const name=nameP;"),
    ("(${best.p.n}) ist für deine Antworten", "(${fullN(best.p)}) ist für deine Antworten"),
    ('L.map(x=>esc(x.g.products[x.i].n)).join(", ")', 'L.map(x=>esc(fullN(x.g.products[x.i]))).join(", ")'),
]


def apply(app, sub):
    for old, new in EXACT: app = sub(old, new)
    # Ein Vorschlag mehr je freiem Platz, in allen Beratern gleich
    old = ',r.prem&&pkgCard("prem",mk(r.prem,"prem"))]'
    if app.count(old) != 4: raise SystemExit(f"app_wege.py: Pakete {app.count(old)}-mal statt 4-mal gefunden")
    app = app.replace(old, old[:-1] + ',...(r.alt||[]).map(c=>pkgCard("alt",mk(c,"alt")))]')
    app, n = re.subn(r"esc\(((?:\w\.)?p)\.n\)", r"esc(fullN(\1))", app)
    if n < 30: raise SystemExit(f"app_wege.py: Gerätenamen nur {n}-mal gefunden")
    return app
