"""Schneidet ein 2x2-Rasterbild (Gamma) an den weissen Trennlinien in vier Einzelbilder.

Aufruf: python3 quellen/zuschneiden.py RASTER.jpg oben_links oben_rechts unten_links unten_rechts
Schreibt bilder/<name>.jpg (max. 1100 px breit). Braucht Pillow.
"""
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def weisse_luecke(img, achse):
    """Mitte des breitesten fast weissen Streifens im mittleren Drittel."""
    w, h = img.size
    grau = img.convert("L")
    n = w if achse == "x" else h
    hell = []
    for i in range(n // 3, 2 * n // 3):
        box = (i, 0, i + 1, h) if achse == "x" else (0, i, w, i + 1)
        streifen = grau.crop(box).resize((1, 64) if achse == "x" else (64, 1))
        werte = list(streifen.tobytes())
        hell.append((i, sum(v > 240 for v in werte) / len(werte) > 0.9))
    beste, lauf, start = (0, 0), 0, 0
    for i, ok in hell:
        if ok:
            if lauf == 0:
                start = i
            lauf += 1
            if lauf > beste[1]:
                beste = (start, lauf)
        else:
            lauf = 0
    if beste[1] == 0:
        return n // 2, n // 2
    return beste[0], beste[0] + beste[1]


def main():
    raster, namen = Path(sys.argv[1]), sys.argv[2:6]
    img = Image.open(raster).convert("RGB")
    w, h = img.size
    x1, x2 = weisse_luecke(img, "x")
    y1, y2 = weisse_luecke(img, "y")
    rand = 6
    boxen = [(rand, rand, x1 - rand, y1 - rand), (x2 + rand, rand, w - rand, y1 - rand),
             (rand, y2 + rand, x1 - rand, h - rand), (x2 + rand, y2 + rand, w - rand, h - rand)]
    (ROOT / "bilder").mkdir(exist_ok=True)
    for name, box in zip(namen, boxen):
        if name == "-":
            continue
        teil = img.crop(box)
        teil.thumbnail((1100, 1100), Image.LANCZOS)
        teil.save(ROOT / "bilder" / f"{name}.jpg", quality=84, optimize=True)
        print(name, box, teil.size)


if __name__ == "__main__":
    main()
