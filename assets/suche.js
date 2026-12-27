/* Technik Kompass – Suche für die Seite und den Berater: Umlaute, Tippfehler, Synonyme, Treffer im Namen zuerst.
   TKSuche(Eingabe, Liste, mitRanglisten) erwartet Einträge mit n (Name), c (Id der Rangliste), g (Titel der Rangliste), b (Untertitel), s (Punkte).
   Füllwörter („günstiges“, „bestes“, „kaufen“) zählen nicht. Mit mitRanglisten stehen passende Ranglisten oben (Einträge mit cat, brauchen u in der Liste). */
(function(){
"use strict";
/* ae/oe/ue wie ä/ö/ü behandeln, damit „Kopfhoerer“ und „Kopfhörer“ gleich sind */
function norm(s){return String(s).toLowerCase().replace(/ä|ae/g,"a").replace(/ö|oe/g,"o").replace(/ü|ue/g,"u").replace(/ß/g,"ss").replace(/&/g," und ").replace(/\+/g," plus ").replace(/[^a-z0-9]+/g," ").trim()}
/* Andere Wörter für eine ganze Rangliste */
var KW={handys:"handy smartphone telefon phone",tvs:"fernseher smart tv oled qled mini led",tablets:"tablet pad",ereader:"ebook reader e-book kindle",
  laptops:"laptop notebook ultrabook",creator:"laptop notebook","gaming-laptops":"laptop notebook gaming","budget-laptops":"laptop notebook günstig chromebook",minipcs:"mini pc computer rechner",
  "in-ear":"kopfhörer ohrhörer earbuds in ear bluetooth","over-ear":"kopfhörer over ear bluetooth","sport-hp":"kopfhörer sport open ear","studio-hp":"kopfhörer studio",iem:"kopfhörer in ear monitor",headsets:"kopfhörer headset gaming",
  watches:"smartwatch uhr sportuhr fitness tracker armband",rings:"smart ring","monitors-gaming":"monitor bildschirm display","monitors-office":"monitor bildschirm display",
  chargers:"ladegerät netzteil charger ladestecker",cables:"kabel ladekabel usb c",powerbanks:"powerbank akku",wireless:"ladestation kabellos wireless charger magsafe qi",cases:"hülle case schutzhülle",
  ssds:"ssd festplatte speicher extern",powerstations:"powerstation stromspeicher",routers:"router wlan wifi fritzbox",printers:"drucker printer",webcams:"webcam kamera",printers3d:"3d drucker",
  cameras:"kamera systemkamera fotoapparat dslm",compacts:"kamera kompaktkamera digitalkamera",actioncams:"action cam kamera",seccams:"überwachungskamera sicherheitskamera kamera",drones:"drohne drone",
  beamer:"beamer projektor",streamers:"streaming stick tv box",consoles:"konsole spielekonsole handheld",mice:"maus mouse",keyboards:"tastatur keyboard",
  soundbars:"soundbar tv lautsprecher",hifi:"lautsprecher boxen hifi",multiroom:"lautsprecher wlan box",bluetooth:"lautsprecher bluetooth box party",avr:"av receiver verstärker",
  "hk-front":"lautsprecher heimkino","hk-center":"lautsprecher heimkino center","hk-sub":"subwoofer bass heimkino","hk-atmos":"lautsprecher heimkino dolby atmos","hk-sets":"heimkino set lautsprecher",
  robots:"saugroboter staubsauger roboter",stickvacs:"staubsauger akkusauger",wetvacs:"wischsauger nass trocken sauger",mowers:"mähroboter rasenmäher",airfryers:"airfryer heissluftfritteuse",coffee:"kaffeemaschine kaffeevollautomat",washers:"waschmaschine"};
/* Wörter ohne eigene Bedeutung. Sie fallen nur weg, wenn danach noch etwas übrig ist. */
var FILL={};("günstig günstige günstiges günstiger günstigen günstigste günstigstes günstigster billig billige billiges billiger billigste billigstes preiswert preiswerte preiswertes preiswerter gut gute gutes guter guten beste bestes bester besten top neu neue neues neuer neueste neuestes test tests testsieger vergleich rangliste empfehlung kaufen welche welches welcher "+
  "der die das ein eine einen einem einer und oder für mit unter bis um ab zu zum zur von im in euro eur preis preise").split(" ").forEach(function(w){FILL[norm(w)]=1});
function strip(q){var w=q.split(" ").filter(function(x){return x&&!FILL[x]});return w.length?w.join(" "):q}
/* Preisangaben aus der Eingabe lesen: „unter 300“, „bis 1.000 €“, „300 euro“, „ab 500“, „günstig“. Liefert den Rest der Eingabe (q) und lo, hi, cheap. */
function price(s){var r={cheap:false},U="(?:\\s*(?:€|euro|eur)(?![a-zäöü]))",N="(\\d{1,3}(?:[. ]\\d{3})+|\\d{2,5})(?:,\\d+)?(?!\\s*(?:zoll|gb|tb|mah|wh|w|watt|kg|g|hz|mp|l|liter|cm|mm|m2|\"|\\d))";
  function num(x){return +x.replace(/[. ]/g,"")}
  s=" "+s.toLowerCase()+" ";
  s=s.replace(new RegExp("\\s(?:unter|bis(?: zu)?|max\\.?|maximal|höchstens|hoechstens|weniger als|für|fuer|um|<)\\s*"+N+U+"?(?=\\s)","g"),function(_,n){r.hi=num(n);return " "});
  s=s.replace(new RegExp("\\s(?:ab|über|ueber|mindestens|mehr als|>)\\s*"+N+U+"?(?=\\s)","g"),function(_,n){r.lo=num(n);return " "});
  s=s.replace(new RegExp("\\s"+N+U+"(?=\\s)","g"),function(_,n){if(r.hi==null)r.hi=num(n);return " "});
  r.cheap=/\s(günstig|guenstig|billig|preiswert)[a-z]*(?=\s)/.test(s);r.q=s;return r}
/* Kurzformen und andere Namen einzelner Geräte */
var SYN={ps5:"playstation 5",ps:"playstation",playstation5:"playstation 5",switch2:"switch 2",xsx:"xbox series x",xss:"xbox series s",mbp:"macbook pro",mba:"macbook air",fritzbox:"fritz box",airpod:"airpods",
  s26u:"s26 ultra",s25u:"s25 ultra",glotze:"fernseher",iwatch:"apple watch",applewatch:"apple watch"};
function prep(x){if(x._k)return x._k;var n=norm(x.n),g=norm((x.g||"")+" "+(KW[x.c]||"")),b=norm(x.b||"");
  return x._k={n:n,nw:n.split(" "),nc:n.replace(/ /g,""),g:g,gw:g.split(" "),b:b,bw:b.split(" ")}}
/* Tippfehler: Abstand mit Dreher (iphnoe), bricht früh ab */
function dist(a,b,max){if(Math.abs(a.length-b.length)>max)return max+1;var p2=[],p=[],c,i,j;for(j=0;j<=b.length;j++)p[j]=j;
  for(i=1;i<=a.length;i++){c=[i];var lo=i;for(j=1;j<=b.length;j++){c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));
      if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])c[j]=Math.min(c[j],p2[j-2]+1);if(c[j]<lo)lo=c[j]}
    if(lo>max)return max+1;p2=p;p=c}
  return p[b.length]}
function near(w,L){if(w.length<4||/\d/.test(w))return false;var max=w.length>=8?2:1;
  return L.some(function(t){return t.length>=4&&!/\d/.test(t)&&t[0]===w[0]&&(dist(w,t,max)<=max||(t.length>w.length&&dist(w,t.slice(0,w.length),1)<=1))||t.length>=5&&w.length>=5&&dist(w,t,1)<=1})}
function part(w,k,fuzzy){
  if(k.nw.indexOf(w)>=0)return 120;
  if(k.nw.some(function(t){return t.indexOf(w)===0}))return 100;
  if(w.length>=3&&k.n.indexOf(w)>=0)return 80;
  if(w.length>=4&&/\d/.test(w)&&k.nc.indexOf(w)>=0)return 90;
  if(k.gw.indexOf(w)>=0)return 60;
  if(k.gw.some(function(t){return t.indexOf(w)===0}))return 50;
  if(w.length>=4&&k.g.indexOf(w)>=0)return 40;
  if(k.bw.some(function(t){return t.indexOf(w)===0}))return 20;
  if(fuzzy){if(near(w,k.nw))return 70;if(near(w,k.gw))return 30;if(near(w,k.bw))return 8}
  return 0}
function run(ws,q,L,fuzzy){var out=[];
  L.forEach(function(x){var k=prep(x),s=0;
    for(var i=0;i<ws.length;i++){var w=ws[i],b=0,syn=SYN[w];
      if(syn){var a=syn.split(" "),m=1e9;a.forEach(function(t){m=Math.min(m,part(t,k,false))});b=m}
      b=Math.max(b,syn&&b?0:part(w,k,fuzzy));if(!b)return;s+=b}
    s/=ws.length;if(k.n===q)s+=60;else if(k.n.indexOf(q)===0)s+=20;if(ws.length>1&&(" "+k.g+" ").indexOf(" "+q+" ")>=0)s+=90;
    out.push([s,x])});
  return out.sort(function(a,b){return b[0]-a[0]||b[1].s-a[1].s}).map(function(o){return o[1]})}
/* Ranglisten aus der Geräteliste ableiten: Titel, Adresse, Anzahl und das Bild des besten Geräts */
var CATS=null;
function cats(L){if(CATS&&CATS.L===L)return CATS;var by={},ord=Object.keys(KW);CATS=[];CATS.L=L;
  L.forEach(function(x){var c=by[x.c];if(!c){c=by[x.c]={cat:1,n:x.g,c:x.c,u:x.u.replace(/[^\/]+\/$/,""),k:0,i:x.i,t:norm(x.g).split(" "),w:norm(KW[x.c]||"").split(" "),o:ord.indexOf(x.c)};CATS.push(c)}c.k++;if(x.r===1&&x.i)c.i=x.i});return CATS}
function stem(w){return w.length>4?w.replace(/(en|er|es|e|n|s)$/,""):w}
/* Wie gut passt jedes Wort zur Rangliste? 3 = genau der Titel, 2 = Wort daraus oder anderes Wort dafür, 1 = Wortanfang oder Tippfehler, 0 = gar nicht */
function catScore(ws,c,fuzzy){var lo=3,pos=0;for(var i=0;i<ws.length;i++){var w=ws[i],s=stem(w),b=0,p=0;
    if(c.t.length===ws.length&&c.t.some(function(t){return stem(t)===s}))b=3;
    else{p=c.w.concat(c.t).map(stem).indexOf(s);if(p>=0)b=2;else if(w.length>=4&&(c.t.concat(c.w).some(function(t){return t.indexOf(w)===0})||fuzzy&&near(w,c.t.concat(c.w))))b=1}
    if(!b)return null;lo=Math.min(lo,b);pos+=Math.max(p,0)}
  return {c:c,b:lo,p:pos}}
function catHits(ws,L,fuzzy){var H=cats(L).map(function(c){return catScore(ws,c,fuzzy)}).filter(Boolean),m=Math.max.apply(null,H.map(function(h){return Math.min(h.b,2)}).concat(0));
  return H.filter(function(h){return Math.min(h.b,2)===m}).sort(function(a,b){return b.b-a.b||a.p-b.p||a.c.o-b.c.o})}
function find(q,L){var ws=q.split(" ");var r=run(ws,q,L,false);return r.length?r:run(ws,q,L,true)}
/* Mit Preisangabe zählen nur lieferbare Geräte mit passendem Preis (Feld p). „günstig“ heißt: im unteren Drittel der Preise ihrer Rangliste. */
window.TKSuche=function(q0,L,withCats){var P=price(q0),lim=P.hi!=null||P.lo!=null||P.cheap;if(!lim||!L.length||!("p" in L[0]))return search(q0,L,withCats);
  var third={};if(P.cheap){L.forEach(function(x){if(x.p&&!x.x)(third[x.c]=third[x.c]||[]).push(x.p)});for(var c in third){third[c].sort(function(a,b){return a-b});third[c]=third[c][Math.floor((third[c].length-1)/3)]}}
  function ok(x){return x.p&&!x.x&&(P.hi==null||x.p<=P.hi)&&(P.lo==null||x.p>=P.lo)&&(!P.cheap||x.p<=third[x.c])}
  var M=L.filter(ok),q=norm(P.q),only=!q||q.split(" ").every(function(w){return FILL[w]});
  if(only)return M.sort(function(a,b){return (b.r?1:0)-(a.r?1:0)||b.s-a.s});
  var R=search(P.q,L,withCats),C=R.filter(function(x){return x.cat}),strong=C.filter(function(x){return x.b>1});
  var D=R.filter(function(x){return !x.cat&&ok(x)&&(!strong.length||strong.some(function(c){return c.c===x.c}))});
  /* „billiges iPhone“: keins liegt im unteren Drittel, dann das günstigste zuerst */
  if(P.cheap&&!D.length&&!strong.length)return R.filter(function(x){return !x.cat&&x.p&&!x.x&&(P.hi==null||x.p<=P.hi)&&(P.lo==null||x.p>=P.lo)}).sort(function(a,b){return a.p-b.p});
  return C.map(function(c){var n=M.filter(function(x){return x.c===c.c}).length;if(!n)return null;var o={},k;for(k in c)o[k]=c[k];o.k=n;
    var hi=P.hi!=null?P.hi:P.cheap?third[c.c]:null;if(hi!=null){hi=Math.ceil(hi);o.n+=" bis "+hi.toLocaleString("de-DE")+" €";o.u+="?bis="+hi}return o}).filter(Boolean).concat(D)};
function search(q0,L,withCats){q0=norm(q0);if(!q0)return [];var q=strip(q0),ws=q.split(" "),R=find(q,L);
  if(!withCats||!L.length||!L[0].u)return R;
  var H=catHits(q0.split(" "),L,false).filter(function(h){return h.b>1});catHits(ws,L,false).forEach(function(h){if(!H.some(function(x){return x.c===h.c}))H.push(h)});
  if(!H.length&&!R.length)H=catHits(ws,L,true);
  if(!H.length&&!R.length)ws.some(function(w){H=catHits([w],L,true);return H.length});
  if(!H.length)return R;
  /* Nur ein Wortanfang, und es gibt Geräte mit diesem Namen: Geräte zuerst */
  if(H[0].b<2&&R.length&&ws.every(function(w){return prep(R[0]).nw.some(function(t){return t.indexOf(w)===0})}))return R;
  /* Geräte dieser Ranglisten in der Reihenfolge der Ranglisten, feste Plätze zuerst */
  var top=H.slice(0,3).map(function(h){h.c.b=h.b;return h.c}),ids=top.map(function(c){return c.c}),dev=R.filter(function(x){return ids.indexOf(x.c)<0});
  var own=L.filter(function(x){return ids.indexOf(x.c)>=0}).sort(function(a,b){return ids.indexOf(a.c)-ids.indexOf(b.c)||(a.r||1e6)-(b.r||1e6)||b.s-a.s});
  return top.concat(own,dev)}
})();
