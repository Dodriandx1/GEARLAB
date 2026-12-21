// Menú del proyecto: exportar informe, CSV y proyecto; recuperar proyecto; tema; acerca de.
import 'package:file_picker/file_picker.dart';
import 'dart:io';
import 'package:material_ui/material_ui.dart';

import '../datos/proyecto.dart';
import '../motor/analisis.dart';
import '../motor/hoja.dart';
import '../motor/modelo.dart';
import '../motor/validacion.dart';
import 'caja.dart';
import 'comparar.dart';
import 'comun.dart';
import 'resultados.dart';

String _tabla(List<String> cols, List<List<String>> filas) {
  final anchos = [for (var c = 0; c < cols.length; c++) [cols[c], for (final f in filas) f[c]].map((s) => s.length).reduce((a, b) => a > b ? a : b)];
  String linea(List<String> f) => [for (var c = 0; c < f.length; c++) c == 0 ? f[c].padRight(anchos[c]) : f[c].padLeft(anchos[c])].join('  ');
  return [linea(cols), '-' * (anchos.reduce((a, b) => a + b) + 2 * (cols.length - 1)), for (final f in filas) linea(f)].join('\n');
}

/// Informe técnico completo en texto (datos, resultados, validación, hoja y análisis comparativo).
String informeCompleto(Proyecto p) {
  final pr = p.contenido['proyecto'] as Map;
  final b = StringBuffer()
    ..writeln(pr['titulo'])
    ..writeln('${(pr['autores'] as List).join(', ')} · ${pr['institucion']} · ${pr['curso']}')
    ..writeln('Docente: ${pr['docente']}')
    ..writeln('Informe generado por GEARLAB móvil el ${DateTime.now().toIso8601String().substring(0, 16).replaceFirst('T', ' ')}')
    ..writeln();
  for (var i = 0; i < 3; i++) {
    final c = p.cajas[i];
    final par = parametrosDesdeCaja(c);
    final r = calcular(par);
    final v = (c['vehiculo'] as Map?) ?? const {};
    b
      ..writeln('=' * 78)
      ..writeln('CAJA ${i + 1}: ${c['nombre']}')
      ..writeln(c['datos_ejemplo'] == true ? 'ESTADO: DATOS DE EJEMPLO — NO VERIFICADOS' : 'Estado: datos de la fuente indicada')
      ..writeln('Vehículo: ${[v['marca'], v['modelo'], v['anio'], v['motor'], v['codigo_transmision']].where((x) => x != null && '$x'.isNotEmpty).join(' · ')}')
      ..writeln('Fuente: ${c['fuente'] ?? '—'}${(c['pagina'] ?? '') != '' ? ' (pág. ${c['pagina']})' : ''}')
      ..writeln('Supuestos:');
    for (final s in (c['supuestos'] as List?) ?? const []) {
      b.writeln('  • $s');
    }
    b
      ..writeln('i_d = ${n(par.iDif, 4)} · r_d = ${n(par.radio, 4)} m · η = ${n(par.etaTotal, 4)} · n = ${n(par.rpmMin, 0)}–${n(par.rpmMax, 0)} rpm'
          ' · n_ref = ${n(par.rpmRef, 0)} rpm · cambio a ${n(par.rpmCambio, 0)} rpm · ${par.curva.descripcion}')
      ..writeln()
      ..writeln(_tabla(columnasResultados, filasResultados(r)))
      ..writeln()
      ..writeln('Abertura ${n(r.abertura)} · φ medio ${n(r.escalonamientoMedio, 3)} · caída media ${n(r.caidaMedia, 0)} rpm')
      ..writeln()
      ..writeln('Validación analítica (criterio ≤ ${limiteError.toStringAsFixed(0)} %):')
      ..writeln(_tabla(const ['Marcha', 'Magnitud', 'Analítico', 'Programa', 'Error %', 'Estado'], [
        for (final f in validar(c)) [f.marcha, f.magnitud, n(f.analitico, 4), n(f.software, 4), n(f.error, 4), f.cumple ? 'Cumple' : 'NO cumple']
      ]));
    final (rpm, t) = valoresPorDefecto(c);
    final h = calcularHoja(c, rpm, t);
    b
      ..writeln()
      ..writeln('Hoja de cálculo (n = ${n(rpm, 0)} rpm, T = ${n(t, 1)} N·m, i_dif = ${n(h.iDif, 4)}, R din = ${n(h.radios['r_dinamico'], 1)} mm):')
      ..writeln(_tabla(const ['Marcha', 'Engranajes', 'i', 'RPM salida', 'Par salida', 'i total', 'n árbol', 'Vv km/h'], [
        for (final f in h.filas) [f.marcha, f.formula, n(f.iCaja), n(f.rpmSalida, 0), n(f.parSalida), n(f.iTotal), n(f.nArbol, 1), n(f.vv)]
      ]))
      ..writeln();
  }
  for (final equivalentes in [true, false]) {
    final antes = p.condicionesEquivalentes;
    p.condicionesEquivalentes = equivalentes;
    b
      ..writeln()
      ..writeln(generarInforme(resultadosComparacion(p), textoCondiciones(p)));
    p.condicionesEquivalentes = antes;
  }
  return b.toString();
}

/// Resultados de las tres cajas en CSV (separador «;» y coma decimal, como Excel en español).
String csvResultados(Proyecto p) {
  final b = StringBuffer();
  for (var i = 0; i < 3; i++) {
    final r = calcular(parametrosDesdeCaja(p.cajas[i]));
    b.writeln('Caja ${i + 1};${p.cajas[i]['nombre']}');
    b.writeln(columnasResultados.join(';'));
    for (final f in filasResultados(r)) {
      b.writeln(f.map((v) => v.replaceAll('.', ',')).join(';'));
    }
    b.writeln();
  }
  return b.toString();
}

class MenuProyecto extends StatelessWidget {
  final Proyecto p;
  const MenuProyecto(this.p, {super.key});

  @override
  Widget build(BuildContext context) => PopupMenuButton<String>(
        icon: const Icon(Icons.more_vert),
        onSelected: (op) async {
          switch (op) {
            case 'informe':
              await compartirArchivo('GEARLAB_informe.txt', informeCompleto(p), 'Informe GEARLAB');
            case 'csv':
              await compartirArchivo('GEARLAB_resultados.csv', csvResultados(p), 'Resultados GEARLAB');
            case 'guardar':
              await compartirArchivo('GEARLAB_proyecto.json', p.exportarJson(), 'Proyecto GEARLAB');
            case 'recuperar':
              final r = await FilePicker.pickFiles(type: FileType.custom, allowedExtensions: ['json']);
              final ruta = r.isEmpty ? null : r.first.path;
              if (ruta == null) return;
              try {
                await p.importarJson(await File(ruta).readAsString());
                if (context.mounted) aviso(context, 'Proyecto recuperado.');
              } catch (e) {
                if (context.mounted) aviso(context, 'No se pudo recuperar el proyecto: $e');
              }
            case 'tema':
              final elegido = await showDialog<String>(
                  context: context,
                  builder: (d) => SimpleDialog(title: const Text('Apariencia'), children: [
                        for (final (v, t) in [('sistema', 'Según el sistema'), ('claro', 'Claro'), ('oscuro', 'Oscuro')])
                          ListTile(
                              leading: Icon(p.tema == v ? Icons.radio_button_checked : Icons.radio_button_unchecked),
                              title: Text(t),
                              onTap: () => Navigator.pop(d, v)),
                      ]));
              if (elegido != null) {
                p.tema = elegido;
                await p.guardarAjustes();
              }
            case 'acerca':
              final pr = p.contenido['proyecto'] as Map;
              showAboutDialog(
                context: context,
                applicationName: 'GEARLAB',
                applicationVersion: 'Móvil 1.0',
                applicationIcon: Image.asset('assets/icono.png', width: 48),
                applicationLegalese: '${(pr['autores'] as List).join(', ')}\n${pr['institucion']} · ${pr['curso']}\nDocente: ${pr['docente']}',
                children: const [
                  SizedBox(height: 12),
                  Text('Versión móvil nativa (Flutter) del programa de escritorio GEARLAB. Usa el mismo modelo matemático, '
                      'validado contra el motor Python con error menor al 1 %. Los cálculos funcionan sin conexión.'),
                ],
              );
          }
        },
        itemBuilder: (_) => const [
          PopupMenuItem(value: 'informe', child: ListTile(leading: Icon(Icons.article_outlined), title: Text('Generar informe'))),
          PopupMenuItem(value: 'csv', child: ListTile(leading: Icon(Icons.grid_view), title: Text('Exportar resultados (CSV)'))),
          PopupMenuItem(value: 'guardar', child: ListTile(leading: Icon(Icons.save_alt), title: Text('Guardar proyecto (JSON)'))),
          PopupMenuItem(value: 'recuperar', child: ListTile(leading: Icon(Icons.folder_open), title: Text('Recuperar proyecto'))),
          PopupMenuItem(value: 'tema', child: ListTile(leading: Icon(Icons.brightness_6_outlined), title: Text('Apariencia'))),
          PopupMenuItem(value: 'acerca', child: ListTile(leading: Icon(Icons.info_outline), title: Text('Acerca de'))),
        ],
      );
}
