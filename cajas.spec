# -*- mode: python ; coding: utf-8 -*-
# Una sola especificación para generar el binario nativo de cada sistema:
#   Windows -> AnalisisCajasCambios.exe   Linux -> GEARLAB   macOS -> GEARLAB.app
import sys

a = Analysis(
    ["app.py"],
    pathex=[],
    datas=[
        ("assets/icono.ppm", "assets"),
        ("assets/icono.ico", "assets"),
        ("assets/icono.png", "assets"),
        ("datos/cajas_predeterminadas.json", "datos"),
        ("datos/novedades.json", "datos"),
        ("web/plantilla.html", "web"),
        ("web/estilo.css", "web"),
        ("web/modelo.js", "web"),
        ("web/graficas.js", "web"),
        ("web/app.js", "web"),
        ("matlab/validar_cajas.m", "matlab"),
    ],
    hiddenimports=["matplotlib.backends.backend_tkagg", "matplotlib.backends.backend_pdf", "PIL._tkinter_finder"],
    # PIL._avif (~8 MB) no se usa: menos que extraer al iniciar y menos falsos positivos del antivirus.
    excludes=["PyQt5", "PySide6", "PyQt6", "IPython", "pandas", "scipy", "PIL._avif", "PIL.AvifImagePlugin"],
    noarchive=False,
)
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    # macOS: aplicación en carpeta empaquetada como GEARLAB.app (formato nativo de Mac).
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="GEARLAB",
        debug=False,
        strip=False,
        upx=False,
        console=False,
        argv_emulation=False,
    )
    coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="GEARLAB")
    app = BUNDLE(
        coll,
        name="GEARLAB.app",
        icon="assets/icono.png",          # PyInstaller lo convierte a .icns con Pillow
        bundle_identifier="ec.edu.uide.gearlab",
        info_plist={
            "CFBundleName": "GEARLAB",
            "CFBundleDisplayName": "GEARLAB",
            "CFBundleShortVersionString": "2.1",
            "NSHighResolutionCapable": True,
            "NSRequiresAquaSystemAppearance": False,   # admite el modo oscuro de macOS
            "LSMinimumSystemVersion": "11.0",
        },
    )
else:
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
