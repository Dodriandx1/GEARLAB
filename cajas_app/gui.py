"""Interfaz gráfica (Tkinter + Matplotlib) del software de análisis de cajas de cambios."""
from __future__ import annotations

import re
import sys
import threading
import webbrowser
from urllib.parse import quote_plus
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import analisis, busqueda_online, datos, exportar, graficas, hoja, modelo, multilenguaje, validacion, importacion_documentos  # noqa: E402
from .modelo import calcular, diametro_neumatico_mm, relacion_desde_pares  # noqa: E402

FUENTE_UI = "DejaVu Sans" if sys.platform.startswith("linux") else "Segoe UI"
FUENTE_MONO = "DejaVu Sans Mono" if sys.platform.startswith("linux") else "Consolas"

AZUL = "#101d32"
ROJO = "#ef5b68"
VERDE = "#22c58b"
FONDO = "#edf2f8"
ACENTO = "#14b8a6"


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def pares_a_texto(pares) -> str:
    return ", ".join(f"{int(a)}:{int(b)}" for a, b in (pares or []))


def texto_a_pares(texto: str):
    """'11:39, 13:31' -> [[11, 39], [13, 31]]. Acepta ':' o '/' como separador."""
    texto = texto.strip()
    if not texto:
        return []
    pares = []
    for parte in re.split(r"[,;]", texto):
        parte = parte.strip()
        if not parte:
            continue
        m = re.fullmatch(r"(\d+)\s*[:/]\s*(\d+)", parte)
        if not m:
            raise ValueError(f"Formato de dientes no válido: «{parte}». Use conductor:conducido, p. ej. 11:39")
        a, b = int(m.group(1)), int(m.group(2))
        if a <= 0 or b <= 0:
            raise ValueError("El número de dientes debe ser mayor que cero.")
        pares.append([a, b])
    return pares


def fmt(x, d=2):
    return "—" if x is None else f"{x:.{d}f}"


class PanelDesplazable(ttk.Frame):
    """Marco con barra de desplazamiento vertical."""

    def __init__(self, master, ancho=340, **kw):
        super().__init__(master, **kw)
        self.canvas = tk.Canvas(self, width=ancho, highlightthickness=0, background=FONDO)
        barra = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.interior = ttk.Frame(self.canvas, padding=6)
        self.interior.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._win = self.canvas.create_window((0, 0), window=self.interior, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.canvas.configure(yscrollcommand=barra.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        self.interior.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._rueda))
        self.interior.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _rueda(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120) or (-1 if e.delta > 0 else 1), "units")


class PanelGrafica(ttk.Frame):
    """Figura de Matplotlib incrustada con barra de herramientas (zoom, guardar...)."""

    def __init__(self, master, figsize=(8, 5)):
        super().__init__(master)
        import matplotlib
        matplotlib.use("TkAgg")
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
        from matplotlib.figure import Figure

        self.fig = Figure(figsize=figsize, dpi=90)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        barra = NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False)
        barra.update()
        barra.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)

    def mensaje(self, texto):
        self.fig.clear()
        self.fig.text(0.5, 0.5, texto, ha="center", va="center", color="#666666", fontsize=11, wrap=True)
        self.canvas.draw_idle()


# ---------------------------------------------------------------------------
# Aplicación
# ---------------------------------------------------------------------------
CAMPOS_MOTOR = [
    ("rpm_min", "Régimen mínimo [rpm]", 1, 20000),
    ("rpm_max", "Régimen máximo [rpm]", 1, 20000),
    ("rpm_ref", "Régimen de referencia [rpm]", 1, 20000),
    ("rpm_cambio", "Régimen de cambio [rpm]", 1, 20000),
    ("torque_max", "Torque máximo [N·m]", 1, 5000),
    ("rpm_torque_max", "a régimen de [rpm]", 1, 20000),
]
CAMPOS_NEUMATICO = [
    ("ancho", "Ancho B [mm]", 50, 600),
    ("perfil", "Perfil H/B [%]", 10, 120),
    ("rin", "Rin D [pulg]", 8, 30),
    ("factor_estatico", "Factor R estático [-]", 0.80, 1.10),
    ("factor_rodadura", "Factor R dinámico [-]", 0.80, 1.10),
    ("radio_manual", "Radio manual [m] (0 = calcular)", 0, 1.0),
]
VALORES_NEU = {"factor_estatico": hoja.FACTOR_ESTATICO, "factor_rodadura": hoja.FACTOR_DINAMICO, "radio_manual": 0}

# Colores de la hoja de cálculo (mismo estilo que las hojas de Excel del docente)
H_BANDA, H_AMARILLO, H_ROSA, H_NARANJA, H_CELESTE, H_VERDE = (
    "#7fd6c2", "#ffff99", "#f7a8d8", "#ffcc99", "#c9f3ff", "#d9f2c4")

CAMPOS_COMUNES = [
    ("rpm_min", "Régimen mínimo [rpm]", 1000.0),
    ("rpm_max", "Régimen máximo [rpm]", 5000.0),
    ("rpm_ref", "Régimen de referencia [rpm]", 3000.0),
    ("rpm_cambio", "Régimen de cambio [rpm]", 5000.0),
    ("torque", "Torque constante [N·m]", 200.0),
    ("radio", "Radio de rodadura [m]", 0.30),
    ("i_dif", "Relación del diferencial", 4.10),
    ("eta_caja", "Eficiencia caja", 0.97),
    ("eta_dif", "Eficiencia grupo final", 0.97),
]


class Aplicacion(tk.Tk):
    def __init__(self):
        super().__init__()
        self.datos = datos.cargar()
        self.idx = 0
        self.res = None
        self.res_comp = None
        self.titulo_comp = ""
        self.sel_marchas: list[tk.BooleanVar] = []

        p = self.datos["proyecto"]
        self.title(f"GEARLAB · Análisis de transmisiones  |  v{p.get('version', '2.0')}")
        self.geometry("1280x800")
        self.minsize(1024, 680)
        self.configure(background=FONDO)
        self._cargar_icono()
        self._estilos()
        self._construir()
        self.cargar_caja(0)
        self.calcular(silencioso=True)

    # ------------------------------------------------------------------ UI
    def _estilos(self):
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure(".", background=FONDO, font=(FUENTE_UI, 9))
        s.configure("TFrame", background=FONDO)
        s.configure("TLabel", background=FONDO, foreground="#24364b", font=(FUENTE_UI, 9))
        s.configure("TLabelframe", background=FONDO, bordercolor="#d5dfeb", relief="solid")
        s.configure("TLabelframe.Label", background=FONDO, foreground=AZUL, font=(FUENTE_UI, 9, "bold"))
        s.configure("TButton", padding=(11, 7), font=(FUENTE_UI, 9, "bold"), background="#dce7f2", foreground="#10243b")
        s.map("TButton", background=[("active", "#c5d8eb"), ("pressed", "#b3cbe3")])
        s.configure("TEntry", padding=(8, 7), fieldbackground="#ffffff", foreground="#14243a")
        s.configure("TCombobox", padding=(7, 6), fieldbackground="#ffffff", foreground="#14243a")
        s.configure("TLabelframe.Label", foreground=AZUL, font=(FUENTE_UI, 9, "bold"))
        s.configure("Titulo.TLabel", font=(FUENTE_UI, 19, "bold"), foreground="white", background=AZUL)
        s.configure("Sub.TLabel", font=(FUENTE_UI, 9), foreground="#dce6f0", background=AZUL)
        s.configure("Cab.TFrame", background=AZUL)
        s.configure("Aviso.TLabel", foreground=ROJO, font=(FUENTE_UI, 8, "bold"), wraplength=300)
        s.configure("Info.TLabel", foreground="#444444", font=(FUENTE_UI, 8), wraplength=300)
        s.configure("Accion.TButton", font=(FUENTE_UI, 9, "bold"))
        s.configure("Error.TEntry", fieldbackground="#ffd6d6")
        s.configure("Treeview", rowheight=28, background="#ffffff", fieldbackground="#ffffff", foreground="#17263c", font=(FUENTE_UI, 9))
        s.configure("Treeview.Heading", font=(FUENTE_UI, 9, "bold"), background="#dce7f2", foreground="#10243b")
        s.map("Treeview", background=[("selected", "#c7f3ed")], foreground=[("selected", "#10243b")])
        s.configure("TNotebook", background=FONDO, borderwidth=0)
        s.configure("TNotebook.Tab", padding=(14, 9), font=(FUENTE_UI, 9, "bold"))
        s.map("TNotebook.Tab", background=[("selected", "#ffffff")], foreground=[("selected", AZUL)])

    def _construir(self):
        # Encabezado: identificación del programa y autores
        cab = ttk.Frame(self, style="Cab.TFrame", padding=(12, 8))
        cab.pack(side="top", fill="x")
        self.lbl_titulo = ttk.Label(cab, style="Titulo.TLabel")
        self.lbl_titulo.pack(anchor="w")
        self.lbl_autores = ttk.Label(cab, style="Sub.TLabel")
        self.lbl_autores.pack(anchor="w")
        self._actualizar_cabecera()

        self.estado = tk.StringVar(value="Listo.")
        ttk.Label(self, textvariable=self.estado, relief="sunken", anchor="w", padding=(6, 2)).pack(
            side="bottom", fill="x")

        cuerpo = ttk.PanedWindow(self, orient="horizontal")
        cuerpo.pack(fill="both", expand=True, padx=4, pady=4)
        izq = PanelDesplazable(cuerpo, ancho=330)
        cuerpo.add(izq, weight=0)
        self.nb = ttk.Notebook(cuerpo)
        cuerpo.add(self.nb, weight=1)

        self._panel_control(izq.interior)
        self._tab_relaciones()
        self._tab_hoja()
        self._tab_resultados()
        self._tab_graficas()
        self._tab_comparacion()
        self._tab_validacion()
        self._tab_ecuaciones()
        self._tab_busqueda_online()
        self.nb.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)

    def _actualizar_cabecera(self):
        p = self.datos["proyecto"]
        self.lbl_titulo.configure(text=p["titulo"])
        self.lbl_autores.configure(
            text=f"{p.get('institucion', '')}   ·   Curso: {p.get('curso', '')}"
                 + f"   ·   Autor: {', '.join(p.get('autores', []))}"
                 + (f"   ·   Docente: {p['docente']}" if p.get("docente") else ""))

    def _entrada(self, padre, fila, etiqueta, var, ancho=10):
        ttk.Label(padre, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=1)
        e = ttk.Entry(padre, textvariable=var, width=ancho, justify="right")
        e.grid(row=fila, column=1, sticky="ew", pady=1, padx=(4, 0))
        e.bind("<Return>", self._auto)
        e.bind("<FocusOut>", self._auto)
        return e

    def _panel_control(self, f):
        f.columnconfigure(0, weight=1)
        # Selector de caja
        lf = ttk.LabelFrame(f, text="Caja de cambios", padding=6)
        lf.grid(sticky="ew", pady=(0, 6))
        lf.columnconfigure(0, weight=1)
        self.cb_caja = ttk.Combobox(lf, state="readonly", values=[c["nombre"] for c in self.datos["cajas"]])
        self.cb_caja.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.cb_caja.bind("<<ComboboxSelected>>", self._cambiar_caja)
        self.lbl_vehiculo = ttk.Label(lf, style="Info.TLabel")
        self.lbl_vehiculo.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self.lbl_aviso = ttk.Label(lf, style="Aviso.TLabel")
        self.lbl_aviso.grid(row=2, column=0, columnspan=2, sticky="w")
        ttk.Button(lf, text="Datos y fuente de la caja…", command=self.dialogo_caja).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        # Motor
        lf = ttk.LabelFrame(f, text="Parámetros del motor", padding=6)
        lf.grid(sticky="ew", pady=(0, 6))
        lf.columnconfigure(1, weight=1)
        self.v_motor, self.e_motor = {}, {}
        for k, (clave, et, *_r) in enumerate(CAMPOS_MOTOR):
            self.v_motor[clave] = tk.StringVar()
            self.e_motor[clave] = self._entrada(lf, k, et, self.v_motor[clave])
        self.usar_curva = tk.BooleanVar(value=True)
        ttk.Checkbutton(lf, text="Usar curva de torque (si existe)", variable=self.usar_curva,
                        command=self._auto).grid(row=10, column=0, columnspan=2, sticky="w")
        ttk.Button(lf, text="Editar curva de torque…", command=self.dialogo_curva).grid(
            row=11, column=0, columnspan=2, sticky="ew")
        self.lbl_curva = ttk.Label(lf, style="Info.TLabel")
        self.lbl_curva.grid(row=12, column=0, columnspan=2, sticky="w")

        # Neumático
        lf = ttk.LabelFrame(f, text="Neumático", padding=6)
        lf.grid(sticky="ew", pady=(0, 6))
        lf.columnconfigure(1, weight=1)
        self.v_neu, self.e_neu = {}, {}
        for k, (clave, et, *_r) in enumerate(CAMPOS_NEUMATICO):
            self.v_neu[clave] = tk.StringVar()
            self.e_neu[clave] = self._entrada(lf, k, et, self.v_neu[clave])
        self.lbl_neu = ttk.Label(lf, style="Info.TLabel")
        self.lbl_neu.grid(row=10, column=0, columnspan=2, sticky="w")

        # Transmisión
        lf = ttk.LabelFrame(f, text="Grupo final y eficiencia", padding=6)
        lf.grid(sticky="ew", pady=(0, 6))
        lf.columnconfigure(1, weight=1)
        self.v_dif_pares, self.v_dif, self.v_eta_c, self.v_eta_d = (tk.StringVar() for _ in range(4))
        self.e_dif_pares = self._entrada(lf, 0, "Dientes piñón:corona", self.v_dif_pares)
        self.e_dif = self._entrada(lf, 1, "Relación diferencial i_d", self.v_dif)
        self.e_eta_c = self._entrada(lf, 2, "Eficiencia caja η_c", self.v_eta_c)
        self.e_eta_d = self._entrada(lf, 3, "Eficiencia grupo final η_d", self.v_eta_d)
        ttk.Label(lf, text="Si se indican dientes, i_d = z_corona / z_piñón.", style="Info.TLabel").grid(
            row=4, column=0, columnspan=2, sticky="w")

        # Acciones
        lf = ttk.LabelFrame(f, text="Acciones", padding=6)
        lf.grid(sticky="ew", pady=(0, 6))
        lf.columnconfigure(0, weight=1)
        lf.columnconfigure(1, weight=1)
        ttk.Button(lf, text="Calcular", style="Accion.TButton", command=self.calcular).grid(
            row=0, column=0, sticky="ew", padx=1, pady=1)
        ttk.Button(lf, text="Generar gráficas", style="Accion.TButton", command=self.generar_graficas).grid(
            row=0, column=1, sticky="ew", padx=1, pady=1)
        ttk.Button(lf, text="Comparar 3 cajas", command=self.ir_comparacion).grid(
            row=1, column=0, sticky="ew", padx=1, pady=1)
        ttk.Button(lf, text="Exportar resultados…", command=self.exportar).grid(
            row=1, column=1, sticky="ew", padx=1, pady=1)
        ttk.Button(lf, text="Guardar datos", command=self.guardar).grid(row=2, column=0, sticky="ew", padx=1, pady=1)
        ttk.Button(lf, text="Restaurar caja", command=self.restaurar).grid(
            row=2, column=1, sticky="ew", padx=1, pady=1)
        ttk.Button(lf, text="Abrir reporte interactivo (HTML/JavaScript)", command=self.reporte_html).grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=1, pady=1)
        self.auto = tk.BooleanVar(value=True)
        ttk.Checkbutton(lf, text="Recalcular automáticamente al editar", variable=self.auto).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(4, 0))

    # --------------------------------------------------------- Pestañas
    def _tab_relaciones(self):
        t = ttk.Frame(self.nb, padding=8)
        self.nb.add(t, text="  Relaciones  ")
        t.columnconfigure(0, weight=1)
        t.rowconfigure(1, weight=1)
        ttk.Label(t, text="Tabla de relaciones de transmisión (doble clic o seleccione una fila para editar)",
                  foreground=AZUL, font=(FUENTE_UI, 10, "bold")).grid(row=0, column=0, sticky="w")
        cols = ("marcha", "pares", "relacion", "phi", "tipo")
        self.tv_rel = ttk.Treeview(t, columns=cols, show="headings", height=10, selectmode="browse")
        for c, et, w in zip(cols, ("Marcha", "Pares de engranajes (conductor:conducido)", "Relación i",
                                   "Escalonamiento φ", "Obtenida de"), (80, 300, 100, 120, 160)):
            self.tv_rel.heading(c, text=et)
            self.tv_rel.column(c, width=w, anchor="center")
        self.tv_rel.grid(row=1, column=0, sticky="nsew")
        self.tv_rel.bind("<<TreeviewSelect>>", self._sel_relacion)

        ed = ttk.LabelFrame(t, text="Editar marcha seleccionada", padding=6)
        ed.grid(row=2, column=0, sticky="ew", pady=6)
        self.v_g_nombre, self.v_g_pares, self.v_g_rel = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ttk.Label(ed, text="Nombre").grid(row=0, column=0)
        ttk.Entry(ed, textvariable=self.v_g_nombre, width=8).grid(row=0, column=1, padx=4)
        ttk.Label(ed, text="Dientes (p. ej. 11:39 o 17:29, 13:31)").grid(row=0, column=2)
        ttk.Entry(ed, textvariable=self.v_g_pares, width=24).grid(row=0, column=3, padx=4)
        ttk.Label(ed, text="Relación").grid(row=0, column=4)
        ttk.Entry(ed, textvariable=self.v_g_rel, width=10, justify="right").grid(row=0, column=5, padx=4)
        bt = ttk.Frame(ed)
        bt.grid(row=2, column=0, columnspan=6, sticky="w", pady=(4, 0))
        ttk.Button(bt, text="Aplicar", style="Accion.TButton", command=self._aplicar_marcha).pack(side="left", padx=2)
        ttk.Button(bt, text="Añadir marcha", command=self._anadir_marcha).pack(side="left", padx=2)
        ttk.Button(bt, text="Eliminar marcha", command=self._eliminar_marcha).pack(side="left", padx=2)
        ttk.Label(ed, text="Si se ingresan dientes, la relación se calcula como Π(z_conducido / z_conductor); "
                           "deje los dientes vacíos para ingresar la relación del fabricante.",
                  style="Info.TLabel", wraplength=900).grid(row=1, column=0, columnspan=6, sticky="w", pady=(4, 0))

        sel = ttk.LabelFrame(t, text="Selector de marchas (para resultados y gráficas)", padding=6)
        sel.grid(row=3, column=0, sticky="ew")
        self.fr_sel = ttk.Frame(sel)
        self.fr_sel.pack(side="left")
        ttk.Button(sel, text="Todas", command=lambda: self._marcar(True)).pack(side="left", padx=(12, 2))
        ttk.Button(sel, text="Ninguna", command=lambda: self._marcar(False)).pack(side="left")
        ttk.Label(sel, text="   Marcha para detalle:").pack(side="left")
        self.cb_marcha = ttk.Combobox(sel, state="readonly", width=6)
        self.cb_marcha.pack(side="left", padx=4)
        self.cb_marcha.bind("<<ComboboxSelected>>", lambda e: self._detalle())

    # ------------------------------------------------------- Hoja de cálculo
    def _tab_hoja(self):
        cont = ttk.Frame(self.nb)
        self.nb.add(cont, text="  Hoja de cálculo  ")
        panel = PanelDesplazable(cont, ancho=900)
        panel.pack(fill="both", expand=True)
        f = panel.interior
        self.v_h_rpm, self.v_h_par, self.v_h_desig = tk.StringVar(), tk.StringVar(), tk.StringVar()

        # 1. Relación de transmisión en la caja
        self._banda(f, "RELACIÓN DE TRANSMISIÓN EN LA CAJA DE VELOCIDADES")
        fila = tk.Frame(f, background=FONDO)
        fila.pack(fill="x", pady=4)
        for etq, var in (("RPM DEL MOTOR", self.v_h_rpm), ("PAR MOTOR [N·m]", self.v_h_par)):
            tk.Label(fila, text=etq, fg="#1a1aff", bg="white", font=(FUENTE_UI, 9, "bold"), relief="solid",
                     bd=1, padx=8, pady=3).pack(side="left", padx=(12, 0))
            e = tk.Entry(fila, textvariable=var, width=9, justify="center", bg=H_AMARILLO, relief="solid", bd=1,
                         font=(FUENTE_UI, 10, "bold"))
            e.pack(side="left", ipady=3)
            e.bind("<Return>", lambda _e: self.actualizar_hoja(guardar=True))
            e.bind("<FocusOut>", lambda _e: self.actualizar_hoja(guardar=True))
        ttk.Button(fila, text="Calcular hoja", style="Accion.TButton",
                   command=lambda: self.actualizar_hoja(guardar=True)).pack(side="left", padx=12)
        self.lbl_hoja_aviso = tk.Label(fila, bg=FONDO, fg=ROJO, font=(FUENTE_UI, 8, "bold"))
        self.lbl_hoja_aviso.pack(side="left")
        cuerpo = tk.Frame(f, background=FONDO)
        cuerpo.pack(fill="x")
        izq = tk.Frame(cuerpo, background=FONDO)
        izq.pack(side="left", anchor="n", padx=(12, 18))
        self.fr_h_z = tk.Frame(izq, background=FONDO)
        self.fr_h_z.pack()
        self.btn_h_z = ttk.Button(izq, text="Aplicar dientes", command=self._aplicar_dientes_hoja)
        self.btn_h_z.pack(fill="x", pady=(4, 0))
        self.lbl_h_z = tk.Label(izq, bg=FONDO, fg="#444444", font=(FUENTE_UI, 8), wraplength=170, justify="left")
        self.lbl_h_z.pack(fill="x")
        self.fr_h_caja = tk.Frame(cuerpo, background=FONDO)
        self.fr_h_caja.pack(side="left", anchor="n")

        # 2. Diferencial
        self._banda(f, "CÁLCULO DE LA RELACIÓN DE TRANSMISIÓN DEL DIFERENCIAL")
        self._formula(f, "i_difer = # dientes de la corona / # dientes del piñón de ataque")
        self.fr_h_dif = tk.Frame(f, background=FONDO)
        self.fr_h_dif.pack(anchor="w", padx=12, pady=4)

        # 3. Relación total
        self._banda(f, "CÁLCULO DE LA RELACIÓN TOTAL")
        self._formula(f, "i_total = i_caja · i_difer")
        self.fr_h_total = tk.Frame(f, background=FONDO)
        self.fr_h_total.pack(anchor="w", padx=12, pady=4)

        # 4. Revoluciones del árbol
        self._banda(f, "CÁLCULO DE LAS REVOLUCIONES DEL ÁRBOL DE ACCIONAMIENTO = nA")
        self._formula(f, "n_A = n_M / i_total")
        self.fr_h_arbol = tk.Frame(f, background=FONDO)
        self.fr_h_arbol.pack(anchor="w", padx=12, pady=4)

        # 5. Velocidad del vehículo
        self._banda(f, "VELOCIDAD DEL VEHÍCULO")
        self._formula(f, "Vv = 2 × π × R_din × n_M × 6×10⁻⁵ / i_total      [km/h, con R_din en mm]")
        self.fr_h_vel = tk.Frame(f, background=FONDO)
        self.fr_h_vel.pack(anchor="w", padx=12, pady=4)

        # 6. Neumáticos
        self._banda(f, "NEUMÁTICOS")
        fila = tk.Frame(f, background=FONDO)
        fila.pack(anchor="w", padx=12, pady=4)
        tk.Label(fila, text="Designación del neumático:", bg=FONDO, font=(FUENTE_UI, 9, "bold")).pack(side="left")
        e = tk.Entry(fila, textvariable=self.v_h_desig, width=20, bg=H_AMARILLO, relief="solid", bd=1,
                     font=(FUENTE_UI, 10, "bold"), fg="#1b7a1b")
        e.pack(side="left", padx=6, ipady=2)
        e.bind("<Return>", lambda _e: self._interpretar_neumatico())
        ttk.Button(fila, text="Interpretar", command=self._interpretar_neumatico).pack(side="left", padx=2)
        ttk.Button(fila, text="Aplicar al neumático de la caja", command=self._aplicar_designacion).pack(
            side="left", padx=2)
        tk.Label(fila, text="  Ejemplos: 195/70 R14 86 H  ·  6.45 S 14 4PR", bg=FONDO, fg="#666666",
                 font=(FUENTE_UI, 8)).pack(side="left")
        self.fr_h_desig = tk.Frame(f, background=FONDO)
        self.fr_h_desig.pack(anchor="w", padx=12, pady=4)
        self.fr_h_neu = tk.Frame(f, background=FONDO)
        self.fr_h_neu.pack(anchor="w", padx=12, pady=(4, 16))

    def _banda(self, padre, texto):
        b = tk.Label(padre, text=texto, bg=H_BANDA, fg="black", font=(FUENTE_UI, 10, "bold"), anchor="w",
                     padx=12, pady=4, relief="raised", bd=2)
        b.pack(fill="x", pady=(12, 2), padx=4)

    def _formula(self, padre, texto):
        tk.Label(padre, text=texto, bg="#ffe3c2", font=("Cambria", 11, "italic"), relief="solid", bd=1,
                 padx=12, pady=4).pack(anchor="w", padx=12, pady=2)

    @staticmethod
    def _tabla(padre, encabezados, filas, colores=None, anchos=None):
        """Tabla de celdas con borde, al estilo de la hoja de Excel."""
        for w in padre.winfo_children():
            w.destroy()
        colores = colores or [H_ROSA] * len(encabezados)
        for j, (t, c) in enumerate(zip(encabezados, colores)):
            tk.Label(padre, text=t, bg=c, font=(FUENTE_UI, 9, "bold"), relief="solid", bd=1, padx=6, pady=3,
                     width=(anchos[j] if anchos else 0) or None).grid(row=0, column=j, sticky="nsew")
        for i, fila in enumerate(filas, 1):
            for j, v in enumerate(fila):
                bg = "#eeeeee" if j == 0 else "white"
                tk.Label(padre, text=v, bg=bg, font=(FUENTE_UI, 9, "bold" if j else "normal"), relief="solid",
                         bd=1, padx=6, pady=2, highlightbackground="#e04040",
                         anchor="w" if isinstance(v, str) and j in (0, 1) and len(encabezados) > 3 else "center"
                         ).grid(row=i, column=j, sticky="nsew")

    def _leer_hoja(self):
        try:
            rpm = float(self.v_h_rpm.get().replace(",", "."))
            par = float(self.v_h_par.get().replace(",", "."))
            if rpm <= 0 or par <= 0:
                raise ValueError
            return rpm, par
        except ValueError:
            return None

    def actualizar_hoja(self, guardar=False):
        if not hasattr(self, "fr_h_caja"):
            return
        valores = self._leer_hoja()
        if not valores:
            self.lbl_hoja_aviso.configure(text="Las rpm y el par motor deben ser números positivos.")
            return
        self.lbl_hoja_aviso.configure(text="")
        rpm, par = valores
        c = self.caja
        if guardar:
            c["hoja"] = {"rpm_motor": rpm, "par_motor": par}
        h = hoja.calcular_hoja(self._caja_para_calculo(c), rpm, par)
        filas = h["filas"]

        # Tabla Z1…Zn
        for w in self.fr_h_z.winfo_children():
            w.destroy()
        tk.Label(self.fr_h_z, text="Piñón", bg="white", relief="solid", bd=1, width=7,
                 font=(FUENTE_UI, 9, "bold")).grid(row=0, column=0, sticky="nsew")
        tk.Label(self.fr_h_z, text="# de dientes", bg="white", relief="solid", bd=1, width=11,
                 font=(FUENTE_UI, 9, "bold")).grid(row=0, column=1, sticky="nsew")
        self.v_h_z = {}
        for i, (z, n) in enumerate(h["dientes"], 1):
            tk.Label(self.fr_h_z, text=z + (" (loco)" if z == h["loco"] else ""), bg="white", relief="solid",
                     bd=1).grid(row=i, column=0, sticky="nsew")
            v = tk.StringVar(value=str(n))
            self.v_h_z[z] = v
            if h["editable"]:
                tk.Entry(self.fr_h_z, textvariable=v, width=8, justify="center", bg=H_AMARILLO, relief="solid",
                         bd=1, font=(FUENTE_UI, 10, "bold")).grid(row=i, column=1, sticky="nsew")
            else:
                tk.Label(self.fr_h_z, text=str(n), bg=H_AMARILLO, relief="solid", bd=1,
                         font=(FUENTE_UI, 10, "bold")).grid(row=i, column=1, sticky="nsew")
        if h["editable"]:
            self.btn_h_z.state(["!disabled"])
            self.lbl_h_z.configure(text="Edite los dientes y pulse «Aplicar dientes»: se recalculan todas las marchas.")
        else:
            self.btn_h_z.state(["disabled"])
            self.lbl_h_z.configure(text="Numeración automática a partir de los pares de cada marcha "
                                        "(edítelos en la pestaña «Relaciones»)." if h["dientes"] else
                                   "Esta caja usa relaciones del fabricante (sin número de dientes).")

        self._tabla(self.fr_h_caja, ["Marchas", "Engranajes", "Relación", "RPM", "Par motor [N·m]",
                                     f"Par real (η={h['eta_caja']:g})"],
                    [[f["marcha"].upper() if f["es_reversa"] else f["marcha"], f["formula"],
                      f"{f['i_caja']:.2f} : 1", f"{f['rpm_salida']:.0f}", f"{f['par_salida']:.2f}",
                      f"{f['par_salida_real']:.2f}"] for f in filas],
                    [H_ROSA, H_ROSA, H_CELESTE, H_NARANJA, H_ROSA, H_ROSA])
        dif = [["Zp (piñón de ataque)", h["zp"] if h["zp"] else "—"], ["Zc (corona)", h["zc"] if h["zc"] else "—"],
               ["i diferencial", f"{h['i_dif']:.2f} : 1   ({h['i_dif']:.4f})"]]
        self._tabla(self.fr_h_dif, ["Piñón", "# de dientes"], dif, [H_ROSA, H_VERDE])
        self._tabla(self.fr_h_total, ["Marchas", "i de la caja", "i del diferencial", "I TOTAL"],
                    [[f["marcha"], f"{f['i_caja']:.4f}", f"{h['i_dif']:.4f}", f"{f['i_total']:.1f}"] for f in filas],
                    [H_AMARILLO, H_CELESTE, "#9fd0ff", H_ROSA])
        self._tabla(self.fr_h_arbol, ["Marchas", "rpm del motor n_M", "Revolución del árbol n_A"],
                    [[f["marcha"], f"{rpm:g}", f"{f['n_arbol']:.1f} rpm"] for f in filas],
                    [H_AMARILLO, H_NARANJA, H_VERDE])
        self._tabla(self.fr_h_vel, ["Marchas", "i_total", "n_m [rpm]", "R_din [mm]", "Vv [km/h]"],
                    [[f["marcha"], f"{f['i_total']:.1f}", f"{rpm:g}", f"{h['radios']['r_dinamico']:.3f}",
                      f"{f['vv']:.2f}"] for f in filas],
                    [H_AMARILLO, H_VERDE, "#c9f3ff", H_ROSA, H_NARANJA])
        n = h["neumatico"]
        r = h["radios"]
        fe = n.get("factor_estatico", hoja.FACTOR_ESTATICO)
        fd = n.get("factor_rodadura", hoja.FACTOR_DINAMICO)
        self._tabla(self.fr_h_neu, ["Neumático de la caja", "Valor", "Cálculo"], [
            ["Ring (rin) [pulg]", f"{n['rin']:g}", ""],
            ["Ancho [mm]", f"{n['ancho']:g}", ""],
            ["Relación de aspecto [%]", f"{n['perfil']:g}", ""],
            ["R nominal [mm]", f"{r['r_nominal']:.1f}", f"rin·25.4/2 + ancho·perfil/100"],
            ["R estático [mm]", f"{r['r_estatico']:.3f}", f"{fe:g} · R nominal"],
            ["R dinámico [mm]", f"{r['r_dinamico']:.3f}",
             "radio manual" if n.get("radio_manual") else f"{fd:g} · R nominal  (se usa en Vv)"]],
            [H_VERDE, H_AMARILLO, H_VERDE])

    def _aplicar_dientes_hoja(self):
        try:
            dientes = {z: int(v.get()) for z, v in self.v_h_z.items()}
            hoja.aplicar_dientes(self.caja, dientes)
        except ValueError:
            messagebox.showerror("Dientes", "Cada piñón debe tener un número entero de dientes mayor que cero.")
            return
        self._llenar_relaciones()
        self.calcular(silencioso=True)
        self.dibujar_grafica()
        self.estado.set("Dientes aplicados: se recalcularon todas las marchas.")

    def _interpretar_neumatico(self, silencioso=False):
        try:
            d = hoja.interpretar_designacion(self.v_h_desig.get())
        except ValueError as e:
            if not silencioso:
                messagebox.showerror("Neumático", str(e))
            for w in self.fr_h_desig.winfo_children():
                w.destroy()
            return None
        exp = {
            "ancho": "Ancho del neumático en milímetros (radiales) o en pulgadas (sesgados)",
            "velocidad": "Velocidad máxima permisible",
            "rin": "Diámetro del aro de la rueda en pulgadas",
            "lonas": "Capacidad de carga por clasificación de capas (lonas)",
            "perfil": "Relación de aspecto (altura / ancho del neumático) en porcentaje",
            "construccion": "Tipo de construcción (R = radial)",
            "carga": "Capacidad de transporte de carga (índice de carga)",
        }
        filas = []
        if d["tipo"] == "radial":
            orden = [("ancho", f"{d['ancho']:g} mm"), ("perfil", f"{d['perfil']:g} %"),
                     ("construccion", d["construccion"]), ("rin", f"{d['rin']:g} pulg"),
                     ("carga", d["carga"] or "—"),
                     ("velocidad", f"{d['velocidad']} ({d['vmax']} km/h)" if d["vmax"] else (d["velocidad"] or "—"))]
        else:
            orden = [("ancho", f"{d['ancho_pulg']:g} pulg ({d['ancho']:.0f} mm)"),
                     ("velocidad", f"{d['velocidad']} ({d['vmax']} km/h)" if d["vmax"] else (d["velocidad"] or "—")),
                     ("rin", f"{d['rin']:g} pulg"), ("lonas", f"{d['lonas']} PR")]
        for k, (clave, val) in enumerate(orden, 1):
            filas.append([str(k), val, exp[clave]])
        self._tabla(self.fr_h_desig, ["N.º", "Valor", "Significado"], filas, ["#dddddd", H_AMARILLO, "#dddddd"])
        if d["tipo"] == "radial":
            rr = hoja.radios_neumatico(d["ancho"], d["perfil"], d["rin"],
                                       float(self.v_neu["factor_estatico"].get() or hoja.FACTOR_ESTATICO),
                                       float(self.v_neu["factor_rodadura"].get() or hoja.FACTOR_DINAMICO))
            tk.Label(self.fr_h_desig, bg=FONDO, font=(FUENTE_UI, 9), justify="left",
                     text=f"R nominal = {rr['r_nominal']:.1f} mm   ·   R estático = {rr['r_estatico']:.3f} mm   ·   "
                          f"R dinámico = {rr['r_dinamico']:.3f} mm").grid(row=len(filas) + 1, column=0,
                                                                          columnspan=3, sticky="w", pady=(4, 0))
        else:
            tk.Label(self.fr_h_desig, bg=FONDO, fg=ROJO, font=(FUENTE_UI, 8),
                     text="Neumático sesgado: la designación no indica la relación de aspecto; "
                          "ingrese el radio manualmente para usarlo en los cálculos.").grid(
                row=len(filas) + 1, column=0, columnspan=3, sticky="w")
        return d

    def _aplicar_designacion(self):
        d = self._interpretar_neumatico()
        if not d:
            return
        if d["tipo"] != "radial":
            messagebox.showinfo("Neumático", "Para neumáticos sesgados ingrese el «Radio manual» en el panel izquierdo.")
            return
        self.v_neu["ancho"].set(f"{d['ancho']:g}")
        self.v_neu["perfil"].set(f"{d['perfil']:g}")
        self.v_neu["rin"].set(f"{d['rin']:g}")
        self.v_neu["radio_manual"].set("0")
        self.caja["neumatico"]["designacion"] = self.v_h_desig.get().strip()
        self.calcular(silencioso=True)
        self.dibujar_grafica()
        self.estado.set(f"Neumático {self.v_h_desig.get().strip()} aplicado a la caja.")

    def _tab_resultados(self):
        t = ttk.Frame(self.nb, padding=8)
        self.nb.add(t, text="  Resultados  ")
        t.columnconfigure(0, weight=1)
        t.rowconfigure(1, weight=1)
        self.lbl_resumen = ttk.Label(t, foreground=AZUL, font=(FUENTE_UI, 9, "bold"))
        self.lbl_resumen.grid(row=0, column=0, sticky="w")
        cols = [str(k) for k in range(len(exportar.ENCABEZADO))]
        fr = ttk.Frame(t)
        fr.grid(row=1, column=0, sticky="nsew")
        fr.columnconfigure(0, weight=1)
        fr.rowconfigure(0, weight=1)
        self.tv_res = ttk.Treeview(fr, columns=cols, show="headings", height=10)
        cortos = ["Marcha", "i caja", "i total", "n salida\n[rpm]", "ω salida\n[rad/s]", "n rueda\n[rpm]",
                  "v@n_ref\n[km/h]", "v@n_min\n[km/h]", "v máx\n[km/h]", "T caja teo\n[N·m]",
                  "T caja real\n[N·m]", "T eje teo\n[N·m]", "T eje real\n[N·m]", "F tracc.\n[N]",
                  "φ", "rpm tras\ncambio", "Caída\n[rpm]"]
        for c, et in zip(cols, cortos):
            self.tv_res.heading(c, text=et.replace("\n", " "))
            self.tv_res.column(c, width=82, anchor="e", stretch=True)
        self.tv_res.column("0", width=60, anchor="center")
        self.tv_res.grid(row=0, column=0, sticky="nsew")
        sx = ttk.Scrollbar(fr, orient="horizontal", command=self.tv_res.xview)
        sx.grid(row=1, column=0, sticky="ew")
        self.tv_res.configure(xscrollcommand=sx.set)
        self.tv_res.tag_configure("rev", foreground="#777777")
        ttk.Label(t, text="Valores al régimen de referencia. «teo» = teórico sin pérdidas; "
                          "«real» = considera la eficiencia mecánica. v máx = velocidad máxima teórica "
                          "al régimen máximo (Ec. 11). La caída de rpm se calcula cambiando al régimen de cambio.",
                  style="Info.TLabel", wraplength=1000).grid(row=2, column=0, sticky="w", pady=4)
        lf = ttk.LabelFrame(t, text="Detalle de la marcha seleccionada", padding=6)
        lf.grid(row=3, column=0, sticky="nsew")
        self.txt_det = tk.Text(lf, height=12, font=(FUENTE_MONO, 9), relief="flat", background="white")
        self.txt_det.pack(fill="both", expand=True)

    def _tab_graficas(self):
        t = self.tab_graf = ttk.Frame(self.nb, padding=6)
        self.nb.add(t, text="  Gráficas  ")
        bar = ttk.Frame(t)
        bar.pack(fill="x")
        ttk.Label(bar, text="Gráfica:").pack(side="left")
        self.cb_graf = ttk.Combobox(bar, state="readonly", values=graficas.GRAFICAS, width=50)
        self.cb_graf.current(0)
        self.cb_graf.pack(side="left", padx=4)
        self.cb_graf.bind("<<ComboboxSelected>>", lambda e: self.dibujar_grafica())
        ttk.Button(bar, text="◀", width=3, command=lambda: self._mover_graf(-1)).pack(side="left")
        ttk.Button(bar, text="▶", width=3, command=lambda: self._mover_graf(1)).pack(side="left")
        ttk.Button(bar, text="Guardar PNG…", command=self._guardar_png).pack(side="right")
        self.fr_grafica = ttk.Frame(t)
        self.fr_grafica.pack(fill="both", expand=True, pady=(4, 0))
        self.pg = None

    def _asegurar_grafica(self):
        if self.pg is None:
            self.pg = PanelGrafica(self.fr_grafica)
            self.pg.pack(fill="both", expand=True)
        return self.pg

    def _al_cambiar_pestana(self, _evento=None):
        if self.nb.select() == str(self.tab_graf):
            self.dibujar_grafica()

    def _tab_comparacion(self):
        t = self.tab_comp = ttk.Frame(self.nb, padding=6)
        self.nb.add(t, text="  Comparación  ")
        t.columnconfigure(1, weight=1)
        t.rowconfigure(0, weight=1)
        izq = ttk.Frame(t)
        izq.grid(row=0, column=0, sticky="ns", padx=(0, 6))
        lf = ttk.LabelFrame(izq, text="Condiciones de comparación", padding=6)
        lf.pack(fill="x")
        self.modo_comp = tk.StringVar(value="comunes")
        ttk.Radiobutton(lf, text="Condiciones equivalentes (comunes)", value="comunes",
                        variable=self.modo_comp).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(lf, text="Condiciones propias de cada vehículo", value="propias",
                        variable=self.modo_comp).grid(row=1, column=0, columnspan=2, sticky="w")
        self.v_com, self.e_com = {}, {}
        for k, (clave, et, val) in enumerate(CAMPOS_COMUNES):
            self.v_com[clave] = tk.StringVar(value=str(val))
            ttk.Label(lf, text=et).grid(row=k + 2, column=0, sticky="w")
            self.e_com[clave] = ttk.Entry(lf, textvariable=self.v_com[clave], width=9, justify="right")
            self.e_com[clave].grid(row=k + 2, column=1, padx=(4, 0), pady=1)
        ttk.Button(lf, text="Tomar valores de la caja actual", command=self._comunes_desde_caja).grid(
            row=20, column=0, columnspan=2, sticky="ew", pady=(6, 1))
        ttk.Button(lf, text="Comparar", style="Accion.TButton", command=self.comparar).grid(
            row=21, column=0, columnspan=2, sticky="ew")
        ttk.Label(lf, text="En condiciones comunes solo cambian las relaciones de la caja; "
                           "el torque se toma constante.", style="Info.TLabel", wraplength=230).grid(
            row=22, column=0, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Label(izq, text="Gráfica de comparación:").pack(anchor="w", pady=(10, 0))
        self.cb_comp = ttk.Combobox(izq, state="readonly", values=graficas.GRAFICAS_COMPARACION, width=34)
        self.cb_comp.current(5)
        self.cb_comp.pack(fill="x")
        self.cb_comp.bind("<<ComboboxSelected>>", lambda e: self._dibujar_comp())

        der = ttk.PanedWindow(t, orient="vertical")
        der.grid(row=0, column=1, sticky="nsew")
        # La gráfica comparativa se crea solo cuando el usuario la solicita.
        # Así se evita reservar una segunda figura Matplotlib durante el arranque.
        self.fr_graf_comp = ttk.Frame(der)
        der.add(self.fr_graf_comp, weight=3)
        self.pg_comp = None
        fr = ttk.Frame(der)
        der.add(fr, weight=2)
        self.txt_comp = tk.Text(fr, font=(FUENTE_MONO, 9), wrap="none", background="white")
        sy = ttk.Scrollbar(fr, command=self.txt_comp.yview)
        self.txt_comp.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        self.txt_comp.pack(fill="both", expand=True)

    def _tab_validacion(self):
        t = ttk.Frame(self.nb, padding=8)
        self.nb.add(t, text="  Validación  ")
        t.columnconfigure(0, weight=1)
        t.rowconfigure(2, weight=1)
        bar = ttk.Frame(t)
        bar.grid(row=0, column=0, sticky="ew")
        ttk.Label(bar, text="Marchas (p. ej. 1,3,5; vacío = 1.ª, intermedia y última):").pack(
            side="left")
        self.v_val_marchas = tk.StringVar()
        ttk.Entry(bar, textvariable=self.v_val_marchas, width=12).pack(side="left", padx=4)
        ttk.Button(bar, text="Validar caja actual", command=lambda: self.validar(False)).pack(side="left", padx=2)
        ttk.Button(bar, text="Validar las tres cajas", style="Accion.TButton",
                   command=lambda: self.validar(True)).pack(side="left", padx=2)
        ttk.Button(bar, text="Validar con MATLAB/Octave", command=self.validar_matlab).pack(side="left", padx=2)
        ttk.Label(t, text="Compara un cálculo analítico independiente (fórmulas manuales con el factor 0.377) "
                          "con el resultado del software, al régimen de referencia. Criterio de aceptación: "
                          f"error ≤ {validacion.LIMITE_ERROR:.0f} %. Los datos se toman de la caja tal como "
                          "está en la interfaz (pulse «Calcular» antes).",
                  style="Info.TLabel", wraplength=1000).grid(row=1, column=0, sticky="w", pady=4)
        cols = ("caja", "marcha", "magnitud", "analitico", "software", "error", "cumple")
        self.tv_val = ttk.Treeview(t, columns=cols, show="headings")
        for c, et, w in zip(cols, ("Caja", "Marcha", "Magnitud", "Analítico", "Software", "Error [%]", "≤ 1 %"),
                            (70, 70, 260, 130, 130, 100, 70)):
            self.tv_val.heading(c, text=et)
            self.tv_val.column(c, width=w, anchor="e" if c in ("analitico", "software", "error") else "center")
        self.tv_val.tag_configure("ok", foreground=VERDE)
        self.tv_val.tag_configure("mal", foreground=ROJO)
        self.tv_val.grid(row=2, column=0, sticky="nsew")
        self.lbl_val = ttk.Label(t, font=(FUENTE_UI, 10, "bold"))
        self.lbl_val.grid(row=3, column=0, sticky="w", pady=4)
        self.val_ultima = []

    def _cargar_icono(self):
        """Aplica el icono de GEARLAB a la ventana y a la barra de tareas."""
        assets = datos.carpeta_assets()
        try:
            # PPM es compatible con Tk sin añadir dependencias gráficas.
            self._icono_app = tk.PhotoImage(file=str(assets / "icono.ppm"))
            self.iconphoto(True, self._icono_app)
        except (tk.TclError, OSError):
            self._icono_app = None

        # Windows usa además el ICO para la ventana y la barra de tareas.
        icono_ico = assets / "icono.ico"
        if icono_ico.is_file():
            try:
                self.iconbitmap(default=str(icono_ico))
            except tk.TclError:
                pass

        # Nombre de clase estable para que Linux identifique la aplicación.
        try:
            self.tk.call("wm", "class", self._w, "GEARLAB")
        except tk.TclError:
            pass

    def _tab_busqueda_online(self):
        t = ttk.Frame(self.nb, padding=18)
        self.nb.add(t, text="  Buscar vehículo online  ")
        t.columnconfigure(0, weight=1)
        t.rowconfigure(2, weight=1)

        hero = tk.Frame(t, bg=AZUL, padx=22, pady=18)
        hero.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        tk.Label(hero, text="GEARLAB  /  VEHICLE DATA FINDER", bg=AZUL, fg="#55e2d0",
                 font=(FUENTE_UI, 9, "bold")).pack(anchor="w")
        tk.Label(hero, text="Busca y extrae relaciones de transmisión", bg=AZUL, fg="white",
                 font=(FUENTE_UI, 20, "bold")).pack(anchor="w", pady=(5, 3))
        tk.Label(hero, text="Consulta fuentes públicas internacionales y detecta relaciones de cada marcha, reversa y grupo final.",
                 bg=AZUL, fg="#c5d2e2", font=(FUENTE_UI, 10), wraplength=950,
                 justify="left").pack(anchor="w")

        panel = ttk.LabelFrame(t, text="  IDENTIFICA EL VEHÍCULO  ", padding=14)
        panel.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for col in range(3):
            panel.columnconfigure(col, weight=1)
        self.busqueda_marca = tk.StringVar()
        self.busqueda_modelo = tk.StringVar()
        self.busqueda_anio = tk.StringVar()
        for col, (label, var, ejemplo) in enumerate((
            ("Marca", self.busqueda_marca, "Toyota"),
            ("Modelo", self.busqueda_modelo, "Corolla"),
            ("Año (opcional)", self.busqueda_anio, "2018"),
        )):
            ttk.Label(panel, text=label.upper()).grid(row=0, column=col, sticky="w", padx=6)
            ent = ttk.Entry(panel, textvariable=var, font=(FUENTE_UI, 11))
            ent.grid(row=1, column=col, sticky="ew", padx=6, pady=(4, 8), ipady=5)
            ent.insert(0, "")
            ent.bind("<Return>", lambda _e: self._buscar_vehiculo_online())
        acciones = ttk.Frame(panel)
        acciones.grid(row=2, column=0, columnspan=3, sticky="ew", padx=6)
        self.btn_buscar_online = ttk.Button(
            acciones, text="Buscar y extraer relaciones", style="Accion.TButton",
            command=self._buscar_vehiculo_online)
        self.btn_buscar_online.pack(side="left", padx=(0, 8))
        ttk.Button(acciones, text="Buscar manuales técnicos",
                   command=lambda: self._buscar_vehiculo_online("manual")).pack(side="left")
        self.lbl_busqueda_estado = ttk.Label(panel, text="Listo para consultar fuentes internacionales.",
                                             style="Info.TLabel")
        self.lbl_busqueda_estado.grid(row=3, column=0, columnspan=3, sticky="w", padx=6, pady=(9, 0))

        resultados = ttk.LabelFrame(t, text="  RESULTADOS ENCONTRADOS  ", padding=10)
        resultados.grid(row=2, column=0, sticky="nsew", pady=(0, 10))
        resultados.columnconfigure(0, weight=1)
        resultados.rowconfigure(0, weight=1)
        cols = ("fuente", "tipo", "marchas", "reversa", "diferencial", "url")
        self.tv_online = ttk.Treeview(resultados, columns=cols, show="headings", height=9,
                                      selectmode="browse")
        for col, titulo, ancho in (
            ("fuente", "Fuente / documento", 240),
            ("tipo", "Tipo de fuente", 170),
            ("marchas", "Relaciones detectadas", 190),
            ("reversa", "Reversa", 75),
            ("diferencial", "Diferencial", 90),
            ("url", "Enlace", 260),
        ):
            self.tv_online.heading(col, text=titulo)
            self.tv_online.column(col, width=ancho, anchor="w" if col in ("fuente", "url") else "center")
        self.tv_online.grid(row=0, column=0, sticky="nsew")
        barra = ttk.Scrollbar(resultados, orient="vertical", command=self.tv_online.yview)
        barra.grid(row=0, column=1, sticky="ns")
        self.tv_online.configure(yscrollcommand=barra.set)
        self.tv_online.bind("<<TreeviewSelect>>", self._mostrar_detalle_online)
        self.tv_online.bind("<Double-1>", lambda _e: self._abrir_fuente_online())

        self.txt_detalle_online = tk.Text(resultados, height=4, wrap="word", font=(FUENTE_UI, 9),
                                          bg="#f7f9fc", relief="flat")
        self.txt_detalle_online.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        botones = ttk.Frame(t)
        botones.grid(row=3, column=0, sticky="ew")
        ttk.Button(botones, text="Abrir fuente original", command=self._abrir_fuente_online).pack(side="left")
        ttk.Button(botones, text="Aplicar datos a la caja seleccionada…",
                   style="Accion.TButton", command=self._aplicar_resultado_online).pack(side="left", padx=8)

        aviso = tk.Frame(t, bg="#fff7e6", padx=12, pady=9)
        aviso.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        tk.Label(aviso, text="CONTROL DE CALIDAD", bg="#fff7e6", fg="#8a5710",
                 font=(FUENTE_UI, 9, "bold")).pack(anchor="w")
        tk.Label(aviso, text="La búsqueda propone fuentes y extrae cifras etiquetadas. La categoría de fuente no certifica que los valores correspondan a tu motor, mercado o código de caja. Comprueba la ficha técnica original antes de importar. Nada se modifica hasta que confirmes.",
                 bg="#fff7e6", fg="#765a32", font=(FUENTE_UI, 9), wraplength=1000,
                 justify="left").pack(anchor="w", pady=(3, 0))
        self._online_resultados = []

    def _datos_busqueda(self):
        marca = self.busqueda_marca.get().strip()
        modelo_veh = self.busqueda_modelo.get().strip()
        anio = self.busqueda_anio.get().strip()
        if not marca or not modelo_veh:
            messagebox.showwarning("Faltan datos", "Escribe al menos la marca y el modelo del vehículo.")
            return None
        if anio and (not anio.isdigit() or len(anio) != 4):
            messagebox.showwarning("Año no válido", "El año es opcional; si lo indicas, usa cuatro dígitos.")
            return None
        return marca, modelo_veh, anio

    def _buscar_vehiculo_online(self, tipo="relaciones"):
        datos_busqueda = self._datos_busqueda()
        if not datos_busqueda:
            return
        marca, modelo_veh, anio = datos_busqueda
        if tipo == "manual":
            consulta = f'"{marca}" "{modelo_veh}" {anio} workshop service manual transmission gear ratios final drive'
            webbrowser.open("https://www.google.com/search?q=" + quote_plus(consulta))
            return
        self.tv_online.delete(*self.tv_online.get_children())
        self.txt_detalle_online.delete("1.0", "end")
        self._online_resultados = []
        self.btn_buscar_online.configure(state="disabled")
        self.lbl_busqueda_estado.configure(text="Consultando fuentes internacionales…")
        def tarea():
            try:
                resultados = busqueda_online.buscar_relaciones(marca, modelo_veh, anio)
                error = None
            except Exception as exc:
                resultados, error = [], str(exc)
            self.after(0, lambda: self._mostrar_resultados_online(resultados, error))
        threading.Thread(target=tarea, daemon=True).start()

    def _mostrar_resultados_online(self, resultados, error):
        self.btn_buscar_online.configure(state="normal")
        if error:
            self.lbl_busqueda_estado.configure(text=f"No se pudo completar la búsqueda: {error}")
            return
        if not resultados:
            consulta = f'"{self.busqueda_marca.get().strip()}" "{self.busqueda_modelo.get().strip()}" {self.busqueda_anio.get().strip()} transmission gearbox ratios workshop manual'
            enlace = "https://www.google.com/search?q=" + quote_plus(consulta)
            self._online_resultados = [{
                "titulo": "Abrir búsqueda ampliada en Google",
                "url": enlace,
                "fragmento": "El buscador integrado no devolvió documentos en esta consulta. Este enlace abre una búsqueda web ampliada; no representa una ficha técnica ni datos verificados.",
                "tipo_fuente": "Enlace de búsqueda — no es documento",
                "marchas": {}, "reversa": None, "diferencial": None,
            }]
            item = self._online_resultados[0]
            self.tv_online.insert("", "end", iid="0", values=(
                item["titulo"], item["tipo_fuente"], "Sin cifras", "—", "—", item["url"]))
            self.lbl_busqueda_estado.configure(text="0 documentos encontrados. Se ofrece un enlace para continuar la búsqueda en la web.")
            self.txt_detalle_online.insert("end", item["fragmento"] + "\n\nEnlace: " + enlace)
            return
        self._online_resultados = resultados
        for i, item in enumerate(resultados):
            marchas = ", ".join(f"{n}ª: {v:g}" for n, v in sorted(item["marchas"].items())) or "Sin cifras etiquetadas"
            self.tv_online.insert("", "end", iid=str(i), values=(
                item["titulo"][:90], item.get("tipo_fuente", "Fuente secundaria — verificar"), marchas,
                f'{item["reversa"]:g}' if item["reversa"] is not None else "—",
                f'{item["diferencial"]:g}' if item["diferencial"] is not None else "—", item["url"]))
        detectados = sum(bool(x["marchas"] or x["reversa"] is not None or x["diferencial"] is not None)
                         for x in resultados)
        self.lbl_busqueda_estado.configure(
            text=f"{len(resultados)} documentos/propuestas encontrados · {detectados} con cifras etiquetadas. Revisa la fuente original.")
        if not detectados:
            self.txt_detalle_online.insert("end", "Se encontraron fuentes, pero sus fragmentos no contienen relaciones claramente etiquetadas. Abre los documentos para revisar las tablas originales.")

    def _resultado_online_seleccionado(self):
        seleccion = self.tv_online.selection()
        if not seleccion:
            messagebox.showinfo("Resultados", "Selecciona primero una fuente.")
            return None
        return self._online_resultados[int(seleccion[0])]

    def _mostrar_detalle_online(self, _evento=None):
        item = self._resultado_online_seleccionado()
        if not item:
            return
        self.txt_detalle_online.delete("1.0", "end")
        self.txt_detalle_online.insert("end", item["fragmento"] + "\n\nFuente: " + item["url"])

    def _abrir_fuente_online(self):
        item = self._resultado_online_seleccionado()
        if item:
            webbrowser.open(item["url"])

    def _aplicar_resultado_online(self):
        item = self._resultado_online_seleccionado()
        if not item:
            return
        marchas = item["marchas"]
        reversa = item["reversa"]
        diferencial = item["diferencial"]
        if not marchas and reversa is None and diferencial is None:
            messagebox.showwarning("Sin relaciones", "Esta fuente no contiene cifras etiquetadas que se puedan aplicar.")
            return
        resumen = ", ".join(f"{n}ª={v:g}" for n, v in sorted(marchas.items()))
        resumen += f" · Reversa={reversa:g}" if reversa is not None else ""
        resumen += f" · Diferencial={diferencial:g}" if diferencial is not None else ""
        if not messagebox.askyesno(
            "Confirmar importación",
            f"Se aplicarán los datos detectados a «{self.caja['nombre']}»:\n\n{resumen}\n\n"
            f"Fuente: {item['titulo']}\n\n¿Deseas continuar?"):
            return
        caja = self.caja
        vehiculo = caja.get("vehiculo", {})
        faltan = [etiqueta for clave, etiqueta in (
            ("motor", "motorización"), ("mercado", "mercado"), ("codigo_transmision", "código de transmisión"))
            if not str(vehiculo.get(clave, "")).strip()]
        if faltan:
            messagebox.showwarning(
                "Identificación incompleta",
                "Antes de importar relaciones, completa estos datos en «Datos y fuente de la caja…»: "
                + ", ".join(faltan) + ". Así evitamos asignar relaciones de otra versión del vehículo.")
            return
        aplicadas = 0
        for numero, relacion in marchas.items():
            indice = numero - 1
            if indice < len(caja["marchas"]):
                caja["marchas"][indice]["pares"] = []
                caja["marchas"][indice]["relacion"] = round(relacion, 6)
                aplicadas += 1
        if reversa is not None and caja.get("reversa") is not None:
            caja["reversa"]["pares"] = []
            caja["reversa"]["relacion"] = round(reversa, 6)
        if diferencial is not None:
            caja["diferencial"]["pares"] = []
            caja["diferencial"]["relacion"] = round(diferencial, 6)
        vehiculo = caja.setdefault("vehiculo", {})
        vehiculo.update({"marca": self.busqueda_marca.get().strip(),
                         "modelo": self.busqueda_modelo.get().strip(),
                         "anio": self.busqueda_anio.get().strip()})
        caja["fuente"] = f"{item['titulo']} — {item['url']}"
        nota = "Importado desde fragmento de búsqueda web; verificar manual original, motor, mercado y código de transmisión."
        caja.setdefault("supuestos", [])
        if nota not in caja["supuestos"]:
            caja["supuestos"].append(nota)
        # Una propuesta web siempre queda marcada como no verificada.
        caja["datos_ejemplo"] = True
        try:
            datos.guardar(self.datos)
        except OSError as exc:
            messagebox.showerror("Guardar datos", f"No se pudo guardar la importación: {exc}")
            return
        self.cargar_caja(self.idx)
        self._llenar_relaciones()
        self.calcular(silencioso=True)
        self.dibujar_grafica()
        self.estado.set(f"Se importaron {aplicadas} relaciones de marcha desde la fuente seleccionada.")
        messagebox.showinfo("Importación aplicada",
                            f"Datos guardados en {self.caja['nombre']}.\n"
                            "Verifica el documento original antes de utilizar los resultados en un informe.")

    def _tab_ecuaciones(self):
        t = ttk.Frame(self.nb, padding=8)
        self.nb.add(t, text="  Ecuaciones / Acerca de  ")
        txt = tk.Text(t, font=(FUENTE_MONO, 9), wrap="word", background="white")
        txt.pack(fill="both", expand=True)
        p = self.datos["proyecto"]
        txt.insert("end", f"{p['titulo']}\nVersión {p.get('version', '1.0')}\n{p.get('institucion', '')}\n"
                          f"Autores: {', '.join(p.get('autores', []))}\n\n")
        txt.insert("end", "ARQUITECTURA MULTILENGUAJE\n"
                   "  • Python: motor de cálculo, interfaz de escritorio (Tkinter) y gráficas (Matplotlib).\n"
                   "  • JavaScript / HTML / CSS: reporte interactivo que recalcula en el navegador con un\n"
                   "    modelo propio en JS y muestra la verificación cruzada Python ↔ JavaScript.\n"
                   "  • MATLAB / GNU Octave: validación independiente de los cálculos (matlab/validar_cajas.m).\n\n")
        txt.insert("end", "MODELO MATEMÁTICO\n" + (modelo.__doc__ or ""))
        txt.insert("end", "\n\nDATOS\nLos datos editados se guardan en: " + str(datos.ruta_usuario()) +
                   "\nCada caja indica su fuente técnica y los supuestos utilizados (botón «Datos y fuente de la caja»).")
        txt.configure(state="disabled")

    # ------------------------------------------------------- Formulario
    @property
    def caja(self) -> dict:
        return self.datos["cajas"][self.idx]

    def cargar_caja(self, idx: int):
        self.idx = idx
        c = self.caja
        self.cb_caja.current(idx)
        m, n, ef = c["motor"], c["neumatico"], c["eficiencia"]
        for clave in self.v_motor:
            self.v_motor[clave].set(f"{m.get(clave, 0):g}")
        for clave in self.v_neu:
            self.v_neu[clave].set(f"{n.get(clave, VALORES_NEU.get(clave, 0)) or 0:g}")
        self.usar_curva.set(m.get("usar_curva", True))
        self.v_dif_pares.set(pares_a_texto(c["diferencial"].get("pares")))
        self.v_dif.set(f"{datos.relacion_de(c['diferencial']):.4f}")
        self.v_eta_c.set(f"{ef['caja']:g}")
        self.v_eta_d.set(f"{ef['diferencial']:g}")
        self._info_caja()
        self._llenar_relaciones()
        self._selector_marchas()
        rpm, par = hoja.valores_por_defecto(c)
        self.v_h_rpm.set(f"{rpm:g}")
        self.v_h_par.set(f"{par:g}")
        self.v_h_desig.set(n.get("designacion", f"{n['ancho']:g}/{n['perfil']:g} R{n['rin']:g}"))
        self._interpretar_neumatico(silencioso=True)

    def _info_caja(self):
        c = self.caja
        v = c.get("vehiculo", {})
        partes = [v.get(k) for k in ("marca", "modelo", "anio", "motor") if v.get(k)]
        if v.get("codigo_transmision"):
            partes.append(f"transmisión {v['codigo_transmision']}")
        self.lbl_vehiculo.configure(text=(" · ".join(partes) + "\n" if partes else "") + f"Fuente: {c.get('fuente', '')}")
        self.lbl_aviso.configure(text="⚠ DATOS DE EJEMPLO — reemplazar por los datos reales antes de presentar."
                                 if c.get("datos_ejemplo") else "")
        m = c["motor"]
        npts = len(m.get("curva_torque") or [])
        if npts >= 2 and self.usar_curva.get():
            self.lbl_curva.configure(text=f"Curva con {npts} puntos — " +
                                     ("real (fuente técnica)" if m.get("curva_es_real") else "aproximada (supuesto)"))
        else:
            self.lbl_curva.configure(text="Torque constante (supuesto)")

    def _llenar_relaciones(self):
        self.tv_rel.delete(*self.tv_rel.get_children())
        c = self.caja
        rels = [datos.relacion_de(g) for g in c["marchas"]]
        for k, g in enumerate(c["marchas"]):
            phi = f"{rels[k] / rels[k + 1]:.3f}" if k + 1 < len(rels) and rels[k + 1] > 0 else "—"
            self.tv_rel.insert("", "end", iid=f"g{k}", values=(
                g["nombre"], pares_a_texto(g.get("pares")) or "—", f"{rels[k]:.4f}", phi,
                "Número de dientes" if g.get("pares") else ("Directa" if abs(rels[k] - 1) < 1e-9 else "Fabricante / dato")))
        if c.get("reversa"):
            r = c["reversa"]
            self.tv_rel.insert("", "end", iid="rev", values=(
                "R", pares_a_texto(r.get("pares")) or "—", f"{datos.relacion_de(r):.4f}", "—",
                "Número de dientes" if r.get("pares") else "Fabricante / dato"))

    def _selector_marchas(self):
        for w in self.fr_sel.winfo_children():
            w.destroy()
        previas = [v.get() for v in self.sel_marchas]
        self.sel_marchas = []
        for k, g in enumerate(self.caja["marchas"]):
            v = tk.BooleanVar(value=previas[k] if k < len(previas) else True)
            ttk.Checkbutton(self.fr_sel, text=g["nombre"], variable=v, command=self._cambio_seleccion).pack(
                side="left", padx=2)
            self.sel_marchas.append(v)
        nombres = [g["nombre"] for g in self.caja["marchas"]] + (["R"] if self.caja.get("reversa") else [])
        self.cb_marcha.configure(values=nombres)
        self.cb_marcha.current(0)

    def _marcar(self, valor):
        for v in self.sel_marchas:
            v.set(valor)
        self._cambio_seleccion()

    def _cambio_seleccion(self):
        self._llenar_resultados()
        self.dibujar_grafica()

    def seleccion(self):
        return [k for k, v in enumerate(self.sel_marchas) if v.get()]

    def _sel_relacion(self, _e=None):
        s = self.tv_rel.selection()
        if not s:
            return
        g = self.caja["reversa"] if s[0] == "rev" else self.caja["marchas"][int(s[0][1:])]
        self.v_g_nombre.set("R" if s[0] == "rev" else g["nombre"])
        self.v_g_pares.set(pares_a_texto(g.get("pares")))
        self.v_g_rel.set(f"{datos.relacion_de(g):.4f}")

    def _aplicar_marcha(self):
        s = self.tv_rel.selection()
        if not s:
            messagebox.showinfo("Editar marcha", "Seleccione una marcha de la tabla.")
            return
        try:
            pares = texto_a_pares(self.v_g_pares.get())
            rel = relacion_desde_pares(pares) if pares else float(self.v_g_rel.get().replace(",", "."))
            if rel <= 0:
                raise ValueError("La relación debe ser mayor que cero.")
        except ValueError as e:
            messagebox.showerror("Dato no válido", str(e))
            return
        if s[0] == "rev":
            g = self.caja["reversa"]
        else:
            g = self.caja["marchas"][int(s[0][1:])]
            g["nombre"] = self.v_g_nombre.get().strip() or g["nombre"]
        if [list(map(int, x)) for x in g.get("pares") or []] != pares and self.caja.get("dientes"):
            hoja.olvidar_numeracion(self.caja)  # la tabla Z1…Zn ya no corresponde
        g["pares"], g["relacion"] = pares, round(rel, 6)
        self._tras_editar_marchas(s[0])

    def _anadir_marcha(self):
        z = len(self.caja["marchas"])
        ultima = datos.relacion_de(self.caja["marchas"][-1]) if z else 1.0
        self.caja["marchas"].append({"nombre": f"{z + 1}.ª", "pares": [], "relacion": round(ultima * 0.8, 4)})
        self._tras_editar_marchas(f"g{z}")

    def _eliminar_marcha(self):
        s = self.tv_rel.selection()
        if not s or s[0] == "rev":
            messagebox.showinfo("Eliminar marcha", "Seleccione una marcha de avance.")
            return
        if len(self.caja["marchas"]) <= 1:
            messagebox.showerror("Eliminar marcha", "La caja debe tener al menos una marcha.")
            return
        del self.caja["marchas"][int(s[0][1:])]
        self.sel_marchas = []
        self._tras_editar_marchas(None)

    def _tras_editar_marchas(self, sel):
        self._llenar_relaciones()
        self._selector_marchas()
        if sel and self.tv_rel.exists(sel):
            self.tv_rel.selection_set(sel)
        self.calcular(silencioso=True)
        self.dibujar_grafica()

    def _leer_formulario(self) -> list[str]:
        """Lee y valida los campos; si son válidos los guarda en la caja. Devuelve errores."""
        errores = []

        def num(var, entry, nombre, minimo, maximo):
            entry.configure(style="TEntry")
            try:
                x = float(var.get().replace(",", "."))
                if not minimo <= x <= maximo:
                    raise ValueError
                return x
            except ValueError:
                entry.configure(style="Error.TEntry")
                errores.append(f"«{nombre}» debe ser un número entre {minimo:g} y {maximo:g}.")
                return None

        m = {c: num(self.v_motor[c], self.e_motor[c], et, a, b) for c, et, a, b in CAMPOS_MOTOR}
        n = {c: num(self.v_neu[c], self.e_neu[c], et, a, b) for c, et, a, b in CAMPOS_NEUMATICO}
        eta_c = num(self.v_eta_c, self.e_eta_c, "Eficiencia caja", 0.01, 1.0)
        eta_d = num(self.v_eta_d, self.e_eta_d, "Eficiencia grupo final", 0.01, 1.0)
        self.e_dif_pares.configure(style="TEntry")
        try:
            pares_dif = texto_a_pares(self.v_dif_pares.get())
        except ValueError as e:
            self.e_dif_pares.configure(style="Error.TEntry")
            errores.append(str(e))
            pares_dif = []
        i_dif = relacion_desde_pares(pares_dif) if pares_dif else num(
            self.v_dif, self.e_dif, "Relación diferencial", 0.1, 20)
        if errores:
            return errores
        if m["rpm_min"] >= m["rpm_max"]:
            errores.append("El régimen mínimo debe ser menor que el máximo.")
        if not m["rpm_min"] <= m["rpm_ref"] <= m["rpm_max"]:
            errores.append("El régimen de referencia debe estar entre el mínimo y el máximo.")
        if not m["rpm_min"] < m["rpm_cambio"] <= m["rpm_max"]:
            errores.append("El régimen de cambio debe estar entre el mínimo y el máximo.")
        if errores:
            return errores
        c = self.caja
        c["motor"].update(m)
        c["motor"]["usar_curva"] = self.usar_curva.get()
        c["neumatico"].update(n)
        c["eficiencia"] = {"caja": eta_c, "diferencial": eta_d}
        c["diferencial"] = {"pares": pares_dif, "relacion": round(i_dif, 6)}
        self.v_dif.set(f"{i_dif:.4f}")
        return []

    def _caja_para_calculo(self, caja: dict) -> dict:
        """Copia de la caja aplicando la opción «usar curva de torque»."""
        c = datos.copia(caja)
        if not c["motor"].get("usar_curva", True):
            c["motor"]["curva_torque"] = []
        return c

    # ----------------------------------------------------------- Acciones
    def _auto(self, _e=None):
        if self.auto.get():
            self.calcular(silencioso=True)
            self.dibujar_grafica()

    def calcular(self, silencioso=False):
        errores = self._leer_formulario()
        if errores:
            self.estado.set("Datos no válidos: " + errores[0])
            if not silencioso:
                messagebox.showerror("Validación de datos", "\n".join(errores))
            return False
        p = datos.parametros_desde_caja(self._caja_para_calculo(self.caja))
        err, adv = modelo.validar_parametros(p)
        if err:
            self.estado.set("Datos no válidos: " + err[0])
            if not silencioso:
                messagebox.showerror("Validación de datos", "\n".join(err))
            return False
        self.res = calcular(p)
        self._info_caja()
        d = diametro_neumatico_mm(self.caja["neumatico"]["ancho"], self.caja["neumatico"]["perfil"],
                                  self.caja["neumatico"]["rin"])
        self.lbl_neu.configure(text=f"Diámetro exterior {d:.1f} mm · radio efectivo r_d = {p.radio * 1000:.1f} mm")
        self._llenar_relaciones()
        self._llenar_resultados()
        self.actualizar_hoja()
        msg = f"Cálculo realizado — {p.nombre}."
        if adv:
            msg += "  Advertencia: " + " ".join(adv)
        self.estado.set(msg)
        return True

    def _llenar_resultados(self):
        self.tv_res.delete(*self.tv_res.get_children())
        if not self.res:
            return
        sel = set(self.seleccion())
        filas = exportar.filas_resultados(self.res)
        for k, f in enumerate(filas):
            es_rev = k >= len(self.res.marchas)
            if not es_rev and k not in sel:
                continue
            dec = [None, 4, 4, 0, 1, 0, 1, 1, 1, 1, 1, 1, 1, 0, 3, 0, 0]
            vals = [f[0]] + [fmt(x, d) for x, d in zip(f[1:], dec[1:])]
            self.tv_res.insert("", "end", values=vals, tags=("rev",) if es_rev else ())
        r = self.res
        self.lbl_resumen.configure(
            text=f"{r.p.nombre}   |   i_d = {r.p.i_dif:.3f}   r_d = {r.p.radio:.3f} m   η = {r.p.eta_total:.3f}   "
                 f"n_ref = {r.p.rpm_ref:.0f} rpm   T_m(n_ref) = {float(r.p.curva(r.p.rpm_ref)):.1f} N·m   |   "
                 f"abertura = {r.abertura:.2f}   φ medio = {r.escalonamiento_medio:.3f}   |   {r.p.curva.descripcion}")
        self._detalle()

    def _detalle(self):
        if not self.res:
            return
        nombre = self.cb_marcha.get()
        todas = self.res.marchas + ([self.res.reversa] if self.res.reversa else [])
        m = next((x for x in todas if x.marcha == nombre), todas[0])
        p = self.res.p
        t_m = float(p.curva(p.rpm_ref))
        L = [f"Marcha {m.marcha}  —  {p.nombre}",
             f"  Relación de la marcha           i_k   = {m.i_caja:.4f}",
             f"  Relación total                  i_t   = i_k·i_d = {m.i_caja:.4f}·{p.i_dif:.4f} = {m.i_total:.4f}",
             f"  Velocidad eje de salida         n_s   = {p.rpm_ref:.0f}/{m.i_caja:.4f} = {m.n_salida_ref:.1f} rpm "
             f"({m.w_salida_ref:.2f} rad/s)",
             f"  Velocidad de la rueda           n_r   = {m.n_rueda_ref:.1f} rpm",
             f"  Velocidad del vehículo          v     = 0.377·{p.radio:.4f}·{p.rpm_ref:.0f}/{m.i_total:.4f} "
             f"= {m.v_ref:.2f} km/h",
             f"  Velocidad máx. teórica          v_max = {m.v_max:.2f} km/h a {p.rpm_max:.0f} rpm",
             f"  Torque motor @ n_ref            T_m   = {t_m:.1f} N·m ({p.curva.descripcion})",
             f"  Torque salida caja              T_s   = {m.t_salida_teo:.1f} N·m teórico | {m.t_salida_real:.1f} N·m real "
             f"(η_c = {p.eta_caja})",
             f"  Torque en el eje motriz         T_r   = {m.t_rueda_teo:.1f} N·m teórico | {m.t_rueda_real:.1f} N·m real "
             f"(η = {p.eta_total:.4f})",
             f"  Fuerza de tracción              F     = {m.fuerza_real:.0f} N"]
        if m.escalonamiento:
            L += [f"  Escalonamiento al cambio sig.   φ     = {m.escalonamiento:.4f}",
                  f"  Régimen tras el cambio          n_2   = {p.rpm_cambio:.0f}/{m.escalonamiento:.4f} "
                  f"= {m.rpm_tras_cambio:.0f} rpm  (caída {m.caida_rpm:.0f} rpm)"]
        self.txt_det.delete("1.0", "end")
        self.txt_det.insert("end", "\n".join(L))

    def generar_graficas(self):
        if self.calcular():
            self.nb.select(self.tab_graf)
            self.dibujar_grafica()

    def dibujar_grafica(self):
        if self.pg is None and self.nb.select() != str(self.tab_graf):
            return
        panel = self._asegurar_grafica()
        if not self.res:
            panel.mensaje("Corrija los datos y pulse «Calcular».")
            return
        sel = self.seleccion()
        if not sel:
            panel.mensaje("Seleccione al menos una marcha en la pestaña «Relaciones».")
            return
        graficas.dibujar(panel.fig, self.cb_graf.current(), self.res, sel)
        panel.canvas.draw_idle()

    def _mover_graf(self, d):
        self.cb_graf.current((self.cb_graf.current() + d) % len(graficas.GRAFICAS))
        self.dibujar_grafica()

    def _guardar_png(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png"), ("PDF", "*.pdf")],
                                            initialfile=f"caja{self.idx + 1}_grafica{self.cb_graf.current() + 1}.png")
        if ruta:
            self.pg.fig.savefig(ruta, dpi=200)
            self.estado.set(f"Gráfica guardada en {ruta}")

    def _cambiar_caja(self, _e=None):
        nuevo = self.cb_caja.current()
        if nuevo == self.idx:
            return
        errores = self._leer_formulario()
        if errores:
            messagebox.showerror("Validación de datos",
                                 "Corrija los datos de la caja actual antes de cambiar:\n\n" + "\n".join(errores))
            self.cb_caja.current(self.idx)
            return
        self.sel_marchas = []
        self.cargar_caja(nuevo)
        self.calcular(silencioso=True)
        self.dibujar_grafica()

    def guardar(self):
        if self._leer_formulario():
            messagebox.showerror("Guardar", "Hay datos no válidos; corríjalos antes de guardar.")
            return
        try:
            ruta = datos.guardar(self.datos)
            self.estado.set(f"Datos guardados en {ruta}")
        except OSError as e:
            messagebox.showerror("Guardar", f"No se pudo guardar: {e}")

    def restaurar(self):
        if not messagebox.askyesno("Restaurar", "¿Restaurar los valores predeterminados de esta caja? "
                                                "Se perderán los cambios no guardados."):
            return
        pred = datos.cargar_predeterminados()
        cid = self.caja["id"]
        orig = next((c for c in pred["cajas"] if c["id"] == cid), None)
        if orig:
            self.datos["cajas"][self.idx] = orig
            self.sel_marchas = []
            self.cargar_caja(self.idx)
            self.calcular(silencioso=True)
            self.dibujar_grafica()

    # -------------------------------------------------------- Comparación
    def ir_comparacion(self):
        self.nb.select(self.tab_comp)
        self.comparar()

    def _comunes_desde_caja(self):
        if not self.res:
            return
        p = self.res.p
        vals = dict(rpm_min=p.rpm_min, rpm_max=p.rpm_max, rpm_ref=p.rpm_ref, rpm_cambio=p.rpm_cambio,
                    torque=float(p.curva(p.rpm_ref)), radio=round(p.radio, 4), i_dif=round(p.i_dif, 4),
                    eta_caja=p.eta_caja, eta_dif=p.eta_dif)
        for k, v in vals.items():
            self.v_com[k].set(f"{v:g}")

    def _leer_comunes(self):
        errores, out = [], {}
        lim = dict(rpm_min=(1, 20000), rpm_max=(1, 20000), rpm_ref=(1, 20000), rpm_cambio=(1, 20000),
                   torque=(1, 5000), radio=(0.1, 1.0), i_dif=(0.1, 20), eta_caja=(0.01, 1), eta_dif=(0.01, 1))
        for clave, et, _ in CAMPOS_COMUNES:
            e = self.e_com[clave]
            e.configure(style="TEntry")
            try:
                x = float(self.v_com[clave].get().replace(",", "."))
                a, b = lim[clave]
                if not a <= x <= b:
                    raise ValueError
                out[clave] = x
            except ValueError:
                e.configure(style="Error.TEntry")
                errores.append(f"«{et}» no es válido ({lim[clave][0]:g} – {lim[clave][1]:g}).")
        if not errores:
            if out["rpm_min"] >= out["rpm_max"]:
                errores.append("El régimen mínimo debe ser menor que el máximo.")
            elif not out["rpm_min"] <= out["rpm_ref"] <= out["rpm_max"] or \
                    not out["rpm_min"] < out["rpm_cambio"] <= out["rpm_max"]:
                errores.append("Los regímenes de referencia y de cambio deben estar entre el mínimo y el máximo.")
        return out, errores

    def calcular_comparacion(self):
        if self._leer_formulario():
            raise ValueError("Corrija los datos de la caja actual.")
        if self.modo_comp.get() == "comunes":
            com, err = self._leer_comunes()
            if err:
                raise ValueError("\n".join(err))
            self.titulo_comp = (f"Condiciones equivalentes: {com['rpm_min']:.0f}–{com['rpm_max']:.0f} rpm, "
                                f"T = {com['torque']:.0f} N·m (constante), r_d = {com['radio']:.3f} m, "
                                f"i_d = {com['i_dif']:.3f}, η = {com['eta_caja'] * com['eta_dif']:.3f}")
        else:
            com = None
            self.titulo_comp = "Condiciones propias de cada vehículo"
        lista = []
        for c in self.datos["cajas"]:
            p = datos.parametros_desde_caja(self._caja_para_calculo(c), com)
            err, _ = modelo.validar_parametros(p)
            if err:
                raise ValueError(f"{c['nombre']}: " + " ".join(err))
            lista.append(calcular(p))
        self.res_comp = lista
        return lista

    def comparar(self):
        try:
            lista = self.calcular_comparacion()
        except ValueError as e:
            messagebox.showerror("Comparación", str(e))
            return
        self._dibujar_comp()
        txt = analisis.generar_informe(lista, self.titulo_comp)
        leyenda = "\n".join(f"  Caja {j + 1} = {r.p.nombre}" for j, r in enumerate(lista))
        self.txt_comp.delete("1.0", "end")
        self.txt_comp.insert("end", leyenda + "\n\n" + txt)
        self.estado.set("Comparación realizada — " + self.titulo_comp)

    def _dibujar_comp(self):
        if not self.res_comp:
            return
        if self.pg_comp is None:
            self.pg_comp = PanelGrafica(self.fr_graf_comp, figsize=(9, 5))
            self.pg_comp.pack(fill="both", expand=True)
        graficas.dibujar_comparacion(self.pg_comp.fig, self.cb_comp.current(), self.res_comp, self.titulo_comp)
        self.pg_comp.canvas.draw_idle()

    # ---------------------------------------------------------- Validación
    def validar(self, todas: bool):
        if self._leer_formulario():
            messagebox.showerror("Validación", "Corrija los datos de la caja actual.")
            return
        marchas = None
        txt = self.v_val_marchas.get().strip()
        if txt:
            try:
                marchas = sorted({int(x) - 1 for x in re.split(r"[,; ]+", txt) if x})
            except ValueError:
                messagebox.showerror("Validación", "Indique las marchas como números separados por comas.")
                return
        self.tv_val.delete(*self.tv_val.get_children())
        indices = range(len(self.datos["cajas"])) if todas else [self.idx]
        self.val_ultima = []
        total = mal = 0
        for j in indices:
            caja = self._caja_para_calculo(self.datos["cajas"][j])
            z = len(caja["marchas"])
            sel = [k for k in marchas if 0 <= k < z] if marchas else None
            filas = validacion.validar(caja, sel)
            self.val_ultima.append((f"Caja {j + 1}", filas))
            for f in filas:
                total += 1
                mal += not f["cumple"]
                self.tv_val.insert("", "end", tags=("ok" if f["cumple"] else "mal",), values=(
                    f"Caja {j + 1}", f["marcha"], f"{f['magnitud']} [{f['unidad']}]", f"{f['analitico']:.4f}",
                    f"{f['software']:.4f}", f"{f['error']:.5f}", "✔" if f["cumple"] else "✘"))
        emax = max((f["error"] for _, fs in self.val_ultima for f in fs), default=0)
        self.lbl_val.configure(
            text=f"{total - mal}/{total} comparaciones cumplen el criterio (error máximo {emax:.4f} %)."
                 + ("" if not mal else "  Revise las filas en rojo."),
            foreground=VERDE if not mal else ROJO)

    # ------------------------------------------------------------ Exportar
    def exportar(self):
        if not self.calcular():
            return
        carpeta = filedialog.askdirectory(title="Seleccione la carpeta donde exportar los resultados")
        if not carpeta:
            return
        carpeta = Path(carpeta) / "resultados_cajas"
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
            self.config(cursor="watch")
            self.update_idletasks()
            propias = [calcular(datos.parametros_desde_caja(self._caja_para_calculo(c))) for c in self.datos["cajas"]]
            try:
                lista = self.calcular_comparacion()
                comp = {"titulo": self.titulo_comp, "resultados": lista}
                txt = analisis.generar_informe(lista, self.titulo_comp)
            except ValueError:
                comp, txt = None, ""
            val = [(f"Caja {j + 1}", validacion.validar(self._caja_para_calculo(c)))
                   for j, c in enumerate(self.datos["cajas"])]
            generados = []
            try:
                hojas = []
                for j, c in enumerate(self.datos["cajas"]):
                    rpm_h, par_h = hoja.valores_por_defecto(c)
                    hojas.append((f"caja {j + 1}", hoja.calcular_hoja(self._caja_para_calculo(c), rpm_h, par_h)))
                generados.append(exportar.exportar_excel(carpeta / "resultados.xlsx", propias, val, txt, comp, hojas))
            except ImportError:
                pass
            generados += exportar.exportar_csv(carpeta, propias)
            if txt:
                (carpeta / "analisis_comparativo.txt").write_text(txt, encoding="utf-8")
            generados.append(exportar.exportar_graficas(carpeta / "graficas", propias, comp))
            cajas_calc = [self._caja_para_calculo(c) for c in self.datos["cajas"]]
            multilenguaje.generar_reporte_html(carpeta / "reporte_interactivo.html", self.datos["proyecto"],
                                               cajas_calc, txt)
            exportar.exportar_validacion_csv(carpeta / "validacion_python.csv", cajas_calc)
            datos.guardar({"proyecto": self.datos["proyecto"], "cajas": cajas_calc}, carpeta / "cajas_exportadas.json")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Exportar", f"No se pudo exportar: {e}")
            return
        finally:
            self.config(cursor="")
        self.estado.set(f"Resultados exportados en {carpeta}")
        messagebox.showinfo("Exportar", "Se exportaron los resultados en:\n" + str(carpeta) +
                            "\n\n• resultados.xlsx (parámetros, resultados, curvas, comparación, validación)"
                            "\n• resultados_cajaN.csv\n• analisis_comparativo.txt"
                            "\n• reporte_interactivo.html (JavaScript, se abre en el navegador)"
                            "\n• validacion_python.csv + cajas_exportadas.json (para MATLAB/Octave)"
                            "\n• graficas/ (PNG de cada gráfica y graficas.pdf)")

    def reporte_html(self):
        if not self.calcular():
            return
        import webbrowser
        cajas_calc = [self._caja_para_calculo(c) for c in self.datos["cajas"]]
        try:
            lista = self.calcular_comparacion()
            txt = analisis.generar_informe(lista, self.titulo_comp)
        except ValueError:
            txt = ""
        import tempfile
        ruta = Path(tempfile.gettempdir()) / "reporte_cajas_de_cambios.html"
        try:
            multilenguaje.generar_reporte_html(ruta, self.datos["proyecto"], cajas_calc, txt)
        except OSError as e:
            messagebox.showerror("Reporte HTML", f"No se pudo generar el reporte: {e}")
            return
        webbrowser.open(ruta.as_uri())
        self.estado.set(f"Reporte interactivo abierto en el navegador: {ruta}")

    def validar_matlab(self):
        if self._leer_formulario():
            messagebox.showerror("Validación", "Corrija los datos de la caja actual.")
            return
        cajas_calc = [self._caja_para_calculo(c) for c in self.datos["cajas"]]
        self.config(cursor="watch")
        self.estado.set("Ejecutando la validación en MATLAB/Octave…")
        self.update_idletasks()
        try:
            nombre, filas, _salida = multilenguaje.validar_con_matlab(cajas_calc)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Validación MATLAB/Octave", str(e))
            self.estado.set("La validación en MATLAB/Octave no pudo ejecutarse.")
            return
        finally:
            self.config(cursor="")
        self.tv_val.delete(*self.tv_val.get_children())
        nombres = {"relacion": "Relación de transmisión [-]", "n_salida": "Velocidad de salida [rpm]",
                   "velocidad": "Velocidad del vehículo [km/h]", "torque": "Torque en el eje motriz [N·m]",
                   "v_max": "Velocidad máxima teórica [km/h]"}
        mal, emax = 0, 0.0
        for f in filas:
            ok = f["cumple"].strip() == "1"
            mal += not ok
            e = float(f["error_pct"] or 0)
            emax = max(emax, e)
            self.tv_val.insert("", "end", tags=("ok" if ok else "mal",), values=(
                f["caja"], f["marcha"], nombres.get(f["magnitud"], f["magnitud"]),
                f"{float(f['matlab']):.4f}", f"{float(f['python']):.4f}", f"{e:.6f}", "✔" if ok else "✘"))
        self.lbl_val.configure(
            text=f"{nombre}: {len(filas) - mal}/{len(filas)} valores coinciden con el software en Python "
                 f"(error máximo {emax:.6f} %). Columna «Analítico» = {nombre}; «Software» = Python.",
            foreground=VERDE if not mal else ROJO)
        self.estado.set(f"Validación cruzada con {nombre} completada.")

    # ------------------------------------------------------------ Diálogos
    def _dialogo(self, titulo):
        d = tk.Toplevel(self)
        d.title(titulo)
        d.transient(self)
        d.grab_set()
        d.configure(background=FONDO)
        f = ttk.Frame(d, padding=10)
        f.pack(fill="both", expand=True)
        return d, f

    def dialogo_curva(self):
        m = self.caja["motor"]
        d, f = self._dialogo("Curva de torque del motor")
        ttk.Label(f, text="Un punto por línea:  rpm ; torque [N·m]\n(menos de 2 puntos = torque constante)").pack(
            anchor="w")
        txt = tk.Text(f, width=30, height=14, font=(FUENTE_MONO, 10))
        txt.pack(fill="both", expand=True, pady=4)
        txt.insert("end", "\n".join(f"{a:g} ; {b:g}" for a, b in m.get("curva_torque") or []))
        real = tk.BooleanVar(value=m.get("curva_es_real", False))
        ttk.Checkbutton(f, text="Curva real obtenida de fuente técnica", variable=real).pack(anchor="w")

        def aceptar():
            pts = []
            for k, linea in enumerate(txt.get("1.0", "end").splitlines(), 1):
                if not linea.strip():
                    continue
                partes = re.split(r"[;\t]+|\s+", linea.strip().replace(",", "."))
                try:
                    a, b = float(partes[0]), float(partes[1])
                    if a <= 0 or b <= 0:
                        raise ValueError
                except (ValueError, IndexError):
                    messagebox.showerror("Curva de torque", f"Línea {k} no válida: «{linea}»", parent=d)
                    return
                pts.append([a, b])
            pts.sort()
            m["curva_torque"], m["curva_es_real"] = pts, real.get()
            if pts:
                tmax = max(pts, key=lambda x: x[1])
                self.v_motor["torque_max"].set(f"{tmax[1]:g}")
                self.v_motor["rpm_torque_max"].set(f"{tmax[0]:g}")
            d.destroy()
            self._info_caja()
            self._auto()

        b = ttk.Frame(f)
        b.pack(fill="x")
        ttk.Button(b, text="Aceptar", command=aceptar).pack(side="right")
        ttk.Button(b, text="Cancelar", command=d.destroy).pack(side="right", padx=4)

    def dialogo_caja(self):
        c = self.caja
        v = c.setdefault("vehiculo", {})
        d, f = self._dialogo("Datos y fuente de la caja")
        f.columnconfigure(1, weight=1)
        campos = [("nombre", "Nombre de la caja", c), ("marca", "Marca", v), ("modelo", "Modelo", v),
                  ("anio", "Año", v), ("motor", "Motorización", v), ("mercado", "Mercado", v),
                  ("codigo_transmision", "Código de transmisión", v), ("procedencia", "Procedencia", c)]
        vars_ = {}
        for k, (clave, et, dic) in enumerate(campos):
            ttk.Label(f, text=et).grid(row=k, column=0, sticky="w")
            vars_[clave] = tk.StringVar(value=str(dic.get(clave, "")))
            ttk.Entry(f, textvariable=vars_[clave], width=60).grid(row=k, column=1, sticky="ew", pady=1)
        ttk.Label(f, text="Fuente técnica (documento y páginas)").grid(row=10, column=0, sticky="nw")
        t_fuente = tk.Text(f, width=60, height=3, font=(FUENTE_UI, 9))
        t_fuente.grid(row=10, column=1, sticky="ew", pady=2)
        t_fuente.insert("end", c.get("fuente", ""))
        ttk.Label(f, text="Supuestos (uno por línea)").grid(row=11, column=0, sticky="nw")
        t_sup = tk.Text(f, width=60, height=6, font=(FUENTE_UI, 9))
        t_sup.grid(row=11, column=1, sticky="ew", pady=2)
        t_sup.insert("end", "\n".join(c.get("supuestos", [])))
        ejemplo = tk.BooleanVar(value=c.get("datos_ejemplo", False))
        ttk.Checkbutton(f, text="Datos de ejemplo (aún no verificados con la fuente)", variable=ejemplo).grid(
            row=12, column=1, sticky="w")

        def aceptar():
            for clave, _et, dic in campos:
                dic[clave] = vars_[clave].get().strip()
            c["fuente"] = t_fuente.get("1.0", "end").strip()
            c["supuestos"] = [s for s in t_sup.get("1.0", "end").splitlines() if s.strip()]
            c["datos_ejemplo"] = ejemplo.get()
            self.cb_caja.configure(values=[x["nombre"] for x in self.datos["cajas"]])
            self.cb_caja.current(self.idx)
            self._info_caja()
            self.calcular(silencioso=True)
            d.destroy()

        def importar_documento():
            ruta = filedialog.askopenfilename(
                title="Importar manual o tabla técnica",
                filetypes=[("Documentos compatibles", "*.pdf *.xlsx *.xlsm *.csv *.txt"),
                           ("PDF", "*.pdf"), ("Excel", "*.xlsx *.xlsm"), ("CSV", "*.csv"), ("Texto", "*.txt")])
            if not ruta:
                return
            try:
                extraido = importacion_documentos.extraer(ruta)
            except Exception as exc:
                messagebox.showerror("Importar documento", f"No se pudo leer el archivo:\n{exc}", parent=d)
                return
            datos_extraidos = extraido["datos"]
            marchas = datos_extraidos["marchas"]
            if not marchas and datos_extraidos["reversa"] is None and datos_extraidos["diferencial"] is None:
                messagebox.showwarning(
                    "No se detectaron relaciones",
                    "El documento se pudo leer, pero no se reconocieron relaciones con etiquetas claras. "
                    "Si es un PDF escaneado, necesitará OCR; por ahora puedes introducir los valores manualmente.",
                    parent=d)
                return
            resumen = [f"{n}.ª marcha: {v:g}" for n, v in sorted(marchas.items())]
            if datos_extraidos["reversa"] is not None:
                resumen.append(f"Reversa: {datos_extraidos['reversa']:g}")
            if datos_extraidos["diferencial"] is not None:
                resumen.append(f"Diferencial: {datos_extraidos['diferencial']:g}")
            resumen_texto = "\n".join(resumen)
            if not messagebox.askyesno(
                "Revisar importación",
                f"Documento: {Path(ruta).name}\nUbicación: {extraido['ubicacion']}\n\n"
                f"Valores detectados:\n{resumen_texto}\n\n"
                "Solo se reemplazarán las relaciones detectadas. Los demás datos se conservarán. "
                "¿Aplicar estos valores a la caja actual?",
                parent=d):
                return
            aplicadas = 0
            for numero, relacion in marchas.items():
                indice = numero - 1
                if indice < len(c["marchas"]):
                    c["marchas"][indice]["pares"] = []
                    c["marchas"][indice]["relacion"] = round(relacion, 6)
                    aplicadas += 1
            if datos_extraidos["reversa"] is not None and c.get("reversa") is not None:
                c["reversa"]["pares"] = []
                c["reversa"]["relacion"] = round(datos_extraidos["reversa"], 6)
            if datos_extraidos["diferencial"] is not None:
                c["diferencial"]["pares"] = []
                c["diferencial"]["relacion"] = round(datos_extraidos["diferencial"], 6)
            c["fuente"] = f"{Path(ruta).name} — {extraido['ubicacion']}"
            c["datos_ejemplo"] = True
            nota = "Datos extraídos automáticamente del documento; revisar contra la tabla original antes de considerarlos verificados."
            c.setdefault("supuestos", [])
            if nota not in c["supuestos"]:
                c["supuestos"].append(nota)
            try:
                datos.guardar(self.datos)
            except OSError as exc:
                messagebox.showerror("Guardar importación", f"No se pudieron guardar los datos: {exc}", parent=d)
                return
            t_fuente.delete("1.0", "end")
            t_fuente.insert("end", c["fuente"])
            ejemplo.set(True)
            self.cargar_caja(self.idx)
            self._llenar_relaciones()
            self.calcular(silencioso=True)
            self.estado.set(f"Importación: {aplicadas} relaciones de marcha detectadas desde {Path(ruta).name}.")
            messagebox.showinfo("Importación aplicada",
                                f"Se aplicaron {aplicadas} relaciones. Los datos quedan marcados como no verificados.",
                                parent=d)

        ttk.Button(f, text="Importar manual / Excel / CSV…", command=importar_documento).grid(
            row=13, column=1, sticky="w", pady=(6, 0))
        b = ttk.Frame(f)
        b.grid(row=14, column=0, columnspan=2, sticky="e", pady=(6, 0))
        ttk.Button(b, text="Cancelar", command=d.destroy).pack(side="left", padx=4)
        ttk.Button(b, text="Aceptar", command=aceptar).pack(side="left")



def main():
    try:  # Identidad de aplicación y nitidez en Windows.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GEARLAB.Desktop")
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass
    app = Aplicacion()
    app.mainloop()
