"""GEARLAB móvil — aplicación nativa (Android / iOS) para analizar tres cajas de cambios.

La interfaz usa los controles nativos del sistema (Toga) y los cálculos son los mismos
de la versión de escritorio (``cajas_app.modelo``, ``cajas_app.hoja``, ``cajas_app.analisis``).
"""
from __future__ import annotations

import copy
import json

import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW

from cajas_app import analisis, datos, hoja
from cajas_app.datos import parametros_desde_caja, relacion_de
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
    ("diferencial", "relacion", "Relación del diferencial i_d", 0.0001),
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


def _fila(*hijos, **estilo):
    return toga.Box(children=list(hijos), style=Pack(direction=ROW, margin_bottom=6, **estilo))


def _corto(nombre, n=26):
    """Nombre recortado para que la lista desplegable quepa en un teléfono."""
    return nombre if len(nombre) <= n else nombre[:n - 1].rstrip() + "…"


def _titulo(texto):
    return toga.Label(texto, style=Pack(font_weight="bold", font_size=13, margin=(12, 0, 6, 0)))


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
        caja = toga.Box(style=Pack(direction=COLUMN, margin=MARGEN))
        self.sel_caja = toga.Selection(items=[_corto(c["nombre"]) for c in self.datos["cajas"]],
                                       on_change=self._cambiar_caja, style=Pack(margin_bottom=6))
        self.lbl_info = toga.Label("", style=Pack(font_size=10, margin_bottom=4))
        caja.add(_titulo("Caja de cambios"), self.sel_caja, self.lbl_info)
        grupo_actual = None
        nombres_grupo = {"motor": "Motor", "neumatico": "Neumático", "diferencial": "Grupo final",
                         "eficiencia": "Eficiencia mecánica"}
        for grupo, clave, etiqueta, paso in CAMPOS:
            if grupo != grupo_actual:
                caja.add(_titulo(nombres_grupo[grupo]))
                grupo_actual = grupo
            entrada = toga.NumberInput(step=paso, min=0, style=Pack(width=130))
            self.entradas[(grupo, clave)] = entrada
            caja.add(_fila(toga.Label(etiqueta, style=Pack(flex=1, margin_top=8)), entrada))
        self.lbl_estado = toga.Label("", style=Pack(font_size=10, color="#c62828", margin=(6, 0)))
        caja.add(self.lbl_estado)
        caja.add(_fila(
            toga.Button("Calcular", on_press=self.calcular, style=Pack(flex=1, margin_right=6)),
            toga.Button("Restablecer caja", on_press=self._restablecer, style=Pack(flex=1)),
        ))
        caja.add(toga.Label("Los valores se guardan en el teléfono al calcular.",
                            style=Pack(font_size=9, margin_bottom=12)))
        # Android admite como máximo 5 pestañas: «Acerca de» va al final de esta.
        caja.add(_titulo("Acerca de"), self._pestana_acerca())
        return toga.ScrollContainer(content=caja, horizontal=False)

    def _pestana_resultados(self):
        self.lbl_resumen = toga.Label("", style=Pack(font_size=10, margin=MARGEN))
        self.tabla_res = toga.Table(
            columns=["Marcha", "i caja", "i total", "v ref [km/h]", "v máx [km/h]", "T rueda [N·m]",
                     "F [N]", "φ", "Caída [rpm]"],
            style=Pack(flex=1, margin=(0, MARGEN, MARGEN, MARGEN)))
        return toga.Box(children=[self.lbl_resumen, self.tabla_res], style=Pack(direction=COLUMN, flex=1))

    def _pestana_graficas(self):
        self.sel_graf = toga.Selection(items=GRAFICAS, on_change=lambda w: self.dibujar(),
                                       style=Pack(margin=MARGEN))
        self.lienzo = toga.Canvas(on_resize=lambda w, width, height, **k: self.dibujar(),
                                  style=Pack(flex=1, margin=(0, MARGEN, MARGEN, MARGEN)))
        return toga.Box(children=[self.sel_graf, self.lienzo], style=Pack(direction=COLUMN, flex=1))

    def _pestana_comparar(self):
        self.modo_comunes = toga.Switch("Condiciones equivalentes",
                                        value=True, on_change=lambda w: self.comparar(),
                                        style=Pack(margin=(MARGEN, MARGEN, 4, MARGEN)))
        self.sel_comp = toga.Selection(items=GRAFICAS_COMP, on_change=lambda w: self._dibujar_comp(),
                                       style=Pack(margin=(0, MARGEN, 4, MARGEN)))
        self.tabla_comp = toga.Table(
            columns=["Caja", "Marchas", "i total 1.ª", "i total últ.", "Abertura", "φ medio",
                     "T rueda 1.ª", "v máx"],
            style=Pack(height=150, margin=(0, MARGEN, 4, MARGEN)))
        self.lienzo_comp = toga.Canvas(on_resize=lambda w, width, height, **k: self._dibujar_comp(),
                                       style=Pack(height=340, margin=(0, MARGEN, 4, MARGEN)))
        self.txt_informe = toga.MultilineTextInput(readonly=True, style=Pack(height=420, font_size=9,
                                                                            margin=(0, MARGEN, MARGEN, MARGEN)))
        cont = toga.Box(children=[self.modo_comunes, self.sel_comp, self.tabla_comp, self.lienzo_comp,
                                  _titulo("  Análisis comparativo"), self.txt_informe],
                        style=Pack(direction=COLUMN))
        self.res_comp = []
        return toga.ScrollContainer(content=cont, horizontal=False)

    def _pestana_hoja(self):
        self.in_h_rpm = toga.NumberInput(step=1, min=1, style=Pack(flex=1, margin_right=6))
        self.in_h_par = toga.NumberInput(step=0.1, min=0.1, style=Pack(flex=1))
        cabecera = toga.Box(children=[
            _fila(toga.Label("RPM del motor", style=Pack(flex=1)), toga.Label("Par motor [N·m]", style=Pack(flex=1))),
            _fila(self.in_h_rpm, self.in_h_par),
            toga.Button("Calcular hoja", on_press=self.calcular_hoja, style=Pack(margin_bottom=6)),
        ], style=Pack(direction=COLUMN, margin=MARGEN))
        self.tabla_hoja = toga.Table(
            columns=["Marcha", "Engranajes", "i caja", "RPM salida", "Par [N·m]", "i total", "n árbol", "Vv [km/h]"],
            style=Pack(flex=1, margin=(0, MARGEN)))
        self.lbl_hoja = toga.Label("", style=Pack(font_size=10, margin=MARGEN))
        return toga.Box(children=[cabecera, self.tabla_hoja, self.lbl_hoja], style=Pack(direction=COLUMN, flex=1))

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
        caja = toga.Box(style=Pack(direction=COLUMN, margin_bottom=24))
        for texto, tam, peso in textos:
            if texto:
                caja.add(toga.Label(texto, style=Pack(font_size=tam, font_weight=peso, margin_bottom=6)))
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
        self.lbl_info.text = info
        for (grupo, clave), entrada in self.entradas.items():
            valor = relacion_de(c["diferencial"]) if grupo == "diferencial" else c[grupo].get(clave, 0)
            entrada.value = round(float(valor), 4)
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
            if grupo == "diferencial":
                c["diferencial"] = {"pares": [], "relacion": x}
            else:
                c[grupo][clave] = x
        c["motor"]["curva_torque"] = []   # en el móvil se usa torque constante
        return c

    def calcular(self, widget=None, **kw):
        try:
            c = self._leer_formulario()
        except ValueError as e:
            self.lbl_estado.text = str(e)
            return
        p = parametros_desde_caja(c)
        errores, avisos = validar_parametros(p)
        if errores:
            self.lbl_estado.text = errores[0]
            return
        self.lbl_estado.text = " ".join(avisos)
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
        filas = []
        for m in r.marchas + ([r.reversa] if r.reversa else []):
            filas.append((m.marcha, f"{m.i_caja:.4f}", f"{m.i_total:.3f}", f"{m.v_ref:.1f}", f"{m.v_max:.1f}",
                          f"{m.t_rueda_real:.0f}", f"{m.fuerza_real:.0f}",
                          f"{m.escalonamiento:.3f}" if m.escalonamiento else "—",
                          f"{m.caida_rpm:.0f}" if m.caida_rpm else "—"))
        self.tabla_res.data = filas
        p = r.p
        self.lbl_resumen.text = (f"{p.nombre}\ni_d = {p.i_dif:.3f} · r = {p.radio:.3f} m · η = {p.eta_total:.3f} · "
                                 f"n_ref = {p.rpm_ref:.0f} rpm\nabertura = {r.abertura:.2f} · "
                                 f"φ medio = {r.escalonamiento_medio:.3f} · caída media = {r.caida_media:.0f} rpm")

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
        self.tabla_comp.data = [
            (f"Caja {j + 1}", len(r.marchas), f"{r.marchas[0].i_total:.2f}", f"{r.marchas[-1].i_total:.3f}",
             f"{r.abertura:.2f}", f"{r.escalonamiento_medio:.3f}", f"{r.marchas[0].t_rueda_real:.0f}",
             f"{r.marchas[-1].v_max:.1f}") for j, r in enumerate(lista)]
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
            self.lbl_hoja.text = "Las rpm y el par motor deben ser números positivos."
            return
        c = self.caja
        if widget is not None:
            c["hoja"] = {"rpm_motor": rpm, "par_motor": par}
            self._guardar()
        h = hoja.calcular_hoja(c, rpm, par)
        self.tabla_hoja.data = [
            (f["marcha"], f["formula"], f"{f['i_caja']:.2f} : 1", f"{f['rpm_salida']:.0f}", f"{f['par_salida']:.2f}",
             f"{f['i_total']:.1f}", f"{f['n_arbol']:.1f}", f"{f['vv']:.2f}") for f in h["filas"]]
        r = h["radios"]
        dif = f"Zp = {h['zp']} · Zc = {h['zc']} · " if h["zp"] else ""
        self.lbl_hoja.text = (f"Diferencial: {dif}i = {h['i_dif']:.4f}\n"
                              f"R nominal = {r['r_nominal']:.1f} mm · R estático = {r['r_estatico']:.1f} mm · "
                              f"R dinámico = {r['r_dinamico']:.1f} mm")


def main():
    return GearlabMovil("GEARLAB", "ec.edu.uide.gearlab_movil")
