"""Temas de color de la interfaz: claro, oscuro o el del sistema operativo.

La preferencia se guarda en «preferencias.json», en la carpeta de datos del usuario.
"""
from __future__ import annotations

import json
import subprocess
import sys

from . import datos

OPCIONES = {"Sistema": "sistema", "Claro": "claro", "Oscuro": "oscuro"}

PALETAS = {
    "claro": {
        "fondo": "#edf2f8", "superficie": "#ffffff", "superficie2": "#f7f9fc",
        "texto": "#24364b", "texto_fuerte": "#10243b", "texto2": "#5b6b7d",
        "borde": "#d5dfeb", "boton": "#dce7f2", "boton_activo": "#c5d8eb", "boton_pulsado": "#b3cbe3",
        "boton_inactivo": "#e6ebf1", "texto_inactivo": "#9aa6b4",
        "seleccion": "#c7f3ed", "entrada": "#ffffff", "error": "#ffd6d6",
        "pestana": "#dce7f2", "pestana_activa": "#ffffff", "titulo_seccion": "#101d32",
    },
    "oscuro": {
        "fondo": "#141a23", "superficie": "#1d2530", "superficie2": "#232c38",
        "texto": "#dbe3ee", "texto_fuerte": "#f2f6fb", "texto2": "#9aa8b8",
        "borde": "#2f3a48", "boton": "#2a3544", "boton_activo": "#34435a", "boton_pulsado": "#3e5170",
        "boton_inactivo": "#212934", "texto_inactivo": "#5f6b7a",
        "seleccion": "#1f5f58", "entrada": "#18202a", "error": "#5c2730",
        "pestana": "#212a36", "pestana_activa": "#1d2530", "titulo_seccion": "#7fe3d6",
    },
}


def _ruta():
    return datos.carpeta_usuario() / "preferencias.json"


def leer_preferencia() -> str:
    try:
        with open(_ruta(), encoding="utf-8") as f:
            valor = json.load(f).get("tema", "sistema")
        return valor if valor in OPCIONES.values() else "sistema"
    except (OSError, ValueError, AttributeError):
        return "sistema"


def guardar_preferencia(valor: str):
    ruta = _ruta()
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        prefs = {}
        if ruta.is_file():
            with open(ruta, encoding="utf-8") as f:
                prefs = json.load(f)
        prefs["tema"] = valor
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(prefs, f, indent=2)
    except (OSError, ValueError):
        pass


def sistema_oscuro() -> bool:
    """Detecta si el sistema operativo usa el modo oscuro (sin dependencias externas)."""
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            r = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"],
                               capture_output=True, text=True, timeout=2)
            return "dark" in r.stdout.lower()
        r = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                           capture_output=True, text=True, timeout=2)
        return "dark" in r.stdout.lower()
    except Exception:  # noqa: BLE001 — sin información: se asume claro
        return False


def resolver(preferencia: str) -> str:
    """'sistema' -> 'claro' u 'oscuro' según el sistema operativo."""
    if preferencia == "sistema":
        return "oscuro" if sistema_oscuro() else "claro"
    return preferencia


# ---------------------------------------------------------------------------
# Recoloreado genérico de widgets Tk clásicos
# ---------------------------------------------------------------------------
def _rgb(color: str):
    color = color.lstrip("#")
    if len(color) != 6:
        return None
    return tuple(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _neutro_claro(color: str) -> bool:
    """Blanco o gris muy claro (fondos de paneles y celdas), no un color de la hoja."""
    c = _rgb(color)
    if not c:
        return color in ("white", "SystemButtonFace", "SystemWindow")
    return min(c) > 0.84 and max(c) - min(c) < 0.10


def _texto_oscuro(color: str) -> bool:
    c = _rgb(color)
    if not c:
        return color in ("black", "SystemButtonText", "SystemWindowText")
    return max(c) < 0.55 and max(c) - min(c) < 0.25


def color_oscuro_para(bg: str, pal: dict) -> str:
    c = _rgb(bg)
    if c and abs(c[0] - c[1]) < 0.02 and abs(c[1] - c[2]) < 0.02 and min(c) < 0.95:
        return pal["superficie2"]
    return pal["fondo"] if bg.lower() in ("#edf2f8", "#f4f6f9") else pal["superficie"]
