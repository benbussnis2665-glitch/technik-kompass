"""Ersetzungen für den Berater (/app/): Datenlage, ein Preis je Gerät und Regeln der Empfehlung.

Jeder Eintrag in LISTS und ADVISOR ist (alte Stelle, neue Stelle) in src/original.html. Angewendet von app_shell.py,
das abbricht, wenn eine Stelle nicht genau einmal vorkommt.
"""

import app_regeln

# Datenlage: Anteile Messwert/Test/Schätzung, vorläufig ja/nein, komplett geschätzte Kategorien. Berechnet in tools/datenlage.py
DATA_JS = r"""const dlx=(g,i)=>(g.dl||[])[i]||[0,0,0,0,0,[],0,1];
/* Test beim Gerät verlinkt? Nur dann heißen Einstufungen „Tests“ */
const linkedT=(g,i)=>!!dlx(g,i)[7];
""" + app_regeln.JS + r"""
const prov=(g,i)=>!!dlx(g,i)[3];
const estCat=(g,i,ci)=>dlx(g,i)[5].includes(ci);
const dlHTML=(g,i)=>{const d=dlx(g,i);return `<span class="dlx">${d[4]?"Schätzanteil nicht genau erfasst":[[d[0],"Messwerte & Datenblatt"],[d[1],"Tests"],[d[6],"ohne verlinkten Test"],[d[2],"geschätzt"]].filter(x=>x[0]).map(x=>`<i${x[1]==="geschätzt"?' class="g"':""}>${x[0]} % ${x[1]}</i>`).join(" ")}</span>`};
const firmL=(g,arr)=>{const f=arr.filter(i=>!prov(g,i));return f.length?f:arr};
const firmRank=(g,tot,i)=>g.products.filter((_,k)=>!prov(g,k)&&tot[k]>tot[i]).length+1;
const firmN=g=>g.products.filter((_,k)=>!prov(g,k)).length;
const oldP=p=>{const d=priceDate(p);return !d||(Date.now()-new Date(d))/DAYMS>31};
/* Nicht lieferbar: behält den Platz, wird aber nicht empfohlen */
const goneP=p=>p.mp==null||/^Nicht mehr regulär im Handel/.test(p.pn||"");
const priceX=(p)=>goneP(p)?`<span class="ovx">${/^Nur bei Amazon/.test(p.pn||"")?"Nur bei Amazon":"Nicht lieferbar"}</span>`:`${p.fx&&p.fx.eu===0?'<span class="impx">Import, geschätzt</span>':p.uvp&&p.mp>p.uvp*1.01?`<span class="ovx">${Math.round((p.mp/p.uvp-1)*100)} % über UVP</span>`:""}${p.mp!=null&&oldP(p)&&priceDate(p)?`<span class="oldx">Preis vom ${dmy(priceDate(p))}, veraltet</span>`:""}${p.vk&&!goneP(p)?`<span class="vkx">zzgl. ${eur(p.vk)} Versand</span>`:""}`;
/* Preis einer Ausführung passend zum Hauptpreis: die günstigste kostet genau den Hauptpreis, keine liegt darunter (solche Einträge sind älter) */
const cfgMain=(p,c)=>{const m=priceOf(p);if(m==null)return c.p;const lo=Math.min(...p.cfg.map(x=>x.p));return c.p===lo?m:Math.max(c.p,m)};
const bigHint=p=>{let b=null;(p.cfg||[]).forEach(x=>(p.cfg||[]).forEach(y=>{const s=x.st||x.ssd,t=y.st||y.ssd;if(s&&t&&t>s&&(y.ram||0)>=(x.ram||0)&&y.p<x.p&&(!b||x.p-y.p>b[1].p-b[0].p))b=[y,x]}));return b?`${b[0].l} kostet mit ca. ${eur(b[0].p)} weniger als ${b[1].l} mit ca. ${eur(b[1].p)}. Prüfe beide Preise vor dem Kauf.`:""};
/* Nur Geräte mit fester Wertung können Siegel gewinnen und in Bestenlisten stehen */
function avail(g,i){return !prov(g,i)}"""

# Rangliste, Geräteansicht, Vergleich, Startseite
LISTS = [
    ('<div class="xp-h">Gemessen${m.lbl', '<div class="xp-h">Messwert oder Herstellerangabe${m.lbl'),
    ('(k.lab||"Sonderfall"):k.der?"abgeleitet":"Formel"):"Testurteil"}</em>', '(k.lab||"Sonderfall"):k.der?"abgeleitet":"Formel"):linkedT(g,i)?"Testurteil":"ohne verlinkten Test"}</em>'),
    ('`<span class="xp-mut">Testurteil</span>`;', '`<span class="xp-mut">${linkedT(g,i)?"Testurteil":"Einstufung ohne verlinkten Test"}</span>`;'),
    ('`Kein Messwert mit fester Formel: Die Punkte stammen aus Testurteilen und Herstellerangaben.`', '(linkedT(g,i)?`Kein Messwert mit fester Formel: Die Punkte stammen aus Testurteilen und Herstellerangaben.`:`Einstufung ohne verlinkten Test: Beim Gerät ist noch kein Test verlinkt, der Punkt ist also nicht belegt.`)'),
    ("const top=order.filter(i=>ok[i]).slice(0,3);", "const top=firmL(g,order.filter(i=>ok[i])).slice(0,3);"),
    ("const lead=order.find(i=>ok[i]);", "const lead=order.find(i=>ok[i]&&!prov(g,i));"),
    ("ok[i]&&i!==lead&&TV[lead]-TV[i]<1)", "ok[i]&&i!==lead&&!prov(g,i)&&TV[lead]-TV[i]<1)"),
    ('<span class="r">Platz ${r+1}${sealHTML(g,i,1)}</span>', '<span class="r">${prov(g,i)?"Vorläufig":"Platz "+(r+1)}${sealHTML(g,i,1)}</span>'),
    ('Magazine ${gr1(d.n)}</span>`:""})()}</span></span></button>`}).join("");\n  $("#top3")',
     'Magazine ${gr1(d.n)}</span>`:""})()}${isImp(g,i)?" · Import, geschätzt":""}</span>${dlHTML(g,i)}</span></button>`}).join("");\n  $("#top3")'),
    ("  let shown=0;\n  order.forEach((i,r)=>{", "  let shown=0,fr=0;\n  order.forEach((i,r)=>{"),
    ('row.querySelector(".rk").textContent=ok[i]?(r+1):"–";', '{const k=row.querySelector(".rk"),v=prov(g,i);if(ok[i]&&!v)fr++;k.textContent=ok[i]?(v?"vorl.":fr):"–";k.classList.toggle("pvr",ok[i]&&v);if(v)k.title="Vorläufige Wertung, kein fester Platz"}'),
    ('${isImp(g,i)?"China "+eur(rawPrice(p)):p.mp!=null', '${goneP(p)?`<span class="c4">${/^Nur bei Amazon/.test(p.pn||"")?"nur bei Amazon":"nicht lieferbar"}</span>`:isImp(g,i)?"Import, geschätzt":p.mp!=null&&p.uvp!=null&&p.mp>p.uvp*1.01?`<span class="c4">${Math.round((p.mp/p.uvp-1)*100)} % über UVP</span>`:p.mp!=null'),
    ('''<em class="pold">${esc(priceAgeTxt(p))}</em>`:""}`:`<span class="muted">Preis offen''', '''<em class="pold">${esc(priceAgeTxt(p))}${oldP(p)?", veraltet":""}</em>`:""}`:`<span class="muted">Preis offen'''),
    ("""'<br><span class="tie-t">≈ gleichauf</span>':"");""", """'<br><span class="tie-t">≈ gleichauf</span>':"")+(prov(g,i)?'<br><span class="pvx">vorläufig</span>':"")+dlHTML(g,i);"""),
    ("minmax(52px,.7fr)) 86px 72px`", "minmax(52px,.7fr)) 92px 88px`"),
    ("p:fx.eu===0?Math.round(c.p*IMPX/10)*10:c.p};", "p:cfgMain(p,c)};"),
    ("const topI=order.find(i=>ok[i]);", "const topI=firmL(g,order.filter(i=>ok[i]))[0];"),
    (':"Platz 1 dieser Liste"}</span>', ':prov(g,topI)?"Meiste Punkte, vorläufig":"Platz 1 dieser Liste"}</span>'),
    ("const rank=RKL.indexOf(i)+1,RKN=RKL.length;const tieR=RKL.findIndex(k=>R.tot[k]-R.tot[i]<1)+1;",
     "const rank=firmRank(g,R.tot,i),RKN=firmN(g);const tieR=RKL.filter(k=>!prov(g,k)).findIndex(k=>R.tot[k]-R.tot[i]<1)+1;"),
    ('<br>Platz ${rank} von ${RKN}${tieR<rank?', '<br>${prov(g,i)?\'<span class="pvx">Vorläufige Wertung</span>, ohne festen Platz\':`Platz ${rank} von ${RKN}`}${!prov(g,i)&&tieR<rank?'),
    ('gleichauf mit Platz ${tieR}</span>`:""}</span></div>', 'gleichauf mit Platz ${tieR}</span>`:""}${dlHTML(g,i)}</span></div>'),
    ('${imp?\' <span class="muted small">als Import</span>\':p.uvp!=null&&p.mp!=null&&p.uvp>p.mp', '${priceX(p)}${!imp&&p.uvp!=null&&p.mp!=null&&p.uvp>p.mp'),
    ("${actHTML(g,i)}${alarmHTML(g,i)}${imp?impBox(g,i):\"\"}", "${prov(g,i)?`<div class=\"note\"><b>Vorläufige Wertung.</b> ${esc((g.dw||{})[p.n]||\"\")}</div>`:\"\"}${bigHint(p)?`<div class=\"note\"><b>Speicher-Tipp:</b> ${esc(bigHint(p))}</div>`:\"\"}${actHTML(g,i)}${alarmHTML(g,i)}${imp?impBox(g,i):\"\"}"),
    ("<b>${eur(rawPrice(p))}</b></div><div class=\"mn\">Plus ca. 25 %", "<b>${eur(p.cn)}</b></div><div class=\"mn\">Plus ca. 25 %"),
    ("China-Import, voll mitbewertet</b><p>Gleiche Formeln wie bei allen anderen, kann auch Testsieger werden.", "China-Import</b><p>Gleiche Formeln wie bei allen anderen."),
    ('its.map(x=>`Platz ${rankOf(x)} von ${x.g.products.length}<span', 'its.map(x=>`${prov(x.g,x.i)?"Vorläufige Wertung":`Platz ${firmRank(x.g,Rof(x.g).tot,x.i)} von ${firmN(x.g)}`}<span'),
    (""" <small>als Import</small>':""}</span>""", """ <small>Import, geschätzt</small>':""}</span>"""),
    ('(dort Platz ${bestP.r} von ${n})', '(dort ${prov(g,i)?"nach Punkten ":""}Platz ${bestP.r} von ${n})'),
    ("function stabOf(g,i){if(!g.profiles||", "function stabOf(g,i){if(prov(g,i)||!g.profiles||"),
    ("x.fillText(`Platz ${rank} von ${ord.length}`,540,y+226);", 'x.fillText(prov(g,i)?"Vorläufige Wertung":`Platz ${firmRank(g,R.tot,i)} von ${firmN(g)}`,540,y+226);'),
    ('x.fillText("China-Import, inkl. ca. 25 % Aufschlag"', 'x.fillText("Import, geschätzt"'),
    ("const i=R.tot.indexOf(Math.max(...R.tot));const p=g.products[i];\n  h.classList.add", "const i=firmL(g,R.tot.map((_,k)=>k).sort((a,b)=>R.tot[b]-R.tot[a]))[0];const p=g.products[i];\n  h.classList.add"),
    ("const top=R.tot.map((v,i)=>[v,i]).sort((a,b)=>b[0]-a[0]).slice(0,3);\n    const tiles", "const top=R.tot.map((v,i)=>[v,i]).filter(x=>avail(g,x[1])).sort((a,b)=>b[0]-a[0]).slice(0,3);\n    const tiles"),
    ("<h2>Die Top 3 Handys</h2>", "<h2>Die Top 3 Handys</h2><p class=\"muted small\" style=\"margin:2px 0 0\">mit fester Wertung</p>"),
    ("inklusive China-Importe 🇨🇳</span>", "nur Geräte mit fester Wertung</span>"),
]

# Berater: Preise wie in den Listen, wichtige Kategorien, schwächster Punkt, Begründung
IMPCAT = r"""/* Wichtig ist eine Kategorie, wenn eine Antwort ihr Gewicht um mindestens 1 erhöht. Zählt sie dann mindestens 15 %,
   soll die Empfehlung dort MINW erreichen, solange es im Budget so ein Gerät gibt. */
const MINW=7.5;
function impOf(a,V,W,C){
  const have=new Set();C.forEach(c=>c.g.cats.forEach(k=>have.add(k.n)));const out=[];
  Object.keys(V.w).forEach(n=>{if(!(V.w[n]>=1)||!have.has(n))return;const src=[];
    a.q.forEach(q=>{if(!advWhen(q,V))return;const A=Q.adv.A[q.id];(Array.isArray(A)?A:[A]).forEach(v=>{const o=(q.a||[]).find(x=>x.v===v);if(o&&o.s&&o.s.w&&o.s.w[n]>0)src.push(o.l)})});
    let sw=0;const g=(C.find(c=>c.g.cats.some(k=>k.n===n))||{}).g;if(g)g.cats.forEach(k=>sw+=Math.max(0,W[k.n]||0));const share=sw?W[n]/sw*100:0;
    out.push({n,w:V.w[n],share,min:share>=15,src:[...new Set(src)]})});
  return out.sort((x,y)=>(y.n==="Kamera")-(x.n==="Kamera")||y.w-x.w)}
/* Verfehlt ein Gerät die Grenze bei etwas Wichtigem, passt es spürbar schlechter: 4 Prozentpunkte je fehlendem Notenpunkt */
function impPen(C){C.forEach(c=>ADVX.imp.filter(x=>x.min).forEach(x=>{const v=catN(c,x.n);if(v!=null&&v<MINW)c.fit-=(MINW-v)*4}))}
const impNeeds=I=>I.map(x=>[x.n+(x.min?": möglichst ab "+fmt(MINW)+" von 10":""),`zählt ${Math.round(x.share)} % bei deiner Empfehlung, weil: ${x.src.map(s=>"„"+s+"“").join(", ")}.`]);
const catN=(c,n)=>{const ci=c.g.cats.findIndex(k=>k.n===n);return ci<0?null:catS(c.g,c.i,c.g.cats[ci])};
const valT=(c,n)=>{const ci=c.g.cats.findIndex(k=>k.n===n);return fmt(catS(c.g,c.i,c.g.cats[ci]))+(estCat(c.g,c.i,ci)?", geschätzt":"")};
/* Kandidaten im Budget nacheinander auf die wichtigen Kategorien eingrenzen. Bleibt keiner übrig, gilt die Grenze nicht. */
function floorL(L){((ADVX&&ADVX.imp)||[]).filter(x=>x.min).forEach(x=>{const k=L.filter(c=>c.g&&(catN(c,x.n)==null||catN(c,x.n)>=MINW));if(k.length)L=k});return L}
function impNotes(e){const out=[];((ADVX&&ADVX.imp)||[]).filter(x=>x.min).forEach(x=>{const v=catN(e,x.n);if(v==null)return;const ci=e.g.cats.findIndex(k=>k.n===x.n);
  if(v<MINW)out.push(`**${x.n}** ist dir wichtig, aber in deinem Budget erreicht kein passendes Gerät ${fmt(MINW)} von 10. Die Empfehlung hat ${valT(e,x.n)}.`);
  else if(estCat(e.g,e.i,ci))out.push(`**${x.n}:** Die Note ${fmt(v)} der Empfehlung ist geschätzt, ein Labortest fehlt noch. Schau dir vor dem Kauf einen Test an.`)});return out}
function impCons(c){return ((ADVX&&ADVX.imp)||[]).filter(x=>x.min).map(x=>[x,catN(c,x.n)]).filter(x=>x[1]!=null&&x[1]<MINW).map(([x])=>`${x.n} nur ${valT(c,x.n)}, obwohl dir das wichtig ist.`)}
"""

ADVISOR = [
    # Chromebooks nur für einfache Aufgaben und mit Hinweis
    ('if(F.has("os_win")&&os!=="win")return}\n    let pen=0;const cons=[];', 'if(F.has("os_win")&&os!=="win")return;if(os==="chrome"&&["code","3d","video","audio","aaa","heavy"].some(f=>F.has(f)))return}\n    let pen=0;const cons=[];if(os==="chrome")cons.push("Chromebook: Windows- und Mac-Programme laufen darauf nicht, nur Web- und Android-Apps.");'),
    ('F.has("os_win")?"Windows":"Mac oder Windows"', 'F.has("os_win")?"Windows":"egal (Mac, Windows oder Chromebook)"'),
    # Nur lieferbare Geräte empfehlen
    ("const fx=p.fx||{};if(!p.cfg||!p.cfg.length)return;", "const fx=p.fx||{};if(!p.cfg||!p.cfg.length||goneP(p))return;"),
    ("    const pr=priceOf(p);if(pr==null)return;\n    for(const k in V.tag)", "    const pr=priceOf(p);if(pr==null||goneP(p))return;\n    for(const k in V.tag)"),
    ("const fx=p.fx;if(!fx||fx.sat||fx.stand)return;", "const fx=p.fx;if(!fx||fx.sat||fx.stand||goneP(p))return;"),
    # Der Update-Wunsch ist eine feste Grenze
    ('if(fx.upd<need.years){pen+=4*(need.years-fx.upd);cons.push("Updates nur für "+fx.upd+" Jahre.")}', "if(!(fx.upd>=need.years))return;"),
    ("Kein Gerät im Kompass passt zu allen Antworten. Lockere die Größe oder das System, oder schau", "Kein Gerät im Kompass passt zu allen Antworten. Lockere die Größe, das System${isPh?\" oder die Nutzungsdauer (Updates)\":\"\"}, oder schau"),
    # Gleiche Prozentzahl: Die Empfehlung steht vorn, sonst das günstigere Gerät
    (".sort((x,y)=>pct(y)-pct(x)||x.price-y.price);", ".sort((x,y)=>pct(y)-pct(x)||(r.emp?(y.key===r.emp.key)-(x.key===r.emp.key):0)||x.price-y.price);"),
    ("/* ---------- Auswahl der drei Pakete ---------- */", IMPCAT + "/* ---------- Auswahl der drei Pakete ---------- */"),
    ("  const inB=C.filter(c=>c.price<=B*1.05);", "  let inB=C.filter(c=>c.price<=B);if(!inB.length)inB=C.filter(c=>c.price<=B*1.05);inB=floorL(inB);"),
    # Preise ungerundet wie in den Listen
    ("let price=c.p*(fx.sf||1);if(isPh&&fx.eu===0)price=c.p*IMPX;price=rnd10(price);", "const price=Math.round(cfgMain(p,c));"),
    ("price:rnd10(pr),fit:", "price:Math.round(pr),fit:"),
    ("price:rnd10(price),fit:q+bon-pen", "price:Math.round(price),fit:q+bon-pen"),
    ("price:rnd10(price),fit:q,raw:q,av", "price:Math.round(price),fit:q,raw:q,av"),
    # Handys und Laptops
    ("  const obj=c=>c.fit-(bud?c.price/bud*4:c.price/1000);\n\n", "  const obj=c=>c.fit-(bud?c.price/bud*4:c.price/1000);\n  ADVX.imp=impOf(a,V,W,C);needs.push(...impNeeds(ADVX.imp));impPen(C);\n"),
    ("  const best=C.reduce((m,c)=>c.raw>m.raw?c:m);", "  notes.push(...impNotes(r.emp));\n  const best=C.reduce((m,c)=>c.raw>m.raw?c:m);"),
    (".map(cat=>({n:cat.n,v:catVal(g,c.i,cat,c.p.fx||{},c.c.gpu!=null?c.c.gpu:(c.p.fx||{}).gpu,isPh),w:W2[cat.n]})).sort((x,y)=>y.w*y.v-x.w*x.v).slice(0,3);\n    const pros=strong.map(s=>`**${s.n}** ${fmt(s.v)} von 10`);",
     ".map(cat=>({n:cat.n,v:catS(g,c.i,cat),w:W2[cat.n]})).sort((x,y)=>y.w*y.v-x.w*x.v).slice(0,3);\n    const pros=strong.filter(s=>s.v>=7).map(s=>`**${s.n}** ${valT(c,s.n).replace(/^([0-9]+,[0-9])/,`$1 von 10`)}`);"),
    ("    const cons=[...c.cons];\n    const lv=", "    const cons=[...impCons(c),...c.cons];if(bigHint(c.p))cons.push(bigHint(c.p));\n    const lv="),
    # Einfacher Berater
    ('const needs=V.needs.length?V.needs:[["Deine Prioritäten",Object.keys(W).filter(k=>W[k]>0).sort((x,y)=>W[y]-W[x]).slice(0,3).join(", ")]];',
     'const I=ADVX.imp=impOf(a,V,W,C);impPen(C);const hv=new Set(C.flatMap(c=>c.g.cats.map(k=>k.n)));const needs=[...V.needs,...impNeeds(I)];if(!needs.length)needs.push(["Ausgewogenes Gerät","am meisten zählen "+Object.keys(W).filter(k=>W[k]>0&&hv.has(k)).sort((x,y)=>W[y]-W[x]).slice(0,3).join(", ")+"."]);'),
    ("v:catS(c.g,c.i,cat),w:W[cat.n]})).sort((x,y)=>y.w*y.v-x.w*x.v).slice(0,3);\n    const cons=[];", "v:catS(c.g,c.i,cat),w:W[cat.n]})).sort((x,y)=>y.w*y.v-x.w*x.v).slice(0,3);\n    const cons=impCons(c);"),
    ("pros:strong.map(s=>`**${s.n}** ${fmt(s.v)} von 10`),cons}};", "pros:strong.filter(s=>s.v>=7).map(s=>`**${s.n}** ${valT(c,s.n).replace(/^([0-9]+,[0-9])/,`$1 von 10`)}`),cons}};"),
    ("Das günstigste passende kostet ca. ${eur(r.emp.price)}.`]:[];", "Das günstigste passende kostet ca. ${eur(r.emp.price)}.`]:[];notes.push(...impNotes(r.emp));"),
    # Teilnoten wie auf der Geräteseite, schwächster Punkt = niedrigste Teilnote
    ("v:X.simple?catS(c.g,c.i,cat):catVal(c.g,c.i,cat,fx,gpu,X.isPh)}));", "v:catS(c.g,c.i,cat)}));"),
    ("  const pros=[],con=[];const X=ADVX;let arr=null", "  const pros=[],con=[];const X=ADVX;const T=c.g?c:o&&o.g?{g:o.g,i:o.i}:null;const loOf=A=>A.reduce((m,x)=>x.v<m.v?x:m).n;const iw=new Set(((X&&X.imp)||[]).filter(x=>x.min).map(x=>x.n));let arr=null"),
    ("    const maxw=Math.max(0,...arr.map(o=>o.w));\n", ""),
    ('imp.filter(o=>o.v>=7).slice(0,2).forEach(o=>pros.push({n:o.n,t:`${o.n} ${ADJ(o.v)} (${fmt(o.v)})${o.w>=maxw*0.8?", das ist dir wichtig":""}`}));',
     'imp.filter(o=>o.v>=7&&o.n!==loOf(arr)).slice(0,2).forEach(o=>pros.push({n:o.n,t:`${o.n} ${ADJ(o.v)} (${valT(T,o.n)})${iw.has(o.n)?", das ist dir wichtig":""}`}));'),
    ("imp.filter(x=>x.v>=7.5).slice(0,2).forEach(x=>pros.push({n:x.n,t:`${x.n} ${ADJ(x.v)} (${fmt(x.v)})`}));", "imp.filter(x=>x.v>=7.5&&x.n!==loOf(arr)).slice(0,2).forEach(x=>pros.push({n:x.n,t:`${x.n} ${ADJ(x.v)} (${valT(T,x.n)})`}));"),
    ("arr.filter(x=>x.v>=8.5&&!pros.some(p=>p.n===x.n)).sort((a,b)=>b.v-a.v).slice(0,2-pros.length).forEach(x=>pros.push({n:x.n,t:`${x.n} ${ADJ(x.v)} (${fmt(x.v)})`}));",
     "arr.filter(x=>x.v>=8.5&&x.n!==loOf(arr)&&!pros.some(p=>p.n===x.n)).sort((a,b)=>b.v-a.v).slice(0,2-pros.length).forEach(x=>pros.push({n:x.n,t:`${x.n} ${ADJ(x.v)} (${valT(T,x.n)})`}));"),
    ('''  if(arr){const used=new Set(pros.map(p=>p.n));const weak=(imp.length?imp:arr).filter(x=>x.v<7.5&&!used.has(x.n)).sort((a,b)=>a.v-b.v)[0];
    if(weak)con.push(`${weak.n} nur ${ADJ(weak.v)} (${fmt(weak.v)})`);else{const lo=arr.filter(x=>!used.has(x.n)).sort((a,b)=>a.v-b.v)[0];if(lo)con.push(`Schwächster Punkt: ${lo.n} (${fmt(lo.v)})`)}}
  return {pros:P.slice(0,3),con:con[0]||""};''',
     '''  if(arr&&arr.length){const lo=loOf(arr),v=arr.find(x=>x.n===lo).v;con.length=Math.min(con.length,1);con.push(`Schwächster Punkt: ${lo}, ${ADJ(v)} (${valT(T,lo)})${v<MINW&&iw.has(lo)?", obwohl dir das wichtig ist":""}`)}
  return {pros:P.slice(0,3),con};'''),
    ('${w.con?`<li class="no"><b>–</b><span>${esc(w.con)}</span></li>`:""}', '${w.con.map(t=>`<li class="no"><b>–</b><span>${esc(t)}</span></li>`).join("")}'),
    # Top 5: Empfehlung immer dabei, mit Begründung, wenn sie nicht oben steht
    ('  if(top.length<2)return "";\n  const name=c=>', '''  if(r.emp&&!top.some(c=>c.key===r.emp.key)){top.length=Math.min(top.length,4);top.push(r.emp)}
  if(top.length<2)return "";
  const name=c=>'''),
    ("  return `<div class=\"t5\"><h3>Deine Top ${top.length}</h3>", '''  const wy=(()=>{const f=top[0],e=r.emp;if(!e||f.key===e.key)return "";const d=pct(f)-pct(e),lo=(c,x)=>c.g&&catN(c,x.n)!=null&&catN(c,x.n)<MINW,mf=f.g&&e.g&&((ADVX&&ADVX.imp)||[]).filter(x=>x.min&&lo(f,x)&&!lo(e,x))[0];
    const lead=`Warum steht die Empfehlung ${name(e)} nicht auf Platz 1? `;
    if(mf)return lead+`${name(f)} erreicht bei ${mf.n} nur ${valT(f,mf.n)} von 10, die Empfehlung ${valT(e,mf.n)}. Das ist dir wichtig.`;
    return lead+`${name(f)} passt zu ${pct(f)} %, die Empfehlung zu ${pct(e)} %. ${f.price>e.price?`Für ${d} ${d===1?"Prozentpunkt":"Prozentpunkte"} mehr zahlst du ${eur(f.price-e.price)} mehr, das lohnt sich nach unserer Rechnung nicht.`:""}`})();
  return `<div class="t5"><h3>Deine Top ${top.length}</h3>'''),
    ('Darunter jeweils, warum es passt und der größte Haken.</p>', 'Darunter jeweils, warum es passt und wo es schwächer ist. Teilnoten von 1 bis 10 wie in der Rangliste.</p>${wy?`<p class="t5why">${esc(wy)}</p>`:""}'),
    ('''· über Budget":""}</span><div class="t5b">''', '''· über Budget":""}</span>${o&&o.i>=0?priceX(o.g.products[o.i])+(prov(o.g,o.i)?`<span class="dlx"><span class="pvx">Vorläufige Wertung</span></span>`:"")+dlHTML(o.g,o.i):""}<div class="t5b">'''),
    ('<div class="pi-r"><span class="num">${it.p!=null?eur(it.p):""}</span>', '<div class="pi-r"><span class="num">${it.p!=null?eur(it.p):""}</span>${it.g&&findP(it.g[0],it.g[1])?priceX(findP(it.g[0],it.g[1]).p)+(prov(findP(it.g[0],it.g[1]).g,findP(it.g[0],it.g[1]).i)?`<span class="impx">vorläufige Wertung</span>`:""):""}'),
    ("Speicher lässt sich bei Handys nicht erweitern.", "Speicher lässt sich bei den meisten Handys nicht erweitern."),
    ("why.push(c.l+\" ca. \"+eur(cfgP.p)+(fx.eu===0?\" (Import)\":\"\"))", "why.push(c.l+\" ca. \"+eur(cfgP.p)+(fx.eu===0?\" (Import, geschätzt)\":\"\"))"),
]

# Funde vom 23.12.2026: feste Wertung zuerst, Sortierung, Zurück-Taste, gespeicherte Antworten
WEB = [
    # Empfehlung: vorläufige Wertungen nur, wenn im Budget kein passendes Gerät mit fester Wertung bleibt
    ("if(!inB.length)inB=C.filter(c=>c.price<=B*1.05);inB=floorL(inB);",
     "if(!inB.length)inB=C.filter(c=>c.price<=B*1.05);{const f=inB.filter(c=>!provC(c));if(f.length)inB=f}inB=floorL(inB);"),
    ("let PICK=null;\n", """let PICK=null;
/* Teile eines Vorschlags mit vorläufiger Wertung */
const partsOf=c=>c.g&&c.i!=null?[{g:c.g,i:c.i}]:(c.items||[]).map(x=>x.g&&findP(x.g[0],x.g[1])).filter(Boolean);
const provL=c=>partsOf(c).filter(x=>prov(x.g,x.i));
const provC=c=>provL(c).length>0;
const provNote=c=>{const L=provL(c);return L.length?`<div class="note pvw"><b>Vorläufige Wertung${L.length>1||partsOf(c).length>1?": "+L.map(x=>esc(x.g.products[x.i].n)).join(", "):""}.</b> ${esc((L[0].g.dw||{})[L[0].g.products[L[0].i].n]||"")} ${PICK&&PICK.C.some(x=>!provC(x))?"In deinem Budget gibt es kein passendes Gerät mit fester Wertung.":"In dieser Kategorie gibt es noch keine festen Wertungen."}</div>`:""};
"""),
    ('</div>\n    <ul class="pkg-items">', '</div>${kind==="emp"?provNote(c):""}\n    <ul class="pkg-items">'),
    ("    if(mf)return lead+`", "    if(provC(f)&&!provC(e))return lead+`${name(f)} hat nur eine vorläufige Wertung. ${((provL(f)[0].g.dw||{})[provL(f)[0].g.products[provL(f)[0].i].n])||\"\"} Empfohlen wird zuerst ein Gerät mit fester Wertung.`;\n    if(mf)return lead+`"),
    # Gerätefinder: feste Wertungen und lieferbare Geräte zuerst
    ('res.sort((a,b)=>sort==="price"?((priceOf', 'res.sort((a,b)=>sort==="price"||sort==="value"?(goneP(g.products[a.i])-goneP(g.products[b.i]))||sortV(a,b):(prov(g,a.i)-prov(g,b.i))||sortV(a,b));\n  function sortV(a,b){return sort==="price"?((priceOf'),
    (':(R.tot[b.i]-R.tot[a.i]));\n  const sel=(id,lab,opts,val)', ':(R.tot[b.i]-R.tot[a.i])}\n  const sel=(id,lab,opts,val)'),
    # Ranglisten: vorläufige Wertungen erst auf Wunsch
    ("const ok=g.products.map((_,i)=>passes(g,i,maxP,filt));", "const okA=g.products.map((_,i)=>passes(g,i,maxP,filt));const pvO=!st.sv&&firmN(g)>0;const pvH=i=>pvO&&prov(g,i);const ok=okA.map((v,i)=>v&&!pvH(i));pvNote(g,okA.filter((v,i)=>v&&prov(g,i)).length);"),
    ("sort((a,b)=>(ok[b]-ok[a])||(prov(g,a)-prov(g,b))||(K[b]-K[a]));", "sort((a,b)=>(pvH(a)-pvH(b))||(ok[b]-ok[a])||(prov(g,a)-prov(g,b))||(K[b]-K[a]));"),
    ('row.classList.toggle("out",!ok[i]);', 'row.classList.toggle("out",!ok[i]);row.classList.toggle("pvh",pvH(i));'),
    ("const hid=g.products.length-15;", "const allN=g.products.filter((_,i)=>!pvH(i)).length,hid=allN-15;"),
    ("Alle ${g.products.length} anzeigen</button>", "Alle ${allN} anzeigen</button>"),
    ('<div class="tie" id="tie" hidden></div>', '<div class="tie" id="tie" hidden></div><div class="pvn" id="pvn" role="status" hidden></div>'),
    ("function update(g,animate){\n", """/* Hinweis über der Liste: wie viele vorläufige Wertungen ausgeblendet sind */
function pvNote(g,n){const b=$("#pvn");if(!b)return;b.hidden=!n||!firmN(g);if(b.hidden)return;b.innerHTML=`<span>${n===1?"1 vorläufige Wertung":n+" vorläufige Wertungen"} ${st.sv?"eingeblendet":"ausgeblendet"}.</span> <button type="button" class="btn ghost sm">${st.sv?"Ausblenden":"Anzeigen"}</button>`;b.querySelector("button").addEventListener("click",()=>{st.sv=!st.sv;update(g,false);const x=$("#pvn button");if(x)x.focus()})}
function update(g,animate){
"""),
    # Antworten nur bis zum Schließen des Tabs merken (steht so im Datenschutz)
    ('st.advA=store.get("tk-adv",{});', 'const sess={get(k,d){try{const v=sessionStorage.getItem(k);return v==null?d:JSON.parse(v)}catch(e){return d}},set(k,v){try{sessionStorage.setItem(k,JSON.stringify(v))}catch(e){}}};try{localStorage.removeItem("tk-adv");localStorage.removeItem("tk-lastadv")}catch(e){}\nst.advA=sess.get("tk-adv",{});'),
    ('store.set("tk-adv",st.advA)', 'sess.set("tk-adv",st.advA)'),
    ('store.set("tk-lastadv",', 'sess.set("tk-lastadv",'),
    ('store.get("tk-lastadv",null)', 'sess.get("tk-lastadv",null)'),
    # Farbe der Browserleiste folgt der gewählten Darstellung
    ('else r.dataset.theme=st.theme}', 'else r.dataset.theme=st.theme;const d=st.theme==="dark"||st.theme==="auto"&&matchMedia("(prefers-color-scheme:dark)").matches;document.querySelectorAll("meta[name=theme-color]").forEach(m=>{m.content=d?"#0a0f1a":"#ffffff"})}\naddEventListener("storage",e=>{if(e.key==="tk-theme"){st.theme=store.get("tk-theme","auto");applyTheme();if(typeof thIcon==="function")thIcon()}});'),
    (";window.__tk=function(c){return eval(c)};", r"""/* ---------- Zurück-Taste und Neuladen im Berater ----------
   Jede Frage ist ein eigener Schritt im Browserverlauf. Im Verlauf steht nur die Position, die Antworten liegen in sessionStorage. */
(function(){
  const KEY="tk-quiz";let pop=false,skip=0,hold=false;
  const pos=()=>[Q.classic?1:0,Q.sec||"",Q.step,Q.adv?Q.adv.i:""].join("|");
  const all=()=>sess.get(KEY,{});
  const save=()=>{const S=all();S[Q.sec||""]=Q;sess.set(KEY,S)};
  const _rq=renderQuiz;
  renderQuiz=function(){const r=_rq.apply(this,arguments);if(hold||st.view!=="test"||!Q)return r;
    const k=pos(),s=history.state&&history.state.tkq;save();
    try{
      if(pop||!s)history.replaceState({tkq:{k,n:s?s.n:0,p:s?s.p:null}},"");
      else if(s.k!==k){if(Q.dir<0&&s.p===k){skip++;history.back()}else history.pushState({tkq:{k,n:s.n+1,p:s.k}},"","#test")}
    }catch(e){}
    return r};
  /* stellt eine Position aus dem Verlauf wieder her, mit den Antworten von jetzt oder aus sessionStorage */
  function restore(s,dir){const [c,sec,step,i]=s.k.split("|");
    const set=()=>{hold=false;if(sec&&(!Q||Q.sec!==sec||!!Q.classic!==(c==="1"))){const q=all()[sec];newQuiz();if(q)Object.assign(Q,q);Q.sec=sec;Q.classic=c==="1"}
      if(!Q)newQuiz();Q.step=+step;Q.dir=dir;if(i!==""){if(!Q.adv)Q.adv={id:sec,i:0,A:{},path:null};Q.adv.i=+i}
      pop=true;try{if(st.view!=="test")go("test",false);else renderQuiz()}finally{pop=false}};
    if(sec){hold=true;needSec(sec).then(set).catch(e=>{hold=false;loadErr(e)})}else set()}
  let cur=0;const n0=()=>{const s=history.state&&history.state.tkq;return s?s.n:cur};
  addEventListener("popstate",e=>{const s=e.state&&e.state.tkq,was=cur;cur=n0();if(skip){skip--;return}if(!s)return;
    if($("#drawer").classList.contains("show")&&s.n<was){closeDrawer();skip++;history.forward();return}
    restore(s,s.n<was?-1:1)});
  {const _p=history.pushState.bind(history),_r=history.replaceState.bind(history);history.pushState=(...a)=>{_p(...a);cur=n0()};history.replaceState=(...a)=>{_r(...a);cur=n0()}}
  const s0=history.state&&history.state.tkq;cur=n0();
  if(st.view==="test"&&s0&&s0.k.split("|")[1]&&!/^#b=/.test(location.hash))restore(s0,1);
})();
;window.__tk=function(c){return eval(c)};"""),
]
