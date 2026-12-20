"""Genera los iconos de la app móvil (Android e iOS) a partir de assets/icono.png.

Ejecutar antes de `briefcase create`:  python assets/build_icon.py && python assets/build_icon_movil.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent
DESTINO = RAIZ / "movil"
DESTINO.mkdir(exist_ok=True)
base = Image.open(RAIZ / "icono.png").convert("RGBA")


def guardar(img, lado, nombre):
    img.resize((lado, lado), Image.LANCZOS).save(DESTINO / nombre, format="PNG", optimize=True)


# Android: icono cuadrado, redondo y adaptativo (primer plano con margen de seguridad).
redondo = base.copy()
mascara = Image.new("L", base.size, 0)
ImageDraw.Draw(mascara).ellipse((0, 0, *base.size), fill=255)
redondo.putalpha(mascara)
adaptativo = Image.new("RGBA", (int(base.width * 1.5),) * 2, (0, 0, 0, 0))
adaptativo.paste(base, ((adaptativo.width - base.width) // 2,) * 2, base)
for lado in (48, 72, 96, 144, 192):
    guardar(base, lado, f"icono-square-{lado}.png")
    guardar(redondo, lado, f"icono-round-{lado}.png")
for lado in (108, 162, 216, 324, 432):
    guardar(adaptativo, lado, f"icono-adaptive-{lado}.png")
for lado in (320, 480, 640, 960, 1280):
    guardar(base, lado, f"icono-square-{lado}.png")

# iOS: todos los tamaños del catálogo de iconos (sin transparencia).
opaco = Image.new("RGB", base.size, (16, 29, 50))
opaco.paste(base, (0, 0), base)
for lado in (20, 29, 40, 58, 60, 76, 80, 87, 120, 152, 167, 180, 640, 1024):
    guardar(opaco, lado, f"icono-{lado}.png")
print(f"Iconos móviles en {DESTINO}")
