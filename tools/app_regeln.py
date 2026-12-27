"""Letzter Schritt für den Berater (/app/): gleiche Punktzahl und gleiche Regeln wie auf den Seiten.

Läuft in app_shell.apply() nach allen anderen Ersetzungen. Punkte werden an einer Stelle gerundet (pkt, wie pkt() in build.py),
die Schulnote steht nur in der Geräteansicht, vorläufige Wertungen sind grau, Geräte ohne Wertung zeigen keine Zahl.
"""
import re

FIRST = "Platz 1 im Kompass"

JS = r"""/* Name mit Marke, z. B. „Sony WF-C710N“ */
const fullN=p=>p.vn||p.n;
const pkt=v=>v==null?"–":String(Math.floor(v+.5));
/* Alles geschätzt: keine Punktzahl */
const noneP=(g,i)=>!!dlx(g,i)[8];
const pktG=(g,i,v)=>noneP(g,i)?"–":pkt(v);
const noteT=(g,i,v,l)=>{if(prov(g,i))return "";const n=noteOf(v);return ` · Note ${n.g}${l?` (${n.l})`:""}`};
"""

# (alte Stelle, neue Stelle), jede genau einmal
EXACT = [
    ('linkedT(g,w)?"Testsieger":"Platz 1");', f'"{FIRST}");'),
    ('linkedT(g,ord[0])?"Testsieger":"Platz 1"):pf.n;', f'"{FIRST}"):pf.n;'),
    (r'''/^Testsieger/.test(x)?"🏆 ":""''', r'''/^Platz 1 im/.test(x)?"🏆 ":""'''),
    (r'''/^Testsieger/.test(c.txt)?"🏆 ":""''', r'''/^Platz 1 im/.test(c.txt)?"🏆 ":""'''),
    ("/^(Testsieger|Gleichauf an der Spitze)/i.test(t)||/^Gesamt$/i.test(t)||/^Platz 1/.test(t)", "/^Gleichauf an der Spitze/i.test(t)||/^Gesamt$/i.test(t)||/^Platz 1/.test(t)"),
    ('title:/^Testsieger/i.test(t)?"Testsieger":', f'title:/^{FIRST}/.test(t)?"{FIRST}":'),
    ("seal:/^(Testsieger|Gleichauf an der Spitze)/i.test(t)", f"seal:/^({FIRST}|Gleichauf an der Spitze)/i.test(t)"),
    ("`„Testsieger“ heißt: Platz 1 mit mindestens", f"`„{FIRST}“ heißt: Platz 1 mit mindestens"),
    # Preis-Leistung nur ab dem mittleren Punktwert der festen Wertungen (g.med, berechnet beim Bauen), Schwächere stehen darunter
    ("function plScores(g,tot){", "function plScores(g,tot){return plRaw(g,tot).map((v,i)=>g.med!=null&&g.dl&&tot[i]<g.med&&!st.custom[g.id]?v-1000:v)}\nfunction plRaw(g,tot){"),
    ("const a=plScores(g,R.tot);const mx=Math.max(...a);return a.map(x=>x-mx+100)", "const a=plRaw(g,R.tot);const mx=Math.max(...a);return a.map(x=>x-mx+100)"),
    # Geräteansicht: vorläufig grau und ohne Note, ohne Wertung keine Zahl
    ("${ringHTML(R.tot[i])}<span class=\"small\"><b>von 100 Punkten</b> · Note ${n.g} (${n.l})<br>${prov(g,i)?",
     "${noneP(g,i)?\"\":ringHTML(R.tot[i],prov(g,i))}<span class=\"small\">${noneP(g,i)?\"<b>Noch keine Wertung, es fehlen Tests.</b>\":\"<b>von 100 Punkten</b>\"+noteT(g,i,R.tot[i],1)}<br>${noneP(g,i)?\"\":prov(g,i)?"),
    ("function ringHTML(v){", "function ringHTML(v,pv){v=Math.floor(v+.5);"),
    ("const t=v>=90?1:v>=80?2:v>=70?3:4;return `<span class=\"ring\" style=\"--c:var(--a${t})\">", "const t=v>=90?1:v>=80?2:v>=70?3:4;return `<span class=\"ring\" style=\"--c:${pv?\"var(--muted)\":`var(--a${t})`}\">"),
    ("${fmt(plNow(g,R)?plNow(g,R)[i]:R.tot[i])}</span> <span class=\"pr\">· ${", "${pktG(g,i,plNow(g,R)?plNow(g,R)[i]:R.tot[i])}</span> <span class=\"pr\">${"),
    ("hat die höhere Kompass-Wertung (${fmt(bt)}).`;", "${its.some((x,j)=>noneP(x.g,x.i))?\"\":its.some((x,j)=>j!==lead&&bt-tot[j]<1)?`und ${its.filter((x,j)=>j!==lead&&bt-tot[j]<1).map(x=>esc(x.p.n)).join(\", \")} liegen gleichauf, der Abstand ist kleiner als 1 Punkt.`:`hat die höhere Kompass-Wertung (${pkt(bt)} Punkte).`}`;"),
    ("günstiger und ${fmt(bt-tot[cheapJ])} Punkte schwächer.`}", "günstiger${pkt(bt)===pkt(tot[cheapJ])?\"\":` und hat ${pkt(bt)-pkt(tot[cheapJ])} ${pkt(bt)-pkt(tot[cheapJ])===1?\"Punkt\":\"Punkte\"} weniger`}.`}"),
    ("fmt(tot(it.g,it.i))", "pkt(tot(it.g,it.i))"),
    ("<span>von 100 · Note ${n.g}</span>", "<span>von 100</span>"),
    ("<p>Note ${noteOf(R.tot[i]).g} (wie in der Schule). Unter 1 Punkt", "<p>Unter 1 Punkt"),
    ('const _pl=plNow(g,R);countUp(row.querySelector(".tot b"),_pl?_pl[i]:tv);', 'const _pl=plNow(g,R);if(noneP(g,i))row.querySelector(".tot b").textContent="–";else countUp(row.querySelector(".tot b"),_pl?_pl[i]:tv);'),
    ('"P/L-Punkte · Wertung "+fmt(tv)+" · ":"")+"Note "+noteOf(tv).g+(', '"P/L-Punkte · Wertung "+pkt(tv):"")+('),
    ("function countUp(el,to){if(reduced){el.textContent=fmt(to);return}", "function countUp(el,to){if(reduced){el.textContent=pkt(to);return}"),
    ("el.textContent=fmt(from+(to-from)*e)", "el.textContent=pkt(from+(to-from)*e)"),
    ("× 10 = ${fmt(R.tot[i])}</span>`}", "× 10 = ${fmt(R.tot[i],2)}</span>`}"),
    ("× 10 = <span class=\"num\">${fmt(R.tot[i])}</span>`", "× 10 = <span class=\"num\">${fmt(R.tot[i],2)}</span>`"),
]
# Muster (neu, Mindestzahl)
REGEX = [
    (r"fmt\(((?:R|R0|Rs|pk\.R|S\.R)\.tot\[[^\]]+\])\)", r"pkt(\1)", 10),
    (r"fmt\(\(st\.custom\[g\.id\]\?Rw:R\)\.tot\[topI\]\)", "pkt((st.custom[g.id]?Rw:R).tot[topI])", 1),
    (r"fmt\(tot\[j\]\)", "pkt(tot[j])", 2),
    (r"fmt\(fin\[top\]\)", "pkt(fin[top])", 1),
    (r" · Note \$\{noteOf\([^}]*?\)\.g\}", "", 3),
    (r"\+\" · \":\"\"\}Note \$\{noteOf\(R\.tot\[i\]\)\.g\}", '+"":""}', 1),
    (r"<small>Note \$\{noteOf\([^}]*?\)\.g\}</small>", "", 1),
]

def apply(app, sub):
    """Muster zuletzt, damit die exakten Stellen vorher passen. sub ist die Ersetzung aus app_shell und liefert den neuen Text."""
    for old, new in EXACT: app = sub(old, new)
    for rx, new, lo in REGEX:
        app, n = re.subn(rx, new, app)
        if n < lo: raise SystemExit(f"app_regeln.py: Muster nur {n}-mal gefunden, mindestens {lo} erwartet: {rx}")
    return app
