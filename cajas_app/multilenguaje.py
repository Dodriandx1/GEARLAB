"""Integración con los módulos escritos en otros lenguajes.

* JavaScript / HTML / CSS (carpeta ``web/``): reporte interactivo autocontenido
  que se abre en cualquier navegador, recalcula con un modelo propio en JS y
  muestra la verificación cruzada Python ↔ JavaScript.
* MATLAB / GNU Octave (carpeta ``matlab/``): validación independiente de los
  cálculos; se ejecuta desde la aplicación si MATLAB u Octave está instalado.
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from . import exportar
from .datos import parametros_desde_caja
from .modelo import calcular


def _base() -> Path:
    base = getattr(sys, "_MEIPASS", None)
    return Path(base) if base else Path(__file__).resolve().parent.parent


def carpeta_web() -> Path:
    return _base() / "web"


def carpeta_matlab() -> Path:
    return _base() / "matlab"


# ---------------------------------------------------------------------------
# Reporte HTML (JavaScript)
# ---------------------------------------------------------------------------
def generar_reporte_html(ruta: Path, proyecto: dict, cajas: list, analisis: str = "") -> Path:
    """Construye un único archivo HTML con CSS, JS y datos incrustados (funciona sin Internet)."""
    web = carpeta_web()
    python = []
    for c in cajas:
        res = calcular(parametros_desde_caja(c))
        python.append([{"marcha": m.marcha, "i_caja": m.i_caja, "n_salida": m.n_salida_ref, "v_ref": m.v_ref,
                        "t_rueda_real": m.t_rueda_real, "v_max": m.v_max} for m in res.marchas])
    datos = {"proyecto": proyecto, "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
             "cajas": cajas, "python": python, "analisis": analisis}
    # Evita que un texto con "</script>" cierre la etiqueta antes de tiempo.
    datos_js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    html = (web / "plantilla.html").read_text(encoding="utf-8")
    for marca, contenido in (("/*__CSS__*/", (web / "estilo.css").read_text(encoding="utf-8")),
                             ("/*__DATOS__*/", datos_js),
                             ("/*__MODELO__*/", (web / "modelo.js").read_text(encoding="utf-8")),
                             ("/*__GRAFICAS__*/", (web / "graficas.js").read_text(encoding="utf-8")),
                             ("/*__APP__*/", (web / "app.js").read_text(encoding="utf-8"))):
        html = html.replace(marca, contenido)
    Path(ruta).write_text(html, encoding="utf-8")
    return Path(ruta)


# ---------------------------------------------------------------------------
# Validación en MATLAB / Octave
# ---------------------------------------------------------------------------
def buscar_matlab_octave():
    """Devuelve (nombre, ejecutable) del primer intérprete encontrado, o None."""
    candidatos = [("Octave", "octave-cli"), ("Octave", "octave"), ("MATLAB", "matlab")]
    for nombre, exe in candidatos:
        ruta = shutil.which(exe)
        if ruta:
            return nombre, ruta
    if sys.platform.startswith("win"):  # rutas típicas de instalación en Windows
        for patron, nombre in (("C:/Program Files/GNU Octave/*/mingw64/bin/octave-cli.exe", "Octave"),
                               ("C:/Program Files/MATLAB/*/bin/matlab.exe", "MATLAB")):
            encontrados = sorted(Path("C:/").glob(patron[3:]))
            if encontrados:
                return nombre, str(encontrados[-1])
    return None


def validar_con_matlab(cajas: list, tiempo_max: int = 180):
    """Ejecuta matlab/validar_cajas.m y devuelve (nombre, filas, salida_texto).

    Lanza RuntimeError si no hay intérprete o si la ejecución falla.
    """
    interp = buscar_matlab_octave()
    if not interp:
        raise RuntimeError("No se encontró MATLAB ni GNU Octave en este equipo.\n"
                           "Instale GNU Octave (gratuito) o ejecute matlab/validar_cajas.m manualmente.")
    nombre, exe = interp
    tmp = Path(tempfile.mkdtemp(prefix="cajas_val_"))
    json_ruta = tmp / "cajas.json"
    json_ruta.write_text(json.dumps({"cajas": cajas}, ensure_ascii=False), encoding="utf-8")
    exportar.exportar_validacion_csv(tmp / "validacion_python.csv", cajas)
    salida = tmp / "validacion_matlab.csv"

    def q(p):
        return str(p).replace("\\", "/").replace("'", "''")

    orden = (f"addpath('{q(carpeta_matlab())}'); "
             f"validar_cajas('{q(json_ruta)}', '{q(tmp / 'validacion_python.csv')}', '{q(salida)}');")
    if nombre == "MATLAB":
        args = [exe, "-batch", orden]
    else:
        args = [exe, "--no-gui", "--quiet", "--eval", orden]
    kw = {"creationflags": 0x08000000} if sys.platform.startswith("win") else {}  # sin ventana de consola
    proc = subprocess.run(args, capture_output=True, text=True, timeout=tiempo_max, encoding="utf-8",
                          errors="replace", **kw)
    if proc.returncode != 0 or not salida.exists():
        raise RuntimeError(f"{nombre} terminó con error:\n{proc.stderr or proc.stdout}")
    with open(salida, encoding="utf-8") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    return nombre, filas, proc.stdout
