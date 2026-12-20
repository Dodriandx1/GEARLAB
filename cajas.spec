# -*- mode: python ; coding: utf-8 -*-
# Una sola especificación para generar el binario nativo de cada sistema.
import sys

a = Analysis(
    ["app.py"],
    pathex=[],
    datas=[
        ("assets/icono.ppm", "assets"),
        ("assets/icono.ico", "assets"),
        ("assets/icono.png", "assets"),
        ("datos/cajas_predeterminadas.json", "datos"),
        ("web/plantilla.html", "web"),
        ("web/estilo.css", "web"),
        ("web/modelo.js", "web"),
        ("web/graficas.js", "web"),
        ("web/app.js", "web"),
        ("matlab/validar_cajas.m", "matlab"),
    ],
    hiddenimports=["matplotlib.backends.backend_tkagg", "matplotlib.backends.backend_pdf", "PIL._tkinter_finder"],
    excludes=["PyQt5", "PySide6", "PyQt6", "IPython", "pandas", "scipy"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="AnalisisCajasCambios" if sys.platform == "win32" else "GEARLAB",
    icon="assets/icono.ico" if sys.platform == "win32" else None,
    debug=False,
    strip=False,
    upx=False,
    console=False,
)
