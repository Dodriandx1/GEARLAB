"""GEARLAB móvil — aplicación nativa (Android / iOS) para analizar tres cajas de cambios.

La interfaz usa los controles nativos del sistema (Toga) y los cálculos son los mismos
de la versión de escritorio (``cajas_app.modelo``, ``cajas_app.hoja``, ``cajas_app.analisis``).
"""
from __future__ import annotations

import copy
import json
import re
import textwrap

import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW

from cajas_app import analisis, datos, hoja
from cajas_app.datos import parametros_desde_caja
from cajas_app.modelo import calcular, curvas, diagrama_sierra, validar_parametros

from . import graficas_nativas as gn

# (grupo, clave, etiqueta, paso del teclado numérico)
CAMPOS = [
    ("motor", "rpm_min", "Régimen mínimo [rpm]", 1),
    ("motor", "rpm_max", "Régimen máximo [rpm]", 1),
    ("motor", "rpm_ref", "Régimen de referencia [rpm]", 1),
    ("motor", "rpm_cambio", "Régimen de cambio [rpm]", 1),
    ("motor", "torque_max", "Torque máximo [N·m]", 0.1),
    ("neumatico", "ancho", "Ancho del neumático [mm]", 1),
    ("neumatico", "perfil", "Perfil H/B [%]", 1),
    ("neumatico", "rin", "Rin [pulg]", 0.5),
    ("neumatico", "factor_rodadura", "Factor R dinámico [-]", 0.001),
    ("eficiencia", "caja", "Eficiencia de la caja η_c", 0.001),
    ("eficiencia", "diferencial", "Eficiencia grupo final η_d", 0.001),
]

GRAFICAS = [
    "1. Relación por marcha",
    "2. Velocidad vs. régimen",
    "3. Torque eje vs. régimen",
    "4. Torque vs. velocidad",
    "5. Dientes de sierra",
    "6. Velocidad máx. por marcha",
    "7. Torque rueda por marcha",
]
GRAFICAS_COMP = [
    "8a. Relaciones de transmisión",
    "8b. Velocidad máx. por marcha",
    "8c. Torque rueda por marcha",
    "8d. Escalonamiento φ",
    "8e. Dientes de sierra",
]

MARGEN = 10

# Paleta (la misma familia de colores que la versión de escritorio).
AZUL = "#10243b"
AZUL_2 = "#1d3a5c"
TURQUESA = "#0f9d8a"
FONDO = "#edf2f8"
TARJETA = "#ffffff"
TEXTO = "#24364b"
TEXTO_2 = "#5b6b7d"
ROJO = "#c62828"

MIN_MARCHAS, MAX_MARCHAS = 2, 10


def _fila(*hijos, **estilo):
    return toga.Box(children=list(hijos), style=Pack(direction=ROW, margin_bottom=6, **estilo))


def envolver(texto: str, ancho: int = 42) -> str:
    """Parte un texto en líneas cortas: en Android las etiquetas no se ajustan solas al ancho."""
    return "\n".join(textwrap.fill(p, ancho) if p else "" for p in (texto or "").split("\n"))


def texto_relacion(g: dict | None) -> str:
    """Texto editable de una marcha: «31:41 13:46» si hay dientes, o la relación («4.68»)."""
    if not g:
        return ""
    if g.get("pares"):
        return " ".join(f"{int(a)}:{int(b)}" for a, b in g["pares"])
    return f"{float(g.get('relacion', 1)):.4f}".rstrip("0").rstrip(".")


def leer_relacion(texto: str, nombre: str = "") -> tuple[list, float]:
    """Interpreta lo escrito para una marcha.

    «31:41 13:46» -> pares de dientes (conductor:conducido) y su relación (41/31 · 46/13).
    «4.68» o «4,68» -> relación directa, sin dientes.
    """
    fichas = [f for f in re.split(r"[\s;·]+", (texto or "").strip()) if f]
    quien = f"{nombre}: " if nombre else ""
    if not fichas:
        raise ValueError(f"{quien}escriba la relación o los dientes (p. ej. 31:41 13:46).")
    if any(":" in f for f in fichas):
        pares, rel = [], 1.0
        for f in fichas:
            partes = f.split(":")
            if len(partes) != 2 or not all(x.isdigit() and int(x) > 0 for x in partes):
                raise ValueError(f"{quien}«{f}» no es un par de dientes válido (use conductor:conducido).")
            a, b = int(partes[0]), int(partes[1])
            pares.append([a, b])
            rel *= b / a
        return pares, rel
    if len(fichas) != 1:
        raise ValueError(f"{quien}escriba un solo número o pares de dientes con «:».")
    try:
        rel = float(fichas[0].replace(",", "."))
    except ValueError:
        raise ValueError(f"{quien}«{fichas[0]}» no es un número.") from None
    if rel <= 0:
        raise ValueError(f"{quien}la relación debe ser mayor que cero.")
    return [], rel


def _tarjeta(titulo, *hijos, subtitulo=None):
    """Bloque blanco con título, sobre el fondo gris azulado."""
    cabeza = [toga.Label(titulo, style=Pack(font_weight="bold", font_size=14, color=AZUL,
                                            background_color=TARJETA, margin=(12, 14, 2, 14)))]
    if subtitulo:
        cabeza.append(toga.Label(subtitulo, style=Pack(font_size=9, color=TEXTO_2, background_color=TARJETA,
                                                       margin=(0, 14, 4, 14))))
    cuerpo = toga.Box(children=list(hijos), style=Pack(direction=COLUMN, background_color=TARJETA,
                                                       margin=(6, 14, 12, 14)))
    return toga.Box(children=cabeza + [cuerpo], style=Pack(direction=COLUMN, background_color=TARJETA,
                                                         margin=(0, MARGEN, MARGEN, MARGEN)))


def _indicador(fondo, color_valor, color_etiqueta):
    """Cifra destacada con su etiqueta debajo; devuelve (caja, etiqueta_valor, etiqueta_texto)."""
    valor = toga.Label("—", style=Pack(font_weight="bold", font_size=16, color=color_valor,
                                       background_color=fondo, text_align="center", margin=(8, 4, 0, 4)))
    texto = toga.Label("", style=Pack(font_size=9, color=color_etiqueta, background_color=fondo,
                                      text_align="center", margin=(0, 4, 8, 4)))
    caja = toga.Box(children=[valor, texto], style=Pack(direction=COLUMN, flex=1, background_color=fondo,
                                                         margin=(0, 3)))
    return caja, valor, texto


def _ficha(titulo, destacado, detalle, cifras):
    """Tarjeta de una marcha: título, valor destacado, detalle y cifras en dos columnas."""
    cab = toga.Box(children=[
        toga.Label(titulo, style=Pack(flex=1, font_weight="bold", font_size=15, color=AZUL,
                                      background_color=TARJETA)),
        toga.Label(destacado, style=Pack(font_weight="bold", font_size=13, color=TURQUESA,
                                         background_color=TARJETA)),
    ], style=Pack(direction=ROW, background_color=TARJETA, margin=(10, 14, 2, 14)))
    hijos = [cab]
    if detalle:
        hijos.append(toga.Label(envolver(detalle, 46), style=Pack(font_size=10, color=TEXTO_2, background_color=TARJETA,
                                                    margin=(0, 14, 4, 14))))
    for k in range(0, len(cifras), 2):
        celdas = []
        for valor, texto in cifras[k:k + 2]:
            celdas.append(toga.Box(children=[
                toga.Label(valor, style=Pack(font_weight="bold", font_size=13, color=TEXTO,
                                             background_color=TARJETA)),
                toga.Label(texto, style=Pack(font_size=9, color=TEXTO_2, background_color=TARJETA)),
            ], style=Pack(direction=COLUMN, flex=1, background_color=TARJETA)))
        if len(celdas) == 1:
            celdas.append(toga.Box(style=Pack(flex=1, background_color=TARJETA)))
        hijos.append(toga.Box(children=celdas, style=Pack(direction=ROW, background_color=TARJETA,
                                                          margin=(4, 14, 4, 14))))
    hijos.append(toga.Box(style=Pack(height=8, background_color=TARJETA)))
    return toga.Box(children=hijos, style=Pack(direction=COLUMN, background_color=TARJETA,
                                               margin=(0, MARGEN, 8, MARGEN)))


def _boton(texto, accion, principal=True, **estilo):
    colores = {"background_color": TURQUESA, "color": "#ffffff"} if principal else \
        {"background_color": "#dce7f2", "color": AZUL}
    return toga.Button(texto, on_press=accion, style=Pack(font_weight="bold", **colores, **estilo))


def _corto(nombre, n=26):
    """Nombre recortado para que la lista desplegable quepa en un teléfono."""
    return nombre if len(nombre) <= n else nombre[:n - 1].rstrip() + "…"


class GearlabMovil(toga.App):
    def startup(self):
        self.predeterminados = datos.cargar_predeterminados()
        self.datos = copy.deepcopy(self.predeterminados)
        self._cargar_guardados()
        self.idx = 0
        self.res = None
        self.entradas = {}

        self.pestanas = toga.OptionContainer(
            content=[
                ("Caja", self._pestana_caja(), toga.Icon("resources/tab_caja")),
                ("Resultados", self._pestana_resultados(), toga.Icon("resources/tab_resultados")),
                ("Gráficas", self._pestana_graficas(), toga.Icon("resources/tab_graficas")),
                ("Comparar", self._pestana_comparar(), toga.Icon("resources/tab_comparar")),
                ("Hoja", self._pestana_hoja(), toga.Icon("resources/tab_hoja")),
            ],
            on_select=self._al_cambiar_pestana,
            style=Pack(flex=1),
        )
        self.main_window = toga.MainWindow(title="GEARLAB")
        self.main_window.content = self.pestanas
        self._mostrar_caja()
        self.calcular()
        self.main_window.show()

    # ------------------------------------------------------------ datos
    def _archivo(self):
        return self.paths.data / "cajas_movil.json"

    def _cargar_guardados(self):
        try:
            with open(self._archivo(), encoding="utf-8") as f:
                cajas = json.load(f)
            if isinstance(cajas, list) and len(cajas) == len(self.datos["cajas"]):
                self.datos["cajas"] = cajas
        except (OSError, ValueError):
            pass

    def _guardar(self):
        try:
            self._archivo().parent.mkdir(parents=True, exist_ok=True)
            with open(self._archivo(), "w", encoding="utf-8") as f:
                json.dump(self.datos["cajas"], f, ensure_ascii=False)
        except OSError:
            pass

    @property
    def caja(self):
        return self.datos["cajas"][self.idx]

    # ---------------------------------------------------------- pestañas
    def _pestana_caja(self):
        # Encabezado con las cifras clave de la caja elegida.
        self.lbl_cab_nombre = toga.Label("", style=Pack(font_size=10, color="#a9bfd8", background_color=AZUL,
                                                        margin=(0, 16, 10, 16)))
        indicadores, self.kpi = [], []
        for _ in range(3):
            caja_i, valor, texto = _indicador(AZUL_2, "#ffffff", "#a9bfd8")
            indicadores.append(caja_i)
            self.kpi.append((valor, texto))
        cabecera = toga.Box(children=[
            toga.Label("GEARLAB", style=Pack(font_weight="bold", font_size=22, color="#ffffff",
                                             background_color=AZUL, margin=(16, 16, 0, 16))),
            toga.Label("Análisis de relaciones de transmisión", style=Pack(font_size=11, color="#7fe3d6",
                                                                           background_color=AZUL,
                                                                           margin=(0, 16, 4, 16))),
            self.lbl_cab_nombre,
            toga.Box(children=indicadores, style=Pack(direction=ROW, background_color=AZUL,
                                                      margin=(0, 13, 16, 13))),
        ], style=Pack(direction=COLUMN, background_color=AZUL, margin_bottom=MARGEN))

        self.sel_caja = toga.Selection(items=[_corto(c["nombre"]) for c in self.datos["cajas"]],
                                       on_change=self._cambiar_caja, style=Pack(margin_bottom=4))
        self.lbl_info = toga.Label("", style=Pack(font_size=10, color=TEXTO_2, background_color=TARJETA))
        t_caja = _tarjeta("Caja de cambios", self.sel_caja, self.lbl_info)

        # Editor de relaciones: una fila por marcha, más la reversa y el diferencial.
        self.box_marchas = toga.Box(style=Pack(direction=COLUMN, background_color=TARJETA))
        self.filas_marchas = []
        self.ent_rev, self.lbl_rev = self._fila_relacion("R", self.box_extra_rev())
        self.ent_dif, self.lbl_dif = self._fila_relacion("Dif.", self.box_extra_dif)
        t_rel = _tarjeta(
            "Relaciones de la caja",
            self.box_marchas,
            _fila(_boton("+ Marcha", self._agregar_marcha, False, flex=1, margin_right=6),
                  _boton("− Marcha", self._quitar_marcha, False, flex=1), margin_top=4),
            toga.Label("Marcha atrás (vacío = sin reversa)", style=Pack(font_size=10, color=TEXTO_2,
                                                                         background_color=TARJETA,
                                                                         margin_top=8)),
            self.box_rev,
            toga.Label("Grupo final (diferencial)", style=Pack(font_size=10, color=TEXTO_2,
                                                               background_color=TARJETA, margin_top=4)),
            self.box_extra_dif,
            subtitulo="Dientes conductor:conducido de cada par\n(p. ej. 31:41 13:46) o la relación\n"
                      "directa (1 = marcha directa).")

        tarjetas = {}
        nombres_grupo = {"motor": "Motor", "neumatico": "Neumático", "eficiencia": "Eficiencia mecánica"}
        for grupo, clave, etiqueta, paso in CAMPOS:
            entrada = toga.NumberInput(step=paso, min=0, style=Pack(width=120))
            self.entradas[(grupo, clave)] = entrada
            tarjetas.setdefault(grupo, []).append(
                _fila(toga.Label(etiqueta, style=Pack(flex=1, margin_top=10, color=TEXTO,
                                                      background_color=TARJETA)),
                      entrada, background_color=TARJETA))

        self.lbl_estado = toga.Label("", style=Pack(font_size=10, color=ROJO, margin=(0, 16, 6, 16)))
        acciones = _fila(_boton("Calcular", self.calcular, True, flex=1, margin_right=6, height=48),
                         _boton("Restablecer", self._restablecer, False, flex=1, height=48),
                         margin=(0, MARGEN, 4, MARGEN))

        cont = toga.Box(style=Pack(direction=COLUMN, background_color=FONDO))
        cont.add(cabecera, t_caja, t_rel)
        for grupo in ("motor", "neumatico", "eficiencia"):
            cont.add(_tarjeta(nombres_grupo[grupo], *tarjetas[grupo]))
        cont.add(self.lbl_estado, acciones,
                 toga.Label("Los datos se guardan en el teléfono al calcular.",
                            style=Pack(font_size=9, color=TEXTO_2, margin=(0, 16, 12, 16))))
        # Android admite como máximo 5 pestañas: «Acerca de» va al final de esta.
        cont.add(_tarjeta("Acerca de", self._pestana_acerca()))
        return toga.ScrollContainer(content=cont, horizontal=False)

    def box_extra_rev(self):
        self.box_rev = toga.Box(style=Pack(direction=COLUMN, background_color=TARJETA))
        self.box_extra_dif = toga.Box(style=Pack(direction=COLUMN, background_color=TARJETA))
        return self.box_rev

    def _fila_relacion(self, nombre, contenedor):
        """Fila «nombre | texto editable | relación resultante» dentro de ``contenedor``."""
        resultado = toga.Label("", style=Pack(width=74, font_weight="bold", color=TURQUESA,
                                              background_color=TARJETA, text_align="right", margin_top=10))
        entrada = toga.TextInput(on_change=lambda w: self._mostrar_relacion(w, resultado),
                                 style=Pack(flex=1, margin=(0, 6)))
        contenedor.add(_fila(toga.Label(nombre, style=Pack(width=40, font_weight="bold", color=AZUL,
                                                           background_color=TARJETA, margin_top=10)),
                             entrada, resultado, background_color=TARJETA))
        return entrada, resultado

    @staticmethod
    def _mostrar_relacion(entrada, etiqueta):
        if not (entrada.value or "").strip():
            etiqueta.text, etiqueta.style.color = "—", TEXTO_2
            return
        try:
            _, rel = leer_relacion(entrada.value)
            etiqueta.text, etiqueta.style.color = f"{rel:.4f}", TURQUESA
        except ValueError:
            etiqueta.text, etiqueta.style.color = "error", ROJO

    def _poner_marchas(self, textos):
        """Reconstruye las filas de marchas con los textos dados."""
        self.box_marchas.clear()
        self.filas_marchas = []
        for k, texto in enumerate(textos):
            entrada, etiqueta = self._fila_relacion(f"{k + 1}.ª", self.box_marchas)
            entrada.value = texto
            self._mostrar_relacion(entrada, etiqueta)
            self.filas_marchas.append((entrada, etiqueta))

    def _agregar_marcha(self, widget, **kw):
        textos = [e.value for e, _ in self.filas_marchas]
        if len(textos) >= MAX_MARCHAS:
            self.lbl_estado.text = f"Máximo {MAX_MARCHAS} marchas."
            return
        try:
            _, ultima = leer_relacion(textos[-1]) if textos else ([], 1.0)
        except ValueError:
            ultima = 1.0
        self._poner_marchas(textos + [f"{ultima * 0.8:.3f}"])

    def _quitar_marcha(self, widget, **kw):
        textos = [e.value for e, _ in self.filas_marchas]
        if len(textos) <= MIN_MARCHAS:
            self.lbl_estado.text = f"Mínimo {MIN_MARCHAS} marchas."
            return
        self._poner_marchas(textos[:-1])

    def _pestana_resultados(self):
        indicadores, self.kpi_res = [], []
        for _ in range(3):
            caja_i, valor, texto = _indicador(TARJETA, TURQUESA, TEXTO_2)
            indicadores.append(caja_i)
            self.kpi_res.append((valor, texto))
        fila_kpi = toga.Box(children=indicadores, style=Pack(direction=ROW, margin=(MARGEN, 7, 0, 7)))
        self.lbl_resumen = toga.Label("", style=Pack(font_size=10, color=TEXTO_2, margin=MARGEN))
        self.box_res = toga.Box(style=Pack(direction=COLUMN, background_color=FONDO))
        self.filas_res = []
        cont = toga.Box(children=[fila_kpi, self.lbl_resumen, self.box_res,
                                  toga.Box(style=Pack(height=16, background_color=FONDO))],
                        style=Pack(direction=COLUMN, background_color=FONDO))
        return toga.ScrollContainer(content=cont, horizontal=False)

    def _pestana_graficas(self):
        self.sel_graf = toga.Selection(items=GRAFICAS, on_change=lambda w: self.dibujar(),
                                       style=Pack(margin=MARGEN))
        self.lienzo = toga.Canvas(on_resize=lambda w, width, height, **k: self.dibujar(),
                                  style=Pack(flex=1, margin=(0, MARGEN, MARGEN, MARGEN)))
        return toga.Box(children=[self.sel_graf, self.lienzo],
                        style=Pack(direction=COLUMN, flex=1, background_color=FONDO))

    def _pestana_comparar(self):
        self.modo_comunes = toga.Switch("Condiciones equivalentes",
                                        value=True, on_change=lambda w: self.comparar(),
                                        style=Pack(margin=(MARGEN, MARGEN, 4, MARGEN)))
        self.sel_comp = toga.Selection(items=GRAFICAS_COMP, on_change=lambda w: self._dibujar_comp(),
                                       style=Pack(margin=(0, MARGEN, 4, MARGEN)))
        self.box_comp = toga.Box(style=Pack(direction=COLUMN, background_color=FONDO))
        self.lienzo_comp = toga.Canvas(on_resize=lambda w, width, height, **k: self._dibujar_comp(),
                                       style=Pack(height=340, margin=(0, MARGEN, 4, MARGEN)))
        self.txt_informe = toga.MultilineTextInput(readonly=True, style=Pack(height=420, font_size=9,
                                                                            margin=(0, MARGEN, MARGEN, MARGEN)))
        cont = toga.Box(children=[self.modo_comunes, self.box_comp, self.sel_comp, self.lienzo_comp,
                                  toga.Label("Análisis comparativo", style=Pack(
                                      font_weight="bold", font_size=14, color=AZUL, margin=(8, 14, 6, 14))),
                                  self.txt_informe],
                        style=Pack(direction=COLUMN, background_color=FONDO))
        self.res_comp = []
        return toga.ScrollContainer(content=cont, horizontal=False)

    def _pestana_hoja(self):
        self.in_h_rpm = toga.NumberInput(step=1, min=1, on_change=lambda w: self.calcular_hoja(),
                                         style=Pack(flex=1, margin_right=6))
        self.in_h_par = toga.NumberInput(step=0.1, min=0.1, on_change=lambda w: self.calcular_hoja(),
                                         style=Pack(flex=1))
        entradas = _tarjeta(
            "Hoja de cálculo",
            _fila(toga.Label("RPM del motor", style=Pack(flex=1, color=TEXTO, background_color=TARJETA)),
                  toga.Label("Par motor [N·m]", style=Pack(flex=1, color=TEXTO, background_color=TARJETA)),
                  background_color=TARJETA),
            _fila(self.in_h_rpm, self.in_h_par, background_color=TARJETA),
            _boton("Guardar valores", self.calcular_hoja, True, height=46),
            subtitulo="Procedimiento de la hoja del docente.\nSe recalcula al escribir.")
        self.lbl_hoja_estado = toga.Label("", style=Pack(font_size=10, color=ROJO, margin=(0, 16, 6, 16)))
        self.box_hoja = toga.Box(style=Pack(direction=COLUMN, background_color=FONDO))
        self.filas_hoja = []
        cont = toga.Box(children=[toga.Box(style=Pack(height=MARGEN, background_color=FONDO)), entradas,
                                  self.lbl_hoja_estado, self.box_hoja,
                                  toga.Box(style=Pack(height=16, background_color=FONDO))],
                        style=Pack(direction=COLUMN, background_color=FONDO))
        return toga.ScrollContainer(content=cont, horizontal=False)

    def _pestana_acerca(self):
        p = self.datos["proyecto"]
        textos = [
            (p.get("titulo", "GEARLAB"), 12, "bold"),
            (f"Autor: {', '.join(p.get('autores', []))}", 11, "normal"),
            (f"Institución: {p.get('institucion', '')}", 11, "normal"),
            (f"Curso: {p.get('curso', '')}", 11, "normal"),
            (f"Docente: {p.get('docente', '')}", 11, "normal"),
            ("", 8, "normal"),
            ("Aplicación nativa para Android e iOS. Usa el mismo motor de cálculo en Python que la "
             "versión de escritorio (Windows, macOS y Linux).", 10, "normal"),
            ("Velocidad: v = 0.377 · r · n / i_total  ·  Hoja: Vv = 2π · R_din · n · 6×10⁻⁵ / i_total", 10, "normal"),
            ("Torque en la rueda: T = T_motor · i_total · η_caja · η_dif", 10, "normal"),
        ]
        caja = toga.Box(style=Pack(direction=COLUMN, background_color=TARJETA))
        for texto, tam, peso in textos:
            if texto:
                caja.add(toga.Label(envolver(texto, 44), style=Pack(font_size=tam, font_weight=peso, color=TEXTO,
                                                      background_color=TARJETA, margin_bottom=6)))
        return caja

    # ----------------------------------------------------------- acciones
    def _al_cambiar_pestana(self, widget, **kw):
        try:
            actual = widget.current_tab.text if widget.current_tab else ""
        except Exception:  # noqa: BLE001 - algunos backends no exponen la pestaña aún
            return
        if actual == "Gráficas":
            self.dibujar()
        elif actual == "Comparar":
            self._dibujar_comp()

    def _cambiar_caja(self, widget, **kw):
        if widget.value is None:
            return
        idx = [_corto(c["nombre"]) for c in self.datos["cajas"]].index(widget.value)
        if idx != self.idx:
            self.idx = idx
            self._mostrar_caja()
            self.calcular()

    def _mostrar_caja(self):
        c = self.caja
        if self.sel_caja.value != _corto(c["nombre"]):
            self.sel_caja.value = _corto(c["nombre"])
        v = c.get("vehiculo", {})
        info = " · ".join(str(x) for x in (v.get("marca"), v.get("modelo"), v.get("anio")) if x)
        if c.get("datos_ejemplo"):
            info += ("\n" if info else "") + "⚠ Datos de ejemplo, no verificados."
        self.lbl_info.text = envolver(info, 44)
        self.lbl_cab_nombre.text = _corto(c["nombre"], 44)
        self._poner_marchas([texto_relacion(g) for g in c["marchas"]])
        self.ent_rev.value = texto_relacion(c.get("reversa"))
        self.ent_dif.value = texto_relacion(c["diferencial"])
        self._mostrar_relacion(self.ent_rev, self.lbl_rev)
        self._mostrar_relacion(self.ent_dif, self.lbl_dif)
        for (grupo, clave), entrada in self.entradas.items():
            entrada.value = round(float(c[grupo].get(clave, 0)), 4)
        rpm, par = hoja.valores_por_defecto(c)
        self.in_h_rpm.value = rpm
        self.in_h_par.value = par

    def _leer_formulario(self):
        c = copy.deepcopy(self.caja)
        for (grupo, clave), entrada in self.entradas.items():
            if entrada.value is None or float(entrada.value) <= 0:
                raise ValueError("Complete todos los campos con valores mayores que cero.")
            x = float(entrada.value)
            if grupo == "eficiencia" and x > 1:
                raise ValueError("Las eficiencias deben estar entre 0 y 1.")
            c[grupo][clave] = x
        c["motor"]["curva_torque"] = []   # en el móvil se usa torque constante

        cambio_dientes = False

        def actualizar(original, texto, nombre):
            nonlocal cambio_dientes
            pares, rel = leer_relacion(texto, nombre)
            g = copy.deepcopy(original) if original else {}
            if [list(map(int, x)) for x in (g.get("pares") or [])] != pares:
                cambio_dientes = True
                g.pop("z", None)
            g["pares"], g["relacion"] = pares, round(rel, 6)
            return g

        originales = c["marchas"]
        c["marchas"] = []
        for k, (entrada, _) in enumerate(self.filas_marchas):
            g = actualizar(originales[k] if k < len(originales) else None, entrada.value, f"{k + 1}.ª")
            g["nombre"] = f"{k + 1}.ª"
            c["marchas"].append(g)
        if len(c["marchas"]) != len(originales):
            cambio_dientes = True
        if (self.ent_rev.value or "").strip():
            c["reversa"] = actualizar(c.get("reversa"), self.ent_rev.value, "Marcha atrás")
        else:
            c["reversa"] = None
        c["diferencial"] = actualizar(c["diferencial"], self.ent_dif.value, "Diferencial")
        if cambio_dientes:
            hoja.olvidar_numeracion(c)   # la tabla Z1…Zn ya no corresponde a los pares escritos
        return c

    def calcular(self, widget=None, **kw):
        try:
            c = self._leer_formulario()
        except ValueError as e:
            self.lbl_estado.text = envolver(str(e))
            return
        p = parametros_desde_caja(c)
        errores, avisos = validar_parametros(p)
        if errores:
            self.lbl_estado.text = envolver(errores[0])
            return
        self.lbl_estado.text = envolver(" ".join(avisos))
        if widget is not None or c != self.caja:
            self.datos["cajas"][self.idx] = c
            self._guardar()
        self.res = calcular(p)
        self._llenar_resultados()
        self.dibujar()
        # Se calculan ya todas las pestañas: en Android el evento de cambio de
        # pestaña no es fiable para cálculos diferidos.
        self.comparar()
        self.calcular_hoja()
        if widget is not None:
            self.pestanas.current_tab = "Resultados"

    def _restablecer(self, widget, **kw):
        self.datos["cajas"][self.idx] = copy.deepcopy(self.predeterminados["cajas"][self.idx])
        self._guardar()
        self._mostrar_caja()
        self.calcular()

    def _llenar_resultados(self):
        r = self.res
        self.filas_res = r.marchas + ([r.reversa] if r.reversa else [])
        self.box_res.clear()
        for m in self.filas_res:
            cifras = [(f"{m.v_ref:.1f} km/h", f"v a {r.p.rpm_ref:.0f} rpm"), (f"{m.v_max:.1f} km/h", "v máxima"),
                      (f"{m.t_rueda_real:.0f} N·m", "Torque en la rueda"), (f"{m.fuerza_real:.0f} N", "Fuerza de tracción")]
            if m.escalonamiento:
                cifras.append((f"{m.escalonamiento:.3f}", "Escalonamiento φ"))
            if m.caida_rpm:
                cifras.append((f"{m.caida_rpm:.0f} rpm", "Caída al cambiar"))
            titulo = "Marcha atrás" if m is r.reversa else f"Marcha {m.marcha}"
            self.box_res.add(_ficha(titulo, f"i = {m.i_total:.3f}",
                                    f"Relación de caja {m.i_caja:.4f} · total {m.i_total:.3f}", cifras))
        p = r.p
        cifras = [(f"{r.marchas[0].i_total:.2f}", "i total 1.ª"),
                  (f"{r.marchas[-1].v_max:.0f} km/h", "v máx"),
                  (f"{r.abertura:.2f}", "Abertura")]
        for (valor, texto), (v2, t2), (cv, ct) in zip(self.kpi, self.kpi_res, cifras):
            valor.text = v2.text = cv
            texto.text = t2.text = ct
        self.lbl_resumen.text = (f"{_corto(p.nombre, 44)}\n"
                                 f"i_d = {p.i_dif:.3f} · r = {p.radio:.3f} m · η = {p.eta_total:.3f}\n"
                                 f"n_ref = {p.rpm_ref:.0f} rpm · φ medio = {r.escalonamiento_medio:.3f}\n"
                                 f"caída media al cambiar = {r.caida_media:.0f} rpm")

    # ----------------------------------------------------------- gráficas
    @staticmethod
    def _tam(lienzo):
        layout = getattr(lienzo, "layout", None)
        ancho = getattr(layout, "content_width", 0) or 360
        alto = getattr(layout, "content_height", 0) or 420
        return ancho, alto

    def dibujar(self):
        if not self.res or self.sel_graf.value is None:
            return
        c, (w, h) = self.lienzo, self._tam(self.lienzo)
        r, p = self.res, self.res.p
        k = GRAFICAS.index(self.sel_graf.value)
        nombres = [m.marcha for m in r.marchas]
        sub = f"{p.nombre[:40]}"
        if k == 0:
            etq = nombres + (["R"] if r.reversa else [])
            vals = [m.i_caja for m in r.marchas] + ([r.reversa.i_caja] if r.reversa else [])
            gn.barras(c, w, h, "Relación de transmisión", etq, [("i", None, vals)], "i [-]", sub, 3)
        elif k in (1, 2, 3):
            rpm, cur = curvas(p, 40)
            rpm = [float(x) for x in rpm]
            series = []
            for j, d in enumerate(cur):
                col = gn.COLORES[j % len(gn.COLORES)]
                if k == 1:
                    series.append((d["marcha"], col, rpm, [float(x) for x in d["v"]], None))
                elif k == 2:
                    series.append((d["marcha"], col, rpm, [float(x) for x in d["t_rueda_real"]], None))
                else:
                    series.append((d["marcha"], col, [float(x) for x in d["v"]],
                                   [float(x) for x in d["t_rueda_real"]], None))
            titulos = {1: ("Velocidad del vehículo", "Régimen [rpm]", "km/h"),
                       2: ("Torque en el eje motriz (real)", "Régimen [rpm]", "N·m"),
                       3: ("Torque disponible vs. velocidad", "Velocidad [km/h]", "N·m")}
            t, xl, yl = titulos[k]
            gn.lineas(c, w, h, t, series, xl, yl, sub)
        elif k == 4:
            v, n = diagrama_sierra(p)
            series = [(nombres[j], gn.COLORES[j % len(gn.COLORES)], v[2 * j:2 * j + 2], n[2 * j:2 * j + 2], None)
                      for j in range(len(nombres))]
            series += [("_cambio", gn.EJE, [v[2 * j + 1], v[2 * j + 2]], [n[2 * j + 1], n[2 * j + 2]], [4, 4])
                       for j in range(len(nombres) - 1)]
            gn.lineas(c, w, h, "Escalonamiento entre marchas", series,
                      "Velocidad [km/h]", "rpm", f"cambio a {p.rpm_cambio:.0f} rpm")
        elif k == 5:
            gn.barras(c, w, h, "Velocidad máxima teórica", nombres, [("v", None, [m.v_max for m in r.marchas])],
                      "km/h", f"a {p.rpm_max:.0f} rpm", 1)
        else:
            gn.barras(c, w, h, "Torque en la rueda", nombres, [("T", None, [m.t_rueda_real for m in r.marchas])],
                      "N·m", f"a {p.rpm_ref:.0f} rpm, con pérdidas", 0)

    # --------------------------------------------------------- comparación
    def comparar(self):
        cajas = self.datos["cajas"]
        if self.modo_comunes.value:
            comunes = {"rpm_min": 1000.0, "rpm_max": 5000.0, "rpm_ref": 3000.0, "rpm_cambio": 5000.0,
                       "torque": 200.0, "radio": 0.30, "i_dif": 4.10, "eta_caja": 0.97, "eta_dif": 0.97}
            lista = [calcular(parametros_desde_caja(c, comunes)) for c in cajas]
            titulo = "Condiciones equivalentes: 1000–5000 rpm, T = 200 N·m, r = 0.30 m, i_d = 4.10"
        else:
            lista = [calcular(parametros_desde_caja(c)) for c in cajas]
            titulo = "Condiciones propias de cada vehículo"
        self.res_comp = lista
        self.box_comp.clear()
        for j, r in enumerate(lista):
            self.box_comp.add(_ficha(f"Caja {j + 1}", f"{len(r.marchas)} marchas", _corto(r.p.nombre, 46), [
                (f"{r.marchas[0].i_total:.2f}", "i total 1.ª"), (f"{r.marchas[-1].i_total:.3f}", "i total última"),
                (f"{r.abertura:.2f}", "Abertura"), (f"{r.escalonamiento_medio:.3f}", "φ medio"),
                (f"{r.marchas[0].t_rueda_real:.0f} N·m", "Torque rueda 1.ª"),
                (f"{r.marchas[-1].v_max:.1f} km/h", "v máxima")]))
        leyenda = "\n".join(f"Caja {j + 1} = {r.p.nombre}" for j, r in enumerate(lista))
        self.txt_informe.value = leyenda + "\n\n" + analisis.generar_informe(lista, titulo)
        self._dibujar_comp()

    def _dibujar_comp(self):
        if not self.res_comp or self.sel_comp.value is None:
            return
        c, (w, h) = self.lienzo_comp, self._tam(self.lienzo_comp)
        lista = self.res_comp
        k = GRAFICAS_COMP.index(self.sel_comp.value)
        cols = gn.COLORES[:3]
        zmax = max(len(r.marchas) for r in lista)
        etq = [f"{j + 1}.ª" for j in range(zmax)]
        if k in (0, 1, 2):
            campo, titulo, ylab, dec = [("i_caja", "Relaciones por marcha", "i [-]", 2),
                                        ("v_max", "Velocidad máxima por marcha", "km/h", 0),
                                        ("t_rueda_real", "Torque en la rueda por marcha", "N·m", 0)][k]
            series = [(f"Caja {j + 1}", cols[j], [getattr(m, campo) for m in r.marchas]) for j, r in enumerate(lista)]
            gn.barras(c, w, h, titulo, etq, series, ylab, "", dec)
        elif k == 3:
            series = [(f"Caja {j + 1}", cols[j], list(range(1, len(r.marchas))),
                       [m.escalonamiento for m in r.marchas[:-1]], None) for j, r in enumerate(lista)]
            gn.lineas(c, w, h, "Escalonamiento φ por cambio", series, "Cambio k → k+1", "φ", "", puntos=True)
        else:
            series = []
            for j, r in enumerate(lista):
                v, n = diagrama_sierra(r.p)
                series.append((f"Caja {j + 1}", cols[j], v, n, None))
            gn.lineas(c, w, h, "Dientes de sierra", series, "Velocidad [km/h]", "rpm")

    # --------------------------------------------------------------- hoja
    def calcular_hoja(self, widget=None, **kw):
        try:
            rpm, par = float(self.in_h_rpm.value), float(self.in_h_par.value)
            if rpm <= 0 or par <= 0:
                raise ValueError
        except (TypeError, ValueError):
            self.lbl_hoja_estado.text = "Las rpm y el par deben ser positivos."
            return
        self.lbl_hoja_estado.text = ""
        c = self.caja
        if widget is not None:
            c["hoja"] = {"rpm_motor": rpm, "par_motor": par}
            self._guardar()
        h = hoja.calcular_hoja(c, rpm, par)
        self.filas_hoja = h["filas"]
        self.box_hoja.clear()
        for f in h["filas"]:
            titulo = f"Marcha {f['marcha']}" if f["marcha"][:1].isdigit() else "Marcha atrás"
            self.box_hoja.add(_ficha(titulo, f"{f['i_caja']:.2f} : 1", f["formula"], [
                (f"{f['rpm_salida']:.0f}", "RPM a la salida"), (f"{f['par_salida']:.2f} N·m", "Par a la salida"),
                (f"{f['i_total']:.2f}", "Relación total"), (f"{f['n_arbol']:.1f} rpm", "n árbol de accionamiento"),
                (f"{f['vv']:.2f} km/h", "Velocidad Vv")]))
        rr = h["radios"]
        dif = f"Zp = {h['zp']} · Zc = {h['zc']}" if h["zp"] else "Relación ingresada"
        self.box_hoja.add(_ficha("Diferencial y neumático", f"i = {h['i_dif']:.4f}", dif, [
            (f"{rr['r_nominal']:.1f} mm", "R nominal"), (f"{rr['r_estatico']:.1f} mm", "R estático"),
            (f"{rr['r_dinamico']:.1f} mm", "R dinámico")]))


def main():
    return GearlabMovil("GEARLAB", "ec.edu.uide.gearlab_movil")
