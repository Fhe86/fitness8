"""Erzeugt die PNG-Icons fuer den Homebildschirm (Fitness-Check: Stoppuhr in Sportfarbe)."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BG, INK, SPORT, WHITE = (255, 248, 238), (27, 36, 51), (224, 69, 58), (255, 255, 255)


def render(size):
    s = 8
    n = size * s
    u = n / 64  # gleiche Masse wie icon.svg (64er Raster)
    img = Image.new("RGB", (n, n), BG)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([26 * u, 3 * u, 38 * u, 10 * u], radius=2 * u, fill=INK)
    d.line([(47 * u, 13 * u), (52 * u, 18 * u)], fill=INK, width=int(4 * u))
    d.ellipse([8 * u, 12 * u, 56 * u, 60 * u], fill=SPORT)
    d.ellipse([14 * u, 18 * u, 50 * u, 54 * u], fill=WHITE)
    d.line([(32 * u, 36 * u), (32 * u, 23 * u)], fill=INK, width=int(4 * u))
    d.ellipse([28.5 * u, 32.5 * u, 35.5 * u, 39.5 * u], fill=INK)
    return img.resize((size, size), Image.LANCZOS)


for name, size in (("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)):
    render(size).save(ROOT / name, optimize=True)
