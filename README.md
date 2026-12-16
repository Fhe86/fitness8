# Fitness-Check Klasse 8

**Status:** live auf https://fhe86.github.io/fitness8/ (Repo Fhe86/fitness8), gebaut 16.12.2026

Abgeleitet vom Fitness-Check Klasse 6 (`../fitness-check-6`): eine Doppelstunde mit Note für "Fitness und Kraft". 16 Schüler (Jungs), 8 Duos, 8 Stationen à 4 Punkte = 32 Punkte, Notenschlüssel MSUSH. Alle Stationen sind in jeder Runde besetzt, Station 8 (Pendellauf) ist beim Lehrer.

| Station | Test | Punkte ab 4 / 3 / 2 (darunter 1) |
|---|---|---|
| 1 Liegestütz | Anzahl in 30 s | 20 / 15 / 10 |
| 2 Sit-ups | Anzahl in 30 s | 27 / 22 / 17 |
| 3 Rückenheben (Kinn über die Faust des Partners) | Anzahl in 30 s | 24 / 19 / 14 |
| 4 Seitsprung über die Linie (hin und zurück = 1) | Anzahl in 30 s | 36 / 30 / 24 |
| 5 Kniebeugen (Po tippt an Langbank) | Anzahl in 30 s | 28 / 24 / 20 |
| 6 Schulter-Tippen im Stütz (rechts + links = 1) | Anzahl in 30 s | 20 / 16 / 13 |
| 7 Burpees (Klatschen über dem Kopf zählt) | Anzahl in 30 s | 14 / 11 / 8 |
| 8 Pendellauf 4 × 9 m | s, Lehrer stoppt | 10,2 / 10,8 / 11,5 |

Eigene Richtwerte für 14-jährige Jungen, keine amtliche Tabelle. 0 Punkte nur bei Verweigerung ("x"). Notenschlüssel 32 P: 1 ab 29, 2 ab 26, 3 ab 19,5, 4 ab 13, 5 ab 5,5.

Jede Karte und jeder Laufzettel sagt in einer Zeile, was genau 1 Wiederholung ist. Zählregeln seit 16.12.2026 so gewählt, dass der Partner sie eindeutig sieht oder hört (Faust, Bank, Klatschen).

## Seiten (Reiter)

| Datei | Reiter |
|---|---|
| `index.html` | Stunde: Ablauf 90 min (Ketten-Fangen, Proberunde, Test 16 min, Burgball 8 gegen 8) |
| `halle.html` | Halle: Aufbauplan Zirkel und Burgball |
| `stationskarten.html` | Stationen: 8 Karten mit Bild, Schritten, Zählregel und Punkte-Treppe, 2 pro A4 (4 Seiten) |
| `timer.html` | Timer: Probe (10 s) und Test (A 30 / Tausch 15 / B 30 / Weiter 45 s), 8 Runden |
| `bewertung.html` | Bewertung: 16 Zeilen (bis 20), rechnet Punkte und Note, nur localStorage; leer auf 1 Seite A4 quer |
| `laufzettel.html` | Laufzettel pro Duo, 2 pro A4 (5 Seiten = 8 Duos + 2 Ersatz) |

## Bilder

`bilder/` enthält die Übungsbilder der Karten, erzeugt mit Gamma (Gratis-Credits, 16.12.2026). Rohbilder (2×2-Raster) in `quellen/gamma-roh/`, zerlegt mit `quellen/zuschneiden.py` (Pillow). Gamma-Credits sind danach fast leer (33 übrig), neue Bilder erst im nächsten Monat oder mit gpt-image nach Aufladen.

## Bauen

- `python3 quellen/build.py` erzeugt alle Seiten außer `timer.html` und `style.css`. Stationen und Richtwerte nur dort ändern.
- Icons wie bei Klasse 6: `/opt/homebrew/bin/python3.13 quellen/make_icons.py`.

## Nach dem Einsatz

- Richtwerte prüfen: Wie viele Schüler lagen in welcher Punktstufe? Grenzen in `build.py` anpassen.
- Timing prüfen: Reichen 45 s zum Eintragen und Weitergehen bei 8 Stationen?
