/* Technik Kompass – Bedien-Effekte: magnetische Buttons, Klick-Welle, Funken.
   Eigenständig (keine CSS-Datei nötig), läuft auf der Website und unter /app/.
   Bei „Bewegung reduzieren“ passiert hier nichts. */
(function(){
"use strict";
if(!Element.prototype.animate||(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches))return;
/* iOS wendet :active nur an, wenn ein Touch-Listener existiert */
document.addEventListener("touchstart",function(){},{passive:true});

/* ---------- Magnet: Buttons ziehen zum Mauszeiger (nur mit Maus) ----------
   Nutzt die Eigenschaft „translate“, damit vorhandene transform-Effekte erhalten bleiben. */
var MAG=".btn,.cta,.s-btn,.totop.on",REACH=30,MAXP=7,held=null,mx=0,my=0,raf=0;
function release(el){el.style.transition="";el.style.translate="";
  el.animate([{translate:el._mx+"px "+el._my+"px"},{translate:-el._mx*.35+"px "+-el._my*.35+"px",offset:.45},{translate:el._mx*.1+"px "+el._my*.1+"px",offset:.72},{translate:"0px 0px"}],{duration:520,easing:"ease-out"});
  el._mx=el._my=0}
function clamp(v){return Math.max(-MAXP,Math.min(MAXP,v))}
function pull(){raf=0;var best=null,bd=1e9,br=null;
  /* nur Buttons in der Nähe des Zeigers prüfen, statt alle auf der Seite zu vermessen */
  var seen=[];[[0,0],[REACH,0],[-REACH,0],[0,REACH],[0,-REACH]].forEach(function(o){
    var t=document.elementFromPoint(mx+o[0],my+o[1]);t=t&&t.closest(MAG);if(t&&seen.indexOf(t)<0)seen.push(t)});
  if(held&&held.isConnected&&seen.indexOf(held)<0)seen.push(held);
  seen.forEach(function(el){if(el.disabled)return;var r=el.getBoundingClientRect(),l=r.left-(el._mx||0),t=r.top-(el._my||0),
      dx=Math.max(l-mx,0,mx-l-r.width),dy=Math.max(t-my,0,my-t-r.height),d=Math.hypot(dx,dy);
    if(d<=REACH&&d<bd){bd=d;best=el;br={x:l+r.width/2,y:t+r.height/2}}});
  if(held&&held!==best)release(held);
  held=best;if(!best)return;
  best._mx=clamp((mx-br.x)*.24);best._my=clamp((my-br.y)*.34);
  best.style.transition="translate .16s ease-out,transform .2s,background .2s,box-shadow .2s,opacity .2s";
  best.style.translate=best._mx.toFixed(1)+"px "+best._my.toFixed(1)+"px"}
document.addEventListener("pointermove",function(e){if(e.pointerType!=="mouse")return;mx=e.clientX;my=e.clientY;if(!raf)raf=requestAnimationFrame(pull)},{passive:true});
document.documentElement.addEventListener("pointerleave",function(){if(held){release(held);held=null}});

/* ---------- Klick-Welle ab der Stelle, die berührt wurde ---------- */
var RIP=".btn,.cta,.s-btn,.totop,.chips a,.jump a,.seg button,.nc-nav,.cd.has,.tile,.pc,.use,.rr>a,details.box>summary,.chip,.opt",
    DARK=".btn:not(.ghost):not(.amz),.cta,.jump a.on";
function wave(el,x,y){var r=el.getBoundingClientRect(),R=Math.hypot(Math.max(x-r.left,r.right-x),Math.max(y-r.top,r.bottom-y)),
    big=r.width*r.height>40000,box=document.createElement("span"),dot=document.createElement("span");
  if(getComputedStyle(el).position==="static")el.style.position="relative";
  box.setAttribute("aria-hidden","true");
  box.style.cssText="position:absolute;inset:0;margin:0;padding:0;border-radius:inherit;overflow:hidden;pointer-events:none;z-index:2;display:block";
  dot.style.cssText="position:absolute;display:block;margin:0;padding:0;border-radius:50%;width:"+2*R+"px;height:"+2*R+"px;left:"+(x-r.left-R)+"px;top:"+(y-r.top-R)+"px;background:"+(el.matches(DARK)?"rgba(255,255,255,.38)":"rgba(31,94,255,"+(big?.12:.2)+")");
  box.appendChild(dot);el.appendChild(box);
  dot.animate([{transform:"scale(0)",opacity:1},{transform:"scale(1)",opacity:0}],{duration:big?700:560,easing:"cubic-bezier(.2,.7,.3,1)",fill:"forwards"}).onfinish=function(){box.remove()}}

/* ---------- Funken bei den Haupt-Buttons ---------- */
var COL=["#1f5eff","#00b3a4","#ffb703","#5b8cff"];
function sparks(x,y){var f=document.createDocumentFragment(),n=10;
  for(var i=0;i<n;i++){var s=document.createElement("i"),a=i/n*Math.PI*2+Math.random()*.5,d=34+Math.random()*30,w=i%3?6:9;
    s.setAttribute("aria-hidden","true");
    s.style.cssText="position:fixed;z-index:99;pointer-events:none;left:"+(x-w/2)+"px;top:"+(y-w/2)+"px;width:"+w+"px;height:"+w+"px;border-radius:"+(i%2?"50%":"2px")+";background:"+COL[i%COL.length];
    f.appendChild(s);(function(s,a,d){requestAnimationFrame(function(){
      s.animate([{transform:"translate(0,0) scale(1) rotate(0)",opacity:1},{transform:"translate("+Math.cos(a)*d+"px,"+(Math.sin(a)*d+10)+"px) scale(.2) rotate(200deg)",opacity:0}],{duration:620,easing:"cubic-bezier(.15,.7,.3,1)",fill:"forwards"}).onfinish=function(){s.remove()}})})(s,a,d)}
  document.body.appendChild(f)}

/* Auf „click“, damit Scrollen mit dem Finger nichts auslöst. Capture: vor den Klick-Handlern der Seite. */
document.addEventListener("click",function(e){if(!e.target.closest)return;var el=e.target.closest(RIP);if(!el||el.disabled)return;
  var x=e.clientX,y=e.clientY;if(!e.detail||(!x&&!y)){var r=el.getBoundingClientRect();x=r.left+r.width/2;y=r.top+r.height/2}
  wave(el,x,y);if(el.matches(".btn:not(.ghost),.cta"))sparks(x,y)},true);
})();
