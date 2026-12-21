// Validación analítica independiente (fórmulas "de calculadora" con el factor 0.377) frente al
// resultado del motor. Traducción de cajas_app/validacion.py; criterio de aceptación: error ≤ 1 %.
import 'modelo.dart';

const double limiteError = 1.0; // %

double _i(Map entrada) {
  final pares = (entrada['pares'] as List?) ?? const [];
  if (pares.isEmpty) return (entrada['relacion'] as num).toDouble();
  var i = 1.0;
  for (final p in pares) {
    i = i * (p[1] as num) / (p[0] as num);
  }
  return i;
}

double _torqueMotor(Caja caja, double n) {
  final m = caja['motor'] as Map;
  final pts = [for (final p in (m['curva_torque'] as List?) ?? const []) [(p[0] as num).toDouble(), (p[1] as num).toDouble()]]
    ..sort((a, b) => a[0] != b[0] ? a[0].compareTo(b[0]) : a[1].compareTo(b[1]));
  if (pts.length < 2) return (m['torque_max'] as num).toDouble();
  if (n <= pts.first[0]) return pts.first[1];
  if (n >= pts.last[0]) return pts.last[1];
  for (var k = 0; k + 1 < pts.length; k++) {
    final (n1, t1, n2, t2) = (pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1]);
    if (n1 <= n && n <= n2) return t1 + (t2 - t1) * (n - n1) / (n2 - n1);
  }
  return (m['torque_max'] as num).toDouble();
}

Map<String, double> analitico(Caja caja, int k) {
  final m = caja['motor'] as Map, neu = caja['neumatico'] as Map, ef = caja['eficiencia'] as Map;
  final n = (m['rpm_ref'] as num).toDouble();
  final i = _i((caja['marchas'] as List)[k] as Map);
  final iD = _i(caja['diferencial'] as Map);
  final rm = neu['radio_manual'] as num?;
  final r = rm != null && rm != 0
      ? rm.toDouble()
      : ((neu['factor_rodadura'] ?? 1.0) as num) *
          ((neu['rin'] as num) * 25.4 + 2 * (neu['ancho'] as num) * (neu['perfil'] as num) / 100) / 2 / 1000;
  final eta = (ef['caja'] as num) * (ef['diferencial'] as num);
  return {
    'relacion': i,
    'n_salida': n / i,
    'velocidad': 0.377 * r * n / (i * iD),
    'torque': _torqueMotor(caja, n) * i * iD * eta,
  };
}

Map<String, double> software(Caja caja, int k) {
  final m = calcular(parametrosDesdeCaja(caja)).marchas[k];
  return {'relacion': m.iCaja, 'n_salida': m.nSalidaRef, 'velocidad': m.vRef, 'torque': m.tRuedaReal};
}

double errorPct(double a, double b) => a != 0 ? (a - b).abs() / a.abs() * 100.0 : 0.0;

class FilaValidacion {
  final String marcha, magnitud, unidad;
  final double analitico, software, error;
  bool get cumple => error <= limiteError;
  FilaValidacion(this.marcha, this.magnitud, this.unidad, this.analitico, this.software, this.error);
}

const _nombres = {
  'relacion': ('Relación de transmisión', '-'),
  'n_salida': ('Velocidad de salida de la caja', 'rpm'),
  'velocidad': ('Velocidad del vehículo', 'km/h'),
  'torque': ('Torque en el eje motriz', 'N·m'),
};

/// Una fila por (marcha, magnitud). Por defecto: primera, intermedia y última marcha.
List<FilaValidacion> validar(Caja caja, [List<int>? marchas]) {
  final z = (caja['marchas'] as List).length;
  marchas ??= ({0, z ~/ 2, z - 1}.toList()..sort());
  final filas = <FilaValidacion>[];
  for (final k in marchas) {
    final a = analitico(caja, k), s = software(caja, k);
    for (final e in _nombres.entries) {
      filas.add(FilaValidacion(((caja['marchas'] as List)[k] as Map)['nombre'] as String, e.value.$1, e.value.$2,
          a[e.key]!, s[e.key]!, errorPct(a[e.key]!, s[e.key]!)));
    }
  }
  return filas;
}
