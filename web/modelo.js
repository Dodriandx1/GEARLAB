/*
 * Modelo de transmisión en JavaScript (implementación independiente).
 *
 * Reproduce las ecuaciones del modelo en Python para:
 *   1) el reporte interactivo HTML (recalcula en el navegador al editar), y
 *   2) la verificación cruzada Python ↔ JavaScript.
 *
 * Funciona en el navegador (window.ModeloCajas) y en Node.js (module.exports).
 */
(function (raiz, fabrica) {
  if (typeof module === "object" && module.exports) module.exports = fabrica();
  else raiz.ModeloCajas = fabrica();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const RPM_A_RADS = (2 * Math.PI) / 60;

  /** i = Π z_conducido / z_conductor (o el valor del fabricante si no hay dientes). */
  function relacion(entrada) {
    const pares = entrada.pares || [];
    if (!pares.length) return Number(entrada.relacion);
    return pares.reduce((i, [z1, z2]) => i * (z2 / z1), 1);
  }

  function radio(neu) {
    if (neu.radio_manual && neu.radio_manual > 0) return Number(neu.radio_manual);
    const d = neu.rin * 25.4 + (2 * neu.ancho * neu.perfil) / 100;
    return ((neu.factor_rodadura ?? 1) * d) / 2000;
  }

  /** Torque del motor interpolado linealmente (o constante si no hay curva). */
  function torqueMotor(motor, n) {
    const usar = motor.usar_curva !== false;
    const pts = usar ? [...(motor.curva_torque || [])].sort((a, b) => a[0] - b[0]) : [];
    if (pts.length < 2) return Number(motor.torque_max);
    if (n <= pts[0][0]) return pts[0][1];
    if (n >= pts[pts.length - 1][0]) return pts[pts.length - 1][1];
    for (let k = 0; k < pts.length - 1; k++) {
      const [n1, t1] = pts[k], [n2, t2] = pts[k + 1];
      if (n >= n1 && n <= n2) return t1 + ((t2 - t1) * (n - n1)) / (n2 - n1);
    }
    return Number(motor.torque_max);
  }

  const velocidad = (n, iT, r) => n * RPM_A_RADS * r / iT * 3.6;

  /** Calcula todos los resultados por marcha a partir de un objeto «caja». */
  function calcular(caja) {
    const m = caja.motor;
    const iD = relacion(caja.diferencial);
    const r = radio(caja.neumatico);
    const etaC = caja.eficiencia.caja, etaD = caja.eficiencia.diferencial;
    const tRef = torqueMotor(m, m.rpm_ref);
    const rel = caja.marchas.map(relacion);
    const marchas = caja.marchas.map((g, k) => {
      const iK = rel[k], iT = iK * iD;
      const fila = {
        marcha: g.nombre, i_caja: iK, i_total: iT,
        n_salida: m.rpm_ref / iK,
        v_ref: velocidad(m.rpm_ref, iT, r),
        v_min: velocidad(m.rpm_min, iT, r),
        v_max: velocidad(m.rpm_max, iT, r),
        t_salida_real: tRef * iK * etaC,
        t_rueda_teo: tRef * iT,
        t_rueda_real: tRef * iT * etaC * etaD,
        escalonamiento: null, rpm_tras_cambio: null, caida_rpm: null,
      };
      fila.fuerza = fila.t_rueda_real / r;
      if (k + 1 < rel.length) {
        fila.escalonamiento = iK / rel[k + 1];
        fila.rpm_tras_cambio = m.rpm_cambio / fila.escalonamiento;
        fila.caida_rpm = m.rpm_cambio - fila.rpm_tras_cambio;
      }
      return fila;
    });
    const abertura = rel.length > 1 ? rel[0] / rel[rel.length - 1] : 1;
    return {
      nombre: caja.nombre, i_dif: iD, radio: r, eta: etaC * etaD, t_ref: tRef,
      marchas, abertura,
      phi_medio: rel.length > 1 ? Math.pow(abertura, 1 / (rel.length - 1)) : 1,
    };
  }

  /** Curvas v(n) y T_rueda(n) por marcha. */
  function curvas(caja, nPuntos = 120) {
    const m = caja.motor, iD = relacion(caja.diferencial), r = radio(caja.neumatico);
    const eta = caja.eficiencia.caja * caja.eficiencia.diferencial;
    const rpm = Array.from({ length: nPuntos }, (_, k) => m.rpm_min + (k * (m.rpm_max - m.rpm_min)) / (nPuntos - 1));
    const tm = rpm.map((n) => torqueMotor(m, n));
    return {
      rpm, tm,
      marchas: caja.marchas.map((g) => {
        const iT = relacion(g) * iD;
        return { marcha: g.nombre, v: rpm.map((n) => velocidad(n, iT, r)), t: tm.map((t) => t * iT * eta) };
      }),
    };
  }

  /** Diagrama de dientes de sierra: lista de puntos {v, n, marcha}. */
  function sierra(caja) {
    const m = caja.motor, iD = relacion(caja.diferencial), r = radio(caja.neumatico);
    const rel = caja.marchas.map(relacion);
    const pts = [];
    let nIni = m.rpm_min;
    rel.forEach((iK, k) => {
      const nFin = k + 1 < rel.length ? m.rpm_cambio : m.rpm_max;
      pts.push({ v: velocidad(nIni, iK * iD, r), n: nIni, k }, { v: velocidad(nFin, iK * iD, r), n: nFin, k });
      if (k + 1 < rel.length) nIni = (nFin * rel[k + 1]) / iK;
    });
    return pts;
  }

  return { relacion, radio, torqueMotor, velocidad, calcular, curvas, sierra };
});
