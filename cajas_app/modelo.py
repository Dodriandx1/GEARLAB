"""
Modelo matemático de la transmisión (caja de cambios + grupo final).

Todas las ecuaciones del software están en este módulo para que puedan
revisarse y validarse por separado de la interfaz gráfica.

Nomenclatura
------------
    n_m      régimen del motor                          [rpm]
    i_k      relación de transmisión de la marcha k     [-]
    i_d      relación del diferencial / grupo final     [-]
    i_t      relación total = i_k * i_d                 [-]
    r_d      radio efectivo (dinámico) de rodadura      [m]
    T_m      torque del motor                           [N·m]
    eta_c    eficiencia mecánica de la caja             [-]
    eta_d    eficiencia mecánica del grupo final        [-]

Ecuaciones
----------
    (1) Relación por pares de engranajes:  i_k = Π (z_conducido / z_conductor)
    (2) Relación total:                    i_t = i_k · i_d
    (3) Velocidad del eje de salida:       n_s = n_m / i_k              [rpm]
                                           ω_s = 2π·n_s / 60            [rad/s]
    (4) Velocidad de la rueda:             n_r = n_m / i_t              [rpm]
    (5) Velocidad lineal del vehículo:     v = (2π·n_m/60)·r_d / i_t    [m/s]
                                           v[km/h] = 3.6·v[m/s] ≈ 0.377·r_d·n_m / i_t
    (6) Torque a la salida de la caja:     T_s = T_m · i_k             (teórico)
                                           T_s = T_m · i_k · eta_c      (real)
    (7) Torque en el eje motriz:           T_r = T_m · i_t             (teórico)
                                           T_r = T_m · i_t · eta_c · eta_d (real)
    (8) Fuerza de tracción en la rueda:    F = T_r / r_d               [N]
    (9) Régimen tras el cambio k→k+1:      n_2 = n_1 · i_{k+1} / i_k
        Caída de revoluciones:             Δn = n_1 − n_2
   (10) Escalonamiento:                    φ_k = i_k / i_{k+1}
        Abertura (rango) de la caja:       φ_total = i_1 / i_z
   (11) Velocidad máxima teórica por marcha: v_max,k = 0.377·r_d·n_max / i_t,k
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

RPM_A_RADS = 2.0 * math.pi / 60.0
MS_A_KMH = 3.6


# ---------------------------------------------------------------------------
# Funciones elementales
# ---------------------------------------------------------------------------
def relacion_desde_pares(pares) -> float:
    """Ec. (1): relación a partir de pares (z_conductor, z_conducido)."""
    if not pares:
        return 1.0  # marcha directa
    i = 1.0
    for z1, z2 in pares:
        z1, z2 = float(z1), float(z2)
        if z1 <= 0 or z2 <= 0:
            raise ValueError("El número de dientes debe ser positivo.")
        i *= z2 / z1
    return i


def diametro_neumatico_mm(ancho_mm: float, perfil_pct: float, rin_pulg: float) -> float:
    """Diámetro exterior a partir de la designación ISO (p. ej. 185/60 R15)."""
    return rin_pulg * 25.4 + 2.0 * ancho_mm * perfil_pct / 100.0


def radio_rodadura_m(ancho_mm, perfil_pct, rin_pulg, factor=0.97, radio_manual_m=None) -> float:
    """Radio efectivo de rodadura. Si se indica un radio manual (>0) se usa ese."""
    if radio_manual_m:
        return float(radio_manual_m)
    return factor * diametro_neumatico_mm(ancho_mm, perfil_pct, rin_pulg) / 2000.0


def velocidad_kmh(n_motor, i_total, radio_m):
    """Ec. (5)."""
    return np.asarray(n_motor, dtype=float) * RPM_A_RADS * radio_m / i_total * MS_A_KMH


def rpm_desde_velocidad(v_kmh, i_total, radio_m):
    """Inversa de la Ec. (5)."""
    return np.asarray(v_kmh, dtype=float) / MS_A_KMH / radio_m * i_total / RPM_A_RADS


# ---------------------------------------------------------------------------
# Curva de torque
# ---------------------------------------------------------------------------
class CurvaTorque:
    """Torque del motor en función de las rpm.

    Si hay al menos dos puntos se interpola linealmente; si no, se usa un
    torque constante (supuesto que se indica expresamente en las gráficas).
    """

    def __init__(self, puntos, torque_max: float, es_real: bool = False):
        pts = sorted((float(a), float(b)) for a, b in (puntos or []))
        self.constante = len(pts) < 2
        self.es_real = bool(es_real) and not self.constante
        self.torque_max = float(torque_max)
        self.rpm = np.array([p[0] for p in pts]) if pts else np.array([])
        self.nm = np.array([p[1] for p in pts]) if pts else np.array([])

    def __call__(self, rpm):
        rpm = np.asarray(rpm, dtype=float)
        if self.constante:
            return np.full_like(rpm, self.torque_max, dtype=float)
        return np.interp(rpm, self.rpm, self.nm)

    @property
    def descripcion(self) -> str:
        if self.constante:
            return f"Torque constante {self.torque_max:.0f} N·m (supuesto)"
        if self.es_real:
            return "Curva de torque real (fuente técnica)"
        return "Curva de torque aproximada (supuesto)"


# ---------------------------------------------------------------------------
# Parámetros y resultados
# ---------------------------------------------------------------------------
@dataclass
class Parametros:
    nombre: str
    marchas: list            # nombres de las marchas de avance
    relaciones: list         # relaciones de avance i_k
    reversa: float | None
    i_dif: float
    eta_caja: float
    eta_dif: float
    rpm_min: float
    rpm_max: float
    rpm_ref: float
    rpm_cambio: float
    radio: float
    curva: CurvaTorque

    @property
    def eta_total(self) -> float:
        return self.eta_caja * self.eta_dif


@dataclass
class ResultadoMarcha:
    marcha: str
    i_caja: float
    i_total: float
    n_salida_ref: float      # rpm eje salida caja @ rpm_ref
    w_salida_ref: float      # rad/s
    n_rueda_ref: float       # rpm rueda @ rpm_ref
    v_ref: float             # km/h @ rpm_ref
    v_min: float             # km/h @ rpm_min
    v_max: float             # km/h @ rpm_max (Ec. 11)
    t_salida_teo: float      # N·m @ rpm_ref
    t_salida_real: float
    t_rueda_teo: float
    t_rueda_real: float
    fuerza_real: float       # N @ rpm_ref
    escalonamiento: float | None = None   # φ = i_k / i_{k+1}
    rpm_tras_cambio: float | None = None
    caida_rpm: float | None = None
    es_reversa: bool = False


@dataclass
class Resultados:
    p: Parametros
    marchas: list = field(default_factory=list)   # list[ResultadoMarcha] (avance)
    reversa: ResultadoMarcha | None = None

    @property
    def abertura(self) -> float:
        r = [m.i_caja for m in self.marchas]
        return r[0] / r[-1] if len(r) > 1 else 1.0

    @property
    def escalonamiento_medio(self) -> float:
        """Media geométrica del escalonamiento: (i_1/i_z)^(1/(z-1))."""
        z = len(self.marchas)
        return self.abertura ** (1.0 / (z - 1)) if z > 1 else 1.0

    @property
    def caida_media(self) -> float:
        c = [m.caida_rpm for m in self.marchas if m.caida_rpm is not None]
        return float(np.mean(c)) if c else 0.0


def _resultado(p: Parametros, nombre: str, i_k: float, reversa=False) -> ResultadoMarcha:
    i_t = i_k * p.i_dif
    t_m = float(p.curva(p.rpm_ref))
    t_rueda_real = t_m * i_t * p.eta_total
    return ResultadoMarcha(
        marcha=nombre,
        i_caja=i_k,
        i_total=i_t,
        n_salida_ref=p.rpm_ref / i_k,
        w_salida_ref=p.rpm_ref / i_k * RPM_A_RADS,
        n_rueda_ref=p.rpm_ref / i_t,
        v_ref=float(velocidad_kmh(p.rpm_ref, i_t, p.radio)),
        v_min=float(velocidad_kmh(p.rpm_min, i_t, p.radio)),
        v_max=float(velocidad_kmh(p.rpm_max, i_t, p.radio)),
        t_salida_teo=t_m * i_k,
        t_salida_real=t_m * i_k * p.eta_caja,
        t_rueda_teo=t_m * i_t,
        t_rueda_real=t_rueda_real,
        fuerza_real=t_rueda_real / p.radio,
        es_reversa=reversa,
    )


def calcular(p: Parametros) -> Resultados:
    """Calcula todos los parámetros cinemáticos y de torque por marcha."""
    res = Resultados(p=p)
    for k, (nombre, i_k) in enumerate(zip(p.marchas, p.relaciones)):
        r = _resultado(p, nombre, i_k)
        if k + 1 < len(p.relaciones):
            i_sig = p.relaciones[k + 1]
            r.escalonamiento = i_k / i_sig                     # Ec. (10)
            r.rpm_tras_cambio = p.rpm_cambio * i_sig / i_k     # Ec. (9)
            r.caida_rpm = p.rpm_cambio - r.rpm_tras_cambio
        res.marchas.append(r)
    if p.reversa:
        res.reversa = _resultado(p, "R", p.reversa, reversa=True)
    return res


def curvas(p: Parametros, n_puntos: int = 200):
    """Curvas por marcha en función de las rpm del motor.

    Devuelve (rpm, lista de dict con v, t_rueda_teo, t_rueda_real).
    """
    rpm = np.linspace(p.rpm_min, p.rpm_max, n_puntos)
    t_m = p.curva(rpm)
    out = []
    for nombre, i_k in zip(p.marchas, p.relaciones):
        i_t = i_k * p.i_dif
        out.append({
            "marcha": nombre,
            "v": velocidad_kmh(rpm, i_t, p.radio),
            "t_rueda_teo": t_m * i_t,
            "t_rueda_real": t_m * i_t * p.eta_total,
            "t_salida_real": t_m * i_k * p.eta_caja,
        })
    return rpm, out


def diagrama_sierra(p: Parametros):
    """Puntos del diagrama de escalonamiento (dientes de sierra).

    Se arranca en 1.ª desde rpm_min, se acelera hasta rpm_cambio, se cambia a
    la siguiente marcha (caída vertical de rpm a velocidad constante) y así
    sucesivamente; la última marcha llega hasta rpm_max.
    Devuelve listas (v, rpm).
    """
    v_pts, n_pts = [], []
    n = len(p.relaciones)
    n_ini = p.rpm_min
    for k, i_k in enumerate(p.relaciones):
        i_t = i_k * p.i_dif
        n_fin = p.rpm_cambio if k + 1 < n else p.rpm_max
        v_pts += [float(velocidad_kmh(n_ini, i_t, p.radio)), float(velocidad_kmh(n_fin, i_t, p.radio))]
        n_pts += [n_ini, n_fin]
        if k + 1 < n:
            n_ini = n_fin * p.relaciones[k + 1] / i_k
    return v_pts, n_pts


def validar_parametros(p: Parametros) -> tuple[list, list]:
    """Devuelve (errores, advertencias)."""
    err, adv = [], []
    if not p.relaciones:
        err.append("La caja debe tener al menos una marcha de avance.")
    if any(i <= 0 for i in p.relaciones):
        err.append("Todas las relaciones de transmisión deben ser mayores que cero.")
    if p.reversa is not None and p.reversa <= 0:
        err.append("La relación de marcha atrás debe ser mayor que cero.")
    if p.i_dif <= 0:
        err.append("La relación del diferencial debe ser mayor que cero.")
    for nom, e in (("caja", p.eta_caja), ("grupo final", p.eta_dif)):
        if not 0 < e <= 1:
            err.append(f"La eficiencia de la {nom} debe estar entre 0 y 1 (p. ej. 0.97).")
    if p.rpm_min <= 0 or p.rpm_max <= 0:
        err.append("Los regímenes del motor deben ser positivos.")
    if p.rpm_min >= p.rpm_max:
        err.append("El régimen mínimo debe ser menor que el máximo.")
    if not p.rpm_min <= p.rpm_ref <= p.rpm_max:
        err.append("El régimen de referencia debe estar entre el mínimo y el máximo.")
    if not p.rpm_min < p.rpm_cambio <= p.rpm_max:
        err.append("El régimen de cambio debe estar entre el mínimo y el máximo.")
    if p.radio <= 0:
        err.append("El radio de rodadura debe ser positivo.")
    if p.curva.torque_max <= 0 and p.curva.constante:
        err.append("El torque del motor debe ser positivo.")
    if any(a <= b for a, b in zip(p.relaciones, p.relaciones[1:])):
        adv.append("Las relaciones de avance no están ordenadas de mayor a menor.")
    if p.radio > 0.8 or p.radio < 0.15:
        adv.append(f"El radio de rodadura ({p.radio:.3f} m) parece fuera de lo habitual.")
    if not p.curva.constante:
        if p.rpm_min < p.curva.rpm.min() or p.rpm_max > p.curva.rpm.max():
            adv.append("La curva de torque no cubre todo el rango de rpm; se extrapola con el valor del extremo.")
    return err, adv
