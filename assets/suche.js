/* Technik Kompass – Suche für die Seite und den Berater: Umlaute, Tippfehler, Synonyme, Treffer im Namen zuerst.
   TKSuche(Eingabe, Liste) erwartet Einträge mit n (Name), c (Id der Rangliste), g (Titel der Rangliste), b (Untertitel), s (Punkte). */
(function(){
"use strict";
/* ae/oe/ue wie ä/ö/ü behandeln, damit „Kopfhoerer“ und „Kopfhörer“ gleich sind */
function norm(s){return String(s).toLowerCase().replace(/ä|ae/g,"a").replace(/ö|oe/g,"o").replace(/ü|ue/g,"u").replace(/ß/g,"ss").replace(/&/g," und ").replace(/\+/g," plus ").replace(/[^a-z0-9]+/g," ").trim()}
/* Andere Wörter für eine ganze Rangliste */
var KW={handys:"handy smartphone telefon phone",tvs:"fernseher smart tv oled qled mini led",tablets:"tablet pad",ereader:"ebook reader e-book kindle",
  laptops:"laptop notebook ultrabook",creator:"laptop notebook","gaming-laptops":"laptop notebook gaming","budget-laptops":"laptop notebook günstig chromebook",minipcs:"mini pc computer rechner",
  "in-ear":"kopfhörer ohrhörer earbuds in ear bluetooth","over-ear":"kopfhörer over ear bluetooth","sport-hp":"kopfhörer sport open ear","studio-hp":"kopfhörer studio",iem:"kopfhörer in ear monitor",headsets:"kopfhörer headset gaming",
  watches:"smartwatch uhr sportuhr fitness tracker armband",rings:"smart ring","monitors-gaming":"monitor bildschirm display","monitors-office":"monitor bildschirm display",
  chargers:"ladegerät netzteil charger ladestecker",cables:"kabel ladekabel usb c",powerbanks:"powerbank akku",wireless:"ladestation kabellos wireless charger magsafe qi",cases:"hülle case handyhülle schutzhülle",
  ssds:"ssd festplatte speicher extern",powerstations:"powerstation stromspeicher",routers:"router wlan wifi fritzbox",printers:"drucker printer",webcams:"webcam kamera",printers3d:"3d drucker",
  cameras:"kamera systemkamera fotoapparat dslm",compacts:"kamera kompaktkamera digitalkamera",actioncams:"action cam kamera",seccams:"überwachungskamera sicherheitskamera kamera",drones:"drohne drone",
  beamer:"beamer projektor",streamers:"streaming stick tv box",consoles:"konsole spielekonsole handheld",mice:"maus mouse",keyboards:"tastatur keyboard",
  soundbars:"soundbar tv lautsprecher",hifi:"lautsprecher boxen hifi",multiroom:"lautsprecher wlan box",bluetooth:"lautsprecher bluetooth box party",avr:"av receiver verstärker",
  "hk-front":"lautsprecher heimkino","hk-center":"lautsprecher heimkino center","hk-sub":"subwoofer bass heimkino","hk-atmos":"lautsprecher heimkino dolby atmos","hk-sets":"heimkino set lautsprecher",
  robots:"saugroboter staubsauger roboter",stickvacs:"staubsauger akkusauger",wetvacs:"wischsauger nass trocken sauger",mowers:"mähroboter rasenmäher",airfryers:"airfryer heissluftfritteuse",coffee:"kaffeemaschine kaffeevollautomat",washers:"waschmaschine"};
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
window.TKSuche=function(q,L){q=norm(q);if(!q)return [];var ws=q.split(" ");var r=run(ws,q,L,false);return r.length?r:run(ws,q,L,true)};
})();
