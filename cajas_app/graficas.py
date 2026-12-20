"""Generación de las gráficas 1 a 8 con Matplotlib a partir de los resultados calculados."""
from __future__ import annotations

import warnings
from contextlib import contextmanager

import numpy as np

from .modelo import Resultados, curvas, diagrama_sierra, velocidad_kmh

# Paleta categórica en orden fijo (un color por marcha, siempre el mismo).
COLORES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
COLOR_REVERSA = "#7a7a7a"
COLORES_CAJAS = ["#257de0", "#f47230", "#00b894"]
TEXTO = "#191919"
TEXTO_2 = "#666666"
REJILLA = "#e3e3e3"
FONDO_FIG = "#ffffff"
EJE = "#b5b5b5"

# Mismos ocho tonos, ajustados para fondo claro u oscuro (orden fijo).
_TEMAS = {
    False: dict(COLORES=["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
                COLOR_REVERSA="#7a7a7a", TEXTO="#191919", TEXTO_2="#666666", REJILLA="#e3e3e3",
                FONDO_FIG="#ffffff", EJE="#b5b5b5"),
    True: dict(COLORES=["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
               COLOR_REVERSA="#9c9c9c", TEXTO="#efefef", TEXTO_2="#a9b4c2", REJILLA="#2c3642",
               FONDO_FIG="#1d2530", EJE="#55606e"),
}
_oscuro = False


def aplicar_tema(oscuro: bool):
    """Cambia los colores de todas las gráficas siguientes (fondo, textos, rejilla y series)."""
    global _oscuro
    _oscuro = bool(oscuro)
    g = globals()
    for clave, valor in _TEMAS[_oscuro].items():
        g[clave] = list(valor) if isinstance(valor, list) else valor
    g["COLORES_CAJAS"] = g["COLORES"][:3]


@contextmanager
def tema_claro():
    """Las imágenes exportadas (PNG/PDF para el informe) siempre se generan con fondo claro."""
    previo = _oscuro
    aplicar_tema(False)
    try:
        yield
    finally:
        aplicar_tema(previo)


def _finalizar(fig, escala=1.0, rect=None):
    """Fondo, color de leyendas y tamaño de letra según el espacio disponible."""
    fig.set_facecolor(FONDO_FIG)
    for ax in fig.axes:
        ax.set_facecolor(FONDO_FIG)
        leg = ax.get_legend()
        if leg:
            for t in leg.get_texts():
                t.set_color(TEXTO)
    for leg in fig.legends:
        for t in leg.get_texts():
            t.set_color(TEXTO)
    if escala != 1.0:
        from matplotlib.text import Text
        for t in fig.findobj(Text):
            t.set_fontsize(max(5.5, t.get_fontsize() * escala))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            fig.tight_layout(rect=rect) if rect else fig.tight_layout()
        except Exception:  # noqa: BLE001 — figura demasiado pequeña: se deja la disposición por defecto
            pass

GRAFICAS = [
    "1. Relación de transmisión por marcha",
    "2. Velocidad del vehículo en cada marcha",
    "3. Torque en el eje motriz en cada marcha",
    "4. Torque disponible en función de la velocidad",
    "5. Escalonamiento y transición entre marchas",
    "6. Velocidad máxima teórica por marcha",
    "7. Multiplicación del torque por marcha",
]

GRAFICAS_COMPARACION = [
    "8a. Relaciones de transmisión por marcha",
    "8b. Velocidad máxima teórica por marcha",
    "8c. Torque en el eje motriz vs. velocidad",
    "8d. Escalonamiento entre marchas",
    "8e. Diagrama de dientes de sierra",
    "8f. Resumen (4 gráficas)",
]


def color(k: int) -> str:
    return COLORES[k % len(COLORES)]


def _estilo(ax, titulo, xlabel, ylabel, subtitulo=None):
    ax.set_title(titulo, fontsize=11, fontweight="bold", color=TEXTO, loc="left",
                 pad=18 if subtitulo else 6)
    if subtitulo:
        ax.text(0, 1.012, subtitulo, transform=ax.transAxes, fontsize=8, color=TEXTO_2,
                va="bottom", ha="left")
    ax.set_xlabel(xlabel, color=TEXTO_2)
    ax.set_ylabel(ylabel, color=TEXTO_2)
    ax.grid(True, color=REJILLA, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(EJE)
    ax.set_facecolor(FONDO_FIG)
    ax.tick_params(colors=TEXTO_2, labelsize=8)


def _sel(res: Resultados, seleccion):
    idx = range(len(res.marchas)) if seleccion is None else [k for k in seleccion if k < len(res.marchas)]
    return list(idx)


def _barras(ax, etiquetas, valores, colores, fmt="{:.2f}"):
    x = np.arange(len(valores))
    barras = ax.bar(x, valores, color=colores, width=0.6, edgecolor=FONDO_FIG, linewidth=2)
    ax.set_xticks(x, etiquetas)
    for b, v in zip(barras, valores):
        ax.annotate(fmt.format(v), (b.get_x() + b.get_width() / 2, b.get_height()),
                    xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8, color=TEXTO)
    ax.margins(y=0.12)
    return barras


def _subtitulo(res: Resultados):
    p = res.p
    return (f"{p.nombre} · i_d = {p.i_dif:.3f} · r_d = {p.radio:.3f} m · "
            f"η = {p.eta_total:.3f} · {p.curva.descripcion}")


# ---------------------------------------------------------------------------
# Gráficas individuales
# ---------------------------------------------------------------------------
def g1_relaciones(fig, res, seleccion=None, incluir_reversa=True):
    ax = fig.add_subplot(111)
    idx = _sel(res, seleccion)
    et = [res.marchas[k].marcha for k in idx]
    val = [res.marchas[k].i_caja for k in idx]
    col = [color(k) for k in idx]
    if incluir_reversa and res.reversa:
        et.append("R")
        val.append(res.reversa.i_caja)
        col.append(COLOR_REVERSA)
    _barras(ax, et, val, col, "{:.3f}")
    _estilo(ax, GRAFICAS[0], "Marcha", "Relación de transmisión i [-]", _subtitulo(res))


def g2_velocidad(fig, res, seleccion=None):
    ax = fig.add_subplot(111)
    rpm, cs = curvas(res.p)
    for k in _sel(res, seleccion):
        ax.plot(rpm, cs[k]["v"], color=color(k), lw=2, label=cs[k]["marcha"])
        ax.annotate(cs[k]["marcha"], (rpm[-1], cs[k]["v"][-1]), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=8, color=TEXTO)
    _estilo(ax, GRAFICAS[1], "Régimen del motor [rpm]", "Velocidad del vehículo [km/h]", _subtitulo(res))
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    ax.set_xlim(rpm[0], rpm[-1] * 1.06)
    ax.set_ylim(bottom=0)


def g3_torque_rpm(fig, res, seleccion=None, mostrar_teorico=True):
    ax = fig.add_subplot(111)
    rpm, cs = curvas(res.p)
    for k in _sel(res, seleccion):
        ax.plot(rpm, cs[k]["t_rueda_real"], color=color(k), lw=2, label=f"{cs[k]['marcha']} (con pérdidas)")
        if mostrar_teorico:
            ax.plot(rpm, cs[k]["t_rueda_teo"], color=color(k), lw=1, ls="--", alpha=0.8)
    _estilo(ax, GRAFICAS[2], "Régimen del motor [rpm]", "Torque en el eje motriz [N·m]", _subtitulo(res))
    h, l = ax.get_legend_handles_labels()
    if mostrar_teorico:
        from matplotlib.lines import Line2D
        h.append(Line2D([], [], color=TEXTO_2, lw=1, ls="--"))
        l.append("Teórico (sin pérdidas)")
    ax.legend(h, l, fontsize=8, frameon=False, ncol=3, loc="upper right")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.25)  # espacio para la leyenda


def g4_torque_velocidad(fig, res, seleccion=None):
    ax = fig.add_subplot(111)
    rpm, cs = curvas(res.p)
    for k in _sel(res, seleccion):
        ax.plot(cs[k]["v"], cs[k]["t_rueda_real"], color=color(k), lw=2, label=cs[k]["marcha"])
    # Envolvente: máximo torque disponible a cada velocidad (marcha óptima)
    v_all = np.linspace(0, max(c["v"].max() for c in cs), 300)
    env = np.full_like(v_all, np.nan)
    for c in cs:
        t = np.interp(v_all, c["v"], c["t_rueda_real"], left=np.nan, right=np.nan)
        env = np.fmax(env, t)
    ax.plot(v_all, env, color=TEXTO, lw=1, ls=":", label="Envolvente")
    _estilo(ax, GRAFICAS[3], "Velocidad del vehículo [km/h]", "Torque en el eje motriz [N·m]", _subtitulo(res))
    ax.legend(fontsize=8, frameon=False)
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)


def g5_sierra(fig, res, seleccion=None):
    ax = fig.add_subplot(111)
    p = res.p
    rpm = np.array([p.rpm_min, p.rpm_max])
    for k in _sel(res, seleccion):
        i_t = res.marchas[k].i_total
        ax.plot(velocidad_kmh(rpm, i_t, p.radio), rpm, color=color(k), lw=1, alpha=0.45)
    v, n = diagrama_sierra(p)
    # tramo de aceleración en cada marcha (color de la marcha) y caída (gris)
    for k in range(len(p.relaciones)):
        ax.plot(v[2 * k:2 * k + 2], n[2 * k:2 * k + 2], color=color(k), lw=2.2, label=p.marchas[k])
        if k + 1 < len(p.relaciones):
            ax.plot([v[2 * k + 1], v[2 * k + 2]], [n[2 * k + 1], n[2 * k + 2]], color=TEXTO_2, lw=1.2, ls="--")
            m = res.marchas[k]
            ax.annotate(f"−{m.caida_rpm:.0f}", (v[2 * k + 1], (n[2 * k + 1] + n[2 * k + 2]) / 2),
                        xytext=(4, 0), textcoords="offset points", fontsize=7, color=TEXTO_2, va="center")
    ax.axhline(p.rpm_cambio, color=TEXTO_2, lw=0.8, ls=":")
    ax.text(0, p.rpm_cambio, f" rpm de cambio = {p.rpm_cambio:.0f}", va="bottom", fontsize=7, color=TEXTO_2)
    _estilo(ax, GRAFICAS[4], "Velocidad del vehículo [km/h]", "Régimen del motor [rpm]",
            f"{p.nombre} · escalonamiento medio φ = {res.escalonamiento_medio:.3f} · abertura = {res.abertura:.2f}")
    ax.legend(fontsize=8, frameon=False, loc="lower right", ncol=2)
    ax.set_xlim(left=0)
    ax.set_ylim(0, p.rpm_max * 1.08)


def g6_vmax(fig, res, seleccion=None):
    ax = fig.add_subplot(111)
    idx = _sel(res, seleccion)
    _barras(ax, [res.marchas[k].marcha for k in idx], [res.marchas[k].v_max for k in idx],
            [color(k) for k in idx], "{:.1f}")
    _estilo(ax, GRAFICAS[5], "Marcha", "Velocidad máxima teórica [km/h]",
            f"{res.p.nombre} · a {res.p.rpm_max:.0f} rpm · r_d = {res.p.radio:.3f} m")


def g7_torque_marcha(fig, res, seleccion=None):
    ax = fig.add_subplot(111)
    idx = _sel(res, seleccion)
    x = np.arange(len(idx))
    w = 0.38
    teo = [res.marchas[k].t_rueda_teo for k in idx]
    real = [res.marchas[k].t_rueda_real for k in idx]
    cols = [color(k) for k in idx]
    ax.bar(x - w / 2, teo, w, color=cols, alpha=0.4, edgecolor=FONDO_FIG, linewidth=2, label="Teórico (sin pérdidas)")
    b = ax.bar(x + w / 2, real, w, color=cols, edgecolor=FONDO_FIG, linewidth=2, label="Con pérdidas")
    for bb, v in zip(b, real):
        ax.annotate(f"{v:.0f}", (bb.get_x() + bb.get_width() / 2, bb.get_height()), xytext=(0, 3),
                    textcoords="offset points", ha="center", fontsize=8, color=TEXTO)
    ax.set_xticks(x, [res.marchas[k].marcha for k in idx])
    ax.margins(y=0.12)
    t_m = float(res.p.curva(res.p.rpm_ref))
    _estilo(ax, GRAFICAS[6], "Marcha", "Torque en el eje motriz [N·m]",
            f"{res.p.nombre} · régimen de referencia {res.p.rpm_ref:.0f} rpm · T_motor = {t_m:.1f} N·m")
    ax.legend(fontsize=8, frameon=False)


FUNCIONES = [g1_relaciones, g2_velocidad, g3_torque_rpm, g4_torque_velocidad, g5_sierra, g6_vmax, g7_torque_marcha]


def dibujar(fig, n: int, res: Resultados, seleccion=None, escala=1.0):
    fig.clear()
    FUNCIONES[n](fig, res, seleccion)
    _finalizar(fig, escala)


# ---------------------------------------------------------------------------
# Gráfica 8: comparación de las tres cajas
# ---------------------------------------------------------------------------
def _barras_agrupadas(ax, lista, valor, fmt="{:.2f}"):
    zmax = max(len(r.marchas) for r in lista)
    w = 0.8 / len(lista)
    for j, r in enumerate(lista):
        vals = [valor(m) for m in r.marchas]
        x = np.arange(len(vals)) + (j - (len(lista) - 1) / 2) * w
        ax.bar(x, vals, w, color=COLORES_CAJAS[j % 3], edgecolor=FONDO_FIG, linewidth=1.5,
               label=f"Caja {j + 1}")
    ax.set_xticks(np.arange(zmax), [f"{k + 1}.ª" for k in range(zmax)])


def c_relaciones(ax, lista):
    _barras_agrupadas(ax, lista, lambda m: m.i_caja)
    _estilo(ax, GRAFICAS_COMPARACION[0], "Marcha", "Relación de transmisión [-]")
    ax.legend(fontsize=8, frameon=False)


def c_vmax(ax, lista):
    _barras_agrupadas(ax, lista, lambda m: m.v_max)
    _estilo(ax, GRAFICAS_COMPARACION[1], "Marcha", "Velocidad máxima [km/h]")
    ax.legend(fontsize=8, frameon=False)


def c_torque_vel(ax, lista):
    for j, r in enumerate(lista):
        _, cs = curvas(r.p)
        for k, c in enumerate(cs):
            ax.plot(c["v"], c["t_rueda_real"], color=COLORES_CAJAS[j % 3], lw=1.8,
                    label=f"Caja {j + 1}" if k == 0 else None)
    _estilo(ax, GRAFICAS_COMPARACION[2], "Velocidad del vehículo [km/h]", "Torque en el eje motriz [N·m]")
    ax.legend(fontsize=8, frameon=False)
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)


def c_escalonamiento(ax, lista):
    for j, r in enumerate(lista):
        phis = [m.escalonamiento for m in r.marchas if m.escalonamiento]
        x = np.arange(1, len(phis) + 1)
        ax.plot(x, phis, marker="o", ms=7, lw=2, color=COLORES_CAJAS[j % 3],
                markeredgecolor=FONDO_FIG, markeredgewidth=1.5,
                label=f"Caja {j + 1} (φ medio {r.escalonamiento_medio:.2f})")
    zmax = max(len(r.marchas) for r in lista)
    ax.set_xticks(range(1, zmax), [f"{k}→{k + 1}" for k in range(1, zmax)])
    _estilo(ax, GRAFICAS_COMPARACION[3], "Cambio de marcha", "Escalonamiento φ [-]")
    ax.legend(fontsize=8, frameon=False)


def c_sierra(ax, lista):
    for j, r in enumerate(lista):
        v, n = diagrama_sierra(r.p)
        ax.plot(v, n, color=COLORES_CAJAS[j % 3], lw=2, label=f"Caja {j + 1}")
    _estilo(ax, GRAFICAS_COMPARACION[4], "Velocidad del vehículo [km/h]", "Régimen del motor [rpm]")
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)


def dibujar_comparacion(fig, n: int, lista, titulo: str = "", escala=1.0):
    fig.clear()
    funcs = [c_relaciones, c_vmax, c_torque_vel, c_escalonamiento, c_sierra]
    if n < len(funcs):
        funcs[n](fig.add_subplot(111), lista)
        if titulo:
            fig.suptitle(titulo, fontsize=9, color=TEXTO_2)
        _finalizar(fig, escala, (0, 0, 1, 0.95) if titulo else None)
        return
    # Resumen 2×2: una sola leyenda común arriba para no repetirla en cada gráfica.
    ejes = []
    for k, f in enumerate([c_relaciones, c_vmax, c_torque_vel, c_escalonamiento]):
        ax = fig.add_subplot(2, 2, k + 1)
        f(ax, lista)
        ax.title.set_fontsize(9)
        ax.xaxis.label.set_fontsize(8)
        ax.yaxis.label.set_fontsize(8)
        ejes.append(ax)
    manejadores, etiquetas = ejes[0].get_legend_handles_labels()
    for ax in ejes:
        if ax.get_legend():
            ax.get_legend().remove()
    fig.legend(manejadores, etiquetas, loc="upper center", ncol=len(etiquetas), frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, 0.955 if titulo else 1.0))
    if titulo:
        fig.suptitle(titulo, fontsize=8.5, color=TEXTO_2, y=0.995)
    _finalizar(fig, escala, (0, 0, 1, 0.90 if titulo else 0.94))
