// Equivalencia Python ↔ Dart: compara el motor Dart con test/referencia_python.json, generado por el
// motor Python de escritorio (tool/referencia_python.py). Criterio del docente: error ≤ 1 %.
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:gearlab/motor/analisis.dart';
import 'package:gearlab/motor/hoja.dart';
import 'package:gearlab/motor/modelo.dart';
import 'package:gearlab/motor/validacion.dart';

const double limitePct = 1.0;
double errorMaximo = 0;

void cerca(num? dart, num? python, String que) {
  expect(dart == null, python == null, reason: que);
  if (dart == null || python == null) return;
  final e = python == 0 ? (dart - python).abs() * 100 : ((dart - python) / python).abs() * 100;
  if (e > errorMaximo) errorMaximo = e.toDouble();
  expect(e, lessThanOrEqualTo(limitePct), reason: '$que: Dart $dart vs Python $python ($e %)');
}

void comparaMarcha(ResultadoMarcha m, Map ref, String que) {
  expect(m.marcha, ref['marcha'], reason: que);
  final valores = {
    'i_caja': m.iCaja, 'i_total': m.iTotal, 'n_salida_ref': m.nSalidaRef, 'w_salida_ref': m.wSalidaRef,
    'n_rueda_ref': m.nRuedaRef, 'v_ref': m.vRef, 'v_min': m.vMin, 'v_max': m.vMax, 't_salida_teo': m.tSalidaTeo,
    't_salida_real': m.tSalidaReal, 't_rueda_teo': m.tRuedaTeo, 't_rueda_real': m.tRuedaReal,
    'fuerza_real': m.fuerzaReal, 'escalonamiento': m.escalonamiento, 'rpm_tras_cambio': m.rpmTrasCambio,
    'caida_rpm': m.caidaRpm,
  };
  valores.forEach((k, v) => cerca(v, ref[k] as num?, '$que $k'));
}

void comparaCaja(Caja caja, Map ref, String que, [Map<String, double>? comunes]) {
  final p = parametrosDesdeCaja(caja, comunes);
  final r = calcular(p);
  cerca(p.radio, ref['radio'], '$que radio');
  cerca(p.iDif, ref['i_dif'], '$que i_dif');
  final marchas = ref['marchas'] as List;
  expect(r.marchas.length, marchas.length, reason: que);
  expect(marchas.length, greaterThanOrEqualTo(3), reason: 'al menos tres marchas por caja');
  for (var k = 0; k < marchas.length; k++) {
    comparaMarcha(r.marchas[k], marchas[k] as Map, '$que ${marchas[k]['marcha']}');
  }
  expect(r.reversa == null, ref['reversa'] == null, reason: '$que reversa');
  if (r.reversa != null) comparaMarcha(r.reversa!, ref['reversa'] as Map, '$que R');
  cerca(r.abertura, ref['abertura'], '$que abertura');
  cerca(r.escalonamientoMedio, ref['escalonamiento_medio'], '$que φ medio');
  cerca(r.caidaMedia, ref['caida_media'], '$que caída media');
  final (sv, sn) = diagramaSierra(p);
  for (var k = 0; k < sv.length; k++) {
    cerca(sv[k], ref['sierra_v'][k], '$que sierra v$k');
    cerca(sn[k], ref['sierra_n'][k], '$que sierra n$k');
  }
  final (rpm, cur) = curvas(p, 25);
  for (var k = 0; k < rpm.length; k++) {
    cerca(rpm[k], ref['curvas_rpm'][k], '$que rpm$k');
    for (var j = 0; j < cur.length; j++) {
      cerca(cur[j].v[k], ref['curvas'][j]['v'][k], '$que curva v $j/$k');
      cerca(cur[j].tRuedaReal[k], ref['curvas'][j]['t_rueda_real'][k], '$que curva T $j/$k');
    }
  }
  final (err, adv) = validarParametros(p);
  expect(err, ref['errores'], reason: '$que errores');
  expect(adv, ref['advertencias'], reason: '$que advertencias');
}

void main() {
  final ref = jsonDecode(File('test/referencia_python.json').readAsStringSync()) as Map<String, dynamic>;
  final cajas = [for (final c in ref['cajas'] as List) c as Caja];

  test('los datos del móvil son los mismos de la versión de escritorio', () {
    final escritorio = File('../datos/cajas_predeterminadas.json');
    if (!escritorio.existsSync()) return; // fuera del repositorio completo
    expect(File('assets/datos/cajas_predeterminadas.json').readAsStringSync(), escritorio.readAsStringSync());
  });

  test('cálculos por marcha, curvas y dientes de sierra (condiciones propias)', () {
    for (var j = 0; j < cajas.length; j++) {
      comparaCaja(cajas[j], ref['resultados'][j] as Map, 'Caja ${j + 1}');
    }
  });

  test('cálculos en condiciones equivalentes', () {
    for (var j = 0; j < cajas.length; j++) {
      comparaCaja(cajas[j], ref['comunes'][j] as Map, 'Caja ${j + 1} (comunes)', comunesPredeterminados);
    }
  });

  test('hoja de cálculo del docente', () {
    for (var j = 0; j < cajas.length; j++) {
      final rh = ref['hojas'][j] as Map;
      final h = calcularHoja(cajas[j], (rh['rpm'] as num).toDouble(), (rh['par'] as num).toDouble());
      cerca(h.iDif, rh['i_dif'], 'hoja $j i_dif');
      expect([h.zp, h.zc, h.loco], [rh['zp'], rh['zc'], rh['loco']]);
      expect([for (final d in h.dientes) [d.$1, d.$2]], rh['dientes']);
      (rh['radios'] as Map).forEach((k, v) => cerca(h.radios[k], v as num, 'hoja $j $k'));
      final filas = rh['filas'] as List;
      expect(h.filas.length, filas.length);
      for (var k = 0; k < filas.length; k++) {
        final f = h.filas[k], fr = filas[k] as Map;
        expect([f.marcha, f.formula], [fr['marcha'], fr['formula']]);
        for (final (v, clave) in [
          (f.iCaja, 'i_caja'), (f.rpmSalida, 'rpm_salida'), (f.parSalida, 'par_salida'),
          (f.parSalidaReal, 'par_salida_real'), (f.iTotal, 'i_total'), (f.nArbol, 'n_arbol'), (f.vv, 'vv'),
        ]) {
          cerca(v, fr[clave] as num, 'hoja $j ${f.marcha} $clave');
        }
      }
    }
  });

  test('validación analítica (primera, intermedia y última marcha)', () {
    for (var j = 0; j < cajas.length; j++) {
      final filas = validar(cajas[j]), rv = ref['validacion'][j] as List;
      expect(filas.length, rv.length);
      for (var k = 0; k < filas.length; k++) {
        expect([filas[k].marcha, filas[k].magnitud], [rv[k]['marcha'], rv[k]['magnitud']]);
        cerca(filas[k].analitico, rv[k]['analitico'], 'validación $j/$k analítico');
        cerca(filas[k].software, rv[k]['software'], 'validación $j/$k software');
        expect(filas[k].cumple, isTrue);
      }
    }
  });

  test('las diez preguntas: mismo informe que la versión de escritorio', () {
    final tres = cajas.take(3).toList();
    expect(
        generarInforme([for (final c in tres) calcular(parametrosDesdeCaja(c, comunesPredeterminados))],
            'Condiciones equivalentes: 1000–5000 rpm, T = 200 N·m, r = 0.30 m, i_d = 4.10'),
        ref['informe_comunes']);
    expect(generarInforme([for (final c in tres) calcular(parametrosDesdeCaja(c))], 'Condiciones propias de cada vehículo'),
        ref['informe_propias']);
  });

  tearDownAll(() => print('Error máximo Python/Dart: ${errorMaximo.toStringAsExponential(2)} %'));
}
