"""Informe completo en PDF (portada, datos, resultados, 8 gráficas, validación y análisis).

Solo usa Matplotlib (ya es dependencia): cada página es una figura A4 apaisada.
"""
from __future__ import annotations

import textwrap
from datetime import date
from pathlib import Path

from . import graficas

A4 = (11.69, 8.27)
AZUL = "#10243B"
GRIS = "#5b6676"


def _f(x, d=2):
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:,.{d}f}".replace(",", " ")
    return str(x)


class _Documento:
    def __init__(self, pdf, pie: str):
        self.pdf, self.pie, self.n = pdf, pie, 0

    def pagina(self, titulo: str | None = None):
        from matplotlib.figure import Figure
        fig = Figure(figsize=A4)
        if titulo:
            fig.text(0.05, 0.94, titulo, fontsize=17, weight="bold", color=AZUL, va="top")
            fig.add_artist(_linea(fig, 0.905))
        return fig

    def guardar(self, fig):
        self.n += 1
        fig.text(0.05, 0.025, self.pie, fontsize=8, color=GRIS)
        fig.text(0.95, 0.025, f"Página {self.n}", fontsize=8, color=GRIS, ha="right")
        self.pdf.savefig(fig)


def _linea(fig, y):
    from matplotlib.lines import Line2D
    return Line2D([0.05, 0.95], [y, y], transform=fig.transFigure, color=AZUL, linewidth=1.2)


def _tabla(fig, rect, encabezado, filas, anchos=None, fuente=8.5, colores=None):
    ax = fig.add_axes(rect)
    ax.axis("off")
    # bbox: la tabla ocupa exactamente el rectángulo pedido (sin desbordarse sobre los títulos).
    t = ax.table(cellText=filas, colLabels=encabezado, colWidths=anchos, bbox=[0, 0, 1, 1], cellLoc="center")
    t.auto_set_font_size(False)
    t.set_fontsize(fuente)
    for (fila, col), celda in t.get_celld().items():
        celda.set_edgecolor("#c9d3df")
        if fila == 0:
            celda.set_facecolor(AZUL)
            celda.set_text_props(color="white", weight="bold")
        elif colores and colores.get(fila - 1):
            celda.set_facecolor(colores[fila - 1])
        elif fila % 2 == 0:
            celda.set_facecolor("#f2f6fa")
    return t


def _texto(fig, x, y, lineas, tam=10, interlinea=0.032, **kw):
    for linea in lineas:
        fig.text(x, y, linea, fontsize=tam, va="top", **kw)
        y -= interlinea
    return y


def _portada(doc, proyecto, cajas, version):
    fig = doc.pagina()
    from matplotlib.patches import Rectangle
    fig.patches.append(Rectangle((0, 0.62), 1, 0.38, transform=fig.transFigure, color=AZUL, zorder=-1))
    fig.text(0.07, 0.86, "GEARLAB", fontsize=34, weight="bold", color="white")
    titulo = textwrap.wrap(proyecto.get("titulo", ""), 60)
    _texto(fig, 0.07, 0.79, titulo, tam=17, interlinea=0.045, color="white")
    datos = [("Institución", proyecto.get("institucion", "")), ("Curso", proyecto.get("curso", "")),
             ("Autor", ", ".join(proyecto.get("autores", []))), ("Docente", proyecto.get("docente", "")),
             ("Fecha", date.today().strftime("%d/%m/%Y")), ("Versión del software", version)]
    y = 0.53
    for etiqueta, valor in datos:
        if valor:
            fig.text(0.07, y, etiqueta, fontsize=11, color=GRIS, va="top")
            fig.text(0.30, y, valor, fontsize=12, weight="bold", color=AZUL, va="top")
            y -= 0.05
    y -= 0.03
    fig.text(0.07, y, "Cajas analizadas", fontsize=11, color=GRIS, va="top")
    for j, c in enumerate(cajas):
        aviso = "   (datos de ejemplo — no verificados)" if c.get("datos_ejemplo") else ""
        fig.text(0.30, y, f"{j + 1}. {c.get('nombre', '')}{aviso}", fontsize=10.5, color=AZUL, va="top")
        y -= 0.035
    doc.guardar(fig)


def _pagina_caja(doc, j, caja, res):
    from .exportar import filas_parametros
    fig = doc.pagina(f"Caja {j + 1}: {caja.get('nombre', '')}")
    y = 0.88
    if caja.get("datos_ejemplo"):
        fig.text(0.05, y, "⚠ Datos de ejemplo — no verificados con una fuente técnica oficial.",
                 fontsize=10, color="#b3261e", weight="bold", va="top")
        y -= 0.035
    v = caja.get("vehiculo") or {}
    vehiculo = " · ".join(x for x in (v.get("marca"), v.get("modelo"), str(v.get("anio") or ""), v.get("motor"),
                                       v.get("codigo_transmision")) if x)
    info = [("Vehículo", vehiculo or "—"), ("Fuente", caja.get("fuente") or "—"),
            ("Página", str(caja.get("pagina") or "—")), ("Procedencia", caja.get("procedencia") or "—")]
    for etiqueta, valor in info:
        fig.text(0.05, y, etiqueta, fontsize=9, color=GRIS, va="top")
        y = _texto(fig, 0.16, y, textwrap.wrap(valor, 130) or ["—"], tam=9, interlinea=0.027)
    supuestos = caja.get("supuestos") or []
    if supuestos:
        fig.text(0.05, y, "Supuestos", fontsize=9, color=GRIS, va="top")
        lineas = [ln for s in supuestos for ln in textwrap.wrap("• " + s, 130)]
        y = _texto(fig, 0.16, y, lineas[:4], tam=9, interlinea=0.027)
    y -= 0.01
    params = [[k, (_f(val, 0) if float(val).is_integer() else _f(val, 4)) if isinstance(val, (int, float))
               else str(val)] for k, val in filas_parametros(res)[1:]]
    mitad = (len(params) + 1) // 2
    alto = 0.032 * (mitad + 1)
    _tabla(fig, [0.05, y - alto, 0.43, alto], ["Parámetro", "Valor"], params[:mitad], [0.62, 0.38])
    _tabla(fig, [0.52, y - alto, 0.43, alto], ["Parámetro", "Valor"], params[mitad:], [0.5, 0.5])
    y -= alto + 0.05
    fig.text(0.05, y, "Resultados por marcha (régimen de referencia)", fontsize=11, weight="bold", color=AZUL)
    enc = ["Marcha", "i caja", "i total", "n salida\n[rpm]", "v @ n_ref\n[km/h]", "v máx\n[km/h]",
           "T eje real\n[N·m]", "F tracción\n[N]", "φ", "Caída\n[rpm]"]
    todas = res.marchas + ([res.reversa] if res.reversa else [])
    filas = [[m.marcha, _f(m.i_caja, 4), _f(m.i_total, 4), _f(m.n_salida_ref, 1), _f(m.v_ref, 2),
              _f(m.v_max, 2), _f(m.t_rueda_real, 1), _f(m.fuerza_real, 0), _f(m.escalonamiento, 3),
              _f(m.caida_rpm, 0)] for m in todas]
    alto = min(y - 0.08, 0.042 * (len(filas) + 1.5))
    _tabla(fig, [0.05, y - 0.02 - alto, 0.90, alto], enc, filas)
    doc.guardar(fig)


def _graficas_caja(doc, res):
    for n in range(len(graficas.GRAFICAS)):
        fig = doc.pagina()
        graficas.dibujar(fig, n, res)
        fig.subplots_adjust(bottom=0.12, top=0.88)
        doc.guardar(fig)


def _validacion(doc, cajas, validaciones):
    for j, (caja, filas) in enumerate(zip(cajas, validaciones, strict=True)):
        fig = doc.pagina(f"Validación analítica — Caja {j + 1}")
        cumplen = sum(f["cumple"] for f in filas)
        maximo = max((f["error"] for f in filas), default=0.0)
        fig.text(0.05, 0.88, f"Cálculo a mano con las ecuaciones del modelo frente al software. "
                 f"Cumplen {cumplen}/{len(filas)} valores (error ≤ 1 %). Error máximo: {maximo:.6f} %.",
                 fontsize=10, va="top")
        enc = ["Marcha", "Magnitud", "Unidad", "Analítico", "Software", "Error [%]", "Estado"]
        datos = [[f["marcha"], f["magnitud"], f["unidad"], _f(f["analitico"], 4), _f(f["software"], 4),
                  f"{f['error']:.6f}", "Cumple" if f["cumple"] else "No cumple"] for f in filas]
        colores = {i: ("#e6f4ea" if f["cumple"] else "#fde7e9") for i, f in enumerate(filas)}
        alto = min(0.78, 0.042 * (len(datos) + 1))
        _tabla(fig, [0.05, 0.84 - alto, 0.90, alto], enc, datos,
               [0.09, 0.30, 0.08, 0.14, 0.14, 0.13, 0.12], colores=colores)
        doc.guardar(fig)


def _analisis(doc, texto):
    lineas = []
    for ln in texto.splitlines():
        lineas += textwrap.wrap(ln, 125, subsequent_indent="    ") or [""]
    por_pagina = 46
    for k in range(0, len(lineas), por_pagina):
        fig = doc.pagina("Análisis comparativo — respuestas a las 10 preguntas" + (" (cont.)" if k else ""))
        _texto(fig, 0.05, 0.88, lineas[k:k + por_pagina], tam=8.3, interlinea=0.0172, family="monospace")
        doc.guardar(fig)


def generar(ruta: Path, proyecto: dict, cajas: list, resultados: list, validaciones: list,
            analisis_txt: str = "", comparacion: dict | None = None, version: str = "") -> Path:
    """``cajas`` y ``resultados`` van en el mismo orden; ``validaciones`` es la salida de validacion.validar."""
    from matplotlib.backends.backend_pdf import PdfPages

    ruta = Path(ruta)
    pie = f"GEARLAB v{version} · {', '.join(proyecto.get('autores', []))} · {proyecto.get('institucion', '')}"
    with graficas.tema_claro(), PdfPages(ruta) as pdf:
        info = pdf.infodict()
        info["Title"] = proyecto.get("titulo", "Informe GEARLAB")
        info["Author"] = ", ".join(proyecto.get("autores", []))
        doc = _Documento(pdf, pie)
        _portada(doc, proyecto, cajas, version)
        for j, (caja, res) in enumerate(zip(cajas, resultados, strict=True)):
            _pagina_caja(doc, j, caja, res)
            _graficas_caja(doc, res)
        if comparacion:
            for n in range(len(graficas.GRAFICAS_COMPARACION)):
                fig = doc.pagina()
                graficas.dibujar_comparacion(fig, n, comparacion["resultados"], comparacion.get("titulo", ""))
                fig.subplots_adjust(bottom=0.12)
                doc.guardar(fig)
        _validacion(doc, cajas, validaciones)
        if analisis_txt:
            _analisis(doc, analisis_txt)
    return ruta
