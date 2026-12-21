// Análisis comparativo automático de las tres cajas (las diez preguntas del docente).
// Traducción de cajas_app/analisis.py: mismo texto, mismos criterios y mismos cálculos.
import 'modelo.dart';

String _f(double x, int dec) => x.toStringAsFixed(dec);
String _r(Object s, int ancho) => '$s'.padLeft(ancho);
String _l(Object s, int ancho) => '$s'.padRight(ancho);

String _nombre(int j, Resultados r) => 'Caja ${j + 1} (${r.p.nombre})';

Resultados _sensibilidad(Resultados res, String campo, double factor) {
  final p = res.p.copia();
  if (campo == 'i_dif') p.iDif *= factor;
  if (campo == 'radio') p.radio *= factor;
  return calcular(p);
}

/// Índice del mejor según ``f`` (empates: el primero, como sorted() de Python).
int _mejor(List<Resultados> lista, double Function(Resultados) f, {bool maximo = true}) {
  final orden = List.generate(lista.length, (j) => j)
    ..sort((a, b) {
      final c = maximo ? f(lista[b]).compareTo(f(lista[a])) : f(lista[a]).compareTo(f(lista[b]));
      return c != 0 ? c : a.compareTo(b);
    });
  return orden.first;
}

String generarInforme(List<Resultados> lista, String condiciones) {
  final l = <String>[];
  void w(String s) => l.add(s);
  w('ANÁLISIS COMPARATIVO — $condiciones');
  w('=' * 78);
  final p0 = lista[0].p;
  w('Condiciones de la caja 1: n = ${_f(p0.rpmMin, 0)}–${_f(p0.rpmMax, 0)} rpm, n_ref = ${_f(p0.rpmRef, 0)} rpm, '
      'i_d = ${_f(p0.iDif, 3)}, r_d = ${_f(p0.radio, 3)} m, η = ${_f(p0.etaTotal, 3)}');
  w('');
  w('${_l('Caja', 8)}${_r('z', 3)}${_r('i_1', 8)}${_r('i_z', 8)}${_r('Abert.', 8)}${_r('φ med', 8)}${_r('Δn med', 9)}'
      '${_r('T_r 1.ª', 10)}${_r('v máx', 9)}');
  w('${_l('', 8)}${_r('', 3)}${_r('', 8)}${_r('', 8)}${_r('', 8)}${_r('', 8)}${_r('[rpm]', 9)}${_r('[N·m]', 10)}'
      '${_r('[km/h]', 9)}');
  for (var j = 0; j < lista.length; j++) {
    final r = lista[j];
    w('Caja ${_l(j + 1, 3)}${_r(r.marchas.length, 3)}${_r(_f(r.marchas.first.iCaja, 3), 8)}'
        '${_r(_f(r.marchas.last.iCaja, 3), 8)}${_r(_f(r.abertura, 2), 8)}${_r(_f(r.escalonamientoMedio, 3), 8)}'
        '${_r(_f(r.caidaMedia, 0), 9)}${_r(_f(r.marchas.first.tRuedaReal, 0), 10)}${_r(_f(r.marchas.last.vMax, 1), 9)}');
  }
  w('');

  // 1
  var j = _mejor(lista, (r) => r.marchas.first.tRuedaReal);
  var r = lista[j];
  w('1) ¿Mayor multiplicación del torque en primera marcha?');
  w('   ${_nombre(j, r)}: i_1·i_d = ${_f(r.marchas.first.iTotal, 2)}, T_rueda = ${_f(r.marchas.first.tRuedaReal, 0)} N·m '
      'a ${_f(r.p.rpmRef, 0)} rpm (con pérdidas).');
  for (var k = 0; k < lista.length; k++) {
    if (k != j) {
      final o = lista[k];
      w('   Caja ${k + 1}: i_total 1.ª = ${_f(o.marchas.first.iTotal, 2)}, T_rueda = ${_f(o.marchas.first.tRuedaReal, 0)} N·m.');
    }
  }
  // 2
  j = _mejor(lista, (r) => r.marchas.last.vMax);
  r = lista[j];
  w('2) ¿Mayor velocidad teórica al mismo régimen?');
  w('   ${_nombre(j, r)}: última marcha i = ${_f(r.marchas.last.iCaja, 3)} → v = ${_f(r.marchas.last.vMax, 1)} km/h '
      'a ${_f(r.p.rpmMax, 0)} rpm.');
  // 3
  j = _mejor(lista, (r) => r.caidaMedia, maximo: false);
  r = lista[j];
  w('3) ¿Menor caída de revoluciones en los cambios?');
  w('   ${_nombre(j, r)}: caída media ${_f(r.caidaMedia, 0)} rpm (cambio a ${_f(r.p.rpmCambio, 0)} rpm).');
  for (var k = 0; k < lista.length; k++) {
    final caidas = [for (final m in lista[k].marchas) if (m.caidaRpm != null) _f(m.caidaRpm!, 0)].join(', ');
    w('   Caja ${k + 1}: caídas por cambio [rpm] = $caidas');
  }
  // 4
  w('4) Diferencias en el escalonamiento:');
  for (var k = 0; k < lista.length; k++) {
    final o = lista[k];
    final phis = [for (final m in o.marchas) if (m.escalonamiento != null && m.escalonamiento != 0) m.escalonamiento!];
    var progresivo = true;
    for (var q = 0; q + 1 < phis.length; q++) {
      if (!(phis[q] >= phis[q + 1] - 1e-3)) progresivo = false;
    }
    final tipo = progresivo ? 'progresivo (φ decrece hacia marchas altas)' : 'no estrictamente progresivo';
    w('   Caja ${k + 1}: φ = ${phis.map((x) => _f(x, 3)).join(', ')}; φ medio geométrico = '
        '${_f(o.escalonamientoMedio, 3)}; abertura i_1/i_z = ${_f(o.abertura, 2)}; $tipo.');
  }
  w('   Un φ menor implica marchas más cercanas (menor caída de rpm); una abertura mayor cubre');
  w('   un rango más amplio de velocidades y pendientes.');
  // 5
  final jc = _mejor(lista, (r) => r.marchas.first.iTotal);
  final jl = _mejor(lista, (r) => r.marchas.last.iTotal, maximo: false);
  w('5) Relaciones más cortas / más largas:');
  w('   Más cortas (mayor i_total en 1.ª): Caja ${jc + 1} (i_total = ${_f(lista[jc].marchas.first.iTotal, 2)}).');
  w('   Más largas (menor i_total en la última): Caja ${jl + 1} (i_total = ${_f(lista[jl].marchas.last.iTotal, 2)}).');
  // 6
  final jcarga = _mejor(lista, (r) => r.marchas.first.iTotal * r.abertura);
  w('6) Más adecuada para transporte de carga:');
  w('   Caja ${jcarga + 1}: mayor torque disponible en arranque y mayor abertura '
      '(${_f(lista[jcarga].abertura, 2)}), lo que permite arrancar con carga y en pendiente.');
  // 7
  final jcar = _mejor(lista, (r) => r.marchas.last.vMax / (r.caidaMedia > 1 ? r.caidaMedia : 1));
  w('7) Más adecuada para desplazamiento en carretera:');
  w('   Caja ${jcar + 1}: última marcha larga (v máx ${_f(lista[jcar].marchas.last.vMax, 1)} km/h) y '
      'caída media de ${_f(lista[jcar].caidaMedia, 0)} rpm → menor régimen de crucero y menor consumo.');
  // 8
  r = lista[0];
  final r2 = _sensibilidad(r, 'i_dif', 1.10);
  w('8) Influencia de la relación del diferencial (ejemplo caja 1, i_d +10 %):');
  w('   i_d ${_f(r.p.iDif, 3)} → ${_f(r2.p.iDif, 3)}: T_rueda 1.ª ${_f(r.marchas.first.tRuedaReal, 0)} → '
      '${_f(r2.marchas.first.tRuedaReal, 0)} N·m (+10 %); v máx ${_f(r.marchas.last.vMax, 1)} → '
      '${_f(r2.marchas.last.vMax, 1)} km/h (${_f((r2.marchas.last.vMax / r.marchas.last.vMax - 1) * 100, 1)} %).');
  w('   El torque en rueda es proporcional a i_d y la velocidad inversamente proporcional.');
  // 9
  final r3 = _sensibilidad(r, 'radio', 1.05);
  w('9) Influencia del diámetro del neumático (ejemplo caja 1, radio +5 %):');
  w('   r_d ${_f(r.p.radio, 3)} → ${_f(r3.p.radio, 3)} m: v máx ${_f(r.marchas.last.vMax, 1)} → '
      '${_f(r3.marchas.last.vMax, 1)} km/h (+5 %); fuerza de tracción en 1.ª ${_f(r.marchas.first.fuerzaReal, 0)} → '
      '${_f(r3.marchas.first.fuerzaReal, 0)} N (${_f((r3.marchas.first.fuerzaReal / r.marchas.first.fuerzaReal - 1) * 100, 1)} %).');
  w('   El torque en el eje no cambia, pero la fuerza de tracción F = T/r disminuye y el velocímetro');
  w('   y el escalonamiento en km/h se desplazan proporcionalmente al radio.');
  // 10
  w('10) Limitaciones del modelo:');
  for (final t in const [
    'Modelo cuasi-estático: no considera inercias de masas rotativas ni tiempos de cambio.',
    'No incluye resistencias al avance (aerodinámica, rodadura, pendiente): la velocidad',
    '    máxima es cinemática (a rpm máx.), no la velocidad real alcanzable.',
    'Eficiencia constante: en la realidad depende de la carga, la marcha, la temperatura y el aceite.',
    'Radio de rodadura constante: varía con la presión, la carga, la velocidad y el desgaste.',
    'No considera patinamiento del embrague ni deslizamiento del neumático.',
    'Curva de torque a plena carga (o constante si no hay datos reales).',
  ]) {
    w(t.startsWith('    ') ? '     ${t.trim()}' : '   • $t');
  }
  return l.join('\n');
}
