"""Recorre GEARLAB móvil en el emulador (uiautomator), guarda capturas y las imprime en base64."""
import base64, io, re, subprocess, sys, time
import xml.etree.ElementTree as ET
from PIL import Image

OUT = sys.argv[1]


def adb(*a, **kw):
    return subprocess.run(["adb", *a], capture_output=True, **kw)


def captura(nombre):
    datos = adb("exec-out", "screencap", "-p").stdout
    open(f"{OUT}/{nombre}.png", "wb").write(datos)
    im = Image.open(io.BytesIO(datos)).convert("RGB")
    im.thumbnail((360, 800))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=70)
    print(f"CAPTURA {nombre} {base64.b64encode(buf.getvalue()).decode()}")


def tocar(texto):
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    xml = adb("shell", "cat", "/sdcard/ui.xml", text=True).stdout
    try:
        nodos = ET.fromstring(xml[xml.find("<"):]).iter("node")
    except ET.ParseError:
        return False
    for n in nodos:
        t = (n.get("text") or "") + " " + (n.get("content-desc") or "")
        if texto.lower() in t.lower():
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
            adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
            return True
    return False


faltan = []
captura("01_inicio")
for k, (boton, nombre) in enumerate([("Resultados", "resultados"), ("Gráficas", "graficas"),
                                     ("Comparar", "comparar"), ("Hoja", "hoja"), ("Inicio", "inicio2")], start=2):
    if not tocar(boton):
        faltan.append(boton)
    time.sleep(3)
    captura(f"{k:02d}_{nombre}")
if tocar("Editar datos"):
    time.sleep(3)
    captura("07_editor")
else:
    faltan.append("Editar datos")
print("No encontrados:", faltan or "ninguno")
sys.exit(1 if faltan else 0)
