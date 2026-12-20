"""Genera el icono GEARLAB en PPM (Tkinter) e ICO (Windows/PyInstaller)."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
SIZE = 256
image = Image.new("RGBA", (SIZE, SIZE), (13, 27, 48, 255))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((8, 8, 248, 248), radius=48, fill="#101d32", outline="#2b4965", width=5)

def gear(cx, cy, radius, color, teeth=12, hole=0.34):
    points = []
    for i in range(teeth * 4):
        angle = 2 * pi * i / (teeth * 4) - pi / 2
        r = radius if i % 4 in (0, 3) else radius * 0.78
        points.append((cx + cos(angle) * r, cy + sin(angle) * r))
    draw.polygon(points, fill=color)
    inner = radius * hole
    draw.ellipse((cx-inner, cy-inner, cx+inner, cy+inner), fill="#101d32")
    draw.ellipse((cx-inner*0.43, cy-inner*0.43, cx+inner*0.43, cy+inner*0.43), fill=color)

gear(94, 112, 69, "#22c5b5", 12, 0.34)
gear(174, 164, 48, "#e8f1fa", 10, 0.36)
image.convert("RGB").save(ROOT / "icono.ppm")
image.save(ROOT / "icono.png", format="PNG", optimize=True)
image.save(ROOT / "icono.ico", format="ICO", sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
