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
function loadIdx(){if(IDX)return Promise.resolve(IDX);if(!idxP)idxP=fetch("/assets/search.json").then(function(r){return r.json()}).then(function(d){IDX=d.map(function(x){x.k=norm(x.n+" "+x.g+" "+(x.b||""));return x});return IDX});return idxP}
function norm(s){return String(s).toLowerCase().replace(/ä/g,"a").replace(/ö/g,"o").replace(/ü/g,"u").replace(/ß/g,"ss").replace(/[^a-z0-9]+/g," ").trim()}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function tier(v){return v>=85?1:v>=70?2:v>=55?3:4}
$$(".srch").forEach(function(box){
  var inp=$("input",box),res=$(".srch-res",box),sel=-1,items=[];
  function close(){box.classList.remove("open");sel=-1}
  function render(q){var n=norm(q);if(!n){close();return}
    var ws=n.split(" ");items=IDX.filter(function(x){return ws.every(function(w){return x.k.indexOf(w)>=0})});
    items.sort(function(a,b){var sa=norm(a.n).indexOf(n)===0?1:0,sb=norm(b.n).indexOf(n)===0?1:0;return sb-sa||b.s-a.s});
    items=items.slice(0,8);sel=-1;
    res.innerHTML=items.length?items.map(function(x,i){return '<a class="sr-i" role="option" id="sr'+i+'" href="'+x.u+'"><span class="th">'+(x.i?'<img src="'+x.i+'" alt="" loading="lazy">':'')+'</span><span><b>'+esc(x.n)+'</b><small>'+esc(x.g)+' · Platz '+x.r+'</small></span><span class="sc sm t'+tier(x.s)+'">'+Math.round(x.s)+'</span></a>'}).join("")
      :'<div class="sr-none">Nichts gefunden. Versuch es mit einer Marke, zum Beispiel „Samsung“ oder „Sony“.</div>';
    box.classList.add("open")}
  inp.addEventListener("focus",function(){loadIdx()});
  inp.addEventListener("input",function(){var q=inp.value;loadIdx().then(function(){if(inp.value===q)render(q)})});
  inp.addEventListener("keydown",function(e){var a=$$(".sr-i",res);
    if(e.key==="ArrowDown"||e.key==="ArrowUp"){if(!a.length)return;e.preventDefault();sel=(sel+(e.key==="ArrowDown"?1:-1)+a.length)%a.length;a.forEach(function(x,i){x.setAttribute("aria-selected",i===sel)});a[sel].scrollIntoView({block:"nearest"})}
    else if(e.key==="Enter"){var t=a[sel>=0?sel:0];if(t){e.preventDefault();location.href=t.href}}
    else if(e.key==="Escape"){inp.value="";close();inp.blur();document.querySelector("header.top").classList.remove("s-open")}});
  document.addEventListener("click",function(e){if(!box.contains(e.target)&&!e.target.closest(".s-btn"))close()});
});
var sb=$(".s-btn");if(sb)sb.addEventListener("click",function(){var h=$("header.top");h.classList.toggle("s-open");if(h.classList.contains("s-open")){var i=$(".srch input",h);i.focus()}});
document.addEventListener("keydown",function(e){if(e.key==="/"&&!/input|textarea|select/i.test((document.activeElement||{}).tagName||"")){var i=$(".srch input");if(i){e.preventDefault();if(getComputedStyle($(".srch")).display==="none")$("header.top").classList.add("s-open");i.focus()}}});

/* ---------- Rangliste sortieren und filtern ---------- */
$$("[data-rank]").forEach(function(wrap){
  var list=$(".rl",wrap),rows=$$(".rr",list),cnt=$("[data-cnt]",wrap),by="score",max=Infinity;
  function apply(){var vis=0;
    var s=rows.slice().sort(function(a,b){var pa=+a.dataset.p||1e9,pb=+b.dataset.p||1e9;
      if(by==="price")return pa-pb;if(by==="value")return (+b.dataset.v||0)-(+a.dataset.v||0);return (+a.dataset.r)-(+b.dataset.r)});
    s.forEach(function(r){var p=+r.dataset.p;var ok=max===Infinity||(p&&p<=max);r.hidden=!ok;if(ok)vis++;r.classList.toggle("fold",ok&&small()&&!open&&vis>FOLD);list.appendChild(r)});
    var em=$(".empty",wrap);if(em)em.hidden=vis>0;if(cnt)cnt.textContent=vis+" von "+rows.length;
    more.hidden=!small()||vis<=FOLD;more.textContent=open?"Weniger anzeigen":"Alle "+vis+" anzeigen";more.setAttribute("aria-expanded",open)}
  /* Handy: erst die Top 10, der Rest lässt sich aufklappen */
  var FOLD=10,open=false,mq=window.matchMedia("(max-width:760px)");function small(){return mq.matches}
  var more=document.createElement("button");more.type="button";more.className="btn ghost rl-more";more.hidden=true;list.insertAdjacentElement("afterend",more);
  more.addEventListener("click",function(){open=!open;apply();if(!open){var y=wrap.getBoundingClientRect().top+window.scrollY-120;window.scrollTo({top:y,behavior:RED?"auto":"smooth"})}});
  if(mq.addEventListener)mq.addEventListener("change",apply);else if(mq.addListener)mq.addListener(apply);
  apply();
  $$(".seg button",wrap).forEach(function(b){b.addEventListener("click",function(){by=b.dataset.sort;$$(".seg button",wrap).forEach(function(x){x.setAttribute("aria-pressed",x===b)});apply()})});
  var sl=$("select",wrap);if(sl)sl.addEventListener("change",function(){max=sl.value?+sl.value:Infinity;apply()});
});

/* ---------- News-Kalender (Startseite) ---------- */
$$("[data-ncal]").forEach(function(box){
  var ev;try{ev=JSON.parse($("script",box).textContent)}catch(e){return}
  var ST={neu:"Neu",bald:"Bald",geruecht:"Gerücht"},MON=["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"];
  function esc(t){return String(t==null?"":t).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function p2(n){return (n<10?"0":"")+n}
  var by={},dated=[],undated=[];ev.forEach(function(n){if(n.d){(by[n.d]=by[n.d]||[]).push(n);dated.push(n.d)}else undated.push(n)});dated.sort();
  var now=new Date(),today=now.getFullYear()+"-"+p2(now.getMonth()+1)+"-"+p2(now.getDate());
  /* Start: heute, sonst der nächste Termin, sonst der letzte */
  var sel=by[today]?today:(dated.filter(function(d){return d>=today})[0]||dated[dated.length-1]||null);
  var ym=sel?sel.slice(0,7):today.slice(0,7),minM=dated.length?dated[0].slice(0,7):ym,maxM=dated.length?dated[dated.length-1].slice(0,7):ym;
  if(today.slice(0,7)>maxM)maxM=today.slice(0,7);
  function card(n){var dt=n.d?(+n.d.slice(8))+". "+MON[+n.d.slice(5,7)-1]:(n.w||"");
    return '<article class="nc-i"><span class="m"><em class="st-'+esc(n.st)+'">'+esc(ST[n.st]||"News")+'</em>'+esc(dt)+(n.cat?' · '+esc(n.cat):'')+'</span><b>'+esc(n.t)+'</b>'+(n.s?'<p>'+esc(n.s)+'</p>':'')+(n.tag?'<p class="tag">'+esc(n.tag)+'</p>':'')+
      '<span class="lk">'+(n.u?'<a href="'+esc(n.u)+'">Im Kompass ansehen</a>':'')+(n.l||[]).map(function(l){return '<a href="'+esc(l[1])+'" target="_blank" rel="noopener nofollow">'+esc(l[0])+' ↗</a>'}).join("")+'</span></article>'}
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
      (undated.length?'<details class="box"><summary>Ohne festes Datum ('+undated.length+')</summary><div class="nc-und">'+undated.map(card).join("")+'</div></details>':'');
    $$("[data-m]",box).forEach(function(b){b.addEventListener("click",function(){var t=new Date(y,m+ +b.dataset.m,1);ym=t.getFullYear()+"-"+p2(t.getMonth()+1);draw()})});
    $$("[data-d]",box).forEach(function(b){b.addEventListener("click",function(){sel=b.dataset.d;draw();if(window.matchMedia("(max-width:860px)").matches){var c=$(".nc-day",box);if(c)c.scrollIntoView({behavior:RED?"auto":"smooth",block:"nearest"})}})})}
  draw();
});

/* ---------- Sprungleiste: aktiven Abschnitt markieren ---------- */
var jl=$$(".jump a");if(jl.length&&"IntersectionObserver" in window){var on=function(id){jl.forEach(function(a){a.classList.toggle("on",a.getAttribute("href")==="#"+id)})};
  var jo=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting)on(e.target.id)})},{rootMargin:"-30% 0px -60% 0px"});
  jl.forEach(function(a){var t=document.getElementById(a.getAttribute("href").slice(1));if(t)jo.observe(t)})}

/* ---------- Nach oben + Kaufleiste (Handy) ---------- */
var tt=$(".totop"),buy=$(".buybox"),sbar=$(".sticky-buy");
if(sbar)document.body.classList.add("has-sb");
function onScroll(){var y=window.scrollY||0;if(tt)tt.classList.toggle("on",y>900);
  if(sbar&&buy){var r=buy.getBoundingClientRect();sbar.classList.toggle("on",r.bottom<0)}}
window.addEventListener("scroll",onScroll,{passive:true});onScroll();
if(tt)tt.addEventListener("click",function(){window.scrollTo({top:0,behavior:RED?"auto":"smooth"})});
})();
