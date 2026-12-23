/* Wertungen und Rechenweg aus der Original-Seite holen.
   Aufruf: node tools/scores.js $PWD/src/original.html $PWD/src/scores.json
   Schreibt scores.json (Punkte) und daneben calc.json (Rechenweg je Einzelpunkt). Rechnet selbst nichts neu:
   Punkte, Formeltexte und Marktvergleich kommen aus window.TK und dem Formel-Rechner FX der Seite. */
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
p.on('pageerror',e=>console.error('pageerr',String(e).slice(0,200)));
await p.goto('file://'+process.argv[2],{waitUntil:'load'});await p.waitForTimeout(1500);
const out=await p.evaluate(()=>{const T=window.TK;if(!T)return null;const r={},calc={};
 const X=window.__tk("({FX,isEst,evSrc})"),{FX,isEst,evSrc}=X,r6=x=>+x.toFixed(6);
 for(const g of T.DATA.groups){const p0=g.profiles[0];const R=T.scoreAll(g,{w:p0.w,p:p0.p||0,e:0},[]);
  r[g.id]={cats:g.cats.map(c=>c.n),prof:g.profiles.map(x=>x.n),items:g.products.map((pr,i)=>({n:pr.n,tot:+R.tot[i].toFixed(2),x:r6(R.tot[i]),ca:R.ca.map(c=>+(c[i]||0).toFixed(2)),price:(T.priceOf?T.priceOf(g,i):null)}))};
  /* Art je Einzelpunkt: m Messwert+Formel, a abgeleitet, t Testurteil, f fester Wert mit Begründung. e:1 = geschätzt (≈) */
  const sub=(c,ci,s,i)=>{const k=s._c&&s._c[i],o={v:s.v[i]};
   if(k&&k.der)return {...o,k:'a',txt:k.txt};
   if(k&&k.ex){const e=k.lab==="Geschätzt"||/^noch kein Wert/.test(k.ex);return {...o,k:'f',txt:k.ex,...(e?{e:1}:{})}}
   if(k){let F=null;for(const f of s.f)if(FX.one(g,c,i,f)){F=f;break}
    const S=F.src,raw=FX.src(g,c,i,S),ev=S.ev&&(S.cat?g.cats.find(z=>z.n===S.cat):c).ev.find(e=>e.l===S.ev),q=ev?evSrc(ev,g.products[i]):null;
    return {...o,k:'m',m:raw,u:F.u||(ev&&ev.u)||"",l:k.lbl,txt:k.txt,q:q?q:S.sp?["Datenblatt: "+S.sp,null]:S.fx?["Datenblatt",null]:null,...(ev&&ev.n&&!q?{n:ev.n}:{}),...(k.est?{e:1}:{})}}
   return {...o,k:'t',...(isEst(g,ci,i)?{e:1,txt:c.est.t}:{})}};
  calc[g.id]={w:p0.w,cats:g.cats.map((c,ci)=>{const q=T.NORM[g.id]&&T.NORM[g.id][ci];
    return {n:c.n,best:q?r6(q.best):null,kk:q?r6(q.kk):null,subs:c.subs.map(s=>[s.n,s.w==null?1:s.w])}}),
   items:g.products.map((pr,i)=>({n:pr.n,c:g.cats.map((c,ci)=>({raw:r6(T.rawCat(g,ci,i)),r:r6(R.ca[ci][i]),s:c.subs.map(s=>sub(c,ci,s,i))}))}))}}
 return {r,calc}});
if(!out){console.error('no TK');process.exit(1)}
fs.writeFileSync(process.argv[3],JSON.stringify(out.r));
fs.writeFileSync(path.join(path.dirname(process.argv[3]),'calc.json'),JSON.stringify(out.calc));
console.log(Object.keys(out.r).length);await b.close()})();
