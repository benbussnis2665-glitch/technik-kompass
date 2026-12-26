/* Technik Kompass – kleine Helfer für die statische Seite (ohne Bibliotheken) */
(function(){
"use strict";
var RED=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches;
var $=function(s,r){return (r||document).querySelector(s)},$$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};

/* ---------- 3D-Drehen: Sprite mit N Bildern im Raster, gezeichnet in ein Canvas ----------
   Flüssig auf iPhone/iPad: Das Bild wird einmal dekodiert, pro Bildschirm-Frame gibt es höchstens
   zwei drawImage-Aufrufe, Zwischenwinkel werden aus zwei Nachbarbildern überblendet,
   und nach dem Loslassen dreht das Modell mit Schwung aus. */
function Spin(el){
  var N=+el.dataset.frames||30,P=+el.dataset.per||N,C=+el.dataset.cols||P,R=Math.ceil(P/C),srcs=el.dataset.sprite.split(" "),
      cv=document.createElement("canvas"),cx=cv.getContext("2d"),ims=[],loaded=false,loading=false,waits=[],
      pos=0,shown=-1,raf=0,auto=false,tA=null,vel=0,lastT=0,
      down=false,x0=0,p0=0,moved=false,hx=[];
  cv.className="sp";cv.setAttribute("aria-hidden","true");el.appendChild(cv);
  function fit(){var d=Math.min(window.devicePixelRatio||1,2),w=Math.round((el.clientWidth||300)*d),h=Math.round((el.clientHeight||375)*d);
    if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;shown=-1}}
  /* Immer genau ein ganzes Bild zeichnen (nächstliegender Winkel). Kein Überblenden: das gab beim
     langsamen Ziehen Doppelkanten. Mit 120 Bildern (3° Abstand) wirkt das Drehen trotzdem flüssig. */
  function draw(){if(!loaded)return;var k=Math.round(((pos%N)+N)%N)%N;if(k===shown)return;shown=k;
    var im=ims[Math.floor(k/P)]||ims[0],j=k%P,fw=im.naturalWidth/C,fh=im.naturalHeight/R,W=cv.width,H=cv.height,s=Math.min(W/fw,H/fh),dw=fw*s,dh=fh*s,dx=(W-dw)/2,dy=(H-dh)/2;
    cx.clearRect(0,0,W,H);cx.imageSmoothingQuality="high";
    cx.drawImage(im,(j%C)*fw,Math.floor(j/C)*fh,fw,fh,dx,dy,dw,dh);
    el.classList.add("live")}
  function flush(){var w=waits;waits=[];w.forEach(function(f){f()})}
  function load(cb){if(cb)waits.push(cb);if(loaded){flush();return}if(loading)return;loading=true;
    var left=srcs.length;
    srcs.forEach(function(u,n){var i=new Image();i.decoding="async";
      var ok=function(){ims[n]=i;if(--left===0){loaded=true;fit();flush()}};
      i.onload=function(){if(i.decode)i.decode().then(ok,ok);else ok()};i.onerror=ok;i.src=u})}
  function kick(){if(!raf)raf=requestAnimationFrame(tick)}
  /* ein Takt pro Bildschirm-Frame: Schwung abbremsen und zeichnen */
  function tick(t){raf=0;var dt=lastT?Math.min(50,t-lastT):16;lastT=t;
    if(!down&&!auto){if(Math.abs(vel)>.0004){pos+=vel*dt;vel*=Math.pow(.994,dt)}else vel=0}
    draw();
    if(down||vel!==0)kick();else lastT=0}
  function intro(){if(RED||el.dataset.auto==="0")return;load(function(){if(down||auto)return;var t0=null,q0=pos,dur=+(el.dataset.dur||3600);auto=true;
    function step(t){if(!auto)return;if(t0===null)t0=t;var p=Math.min(1,(t-t0)/dur),e=p<.5?2*p*p:1-Math.pow(-2*p+2,2)/2;pos=q0+e*N;draw();
      if(p<1)requestAnimationFrame(step);else{auto=false;if(el.dataset.loop==="1")tA=setTimeout(intro,2600)}}
    requestAnimationFrame(step)})}
  function stopAuto(){auto=false;if(tA){clearTimeout(tA);tA=null}}
  /* Ziehen: Fingerbewegung wird nur gemerkt, gezeichnet wird im nächsten Frame */
  el.addEventListener("pointerdown",function(e){if(e.pointerType==="mouse"&&e.button!==0)return;down=true;moved=false;x0=e.clientX;p0=pos;vel=0;hx=[[e.timeStamp,e.clientX]];
    stopAuto();load();el.classList.add("drag");try{el.setPointerCapture(e.pointerId)}catch(_){}kick()});
  el.addEventListener("pointermove",function(e){if(!down)return;var dx=e.clientX-x0;if(Math.abs(dx)>3)moved=true;var w=el.clientWidth||300;
    pos=p0-dx/w*N*0.9;hx.push([e.timeStamp,e.clientX]);if(hx.length>6)hx.shift();kick()});
  function up(e){if(!down)return;down=false;el.classList.remove("drag");
    /* Schwung aus den letzten Bewegungen (nur wenn der Finger beim Loslassen noch in Bewegung war) */
    var n=hx.length,now=(e&&e.timeStamp)||0;
    if(n>1&&now-hx[n-1][0]<80){var a=hx[0],b=hx[n-1],dt=b[0]-a[0];if(dt>0){var w=el.clientWidth||300;vel=Math.max(-.08,Math.min(.08,-(b[1]-a[1])/dt/w*N*0.9))}}
    kick()}
  el.addEventListener("pointerup",up);el.addEventListener("pointercancel",up);el.addEventListener("lostpointercapture",up);
  el.addEventListener("click",function(e){if(moved){e.preventDefault();e.stopPropagation()}},true);
  el.addEventListener("keydown",function(e){if(e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();stopAuto();load(function(){vel=0;pos=Math.round(pos)+(e.key==="ArrowLeft"?2:-2);draw()})}});
  window.addEventListener("resize",function(){if(loaded){fit();draw()}},{passive:true});
  /* Sprite schon kurz vor dem Sichtbarwerden laden, beim Sichtbarwerden einmal drehen */
  if("IntersectionObserver" in window){
    var pre=new IntersectionObserver(function(es){if(es[0].isIntersecting){pre.disconnect();load()}},{rootMargin:"300px"});pre.observe(el);
    var io=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting){io.disconnect();setTimeout(intro,250)}})},{threshold:.5});io.observe(el)}
  else load();
}
$$(".spin[data-sprite]").forEach(Spin);

/* ---------- Zeichnungen: leichte 3D-Neigung beim Darüberfahren ---------- */
if(!RED)$$(".stage").forEach(function(st){var im=$(":scope>img",st);if(!im)return;
  st.addEventListener("pointermove",function(e){var r=st.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;
    im.style.transform="perspective(900px) rotateY("+(x*18).toFixed(1)+"deg) rotateX("+(-y*14).toFixed(1)+"deg) scale(1.03)"});
  st.addEventListener("pointerleave",function(){im.style.transform=""})});

/* ---------- Suche ---------- */
var IDX=null,idxP=null;
function loadIdx(){if(IDX)return Promise.resolve(IDX);if(!idxP)idxP=fetch("/assets/search.json").then(function(r){return r.json()}).then(function(d){IDX=d;return IDX});return idxP}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
/* Punkte kommen fertig gerundet aus dem Suchindex. Vorläufige Wertungen sind grau, ohne Wertung steht „–“ */
function tier(x){var v=x.s;return x.v||v==null?0:v>=85?1:v>=70?2:v>=55?3:4}
$$(".srch").forEach(function(box){
  var inp=$("input",box),res=$(".srch-res",box),sel=-1,items=[];
  function close(){box.classList.remove("open");inp.setAttribute("aria-expanded","false");inp.removeAttribute("aria-activedescendant");sel=-1}
  function render(q){if(!q.trim()){close();return}
    items=window.TKSuche(q,IDX,true).slice(0,8);sel=-1;
    res.innerHTML=items.length?items.map(function(x,i){if(x.cat)return '<a class="sr-i" role="option" aria-selected="false" id="sr'+i+'" href="'+x.u+'"><span class="th">'+(x.i?'<img src="'+x.i+'" alt="">':'')+'</span><span><b>'+esc(x.n)+'</b><small>Rangliste mit '+x.k+' Geräten</small></span><span class="go" aria-hidden="true">→</span></a>';return '<a class="sr-i" role="option" aria-selected="false" id="sr'+i+'" href="'+x.u+'"><span class="th">'+(x.i?'<img src="'+x.i+'" alt="" loading="lazy">':'')+'</span><span><b>'+esc(x.n)+'</b><small>'+esc(x.g)+(x.r?' · Platz '+x.r:x.s==null?' · noch keine Wertung':' · vorläufig')+(x.x?' · nicht lieferbar':x.p?' · ca. '+Math.round(x.p).toLocaleString('de-DE')+' €':'')+'</small></span><span class="sc sm t'+tier(x)+'">'+(x.s==null?'–':x.s)+(x.v&&x.s!=null||x.e?'<small title="'+(x.v?'vorläufige Wertung':'teils geschätzt')+'">≈</small>':'')+'</span></a>'}).join("")
      :'<div class="sr-none">Nichts gefunden. Versuch es mit einer Marke oder einem höheren Preis, zum Beispiel „Handy bis 400 €“.</div>';
    box.classList.add("open");inp.setAttribute("aria-expanded","true");inp.removeAttribute("aria-activedescendant")}
  inp.addEventListener("focus",function(){loadIdx()});
  inp.addEventListener("input",function(){var q=inp.value;loadIdx().then(function(){if(inp.value===q)render(q)})});
  inp.addEventListener("keydown",function(e){var a=$$(".sr-i",res);
    if(e.key==="ArrowDown"||e.key==="ArrowUp"){if(!a.length)return;e.preventDefault();sel=(sel+(e.key==="ArrowDown"?1:-1)+a.length)%a.length;a.forEach(function(x,i){x.setAttribute("aria-selected",i===sel)});inp.setAttribute("aria-activedescendant",a[sel].id);a[sel].scrollIntoView({block:"nearest"})}
    else if(e.key==="Enter"){var t=a[sel>=0?sel:0];if(t){e.preventDefault();location.href=t.href}}
    else if(e.key==="Escape"){inp.value="";close();inp.blur();document.querySelector("header.top").classList.remove("s-open")}});
  document.addEventListener("click",function(e){if(!box.contains(e.target)&&!e.target.closest(".s-btn"))close()});
});
/* ---------- Freier Vergleich auf /vergleich/ ---------- */
$$("[data-fv]").forEach(function(f){var sel=[null,null],btn=$("button",f),msg=$("[data-fvm]",f),M0=msg.textContent;
  var have={};$$('a[href^="/vergleich/"]').forEach(function(a){have[a.getAttribute("href")]=1});
  var sect=function(x){return x.u.split("/")[1]},slug=function(x){return x.u.split("/")[3]},key=function(x){return x.c+"/"+(x.k||slug(x))};
  function check(){var a=sel[0],b=sel[1],ok=a&&b&&a!==b&&sect(a)===sect(b);btn.disabled=!ok;
    msg.textContent=!a||!b?M0:a===b?"Wähl zwei verschiedene Geräte.":ok?a.n+" gegen "+b.n+".":"Diese beiden Geräte stammen aus verschiedenen Bereichen und lassen sich nicht direkt vergleichen."}
  $$("input",f).forEach(function(inp,n){var box=inp.parentNode,res=$(".srch-res",box),cur=-1,L=[];
    function shut(){box.classList.remove("open");inp.setAttribute("aria-expanded","false");inp.removeAttribute("aria-activedescendant");cur=-1}
    function take(x){sel[n]=x;inp.value=x.n;shut();check();var o=$$("input",f)[1-n];if(!sel[1-n])o.focus();else btn.focus()}
    inp.addEventListener("focus",loadIdx);
    inp.addEventListener("input",function(){sel[n]=null;check();var q=inp.value;if(!q.trim()){shut();return}
      loadIdx().then(function(){if(inp.value!==q)return;var o=sel[1-n];L=window.TKSuche(q,IDX).filter(function(x){return !x.cat&&(!o||x!==o&&sect(x)===sect(o))}).slice(0,6);cur=-1;
        res.innerHTML=L.length?L.map(function(x,i){return '<div class="sr-i" role="option" aria-selected="false" id="fv'+n+'-'+i+'" data-i="'+i+'"><span class="th">'+(x.i?'<img src="'+x.i+'" alt="">':'')+'</span><span><b>'+esc(x.n)+'</b><small>'+esc(x.g)+'</small></span></div>'}).join(""):'<div class="sr-none">Kein passendes Gerät gefunden.</div>';
        box.classList.add("open");inp.setAttribute("aria-expanded","true")})});
    res.addEventListener("mousedown",function(e){var d=e.target.closest(".sr-i");if(d){e.preventDefault();take(L[+d.dataset.i])}});
    inp.addEventListener("blur",function(){setTimeout(shut,150)});
    inp.addEventListener("keydown",function(e){var a=$$(".sr-i",res);if(!box.classList.contains("open")||!a.length)return;
      if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();cur=(cur+(e.key==="ArrowDown"?1:-1)+a.length)%a.length;a.forEach(function(x,i){x.setAttribute("aria-selected",i===cur)});inp.setAttribute("aria-activedescendant",a[cur].id)}
      else if(e.key==="Enter"){e.preventDefault();take(L[cur<0?0:cur])}else if(e.key==="Escape")shut()})});
  f.addEventListener("submit",function(e){e.preventDefault();if(btn.disabled)return;var a=sel[0],b=sel[1],u="/vergleich/"+slug(a)+"-vs-"+slug(b)+"/",r="/vergleich/"+slug(b)+"-vs-"+slug(a)+"/";
    location.href=have[u]?u:have[r]?r:"/app/#c="+key(a)+","+key(b)})});

var sb=$(".s-btn");if(sb)sb.addEventListener("click",function(){var h=$("header.top");h.classList.toggle("s-open");sb.setAttribute("aria-expanded",h.classList.contains("s-open"));if(h.classList.contains("s-open")){var i=$(".srch input",h);i.focus()}});
document.addEventListener("keydown",function(e){if(e.key==="/"&&!/input|textarea|select/i.test((document.activeElement||{}).tagName||"")){var i=$(".srch input");if(i){e.preventDefault();if(getComputedStyle($(".srch")).display==="none")$("header.top").classList.add("s-open");i.focus()}}});

/* ---------- Rangliste sortieren und filtern ---------- */
$$("[data-rank]").forEach(function(wrap){
  var list=$(".rl",wrap),rows=$$(".rr",list),div=$("[data-div]",list),divw=$("[data-divw]",list),cnt=$("[data-cnt]",wrap),by="score",max=Infinity,fc=$("[data-firm]",wrap),firm=!!fc,note=$("[data-pvn]",wrap);if(fc)fc.checked=true;
  function apply(anim){var vis=0,old=null,M=[],pvn=0;
    /* Vorher-Position nur von Zeilen im Bild lesen: Jede weitere Messung kostet bei 200 Geräten spürbar Zeit */
    if(anim===true&&!RED&&list.animate){old=new Map();var H0=window.innerHeight,L=list.children;
      for(var q=0;q<L.length;q++){var o=L[q];if(o.hidden||o.classList.contains("fold"))continue;var y0=o.getBoundingClientRect().top;if(y0>H0)break;if(y0>-200)old.set(o,y0)}}
    rows.forEach(function(r){if(r.classList.contains("rv")||r.classList.contains("wait")){r.classList.remove("rv","wait");r.classList.add("in")}});
    var s=rows.slice().sort(function(a,b){var pa=+a.dataset.p||1e9,pb=+b.dataset.p||1e9;
      if(by==="price")return ("gone" in a.dataset)-("gone" in b.dataset)||pa-pb; /* nicht lieferbar immer ans Ende */if(by==="value")return ("gone" in a.dataset)-("gone" in b.dataset)||("weak" in a.dataset)-("weak" in b.dataset)||(+b.dataset.v||0)-(+a.dataset.v||0);return (+a.dataset.r)-(+b.dataset.r)});
    var F=document.createDocumentFragment(),pv=0,wk=0,sm=small();
    s.forEach(function(r){var p=+r.dataset.p;var ok=max===Infinity||(p&&p<=max);if(ok&&"pv" in r.dataset){pvn++;if(firm)ok=false}r.hidden=!ok;if(ok)vis++;r.classList.toggle("fold",ok&&sm&&!open&&vis>FOLD);
      if(div&&by==="score"&&"pv" in r.dataset){if(!pv)F.appendChild(div);if(ok&&!r.classList.contains("fold"))pv++}
      if(divw&&by==="value"&&"weak" in r.dataset){if(!wk)F.appendChild(divw);if(ok&&!r.classList.contains("fold"))wk++}F.appendChild(r)});
    if(divw){divw.hidden=!wk;if(!wk)F.appendChild(divw)}
    if(div){div.hidden=!pv;if(by!=="score")F.appendChild(div)}list.appendChild(F);
    if(note){note.hidden=!pvn;$("span",note).textContent=(pvn===1?"1 vorläufige Wertung ":pvn+" vorläufige Wertungen ")+(firm?"ausgeblendet.":"eingeblendet.");$("button",note).textContent=firm?"Anzeigen":"Ausblenden"}
    var em=$(".empty",wrap);if(em)em.hidden=vis>0;if(cnt)cnt.textContent=vis+" von "+rows.length;
    more.hidden=!small()||vis<=FOLD;more.textContent=open?"Weniger anzeigen":"Alle "+vis+" anzeigen";more.setAttribute("aria-expanded",open);
    /* Zeilen gleiten an ihren neuen Platz. Nur was im Bild ist, wird bewegt. */
    if(old){var H=window.innerHeight,k=0;M=[];for(var j=0;j<s.length;j++){if(s[j].hidden||s[j].classList.contains("fold"))continue;var y1=s[j].getBoundingClientRect().top;if(y1>H)break;if(y1>-160)M.push([s[j],y1])}
      M.forEach(function(x){var o=old.get(x[0]),d=o===undefined?null:o-x[1];if(d!==null&&Math.abs(d)<1)return;
      var far=d===null||Math.abs(d)>H;
      x[0].animate(far?[{transform:"translateY("+(d<0?-40:40)+"px)",opacity:0},{transform:"none",opacity:1}]:[{transform:"translateY("+d+"px)"},{transform:"none"}],{duration:460,delay:Math.min(k++,8)*22,easing:"cubic-bezier(.2,.8,.2,1)",fill:"backwards"})})}}
  /* Handy: erst die Top 10, der Rest lässt sich aufklappen */
  var FOLD=10,open=false,mq=window.matchMedia("(max-width:760px)");function small(){return mq.matches}
  var more=document.createElement("button");more.type="button";more.className="btn ghost rl-more";more.hidden=true;list.insertAdjacentElement("afterend",more);
  more.addEventListener("click",function(){open=!open;apply(true);if(!open){var y=wrap.getBoundingClientRect().top+window.scrollY-120;window.scrollTo({top:y,behavior:RED?"auto":"smooth"})}});
  if(mq.addEventListener)mq.addEventListener("change",function(){apply()});else if(mq.addListener)mq.addListener(function(){apply()});
  apply();
  /* gleitende Markierung hinter dem gewählten Sortier-Knopf */
  var seg=$(".seg",wrap),th=null;if(seg){th=document.createElement("i");th.className="seg-th";th.setAttribute("aria-hidden","true");seg.insertBefore(th,seg.firstChild);seg.classList.add("has-th")}
  function thumb(){if(!th)return;var b=$("button[aria-pressed=true]",seg);if(b){th.style.width=b.offsetWidth+"px";th.style.transform="translateX("+b.offsetLeft+"px)"}}
  thumb();window.addEventListener("resize",thumb,{passive:true});
  $$(".seg button",wrap).forEach(function(b){b.addEventListener("click",function(){by=b.dataset.sort;$$(".seg button",wrap).forEach(function(x){x.setAttribute("aria-pressed",x===b)});thumb();apply(true)})});
  var sl=$("select",wrap);if(sl)sl.addEventListener("change",function(){max=sl.value?+sl.value:Infinity;apply(true)});
  /* Höchstpreis aus der Adresse (?bis=300), so verlinken Suche und Startseite gefilterte Listen */
  var pb=+(/[?&]bis=(\d+)/.exec(location.search)||[])[1];if(sl&&pb){if(!$$("option",sl).some(function(o){return +o.value===pb})){var no=document.createElement("option");no.value=pb;no.textContent=pb.toLocaleString("de-DE")+" €";sl.appendChild(no)}sl.value=pb;max=pb;apply()}
  if(fc)fc.addEventListener("change",function(){firm=fc.checked;apply(true)});
  if(note)$("button",note).addEventListener("click",function(){firm=fc.checked=!firm;apply(true)});
});

/* ---------- Handy: lange Blöcke kürzen (data-fold = Anzahl, die stehen bleibt) ---------- */
$$("[data-fold]").forEach(function(box){var n=+box.dataset.fold,kids=[].slice.call(box.children);if(kids.length<=n+1)return;
  kids.slice(n).forEach(function(k){k.classList.add("fo")});box.classList.add("folded");
  var b=document.createElement("button");b.type="button";b.className="btn ghost fo-more";b.textContent=box.dataset.more;b.setAttribute("aria-expanded","false");box.insertAdjacentElement("afterend",b);
  b.addEventListener("click",function(){var c=box.classList.toggle("folded");b.textContent=c?box.dataset.more:"Weniger anzeigen";b.setAttribute("aria-expanded",!c);if(c)box.scrollIntoView({behavior:RED?"auto":"smooth",block:"nearest"})})});

/* ---------- Preise älter als 30 Tage markieren (Datum steht im HTML) ---------- */
$$(".pold[data-pd]").forEach(function(el){if(Date.now()-new Date(el.dataset.pd+"T00:00:00")>31*864e5){if(!el.textContent)el.textContent="Preis vom "+el.dataset.pd.split("-").reverse().join(".")+", veraltet";el.hidden=false;var m=el.nextElementSibling;if(m&&m.hasAttribute("data-mp"))m.hidden=true}});

/* Preis-Tipp nur mit Preisen, die höchstens 30 Tage alt sind */
$$("[data-tipd]").forEach(function(el){if(Date.now()-new Date(el.dataset.tipd+"T00:00:00")>31*864e5)el.textContent="Kein Preis-Tipp: Dafür fehlen Preise, die höchstens 30 Tage alt sind."});

/* Startseite: läuft ein Preis ab, verschwindet er ganz */
$$("[data-hp]").forEach(function(el){if(Date.now()-new Date(el.dataset.hp+"T00:00:00")>31*864e5){el.textContent="Kein aktueller Preis";el.className="muted"}});

/* ---------- Hell und dunkel umschalten (gleiche Einstellung wie im Berater) ---------- */
var tb=$(".t-btn"),DQ=window.matchMedia&&matchMedia("(prefers-color-scheme:dark)"),root=document.documentElement;
function isDark(){var t=root.getAttribute("data-theme");return t?t==="dark":!!(DQ&&DQ.matches)}
function themeUi(){var d=isDark(),l=d?"Helles Design einschalten":"Dunkles Design einschalten";if(tb){tb.setAttribute("aria-label",l);tb.title=l}
  if(root.getAttribute("data-theme"))$$("meta[name=theme-color]").forEach(function(m){m.content=d?"#0a0f1a":"#ffffff"})}
if(tb){tb.addEventListener("click",function(){var t=isDark()?"light":"dark";root.setAttribute("data-theme",t);try{localStorage.setItem("tk-theme",JSON.stringify(t))}catch(e){}themeUi()});themeUi();
  if(DQ&&DQ.addEventListener)DQ.addEventListener("change",themeUi);
  window.addEventListener("storage",function(e){if(e.key!=="tk-theme")return;var t=null;try{t=JSON.parse(e.newValue)}catch(_){}if(t==="dark"||t==="light")root.setAttribute("data-theme",t);else root.removeAttribute("data-theme");themeUi()});
  window.addEventListener("pageshow",function(e){if(!e.persisted)return;try{var t=JSON.parse(localStorage.getItem("tk-theme"));if(t==="dark"||t==="light")root.setAttribute("data-theme",t)}catch(_){}themeUi()})}

/* ---------- News-Kalender (Startseite) ---------- */
$$("[data-ncal]").forEach(function(box){
  var ev;try{ev=JSON.parse($("script",box).textContent)}catch(e){return}
  var ST={neu:"Neu",bald:"Bald",geruecht:"Gerücht",vorbei:"Termin vorbei, Ergebnis offen"},MON=["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"];
  function esc(t){return String(t==null?"":t).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function p2(n){return (n<10?"0":"")+n}
  var by={},dated=[],undated=[];ev.forEach(function(n){if(n.d){(by[n.d]=by[n.d]||[]).push(n);dated.push(n.d)}else undated.push(n)});dated.sort();
  var now=new Date(),today=now.getFullYear()+"-"+p2(now.getMonth()+1)+"-"+p2(now.getDate());
  /* Vergangene Termine nie unter „Bald“, auch wenn die Seite länger nicht neu gebaut wurde */
  ev.forEach(function(n){if(n.end&&n.end<today)n.st="vorbei"});
  /* Start: heute, sonst der nächste Termin, sonst der letzte */
  var sel=by[today]?today:(dated.filter(function(d){return d>=today})[0]||dated[dated.length-1]||null);
  var ym=sel?sel.slice(0,7):today.slice(0,7),minM=dated.length?dated[0].slice(0,7):ym,maxM=dated.length?dated[dated.length-1].slice(0,7):ym;
  if(today.slice(0,7)>maxM)maxM=today.slice(0,7);
  function card(n){var dt=n.d?(+n.d.slice(8))+". "+MON[+n.d.slice(5,7)-1]:(n.w||"");
    return '<article class="nc-i"><span class="m"><em class="st-'+esc(n.st)+'">'+esc(ST[n.st]||"News")+'</em>'+esc(dt)+(n.cat?' · '+esc(n.cat):'')+'</span><b>'+esc(n.t)+'</b>'+(n.s?'<p>'+esc(n.s)+'</p>':'')+(n.tag?'<p class="tag">'+esc(n.tag)+'</p>':'')+
      '<span class="lk">'+(n.u?'<a href="'+esc(n.u)+'">Im Kompass ansehen</a>':'')+(n.l||[]).map(function(l){return '<a href="'+esc(l[1])+'" target="_blank" rel="noopener nofollow">'+esc(l[0])+' ↗</a>'}).join("")+'</span></article>'}
  function slide(q,x,y){var el=$(q,box);if(el&&!RED&&el.animate)el.animate([{opacity:0,transform:"translate("+x+"px,"+y+"px)"},{opacity:1,transform:"none"}],{duration:320,easing:"cubic-bezier(.2,.8,.2,1)"})}
  /* Aufgeklappte Gruppen bleiben offen, wenn der Kalender neu gezeichnet wird */
  var opn={};
  function fold(k,t,L){return L.length?'<details class="box" data-f="'+k+'"'+(opn[k]?' open':'')+'><summary>'+t+' ('+L.length+')</summary><div class="nc-und">'+L.map(card).join("")+'</div></details>':''}
  function draw(){var y=+ym.slice(0,4),m=+ym.slice(5,7)-1,days=new Date(y,m+1,0).getDate(),lead=(new Date(y,m,1).getDay()+6)%7,cells="",cnt=0;
    for(var k=0;k<lead;k++)cells+='<span class="cd e"></span>';
    for(var d=1;d<=days;d++){var key=ym+"-"+p2(d),L=by[key]||[];cnt+=L.length;
      cells+='<button type="button" class="cd'+(L.length?" has":"")+(key===today?" now":"")+(key===sel?" sel":"")+'" data-d="'+key+'"'+(L.length?' aria-label="'+d+'. '+MON[m]+': '+L.length+' Termin'+(L.length>1?'e':'')+'"':' disabled')+'><span>'+d+'</span>'+
        L.slice(0,2).map(function(n){return '<em class="st-'+esc(n.st)+'">'+esc(n.t.split(/[:–]/)[0].slice(0,28))+'</em>'}).join("")+(L.length>2?'<em class="more">+'+(L.length-2)+'</em>':'')+'</button>'}
    var list=sel&&by[sel]&&sel.slice(0,7)===ym?by[sel]:null;
    box.innerHTML='<div class="nc"><div class="nc-cal"><div class="nc-h"><button type="button" class="nc-nav" data-m="-1" aria-label="Voriger Monat"'+(ym<=minM?" disabled":"")+'>‹</button><b>'+MON[m]+' '+y+'</b><span>'+cnt+' Termin'+(cnt===1?'':'e')+'</span><button type="button" class="nc-nav" data-m="1" aria-label="Nächster Monat"'+(ym>=maxM?" disabled":"")+'>›</button></div>'+
      '<div class="nc-g">'+["Mo","Di","Mi","Do","Fr","Sa","So"].map(function(w){return '<span class="cw">'+w+'</span>'}).join("")+cells+'</div>'+
      '<p class="nc-leg"><span class="st-neu">Neu</span><span class="st-bald">Bald</span><span class="st-geruecht">Gerücht</span></p></div>'+
      '<div class="nc-day" aria-live="polite">'+(list?'<h3>'+(+sel.slice(8))+'. '+MON[m]+'</h3>'+list.map(card).join(""):'<p class="muted">Tippe auf einen Tag mit Termin für die Details.</p>')+'</div></div>'+
      fold("fest","Fest angekündigt, noch ohne Datum",undated.filter(function(n){return n.st==="bald"||n.st==="neu"}))+fold("past","Termin vorbei, Ergebnis offen",undated.filter(function(n){return n.st==="vorbei"}))+fold("ger","Gerüchte",undated.filter(function(n){return n.st==="geruecht"}));
    $$("details[data-f]",box).forEach(function(d){d.addEventListener("toggle",function(){opn[d.dataset.f]=d.open})});
    $$("[data-m]",box).forEach(function(b){b.addEventListener("click",function(){var t=new Date(y,m+ +b.dataset.m,1);ym=t.getFullYear()+"-"+p2(t.getMonth()+1);draw();slide(".nc-g",+b.dataset.m*28,0);slide(".nc-day",0,10)})});
    $$("[data-d]",box).forEach(function(b){b.addEventListener("click",function(){sel=b.dataset.d;draw();slide(".nc-day",0,14);if(window.matchMedia("(max-width:860px)").matches){var c=$(".nc-day",box);if(c)c.scrollIntoView({behavior:RED?"auto":"smooth",block:"nearest"})}})})}
  draw();
});

/* ---------- Sprungleiste: aktiven Abschnitt markieren ---------- */
var jl=$$(".jump a");if(jl.length&&"IntersectionObserver" in window){var on=function(id){jl.forEach(function(a){a.classList.toggle("on",a.getAttribute("href")==="#"+id)})};
  var jo=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting)on(e.target.id)})},{rootMargin:"-30% 0px -60% 0px"});
  /* oberhalb des ersten Abschnitts ist noch nichts aktiv */
  var j1=document.getElementById(jl[0].getAttribute("href").slice(1));
  if(j1)window.addEventListener("scroll",function(){if(j1.getBoundingClientRect().top>window.innerHeight*.6)on("")},{passive:true});
  jl.forEach(function(a){var t=document.getElementById(a.getAttribute("href").slice(1));if(t)jo.observe(t)})}

/* ---------- Kategorienleiste: aktive Kategorie ins Bild holen ---------- */
var cur=$(".cats-in a[aria-current]");if(cur){var cb=cur.parentNode;cb.scrollLeft=Math.max(0,cur.offsetLeft-(cb.clientWidth-cur.offsetWidth)/2)}

/* ---------- Bewegung: Einblenden, Balken, Zähler, Kartenneigung, Kompassnadel ---------- */
if(!RED&&"IntersectionObserver" in window){
  /* Nur Elemente unterhalb des sichtbaren Bereichs werden versteckt und beim Scrollen eingeblendet.
     Alles, was beim Laden schon zu sehen ist, bleibt stehen (kein Flackern, schneller Seitenaufbau). */
  var vh=window.innerHeight,RV=".sec-h,.tile,.sec .pc,.winner,.step,.rr,.use,.mth,.card,.band,.spec>div,.tk,.verdict,.sec .chips",
      ro=new IntersectionObserver(function(es){var k=0;es.forEach(function(x){if(!x.isIntersecting)return;ro.unobserve(x.target);show(x.target,Math.min(k++,6)*55)})},{rootMargin:"0px 0px -6% 0px"});
  function show(el,d){el.style.transitionDelay=d+"ms";el.classList.add("in");el.classList.remove("wait");
    setTimeout(function(){el.classList.remove("rv");el.style.transitionDelay=""},d+650)}
  $$(RV).map(function(el){return [el,el.getBoundingClientRect().top]}).forEach(function(x){if(x[1]<vh)return;x[0].classList.add("rv","wait");ro.observe(x[0])});
  /* Balken in „Bewertung im Detail“ und Preisverlauf zeichnen sich beim Sichtbarwerden */
  var bo=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting){bo.unobserve(x.target);x.target._bar.classList.remove("wait")}})},{threshold:.25});
  /* Beobachtet wird der Kasten: Der Preisverlauf ist anfangs per clip-path ganz abgeschnitten und gälte selbst nie als sichtbar */
  $$(".calcs,.pchart").forEach(function(el){var o=el.parentNode;o._bar=el;el.classList.add("wait");bo.observe(o)});

  /* Wertungsring zählt hoch */
  $$(".ring").forEach(function(r){var b=$("b",r),end=parseFloat(r.style.getPropertyValue("--p")),txt=b&&b.textContent,n=+txt;if(!b||!end||!n)return;
    var co=new IntersectionObserver(function(es){if(!es[0].isIntersecting)return;co.disconnect();var t0=null;
      requestAnimationFrame(function step(t){if(t0===null)t0=t;var p=Math.min(1,(t-t0)/1100),q=1-Math.pow(1-p,3);
        r.style.setProperty("--p",(end*q).toFixed(2));b.textContent=p<1?Math.round(n*q):txt;if(p<1)requestAnimationFrame(step)})},{threshold:.4});co.observe(r)});

  /* Karten: Lichtschein und leichte Neigung folgen der Maus */
  if(matchMedia("(hover:hover) and (pointer:fine)").matches){
    var GL=".pc,.tile,.use,.step,.rr>a,.vc",TI=".pc,.tile",hot=null,he=null,hr=0;
    document.documentElement.classList.add("fx-hover");
    var cool=function(){if(hot){hot.classList.remove("hot");hot.style.transform="";hot=null}};
    document.addEventListener("pointermove",function(e){if(e.pointerType!=="mouse")return;he=e;if(!hr)hr=requestAnimationFrame(function(){hr=0;
      var c=he.target.closest&&he.target.closest(GL);if(c!==hot)cool();if(!c)return;hot=c;c.classList.add("hot");
      var r=c.getBoundingClientRect(),x=(he.clientX-r.left)/r.width,y=(he.clientY-r.top)/r.height;
      c.style.setProperty("--mx",(x*100).toFixed(1)+"%");c.style.setProperty("--my",(y*100).toFixed(1)+"%");
      if(c.matches(TI)&&!c.classList.contains("rv"))c.style.transform="perspective(900px) translateY(-4px) rotateX("+((.5-y)*5).toFixed(2)+"deg) rotateY("+((x-.5)*6).toFixed(2)+"deg)"})},{passive:true});
    document.documentElement.addEventListener("pointerleave",cool)}

  /* Kompass: Die Nadel zeigt zur Maus. Auf dem Handy schwingt sie beim Scrollen und pendelt sich ein. */
  $$(".compass").forEach(function(c){var nd=$(".needle",c),a=-70,v=0,goal=40,run=false,vis=false,ly=window.scrollY,last=0;
    function wake(){if(vis&&!run){run=true;last=0;requestAnimationFrame(tick)}}
    function tick(t){var dt=last?Math.min(32,t-last)/16.7:1;last=t;var d=((goal-a+540)%360+360)%360-180;
      v=(v+d*.022*dt)*Math.pow(.93,dt);a+=v*dt;nd.style.transform="rotate("+a.toFixed(2)+"deg)";
      if(vis&&(Math.abs(d)>.1||Math.abs(v)>.02))requestAnimationFrame(tick);else run=false}
    new IntersectionObserver(function(es){vis=es[0].isIntersecting;wake()}).observe(c);
    document.addEventListener("pointermove",function(e){if(!vis||e.pointerType!=="mouse")return;var r=c.getBoundingClientRect();
      goal=Math.atan2(e.clientY-r.top-r.height/2,e.clientX-r.left-r.width/2)*180/Math.PI+90;wake()},{passive:true});
    window.addEventListener("scroll",function(){var y=window.scrollY,d=y-ly;ly=y;if(vis){v+=Math.max(-5,Math.min(5,d*.09));wake()}},{passive:true})});

  /* Seitenwechsel: Das angetippte Gerätebild wächst in die Geräteseite (Browser mit View Transitions) */
  if("startViewTransition" in document)document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a.pc,.rr>a,a.use,a.tile,.vc a");
    if(!a||e.defaultPrevented||e.metaKey||e.ctrlKey||e.shiftKey)return;var im=$(".ph img,.art img",a);if(!im)return;
    $$(".stage .spin,.stage>img,.phead .art,.vt-hero").forEach(function(x){x.style.viewTransitionName="none";x.classList.remove("vt-hero")});
    im.style.viewTransitionName="geraet";im.classList.add("vt-hero")});
}

/* ---------- Nach oben + Kaufleiste (Handy) ---------- */
var tt=$(".totop"),buy=$(".buybox"),sbar=$(".sticky-buy");
if(sbar)document.body.classList.add("has-sb");
var DE=document.documentElement,lastY=window.scrollY||0;DE.classList.toggle("mit-sprung",!!$(".jump"));
function onScroll(){var y=window.scrollY||0;if(tt)tt.classList.toggle("on",y>900);
  /* Richtung merken, kleine Zitterer beim Tippen zählen nicht */
  if(Math.abs(y-lastY)>6||y<140){DE.classList.toggle("runter",y>lastY&&y>=140);lastY=y}
  DE.classList.toggle("gescrollt",y>140);
  if(sbar&&buy){var r=buy.getBoundingClientRect(),on=r.bottom<0;sbar.classList.toggle("on",on);DE.classList.toggle("mit-kauf",on&&getComputedStyle(sbar).display!=="none")}}
window.addEventListener("scroll",onScroll,{passive:true});onScroll();
if(tt)tt.addEventListener("click",function(){window.scrollTo({top:0,behavior:RED?"auto":"smooth"})});
})();
