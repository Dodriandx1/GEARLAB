# Software para el análisis de relaciones de transmisión de cajas de cambios

Aplicación de escritorio que calcula, grafica y compara tres cajas de cambios automotrices:
relaciones de transmisión, régimen del motor, velocidad del vehículo, multiplicación del torque
y transición entre marchas (Tarea #1 – EF, II-GYE-2026).

## Arquitectura multilenguaje

| Lenguaje | Carpeta | Función |
|---|---|---|
| **Python** (Tkinter, Matplotlib, NumPy) | `cajas_app/` | Motor de cálculo, interfaz gráfica de escritorio, gráficas 1–8, exportación a Excel/CSV/PNG/PDF |
| **JavaScript / HTML / CSS** | `web/` | Reporte interactivo que se abre en el navegador, recalcula con un **modelo propio en JS** y muestra la verificación cruzada Python ↔ JavaScript |
| **MATLAB / GNU Octave** | `matlab/` | Validación independiente de todos los cálculos (`validar_cajas.m`); la aplicación la ejecuta con el botón **Validar con MATLAB/Octave** |

Las tres implementaciones parten del mismo archivo de datos (`datos/*.json`) y se comparan
automáticamente; en las pruebas el error entre ellas es menor que 10⁻¹⁰ %.

## Estructura

```
app.py                     punto de entrada
cajas_app/
  modelo.py                ecuaciones (1)–(11) del modelo matemático
  datos.py                 lectura/escritura de datos de las cajas (JSON)
  graficas.py              gráficas 1 a 8
  analisis.py              respuestas automáticas a las 10 preguntas del análisis comparativo
  validacion.py            cálculo analítico independiente (factor 0.377) vs. software
  exportar.py              Excel, CSV, PNG, PDF
  multilenguaje.py         integración con JavaScript (reporte HTML) y MATLAB/Octave
  gui.py                   interfaz gráfica
datos/cajas_predeterminadas.json   datos de las 3 cajas (EDITAR con los datos reales)
web/                       modelo.js, graficas.js, app.js, estilo.css, plantilla.html
matlab/validar_cajas.m     validación en MATLAB/Octave
tests/                     pruebas automáticas (Python, Python↔JS, Python↔Octave)
cajas.spec, build_windows.bat      generación del .exe con PyInstaller
docs/MANUAL_USUARIO.md     manual breve de usuario
```

## Ejecutar desde el código

```bash
pip install -r requirements.txt
```

```bash
python app.py
```

## Generar el ejecutable de Windows

Opción A — en un PC con Windows: doble clic en `build_windows.bat`. El ejecutable queda en
`dist\AnalisisCajasCambios.exe` (un solo archivo, no requiere Python instalado).

Opción B — automática: cada `push` a GitHub ejecuta el flujo **Compilar ejecutable de Windows**
(`.github/workflows/build-windows.yml`), que corre las pruebas, compila el `.exe`, comprueba que
arranca y lo publica como artefacto descargable en la pestaña *Actions* del repositorio.

## Pruebas

```bash
pip install -r requirements-dev.txt
```

```bash
python -m pytest -v
```

Las pruebas de JavaScript y de Octave se omiten automáticamente si Node.js u Octave no están instalados.

## Datos de las cajas — IMPORTANTE

Los valores incluidos son **de ejemplo** y la aplicación lo indica con un aviso rojo. Antes de
presentar se deben reemplazar (desde la propia interfaz o editando el JSON) por:

1. **Caja 1**: datos y cálculos de la primera tarea.
2. **Caja 2**: número de dientes registrado en la práctica del 11/12/2026.
3. **Caja 3**: relaciones del manual de servicio / ficha técnica (marca, modelo, año, motor,
   código de transmisión, documento y páginas).

Luego desmarque «Datos de ejemplo» en *Datos y fuente de la caja…* y pulse **Guardar datos**.
