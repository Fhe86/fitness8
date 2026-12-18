#!/usr/bin/env python3
"""Baut die Seite "Fitness-Check Klasse 8" (Sport, 16 Schueler, 8 Duos, Doppelstunde).
Abgeleitet vom Fitness-Check Klasse 6 (../fitness-check-6), gleiche Bauweise.

Aufruf:  python3 quellen/build.py
Schreibt in den Ordner darueber:
  index.html          Reiter "Stunde": Ablauf der Doppelstunde
  halle.html          Reiter "Halle": Aufbauplan fuer Test und Abschlussspiel
  stationskarten.html Reiter "Stationen": 8 Stationskarten, druckbar 2 pro A4
  bewertung.html      Reiter "Bewertung": Bogen am iPad (rechnet selbst) oder leer drucken
  laufzettel.html     Laufzettel pro Duo, 2 pro A4 (nur zum Drucken)
  fitness.css         Zusatz-Gestaltung zu style.css (style.css stammt von der Fussball-Seite)
timer.html und style.css sind eigene Dateien und werden nicht erzeugt.

Stationen, Zaehlregeln und Punkte-Richtwerte stehen nur hier (STATIONEN).
Wer die Richtwerte anpassen will, aendert sie hier und baut neu.
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INK = "#1c2430"
SPORT = "#e0453a"
GROUND = "#c9d1dc"
MAX_PUNKTE = 32

# Notenschluessel MSUSH fuer 32 Punkte, halbe Punkte, erzeugt mit
# HQ/.claude/skills/probe/notenschluessel.py 32 (Stand 16.12.2026)
SCHLUESSEL = [(1, "32 bis 29", 29), (2, "28,5 bis 26", 26), (3, "25,5 bis 19,5", 19.5),
              (4, "19 bis 13", 13), (5, "12,5 bis 5,5", 5.5), (6, "5 bis 0", 0)]


# ---------------------------------------------------------------- Strichfiguren

def line(points, color, width=8.2):
    pts = " ".join(f"{x},{y}" for x, y in points)
    return (f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')


def head(p, color):
    """Gefuellter Kopf mit weissem Rand: trennt ihn wie bei Piktogrammen vom Rumpf."""
    hx, hy = p["head"]
    return f'<circle cx="{hx}" cy="{hy}" r="7.4" fill="{color}" stroke="#fff" stroke-width="2.6"/>'


def schatten(p):
    """Weicher Bodenschatten unter der Figur, schmaler, wenn sie in der Luft ist."""
    xs = [v[0] for v in p.values() if isinstance(v, tuple) and not isinstance(v[0], tuple)]  # ohne leg2/arm2
    ys = [v[1] for v in p.values() if isinstance(v, tuple) and not isinstance(v[0], tuple)]
    breite = (max(xs) - min(xs)) / 2 + 7
    if max(ys) < 88:  # Sprung: Schatten kleiner
        breite *= 0.6
    return (f'<ellipse cx="{(max(xs) + min(xs)) / 2}" cy="95.4" rx="{breite}" ry="2.6" '
            f'fill="#1f2a3a" opacity="0.13"/>')


def side(p, color=INK):
    """Piktogramm-Figur von der Seite. Optional leg2 = (Knie, Fuss, Zehe) des hinteren Beins."""
    out = [schatten(p)]
    if "leg2" in p:
        k2, f2, t2 = p["leg2"]
        out.append(line([p["hip"], k2, f2, t2], "#aab4c2"))
    if "arm2" in p:
        e2, h2 = p["arm2"]
        out.append(line([p["neck"], e2, h2], "#aab4c2"))
    out += [line([p["hip"], p["knee"], p["foot"], p["toe"]], color),
            line([p["neck"], p["hip"]], color, 10),
            line([p["neck"], p["elbow"], p["hand"]], color), head(p, color)]
    return "".join(out)


def front(p, color=INK):
    """Piktogramm-Figur von vorn: zwei Beine, zwei Arme."""
    return "".join([schatten(p),
                    line([p["hip"], p["lknee"], p["lfoot"]], color),
                    line([p["hip"], p["rknee"], p["rfoot"]], color),
                    line([p["neck"], p["hip"]], color, 10),
                    line([p["neck"], p["lelbow"], p["lhand"]], color),
                    line([p["neck"], p["relbow"], p["rhand"]], color), head(p, color)])


def svg(body, props=""):
    return (f'<svg viewBox="0 0 130 100" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
            f'<line x1="2" y1="96.4" x2="128" y2="96.4" stroke="{GROUND}" stroke-width="1.4"/>'
            f'{props}{body}</svg>')


def matte(x1, x2):
    return (f'<rect x="{x1}" y="91.2" width="{x2 - x1}" height="3.3" rx="1.4" '
            f'fill="#eef1f5" stroke="#9aa5b4" stroke-width="1"/>')


def hallenlinie(x):
    return f'<rect x="{x - 2.5}" y="91.5" width="5" height="4.5" rx="1" fill="{SPORT}"/>'


def bogen(x1, y1, x2, y2, top):
    return (f'<path d="M{x1} {y1} Q{(x1 + x2) / 2} {top} {x2} {y2}" fill="none" stroke="#9aa5b4" '
            f'stroke-width="1.6" stroke-dasharray="3 3"/>')


def wendelinie(x):
    return f'<line x1="{x}" y1="82" x2="{x}" y2="96" stroke="{SPORT}" stroke-width="2.4"/>'


def shift(p, dx, dy):
    return {k: (v[0] + dx, v[1] + dy) for k, v in p.items() if not isinstance(v[0], tuple)}


HAMPEL_ZU = dict(head=(65, 22), neck=(65, 30), hip=(65, 58), lknee=(62, 76), lfoot=(61, 94),
                 rknee=(68, 76), rfoot=(69, 94), lelbow=(59, 44), lhand=(57, 58), relbow=(71, 44), rhand=(73, 58))
HAMPEL_AUF = dict(head=(65, 24), neck=(65, 32), hip=(65, 60), lknee=(54, 77), lfoot=(45, 94),
                  rknee=(76, 77), rfoot=(85, 94), lelbow=(55, 20), lhand=(62, 9), relbow=(75, 20), rhand=(68, 9))
SEIT = dict(head=(44, 32), neck=(44, 40), hip=(45, 63), lknee=(40, 78), lfoot=(41, 94),
            rknee=(49, 78), rfoot=(48, 94), lelbow=(37, 51), lhand=(40, 59), relbow=(52, 51), rhand=(49, 59))


STUETZ = dict(head=(106, 64), neck=(96, 68), hip=(71, 75), knee=(54, 81), foot=(38, 91), toe=(34, 93.5),
              elbow=(96, 81), hand=(96, 93))
STRECK = dict(head=(62, 14), neck=(62, 22), hip=(62, 48), knee=(62, 66), foot=(62, 82), toe=(68, 84),
              elbow=(71, 18), hand=(77, 6))


def bilder(key):
    """Zwei Bilder (Start, Ende) je Station."""
    if key == "liegestuetz":
        b = dict(head=(107, 81), neck=(96, 84), hip=(71, 89), knee=(54, 91.5), foot=(38, 93), toe=(34, 93.8),
                 elbow=(84, 89), hand=(96, 93))
        return svg(side(STUETZ), matte(8, 124)), svg(side(b), matte(8, 124))
    if key == "situps":
        a = dict(head=(107, 86), neck=(96, 88), hip=(70, 88.5), knee=(57, 76), foot=(43, 89), toe=(36, 91),
                 elbow=(101, 80), hand=(104, 84))
        b = dict(head=(57, 55), neck=(63, 64), hip=(72, 87), knee=(56, 77), foot=(43, 89), toe=(36, 91),
                 elbow=(55, 70), hand=(53, 63))
        return svg(side(a), matte(10, 122)), svg(side(b), matte(10, 122))
    if key == "ruecken":  # Rueckenheben in Bauchlage, Partner haelt die Fuesse
        a = dict(head=(106, 85), neck=(96, 88), hip=(68, 89), knee=(50, 90), foot=(32, 90), toe=(26, 92.5),
                 elbow=(99, 80), hand=(104, 84))
        b = dict(head=(102, 70), neck=(93, 76), hip=(68, 89), knee=(50, 90), foot=(32, 90), toe=(26, 92.5),
                 elbow=(95, 66), hand=(101, 69))
        return svg(side(a), matte(8, 124)), svg(side(b), matte(8, 124))
    if key == "kniebeuge":
        a = dict(head=(62, 16), neck=(62, 24), hip=(62, 52), knee=(64, 72), foot=(62, 91), toe=(70, 93.5),
                 elbow=(65, 38), hand=(66, 52))
        b = dict(head=(65, 39), neck=(60, 46), hip=(45, 70), knee=(70, 68), foot=(62, 91), toe=(70, 93.5),
                 elbow=(78, 48), hand=(95, 48))
        return svg(side(a)), svg(side(b))
    if key == "tippen":  # Schulter-Tippen im hohen Stuetz
        b = dict(STUETZ, elbow=(104, 82), hand=(97, 70), arm2=((96, 81), (96, 93)))
        return svg(side(STUETZ)), svg(side(b))
    if key == "burpee":
        return svg(side(STUETZ)), svg(side(STRECK), '<line x1="62" y1="88" x2="62" y2="93" stroke="#9aa5b4" stroke-width="1.6" stroke-dasharray="2 2"/>')
    if key == "seitsprung":
        return (svg(front(SEIT), hallenlinie(65)),
                svg(front(shift(SEIT, 42, -7)), hallenlinie(65) + bogen(46, 90, 88, 84, 62)))
    if key == "pendel":  # Pendellauf 4 x 9 m, Linie mit der Hand antippen
        a = dict(head=(64, 26), neck=(62, 34), hip=(58, 58), knee=(70, 70), foot=(66, 86), toe=(73, 84),
                 elbow=(70, 45), hand=(77, 40), leg2=((52, 76), (44, 89), (48, 94)))
        b = dict(head=(108, 62), neck=(101, 58), hip=(86, 60), knee=(95, 76), foot=(90, 94), toe=(97, 94),
                 elbow=(108, 74), hand=(117, 92))
        props = wendelinie(14) + wendelinie(118)
        return svg(side(a), props), svg(side(b), props)
    raise ValueError(key)


# ---------------------------------------------------------------- Stationen

# Punkte: grenzen = (ab 4 P, ab 3 P, ab 2 P). Darunter 1 Punkt, wenn der Versuch durchgezogen wurde.
# 0 Punkte nur bei Verweigerung oder Abbruch ("x" im Bogen).
# richtung "hoch": mehr ist besser. "tief": weniger ist besser (Zeit).
# Eigene Richtwerte fuer 14-jaehrige Jungen (8. Klasse), keine amtliche Tabelle. Nach dem Einsatz anpassen.
# bild: Schluessel fuer bilder(), cap: Beschriftung der zwei Bilder auf der Karte.
STATIONEN = [
    dict(nr=1, bild="liegestuetz", titel="Liegestütz", kurz="Liegestütz", faehigkeit="Kraft Arme", farbe="#e0453a",
         tint="#fdecea", material="1 Matte", einheit="Wdh.", richtung="hoch", grenzen=(20, 15, 10),
         messung="Anzahl in 30 Sekunden",
         schritte=["Hände schulterbreit, Körper gerade wie ein Brett.",
                   "Runter, bis die Brust die Faust deines Partners berührt.",
                   "Arme wieder ganz durchstrecken. Das ist eine Wiederholung."],
         zaehlen="Der Partner kniet daneben und legt eine Faust unter deine Brust. Es zählen nur Wiederholungen mit Brust an der Faust und gestreckten Armen.",
         achtung="Der Po hängt nicht durch und zeigt nicht nach oben."),
    dict(nr=2, bild="situps", titel="Sit-ups", kurz="Sit-ups", faehigkeit="Kraft Bauch", farbe="#d9822b",
         tint="#fcf0e3", material="2 Matten", einheit="Wdh.", richtung="hoch", grenzen=(27, 22, 17),
         messung="Anzahl in 30 Sekunden",
         schritte=["Auf den Rücken legen, Knie anwinkeln.",
                   "Fingerspitzen an die Schläfen, Ellbogen zeigen zur Seite.",
                   "Hoch, bis die Ellbogen die Knie berühren, dann wieder ganz ablegen."],
         zaehlen="Der Partner hält deine Füße am Boden fest und zählt laut. Es zählt nur, wenn die Ellbogen die Knie berühren und die Schultern wieder die Matte.",
         achtung="Nicht mit den Händen am Kopf ziehen."),
    dict(nr=3, bild="ruecken", titel="Rückenheben", kurz="Rücken", faehigkeit="Kraft Rücken", farbe="#b8860b",
         tint="#faf3dc", material="1 Matte", einheit="Wdh.", richtung="hoch", grenzen=(24, 19, 14),
         messung="Anzahl in 30 Sekunden",
         schritte=["Auf den Bauch legen, Fingerspitzen an die Schläfen, Blick zur Matte. Die Füße bleiben liegen.",
                   "Oberkörper heben, bis dein Kinn höher ist als die Faust deines Partners.",
                   "Wieder ablegen, bis die Stirn die Matte berührt. Das ist eine Wiederholung."],
         zaehlen="Der Partner kniet vor deinem Kopf und stellt eine Faust (Daumen oben) vor dir auf die Matte. Es zählt nur, wenn dein Kinn oben höher ist als seine Faust und deine Stirn unten die Matte berührt.",
         achtung="Langsam und kontrolliert, nicht ins Hohlkreuz schleudern. Der Kopf bleibt in Verlängerung der Wirbelsäule."),
    dict(nr=4, bild="seitsprung", titel="Seitsprung über die Linie", kurz="Seitsprung", faehigkeit="Koordination, Tempo",
         farbe="#c43d74", tint="#fbe9f1", material="eine Hallenlinie", einheit="Wdh.", richtung="hoch",
         grenzen=(36, 30, 24), messung="Anzahl in 30 Sekunden",
         schritte=["Füße geschlossen neben eine Hallenlinie stellen.",
                   "Beidbeinig seitlich über die Linie springen und wieder zurück.",
                   "So schnell wie möglich, die Füße bleiben zusammen. Hin und zurück ist eine Wiederholung."],
         zaehlen="Einmal hin und wieder zurück zählt 1. Der Partner zählt nur, wenn du wieder auf der Startseite landest. Berührst du dabei die Linie, zählt dieser Sprung nicht.",
         achtung="Klein und flach springen, nicht hoch. Das spart Kraft."),
    dict(nr=5, bild="kniebeuge", titel="Kniebeugen", kurz="Kniebeugen", faehigkeit="Kraft Beine", farbe="#2f6bd8",
         tint="#e7eefc", material="1 Langbank", einheit="Wdh.", richtung="hoch", grenzen=(28, 24, 20),
         messung="Anzahl in 30 Sekunden",
         schritte=["Mit dem Rücken zur Langbank stellen, Füße schulterbreit, Arme nach vorn.",
                   "Po nach hinten unten, bis er die Bank kurz antippt. Nicht hinsetzen.",
                   "Wieder ganz aufrichten, Knie gestreckt. Das ist eine Wiederholung."],
         zaehlen="Der Partner schaut von der Seite. Es zählt nur, wenn der Po die Bank berührt und du oben mit gestreckten Knien stehst.",
         achtung="Nur antippen, nicht auf die Bank plumpsen. Fersen bleiben am Boden."),
    dict(nr=6, bild="tippen", titel="Schulter-Tippen im Stütz", kurz="Schulter-Tippen", faehigkeit="Rumpfkraft",
         farbe="#0f8a8a", tint="#e1f3f3", material="kein Material", einheit="Wdh.", richtung="hoch",
         grenzen=(20, 16, 13), messung="Anzahl in 30 Sekunden",
         schritte=["Hoher Stütz wie beim Liegestütz, Füße hüftbreit, Körper gerade.",
                   "Rechte Hand tippt auf die linke Schulter, zurück auf den Boden.",
                   "Dann linke Hand auf die rechte Schulter. Rechts und links ist eine Wiederholung."],
         zaehlen="Der Partner zählt nur die Tipps der rechten Hand. Es zählt nicht, wenn dabei ein Knie den Boden berührt.",
         achtung="Hüfte ruhig halten, nicht hin und her schaukeln. Lieber etwas langsamer und sauber."),
    dict(nr=7, bild="burpee", titel="Burpees", kurz="Burpees", faehigkeit="Ausdauer, ganzer Körper", farbe="#2f8f6b",
         tint="#e5f4ee", material="kein Material", einheit="Wdh.", richtung="hoch", grenzen=(14, 11, 8),
         messung="Anzahl in 30 Sekunden", cap=("Unten", "Oben"), fotos=["burpee-unten", "burpee-oben"], foto_format=[1.82, 0.83],
         schritte=["Aus dem Stand in die Hocke, Hände auf den Boden.",
                   "Beine nach hinten springen in den Stütz, Körper gerade. Beine wieder heranspringen.",
                   "Hochspringen und über dem Kopf in die Hände klatschen. Das ist eine Wiederholung."],
         zaehlen="Der Partner zählt jedes Klatschen über dem Kopf. Es zählt nur, wenn vorher beide Füße hinten im Stütz gelandet sind. Ein Liegestütz ist nicht nötig.",
         achtung="Weich landen. Der Rücken hängt im Stütz nicht durch."),
    dict(nr=8, bild="pendel", titel="Pendellauf 4 × 9 m", kurz="Pendellauf", faehigkeit="Schnelligkeit",
         farbe="#7a4fd6", tint="#efe9fc", material="Volleyballfeld, Stoppuhr", einheit="s", richtung="tief",
         grenzen=(10.2, 10.8, 11.5), messung="Zeit, der Lehrer stoppt", lehrer=True, cap=("Start", "Wenden"),
         schritte=["Start hinter der Seitenlinie des Volleyballfelds. Auf \"Los\" zur anderen Seitenlinie sprinten.",
                   "Die Linie mit der Hand antippen, umdrehen, zurücksprinten.",
                   "Viermal laufen (hin, zurück, hin, zurück). Nach dem vierten Lauf ins Ziel durchsprinten."],
         zaehlen="Station beim Lehrer: Er gibt das Startsignal und stoppt die Zeit. Wer die Linie nicht mit der Hand berührt, läuft nochmal.",
         achtung="Beim Wenden tief gehen. Nach dem Ziel auslaufen, nicht abrupt stoppen."),
]
LEHRER_NR = 8


# Was genau 1 Wiederholung ist (steht gross auf Karte und Laufzettel).
EINS = {1: ('1 Wdh.', 'Brust berührt die Faust, dann Arme ganz durchgestreckt.'), 2: ('1 Wdh.', 'Ellbogen berühren die Knie, dann Schultern zurück auf die Matte.'), 3: ('1 Wdh.', 'Kinn höher als die Faust, dann Stirn zurück auf die Matte.'), 4: ('1 Wdh.', 'einmal über die Linie und wieder zurück.'), 5: ('1 Wdh.', 'Po tippt die Bank an, dann oben mit gestreckten Knien stehen.'), 6: ('1 Wdh.', 'einmal rechts und einmal links auf die Schulter tippen.'), 7: ('1 Wdh.', 'beide Füße hinten im Stütz, dann über dem Kopf klatschen.'), 8: ('Gewertet', 'die Zeit für 4 × 9 m. Jede Linie mit der Hand berührt, sonst nochmal.')}
for _s in STATIONEN:
    _s["eins"] = EINS[_s["nr"]]


def fmt(v):
    return f"{v:.1f}".replace(".", ",")


def baender(s):
    g4, g3, g2 = s["grenzen"]
    e = s["einheit"]
    if s["richtung"] == "hoch":
        return [f"ab {g4} {e}", f"{g3} bis {g4 - 1}", f"{g2} bis {g3 - 1}", f"unter {g2}"]
    return [f"bis {fmt(g4)} s", f"bis {fmt(g3)} s", f"bis {fmt(g2)} s", f"über {fmt(g2)} s"]


# ---------------------------------------------------------------- Seitenrahmen

NAV = [("index.html", "Stunde"), ("halle.html", "Halle"), ("stationskarten.html", "Stationen"),
       ("timer.html", "Timer"), ("bewertung.html", "Bewertung")]


def page(file, title, desc, body, css=""):
    cur = ' aria-current="page"'
    links = "".join(
        f'<li><a class="link" href="{f}"{cur if f == file else ""}>{n}</a></li>'
        for f, n in NAV)
    style = f"<style>{css}</style>\n" if css else ""
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#fff8ee">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Fitness 8">
<link rel="stylesheet" href="style.css">
<link rel="stylesheet" href="fitness.css">
{style}</head>
<body>
<header class="nav"><div class="wrap">
<a class="brand" href="index.html"><img src="icon.svg" alt="" width="30" height="30">Fitness-Check <b>8</b></a>
<nav aria-label="Hauptnavigation"><ul>{links}</ul></nav>
</div></header>
<main class="fit"><div class="wrap">
{body}
</div></main>
<footer class="foot"><div class="wrap"><span>Sport Klasse 8 · Fitness-Check · Note Fitness und Kraft</span><span>Richtwerte: eigene Werte für 14-jährige Jungen, keine amtliche Tabelle</span></div></footer>
</body>
</html>
"""


FITNESS_CSS = f"""/* Fitness-Check Klasse 8: Zusatz zu style.css (Fussball-Seite). Fachfarbe Sport: Korallrot. */
main.fit{{--accent:{SPORT};--accent-ink:#fff;--accent-soft:#fdecea;--ct:{SPORT};--cs:#fdecea}}
.brand b{{color:{SPORT}}}
main.fit .btn-primary{{background:{SPORT};color:#fff}}
main.fit .btn-primary:hover{{background:#c4372d}}
body{{background:var(--bg) radial-gradient(900px 500px at 92% -8%,#ffd6cf 0,transparent 60%),radial-gradient(700px 420px at -6% 8%,#ffe7b8 0,transparent 60%) no-repeat}}
.tl-step.test{{background:#fff;border-radius:var(--r-card);padding:26px 20px;border:2px solid {SPORT}}}
.stnum{{display:inline-flex;width:26px;height:26px;border-radius:50%;color:#fff;font-weight:800;font-size:.85rem;align-items:center;justify-content:center;vertical-align:middle;margin-right:6px}}
.rot{{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}}
.rot span{{display:inline-flex;align-items:center;padding:4px 12px 4px 4px;border-radius:999px;background:var(--surface);border:1px solid var(--line);font-size:.9rem;font-weight:600}}
.plan-svg{{width:100%;height:auto;display:block;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-card)}}
.legend-row{{display:flex;flex-wrap:wrap;gap:14px;margin-top:12px;font-size:.9rem;color:var(--ink-soft)}}
.legend-row i{{display:inline-block;width:22px;height:10px;border-radius:3px;margin-right:6px;vertical-align:middle}}
.steps-3{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:20px}}
@media (max-width:860px){{.steps-3{{grid-template-columns:1fr}}}}
.steps-3 .panel b.big{{display:block;font-size:2.2rem;color:{SPORT};line-height:1;margin-bottom:6px}}
h2.title.sm{{font-size:clamp(1.5rem,3vw,2.1rem);margin-top:56px}}
@media print{{
  .tl-step.test{{border-width:1.5px;padding:10px 12px}}
  .plan-svg{{border:1px solid #ccc}}
  h2.title.sm{{margin-top:16px;break-after:avoid}}
}}
"""


def head_block(crumb, h1, goal, facts, actions=""):
    tags = "".join(f'<span class="tag">{t}</span>' for t in facts)
    act = f'<div class="page-actions no-print">{actions}</div>' if actions else ""
    return (f'<div class="page-head"><div class="crumb"><a href="index.html">Fitness-Check Klasse 8</a> &nbsp;/&nbsp; {crumb}</div>'
            f'<h1>{h1}</h1><p class="goal">{goal}</p><div class="facts">{tags}</div>{act}</div>')


def stpill(s):
    return f'<span class="stnum" style="background:{s["farbe"]}">{s["nr"]}</span>'


# ---------------------------------------------------------------- Reiter "Stunde"

ABLAUF = [
    dict(zeit="0 bis 10", art="Aufwärmen", titel="Ketten-Fangen",
         aufbau="Ganze Halle, die Hallenlinien sind die Grenze. Zwei Fänger.",
         punkte=["Wer gefangen wird, nimmt den Fänger an die Hand, die Kette wird länger.",
                 "Nur die <b>Endglieder</b> dürfen fangen. Ab vier Gliedern teilt sich die Kette in zwei Zweier-Ketten.",
                 "Zwei Runden. Die letzten zwei Freien sind die neuen Fänger."],
         merk="Erst warm werden, dann zählt es."),
    dict(zeit="10 bis 15", art="Einteilen", titel="Mobilisieren und Duos bilden",
         aufbau="Kreis in der Hallenmitte.",
         punkte=["20 Hampelmänner locker, Arme kreisen, 10 Ausfallschritte, 10 Kniebeugen, 5 langsame Burpees.",
                 "Du teilst <b>8 Duos</b> ein und legst fest, wer A und wer B ist. Jedes Duo bekommt einen Laufzettel und einen Stift.",
                 "Duo 1 startet an Station 1, Duo 2 an Station 2 und so weiter. Duo 8 beginnt bei dir am Pendellauf."],
         merk="Wer übt, zählt nicht. Der Partner zählt laut.",
         note="Fehlt jemand (15 Schüler): ein Dreier-Duo, der Dritte testet in der Phase \"Eintragen und weiter\", du stoppst 30 s auf dem Handy. Bei 14 Schülern: 7 Duos, pro Runde bleibt eine Station frei."),
    dict(zeit="15 bis 30", art="Erklären", titel="Stationen zeigen und Proberunde",
         aufbau="Alle gehen gemeinsam von Station zu Station. Die Stationskarten liegen schon aus.",
         punkte=["An jeder Station machst du die Übung einmal vor und sagst die <b>Zählregel</b>: Faust unter der Brust, Ellbogen an die Knie, Kinn über die Faust, Seitsprung hin und zurück zählt 1, Po an die Bank, nur rechte Hand zählt, Klatschen über dem Kopf.",
                 "Am Pendellauf zeigst du einmal den Weg: Linie antippen, viermal laufen.",
                 "Dann <b>Proberunde</b> mit dem Timer (Modus Probe): 10 Sekunden ausprobieren, 20 Sekunden weiter. Nur Technik, nicht zählen."],
         merk="Nur saubere Wiederholungen zählen."),
    dict(zeit="30 bis 43", art="Test", titel="Der Fitness-Check", test=True,
         aufbau="Jedes Duo an seiner Startstation, Laufzettel und Stift dabei. Timer im Modus Test, 8 Runden.",
         punkte=["Jede Runde dauert 90 Sekunden: <b>A testet 30 s</b>, 15 s Tausch, <b>B testet 30 s</b>, 15 s Wert eintragen und eine Station weiter.",
                 "Du stehst die ganze Zeit an Station 8 mit der Stoppuhr. Das Duo, das bei dir ist, läuft nacheinander. Die Zeit trägst du sofort in den Bewertungsbogen ein.",
                 "Nach 8 Runden hat jedes Duo alle Stationen. Alle Stationen sind in jeder Runde besetzt, keiner wartet."],
         merk="Gegen die Uhr, nicht gegeneinander.",
         note="Die 30 Sekunden bei Station 8 sind Wartezeit. Der Lauf selbst dauert nur etwa 10 bis 11 Sekunden, deshalb schaffen A und B ihn locker in einer Runde. Von Station 8 aus siehst du die Stationen 1, 7 und 4 gut, die anderen nach Gehör."),
    dict(zeit="43 bis 55", art="Pause", titel="Trinken und Laufzettel einsammeln",
         aufbau="Bank an der Wand, Trinkflaschen.",
         punkte=["Laufzettel einsammeln und kurz auf Lücken prüfen.",
                 "Wer an einer Station unsauber gezählt wurde, darf sie jetzt <b>einmal unter deiner Aufsicht</b> wiederholen.",
                 "Wenn Zeit bleibt: die ersten Werte schon ins iPad tippen."],
         merk="Kurz durchatmen, gleich wird gespielt."),
    dict(zeit="55 bis 82", art="Spiel", titel="Burgball 8 gegen 8",
         aufbau="Ganze Halle. Pro Team eine Burg an der Stirnseite: ein Kasten, oben drauf ein Medizinball. Zwei Softbälle. Leibchen. Plan im Reiter Halle.",
         punkte=["Ziel: den Medizinball auf der gegnerischen Burg mit dem Softball <b>herunterwerfen</b>.",
                 "Nicht mit dem Ball laufen, nur passen. Ein Wächter pro Team darf die eigene Burg decken.",
                 "Um jede Burg liegt ein Halbkreis aus Hütchen (3 m): den darf keiner betreten. Nach jedem Treffer neuer Wächter. Ab Minute 10 spielt ein <b>zweiter Softball</b> mit. Teams nach 13 Minuten neu mischen."],
         merk="Spielt zusammen, wer frei ist, bekommt den Ball."),
    dict(zeit="82 bis 90", art="Abschluss", titel="Dehnen und Rückmeldung",
         aufbau="Kreis in der Mitte.",
         punkte=["Oberschenkel, Waden, Brust, Bauch und Rücken je 20 Sekunden dehnen.",
                 "Jeder nennt seine <b>stärkste Station</b> und eine, an der er arbeiten will.",
                 "Die Note gibt es nächste Stunde, wenn alle Werte im Bogen sind."],
         merk="Heute gemessen, nächstes Mal wissen wir mehr."),
]

MATERIAL = [
    "4 Turnmatten (1 Liegestütz, 2 Sit-ups, 1 Rückenheben), 1 Langbank für die Kniebeugen",
    "Volleyballfeld-Linien (das Feld ist 9 m breit, das ist die Pendellauf-Strecke)",
    "Stoppuhr oder Handy, iPad mit dem Timer, Ton laut",
    "Laufzettel (5 Blätter, halbiert), 8 Stifte, Stationskarten (4 Blätter, halbiert)",
    "Für Burgball: 2 Kästen (oberes Teil reicht), 2 Medizinbälle, 2 Softbälle, 8 Leibchen, 10 Hütchen",
]

SICHERHEIT = [
    "Pendellauf: Die Seitenlinien des Volleyballfelds liegen 3 m vor der Wand. Nicht bis zur Wand laufen.",
    "Sit-ups und Rückenheben: Hände an den Schläfen, nicht am Kopf ziehen, nicht schleudern.",
    "Seitsprung, Burpees und Kniebeugen auf dem Hallenboden, nicht auf der Matte (Umknickgefahr).",
    "Wer Schmerzen hat, hört auf. Es gibt dann einen Nachtermin, keine schlechte Note.",
]

PROBLEME = [
    "<b>15 Schüler:</b> ein Dreier-Duo, der Dritte testet in der Phase \"Eintragen und weiter\". <b>14 Schüler:</b> 7 Duos, eine Station ist pro Runde frei.",
    "<b>Ohne Sportzeug oder verletzt:</b> Zähl-Kontrolle an Station 6 und 7 oder Schiedsrichter beim Burgball. Nachtermin für die Note.",
    "<b>Streit ums Zählen:</b> In der Trinkpause wird die Station unter deiner Aufsicht wiederholt.",
    "<b>Duo trödelt beim Wechsel:</b> Der Timer läuft weiter, die verlorene Zeit geht vom eigenen Versuch ab.",
    "<b>Schummeln beim Zählen:</b> Du gehst in den 15 s Wechselzeit stichprobenartig vorbei und schaust auf die Laufzettel. Unrealistische Werte werden in der Pause wiederholt.",
]


def build_index():
    steps = []
    for a in ABLAUF:
        li = "".join(f"<li>{p}</li>" for p in a["punkte"])
        note = f'<p class="tl-note">{a["note"]}</p>' if a.get("note") else ""
        cls = "tl-step test" if a.get("test") else "tl-step"
        extra = ""
        if a.get("test"):
            extra = '<div class="rot">' + "".join(
                f'<span>{stpill(s)}{s["kurz"]}</span>' for s in STATIONEN) + "</div>"
        steps.append(
            f'<div class="{cls}"><div class="tl-time">{a["zeit"]}<span>Minuten</span></div>'
            f'<div class="tl-body"><span class="tag stufe">{a["art"]}</span><h3>{a["titel"]}</h3>'
            f'<p class="aufbau"><b>Aufbau:</b> {a["aufbau"]}</p><ul>{li}</ul>{extra}'
            f'<p class="merk"><b>Merksatz:</b> {a["merk"]}</p>{note}</div></div>')
    li = lambda xs: "".join(f"<li>{x}</li>" for x in xs)
    actions = ('<a class="btn btn-primary" href="timer.html">Timer starten</a>'
               '<a class="btn btn-ghost" href="bewertung.html">Bewertungsbogen</a>'
               '<a class="btn btn-ghost" href="laufzettel.html">Laufzettel drucken</a>'
               '<button class="btn btn-ghost" onclick="window.print()">Als PDF herunterladen</button>')
    body = head_block(
        "Stunde", "Fitness-Check: eine Note in einer Doppelstunde",
        "Acht kurze Tests im Zirkel, die Duos zählen sich gegenseitig, du stoppst den Pendellauf. Danach wird gespielt. Ergibt die Note für Fitness und Kraft.",
        ["90 Minuten", "16 Schüler, 8 Duos", "Halle", "Testzeit 12 Minuten", "Note: 8 × 4 = 32 Punkte"],
        actions)
    body += (f'<div class="timeline">{"".join(steps)}</div>'
             f'<div class="aside-grid"><div class="panel"><h3>Material</h3><ul class="plain">{li(MATERIAL)}</ul></div>'
             f'<div class="panel warn"><h3>Sicherheit</h3><ul class="plain">{li(SICHERHEIT)}</ul></div></div>'
             f'<div class="panel" style="margin-top:16px"><h3>Wenn etwas schiefgeht</h3><ul class="plain">{li(PROBLEME)}</ul></div>'
             '<p class="sub" style="margin-top:20px">Lehrplan Basis-Sport Mittelschule 8, Lernbereich 1 Gesundheit und Fitness: konditionelle Fähigkeiten (Kraft, Schnelligkeit, Ausdauer) und Koordination überprüfen und die eigene Leistungsfähigkeit einschätzen.</p>')
    return page("index.html", "Fitness-Check Klasse 8: Stunde",
                "Doppelstunde Fitness-Check Sport Klasse 8 mit acht Stationen und Abschlussspiel.", body)


# ---------------------------------------------------------------- Reiter "Halle"

S = 28  # Pixel pro Meter
HX, HY, HW, HH = 20, 20, 28 * S, 15 * S          # Halle 28 x 15 m
CX, CY, CW, CH = HX + 5 * S, HY + 3 * S, 18 * S, 9 * S  # Volleyballfeld 18 x 9 m, mittig


def hall_base(court_strong=True):
    op = "1" if court_strong else ".45"
    mid = CX + CW // 2
    return (f'<rect x="{HX}" y="{HY}" width="{HW}" height="{HH}" rx="10" fill="#fbf7f0" stroke="#8a7f72" stroke-width="3"/>'
            f'<g opacity="{op}"><rect x="{CX}" y="{CY}" width="{CW}" height="{CH}" fill="none" stroke="#e8a23a" stroke-width="3"/>'
            f'<line x1="{mid}" y1="{CY}" x2="{mid}" y2="{CY + CH}" stroke="#e8a23a" stroke-width="3"/>'
            f'<line x1="{mid - 3 * S}" y1="{CY}" x2="{mid - 3 * S}" y2="{CY + CH}" stroke="#e8a23a" stroke-width="1.5"/>'
            f'<line x1="{mid + 3 * S}" y1="{CY}" x2="{mid + 3 * S}" y2="{CY + CH}" stroke="#e8a23a" stroke-width="1.5"/></g>'
            f'<text x="{HX + 10}" y="{HY + HH - 10}" font-size="12" fill="#8a7f72" font-family="sans-serif">Halle, ca. 28 × 15 m · orange: Volleyballfeld 18 × 9 m</text>')


def pill(x, y, s, w=150):
    return (f'<g><rect x="{x - w / 2}" y="{y - 16}" width="{w}" height="32" rx="16" fill="{s["tint"]}" stroke="{s["farbe"]}" stroke-width="2.2"/>'
            f'<circle cx="{x - w / 2 + 17}" cy="{y}" r="12" fill="{s["farbe"]}"/>'
            f'<text x="{x - w / 2 + 17}" y="{y + 5}" text-anchor="middle" font-size="14" font-weight="800" fill="#fff" font-family="sans-serif">{s["nr"]}</text>'
            f'<text x="{x - w / 2 + 35}" y="{y + 5}" font-size="13.5" font-weight="700" fill="{INK}" font-family="sans-serif">{s["kurz"]}</text></g>')


def mat(x, y, w=2 * S, h=1 * S):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#dfe6ee" stroke="#7d8a9a" stroke-width="1.5"/>'


def person(x, y, label, fill=INK):
    return (f'<circle cx="{x}" cy="{y}" r="11" fill="{fill}"/>'
            f'<text x="{x}" y="{y + 4.5}" text-anchor="middle" font-size="12" font-weight="800" fill="#fff" font-family="sans-serif">{label}</text>')


def hall_test_svg():
    st = {s["nr"]: s for s in STATIONEN}
    top_y = HY + 1.4 * S      # Streifen zwischen Wand und Feld oben
    bot_y = CY + CH + 1.6 * S
    run_x = CX + 1.2 * S
    right_x = CX + CW         # Grundlinie rechts
    parts = [hall_base()]
    # 1 Liegestuetz, 2 Sit-ups, 3 Rueckenheben: Matten oben
    parts += [mat(CX + 2.5 * S, HY + 0.4 * S), pill(CX + 3.5 * S, top_y + 18, st[1], w=140),
              mat(CX + 7.6 * S, HY + 0.4 * S), mat(CX + 9.8 * S, HY + 0.4 * S), pill(CX + 9.8 * S, top_y + 18, st[2], w=140),
              mat(CX + 14.5 * S, HY + 0.4 * S), pill(CX + 15.5 * S, top_y + 18, st[3], w=140)]
    # 4 Seitsprung ueber die rechte Grundlinie
    parts += [f'<line x1="{right_x}" y1="{CY + 3 * S}" x2="{right_x}" y2="{CY + 6 * S}" stroke="{st[4]["farbe"]}" stroke-width="7" stroke-linecap="round"/>',
              pill(right_x + 2.5 * S, CY + 4.5 * S, st[4], w=128)]
    # 5 Kniebeugen, 6 Schulter-Tippen, 7 Burpees: unten von rechts nach links
    parts += [pill(CX + 15.5 * S, bot_y, st[5], w=140), pill(CX + 9.8 * S, bot_y, st[6], w=168),
              pill(CX + 3.5 * S, bot_y, st[7], w=140)]
    # 8 Pendellauf quer ueber das Feld (9 m), Lehrer
    parts += [f'<line x1="{run_x}" y1="{CY}" x2="{run_x}" y2="{CY + CH}" stroke="{st[8]["farbe"]}" stroke-width="4" stroke-dasharray="10 7"/>',
              f'<path d="M{run_x - 8} {CY + 16} L{run_x} {CY + 4} L{run_x + 8} {CY + 16}" fill="none" stroke="{st[8]["farbe"]}" stroke-width="3"/>',
              f'<path d="M{run_x - 8} {CY + CH - 16} L{run_x} {CY + CH - 4} L{run_x + 8} {CY + CH - 16}" fill="none" stroke="{st[8]["farbe"]}" stroke-width="3"/>',
              f'<text x="{run_x + 10}" y="{CY + CH / 2 - 40}" font-size="12" fill="{st[8]["farbe"]}" font-weight="700" font-family="sans-serif">9 m</text>',
              pill(HX + 2.5 * S, CY + CH / 2, st[8], w=128),
              person(run_x + 1.6 * S, CY + CH / 2 + 20, "L", SPORT)]
    # Bank fuer Flaschen und Stifte
    parts += [f'<rect x="{HX + 0.6 * S}" y="{HY + HH - 1.4 * S}" width="{4 * S}" height="12" rx="3" fill="#c9a77c" stroke="#8a6a44"/>',
              f'<text x="{HX + 0.6 * S}" y="{HY + HH - 1.4 * S - 6}" font-size="11.5" fill="#8a6a44" font-family="sans-serif">Bank: Trinken, Ersatzstifte</text>']
    # Laufrichtung
    cx, cy = CX + CW / 2 + 30, CY + CH / 2
    parts += ['<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#6b7482"/></marker></defs>',
              f'<path d="M{cx - 130} {cy - 40} A150 80 0 0 1 {cx + 130} {cy - 40}" fill="none" stroke="#6b7482" stroke-width="2.5" stroke-dasharray="6 6" marker-end="url(#ah)"/>',
              f'<path d="M{cx + 130} {cy + 40} A150 80 0 0 1 {cx - 130} {cy + 40}" fill="none" stroke="#6b7482" stroke-width="2.5" stroke-dasharray="6 6" marker-end="url(#ah)"/>',
              f'<rect x="{cx - 105}" y="{cy - 22}" width="210" height="44" rx="10" fill="#fbf7f0"/>',
              f'<text x="{cx}" y="{cy - 4}" text-anchor="middle" font-size="14" font-weight="700" fill="{INK}" font-family="sans-serif">im Uhrzeigersinn weiter</text>',
              f'<text x="{cx}" y="{cy + 15}" text-anchor="middle" font-size="12.5" fill="#6b7482" font-family="sans-serif">1 → 2 → 3 → … → 7 → 8 → 1</text>']
    return (f'<svg class="plan-svg" viewBox="0 0 {HX * 2 + HW} {HY * 2 + HH}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="Hallenplan Fitness-Check mit acht Stationen">{"".join(parts)}</svg>')


def hall_spiel_svg():
    parts = [hall_base(court_strong=False)]
    mid_y = HY + HH / 2
    for side_, x, col, lbl in (("l", HX + 1.4 * S, "#2f6bd8", "A"), ("r", HX + HW - 1.4 * S, SPORT, "B")):
        sign = 1 if side_ == "l" else -1
        # Hütchen-Halbkreis 3 m
        for k in range(5):
            ang = math.radians(-80 + k * 40)
            hx = x + sign * 3 * S * math.cos(ang)
            hy = mid_y + 3 * S * math.sin(ang)
            parts.append(f'<path d="M{hx - 6} {hy + 6} L{hx} {hy - 7} L{hx + 6} {hy + 6}z" fill="#f29a2e"/>')
        parts += [f'<rect x="{x - 20}" y="{mid_y - 16}" width="40" height="32" rx="4" fill="#f7f1e8" stroke="#a07c4f" stroke-width="2"/>',
                  f'<circle cx="{x}" cy="{mid_y - 22}" r="10" fill="#8a5a2b"/>',
                  f'<text x="{x}" y="{mid_y + 38}" text-anchor="middle" font-size="12" fill="{INK}" font-family="sans-serif">Burg {lbl}</text>',
                  person(x + sign * 3.6 * S, mid_y + 50, "W", col)]
        for i, (dx, dy) in enumerate(((5.5, -4.5), (6.5, 4), (8, -1), (9.5, -5), (10, 3.5), (11.8, 0.5), (12.8, -3.8))):
            parts.append(person(x + sign * dx * S, mid_y + dy * S, lbl, col))
    parts += [f'<line x1="{HX + HW / 2}" y1="{HY}" x2="{HX + HW / 2}" y2="{HY + HH}" stroke="#8a7f72" stroke-width="2" stroke-dasharray="8 6"/>',
              f'<circle cx="{HX + HW / 2 + 20}" cy="{mid_y - 60}" r="8" fill="#ffe04d" stroke="#b39500" stroke-width="2"/>',
              f'<text x="{HX + HW / 2 + 34}" y="{mid_y - 56}" font-size="12" fill="{INK}" font-family="sans-serif">Softball</text>',
              f'<circle cx="{HX + HW / 2 - 20}" cy="{mid_y + 70}" r="8" fill="#ffe04d" stroke="#b39500" stroke-width="2" stroke-dasharray="3 2"/>',
              f'<text x="{HX + HW / 2 - 34}" y="{mid_y + 74}" text-anchor="end" font-size="12" fill="{INK}" font-family="sans-serif">2. Softball ab Minute 10</text>']
    return (f'<svg class="plan-svg" viewBox="0 0 {HX * 2 + HW} {HY * 2 + HH}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="Hallenplan Burgball mit zwei Burgen">{"".join(parts)}</svg>')


AUFBAU = [
    ("1 Liegestütz", "1 Matte oben an der Wand, links."),
    ("2 Sit-ups", "2 Matten oben an der Wand, Mitte. Zwei Matten, damit A und B nicht warten."),
    ("3 Rückenheben", "1 Matte oben an der Wand, rechts."),
    ("4 Seitsprung", "An der rechten Grundlinie des Volleyballfelds, Mitte. Die Linie ist schon da."),
    ("5 Kniebeugen", "Unten rechts: eine Langbank längs zur Wand. A und B stehen mit dem Rücken davor."),
    ("6 Schulter-Tippen", "Unten Mitte, freie Fläche, Hallenboden. Kein Material."),
    ("7 Burpees", "Unten links, freie Fläche. Kein Material."),
    ("8 Pendellauf", "Links, quer über das Volleyballfeld: von Seitenlinie zu Seitenlinie (9 m). Du stehst daneben."),
]


def build_halle():
    st = {s["nr"]: s for s in STATIONEN}
    rows = "".join(
        f'<tr><td>{stpill(st[int(n[0])])}{n[2:]}</td><td>{t}</td></tr>' for n, t in AUFBAU)
    body = head_block(
        "Halle", "So sieht die Halle aus",
        "Zwei Aufbauten: erst der Zirkel für den Test, dann die zwei Burgen für das Spiel. Nur Matten, Hallenlinien, Kästen und Hütchen.",
        ["Aufbau Test: 3 Minuten", "Umbau Spiel: 3 Minuten", "Schüler helfen mit"],
        '<button class="btn btn-ghost" onclick="window.print()">Als PDF herunterladen</button>')
    body += (f'<h2 class="title sm" style="margin-top:8px">1. Zirkel für den Fitness-Check</h2>{hall_test_svg()}'
             '<div class="legend-row"><span><i style="background:#e8a23a"></i>Volleyballfeld (Hallenlinien)</span>'
             '<span><i style="background:#dfe6ee;border:1px solid #7d8a9a"></i>Turnmatte</span>'
             f'<span><i style="background:{SPORT}"></i>L = du mit Stoppuhr</span></div>'
             f'<div class="panel" style="margin-top:18px"><h3>Was liegt wo</h3><table>{rows}</table>'
             '<p>Die Stationskarten legst du jeweils daneben auf den Boden. Station 8 ist bei dir, die anderen sieben laufen ohne dich.</p></div>'
             f'<h2 class="title sm">2. Burgball nach dem Test</h2>{hall_spiel_svg()}'
             '<div class="legend-row"><span><i style="background:#f7f1e8;border:1px solid #a07c4f"></i>Kasten (Burg) mit Medizinball</span>'
             '<span><i style="background:#f29a2e"></i>Hütchen-Halbkreis 3 m: Tabuzone</span><span>W = Wächter</span></div>'
             '<div class="aside-grid"><div class="panel"><h3>Umbau in 3 Minuten</h3><ul class="plain">'
             '<li>Matten an die Wand schieben, sie stören nicht.</li>'
             '<li>Zwei Kasten-Oberteile an die Stirnseiten, Medizinball oben drauf.</li>'
             '<li>Je 5 Hütchen im Halbkreis (3 Schritte Abstand) um jede Burg.</li>'
             '<li>8 Leibchen an Team B, Softball in die Mitte, zweiter Softball bei dir.</li></ul></div>'
             '<div class="panel warn"><h3>Achtung</h3><ul class="plain">'
             '<li>Pendellauf nicht bis zur Wand: Die Seitenlinien liegen etwa 3 m davor.</li>'
             '<li>Burgball nur mit Softball werfen, nie mit dem Medizinball.</li>'
             '<li>Wächter steht vor der Tabuzone, nicht drin.</li></ul></div></div>')
    return page("halle.html", "Fitness-Check Klasse 8: Halle",
                "Hallenplan für den Fitness-Check und das Abschlussspiel Burgball.", body)


# ---------------------------------------------------------------- Reiter "Stationen"

KARTEN_CSS = """
.cardpage{width:min(210mm,100%);margin:18px auto;background:#fff;border:1px solid var(--line);border-radius:var(--r-card);padding:6mm;display:grid;gap:6mm}
.cut{border:0;border-top:1px dashed #b9c2cf;margin:0}
.scard{border:2px solid var(--c);border-radius:18px;overflow:hidden;display:flex;flex-direction:column;background:#fff;box-shadow:0 1px 0 rgba(0,0,0,.02)}
.kopf{display:flex;align-items:center;gap:12px;background:var(--c);color:#fff;padding:3.2mm 5mm}
.snum{width:44px;height:44px;background:#fff;color:var(--c);border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800;flex:0 0 auto}
.ktitel{flex:1 1 auto;min-width:0}
.ktitel .faeh{display:block;font-size:11.5px;font-weight:700;letter-spacing:.9px;text-transform:uppercase;opacity:.88}
.ktitel h2{margin:0;font-size:26px;line-height:1.1;color:#fff}
.kzeit{flex:0 0 auto;display:flex;flex-direction:column;align-items:center;justify-content:center;min-width:64px;padding:4px 10px;border-radius:14px;background:rgba(255,255,255,.18);border:1.5px solid rgba(255,255,255,.55);line-height:1}
.kzeit b{font-size:24px}
.kzeit span{font-size:10.5px;font-weight:700;letter-spacing:.5px;text-transform:uppercase;margin-top:2px}
.eins{display:flex;align-items:center;gap:10px;margin:3.5mm 5mm 0;padding:7px 12px;border-radius:12px;background:var(--t);border:2px solid var(--c);font-size:16px;line-height:1.3;font-weight:600;color:var(--ink)}
.eins b{flex:0 0 auto;background:var(--c);color:#fff;border-radius:999px;padding:3px 11px;font-size:13.5px;font-weight:800;white-space:nowrap}
.kmitte{display:grid;grid-template-columns:1.25fr 1fr;gap:5mm;padding:4mm 5mm 0}
@media (max-width:700px){.kmitte{grid-template-columns:1fr}}
.fotos{display:flex;gap:3mm;margin:0}
.fotos figure{flex:1 1 0;margin:0;position:relative;background:#fde7cd;border-radius:12px;overflow:hidden;aspect-ratio:16/9.2;display:flex;align-items:center;justify-content:center}
.fotos.zwei figure{aspect-ratio:auto}
.fotos img{width:100%;height:100%;object-fit:contain;display:block}
.fotos figcaption{position:absolute;left:8px;top:8px;background:#fff;color:var(--c);font-size:10.5px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;padding:2px 8px;border-radius:999px;border:1.5px solid var(--c)}
.how h3,.sbox h3,.treppe h3{margin:0 0 6px;font-size:11.5px;letter-spacing:.7px;text-transform:uppercase;color:var(--c)}
.schritte{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:7px;counter-reset:s}
.schritte li{counter-increment:s;display:grid;grid-template-columns:26px 1fr;gap:9px;align-items:start;font-size:15px;line-height:1.38}
.schritte li::before{content:counter(s);width:26px;height:26px;border-radius:50%;background:var(--t);color:var(--c);border:1.5px solid var(--c);font-weight:800;font-size:13px;display:flex;align-items:center;justify-content:center}
.kunten{display:grid;grid-template-columns:1fr 1fr 1.05fr;gap:3.5mm;padding:4mm 5mm 3mm}
@media (max-width:700px){.kunten{grid-template-columns:1fr}}
.sbox{border-radius:12px;background:var(--t);padding:8px 11px;border-left:5px solid var(--c)}
.sbox p{margin:0;font-size:13.5px;line-height:1.4;color:var(--ink)}
.sbox.warn{background:#fdf1e7;border-left-color:#c2551f}
.sbox.warn h3{color:#c2551f}
.treppe{border:1.5px solid var(--line);border-radius:12px;padding:8px 10px 6px}
.stufen{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;align-items:end}
.stufe{display:flex;flex-direction:column;justify-content:flex-end}
.stufe i{display:flex;align-items:center;justify-content:center;border-radius:6px 6px 2px 2px;background:var(--t);border:1.5px solid var(--c);color:var(--c);font-style:normal;font-weight:800;font-size:13px}
.stufe.top i{background:var(--c);color:#fff}
.stufe small{display:block;text-align:center;font-size:10.5px;line-height:1.15;color:var(--ink-soft);margin-top:3px;min-height:24px}
.sfoot{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--ink-soft);border-top:1px dotted var(--line);padding:2mm 5mm 2.5mm}
.sfoot b{color:var(--c)}
@media print{
  @page{size:A4 portrait;margin:9mm}
  .page-head,.nav,footer.foot{display:none!important}
  body,main,main .wrap{margin:0!important;padding:0!important;width:100%!important;min-height:0!important;background:#fff!important}
  .cardpage{width:auto;height:auto;margin:0;border:none;border-radius:0;padding:0;display:flex;flex-direction:column;gap:5mm;break-inside:avoid;page-break-inside:avoid}
  .cardpage + .cardpage{page-break-before:always;break-before:page}
  .scard{break-inside:avoid;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .kopf{padding:3mm 4mm}
  .snum{width:36px;height:36px;font-size:20px}
  .ktitel h2{font-size:24px}
  .kzeit b{font-size:20px}
  .eins{margin:3mm 4mm 0;font-size:14px;padding:5px 10px}
  .fotos figure{aspect-ratio:16/7.4}
  .fotos.zwei{height:44mm}
  .fotos.zwei figure{aspect-ratio:auto!important;height:100%}
  .kmitte{grid-template-columns:1.12fr 1fr!important}
  .kunten{grid-template-columns:1.3fr 1fr 1fr}
  .sfoot{display:none}
  .scard{padding-bottom:1mm}
  .stufe small{min-height:0}
  .cardpage{gap:4mm!important}
  .kopf{padding:2.2mm 4mm}
  .snum{width:34px;height:34px}
  .kunten{padding:2.5mm 4mm 1.5mm}
  .schritte li{font-size:13.5px;line-height:1.3}
  .sbox p{font-size:12px;line-height:1.3}
  .eins b{font-size:12px}
  .kmitte{padding:3mm 4mm 0;gap:5mm;grid-template-columns:1.35fr 1fr}
  .schritte li{font-size:14px;line-height:1.36;grid-template-columns:24px 1fr;gap:8px}
  .schritte li::before{width:24px;height:24px;font-size:12px}
  .schritte{gap:7px}
  .kunten{padding:3mm 4mm 2mm;gap:3mm}
  .sbox{padding:6px 9px}
  .sbox p{font-size:12.5px;line-height:1.36}
  .stufe small{font-size:9.5px;min-height:20px}
  .sfoot{font-size:10.5px;padding:1.5mm 4mm 2mm}
}
"""


def treppe(s):
    """Punkte-Treppe: was man fuer 1 bis 4 Punkte schaffen muss (aufsteigend)."""
    texte = list(reversed(baender(s)))  # 1 P, 2 P, 3 P, 4 P
    hoehen = (18, 28, 38, 48)  # Pixel, damit die Treppe sichtbar ansteigt
    teile = []
    for i, (txt, h) in enumerate(zip(texte, hoehen)):
        cls = "stufe top" if i == 3 else "stufe"
        teile.append(f'<div class="{cls}"><i style="height:{h}px">{i + 1} P</i><small>{txt}</small></div>')
    return f'<div class="treppe"><h3>Deine Punkte</h3><div class="stufen">{"".join(teile)}</div></div>'


def karte(s):
    fotos = s.get("fotos", [s["bild"]])
    caps = s.get("cap", ("", ""))
    figs = []
    for i, f in enumerate(fotos):
        cap = f'<figcaption>{caps[i]}</figcaption>' if len(fotos) > 1 else ""
        fmt_ = s.get("foto_format")
        stil = f' style="flex:{fmt_[i]} 1 0;aspect-ratio:{fmt_[i]}"' if fmt_ else ""
        figs.append(f'<figure{stil}><img src="bilder/{f}.jpg" alt="{s["titel"]}: {caps[i] if len(fotos) > 1 else "Ausführung"}" loading="lazy">{cap}</figure>')
    zwei = " zwei" if len(fotos) > 1 else ""
    schritte = "".join(f"<li><span>{x}</span></li>" for x in s["schritte"])
    if s.get("lehrer"):
        uhr = ('<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="12" cy="13.5" r="8" fill="none" stroke="#fff" stroke-width="2.4"/>'
               '<path d="M12 13.5V9.5M9.5 2.8h5M18.6 6.2l1.4-1.4" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/></svg>')
        zeit = f'<div class="kzeit"><b>{uhr}</b><span>Lehrer</span></div>'
    else:
        zeit = '<div class="kzeit"><b>30</b><span>Sek.</span></div>'
    return f"""
  <section class="scard" style="--c:{s['farbe']};--t:{s['tint']}">
    <header class="kopf"><div class="snum">{s['nr']}</div>
      <div class="ktitel"><span class="faeh">{s['faehigkeit']}</span><h2>{s['titel']}</h2></div>{zeit}</header>
    <p class="eins"><b>{s['eins'][0]} =</b><span>{s['eins'][1]}</span></p>
    <div class="kmitte">
      <div class="fotos{zwei}">{''.join(figs)}</div>
      <div class="how"><h3>So geht es</h3><ol class="schritte">{schritte}</ol></div>
    </div>
    <div class="kunten">
      <div class="sbox"><h3>{'So wird gemessen' if s.get('lehrer') else 'So zählt dein Partner'}</h3><p>{s['zaehlen']}</p></div>
      <div class="sbox warn"><h3>Achtung</h3><p>{s['achtung']}</p></div>
      {treppe(s)}
    </div>
    <footer class="sfoot"><span><b>Material:</b> {s['material']} &nbsp;·&nbsp; <b>Gemessen:</b> {s['messung']}</span><span>Fitness-Check Klasse 8</span></footer>
  </section>"""


def build_karten():
    pages = [f'<div class="cardpage">{karte(STATIONEN[i])}<hr class="cut">{karte(STATIONEN[i + 1])}</div>'
             for i in range(0, len(STATIONEN), 2)]
    body = head_block(
        "Stationen", "Die acht Stationen",
        "Zum Zeigen am iPad oder zum Drucken: 4 Seiten, 2 Karten pro Seite, halbieren und neben die Station legen.",
        ["7 Stationen à 30 s", "Station 8 beim Lehrer", "Partner zählt"],
        '<button class="btn btn-primary" onclick="window.print()">Karten drucken</button>'
        '<a class="btn btn-ghost" href="laufzettel.html">Laufzettel drucken</a>')
    body += "\n".join(pages)
    return page("stationskarten.html", "Fitness-Check Klasse 8: Stationen",
                "Acht Stationskarten mit Ausführung und Zählregel.", body, KARTEN_CSS)


# ---------------------------------------------------------------- Laufzettel (nur Druck)

LAUF_CSS = """
.sheet{width:min(210mm,100%);margin:18px auto;background:#fff;border:1px solid var(--line);padding:8mm 10mm;display:grid;gap:8mm}
.lz{display:flex;flex-direction:column;gap:3mm}
.cut{border:0;border-top:1px dashed #b9c2cf;margin:0}
.lz-head{display:flex;justify-content:space-between;align-items:flex-end;gap:10px;border-bottom:2.5px solid var(--accent);padding-bottom:6px}
.kicker{font-size:11px;font-weight:800;letter-spacing:.8px;text-transform:uppercase;color:var(--accent)}
.lz-head h2{font-size:22px;margin:0}
.duo{font-size:12px;color:var(--ink-soft)}
.names{display:grid;grid-template-columns:1fr 1fr;gap:6mm;font-size:13px}
.names div{border-bottom:1.5px solid var(--ink);padding-top:12px}
.names b{font-size:15px;color:var(--accent)}
table.lzt{width:100%;border-collapse:collapse}
table.lzt th{font-size:10.5px;text-transform:uppercase;letter-spacing:.5px;color:var(--ink-soft);padding:3px 6px;border-bottom:1.5px solid var(--ink);text-align:center}
table.lzt th.l{text-align:left}
table.lzt td{border-bottom:1px solid var(--line);padding:3px 6px;height:12.5mm}
table.lzt td.n{width:11mm;text-align:center}
table.lzt td.st b{display:block;font-size:14px}
table.lzt td.st span{font-size:11px;color:var(--ink-soft)}
table.lzt td.box{width:34mm;border-left:1px dashed var(--line);text-align:right;font-size:11px;color:var(--ink-soft);vertical-align:bottom}
table.lzt td.lehrer{background:#f4f1ee;text-align:center;vertical-align:middle}
.lzfoot{font-size:11.5px;color:var(--ink-soft)}
@media print{
  @page{size:A4 portrait;margin:10mm}
  .page-head,.nav,footer.foot{display:none!important}
  body,main,main .wrap{margin:0!important;padding:0!important;width:100%!important;min-height:0!important}
  .sheet{width:auto;height:auto;margin:0;padding:0;border:none;display:flex;flex-direction:column;gap:6mm;break-inside:avoid;page-break-inside:avoid}
  .sheet + .sheet{page-break-before:always;break-before:page}
  .lz{height:auto;break-inside:avoid}
  table.lzt td{height:8mm;padding:1px 6px}
  table.lzt td.st b{font-size:13px;line-height:1.15}
  table.lzt td.st span{line-height:1.1}
  .lz-head h2{font-size:19px}
  .lzfoot{font-size:10.5px}
  .names div{padding-top:8px}
  .sheet{gap:4mm!important}
  .lz{gap:2.2mm}
}
"""


def laufzettel():
    rows = []
    for s in STATIONEN:
        cells = ('<td class="box lehrer" colspan="2">Zeit trägt der Lehrer ein</td>' if s.get("lehrer")
                 else f'<td class="box">{s["einheit"]}</td><td class="box">{s["einheit"]}</td>')
        rows.append(f'<tr><td class="n">{stpill(s)}</td><td class="st"><b>{s["titel"]}</b><span>{s["eins"][0]} = {s["eins"][1]}</span></td>{cells}</tr>')
    return f"""
  <section class="lz">
    <div class="lz-head"><div><div class="kicker">Sport · Klasse 8 · Fitness-Check</div><h2>Laufzettel</h2></div>
      <div class="duo">Duo-Nr. ____ &nbsp; Start an Station ____</div></div>
    <div class="names"><div><b>A</b> &nbsp;Name:</div><div><b>B</b> &nbsp;Name:</div></div>
    <table class="lzt"><thead><tr><th></th><th class="l">Station</th><th>Wert A</th><th>Wert B</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table>
    <div class="lzfoot">Wer übt, zählt nicht. Der Partner zählt laut und schreibt den Wert sofort auf. Bei Streit: Hand heben, der Lehrer entscheidet.</div>
  </section>"""


def build_laufzettel():
    sheets = [f'<div class="sheet">{laufzettel()}<hr class="cut">{laufzettel()}</div>' for _ in range(5)]
    body = head_block(
        "Laufzettel", "Laufzettel für die Duos",
        "5 Seiten mit je 2 Laufzetteln: genug für 8 Duos und zwei Ersatz. Halbieren und mit Stift ausgeben.",
        ["1 pro Duo", "A4, 2 pro Seite"],
        '<button class="btn btn-primary" onclick="window.print()">Laufzettel drucken</button>')
    body += "\n".join(sheets)
    return page("laufzettel.html", "Fitness-Check Klasse 8: Laufzettel", "Laufzettel pro Duo zum Drucken.",
                body, LAUF_CSS)


# ---------------------------------------------------------------- Reiter "Bewertung"

BEW_CSS = """
.fc-tools{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:24px 0 10px}
.fc-tools .info{font-size:.92rem;color:var(--ink-soft);flex:1 1 300px}
.fc-scroll{overflow-x:auto;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-card)}
table.fb{width:100%;border-collapse:collapse;font-size:14px;min-width:1150px}
table.fb th{padding:8px 4px;font-size:11px;text-transform:uppercase;letter-spacing:.4px;color:#fff;text-align:center}
table.fb th.name{text-align:left;padding-left:12px;background:var(--ink)}
table.fb th small{display:block;font-weight:500;text-transform:none;letter-spacing:0;opacity:.9}
table.fb th.dark{background:var(--ink)}
table.fb td{border-top:1px solid var(--line);padding:4px 3px;text-align:center}
table.fb td.nr{width:28px;color:var(--ink-soft);font-size:12px}
table.fb input{width:100%;min-width:48px;height:40px;font:inherit;font-size:16px;text-align:center;border:1.5px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink)}
table.fb input:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
table.fb input.name{text-align:left;padding-left:10px;min-width:130px}
table.fb input[aria-invalid="true"]{border-color:#c0392b;background:#fdecea}
table.fb td.p{width:30px;font-weight:700;color:var(--ink-soft);border-right:1px solid var(--line)}
table.fb td.sum{font-weight:800;font-size:17px;width:60px}
table.fb td.note{font-weight:800;font-size:22px;width:60px;color:var(--accent)}
.fc-legend{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-top:20px}
.fc-legend .st{background:var(--surface);border:1px solid var(--line);border-top:5px solid var(--c);border-radius:14px;padding:10px 12px;font-size:13px}
.fc-legend .st b{display:block;font-size:14px;margin-bottom:4px}
.fc-legend table{border-collapse:collapse;width:100%}
.fc-legend td{padding:2px 0}
.fc-legend td:last-child{text-align:right;font-weight:700}
.fc-legend .key{border-top-color:var(--ink)}
.fc-rules{font-size:.9rem;color:var(--ink-soft);margin-top:12px}
.print-only{display:none}
@media print{
  @page{size:A4 landscape;margin:8mm}
  .page-head,.steps-3,.fc-tools,.nav,footer.foot{display:none!important}
  .print-only{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2.5px solid var(--accent);padding-bottom:4px;margin-bottom:6px}
  .print-only h1{font-size:18pt;margin:0}
  .print-only span{font-size:10pt;color:var(--ink-soft)}
  main .wrap{width:100%}
  .fc-scroll{border:none;border-radius:0;overflow:visible}
  table.fb{min-width:0;font-size:9pt}
  table.fb th{padding:3px 1px;font-size:7pt}
  table.fb td{padding:0 1px;height:7.4mm;border:1px solid #cfc8c0}
  table.fb td.p{width:6mm}
  table.fb input{border:none;height:auto;min-width:0;font-size:10pt;background:transparent}
  table.fb input.name{min-width:0}
  table.fb td.note{font-size:14pt}
  .fc-legend{grid-template-columns:repeat(9,1fr);gap:3px;margin-top:4px}
  .fc-legend .st{padding:3px 4px;font-size:7pt;border-radius:6px;border-top-width:3px}
  .fc-legend .st b{font-size:7.5pt;margin-bottom:2px}
  .fc-rules{font-size:7.5pt;margin-top:3px}
}
"""


def build_bewertung():
    head_cells = "".join(
        f'<th colspan="2" style="background:{s["farbe"]}">{s["nr"]} {s["kurz"]}<small>{s["einheit"]}</small></th>'
        for s in STATIONEN)
    legend = "".join(
        f'<div class="st" style="--c:{s["farbe"]}"><b>{s["nr"]} {s["titel"]}</b><table>'
        + "".join(f"<tr><td>{b}</td><td>{p} P</td></tr>" for b, p in zip(baender(s), (4, 3, 2, 1)))
        + "</table></div>" for s in STATIONEN)
    key_html = ('<div class="st key"><b>Notenschlüssel (32 P)</b><table>'
                + "".join(f"<tr><td>Note {n}</td><td>{r}</td></tr>" for n, r, _ in SCHLUESSEL) + "</table></div>")
    js_st = json.dumps([dict(nr=s["nr"], richtung=s["richtung"], grenzen=s["grenzen"], einheit=s["einheit"])
                        for s in STATIONEN])
    js_key = json.dumps([[n, ab] for n, _, ab in SCHLUESSEL])
    body = head_block(
        "Bewertung", "Bewertungsbogen",
        "Messwerte eintippen, Punkte und Note rechnet die Seite. Oder leer auf eine Seite A4 quer drucken und von Hand ausfüllen.",
        ["16 Schüler, erweiterbar bis 20", "8 Stationen × 4 Punkte", "Notenschlüssel der Schule"])
    body += ('<div class="steps-3">'
             '<div class="panel"><b class="big">1</b><h3>Messwert eintragen</h3><p>Wiederholungen, Sprünge oder Sekunden vom Laufzettel. Komma oder Punkt gehen beide.</p></div>'
             '<div class="panel"><b class="big">2</b><h3>Punkte kommen von selbst</h3><p>Jede Station gibt 1 bis 4 Punkte nach den Richtwerten unten. "x" heißt verweigert, das gibt 0 Punkte.</p></div>'
             '<div class="panel"><b class="big">3</b><h3>Note steht rechts</h3><p>Erst wenn alle 8 Werte da sind. Fehlt ein Wert, bleibt die Note leer: Nachtermin.</p></div>'
             '</div>'
             '<div class="fc-tools no-print"><button type="button" class="btn btn-ghost" id="mehr">+ Schüler</button>'
             '<button type="button" class="btn btn-ghost" id="leeren">Bogen leeren</button>'
             '<button type="button" class="btn btn-primary" onclick="window.print()">Drucken</button>'
             '<span class="info">Alles bleibt nur auf diesem Gerät gespeichert, nichts geht ins Internet.</span></div>'
             '<div class="print-only"><h1>Bewertungsbogen Fitness-Check · Sport Klasse 8</h1><span>Datum: ______________ &nbsp; 32 Punkte gesamt</span></div>'
             f'<div class="fc-scroll"><table class="fb" id="bogen"><thead><tr><th class="name" colspan="2">Name</th>{head_cells}'
             '<th class="dark">Summe</th><th class="dark">Note</th></tr></thead><tbody></tbody></table></div>'
             f'<div class="fc-legend">{legend}{key_html}</div>'
             '<p class="fc-rules">Unter der untersten Grenze gibt es 1 Punkt, wenn der Versuch durchgezogen wurde. 0 Punkte nur bei Verweigerung oder Abbruch ("x"). '
             'Eigene Richtwerte für 14-jährige Jungen (8. Klasse), keine amtliche Tabelle.</p>')
    body += f"""
<script>
(function () {{
  "use strict";
  var STATIONEN = {js_st};
  var SCHLUESSEL = {js_key}; /* [Note, ab Punkten], Notenschluessel MSUSH */
  var KEY = "fitness-check-8-bogen";
  var START = 16, MAX = 20;
  var tbody = document.querySelector("#bogen tbody");

  function punkte(st, roh) {{
    var t = String(roh || "").trim().toLowerCase();
    if (t === "") return null;
    if (t === "x") return 0;
    var v = Number(t.replace(",", "."));
    if (!isFinite(v) || v < 0) return NaN;
    var g = st.grenzen;
    if (st.richtung === "hoch") return v >= g[0] ? 4 : v >= g[1] ? 3 : v >= g[2] ? 2 : 1;
    if (v === 0) return NaN; /* 0 Sekunden ist ein Tippfehler */
    return v <= g[0] ? 4 : v <= g[1] ? 3 : v <= g[2] ? 2 : 1;
  }}
  function note(sum) {{
    for (var i = 0; i < SCHLUESSEL.length; i++) if (sum >= SCHLUESSEL[i][1]) return SCHLUESSEL[i][0];
    return 6;
  }}
  function zeile(r) {{
    var tr = document.createElement("tr");
    tr.setAttribute("data-r", r);
    var h = '<td class="nr">' + (r + 1) + '</td><td><input class="name" data-k="name" autocomplete="off" aria-label="Name Schüler ' + (r + 1) + '"></td>';
    STATIONEN.forEach(function (st, i) {{
      h += '<td><input data-k="s' + i + '" inputmode="decimal" autocomplete="off" aria-label="Station ' + st.nr + ', Schüler ' + (r + 1) + ', ' + st.einheit + '"></td><td class="p" data-p="' + i + '"></td>';
    }});
    tr.innerHTML = h + '<td class="sum"></td><td class="note"></td>';
    tbody.appendChild(tr);
    return tr;
  }}
  function rechne(tr) {{
    var sum = 0, komplett = true, fehler = false, leer = true;
    STATIONEN.forEach(function (st, i) {{
      var inp = tr.querySelector('[data-k="s' + i + '"]');
      var cell = tr.querySelector('[data-p="' + i + '"]');
      if (inp.value.trim() !== "") leer = false;
      var p = punkte(st, inp.value);
      if (p !== p) {{ inp.setAttribute("aria-invalid", "true"); cell.textContent = "?"; fehler = true; return; }}
      inp.removeAttribute("aria-invalid");
      if (p === null) {{ cell.textContent = ""; komplett = false; return; }}
      cell.textContent = p; sum += p;
    }});
    tr.querySelector(".sum").textContent = leer ? "" : (fehler ? "?" : String(sum));
    tr.querySelector(".note").textContent = komplett && !fehler ? String(note(sum)) : "";
  }}
  function speichern() {{
    var s = {{ rows: tbody.children.length, data: {{}} }};
    Array.prototype.forEach.call(tbody.children, function (tr) {{
      var row = {{}}, any = false;
      tr.querySelectorAll("input").forEach(function (inp) {{
        if (inp.value !== "") {{ row[inp.getAttribute("data-k")] = inp.value; any = true; }}
      }});
      if (any) s.data[tr.getAttribute("data-r")] = row;
    }});
    try {{ localStorage.setItem(KEY, JSON.stringify(s)); }} catch (e) {{ /* privater Modus: ohne Speichern weiter */ }}
  }}
  function laden() {{
    var s = null;
    try {{ s = JSON.parse(localStorage.getItem(KEY) || "null"); }} catch (e) {{ s = null; }}
    var n = s && s.rows ? Math.min(MAX, Math.max(START, s.rows)) : START;
    tbody.innerHTML = "";
    for (var r = 0; r < n; r++) {{
      var tr = zeile(r), d = s && s.data && s.data[r];
      if (d) tr.querySelectorAll("input").forEach(function (inp) {{
        var v = d[inp.getAttribute("data-k")];
        if (typeof v === "string") inp.value = v;
      }});
      rechne(tr);
    }}
    document.getElementById("mehr").disabled = n >= MAX;
  }}
  tbody.addEventListener("input", function (e) {{ rechne(e.target.closest("tr")); speichern(); }});
  document.getElementById("mehr").addEventListener("click", function () {{
    if (tbody.children.length >= MAX) return;
    rechne(zeile(tbody.children.length));
    speichern();
    this.disabled = tbody.children.length >= MAX;
  }});
  document.getElementById("leeren").addEventListener("click", function () {{
    if (!window.confirm("Alle Namen und Werte auf diesem Gerät löschen?")) return;
    try {{ localStorage.removeItem(KEY); }} catch (e) {{}}
    laden();
  }});
  /* Namen per Link: bewertung.html#namen=Name1;Name2 ... Der Teil nach # geht nie an den Server.
     Die Namen ersetzen die vorhandenen Namen der Reihe nach, Messwerte bleiben. Danach verschwindet die Liste aus der Adresszeile. */
  function namenAusLink() {{
    var m = location.hash.match(/^#namen=(.*)$/);
    if (!m) return;
    var liste;
    try {{ liste = decodeURIComponent(m[1]).split(";"); }} catch (e) {{ liste = []; }}
    liste = liste.map(function (n) {{ return n.trim(); }}).filter(Boolean).slice(0, MAX);
    while (tbody.children.length < liste.length) rechne(zeile(tbody.children.length));
    liste.forEach(function (n, i) {{
      var inp = tbody.children[i].querySelector('[data-k="name"]');
      inp.value = n; /* Link ersetzt vorhandene Namen (z.B. Klarnamen durch Kuerzel), Messwerte bleiben */
    }});
    document.getElementById("mehr").disabled = tbody.children.length >= MAX;
    speichern();
    try {{ history.replaceState(null, "", location.pathname + location.search); }} catch (e) {{}}
  }}
  laden();
  namenAusLink();
}})();
</script>"""
    return page("bewertung.html", "Fitness-Check Klasse 8: Bewertung",
                "Bewertungsbogen mit Punkten und Note, am iPad ausfüllbar oder zum Drucken.", body, BEW_CSS)


# ---------------------------------------------------------------- Start

def main():
    assert len(STATIONEN) * 4 == MAX_PUNKTE
    files = {
        "fitness.css": FITNESS_CSS,
        "index.html": build_index(),
        "halle.html": build_halle(),
        "stationskarten.html": build_karten(),
        "laufzettel.html": build_laufzettel(),
        "bewertung.html": build_bewertung(),
    }
    for name, text in files.items():
        (ROOT / name).write_text(text, encoding="utf-8")
        print("geschrieben:", ROOT / name)


if __name__ == "__main__":
    main()
