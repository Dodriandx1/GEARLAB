"""Validación: cálculo analítico independiente vs. resultado del software.

El cálculo analítico se escribe aquí "a mano", con aritmética escalar y sin
reutilizar las funciones de ``modelo.py``, tal como se haría con calculadora:

    i      = Π z_conducido / z_conductor       (o valor del fabricante)
    n_s    = n_ref / i
    r_d    = f · (D_rin + 2·B·H/100) / 2
    v      = 0.377 · r_d · n_ref / (i · i_d)    [km/h]
    T_r    = T_m(n_ref) · i · i_d · η_c · η_d

El factor 0.377 (≈ 2π·3.6/60 = 0.376991) es el que se usa habitualmente en el
cálculo manual; produce una diferencia del orden de 0.002 % respecto del
valor exacto, lo que ilustra el criterio de aceptación (error ≤ 1 %).
"""
from __future__ import annotations

from .datos import parametros_desde_caja
from .modelo import calcular

LIMITE_ERROR = 1.0  # %


def _i(entrada):
    pares = entrada.get("pares") or []
    if not pares:
        return float(entrada["relacion"])
    i = 1.0
    for z_conductor, z_conducido in pares:
        i = i * z_conducido / z_conductor
    return i


def _torque_motor(caja, n):
    m = caja["motor"]
    pts = sorted(m.get("curva_torque") or [])
    if len(pts) < 2:
        return float(m["torque_max"])
    if n <= pts[0][0]:
        return float(pts[0][1])
    if n >= pts[-1][0]:
        return float(pts[-1][1])
    for (n1, t1), (n2, t2) in zip(pts, pts[1:]):
        if n1 <= n <= n2:
            return t1 + (t2 - t1) * (n - n1) / (n2 - n1)
    return float(m["torque_max"])


def analitico(caja: dict, k: int) -> dict:
    m = caja["motor"]
    neu = caja["neumatico"]
    n = float(m["rpm_ref"])
    i = _i(caja["marchas"][k])
    i_d = _i(caja["diferencial"])
    if neu.get("radio_manual"):
        r = float(neu["radio_manual"])
    else:
        r = neu.get("factor_rodadura", 1.0) * (neu["rin"] * 25.4 + 2 * neu["ancho"] * neu["perfil"] / 100) / 2 / 1000
    eta = caja["eficiencia"]["caja"] * caja["eficiencia"]["diferencial"]
    return {
        "relacion": i,
        "n_salida": n / i,
        "velocidad": 0.377 * r * n / (i * i_d),
        "torque": _torque_motor(caja, n) * i * i_d * eta,
    }


def software(caja: dict, k: int) -> dict:
    res = calcular(parametros_desde_caja(caja))
    m = res.marchas[k]
    return {"relacion": m.i_caja, "n_salida": m.n_salida_ref, "velocidad": m.v_ref, "torque": m.t_rueda_real}


def error_pct(a: float, b: float) -> float:
    return abs(a - b) / abs(a) * 100.0 if a else 0.0


def validar(caja: dict, marchas=None) -> list[dict]:
    """Devuelve una fila por (marcha, magnitud) con analítico, software, error y estado."""
    if marchas is None:
        z = len(caja["marchas"])
        marchas = sorted({0, z // 2, z - 1})
    filas = []
    nombres = {"relacion": ("Relación de transmisión", "-"),
               "n_salida": ("Velocidad de salida de la caja", "rpm"),
               "velocidad": ("Velocidad del vehículo", "km/h"),
               "torque": ("Torque en el eje motriz", "N·m")}
    for k in marchas:
        a, s = analitico(caja, k), software(caja, k)
        for clave, (nom, ud) in nombres.items():
            e = error_pct(a[clave], s[clave])
            filas.append({"marcha": caja["marchas"][k]["nombre"], "magnitud": nom, "unidad": ud,
                          "analitico": a[clave], "software": s[clave], "error": e,
                          "cumple": e <= LIMITE_ERROR})
    return filas
