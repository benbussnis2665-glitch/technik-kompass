/* Erzeugt die Gerätebilder für die statische Seite aus der Original-Seite (src/original.html).
   - Handys: 3D-Standbild (WebP) + Dreh-Sprites (WebP, 120 Bilder = 3° pro Bild, verteilt auf 2 Blätter mit je 60 Bildern im Raster 10×6) aus dem eigenen WebGL-Renderer (TK3D)
   - alle anderen Geräte: SVG-Zeichnung aus art()
   - Kategorien: Titel-Illustration aus TKArt (als WebP)
   Ausgabe: assets/gen/… und assets/gen/manifest.json (Schlüssel: Gruppen-ID + "|" + Gerätename).
   Aufruf: node tools/visuals.js   (braucht Playwright mit Chromium) */
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');const crypto=require('crypto');
const ROOT=path.resolve(__dirname,'..');const OUT=path.join(ROOT,'assets/gen');
/* Dreh-Sprite: 60 Bilder à 400×500 im Raster (10 Spalten × 6 Zeilen = 4000×3000 px).
   Raster statt einer langen Reihe, weil iOS-Safari sehr breite Bilder schlecht verarbeitet. */
const FR=120,PER=60,COLS=10,SW=400,SH=500;
const slug=s=>{s=s.toLowerCase();for(const [a,b] of [["ä","ae"],["ö","oe"],["ü","ue"],["ß","ss"],["+"," plus "],["&"," und "]])s=s.split(a).join(b);return s.replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")};
/* Clip-Kopfhörer (Bauart „…-Clip“) klemmen am Ohr: eigene Zeichnung statt der Ohrbügel aus art() */
function clipSvg(svg){const m=svg.match(/<rect x="26" y="58"[^>]*? fill="([^"]+)" stroke="([^"]+)"[\s\S]*?<circle cx="50" cy="75"[^>]*>/);if(!m)return svg;const [,f,k]=m,i=svg.indexOf(m[0])+m[0].length;
  const one=t=>`<g transform="${t}"><path d="M29 41C18 36 18 16 31 14C38 13 42 18 42 25" stroke="${k}" stroke-width="5.4" fill="none" stroke-linecap="round"/><path d="M29 41C18 36 18 16 31 14C38 13 42 18 42 25" stroke="${f}" stroke-width="4" fill="none" stroke-linecap="round"/><circle cx="42" cy="31" r="7.5" fill="${f}" stroke="${k}" stroke-width=".7"/><circle cx="40" cy="31" r="3.2" fill="#1d1e22"/><rect x="23" y="33" width="11" height="17" rx="5.5" fill="${f}" stroke="${k}" stroke-width=".7"/></g>`;
  return svg.slice(0,i)+one('')+one('translate(100 0) scale(-1 1)')+'</svg>'}
(async()=>{
  for(const d of ['p','s','c'])fs.mkdirSync(path.join(OUT,d),{recursive:true});
  const html=fs.readFileSync(path.join(ROOT,'src/original.html'),'utf8')
    .replace(';/* ==== 30-p3d.js ==== */',';window.__TKX={art};/* ==== 30-p3d.js ==== */');
  const clip={};for(const g of JSON.parse(html.match(/<script type="application\/json" id="ranking-data">([\s\S]*?)<\/script>/)[1]).groups)if(g.id==='sport-hp')for(const p of g.products)if(/clip/i.test((p.sp||{}).Bauart||''))clip[g.id+'|'+p.n]=1;
  const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const pg=await b.newPage({viewport:{width:1200,height:900},colorScheme:'light'});
  pg.on('pageerror',e=>console.log('Seitenfehler:',String(e).slice(0,200)));
  await pg.route('http://tk.local/',r=>r.fulfill({contentType:'text/html',body:html}));
  await pg.goto('http://tk.local/');await pg.waitForFunction(()=>window.TK&&window.__TKX&&window.TKArt);
  await pg.evaluate(()=>{document.documentElement.dataset.theme='light'});
  const groups=await pg.evaluate(()=>TK.DATA.groups.map(g=>({id:g.id,icon:g.icon,sect:g.sect,n:g.products.map(p=>p.n)})));
  const gl=await pg.evaluate(()=>!!(window.TK3D&&TK3D.supported));
  if(!gl)console.log('Achtung: kein WebGL, Handys bekommen nur 2D-Zeichnungen');
  /* Zwischenspeicher: Handys, deren Design-Datenblatt (data.d3) und 3D-Renderer sich nicht geändert haben,
     werden nicht neu gerendert (spart im Tageslauf rund 45 Minuten). Neu rendern erzwingen: node tools/visuals.js --alle */
  let old={products:{}};try{old=JSON.parse(fs.readFileSync(path.join(OUT,'manifest.json'),'utf8'))}catch(_){}
  const FORCE=process.argv.includes('--alle');
  const m3=html.indexOf('/* ==== 30-p3d.js ==== */'),e3=html.indexOf('/* ====',m3+10);
  const rh=crypto.createHash('sha1').update(html.slice(m3,e3)+JSON.stringify([FR,PER,COLS,SW,SH,2])).digest('hex').slice(0,10);
  const d3=await pg.evaluate(()=>{const o={};for(const g of TK.DATA.groups)if(g.icon==='phone')for(const p of g.products)o[p.n]=JSON.stringify([(TK.DATA.d3||{})[p.n]||null,(p.sp||{})['Farben']||'',p.var||null]);return o});
  let reused=0;
  const man={products:{},sections:{}};const wr=(rel,buf)=>{fs.writeFileSync(path.join(OUT,rel),buf);return 'gen/'+rel};
  const b64=s=>Buffer.from(s.split(',')[1],'base64');
  for(const g of groups){
    for(let i=0;i<g.n.length;i++){
      const key=g.id+'|'+g.n[i];const base=g.id+'-'+slug(g.n[i]);
      if(g.icon==='phone'&&gl){
        const h=rh+'-'+crypto.createHash('sha1').update(d3[g.n[i]]||'').digest('hex').slice(0,10);const o=old.products[key];
        if(!FORCE&&o&&o.h===h&&[o.img].concat(o.spin||[]).every(f=>fs.existsSync(path.join(ROOT,'assets',f)))){man.products[key]=o;reused++;continue}
        /* Jedes Bild doppelt so groß rendern und verkleinern (Kantenglättung), damit Kanten und Linsen sauber aussehen */
        const r=await pg.evaluate(async([gid,i,FR,PER,COLS,SW,SH])=>{const g=TK.GR[gid];
          const st=await TK3D.renderStill(g,i,0,{width:640,height:800,dark:false,scale:.8});
          const R=Math.ceil(PER/COLS),sheets=[];for(let k=0;k<FR/PER;k++){const c=document.createElement('canvas');c.width=SW*COLS;c.height=SH*R;const x=c.getContext('2d');x.imageSmoothingQuality='high';sheets.push(x)}
          await TK3D.turntable(g,i,0,{frames:FR,width:SW*2,height:SH*2,dark:false,scale:.8},(c,k)=>{const x=sheets[Math.floor(k/PER)],j=k%PER;x.drawImage(c,(j%COLS)*SW,Math.floor(j/COLS)*SH,SW,SH)});
          return {still:st.toDataURL('image/webp',.86),spin:sheets.map(x=>x.canvas.toDataURL('image/webp',.8))}},[g.id,i,FR,PER,COLS,SW,SH]);
        man.products[key]={img:wr('p/'+base+'.webp',b64(r.still)),spin:r.spin.map((d,k)=>wr('p/'+base+'-3d'+(k?'-'+(k+1):'')+'.webp',b64(d))),frames:FR,per:PER,cols:COLS,w:SW,h:SH,kind:'3d',h};
      }else{
        /* SVG-Zeichnung; Verweise auf gemeinsame Verläufe (url(#…)) werden als eigene <defs> mitgenommen */
        const s=await pg.evaluate(([gid,i])=>{let s=__TKX.art(TK.GR[gid],i,400);if(!s.startsWith('<svg'))return s;
          const ids=[...new Set((s.match(/url\(#[^)]+\)/g)||[]).map(x=>x.slice(5,-1)))];
          const defs=ids.map(id=>{const el=document.getElementById(id);return el?el.outerHTML:''}).join('');
          if(defs)s=s.replace(/^(<svg[^>]*>)/,'$1<defs>'+defs+'</defs>');return s},[g.id,i]);
        if(!s.startsWith('<svg')){continue}
        const svg=s.replace('<svg class="art" width="400" height="400"','<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400"');
        man.products[key]={img:wr('p/'+base+'.svg',clip[key]?clipSvg(svg):svg),kind:'svg'};
      }
    }
    process.stdout.write(g.id+' ');
  }
  /* Kategorie-Illustrationen: Szene mit CSS-Variablen der Seite als Bild abfotografieren */
  const ids=await pg.evaluate(()=>TKArt.ids);
  await pg.addStyleTag({content:'html,body{background:transparent!important}body>*:not(#__shot){visibility:hidden!important}'});
  for(const id of ids){
    await pg.evaluate(id=>{let h=document.getElementById('__shot');if(!h){h=document.createElement('div');h.id='__shot';h.style.cssText='position:fixed;left:0;top:0;width:960px;height:600px;z-index:99999;background:transparent';document.body.appendChild(h)}
      h.innerHTML=TKArt.svg(id);const s=h.firstElementChild;s.style.cssText='width:960px;height:600px;display:block';s.classList.remove('art-play')},id);
    await pg.waitForTimeout(60);
    const png=await pg.locator('#__shot').screenshot({omitBackground:true,animations:'disabled'});
    const webp=await pg.evaluate(async b=>{const im=new Image();im.src='data:image/png;base64,'+b;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;c.getContext('2d').drawImage(im,0,0);return c.toDataURL('image/webp',.85)},png.toString('base64'));
    man.sections[id]=wr('s/'+id+'.webp',b64(webp));
  }
  await pg.evaluate(()=>{const h=document.getElementById('__shot');if(h)h.remove()});
  man.source=crypto.createHash('sha1').update(html).digest('hex').slice(0,12);
  fs.writeFileSync(path.join(OUT,'manifest.json'),JSON.stringify(man,null,0));
  console.log('\nfertig:',Object.keys(man.products).length,'Geräte ('+reused+' Handys unverändert übernommen),',Object.keys(man.sections).length,'Kategorie-Bilder');
  await b.close()})();
