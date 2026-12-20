# Software para el Análisis de Relaciones de Transmisión de Cajas de Cambios

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES2020-F7DF1E?logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?logo=css3&logoColor=white)
![MATLAB / Octave](https://img.shields.io/badge/MATLAB%20%2F%20Octave-validaci%C3%B3n-0076A8)
![Windows](https://img.shields.io/badge/Windows-.exe-0078D6?logo=windows&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-binario-FCC624?logo=linux&logoColor=black)
![macOS](https://img.shields.io/badge/macOS-.app-000000?logo=apple&logoColor=white)
![Android](https://img.shields.io/badge/Android-app%20nativa-34A853?logo=android&logoColor=white)
![iOS](https://img.shields.io/badge/iPhone%20%2F%20iPad-app%20nativa-000000?logo=apple&logoColor=white)

[![Descargar para Windows](https://img.shields.io/badge/⬇_DESCARGAR-Windows-2ea44f?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/Dodriandx1/GEARLAB/releases/tag/windows-latest)
[![Descargar para macOS](https://img.shields.io/badge/⬇_DESCARGAR-macOS-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/Dodriandx1/GEARLAB/releases/tag/windows-latest)
[![Descargar para Linux](https://img.shields.io/badge/⬇_DESCARGAR-Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)](https://github.com/Dodriandx1/GEARLAB/releases/tag/windows-latest)
[![Descargar para Android](https://img.shields.io/badge/⬇_DESCARGAR-Android_(APK)-34A853?style=for-the-badge&logo=android&logoColor=white)](https://github.com/Dodriandx1/GEARLAB/releases/tag/windows-latest)

Aplicación de escritorio para **calcular, graficar y comparar tres cajas de cambios automotrices**:
relaciones de transmisión, régimen del motor, velocidad del vehículo, multiplicación del torque y
transición entre marchas.

**Autor:** LUIS ADRIAN PEÑAFIEL FAJARDO  
**Institución:** UIDE  
**Curso:** Sistemas Automotrices 5-EIA-X — II-GYE-2026  
**Docente:** ING ERASMO ISRAEL GARCIA OCHOA

Proyecto de la **Tarea #1 – EF: Desarrollo de un software para el análisis de relaciones de
transmisión de cajas de cambios** (Sistemas Automotrices 5-EIA-X, II-GYE-2026).

![Interfaz principal de GEARLAB](docs/capturas/01_relaciones.png)

---

## Contenido

1. [Plataformas](#plataformas)
2. [Lenguajes y tecnologías](#lenguajes-y-tecnologías)
3. [Funciones principales](#funciones-principales)
4. [Capturas de pantalla](#capturas-de-pantalla)
5. [Modelo matemático](#modelo-matemático)
6. [Las tres cajas de cambios](#las-tres-cajas-de-cambios)
7. [Validación de los cálculos](#validación-de-los-cálculos)
8. [Exportación de resultados](#exportación-de-resultados)
9. [Cómo usarlo](#cómo-usarlo)
10. [Estructura del proyecto](#estructura-del-proyecto)
11. [Estado y pendientes](#estado-y-pendientes)
12. [Autor](#autor)

---

## Plataformas

| Sistema | Cómo se usa | Archivo |
|---|---|---|
| **Windows 10/11** | Programa de escritorio completo, doble clic | `AnalisisCajasCambios.exe` |
| **macOS 11 o posterior** | Programa de escritorio completo (`GEARLAB.app`) | `GEARLAB-macOS-arm64.zip` (Apple Silicon) · `GEARLAB-macOS-x86_64.zip` (Intel) |
| **Linux** (Ubuntu, Debian, Fedora…) | Programa de escritorio completo | `GEARLAB-Linux.tar.gz` |
| **Android** (teléfonos y tablets, Android 7 o posterior) | **App nativa** instalable | `GEARLAB-Android.apk` |
| **iPhone y iPad** | **App nativa**; se firma e instala desde un Mac con Xcode (requisito de Apple) | `GEARLAB-iOS-Xcode.zip` |
| **Cualquier sistema con Python 3.10+** | Desde el código fuente: `pip install -r requirements.txt` y `python app.py` | — |

Las versiones de escritorio tienen todas las funciones (hoja de cálculo, validación, exportación a Excel/PDF,
MATLAB/Octave). La **app móvil nativa** (Android e iOS) está hecha con BeeWare (Toga + Briefcase): usa los
controles propios del teléfono (pestañas, teclado numérico, tablas) y el **mismo motor de cálculo en Python**
que la versión de escritorio. Incluye la tabla de resultados, 7 gráficas por caja, la comparación de las tres
cajas con 5 gráficas y el análisis de las 10 preguntas, y la hoja de cálculo del docente. Las gráficas se
dibujan con el lienzo nativo del sistema y los valores editados se guardan en el teléfono.

Cada versión se compila en su propio sistema operativo con GitHub Actions, se prueban los cálculos y
se comprueba que el programa abre antes de publicarlo.

---

## Lenguajes y tecnologías

El software combina **tres lenguajes**, cada uno con una función propia. Los tres trabajan con los
mismos datos y se comprueban entre sí.

| Lenguaje | Para qué se usa | Herramientas |
|---|---|---|
| **Python** | Motor de cálculo, interfaz gráfica de escritorio, gráficas, análisis comparativo y exportación | Tkinter (interfaz de escritorio), Toga + Briefcase (app nativa Android/iOS), Matplotlib (gráficas), NumPy (cálculo), openpyxl (Excel), PyInstaller (ejecutable) |
| **JavaScript + HTML + CSS** | Reporte interactivo que se abre en el navegador. Repite los cálculos con un modelo propio escrito en JavaScript y dibuja sus propias gráficas | Sin librerías externas; funciona sin Internet |
| **MATLAB / GNU Octave** | Validación independiente de todos los cálculos del programa | Compatible con MATLAB R2016b o posterior y GNU Octave 7 o posterior |

Además:

- **JSON** guarda los datos de las cajas, así que se editan sin tocar el código.
- **GitHub Actions** compila versiones nativas para Windows, macOS y Linux, comprueba su arranque y
  compila la app de Android (probada en un emulador) y la de iOS (probada en el simulador de iPhone).
- **pytest** ejecuta las pruebas automáticas, que comparan Python con JavaScript y con Octave.

---

## Funciones principales

### Interfaz gráfica (sin escribir comandos)
- Identificación académica fija, integrada en el código y no editable desde la aplicación.
- Selector de las tres cajas de cambios.
- Tabla de relaciones de transmisión. Se puede editar con el **número de dientes** (una o varias
  etapas de engranajes) o con la **relación del fabricante**. También se pueden añadir o eliminar marchas.
- Campos editables:
  - **Motor**: régimen mínimo, máximo, de referencia y de cambio; torque máximo; curva de torque.
  - **Neumático**: ancho, perfil, rin, factor de rodadura o radio manual.
  - **Grupo final**: dientes piñón:corona o relación del diferencial.
  - **Eficiencia mecánica**: de la caja y del grupo final.
- Selector de marchas para elegir cuáles aparecen en resultados y gráficas.
- Botones **Calcular**, **Generar gráficas**, **Comparar 3 cajas**, **Exportar resultados**,
  **Guardar datos** y **Restaurar caja**.
- **Recálculo automático**: al cambiar un dato se actualizan los resultados y las gráficas.
- **Validación de datos**: los campos incorrectos se marcan en rojo y el programa explica el error.
- **Búsqueda de manuales técnicos**: con la marca, el modelo y el año abre en el navegador una búsqueda de
  manuales de taller y fichas técnicas. La extracción automática de relaciones está marcada como
  **Próximamente**.
- **Apariencia Claro / Oscuro / Sistema**: el modo *Sistema* sigue el tema del sistema operativo. La
  elección se recuerda y las gráficas cambian con ella (las exportadas se guardan siempre en claro).
- **Adaptada a pantalla dividida**: la ventana se puede reducir hasta media pantalla. El panel lateral y
  las condiciones de comparación se pliegan, las pestañas usan nombres cortos y las gráficas se redibujan
  con letra proporcional para que no se amontonen.
- **Más rápida al editar**: no recalcula si sale de un campo sin cambiarlo, y las tablas que no se están
  viendo se actualizan al abrir su pestaña.
- Aviso visible cuando una caja tiene **datos de ejemplo** que aún no se han verificado.
- Ventana para registrar la **fuente técnica** (documento y páginas) y los **supuestos** de cada caja.

### Hoja de cálculo (formato del docente)
Pestaña que reproduce el procedimiento y el estilo de las hojas de Excel entregadas por el docente,
con los mismos colores y en el mismo orden:
- **Relación de transmisión en la caja de velocidades**: tabla de piñones Z1…Zn con su número de
  dientes (editable), entradas de **RPM del motor** y **par motor**, y por cada marcha los engranajes
  que intervienen, la relación «x : 1», las rpm de salida y el par a la salida (teórico y con pérdidas).
- **Relación del diferencial**: i = dientes de la corona / dientes del piñón de ataque.
- **Relación total**: i_total = i_caja × i_difer.
- **Revoluciones del árbol de accionamiento**: n_A = n_M / i_total.
- **Velocidad del vehículo**: Vv = 2 × π × R_din × n_M × 6×10⁻⁵ / i_total.
- **Neumáticos**: interpreta la designación (radial «195/70 R14 86 H» o sesgada «6.45 S 14 4PR»),
  explica cada código y calcula R nominal, R estático y R dinámico. Con un botón se aplica el
  neumático a la caja.

Con los datos de la tarea N.º 1 (200 rpm, 100 N·m), el programa obtiene **exactamente los mismos
valores** que la hoja de Excel del docente.

### Cálculos
- Relación de cada marcha y relación total.
- Velocidad angular del eje de salida (rpm y rad/s) y de la rueda.
- Velocidad lineal del vehículo.
- Torque a la salida de la caja y en el eje motriz, **teórico y con pérdidas**.
- Fuerza de tracción en la rueda.
- Caída de revoluciones en cada cambio de marcha.
- Escalonamiento entre marchas, escalonamiento medio y abertura de la caja.
- Velocidad máxima teórica en cada marcha.
- Curva de torque real o aproximada, interpolada. Si no hay curva se usa torque constante, y el
  programa lo indica en las gráficas.

### Gráficas (generadas por el propio programa)

| N.º | Gráfica | Eje X | Eje Y |
|---|---|---|---|
| 1 | Relación de transmisión por marcha | Marcha | Relación |
| 2 | Velocidad del vehículo en cada marcha | Régimen (rpm) | Velocidad (km/h) |
| 3 | Torque en el eje motriz en cada marcha (teórico y con pérdidas) | Régimen (rpm) | Torque (N·m) |
| 4 | Torque disponible en función de la velocidad, con envolvente | Velocidad (km/h) | Torque (N·m) |
| 5 | Escalonamiento y transición entre marchas (dientes de sierra) | Velocidad (km/h) | Régimen (rpm) |
| 6 | Velocidad máxima teórica por marcha | Marcha | Velocidad (km/h) |
| 7 | Multiplicación del torque por marcha | Marcha | Torque (N·m) |
| 8 | Comparación de las tres cajas (relaciones, velocidad máxima, torque, escalonamiento, dientes de sierra y resumen) | Marcha o velocidad | Relación, torque o velocidad |

Todas tienen título, ejes con unidades, leyenda y un color fijo para cada marcha. Se pueden ampliar
con zoom y guardar como imagen.

### Análisis comparativo
- Compara las tres cajas en **condiciones equivalentes** (mismo régimen, torque, radio, diferencial y
  eficiencia, de modo que solo cambian las relaciones) o en las **condiciones propias** de cada vehículo.
- Responde de forma automática, con valores numéricos, las **10 preguntas** del enunciado: mayor
  multiplicación del torque, mayor velocidad, menor caída de rpm, escalonamiento, relaciones cortas y
  largas, caja para carga, caja para carretera, efecto del diferencial, efecto del neumático y
  limitaciones del modelo.

---

## Capturas de pantalla

### App nativa para Android
Capturas tomadas en el emulador de Android durante la compilación automática. En la pestaña **Caja**
se editan los dientes de cada marcha (conductor:conducido, p. ej. `31:41 13:50`) o la relación directa;
la relación resultante aparece al escribir. Al pulsar **Calcular** se actualizan Resultados, Gráficas,
Comparar y Hoja (en el ejemplo, la 1.ª pasa de 13:46 a 13:50 dientes y su relación de 4.6799 a 5.0868).

| Caja | Editando una marcha | Resultados |
|:---:|:---:|:---:|
| ![Caja](docs/capturas/19_android_caja.jpg) | ![Editar](docs/capturas/23_android_editar.jpg) | ![Resultados](docs/capturas/24_android_resultados.jpg) |
| **Gráficas** | **Comparar** | **Hoja** |
| ![Gráficas](docs/capturas/20_android_graficas.jpg) | ![Comparar](docs/capturas/21_android_comparar.jpg) | ![Hoja](docs/capturas/22_android_hoja.jpg) |

### Tema oscuro
Selector **Apariencia** en el encabezado: Claro, Oscuro o Sistema.

![Tema oscuro](docs/capturas/15_tema_oscuro.png)

### Pantalla dividida
A media pantalla el panel lateral se pliega (botón **▶ Panel**) y las pestañas se acortan.
Izquierda: comparación en tema claro. Derecha: gráfica en tema oscuro.

![Pantalla dividida](docs/capturas/16_pantalla_dividida.png)

### Hoja de cálculo (formato del docente)
Tabla de dientes Z1…Z14 editable, relación, rpm y par por marcha, y cálculo del diferencial.

![Hoja de cálculo: caja de velocidades](docs/capturas/12_hoja_caja.png)

| Relación total, árbol de accionamiento y velocidad | Neumáticos |
|---|---|
| ![Hoja de cálculo: relación total y velocidad](docs/capturas/13_hoja_total_velocidad.png) | ![Hoja de cálculo: neumáticos](docs/capturas/14_hoja_neumaticos.png) |

### Resultados por marcha
Tabla completa de resultados y detalle paso a paso de la marcha seleccionada.

![Resultados](docs/capturas/02_resultados.png)

### Gráficas
| Velocidad del vehículo vs. régimen | Torque en el eje motriz |
|---|---|
| ![Gráfica de velocidad](docs/capturas/03_grafica_velocidad.png) | ![Gráfica de torque](docs/capturas/04_grafica_torque.png) |

**Escalonamiento y transición entre marchas.** Muestra la caída de rpm en cada cambio.

![Diagrama de dientes de sierra](docs/capturas/05_grafica_escalonamiento.png)

### Comparación de las tres cajas
Gráficas comparativas y respuestas automáticas a las preguntas del análisis.

![Comparación](docs/capturas/06_comparacion.png)

### Validación
| Cálculo analítico vs. software | Validación cruzada con MATLAB/Octave |
|---|---|
| ![Validación analítica](docs/capturas/07_validacion.png) | ![Validación MATLAB/Octave](docs/capturas/08_validacion_matlab.png) |

### Reporte interactivo (JavaScript / HTML / CSS)
Se abre en el navegador. Permite cambiar parámetros y ver los valores al pasar el ratón por las gráficas.

![Reporte web](docs/capturas/09_reporte_web.png)

| Gráficas interactivas | Comparación en el reporte |
|---|---|
| ![Gráficas del reporte](docs/capturas/10_reporte_web_graficas.png) | ![Comparación en el reporte](docs/capturas/11_reporte_web_comparacion.png) |

**En teléfonos y tabletas.** El reporte se adapta a Android, iPhone y iPad (una columna, pestañas
deslizables, tablas con desplazamiento) y sigue el modo oscuro del dispositivo. Imagen: iPhone a la
izquierda, iPad en modo oscuro a la derecha.

![Reporte en el móvil](docs/capturas/18_reporte_movil.png)

### Buscar vehículo online
Abre una búsqueda de manuales técnicos en el navegador. La extracción automática está marcada como
«Próximamente».

![Buscar manuales técnicos](docs/capturas/17_buscar_manuales.png)

---

## Modelo matemático

| Magnitud | Ecuación |
|---|---|
| Relación por engranajes | i = Π (z conducido / z conductor) |
| Relación total | i_t = i_marcha × i_diferencial |
| Velocidad del eje de salida | n_s = n_motor / i_marcha |
| Radio nominal | R_nom = rin × 25,4 / 2 + ancho × perfil / 100 |
| Radio estático y dinámico | R_est = 0,96 × R_nom ;  R_din = 1,04 × R_nom (factores editables) |
| Velocidad del vehículo | Vv = 2 × π × R_din × n_motor × 6×10⁻⁵ / i_t  (km/h, con R_din en mm) |
| Revoluciones del árbol | n_A = n_motor / i_t |
| Torque a la salida de la caja | T_s = T_motor × i_marcha × η_caja |
| Torque en el eje motriz | T_r = T_motor × i_t × η_caja × η_diferencial |
| Fuerza de tracción | F = T_r / r |
| Régimen tras el cambio | n₂ = n₁ × i_(k+1) / i_k |
| Escalonamiento | φ = i_k / i_(k+1) |
| Abertura de la caja | i_1ª / i_última |
| Velocidad máxima por marcha | v_máx = 0,377 × r × n_máx / i_t |

Los resultados **teóricos** (sin pérdidas) se muestran separados de los resultados **con pérdidas**
(con la eficiencia mecánica).

---

## Las tres cajas de cambios

| Caja | Procedencia | Datos |
|---|---|---|
| Caja N.º 1 | Primera tarea de relaciones de transmisión | **Datos reales de la tarea**: 6 marchas + retro, dientes Z1–Z14 (toma constante 31/41, piñón loco 23), diferencial 9/43 (4,78 : 1), neumático 225/50 R16 |
| Caja N.º 2 | Práctica de laboratorio del 11/12/2026 | Número de dientes, caja de tren fijo con marcha directa |
| Caja N.º 3 | Vehículo comercial real | Relaciones del manual de servicio o ficha técnica |

> ⚠️ **Las cajas N.º 2 y N.º 3 todavía tienen valores de ejemplo**, y el programa los marca en rojo.
> Se reemplazan desde la ventana **Datos y fuente de la caja…** y la tabla de relaciones. Después hay
> que desmarcar «Datos de ejemplo» y pulsar **Guardar datos**.
>
> En la Caja N.º 1, el rango de rpm del motor (800–6000) y el torque constante de 100 N·m usados en
> las curvas son supuestos, porque la hoja de la tarea solo calcula a 200 rpm y 100 N·m.

---

## Validación de los cálculos

El programa se valida de cuatro formas:

1. **Hoja del docente**. Las pruebas automáticas comprueban que la hoja de cálculo del programa da los
   mismos números que el Excel de la tarea N.º 1: rpm, par, relación total, n_A, velocidad y radios.
2. **Cálculo analítico independiente** (pestaña *Validación*). Para la 1.ª marcha, una intermedia y la
   última de cada caja compara relación, velocidad de salida, velocidad del vehículo y torque con el
   cálculo manual (factor 0,377). El criterio de aceptación es **error ≤ 1 %**.
3. **MATLAB / GNU Octave**. Un programa aparte repite todos los cálculos y los compara con los de
   Python: **80 de 80 valores coinciden**.
4. **JavaScript**. El reporte web recalcula todo con su propio modelo y muestra la comparación con
   Python. El error es del orden de 10⁻¹³ %.

---

## Exportación de resultados

El botón **Exportar resultados…** crea la carpeta `resultados_cajas` con:

- `resultados.xlsx`: parámetros, resultados por marcha, curvas, hoja en formato del docente,
  comparación, validación y análisis.
- `resultados_caja1/2/3.csv`.
- `analisis_comparativo.txt`.
- `graficas/`: todas las gráficas en PNG y un PDF con todas juntas.
- `reporte_interactivo.html`: reporte que se abre en el navegador.
- Archivos de datos para ejecutar la validación en MATLAB/Octave.

---

## Cómo usarlo

### Seguridad de Windows y SmartScreen

El ejecutable se distribuye sin firma digital de editor. Por eso Windows puede mostrar
Microsoft Defender SmartScreen o una advertencia de aplicación desconocida, especialmente
en descargas nuevas. **No es correcto desactivar el antivirus ni añadir exclusiones para
evitar el aviso.** PyInstaller también puede producir falsos positivos heurísticos.

Para reducir advertencias de forma legítima se necesita firmar el ejecutable con un certificado
de firma de código Authenticode de una entidad de confianza y mantener la reputación de publicación.
La firma no garantiza que SmartScreen deje de advertir inmediatamente. El flujo de publicación
incluye un archivo `SHA256SUMS.txt` para comprobar que el ejecutable descargado no fue alterado.

Si Microsoft Defender detecta el archivo, no lo ejecutes ni restaures desde cuarentena a ciegas:
comprueba el SHA-256 y envía el archivo a Microsoft Security Intelligence para análisis de falsos
positivos. Nunca se debe prometer que un programa puede quedar exento de detección por código.

### Usuario final (Windows)
1. Descargue `AnalisisCajasCambios.exe` directamente desde [Releases – Descargar para Windows](https://github.com/Dodriandx1/GEARLAB/releases/tag/windows-latest).
2. Ábralo con doble clic. **No necesita instalar Python.**
3. Si Windows SmartScreen muestra un aviso, pulse *Más información → Ejecutar de todas formas*.
4. Para usar la validación con MATLAB/Octave debe tener MATLAB o GNU Octave instalado (Octave es gratuito).

El manual de usuario completo está en [docs/MANUAL_USUARIO.md](docs/MANUAL_USUARIO.md).

### Usuario final (Linux)
1. Descarga `GEARLAB-Linux.tar.gz` desde [Releases – Windows y Linux](https://github.com/Dodriandx1/GEARLAB/releases/tag/windows-latest).
2. Extrae el archivo en una carpeta.
3. Ejecuta `bash install_linux.sh` desde esa carpeta para instalar el icono y el acceso directo en el menú de aplicaciones.
4. Abre GEARLAB desde el menú o ejecuta `./GEARLAB`.

El binario se compila en Ubuntu 22.04 para favorecer la compatibilidad con distribuciones Linux actuales basadas en glibc.

### Usuario final (macOS)
1. Descarga el `.zip` de [Releases](https://github.com/Dodriandx1/GEARLAB/releases/tag/windows-latest):
   `GEARLAB-macOS-arm64.zip` para Mac con chip Apple (M1 o posterior) o `GEARLAB-macOS-x86_64.zip` para Mac con Intel
   (menú  → *Acerca de este Mac* indica cuál tienes).
2. Descomprime y arrastra **GEARLAB.app** a la carpeta *Aplicaciones*.
3. La app no está firmada con un certificado de Apple. La primera vez, haz **clic derecho → Abrir → Abrir**.
   Si macOS dice que «está dañada» o no deja abrirla, ve a *Ajustes del Sistema → Privacidad y seguridad* y pulsa
   **Abrir igualmente**.
4. Los datos se guardan en `~/Library/Application Support/GEARLAB`.

### Android (app nativa)
1. En el teléfono, descarga `GEARLAB-Android.apk` desde [Releases](https://github.com/Dodriandx1/GEARLAB/releases/tag/windows-latest).
2. Ábrelo. Android pedirá permiso para **instalar apps de origen desconocido** para el navegador o el
   gestor de archivos: concédelo (solo para esta instalación).
3. Pulsa **Instalar** y abre **GEARLAB** desde el cajón de aplicaciones.

La app no está publicada en Google Play; por eso Play Protect puede mostrar un aviso de app desconocida.

### iPhone y iPad (app nativa)
Apple solo permite instalar apps firmadas. Sin publicar en la App Store, la forma gratuita es firmarla
con tu propio Apple ID desde un Mac:
1. Descarga y descomprime `GEARLAB-iOS-Xcode.zip` en un Mac con **Xcode** instalado.
2. Abre el proyecto `.xcodeproj` que contiene, elige tu iPhone conectado por cable como destino.
3. En *Signing & Capabilities* selecciona tu **Team** (tu Apple ID) y pulsa ▶ **Run**.
4. En el iPhone: *Ajustes → General → VPN y gestión de dispositivos* → confía en tu Apple ID.

Con un Apple ID gratuito la app funciona 7 días y luego se vuelve a instalar desde Xcode; con una cuenta
de Apple Developer (pago anual) dura un año y puede distribuirse por TestFlight o la App Store.

### Generar el ejecutable en un PC propio
- **Windows** (Python 3.10 o superior): `build_windows.bat`.
- **Linux**: instala `python3-tk` y `python3-venv`, luego `chmod +x build_linux.sh` y `./build_linux.sh`.
- **macOS** (Python de python.org o `brew install python-tk`): `chmod +x build_macos.sh` y `./build_macos.sh`.
- **App Android** (cualquier sistema): `pip install briefcase`, luego `python assets/build_icon.py`,
  `python assets/build_icon_movil.py`, `briefcase create android` y `briefcase build android`.
- **App iOS** (solo en macOS con Xcode): los mismos pasos con `briefcase create iOS` y `briefcase build iOS`;
  `briefcase run iOS` la abre en el simulador.

Los scripts de escritorio instalan dependencias, ejecutan las pruebas y generan el programa nativo en `dist`.

---

## Estructura del proyecto

| Carpeta / archivo | Contenido |
|---|---|
| `app.py` | Punto de entrada de la aplicación |
| `cajas_app/` | Código Python: modelo matemático, interfaz, gráficas, análisis, validación y exportación |
| `web/` | Reporte interactivo y aplicación web en JavaScript, HTML y CSS |
| `gearlab_movil/` | App móvil nativa (Android e iOS) con Toga: interfaz y gráficas nativas |
| `pyproject.toml` | Configuración de Briefcase para compilar la app de Android e iOS |
| `construir_web.py` | Genera una copia web del reporte interactivo (opcional) |
| `build_windows.bat`, `build_linux.sh`, `build_macos.sh` | Compilación del programa nativo en cada sistema |
| `matlab/` | Validación en MATLAB / GNU Octave |
| `datos/` | Datos de las tres cajas (JSON editable) |
| `tests/` | Pruebas automáticas |
| `docs/` | Manual de usuario y capturas |
| `cajas.spec`, `build_windows.bat` | Generación del ejecutable de Windows |
| `.github/workflows/` | Compilación automática del `.exe` en GitHub Actions |

---

## Estado y pendientes

- [x] Cálculos, interfaz gráfica, gráficas 1 a 8, comparación y exportación.
- [x] Hoja de cálculo con el formato del docente.
- [x] Datos reales de la Caja N.º 1 (tarea anterior).
- [x] Validación analítica, con MATLAB/Octave y con JavaScript.
- [x] Compilación automatizada para Windows y Linux (la publicación queda condicionada a que pasen las pruebas y los arranques).
- [x] Tema claro, oscuro o del sistema, y adaptación a pantalla dividida.
- [x] Reporte interactivo adaptado a teléfonos y tabletas.
- [ ] Extracción automática de relaciones desde la web (próximamente).
- [x] Versiones para Windows, macOS y Linux, y app nativa para Android e iOS.
- [ ] Publicar la app en Google Play / App Store (requiere cuentas de desarrollador).
- [ ] Cargar los datos reales de las cajas N.º 2 (laboratorio) y N.º 3 (manual de servicio).
- [ ] Probar ambos binarios en equipos Windows y Linux distintos a los de desarrollo.
- [ ] Informe técnico en PDF y video demostrativo.

---

## Autor

- **Autor:** LUIS ADRIAN PEÑAFIEL FAJARDO
- **Institución:** UIDE
- **Curso:** Sistemas Automotrices 5-EIA-X — II-GYE-2026
- **Docente:** ING ERASMO ISRAEL GARCIA OCHOA

Repositorio: [Dodriandx1/GEARLAB](https://github.com/Dodriandx1/GEARLAB)
