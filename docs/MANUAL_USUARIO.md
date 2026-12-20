# Manual breve de usuario

## 1. Inicio

Abra `AnalisisCajasCambios.exe` con doble clic; no necesita instalar nada. Los cambios se guardan en la carpeta de datos del usuario: `%LOCALAPPDATA%\\GEARLAB` en Windows o `~/.local/share/gearlab` en Linux (o la ruta indicada por `XDG_DATA_HOME`). Las versiones nuevas migran automáticamente el archivo de datos antiguo.

> Si Windows SmartScreen muestra un aviso, pulse **Más información → Ejecutar de todas formas**.

En Linux, ejecuta `bash install_linux.sh` desde la carpeta extraída para añadir el icono y el acceso directo al menú de aplicaciones.

En macOS, descomprime `GEARLAB-macOS-arm64.zip` (chip Apple) o `GEARLAB-macOS-x86_64.zip` (Intel), arrastra
**GEARLAB.app** a *Aplicaciones* y la primera vez ábrela con **clic derecho → Abrir**. Los datos se guardan en
`~/Library/Application Support/GEARLAB`.

En **Android**, instala `GEARLAB-Android.apk` (permite instalar apps de origen desconocido cuando lo pida). En
**iPhone/iPad**, abre `GEARLAB-iOS-Xcode.zip` en un Mac con Xcode, elige tu Apple ID en *Signing* y pulsa *Run* con
el iPhone conectado. La app móvil tiene las pestañas Caja (con los datos del proyecto al final), Resultados, Gráficas, Comparar y Hoja; los
valores se editan con el teclado, se pulsa **Calcular** y se guardan en el teléfono. En *Relaciones de la caja*
cada marcha se escribe con sus pares de dientes conductor:conducido (`31:41 13:46`) o con la relación directa
(`1` para la directa); los botones **+ Marcha** y **− Marcha** cambian el número de marchas, y la reversa se deja
vacía si la caja no la tiene. La pestaña Hoja se recalcula al escribir las rpm o el par.

## 2. Pantalla principal

- **Encabezado**: nombre del programa e identificación académica fija (autor, institución, curso y docente).
  A la izquierda, el botón **◀ Panel / ▶ Panel** oculta o muestra el panel de parámetros. A la derecha,
  el selector **Apariencia** cambia entre **Claro**, **Oscuro** y **Sistema**.
- **Panel izquierdo**:
  - *Caja de cambios*: selector de las tres cajas, datos del vehículo, fuente técnica y aviso si los datos son de ejemplo.
  - *Parámetros del motor*: rpm mínimo, máximo, de referencia y de cambio; torque máximo; curva de torque.
  - *Neumático*: ancho, perfil, rin, factor del radio estático (0.96) y dinámico (1.04), o radio manual.
  - *Grupo final y eficiencia*: dientes piñón:corona o relación del diferencial; eficiencias de la caja y del grupo final.
  - *Acciones*: **Calcular**, **Generar gráficas**, **Comparar 3 cajas**, **Exportar resultados…**,
    **Guardar datos**, **Restaurar caja** y **Abrir reporte interactivo (HTML/JavaScript)**.
- **Pestañas**:
  1. **Relaciones**: tabla de relaciones; seleccione una fila para editar los dientes (formato `conductor:conducido`,
     varios pares separados por coma, p. ej. `17:29, 13:31`) o la relación del fabricante. Añadir/eliminar marchas.
     *Selector de marchas* para elegir qué marchas aparecen en resultados y gráficas.
  2. **Hoja de cálculo**: mismo procedimiento y formato que las hojas de Excel del docente. Escriba las
     **RPM del motor** y el **par motor** y pulse *Calcular hoja*. Si la caja tiene tabla de piñones
     Z1…Zn, puede cambiar los dientes y pulsar *Aplicar dientes*. En *Neumáticos* escriba la designación
     (p. ej. `195/70 R14 86 H`), pulse *Interpretar* y, si quiere usarla, *Aplicar al neumático de la caja*.
  3. **Resultados**: tabla con relación total, rpm de salida, velocidad, torque teórico y real, fuerza de tracción,
     escalonamiento y caída de rpm, más el detalle paso a paso de la marcha elegida.
  4. **Gráficas**: gráficas 1 a 7 (selector o flechas ◀ ▶). La barra inferior permite hacer zoom y guardar.
  5. **Comparación**: condiciones equivalentes (valores comunes editables) o propias de cada vehículo;
     gráficas 8a–8f y respuestas numéricas a las 10 preguntas del análisis comparativo.
  6. **Validación**: cálculo analítico independiente vs. software (error ≤ 1 %) y botón
     **Validar con MATLAB/Octave**, que ejecuta `matlab/validar_cajas.m` si MATLAB o GNU Octave está instalado.
  7. **Ecuaciones / Acerca de**: modelo matemático y arquitectura del programa.
  8. **Buscar vehículo online**: escriba marca, modelo y año (opcional) y pulse **Buscar manuales técnicos**
     o Enter. Se abre en el navegador una búsqueda de manuales de taller y fichas técnicas con las relaciones
     de la caja y del grupo final. La extracción automática de relaciones y la lista de resultados están
     marcadas como **Próximamente** y sus botones aparecen deshabilitados.

### Apariencia y tamaño de la ventana

- **Apariencia**: *Claro*, *Oscuro* o *Sistema*. *Sistema* sigue el modo claro u oscuro del sistema operativo
  y cambia solo si este cambia. La elección se recuerda la próxima vez. Las gráficas también cambian de
  tema, pero las imágenes y los PDF exportados se guardan siempre con fondo claro para el informe.
- **Pantalla dividida**: la ventana puede reducirse hasta media pantalla. Cuando el ancho es menor que
  unos 1100 píxeles, el panel izquierdo se pliega solo y las pestañas usan nombres cortos (Hoja, Comparar,
  Validar, Buscar…). En **Comparación**, el panel de condiciones también se pliega y se abre con
  **▶ Condiciones**. Las gráficas se vuelven a dibujar al terminar de cambiar el tamaño, con letra
  proporcional al espacio, para que no se amontonen.

### Importar datos desde documentación

En **Datos y fuente de la caja…** puedes importar archivos PDF con texto seleccionable, Excel XLSX/XLSM, CSV o TXT. GEARLAB busca relaciones que estén identificadas explícitamente como primera marcha, segunda marcha, reversa o relación del diferencial. Antes de aplicar, muestra un resumen y pide confirmación. Solo sustituye los valores detectados; conserva los demás campos y guarda una copia de respaldo mediante el sistema de datos de usuario.

Los valores importados quedan marcados como **datos de ejemplo / pendientes de verificación**. Revisa el manual original, la motorización, el mercado y el código de transmisión antes de usar los resultados. Los PDF escaneados sin capa de texto requieren OCR, que todavía no está incluido. Los archivos Excel antiguos XLS tampoco están soportados; guarda una copia como XLSX.

## 3. Flujo de trabajo

1. Elija la caja en el selector.
2. Modifique los parámetros. Con «Recalcular automáticamente» activo, los resultados y gráficas se
   actualizan al pulsar Enter o salir del campo; si no, pulse **Calcular**.
3. Los campos con datos no válidos se marcan en rojo y se explica el error.
4. Revise **Resultados** y **Gráficas**.
5. Use **Comparación** para analizar las tres cajas.
6. **Guardar datos** conserva los cambios para la próxima vez.
7. **Exportar resultados…** crea la carpeta `resultados_cajas` con: `resultados.xlsx`, CSV por caja,
   `analisis_comparativo.txt`, `graficas/` (PNG y PDF), `reporte_interactivo.html` y los archivos para MATLAB.

## 4. Validación en MATLAB / Octave (opcional)

Instale GNU Octave (gratuito, octave.org) o use MATLAB R2016b o posterior. Desde la aplicación pulse
**Validar con MATLAB/Octave**, o manualmente, en la carpeta `matlab`:

```matlab
validar_cajas('..\resultados_cajas\cajas_exportadas.json', '..\resultados_cajas\validacion_python.csv')
```

## 5. Reporte interactivo

**Abrir reporte interactivo** genera una página HTML que se abre en el navegador sin necesidad de Internet.
Permite cambiar parámetros (recalcula en JavaScript), ver las gráficas con valores al pasar el ratón,
la comparación de las tres cajas y la verificación cruzada Python ↔ JavaScript.

El reporte se adapta a **teléfonos y tabletas** (Android, iPhone y iPad): en pantallas pequeñas las columnas
pasan a una sola, las pestañas se desplazan con el dedo y las tablas anchas se desplazan horizontalmente.
También sigue el modo oscuro del dispositivo. Para verlo en el móvil, copie `reporte_interactivo.html`
al teléfono o a una carpeta compartida y ábralo con el navegador.
