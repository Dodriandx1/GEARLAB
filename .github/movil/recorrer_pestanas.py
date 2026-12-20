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


def nodos():
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    xml = adb("shell", "cat", "/sdcard/ui.xml", text=True).stdout
    try:
        return list(ET.fromstring(xml[xml.find("<"):]).iter("node"))
    except ET.ParseError:
        return []


def buscar(texto):
    for nodo in nodos():
        if (nodo.get("text") or nodo.get("content-desc") or "").strip().lower() == texto.lower():
            return tuple(map(int, re.findall(r"\d+", nodo.get("bounds"))))
    return None


def tam_pantalla():
    m = re.search(r"(\d+)x(\d+)", adb("shell", "wm", "size", text=True).stdout)
    return (int(m.group(1)), int(m.group(2))) if m else (1080, 1920)


def borde_teclado():
    """Coordenada y superior del teclado en pantalla (None si no se puede leer)."""
    texto = adb("shell", "dumpsys", "window", "windows", text=True).stdout
    for bloque in texto.split("Window #"):
        if "InputMethod" in bloque.split("\n")[0]:
            m = re.search(r"(?:mFrame|frame)=\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bloque)
            if m and int(m.group(4)) > int(m.group(2)):
                return int(m.group(2))
    return None


def tocar(texto):
    caja = buscar(texto)
    if caja:
        x1, y1, x2, y2 = caja
        adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
    return caja is not None


captura("01_caja")

# Editar la 1.ª marcha: con el teclado abierto la barra de pestañas no debe subir.
ANCHO, ALTO = tam_pantalla()
if tocar("31:41 13:46"):
    time.sleep(2)
    adb("shell", "input", "keyevent", "KEYCODE_MOVE_END")
    for _ in range(12):
        adb("shell", "input", "keyevent", "KEYCODE_DEL")
    adb("shell", "input", "text", "31:41%s13:50")
    time.sleep(2)
    captura("01b_editando")
    teclado, barra = borde_teclado(), buscar("Hoja")
    print("Borde superior del teclado:", teclado, "· barra de pestañas:", barra)
    # Con adjustResize la barra queda visible encima del teclado; con adjustPan queda debajo de él.
    fallo_barra = bool(teclado and barra and barra[3] <= teclado + 5)
    if fallo_barra:
        print("ERROR: la barra de pestañas subió por encima del teclado")
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    time.sleep(1)
    for _ in range(12):
        if tocar("Calcular"):
            print("Calcular pulsado")
            break
        adb("shell", "input", "swipe", str(ANCHO // 2), str(int(ALTO * 0.75)), str(ANCHO // 2),
            str(int(ALTO * 0.3)), "300")
        time.sleep(1)
    time.sleep(4)
else:
    print("No se encontró el campo de la 1.ª marcha")
for k, pestana in enumerate(["Resultados", "Gráficas", "Comparar", "Hoja"], start=2):
    ok = tocar(pestana)
    time.sleep(6)
    captura(f"{k:02d}_{pestana.split()[0].lower()}")
    print(pestana, "tocada" if ok else "no encontrada")

if "fallo_barra" in globals() and fallo_barra:
    sys.exit(1)
