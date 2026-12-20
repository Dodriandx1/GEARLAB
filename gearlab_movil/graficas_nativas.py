"""Gráficas dibujadas con el lienzo nativo del sistema (toga.Canvas).

No usa Matplotlib: en Android e iOS se dibuja con las primitivas gráficas del propio
sistema, lo que mantiene la aplicación ligera y rápida.
"""
from __future__ import annotations

import math

import toga
from toga.constants import BOLD, Baseline
from toga.fonts import SANS_SERIF

COLORES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
FONDO = "#ffffff"
TEXTO = "#1d2733"
TEXTO_2 = "#5b6b7d"
REJILLA = "#e3e8ee"
EJE = "#9aa6b4"


def _fuente(tam=10, negrita=False):
    return toga.Font(SANS_SERIF, tam, weight=BOLD if negrita else "normal")


def limpiar(c: toga.Canvas):
    estado = c.root_state
    estado.drawing_actions.clear()
    c.redraw()


def _rect(c, x, y, w, h, color):
    c.begin_path()
    c.rect(x, y, w, h)
    c.fill(color=color)


def _linea(c, puntos, color, ancho=1.0, guion=None):
    if len(puntos) < 2:
        return
    c.begin_path()
    c.move_to(*puntos[0])
    for p in puntos[1:]:
        c.line_to(*p)
    c.stroke(color=color, line_width=ancho, line_dash=guion or [])


def _circulo(c, x, y, r, color):
    c.begin_path()
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill(color=color)


def _texto(c, texto, x, y, color=TEXTO, tam=10, negrita=False, alinear="izq"):
    if not texto:
        return
    fuente = _fuente(tam, negrita)
    if alinear != "izq":
        ancho, _ = c.measure_text(texto, fuente)
        x -= ancho / 2 if alinear == "centro" else ancho
    c.fill_style = color
    c.fill_text(texto, x, y, font=fuente, baseline=Baseline.MIDDLE)


def marcas(minimo, maximo, n=5):
    """Valores «redondos» para las divisiones de un eje."""
    if maximo <= minimo:
        maximo = minimo + 1
    paso_bruto = (maximo - minimo) / n
    exp = 10 ** math.floor(math.log10(paso_bruto))
    paso = next(m * exp for m in (1, 2, 2.5, 5, 10) if m * exp >= paso_bruto)
    inicio = math.floor(minimo / paso) * paso
    valores = []
    v = inicio
    while v <= maximo + paso * 1e-9:
        valores.append(round(v, 10))
        v += paso
    return valores


def _formato(v):
    if abs(v) >= 1000:
        return f"{v:,.0f}".replace(",", " ")
    if abs(v - round(v)) < 1e-9:
        return f"{v:.0f}"
    return f"{v:.2f}".rstrip("0").rstrip(".") if abs(v) < 10 else f"{v:.1f}"


class _Marco:
    """Área de trazado con márgenes, escalas y ejes."""

    def __init__(self, c, ancho, alto, titulo, subtitulo, xmin, xmax, ymin, ymax, xlab, ylab,
                 leyenda=None, marcas_x=True):
        self.c = c
        _rect(c, 0, 0, ancho, alto, FONDO)
        izq, der = 52, 14
        arriba = 58 if subtitulo else 40
        abajo = 44
        if leyenda:
            filas = math.ceil(len(leyenda) / max(1, int((ancho - 20) // 80)))
            abajo += 18 * filas
        self.x0, self.x1 = izq, max(izq + 10, ancho - der)
        self.y0, self.y1 = arriba + 8, max(arriba + 18, alto - abajo)
        ys = marcas(ymin, ymax)
        self.ymin, self.ymax = min(ys[0], ymin), max(ys[-1], ymax)
        self.xmin, self.xmax = xmin, xmax if xmax > xmin else xmin + 1
        _texto(c, titulo, 10, 14, TEXTO, 12, True)
        if subtitulo:
            _texto(c, subtitulo, 10, 32, TEXTO_2, 9)
        _texto(c, ylab, 10, self.y0 - 12, TEXTO_2, 9)
        for v in ys:
            y = self.py(v)
            _linea(c, [(self.x0, y), (self.x1, y)], REJILLA, 1)
            _texto(c, _formato(v), self.x0 - 6, y, TEXTO_2, 9, alinear="der")
        if marcas_x:
            for v in marcas(xmin, xmax, 5):
                if xmin - 1e-9 <= v <= xmax + 1e-9:
                    x = self.px(v)
                    _linea(c, [(x, self.y0), (x, self.y1)], REJILLA, 1)
                    _texto(c, _formato(v), x, self.y1 + 12, TEXTO_2, 9, alinear="centro")
        _linea(c, [(self.x0, self.y1), (self.x1, self.y1)], EJE, 1)
        _linea(c, [(self.x0, self.y0), (self.x0, self.y1)], EJE, 1)
        _texto(c, xlab, (self.x0 + self.x1) / 2, self.y1 + 30, TEXTO_2, 9, alinear="centro")
        if leyenda:
            x, y = 12, self.y1 + 48
            for nombre, color in leyenda:
                if x + 80 > ancho:
                    x, y = 12, y + 18
                _rect(c, x, y - 2, 16, 4, color)
                _texto(c, nombre, x + 21, y, TEXTO, 9)
                x += 80

    def px(self, v):
        return self.x0 + (v - self.xmin) / (self.xmax - self.xmin) * (self.x1 - self.x0)

    def py(self, v):
        return self.y1 - (v - self.ymin) / ((self.ymax - self.ymin) or 1) * (self.y1 - self.y0)


def barras(c, ancho, alto, titulo, etiquetas, series, ylab, subtitulo="", decimales=2):
    """Barras agrupadas. ``series`` = [(nombre, color, valores)]; una serie = colores por barra."""
    limpiar(c)
    todos = [v for _n, _c, vals in series for v in vals if v is not None]
    leyenda = [(n, col) for n, col, _v in series] if len(series) > 1 else None
    m = _Marco(c, ancho, alto, titulo, subtitulo, 0, len(etiquetas), 0, max(todos or [1]) * 1.12,
               "", ylab, leyenda, marcas_x=False)
    grupo = (m.x1 - m.x0) / max(1, len(etiquetas))
    ancho_b = grupo * 0.72 / max(1, len(series))
    for k, et in enumerate(etiquetas):
        _texto(c, et, m.x0 + grupo * (k + 0.5), m.y1 + 12, TEXTO_2, 9, alinear="centro")
        for j, (_n, col, vals) in enumerate(series):
            if k >= len(vals) or vals[k] is None:
                continue
            color = COLORES[k % len(COLORES)] if len(series) == 1 else col
            x = m.x0 + grupo * k + grupo * 0.14 + j * ancho_b
            y = m.py(vals[k])
            _rect(c, x, y, ancho_b - 2, m.y1 - y, color)
            if len(series) == 1 or ancho_b > 26:
                _texto(c, f"{vals[k]:.{decimales}f}", x + ancho_b / 2, y - 8, TEXTO, 8, alinear="centro")
    c.redraw()


def lineas(c, ancho, alto, titulo, series, xlab, ylab, subtitulo="", puntos=False):
    """Curvas. ``series`` = [(nombre, color, xs, ys, guion)]."""
    limpiar(c)
    xs = [x for s in series for x in s[2]]
    ys = [y for s in series for y in s[3]]
    if not xs:
        return
    ymin = min(0.0, min(ys))
    m = _Marco(c, ancho, alto, titulo, subtitulo, min(xs), max(xs), ymin, max(ys) * 1.08, xlab, ylab,
               [(s[0], s[1]) for s in series if not s[0].startswith("_")])
    for nombre, color, sx, sy, guion in series:
        pts = [(m.px(x), m.py(y)) for x, y in zip(sx, sy)]
        _linea(c, pts, color, 2.2, guion)
        if puntos:
            for x, y in pts:
                _circulo(c, x, y, 3.5, color)
    c.redraw()
