// Pruebas de la interfaz: navegación, edición con recálculo y guardado, comparación, hoja y exportación.
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:gearlab/datos/proyecto.dart';
import 'package:gearlab/main.dart';
import 'package:gearlab/motor/modelo.dart';
import 'package:gearlab/pantallas/caja.dart';
import 'package:gearlab/pantallas/exportar.dart';
import 'package:material_ui/material_ui.dart';

Future<Proyecto> nuevoProyecto(Directory carpeta) async {
  final p = Proyecto();
  await p.cargar(carpeta: carpeta, predeterminadosJson: File('assets/datos/cajas_predeterminadas.json').readAsStringSync());
  return p;
}

void main() {
  late Directory carpeta;
  setUp(() => carpeta = Directory.systemTemp.createTempSync('gearlab_test'));
  tearDown(() => carpeta.deleteSync(recursive: true));

  test('lectura de relaciones y curva de torque', () {
    final (pares, rel) = leerRelacion('31:41 13:46');
    expect(pares, [[31, 41], [13, 46]]);
    expect(rel, closeTo(4.6799, 1e-4));
    expect(leerRelacion('1').$2, 1.0);
    for (final malo in ['', 'abc', '31:0', '31:41:2', '1 2']) {
      expect(() => leerRelacion(malo), throwsFormatException, reason: malo);
    }
    expect(textoRelacion({'pares': [[9, 43]], 'relacion': 4.7778}), '9:43');
    expect(leerCurva('1000:180 2000:240'), [[1000.0, 180.0], [2000.0, 240.0]]);
    expect(() => leerCurva('1000:180'), throwsFormatException);
  });

  test('persistencia, importación y respaldo', () async {
    final p = await nuevoProyecto(carpeta);
    expect(p.cajas.length, 3);
    expect(p.cajas[1]['datos_ejemplo'], isTrue); // las cajas 2 y 3 siguen marcadas como ejemplo
    expect(p.cajas[2]['datos_ejemplo'], isTrue);
    final c = p.copiaDeCaja(0)..['motor']['rpm_ref'] = 3500;
    await p.reemplazarCaja(0, c);
    final otra = await nuevoProyecto(carpeta);
    expect(otra.cajas[0]['motor']['rpm_ref'], 3500);
    // La identidad académica no se puede alterar desde un archivo.
    final json = jsonDecode(p.exportarJson()) as Map<String, dynamic>;
    (json['proyecto'] as Map)['autores'] = ['Otro'];
    await otra.importarJson(jsonEncode(json));
    expect((otra.contenido['proyecto'] as Map)['autores'], identidadAcademica['autores']);
    await expectLater(otra.importarJson('{"cajas": []}'), throwsFormatException);
    expect(otra.cajas.length, 3); // un archivo inválido no borra los datos
  });

  test('informe completo y CSV con resultados reales', () async {
    final p = await nuevoProyecto(carpeta);
    final informe = informeCompleto(p);
    expect(informe, contains('CAJA 1'));
    expect(informe, contains('DATOS DE EJEMPLO — NO VERIFICADOS'));
    expect(informe, contains('10) Limitaciones del modelo'));
    expect(informe, contains('Condiciones propias de cada vehículo'));
    final r = calcular(parametrosDesdeCaja(p.cajas[0]));
    expect(csvResultados(p), contains(r.marchas.first.iCaja.toStringAsFixed(4).replaceAll('.', ',')));
  });

  testWidgets('navegación por las cinco secciones', (tester) async {
    tester.view.physicalSize = const Size(1080, 2340);
    tester.view.devicePixelRatio = 2.75;
    addTearDown(tester.view.reset);
    final p = await tester.runAsync(() => nuevoProyecto(carpeta));
    await tester.pumpWidget(GearlabApp(p!));
    await tester.pumpAndSettle();
    expect(find.text('Las tres cajas de cambios'), findsOneWidget);
    expect(find.text('Datos de ejemplo — no verificados'), findsWidgets);
    for (final (pestana, esperado) in [
      ('Resultados', 'Abertura i₁/i_z'),
      ('Gráficas', '1. Relación de transmisión por marcha'),
      ('Comparar', 'Resumen'),
      ('Hoja', '1. Relación de transmisión en la caja'),
    ]) {
      await tester.tap(find.text(pestana).last);
      await tester.pumpAndSettle();
      expect(find.text(esperado), findsWidgets, reason: pestana);
    }
    expect(tester.takeException(), isNull);
  });

  testWidgets('editar los dientes de una marcha recalcula y guarda', (tester) async {
    tester.view.physicalSize = const Size(1080, 2340);
    tester.view.devicePixelRatio = 2.75;
    addTearDown(tester.view.reset);
    final p = await tester.runAsync(() => nuevoProyecto(carpeta));
    await tester.pumpWidget(MaterialApp(home: EditorCaja(p!, 0)));
    await tester.pumpAndSettle();
    await tester.enterText(find.widgetWithText(TextField, '31:41 13:46'), '31:41 13:50');
    await tester.pump();
    expect(find.text('i = 5.0868'), findsOneWidget); // vista previa de la relación
    await tester.tap(find.text('Guardar y calcular'));
    await tester.runAsync(() => Future.delayed(const Duration(milliseconds: 300)));
    await tester.pumpAndSettle();
    final r = calcular(parametrosDesdeCaja(p.cajas[0]));
    expect(r.marchas.first.iCaja, closeTo(41 / 31 * 50 / 13, 1e-9));
    expect(p.cajas[0].containsKey('dientes'), isFalse); // la tabla Z1…Zn ya no corresponde
  });
}
