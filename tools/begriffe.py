"""Einheitliche Begriffe und Schreibweisen für alle Seiten und den Berater (Regeln von Ben, 26.12.2026).
Punkte statt „Wertung“, „Score“ oder „Teilnote“. Bereich (Handys), Rangliste (Smartphones), Kriterium (Kamera).
Die Schulnote steht nur einmal klein auf der Geräteseite. Testnoten fremder Magazine bleiben Noten.
page() in tools/build.py ruft seite() für jede Seite auf, app_lazy.py ruft app() für den Berater auf."""
import re

# Längere Wendungen zuerst. Es ändert sich nur sichtbarer Text, nie ein Produktname oder eine Adresse.
W = [
    ("So setzt sich die Wertung zusammen", "So entstehen die Punkte"),
    ("Wie entsteht die Wertung?", "Wie entstehen die Punkte?"),
    ("Rechenweg der Wertung", "Rechenweg der Punkte"),
    ("Anteil an der gewichteten Wertung", "Anteil an den gewichteten Punkten"),
    ("Die Wertung besteht aus", "Die Punkte bestehen aus"),
    ("Die Wertung hängt nie davon ab", "Die Punkte hängen nie davon ab"),
    ("Die Wertung ist eine Rechenhilfe", "Die Punkte sind eine Rechenhilfe"),
    ("Teile der Wertung sind", "Teile der Punkte sind"),
    ("% der Wertung ist", "% der Punkte sind"), ("% der Wertung sind", "% der Punkte sind"),
    ("Gegenüber Platz 1 der Wertung", "Gegenüber Platz 1 nach Punkten"),
    ("% einer Wertung geschätzt oder ohne verlinkten Test, gilt sie als vorläufig und bekommt keinen festen Platz", "% der Punkte eines Geräts geschätzt oder ohne verlinkten Test, gelten sie als vorläufig und es bekommt keinen festen Platz"),
    ("heißt die Wertung „vorläufig“ und bekommt keinen festen Platz", "heißen die Punkte „vorläufig“ und das Gerät bekommt keinen festen Platz"),
    ("nur eine vorläufige Wertung", "nur vorläufige Punkte"),
    ("Vorläufige Wertungen (", "Vorläufige Punkte ("),
    ("Vorläufige Wertungen", "Vorläufige Punkte"), ("Vorläufige Wertung", "Vorläufige Punkte"),
    ("vorläufige Wertungen", "Geräte mit vorläufigen Punkten"), ("vorläufige Wertung", "vorläufige Punkte"),
    ("vorläufiger Wertung", "vorläufigen Punkten"), ("vorläufigen Wertungen", "vorläufigen Punkte"),
    ("Schwächere Wertung", "Weniger Punkte"),
    ("Alle Wertungen sind noch vorläufig", "Alle Punkte sind noch vorläufig"), ("alle Wertungen noch vorläufig", "alle Punkte noch vorläufig"),
    ("Nur feste Wertungen", "Nur feste Punkte"), ("nur feste Wertungen", "nur Geräte mit festen Punkten"),
    ("noch keine festen Wertungen", "noch keine festen Punkte"), ("festen Wertungen", "festen Punkte"),
    ("meisten Punkten und fester Wertung", "meisten festen Punkten"),
    ("mit fester Wertung", "mit festen Punkten"), ("Mit fester Wertung", "Mit festen Punkten"), ("fester Wertung", "festen Punkten"),
    ("mindestens mittlerer Wertung", "mindestens mittlerer Punktzahl"), ("ab mittlerer Wertung", "ab mittlerer Punktzahl"), ("ähnlicher Wertung", "ähnlicher Punktzahl"),
    ("noch keine Wertung", "noch keine Punkte"), ("Noch keine Wertung", "Noch keine Punkte"), ("ohne Wertung", "ohne Punkte"),
    ("mit offener Wertung", "mit offenem Rechenweg"), ("ehrliche Wertung", "offener Rechenweg"),
    ("Höchste Wertung", "Meiste Punkte"), ("die höhere Kompass-Wertung", "die höhere Punktzahl"),
    ("Kompass-Wertung minus Punkte", "Punkte minus Abzug"), ("Kompass-Wertung", "Kompass-Punkte"), ("Gesamtwertung", "Gesamtpunktzahl"),
    ("Deine Wertung", "Deine Punkte"), ("Dieses Gerät bietet in der Liste die meiste Wertung", "Dieses Gerät bietet in der Liste die meisten Punkte"),
    ("wie viel Wertung", "wie viele Punkte"), ("viel Wertung pro Euro", "viele Punkte pro Euro"), ("Preis je Wertungspunkt", "Preis je Punkt"),
    ("nach Wertung pro Euro", "nach Punkten pro Euro"), ("Wertung im Verhältnis zum Preis", "Punkte im Verhältnis zum Preis"),
    ("Sortiere nach Wertung, Preis", "Sortiere nach Punkten, Preis"), ("mit Wertung und Preis", "mit Punkten und Preis"),
    ("mit Wertung, Preis", "mit Punkten, Preis"), ("ergeben die Wertung", "ergeben die Punkte"), ("ergibt die Wertung", "ergibt die Punkte"),
    ("Die Wertung verstehen", "Die Punkte verstehen"), ("So zählt die Wertung 4.0", "So zählen die Punkte"), ("So bewerten wir (Wertung 4.0)", "So bewerten wir"),
    ("Wertung minus Abzug", "Punkte minus Abzug"), ("P/L-Punkte · Wertung ", "P/L-Punkte · Punkte "),
    (" · Wertung aus Labortests und Messwerten", " · Punkte aus Labortests und Messwerten"),
    (": Wertung, Daten & Preis", ": Punkte, Daten & Preis"), (": Wertung & Preis", ": Punkte & Preis"),
    ("Schulnoten von 1", "Testnoten von 1"),
    ("beste Teilnote unter", "bester Wert unter"), ("beste Teilnote", "bester Wert"), ("Teilnoten", "Punkte je Kriterium"), ("Teilnote", "Punkte je Kriterium"), ("Teilwertungen", "Punkte je Kriterium"),
    # Bereich, Rangliste, Kriterium
    ("wenn eine Kategorie mit mindestens", "wenn ein Kriterium mit mindestens"), ("Gewicht komplett geschätzt ist", "Gewicht komplett geschätzt ist"),
    ("Tippe eine Kategorie an", "Tippe ein Kriterium an"), ("Tippe auf eine Kategorie", "Tippe auf ein Kriterium"),
    ("Feste Kategorien mit", "Feste Kriterien mit"), ("feste Kategorien und", "feste Kriterien und"), ("feste Kategorien mit", "feste Kriterien mit"),
    ("Alle Kategorien zusammen", "Alle Kriterien zusammen"), ("Alle Kategorien selbst gewichten", "Alle Kriterien selbst gewichten"),
    ("Die Kategorien werden", "Die Kriterien werden"), ("die wichtigen Kategorien", "die wichtigen Kriterien"),
    ("Jede Unterkategorie bekommt", "Jeder Unterpunkt bekommt"), ("Unterkategorien", "Unterpunkte"),
    ("Die Kategorie ist geschätzt", "Das Kriterium ist geschätzt"), ("Je Kategorie bekommt", "Je Kriterium bekommt"),
    ("Für jede Kategorie", "Für jedes Kriterium"), ("Der gewichtete Schnitt der Kategorien", "Der gewichtete Schnitt der Kriterien"),
    ("So viel zählt jede Kategorie", "So viel zählt jedes Kriterium"), ("Ganze Kategorie", "Ganzes Kriterium"), ("Teil der Kategorie", "Teil des Kriteriums"),
    ("Alle Punkte dieser Kategorie stammen", "Alle Punkte dieses Kriteriums stammen"), ("eine Kategorie nur geschätzt", "ein Kriterium nur geschätzt"),
    ("jede Kategorie einzeln", "jedes Kriterium einzeln"), ("Schnitt ergibt die Kategorie", "Schnitt ergibt das Kriterium"), ("neben der Kategorie", "neben dem Kriterium"),
    ("Kategorie-Punkte", "Punkte je Kriterium"), ("Kategorien vorne", "Kriterien vorne"), ("in diesen Kategorien ist", "in diesen Kriterien ist"),
    ("Wertung, Preis, Kategorien", "Punkte, Preis, Kriterien"), ("Für diese Kategorie gibt es", "Für diese Rangliste gibt es"),
    ("In dieser Kategorie", "In dieser Rangliste"), ("in dieser Kategorie", "in dieser Rangliste"), ("dieser Kategorie", "dieser Rangliste"),
    ("auf der Kategorieseite", "auf der Seite der Rangliste"), ("Ein Tipp stellt Kategorie und", "Ein Tipp stellt Rangliste und"),
    ("Kategorie wählen", "Rangliste wählen"), ("Neue Kategorie", "Neue Rangliste"), ("welche Kategorie fehlt", "welche Rangliste fehlt"),
    ("Geräte und Kategorien", "Geräte und Ranglisten"),
    ("Unsere Wertung liegt", "Unsere Punktzahl liegt"), ("Unsere Wertung ist selbst", "Unsere Punkte sind selbst"),
    ("in die Wertung", "in die Punkte"), ("in der Wertung", "in den Punkten"), ("Wertung und Preis gelten", "Punkte und Preis gelten"), (": Wertung − ", ": Punkte − "),
    ("die Ökosystem-Wertung", "das Kriterium Ökosystem"), ("in der Kategorie AV-Receiver", "in der Rangliste AV-Receiver"), ("keine eigene Kategorie", "kein eigenes Kriterium"),
    ("Wertung (bis 100)", "Punkte (bis 100)"), ("Wertung gegen Preis", "Punkte gegen Preis"), ("gleicher Wertung", "gleicher Punktzahl"), ("Akku-Wertung", "Akku-Punkte"),
    ("alle Kategorien, am meisten", "alle Kriterien, am meisten"), (" Kategorien, bewertet", " Ranglisten, bewertet"), ("used.length} Kategorien", "used.length} Kriterien"),
    ("Quellen der Kategorie", "Quellen der Rangliste"), ("meint die Kategorie", "meint die Rangliste"), ("Nach oben: Wertung und Preis", "Nach oben: Punkte und Preis"),
    ("Die Wertungen sind hier", "Die Punkte sind hier"), (">Wertung<", ">Punkte<"), (">Kategorien<", ">Bereiche<"),
    ("News & Coming Soon", "News und Termine"), ("News-Kalender", "News und Termine"),
]
WH = [(a.replace("&", "&amp;"), b.replace("&", "&amp;")) for a, b in W]

# Zahl und Einheit nie am Zeilenende trennen
NB = re.compile(r"(?<=\d) (?=(?:€|%|GB|TB|MB|mAh|Wh|kWh|W|V|A|Hz|kHz|MHz|GHz|Zoll|mm|cm|m|km|m²|g|kg|l|ml|dB|dB\(A\)|nits|Nits|MP|h|Std\.|Stunden|Minuten|min|Tage|Jahre|Punkte|Punkten|Geräte|Geräten|Tests|bar|Pa|Ohm|fps|ppi|Mbit/s|MB/s|Gbit/s|U/min|°C)(?![\w/]))")
NB2 = re.compile(r"\b(ca\.|Platz|Note|UVP|zuletzt|Stand|bis) (?=\d)")

def _text(t):
    if not t.strip(): return t
    if t.strip() == "Wertung": return t.replace("Wertung", "Punkte")
    for a, b in WH:
        if a in t: t = t.replace(a, b)
    return NB2.sub("\\1\u00a0", NB.sub("\u00a0", t))

def _worte(t):
    for a, b in WH:
        if a in t: t = t.replace(a, b)
    return t

ATTR = re.compile(r'((?:aria-label|title|alt|content|placeholder|data-more)=")([^"]*)(")')
def seite(h):
    """Fertiges HTML: Text zwischen den Tags und in Beschriftungen angleichen, Skripte und Stile nicht anfassen."""
    out = []
    for i, x in enumerate(re.split(r"(<(?:script|style)\b.*?</(?:script|style)>)", h, flags=re.S)):
        if i % 2: out.append(x); continue
        for y in re.split(r"(<[^>]*>)", x):
            out.append(ATTR.sub(lambda m: m[1] + _worte(m[2]) + m[3], y) if y.startswith("<") else _text(y))
    return "".join(out)

def app(js):
    """Texte im Berater. Kommentare im Code sind egal, Bezeichner enthalten keine dieser Wendungen."""
    for a, b in W + WH:
        if a in js: js = js.replace(a, b)
    return js
