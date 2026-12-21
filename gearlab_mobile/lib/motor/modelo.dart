// Motor de cálculo de GEARLAB: traducción directa de cajas_app/modelo.py y de
// parametros_desde_caja / relacion_de de cajas_app/datos.py. Mismas ecuaciones,
// unidades y criterios; el código Python es la referencia de verdad
// (test/equivalencia_python_test.dart lo comprueba).
//
//   (1) i_k = Π (z_conducido / z_conductor)        (5) v = (2π·n/60)·r_d / i_t · 3.6 [km/h]
//   (2) i_t = i_k · i_d                            (6) T_s = T_m·i_k (·η_c real)
//   (3) n_s = n_m / i_k ; ω_s = 2π·n_s/60          (7) T_r = T_m·i_t (·η_c·η_d real)
//   (4) n_r = n_m / i_t                            (8) F = T_r / r_d
//   (9) n_2 = n_1·i_{k+1}/i_k ; Δn = n_1 − n_2     (10) φ_k = i_k/i_{k+1} ; abertura = i_1/i_z
//   (11) v_max,k = v(n_max)
import 'dart:math' as math;

const double rpmARads = 2.0 * math.pi / 60.0;
const double msAKmh = 3.6;

typedef Caja = Map<String, dynamic>;

double _d(Object? v) => (v as num).toDouble();

/// Ec. (1): relación a partir de pares (z_conductor, z_conducido).
double relacionDesdePares(List? pares) {
  if (pares == null || pares.isEmpty) return 1.0; // marcha directa
  var i = 1.0;
  for (final par in pares) {
    final z1 = _d(par[0]), z2 = _d(par[1]);
    if (z1 <= 0 || z2 <= 0) {
      throw ArgumentError('El número de dientes debe ser positivo.');
    }
    i *= z2 / z1;
  }
  return i;
}

/// Relación de una marcha: usa los dientes si existen, si no el valor ingresado.
double relacionDe(Map entrada) {
  final pares = entrada['pares'] as List?;
  if (pares != null && pares.isNotEmpty) return relacionDesdePares(pares);
  return _d(entrada['relacion']);
}

double diametroNeumaticoMm(num ancho, num perfil, num rin) => rin * 25.4 + 2.0 * ancho * perfil / 100.0;

double radioRodaduraM(num ancho, num perfil, num rin, [num factor = 0.97, num? radioManual]) {
  if (radioManual != null && radioManual != 0) return radioManual.toDouble();
  return factor * diametroNeumaticoMm(ancho, perfil, rin) / 2000.0;
}

double velocidadKmh(double nMotor, double iTotal, double radio) => nMotor * rpmARads * radio / iTotal * msAKmh;

double rpmDesdeVelocidad(double v, double iTotal, double radio) => v / msAKmh / radio * iTotal / rpmARads;

/// Torque del motor: interpolación lineal (como numpy.interp) o constante.
class CurvaTorque {
  final List<List<double>> puntos;
  final double torqueMax;
  final bool constante;
  final bool esReal;

  CurvaTorque(List? pts, num torqueMax, [bool esReal = false])
      : puntos = ([for (final p in pts ?? const []) [_d(p[0]), _d(p[1])]]
          ..sort((a, b) => a[0] != b[0] ? a[0].compareTo(b[0]) : a[1].compareTo(b[1]))),
        torqueMax = torqueMax.toDouble(),
        constante = (pts ?? const []).length < 2,
        esReal = esReal && (pts ?? const []).length >= 2;

  double call(double rpm) {
    if (constante) return torqueMax;
    if (rpm <= puntos.first[0]) return puntos.first[1];
    if (rpm >= puntos.last[0]) return puntos.last[1];
    for (var k = 0; k + 1 < puntos.length; k++) {
      final a = puntos[k], b = puntos[k + 1];
      if (rpm <= b[0]) return b[0] == a[0] ? b[1] : a[1] + (b[1] - a[1]) * (rpm - a[0]) / (b[0] - a[0]);
    }
    return puntos.last[1];
  }

  String get descripcion {
    if (constante) return 'Torque constante ${torqueMax.toStringAsFixed(0)} N·m (supuesto)';
    if (esReal) return 'Curva de torque real (fuente técnica)';
    return 'Curva de torque aproximada (supuesto)';
  }
}

class Parametros {
  String nombre;
  List<String> marchas;
  List<double> relaciones;
  double? reversa;
  double iDif, etaCaja, etaDif, rpmMin, rpmMax, rpmRef, rpmCambio, radio;
  CurvaTorque curva;

  Parametros({
    required this.nombre,
    required this.marchas,
    required this.relaciones,
    required this.reversa,
    required this.iDif,
    required this.etaCaja,
    required this.etaDif,
    required this.rpmMin,
    required this.rpmMax,
    required this.rpmRef,
    required this.rpmCambio,
    required this.radio,
    required this.curva,
  });

  double get etaTotal => etaCaja * etaDif;

  Parametros copia() => Parametros(
      nombre: nombre, marchas: [...marchas], relaciones: [...relaciones], reversa: reversa, iDif: iDif,
      etaCaja: etaCaja, etaDif: etaDif, rpmMin: rpmMin, rpmMax: rpmMax, rpmRef: rpmRef,
      rpmCambio: rpmCambio, radio: radio, curva: curva);
}

class ResultadoMarcha {
  final String marcha;
  final double iCaja, iTotal, nSalidaRef, wSalidaRef, nRuedaRef, vRef, vMin, vMax;
  final double tSalidaTeo, tSalidaReal, tRuedaTeo, tRuedaReal, fuerzaReal;
  double? escalonamiento, rpmTrasCambio, caidaRpm;
  final bool esReversa;

  ResultadoMarcha(this.marcha, this.iCaja, this.iTotal, this.nSalidaRef, this.wSalidaRef, this.nRuedaRef,
      this.vRef, this.vMin, this.vMax, this.tSalidaTeo, this.tSalidaReal, this.tRuedaTeo, this.tRuedaReal,
      this.fuerzaReal, this.esReversa);
}

class Resultados {
  final Parametros p;
  final List<ResultadoMarcha> marchas = [];
  ResultadoMarcha? reversa;

  Resultados(this.p);

  double get abertura => marchas.length > 1 ? marchas.first.iCaja / marchas.last.iCaja : 1.0;

  /// Media geométrica del escalonamiento: (i_1/i_z)^(1/(z-1)).
  double get escalonamientoMedio =>
      marchas.length > 1 ? math.pow(abertura, 1.0 / (marchas.length - 1)).toDouble() : 1.0;

  double get caidaMedia {
    final c = [for (final m in marchas) if (m.caidaRpm != null) m.caidaRpm!];
    return c.isEmpty ? 0.0 : c.reduce((a, b) => a + b) / c.length;
  }
}

ResultadoMarcha _resultado(Parametros p, String nombre, double iK, [bool reversa = false]) {
  final iT = iK * p.iDif;
  final tM = p.curva(p.rpmRef);
  final tRuedaReal = tM * iT * p.etaTotal;
  return ResultadoMarcha(
    nombre, iK, iT, p.rpmRef / iK, p.rpmRef / iK * rpmARads, p.rpmRef / iT,
    velocidadKmh(p.rpmRef, iT, p.radio), velocidadKmh(p.rpmMin, iT, p.radio), velocidadKmh(p.rpmMax, iT, p.radio),
    tM * iK, tM * iK * p.etaCaja, tM * iT, tRuedaReal, tRuedaReal / p.radio, reversa,
  );
}

Resultados calcular(Parametros p) {
  final res = Resultados(p);
  for (var k = 0; k < p.relaciones.length; k++) {
    final iK = p.relaciones[k];
    final r = _resultado(p, p.marchas[k], iK);
    if (k + 1 < p.relaciones.length) {
      final iSig = p.relaciones[k + 1];
      r.escalonamiento = iK / iSig; // Ec. (10)
      r.rpmTrasCambio = p.rpmCambio * iSig / iK; // Ec. (9)
      r.caidaRpm = p.rpmCambio - r.rpmTrasCambio!;
    }
    res.marchas.add(r);
  }
  final rev = p.reversa;
  if (rev != null && rev != 0) res.reversa = _resultado(p, 'R', rev, true);
  return res;
}

class CurvaMarcha {
  final String marcha;
  final List<double> v, tRuedaTeo, tRuedaReal, tSalidaReal;
  CurvaMarcha(this.marcha, this.v, this.tRuedaTeo, this.tRuedaReal, this.tSalidaReal);
}

/// Curvas por marcha en función de las rpm (numpy.linspace incluido el extremo).
(List<double>, List<CurvaMarcha>) curvas(Parametros p, [int nPuntos = 200]) {
  final rpm = [
    for (var k = 0; k < nPuntos; k++) nPuntos == 1 ? p.rpmMin : p.rpmMin + (p.rpmMax - p.rpmMin) * k / (nPuntos - 1)
  ];
  final tM = [for (final n in rpm) p.curva(n)];
  final out = <CurvaMarcha>[];
  for (var j = 0; j < p.relaciones.length; j++) {
    final iK = p.relaciones[j], iT = iK * p.iDif;
    out.add(CurvaMarcha(
      p.marchas[j],
      [for (final n in rpm) velocidadKmh(n, iT, p.radio)],
      [for (final t in tM) t * iT],
      [for (final t in tM) t * iT * p.etaTotal],
      [for (final t in tM) t * iK * p.etaCaja],
    ));
  }
  return (rpm, out);
}

/// Diagrama de dientes de sierra: devuelve (v, rpm).
(List<double>, List<double>) diagramaSierra(Parametros p) {
  final v = <double>[], n = <double>[];
  final z = p.relaciones.length;
  var nIni = p.rpmMin;
  for (var k = 0; k < z; k++) {
    final iK = p.relaciones[k], iT = iK * p.iDif;
    final nFin = k + 1 < z ? p.rpmCambio : p.rpmMax;
    v.addAll([velocidadKmh(nIni, iT, p.radio), velocidadKmh(nFin, iT, p.radio)]);
    n.addAll([nIni, nFin]);
    if (k + 1 < z) nIni = nFin * p.relaciones[k + 1] / iK;
  }
  return (v, n);
}

/// Devuelve (errores, advertencias), con los mismos criterios que la versión de escritorio.
(List<String>, List<String>) validarParametros(Parametros p) {
  final err = <String>[], adv = <String>[];
  if (p.relaciones.isEmpty) err.add('La caja debe tener al menos una marcha de avance.');
  if (p.relaciones.any((i) => i <= 0)) err.add('Todas las relaciones de transmisión deben ser mayores que cero.');
  if (p.reversa != null && p.reversa! <= 0) err.add('La relación de marcha atrás debe ser mayor que cero.');
  if (p.iDif <= 0) err.add('La relación del diferencial debe ser mayor que cero.');
  for (final (nom, e) in [('caja', p.etaCaja), ('grupo final', p.etaDif)]) {
    if (!(0 < e && e <= 1)) err.add('La eficiencia de la $nom debe estar entre 0 y 1 (p. ej. 0.97).');
  }
  if (p.rpmMin <= 0 || p.rpmMax <= 0) err.add('Los regímenes del motor deben ser positivos.');
  if (p.rpmMin >= p.rpmMax) err.add('El régimen mínimo debe ser menor que el máximo.');
  if (!(p.rpmMin <= p.rpmRef && p.rpmRef <= p.rpmMax)) {
    err.add('El régimen de referencia debe estar entre el mínimo y el máximo.');
  }
  if (!(p.rpmMin < p.rpmCambio && p.rpmCambio <= p.rpmMax)) {
    err.add('El régimen de cambio debe estar entre el mínimo y el máximo.');
  }
  if (p.radio <= 0) err.add('El radio de rodadura debe ser positivo.');
  if (p.curva.torqueMax <= 0 && p.curva.constante) err.add('El torque del motor debe ser positivo.');
  for (var k = 0; k + 1 < p.relaciones.length; k++) {
    if (p.relaciones[k] <= p.relaciones[k + 1]) {
      adv.add('Las relaciones de avance no están ordenadas de mayor a menor.');
      break;
    }
  }
  if (p.radio > 0.8 || p.radio < 0.15) {
    adv.add('El radio de rodadura (${p.radio.toStringAsFixed(3)} m) parece fuera de lo habitual.');
  }
  if (!p.curva.constante && (p.rpmMin < p.curva.puntos.first[0] || p.rpmMax > p.curva.puntos.last[0])) {
    adv.add('La curva de torque no cubre todo el rango de rpm; se extrapola con el valor del extremo.');
  }
  return (err, adv);
}

/// Condiciones equivalentes de la comparación (mismos valores que la versión de escritorio).
const Map<String, double> comunesPredeterminados = {
  'rpm_min': 1000.0, 'rpm_max': 5000.0, 'rpm_ref': 3000.0, 'rpm_cambio': 5000.0, 'torque': 200.0,
  'radio': 0.30, 'i_dif': 4.10, 'eta_caja': 0.97, 'eta_dif': 0.97,
};

/// Parámetros de cálculo de una caja; ``comunes`` sustituye motor, radio, diferencial y eficiencias.
Parametros parametrosDesdeCaja(Caja caja, [Map<String, double>? comunes]) {
  final m = caja['motor'] as Map, neu = caja['neumatico'] as Map, ef = caja['eficiencia'] as Map;
  final rev = caja['reversa'] as Map?;
  final p = Parametros(
    nombre: caja['nombre'] as String,
    marchas: [for (final g in caja['marchas'] as List) g['nombre'] as String],
    relaciones: [for (final g in caja['marchas'] as List) relacionDe(g as Map)],
    reversa: rev != null && rev.isNotEmpty ? relacionDe(rev) : null,
    iDif: relacionDe(caja['diferencial'] as Map),
    etaCaja: _d(ef['caja']),
    etaDif: _d(ef['diferencial']),
    rpmMin: _d(m['rpm_min']),
    rpmMax: _d(m['rpm_max']),
    rpmRef: _d(m['rpm_ref']),
    rpmCambio: _d(m['rpm_cambio']),
    radio: radioRodaduraM(neu['ancho'] as num, neu['perfil'] as num, neu['rin'] as num,
        (neu['factor_rodadura'] ?? 1.0) as num, neu['radio_manual'] as num?),
    curva: CurvaTorque(m['curva_torque'] as List?, m['torque_max'] as num, (m['curva_es_real'] ?? false) as bool),
  );
  if (comunes != null) {
    p
      ..rpmMin = comunes['rpm_min']!
      ..rpmMax = comunes['rpm_max']!
      ..rpmRef = comunes['rpm_ref']!
      ..rpmCambio = comunes['rpm_cambio']!
      ..radio = comunes['radio']!
      ..iDif = comunes['i_dif']!
      ..etaCaja = comunes['eta_caja']!
      ..etaDif = comunes['eta_dif']!
      ..curva = CurvaTorque(const [], comunes['torque']!);
  }
  return p;
}
