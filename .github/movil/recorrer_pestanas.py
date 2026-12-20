"""Toca cada pestaña de la app en el emulador (vía uiautomator) y guarda una captura."""
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

OUT = sys.argv[1]


def adb(*args, **kw):
    return subprocess.run(["adb", *args], capture_output=True, **kw)


def captura(nombre):
    with open(f"{OUT}/{nombre}.png", "wb") as f:
        f.write(adb("exec-out", "screencap", "-p").stdout)


def tocar(texto):
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    xml = adb("shell", "cat", "/sdcard/ui.xml", text=True).stdout
    try:
        raiz = ET.fromstring(xml[xml.find("<"):])
    except ET.ParseError:
        return False
    for nodo in raiz.iter("node"):
        if (nodo.get("text") or nodo.get("content-desc") or "").strip() == texto:
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", nodo.get("bounds")))
            adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
            return True
    return False


captura("01_caja")
for k, pestana in enumerate(["Resultados", "Gráficas", "Comparar", "Hoja", "Acerca de"], start=2):
    ok = tocar(pestana)
    time.sleep(6)
    captura(f"{k:02d}_{pestana.split()[0].lower()}")
    print(pestana, "tocada" if ok else "no encontrada")
