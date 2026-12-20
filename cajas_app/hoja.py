"""Hoja de cálculo con el mismo procedimiento y formato que las hojas de Excel del docente.

Secciones (en el orden de la hoja de Excel):
    1. Relación de transmisión en la caja de velocidades (dientes Z1…Zn, relación «x : 1»,
       rpm de salida y par a la salida para unas rpm y un par motor dados).
    2. Relación del diferencial:   i_difer = # dientes de la corona / # dientes del piñón de ataque
    3. Relación total:              i_total = i_caja · i_difer
    4. Revoluciones del árbol de accionamiento:  n_A = n_M / i_total
    5. Velocidad del vehículo:      Vv = 2·π·R_din·n_M·6·10⁻⁵ / i_total   [km/h, R_din en mm]
    6. Neumáticos: designación, R nominal, R estático y R dinámico.
"""
from __future__ import annotations

import math
import re

from .datos import relacion_de

FACTOR_ESTATICO = 0.96   # R estático = 0.96 · R nominal (hoja del docente)
FACTOR_DINAMICO = 1.04   # R dinámico = 1.04 · R nominal (hoja del docente)


# ---------------------------------------------------------------------------
# Neumáticos
# ---------------------------------------------------------------------------
VELOCIDADES = {"L": 120, "M": 130, "N": 140, "P": 150, "Q": 160, "R": 170, "S": 180, "T": 190,
               "U": 200, "H": 210, "V": 240, "W": 270, "Y": 300, "Z": 240}


def interpretar_designacion(texto: str) -> dict:
    """Interpreta una designación de neumático.

    Radial (métrico):   «195/70 R14 86 H»  -> ancho, perfil, construcción, rin, carga, velocidad
    Sesgado (pulgadas): «6.45 S 14 4PR»    -> ancho [pulg], velocidad, rin, número de lonas
    """
    t = texto.strip().upper().replace(",", ".")
    m = re.fullmatch(r"(\d{3})\s*/\s*(\d{2,3})\s*(Z?R|-|D|B)?\s*(\d{2}(?:\.\d)?)\s*(\d{2,3})?\s*([A-Z])?", t)
    if m:
        ancho, perfil, constr, rin, carga, vel = m.groups()
        return {"tipo": "radial", "ancho": float(ancho), "perfil": float(perfil),
                "construccion": "Radial" if constr and "R" in constr else (constr or "—"),
                "rin": float(rin), "carga": carga, "velocidad": vel,
                "vmax": VELOCIDADES.get(vel) if vel else None}
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([A-Z])?\s*-?\s*(\d{2})\s*(\d+)\s*PR", t)
    if m:
        ancho, vel, rin, lonas = m.groups()
        return {"tipo": "sesgado", "ancho_pulg": float(ancho), "ancho": float(ancho) * 25.4, "perfil": None,
                "construccion": "Diagonal (sesgado)", "rin": float(rin), "lonas": int(lonas),
                "velocidad": vel, "vmax": VELOCIDADES.get(vel) if vel else None}
    raise ValueError("Designación no reconocida. Ejemplos: «195/70 R14 86 H» o «6.45 S 14 4PR».")


def radios_neumatico(ancho_mm, perfil_pct, rin_pulg, f_est=FACTOR_ESTATICO, f_din=FACTOR_DINAMICO) -> dict:
    """R nominal = rin·25.4/2 + ancho·perfil/100;  R estático = f_est·R_nom;  R dinámico = f_din·R_nom [mm]."""
    r_nom = rin_pulg * 25.4 / 2 + ancho_mm * perfil_pct / 100
    return {"r_nominal": r_nom, "r_estatico": f_est * r_nom, "r_dinamico": f_din * r_nom}


# ---------------------------------------------------------------------------
# Numeración de dientes Z1…Zn
# ---------------------------------------------------------------------------
def _todas(caja):
    return list(caja["marchas"]) + ([caja["reversa"]] if caja.get("reversa") else [])


def tabla_editable(caja: dict) -> bool:
    """True si la caja tiene su propia tabla Z1…Zn (como la hoja del docente) y cada par la referencia."""
    return bool(caja.get("dientes")) and all(g.get("z") or not g.get("pares") for g in _todas(caja))


def numerar_dientes(caja: dict):
    """Devuelve (lista [(Zk, dientes)], etiquetas por marcha, etiqueta del piñón loco).

    Si la caja trae su tabla «dientes» (Z1…Zn) y cada marcha indica qué Z usa («z»), se respeta esa
    numeración. Si no, se numeran los engranajes recorriendo las marchas en orden.
    """
    rev = caja.get("reversa") or {}
    if tabla_editable(caja):
        lista = sorted(caja["dientes"].items(), key=lambda kv: int(kv[0][1:]))
        return lista, [g.get("z") or [] for g in _todas(caja)], rev.get("z_intermedio")
    lista, mapa, etiquetas = [], {}, []
    for g in _todas(caja):
        et = []
        for z1, z2 in g.get("pares") or []:
            clave = (int(z1), int(z2))
            if clave not in mapa:
                mapa[clave] = (f"Z{len(lista) + 1}", f"Z{len(lista) + 2}")
                lista += [(mapa[clave][0], int(z1)), (mapa[clave][1], int(z2))]
            et.append(list(mapa[clave]))
        etiquetas.append(et)
    loco = None
    if rev.get("intermedio"):
        loco = f"Z{len(lista) + 1}"
        lista.append((loco, int(rev["intermedio"])))
    return lista, etiquetas, loco


def aplicar_dientes(caja: dict, dientes: dict):
    """Actualiza la tabla Z1…Zn y recalcula los pares y relaciones de todas las marchas."""
    from .modelo import relacion_desde_pares
    if any(int(v) <= 0 for v in dientes.values()):
        raise ValueError("El número de dientes debe ser mayor que cero.")
    caja["dientes"] = {k: int(v) for k, v in dientes.items()}
    for g in _todas(caja):
        if g.get("z"):
            g["pares"] = [[caja["dientes"][a], caja["dientes"][b]] for a, b in g["z"]]
            g["relacion"] = round(relacion_desde_pares(g["pares"]), 6)
    rev = caja.get("reversa") or {}
    if rev.get("z_intermedio"):
        rev["intermedio"] = caja["dientes"][rev["z_intermedio"]]


def olvidar_numeracion(caja: dict):
    """Al editar los pares a mano se pierde la correspondencia con la tabla Z1…Zn."""
    caja.pop("dientes", None)
    for g in _todas(caja):
        g.pop("z", None)
    if caja.get("reversa"):
        caja["reversa"].pop("z_intermedio", None)


def formula_marcha(g: dict, etiquetas) -> str:
    pares = g.get("pares") or []
    if not pares:
        return "Directa (1 : 1)" if abs(float(g.get("relacion", 1)) - 1) < 1e-9 else "Dato del fabricante"
    sim = " · ".join(f"({b}/{a})" for a, b in etiquetas)
    num = " · ".join(f"({int(b)}/{int(a)})" for a, b in pares)
    return f"{sim} = {num}" if etiquetas else num


# ---------------------------------------------------------------------------
# Hoja completa
# ---------------------------------------------------------------------------
def calcular_hoja(caja: dict, rpm_motor: float, par_motor: float) -> dict:
    """Todas las tablas de la hoja para unas rpm y un par motor dados."""
    dientes, etiquetas, loco = numerar_dientes(caja)
    eta_c = caja["eficiencia"]["caja"]
    filas = []
    todas = [(g, False) for g in caja["marchas"]] + ([(caja["reversa"], True)] if caja.get("reversa") else [])
    for (g, es_r), et in zip(todas, etiquetas):
        i = relacion_de(g)
        filas.append({"marcha": "Retro" if es_r else g["nombre"], "es_reversa": es_r,
                      "formula": formula_marcha(g, et) + (f"  · loco {loco} = {caja['reversa']['intermedio']} (no altera i)"
                                                            if es_r and loco else ""),
                      "i_caja": i, "rpm_salida": rpm_motor / i,
                      "par_salida": par_motor * i, "par_salida_real": par_motor * i * eta_c})

    dif = caja["diferencial"]
    i_dif = relacion_de(dif)
    pares_dif = dif.get("pares") or []
    zp, zc = (int(pares_dif[0][0]), int(pares_dif[0][1])) if len(pares_dif) == 1 else (None, None)

    neu = caja["neumatico"]
    radios = radios_neumatico(neu["ancho"], neu["perfil"], neu["rin"],
                              neu.get("factor_estatico", FACTOR_ESTATICO), neu.get("factor_rodadura", FACTOR_DINAMICO))
    if neu.get("radio_manual"):
        radios["r_dinamico"] = float(neu["radio_manual"]) * 1000
    r_din = radios["r_dinamico"]
    for f in filas:
        f["i_total"] = f["i_caja"] * i_dif
        f["n_arbol"] = rpm_motor / f["i_total"]
        f["vv"] = 2 * math.pi * r_din * rpm_motor * 6e-5 / f["i_total"]
    return {"rpm_motor": rpm_motor, "par_motor": par_motor, "dientes": dientes, "loco": loco,
            "filas": filas, "i_dif": i_dif, "zp": zp, "zc": zc, "radios": radios,
            "neumatico": neu, "eta_caja": eta_c, "editable": tabla_editable(caja)}


def valores_por_defecto(caja: dict) -> tuple[float, float]:
    """rpm y par motor de la hoja: los guardados en la caja o, si no hay, n_ref y T_max."""
    h = caja.get("hoja") or {}
    m = caja["motor"]
    return float(h.get("rpm_motor", m["rpm_ref"])), float(h.get("par_motor", m["torque_max"]))
