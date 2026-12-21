// Estado del proyecto: las tres cajas (mismo formato JSON que la versión de escritorio), guardado local,
// importación/exportación y documentos técnicos adjuntos.
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:path_provider/path_provider.dart';

import '../motor/modelo.dart';

/// Identidad académica fija (igual que IDENTIDAD_ACADEMICA en cajas_app/datos.py): no se edita.
const Map<String, dynamic> identidadAcademica = {
  'institucion': 'UIDE',
  'curso': 'Sistemas Automotrices 5-EIA-X — II-GYE-2026',
  'autores': ['LUIS ADRIAN PEÑAFIEL FAJARDO'],
  'docente': 'ING ERASMO ISRAEL GARCIA OCHOA',
};

const _archivoProyecto = 'gearlab_proyecto.json';
const _archivoAjustes = 'gearlab_ajustes.json';

Map<String, dynamic> _copia(Map m) => jsonDecode(jsonEncode(m)) as Map<String, dynamic>;

class Proyecto extends ChangeNotifier {
  late Map<String, dynamic> contenido;
  late Map<String, dynamic> _predeterminados;
  Directory? _carpeta; // null en pruebas: no se escribe en disco
  int seleccionada = 0;
  bool condicionesEquivalentes = true;
  Map<String, double> comunes = Map.of(comunesPredeterminados);
  String tema = 'sistema'; // sistema | claro | oscuro

  List<Caja> get cajas => [for (final c in contenido['cajas'] as List) c as Caja];
  Caja get caja => cajas[seleccionada];

  /// Carga los datos guardados o, la primera vez, los incluidos en la app.
  Future<void> cargar({Directory? carpeta, String? predeterminadosJson}) async {
    _predeterminados = jsonDecode(predeterminadosJson ??
        await rootBundle.loadString('assets/datos/cajas_predeterminadas.json')) as Map<String, dynamic>;
    _carpeta = carpeta;
    contenido = _copia(_predeterminados);
    final f = _ruta(_archivoProyecto);
    if (f != null && f.existsSync()) {
      try {
        final guardado = jsonDecode(f.readAsStringSync()) as Map<String, dynamic>;
        _validarEstructura(guardado);
        contenido = guardado;
      } catch (_) {
        // Archivo dañado: se conserva como copia y se vuelve a los datos incluidos.
        f.copySync('${f.path}.danado');
      }
    }
    final a = _ruta(_archivoAjustes);
    if (a != null && a.existsSync()) {
      try {
        final aj = jsonDecode(a.readAsStringSync()) as Map;
        tema = aj['tema'] as String? ?? tema;
        condicionesEquivalentes = aj['equivalentes'] as bool? ?? true;
        comunes = {
          for (final e in comunesPredeterminados.entries) e.key: ((aj['comunes'] as Map?)?[e.key] as num? ?? e.value).toDouble()
        };
      } catch (_) {}
    }
    _aplicarIdentidad();
    notifyListeners();
  }

  static Future<Directory> carpetaApp() async {
    final d = Directory('${(await getApplicationDocumentsDirectory()).path}/gearlab');
    return d.create(recursive: true);
  }

  File? _ruta(String nombre) => _carpeta == null ? null : File('${_carpeta!.path}/$nombre');

  void _aplicarIdentidad() => (contenido['proyecto'] as Map).addAll(_copia(identidadAcademica));

  void _validarEstructura(Map<String, dynamic> c) {
    final lista = c['cajas'];
    if (lista is! List || lista.length != 3) throw const FormatException('El proyecto debe tener tres cajas.');
    for (final caja in lista) {
      calcular(parametrosDesdeCaja(caja as Caja)); // lanza si falta un dato
    }
  }

  /// Guarda en disco de forma atómica, con copia de respaldo del archivo anterior.
  Future<void> guardar() async {
    _aplicarIdentidad();
    final f = _ruta(_archivoProyecto);
    if (f != null) {
      if (f.existsSync()) f.copySync('${f.path}.respaldo');
      final tmp = File('${f.path}.tmp');
      await tmp.writeAsString(const JsonEncoder.withIndent(' ').convert(contenido));
      await tmp.rename(f.path);
    }
    notifyListeners();
  }

  Future<void> guardarAjustes() async {
    final a = _ruta(_archivoAjustes);
    if (a != null) {
      await a.writeAsString(jsonEncode({'tema': tema, 'equivalentes': condicionesEquivalentes, 'comunes': comunes}));
    }
    notifyListeners();
  }

  void seleccionar(int i) {
    seleccionada = i;
    notifyListeners();
  }

  Future<void> reemplazarCaja(int i, Caja nueva) async {
    (contenido['cajas'] as List)[i] = nueva;
    await guardar();
  }

  Future<void> restablecerCaja(int i) async {
    (contenido['cajas'] as List)[i] = _copia((_predeterminados['cajas'] as List)[i] as Map);
    await guardar();
  }

  Caja copiaDeCaja(int i) => _copia(cajas[i]);

  /// JSON del proyecto completo (para guardar/compartir).
  String exportarJson() => const JsonEncoder.withIndent('  ').convert(contenido);

  /// Recupera un proyecto exportado. Lanza FormatException si no es válido; no toca los datos actuales.
  Future<void> importarJson(String texto) async {
    final nuevo = jsonDecode(texto);
    if (nuevo is! Map<String, dynamic>) throw const FormatException('No es un proyecto de GEARLAB.');
    _validarEstructura(nuevo);
    nuevo['proyecto'] ??= <String, dynamic>{};
    contenido = nuevo;
    seleccionada = 0;
    await guardar();
  }

  /// Copia un documento técnico a la carpeta de la app y lo asocia a la caja.
  Future<void> adjuntar(int i, String origen, String nombre) async {
    final carpeta = _carpeta;
    if (carpeta == null) throw StateError('Sin carpeta de datos');
    final destino = Directory('${carpeta.path}/adjuntos/${cajas[i]['id']}');
    await destino.create(recursive: true);
    var ruta = '${destino.path}/$nombre';
    for (var k = 2; File(ruta).existsSync(); k++) {
      ruta = '${destino.path}/${k}_$nombre';
    }
    await File(origen).copy(ruta);
    ((cajas[i]['adjuntos'] ??= <dynamic>[]) as List)
        .add({'nombre': nombre, 'ruta': ruta, 'fecha': DateTime.now().toIso8601String().substring(0, 10)});
    await guardar();
  }

  Future<void> quitarAdjunto(int i, Map adjunto) async {
    final f = File(adjunto['ruta'] as String);
    if (f.existsSync()) await f.delete();
    (cajas[i]['adjuntos'] as List).remove(adjunto);
    await guardar();
  }
}
