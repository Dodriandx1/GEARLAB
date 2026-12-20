"""Carga y guardado de los datos de las cajas (archivo JSON editable)."""
from __future__ import annotations

import copy
import json
import os
import shutil
import sys
from pathlib import Path

from .modelo import CurvaTorque, Parametros, radio_rodadura_m, relacion_desde_pares

NOMBRE_PREDETERMINADO = "cajas_predeterminadas.json"
NOMBRE_USUARIO = "cajas_usuario.json"

# Identidad académica fija: no se edita desde la interfaz ni desde los JSON.
IDENTIDAD_ACADEMICA = {
    "institucion": "UIDE",
    "curso": "Sistemas Automotrices 5-EIA-X — II-GYE-2026",
    "autores": ["LUIS ADRIAN PEÑAFIEL FAJARDO"],
    "docente": "ING ERASMO ISRAEL GARCIA OCHOA",
}


def _aplicar_identidad_academica(contenido: dict) -> dict:
    proyecto = contenido.setdefault("proyecto", {})
    proyecto.update(copy.deepcopy(IDENTIDAD_ACADEMICA))
    return contenido


def carpeta_recursos() -> Path:
    """Carpeta de recursos (dentro del ejecutable si está empaquetado)."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "datos"
    return Path(__file__).resolve().parent.parent / "datos"


def carpeta_assets() -> Path:
    """Carpeta de iconos incluida junto al paquete de recursos."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "assets"
    return Path(__file__).resolve().parent.parent / "assets"


def carpeta_usuario() -> Path:
    """Directorio de datos persistentes del usuario, independiente del ejecutable."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        return base / "GEARLAB"
    if sys.platform.startswith("linux"):
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
        return base / "gearlab"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "GEARLAB"
    return Path.home() / ".local" / "share" / "gearlab"


def ruta_predeterminada() -> Path:
    return carpeta_recursos() / NOMBRE_PREDETERMINADO


def ruta_usuario() -> Path:
    carpeta = carpeta_usuario()
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / NOMBRE_USUARIO
    if not ruta.exists():
        antigua = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
                   else Path(__file__).resolve().parent.parent / "datos") / NOMBRE_USUARIO
        if antigua != ruta and antigua.is_file():
            shutil.copy2(antigua, ruta)
    return ruta


def cargar(ruta: Path | None = None) -> dict:
    """Carga los datos del usuario; si no existen, copia los predeterminados."""
    if ruta is None:
        ruta = ruta_usuario()
        if ruta.exists() and _version(ruta) > 0 and _version(ruta) < _version(ruta_predeterminada()):
            # Los datos incluidos en el programa son más nuevos: se guarda una copia del archivo anterior.
            try:
                shutil.copyfile(ruta, ruta.with_name(ruta.stem + "_anterior.json"))
                ruta.unlink()
            except OSError:
                pass
        if not ruta.exists():
            try:
                shutil.copyfile(ruta_predeterminada(), ruta)
            except OSError:
                ruta = ruta_predeterminada()
    try:
        with open(ruta, encoding="utf-8") as f:
            contenido = json.load(f)
    except (OSError, json.JSONDecodeError):
        respaldo = ruta.with_name(ruta.stem + "_respaldo.json")
        if not respaldo.is_file():
            raise
        with open(respaldo, encoding="utf-8") as f:
            contenido = json.load(f)
        shutil.copy2(respaldo, ruta)

    # La identidad académica se restaura siempre desde constantes del código.
    # Los datos editables de vehículos y transmisiones no se modifican.
    return _aplicar_identidad_academica(contenido)


def _version(ruta: Path) -> int:
    try:
        with open(ruta, encoding="utf-8") as f:
            return int(json.load(f).get("version_datos", 1))
    except (OSError, ValueError, AttributeError):
        return 0


def cargar_predeterminados() -> dict:
    with open(ruta_predeterminada(), encoding="utf-8") as f:
        return json.load(f)


def guardar(datos: dict, ruta: Path | None = None) -> Path:
    ruta = ruta or ruta_usuario()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    _aplicar_identidad_academica(datos)
    if ruta.is_file():
        shutil.copy2(ruta, ruta.with_name(ruta.stem + "_respaldo.json"))
    temporal = ruta.with_name(ruta.name + ".tmp")
    try:
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        temporal.replace(ruta)
    finally:
        temporal.unlink(missing_ok=True)
    return ruta


def relacion_de(entrada: dict) -> float:
    """Relación de una marcha: usa los dientes si existen, si no el valor ingresado."""
    if entrada.get("pares"):
        return relacion_desde_pares(entrada["pares"])
    return float(entrada["relacion"])


def parametros_desde_caja(caja: dict, comunes: dict | None = None) -> Parametros:
    """Construye los parámetros de cálculo de una caja.

    ``comunes`` permite sustituir motor, radio, diferencial y eficiencias para
    comparar las cajas bajo condiciones equivalentes (solo cambian las
    relaciones de la caja).
    """
    m = caja["motor"]
    neu = caja["neumatico"]
    ef = caja["eficiencia"]
    curva = CurvaTorque(m.get("curva_torque", []), m["torque_max"], m.get("curva_es_real", False))
    p = Parametros(
        nombre=caja["nombre"],
        marchas=[g["nombre"] for g in caja["marchas"]],
        relaciones=[relacion_de(g) for g in caja["marchas"]],
        reversa=relacion_de(caja["reversa"]) if caja.get("reversa") else None,
        i_dif=relacion_de(caja["diferencial"]),
        eta_caja=float(ef["caja"]),
        eta_dif=float(ef["diferencial"]),
        rpm_min=float(m["rpm_min"]),
        rpm_max=float(m["rpm_max"]),
        rpm_ref=float(m["rpm_ref"]),
        rpm_cambio=float(m["rpm_cambio"]),
        radio=radio_rodadura_m(neu["ancho"], neu["perfil"], neu["rin"],
                               neu.get("factor_rodadura", 1.0), neu.get("radio_manual") or None),
        curva=curva,
    )
    if comunes:
        p.rpm_min = comunes["rpm_min"]
        p.rpm_max = comunes["rpm_max"]
        p.rpm_ref = comunes["rpm_ref"]
        p.rpm_cambio = comunes["rpm_cambio"]
        p.radio = comunes["radio"]
        p.i_dif = comunes["i_dif"]
        p.eta_caja = comunes["eta_caja"]
        p.eta_dif = comunes["eta_dif"]
        p.curva = CurvaTorque([], comunes["torque"], False)
    return p


def copia(caja: dict) -> dict:
    return copy.deepcopy(caja)
