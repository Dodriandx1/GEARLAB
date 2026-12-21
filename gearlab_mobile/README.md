# GEARLAB móvil (Android e iOS)

> **Estado: próximamente.** La app móvil está en desarrollo y todavía no tiene descargas publicadas.
> Se lanzará si el proyecto recibe apoyo.

Versión móvil nativa de GEARLAB hecha con **Flutter y Dart**. Es una adaptación del programa de escritorio:
usa el mismo modelo matemático, los mismos datos de las tres cajas y el mismo análisis de las diez
preguntas. No usa WebView ni PWA y no necesita Python en el teléfono. Los cálculos funcionan sin conexión.

La versión de escritorio (Windows, macOS, Linux) no se modificó; esta app vive en `gearlab_mobile/`.

## 1. Inventario de funciones conservadas

| Función de escritorio (Python) | Módulo original | En la app móvil |
|---|---|---|
| Relación por pares de dientes, marcha directa, marcha atrás con piñón loco, diferencial | `modelo.py`, `datos.py` | `lib/motor/modelo.dart` · editor de la caja |
| rpm mínima, máxima, de referencia y de cambio; torque constante o curva rpm:N·m | `modelo.py` | editor de la caja |
| Neumático (designación ISO radial/sesgado), radio efectivo, radio manual | `modelo.py`, `hoja.py` | editor de la caja |
| Eficiencia de caja y grupo final | `modelo.py` | editor de la caja |
| Relación total, n y ω del eje de salida, n de rueda, velocidad, torque teórico y real (salida y eje), fuerza | `modelo.py` | Resultados |
| Caída de rpm, escalonamiento, abertura, φ medio, velocidad máxima por marcha | `modelo.py` | Resultados |
| Validación de los datos (errores y advertencias) | `validar_parametros` | Resultados y editor |
| Validación analítica independiente (factor 0.377, criterio ≤ 1 %) | `validacion.py` | Resultados |
| Hoja de cálculo del docente (Z1…Zn, «x : 1», rpm y par de salida, i_difer, n_A, Vv, R nom/est/din) | `hoja.py` | Hoja |
| Gráficas 1–7 por caja y 8 de comparación | `graficas.py` | Gráficas y Comparar (fl_chart, interactivas) |
| Comparación en condiciones equivalentes (editables) y propias | `gui.py` | Comparar |
| Respuestas numéricas a las diez preguntas | `analisis.py` | Comparar (mismo texto que la versión de escritorio) |
| Datos de vehículo, fuente, procedencia, supuestos y aviso de datos de ejemplo | `cajas_predeterminadas.json` | Inicio, Fuentes y documentos |
| Documentos técnicos de la caja | `importacion_documentos.py` | Adjuntar y conservar documentos por caja |
| Buscar manuales técnicos (navegador) | `gui.py` | Fuentes y documentos (misma consulta) |
| Guardar y recuperar datos, copia de respaldo | `datos.py` | Guardado automático, proyecto JSON |
| Exportación (Excel/CSV/PNG) e informe | `exportar.py` | Informe de texto, CSV, PNG de cada gráfica, compartir |
| Identidad académica fija | `datos.py` | Igual: no se altera ni al importar un proyecto |
| Tema claro, oscuro o del sistema | `tema.py` | Igual |

Las cajas 2 y 3 conservan el aviso **«Datos de ejemplo — no verificados»** (también en el informe) hasta que
se cargue información real y se desmarque en el editor.

## 2. Arquitectura

```
gearlab_mobile/
  assets/datos/cajas_predeterminadas.json   copia exacta de datos/ (una prueba lo verifica)
  lib/motor/      modelo.dart · hoja.dart · analisis.dart · validacion.dart   (Dart puro, sin interfaz)
  lib/datos/      proyecto.dart   estado, guardado atómico con respaldo, importar/exportar, adjuntos
  lib/pantallas/  inicio · caja (editor y fuentes) · resultados · graficas · lista_graficas ·
                  comparar · hoja · exportar · comun
  test/           equivalencia_python_test.dart · app_test.dart · referencia_python.json
  tool/           referencia_python.py   genera la referencia con el motor Python de escritorio
```

- Navegación inferior en teléfonos y riel lateral en tablets u orientación horizontal amplia.
- Datos guardados en la carpeta privada de la app (`gearlab_proyecto.json` y copia `.respaldo`).
- Dependencias, todas gratuitas: `fl_chart`, `path_provider`, `share_plus`, `file_picker`, `url_launcher`.

## 3. Equivalencia Python ↔ Dart

`tool/referencia_python.py` ejecuta el motor Python de escritorio con las tres cajas y una variante
(radio manual, sin reversa), en condiciones propias y equivalentes, y guarda todos los resultados.
`test/equivalencia_python_test.dart` compara cada valor del motor Dart con esa referencia:

- todas las magnitudes de **todas** las marchas y la reversa (≥ 3 marchas por caja), curvas, dientes de sierra,
  hoja del docente, validación analítica, errores y advertencias;
- el informe de las diez preguntas debe ser **idéntico, carácter por carácter**.

Resultado: error máximo **4.5 × 10⁻¹⁴ %** (criterio ≤ 1 %). La CI regenera la referencia y falla si el motor
Python cambia sin actualizar la app.

## 4. Compilación

Requisitos: Flutter 3.50 (stable). Desde `gearlab_mobile/`:

```bash
flutter pub get
flutter test
```

**Android**

```bash
flutter build apk --release
flutter build appbundle --release
```

El APK queda en `build/app/outputs/flutter-apk/app-release.apk`. Esta compilación está firmada con la clave
de depuración (sirve para instalar directamente). Para Google Play se debe crear una clave propia
(`keytool -genkey …`), configurarla en `android/app/build.gradle.kts` y volver a generar el AAB.

**iOS** (en un Mac con Xcode)

```bash
flutter build ios --simulator --debug
open ios/Runner.xcworkspace
```

En Xcode: *Signing & Capabilities* → elegir el *Team* (Apple ID) → ejecutar en el iPhone conectado.
Con un Apple ID gratuito la app dura 7 días en el dispositivo. Para un IPA distribuible se necesita una cuenta
de Apple Developer y `flutter build ipa`.

La CI (`.github/workflows/movil-flutter.yml`) ejecuta las pruebas, compila el APK y el AAB, recorre la app en
un emulador Android tomando capturas, y compila iOS para el simulador y para dispositivo (sin firma),
abriéndola en el simulador de iPhone. Los archivos quedan como artefactos de la ejecución.

## 5. Limitaciones

- iOS se compila y se abre en el simulador de la CI; **no se ha probado en un iPhone físico** ni se ha generado
  un IPA firmado (requiere certificados de Apple).
- El APK y el AAB usan la clave de depuración: para publicar en Google Play hace falta una clave de
  publicación propia.
- El informe se exporta como texto (no Excel ni PDF como en escritorio); los resultados, como CSV, y cada
  gráfica, como PNG.
- La extracción automática de relaciones desde la web sigue «próximamente», igual que en escritorio.
- Los datos de las cajas 2 y 3 siguen siendo de ejemplo hasta que se carguen los reales.
