// Hoja de cálculo con el procedimiento de la hoja del docente: traducción de cajas_app/hoja.py.
//   Vv = 2·π·R_din·n_M·6·10⁻⁵ / i_total [km/h, R_din en mm]; R est = 0.96·R nom; R din = 1.04·R nom.
import 'dart:math' as math;

import 'modelo.dart';

const double factorEstatico = 0.96;
const double factorDinamico = 1.04;

const Map<String, int> velocidades = {
  'L': 120, 'M': 130, 'N': 140, 'P': 150, 'Q': 160, 'R': 170, 'S': 180, 'T': 190,
  'U': 200, 'H': 210, 'V': 240, 'W': 270, 'Y': 300, 'Z': 240,
};

/// Interpreta «195/70 R14 86 H» (radial) o «6.45 S 14 4PR» (sesgado).
Map<String, dynamic> interpretarDesignacion(String texto) {
  final t = texto.trim().toUpperCase().replaceAll(',', '.');
  var m = RegExp(r'^(\d{3})\s*/\s*(\d{2,3})\s*(Z?R|-|D|B)?\s*(\d{2}(?:\.\d)?)\s*(\d{2,3})?\s*([A-Z])?$').firstMatch(t);
  if (m != null) {
    final constr = m.group(3), vel = m.group(6);
    return {
      'tipo': 'radial', 'ancho': double.parse(m.group(1)!), 'perfil': double.parse(m.group(2)!),
      'construccion': constr != null && constr.contains('R') ? 'Radial' : (constr ?? '—'),
      'rin': double.parse(m.group(4)!), 'carga': m.group(5), 'velocidad': vel,
      'vmax': vel != null ? velocidades[vel] : null,
    };
  }
  m = RegExp(r'^(\d+(?:\.\d+)?)\s*([A-Z])?\s*-?\s*(\d{2})\s*(\d+)\s*PR$').firstMatch(t);
  if (m != null) {
    final ancho = double.parse(m.group(1)!), vel = m.group(2);
    return {
      'tipo': 'sesgado', 'ancho_pulg': ancho, 'ancho': ancho * 25.4, 'perfil': null,
      'construccion': 'Diagonal (sesgado)', 'rin': double.parse(m.group(3)!), 'lonas': int.parse(m.group(4)!),
      'velocidad': vel, 'vmax': vel != null ? velocidades[vel] : null,
    };
  }
  throw const FormatException('Designación no reconocida. Ejemplos: «195/70 R14 86 H» o «6.45 S 14 4PR».');
}

Map<String, double> radiosNeumatico(num ancho, num perfil, num rin,
    [num fEst = factorEstatico, num fDin = factorDinamico]) {
  final rNom = rin * 25.4 / 2 + ancho * perfil / 100;
  return {'r_nominal': rNom, 'r_estatico': fEst * rNom, 'r_dinamico': fDin * rNom};
}

List<Map> _todas(Caja caja) => [
      for (final g in caja['marchas'] as List) g as Map,
      if (caja['reversa'] case final Map r when r.isNotEmpty) r,
    ];

/// True si la caja tiene su propia tabla Z1…Zn y cada par la referencia.
bool tablaEditable(Caja caja) {
  final d = caja['dientes'] as Map?;
  if (d == null || d.isEmpty) return false;
  return _todas(caja).every((g) => (g['z'] as List?)?.isNotEmpty == true || (g['pares'] as List?)?.isEmpty != false);
}

/// (lista [(Zk, dientes)], etiquetas por marcha, etiqueta del piñón loco).
(List<(String, int)>, List<List<List<String>>>, String?) numerarDientes(Caja caja) {
  final rev = (caja['reversa'] as Map?) ?? const {};
  if (tablaEditable(caja)) {
    final lista = [for (final e in (caja['dientes'] as Map).entries) (e.key as String, (e.value as num).toInt())]
      ..sort((a, b) => int.parse(a.$1.substring(1)).compareTo(int.parse(b.$1.substring(1))));
    return (
      lista,
      [for (final g in _todas(caja)) [for (final z in (g['z'] as List?) ?? const []) [z[0] as String, z[1] as String]]],
      rev['z_intermedio'] as String?
    );
  }
  final lista = <(String, int)>[];
  final mapa = <String, List<String>>{};
  final etiquetas = <List<List<String>>>[];
  for (final g in _todas(caja)) {
    final et = <List<String>>[];
    for (final par in (g['pares'] as List?) ?? const []) {
      final z1 = (par[0] as num).toInt(), z2 = (par[1] as num).toInt();
      final clave = '$z1/$z2';
      if (!mapa.containsKey(clave)) {
        mapa[clave] = ['Z${lista.length + 1}', 'Z${lista.length + 2}'];
        lista.addAll([(mapa[clave]![0], z1), (mapa[clave]![1], z2)]);
      }
      et.add([...mapa[clave]!]);
    }
    etiquetas.add(et);
  }
  String? loco;
  if (rev['intermedio'] case final num inter when inter != 0) {
    loco = 'Z${lista.length + 1}';
    lista.add((loco, inter.toInt()));
  }
  return (lista, etiquetas, loco);
}

String formulaMarcha(Map g, List<List<String>> etiquetas) {
  final pares = (g['pares'] as List?) ?? const [];
  if (pares.isEmpty) {
    return (((g['relacion'] ?? 1) as num).toDouble() - 1).abs() < 1e-9 ? 'Directa (1 : 1)' : 'Dato del fabricante';
  }
  final sim = etiquetas.map((e) => '(${e[1]}/${e[0]})').join(' · ');
  final num_ = pares.map((p) => '(${(p[1] as num).toInt()}/${(p[0] as num).toInt()})').join(' · ');
  return etiquetas.isNotEmpty ? '$sim = $num_' : num_;
}

class FilaHoja {
  final String marcha, formula;
  final bool esReversa;
  final double iCaja, rpmSalida, parSalida, parSalidaReal, iTotal, nArbol, vv;
  FilaHoja(this.marcha, this.formula, this.esReversa, this.iCaja, this.rpmSalida, this.parSalida, this.parSalidaReal,
      this.iTotal, this.nArbol, this.vv);
}

class Hoja {
  final double rpmMotor, parMotor, iDif, etaCaja;
  final List<(String, int)> dientes;
  final String? loco;
  final List<FilaHoja> filas;
  final int? zp, zc;
  final Map<String, double> radios;
  final bool editable;
  Hoja(this.rpmMotor, this.parMotor, this.dientes, this.loco, this.filas, this.iDif, this.zp, this.zc, this.radios,
      this.etaCaja, this.editable);
}

Hoja calcularHoja(Caja caja, double rpmMotor, double parMotor) {
  final (dientes, etiquetas, loco) = numerarDientes(caja);
  final etaC = ((caja['eficiencia'] as Map)['caja'] as num).toDouble();
  final todas = [
    for (final g in caja['marchas'] as List) (g as Map, false),
    if (caja['reversa'] case final Map r when r.isNotEmpty) (r, true),
  ];
  final dif = caja['diferencial'] as Map;
  final iDif = relacionDe(dif);
  final paresDif = (dif['pares'] as List?) ?? const [];
  final (zp, zc) = paresDif.length == 1
      ? ((paresDif[0][0] as num).toInt(), (paresDif[0][1] as num).toInt())
      : (null, null);
  final neu = caja['neumatico'] as Map;
  final radios = radiosNeumatico(neu['ancho'] as num, neu['perfil'] as num, neu['rin'] as num,
      (neu['factor_estatico'] ?? factorEstatico) as num, (neu['factor_rodadura'] ?? factorDinamico) as num);
  if (neu['radio_manual'] case final num rm when rm != 0) radios['r_dinamico'] = rm * 1000.0;
  final rDin = radios['r_dinamico']!;
  final filas = <FilaHoja>[];
  for (var k = 0; k < todas.length; k++) {
    final (g, esR) = todas[k];
    final i = relacionDe(g);
    final et = k < etiquetas.length ? etiquetas[k] : <List<String>>[];
    final formula = formulaMarcha(g, et) +
        (esR && loco != null ? '  · loco $loco = ${(caja['reversa'] as Map)['intermedio']} (no altera i)' : '');
    final iT = i * iDif;
    filas.add(FilaHoja(esR ? 'Retro' : g['nombre'] as String, formula, esR, i, rpmMotor / i, parMotor * i,
        parMotor * i * etaC, iT, rpmMotor / iT, 2 * math.pi * rDin * rpmMotor * 6e-5 / iT));
  }
  return Hoja(rpmMotor, parMotor, dientes, loco, filas, iDif, zp, zc, radios, etaC, tablaEditable(caja));
}

/// rpm y par de la hoja: los guardados en la caja o, si no hay, n_ref y T_max.
(double, double) valoresPorDefecto(Caja caja) {
  final h = (caja['hoja'] as Map?) ?? const {};
  final m = caja['motor'] as Map;
  return (((h['rpm_motor'] ?? m['rpm_ref']) as num).toDouble(), ((h['par_motor'] ?? m['torque_max']) as num).toDouble());
}
