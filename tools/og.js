/* Vorschaubilder (1200 × 630, JPG) für geteilte Links: eins je Bereich und eins für alle übrigen Seiten.
   Aufruf: node tools/og.js   Nur nötig, wenn ein Bereich dazukommt oder sein Titelbild sich ändert. Ergebnis: assets/og/ (mit committen). */
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const root = path.join(__dirname, ".."), out = path.join(root, "assets/og");
const data = JSON.parse(fs.readFileSync(path.join(root, "src/data.json"), "utf8"));
const vis = JSON.parse(fs.readFileSync(path.join(root, "assets/gen/manifest.json"), "utf8"));
const uri = (f, t) => `data:${t};base64,` + fs.readFileSync(path.join(root, "assets", f)).toString("base64");
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const html = (title, sub, img) => `<body style="margin:0;width:1200px;height:630px;overflow:hidden;font-family:-apple-system,'Segoe UI',Roboto,'Inter',sans-serif;color:#0d1526;background:linear-gradient(120deg,#ffffff 0,#eef3ff 60%,#dfe9ff 100%);display:grid;grid-template-columns:560px 1fr;align-items:center">
<div style="padding-left:64px"><div style="display:flex;align-items:center;gap:16px;font-weight:700;font-size:30px"><i style="display:grid;place-items:center;width:58px;height:58px;border-radius:16px;background:linear-gradient(135deg,#1f5eff,#5b8cff 60%,#00b3a4)"><img src="${uri("icon.svg", "image/svg+xml")}" width="34" height="34" style="filter:brightness(0) invert(1)"></i>Technik Kompass</div>
<div style="font-size:${title.length > 12 ? 62 : 78}px;line-height:1.05;font-weight:800;letter-spacing:-.035em;margin:34px 0 18px">${esc(title)}</div><div style="font-size:30px;line-height:1.35;color:#4b5568">${esc(sub)}</div></div>
<div style="display:grid;place-items:center">${img ? `<img src="${img}" style="width:620px">` : ""}</div></body>`;
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 630 } });
  const shot = async (name, ...a) => { await p.setContent(html(...a)); await p.waitForTimeout(120); await p.screenshot({ path: path.join(out, name + ".jpg"), type: "jpeg", quality: 86 }); };
  for (const s of data.sections) await shot(s.id, s.n, "Ranglisten mit offenem Rechenweg", vis.sections[s.id] && uri(vis.sections[s.id], "image/webp"));
  await shot("start", "Finde das Gerät, das zu dir passt.", "Unabhängige Ranglisten mit offenem Rechenweg", vis.sections.handys && uri(vis.sections.handys, "image/webp"));
  await b.close();
})();
