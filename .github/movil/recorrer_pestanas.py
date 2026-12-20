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


def tocar(texto):
    caja = buscar(texto)
    if caja:
        x1, y1, x2, y2 = caja
        adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
    return caja is not None


captura("01_caja")

# Editar la 1.ª marcha: con el teclado abierto la barra de pestañas no debe subir.
barra_antes = buscar("Hoja")
if tocar("31:41 13:46"):
    time.sleep(2)
    adb("shell", "input", "keyevent", "KEYCODE_MOVE_END")
    for _ in range(12):
        adb("shell", "input", "keyevent", "KEYCODE_DEL")
    adb("shell", "input", "text", "31:41%s13:50")
    time.sleep(2)
    captura("01b_editando")
    barra_con_teclado = buscar("Hoja")
    print("Barra de pestañas antes:", barra_antes, "con teclado:", barra_con_teclado)
    if barra_antes and barra_con_teclado and barra_con_teclado[1] < barra_antes[1] - 50:
        print("ERROR: la barra de pestañas subió con el teclado")
        sys.exit(1)
    adb("shell", "input", "keyevent", "KEYCODE_BACK")
    time.sleep(1)
    for _ in range(12):
        if tocar("Calcular"):
            print("Calcular pulsado")
            break
        adb("shell", "input", "swipe", "500", "1500", "500", "500", "300")
        time.sleep(1)
    time.sleep(4)
else:
    print("No se encontró el campo de la 1.ª marcha")
for k, pestana in enumerate(["Resultados", "Gráficas", "Comparar", "Hoja"], start=2):
    ok = tocar(pestana)
    time.sleep(6)
    captura(f"{k:02d}_{pestana.split()[0].lower()}")
    print(pestana, "tocada" if ok else "no encontrada")
