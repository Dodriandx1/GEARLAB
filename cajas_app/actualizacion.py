"""Aviso e instalación de versiones nuevas publicadas en GitHub Releases.

La lista de versiones y mejoras está en ``datos/novedades.json`` (la más nueva primero).
La copia incluida en el programa indica la versión instalada; la que se publica junto a los
ejecutables del release indica la última disponible.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from . import datos

REPO = "Dodriandx1/GEARLAB"
DESCARGAS = f"https://github.com/{REPO}/releases/download/windows-latest"
PAGINA = f"https://github.com/{REPO}/releases/tag/windows-latest"
EXE = "AnalisisCajasCambios.exe"


def _clave(version: str) -> tuple[int, ...]:
    return tuple(int(p) for p in str(version).split(".") if p.isdigit())


def novedades_locales() -> list[dict]:
    try:
        with open(datos.carpeta_recursos() / "novedades.json", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def version_instalada() -> str:
    lista = novedades_locales()
    return lista[0]["version"] if lista else "0"


def _descargar(url: str, timeout: float) -> bytes:
    req = Request(url, headers={"User-Agent": "GEARLAB-actualizador"})
    with urlopen(req, timeout=timeout) as r:
        return r.read()


def novedades_remotas(timeout: float = 6) -> list[dict]:
    lista = json.loads(_descargar(f"{DESCARGAS}/novedades.json", timeout).decode("utf-8"))
    if not isinstance(lista, list) or not all(isinstance(v, dict) and "version" in v for v in lista):
        raise ValueError("Lista de novedades no válida")
    return lista


def pendientes(remotas: list[dict], instalada: str) -> list[dict]:
    """Versiones publicadas más nuevas que la instalada, de la más nueva a la más antigua."""
    actual = _clave(instalada)
    return sorted((v for v in remotas if _clave(v["version"]) > actual),
                  key=lambda v: _clave(v["version"]), reverse=True)


def puede_instalarse_sola() -> bool:
    """Solo el .exe de Windows se reemplaza automáticamente; el resto abre la página de descarga."""
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def hash_esperado(sumas: str, nombre: str) -> str:
    for linea in sumas.splitlines():
        partes = linea.split()
        if len(partes) == 2 and partes[1].lstrip("*") == nombre:
            return partes[0].lower()
    raise ValueError(f"No hay suma SHA-256 para {nombre}")


def descargar_exe(destino: Path, timeout: float = 120) -> Path:
    """Descarga el nuevo .exe junto al actual y comprueba su SHA-256 antes de usarlo."""
    esperado = hash_esperado(_descargar(f"{DESCARGAS}/SHA256SUMS.txt", 15).decode("utf-8", "replace"), EXE)
    contenido = _descargar(f"{DESCARGAS}/{EXE}", timeout)
    if hashlib.sha256(contenido).hexdigest().lower() != esperado:
        raise ValueError("La descarga está incompleta o dañada (SHA-256 distinto). Inténtelo de nuevo.")
    destino.write_bytes(contenido)
    return destino


# Las rutas van en variables de entorno (Unicode): escritas dentro del .bat se estropean si llevan
# ñ o tildes, porque cmd.exe lee el archivo con la página de códigos de la consola.
SCRIPT_REEMPLAZO = (
    "@echo off\r\n"
    "set n=0\r\n"
    ":mover\r\n"
    'move /y "%GEARLAB_NUEVO%" "%GEARLAB_ACTUAL%" >nul 2>&1 && goto abrir\r\n'
    "set /a n+=1\r\n"
    'if %n% geq 60 (del "%GEARLAB_NUEVO%" >nul 2>&1 & goto abrir)\r\n'
    "ping -n 2 127.0.0.1 >nul\r\n"
    "goto mover\r\n"
    ":abrir\r\n"
    'start "" "%GEARLAB_ACTUAL%"\r\n'
    # «(goto)» termina el script antes de borrarlo; un «del» suelto deja a cmd sin archivo y da error.
    '(goto) 2>nul & del "%~f0"\r\n'
)
"""Espera a que el .exe quede libre (el ejecutable de un solo archivo tarda en liberarse al cerrar),
lo reemplaza y lo vuelve a abrir. Tras ~60 s sin lograrlo (p. ej. sin permisos) borra la descarga."""


def ejecutar_reemplazo(nuevo: Path, actual: Path, esperar: bool = False) -> None:
    script = Path(tempfile.mkdtemp(prefix="gearlab_")) / "actualizar.bat"
    script.write_text(SCRIPT_REEMPLAZO, encoding="ascii")
    entorno = {**os.environ, "GEARLAB_NUEVO": str(nuevo), "GEARLAB_ACTUAL": str(actual)}
    orden = ["cmd", "/c", str(script)]
    if esperar:
        subprocess.run(orden, env=entorno, timeout=90)
    else:
        subprocess.Popen(orden, env=entorno, close_fds=True,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def instalar_y_reiniciar(nuevo: Path) -> None:
    """Cuando el programa se cierre, reemplaza el .exe por el nuevo y lo vuelve a abrir."""
    ejecutar_reemplazo(nuevo, Path(sys.executable))
