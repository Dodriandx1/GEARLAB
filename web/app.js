/*
 * Reporte interactivo: interfaz del navegador.
 * Usa window.REPORTE (datos exportados por la aplicación en Python),
 * ModeloCajas (modelo en JavaScript) y Graficas (SVG).
 */
(function () {
  "use strict";
  const R = window.REPORTE;
  const MC = window.ModeloCajas;
  const COLORES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
  const CAJAS_COL = ["#257de0", "#f47230", "#00b894"];
  const originales = JSON.parse(JSON.stringify(R.cajas));
  let actual = 0;

  // En la aplicación web los cambios se recuerdan en el navegador del dispositivo.
  const CLAVE = "gearlab-cajas-v1";
  if (R.app) {
    try {
      const guardadas = JSON.parse(localStorage.getItem(CLAVE) || "null");
      if (Array.isArray(guardadas) && guardadas.length === R.cajas.length) R.cajas = guardadas;
    } catch (e) { /* datos guardados no válidos: se usan los originales */ }
  }
  function guardar() {
    if (!R.app) return;
    try { localStorage.setItem(CLAVE, JSON.stringify(R.cajas)); } catch (e) { /* almacenamiento lleno o bloqueado */ }
  }

  const $ = (s) => document.querySelector(s);
  const f = (v, d = 2) => (v == null || Number.isNaN(v) ? "—" : v.toFixed(d));

  const CAMPOS = [
    ["motor", "rpm_min", "Régimen mínimo [rpm]"], ["motor", "rpm_max", "Régimen máximo [rpm]"],
    ["motor", "rpm_ref", "Régimen de referencia [rpm]"], ["motor", "rpm_cambio", "Régimen de cambio [rpm]"],
    ["motor", "torque_max", "Torque máx. (si no hay curva) [N·m]"],
    ["neumatico", "ancho", "Ancho neumático [mm]"], ["neumatico", "perfil", "Perfil [%]"],
    ["neumatico", "rin", "Rin [pulg]"], ["neumatico", "factor_rodadura", "Factor R dinámico"],
    ["diferencial", "relacion", "Relación diferencial i_d"],
    ["eficiencia", "caja", "Eficiencia caja η_c"], ["eficiencia", "diferencial", "Eficiencia grupo final η_d"],
  ];

  function cabecera() {
    $("#titulo").textContent = R.proyecto.titulo;
    $("#autores").textContent = `${R.proyecto.institucion || ""} · Autores: ${(R.proyecto.autores || []).join(", ")}`;
    $("#fecha").textContent = R.app ? `Aplicación web · datos del ${R.fecha} · los cambios se guardan en este dispositivo`
                                    : `Reporte generado: ${R.fecha}`;
    const nav = $("#pestanas");
    R.cajas.forEach((c, j) => {
      const b = document.createElement("button");
      b.textContent = `Caja ${j + 1}`;
      b.title = c.nombre;
      b.onclick = () => { actual = j; vista("caja"); };
      nav.appendChild(b);
    });
    const b = document.createElement("button");
    b.textContent = "Comparación";
    b.onclick = () => vista("comp");
    nav.appendChild(b);
  }

  function vista(cual) {
    [...$("#pestanas").children].forEach((b, k) =>
      b.classList.toggle("activa", cual === "comp" ? k === R.cajas.length : k === actual));
    $("#vista-caja").hidden = cual !== "caja";
    $("#vista-comp").hidden = cual !== "comp";
    if (cual === "caja") { formulario(); dibujarCaja(); } else dibujarComparacion();
  }

  function formulario() {
    const c = R.cajas[actual];
    $("#nombre-caja").textContent = c.nombre;
    const v = c.vehiculo || {};
    $("#info-caja").innerHTML =
      `${[v.marca, v.modelo, v.anio, v.motor, v.codigo_transmision].filter(Boolean).join(" · ")}<br>` +
      `<b>Fuente:</b> ${c.fuente || "—"}` + (c.datos_ejemplo ? `<div class="aviso">⚠ Datos de ejemplo — no verificados.</div>` : "");
    const form = $("#form");
    form.innerHTML = "";
    CAMPOS.forEach(([grupo, clave, etq]) => {
      const lab = document.createElement("label");
      const val = grupo === "diferencial" ? MC.relacion(c.diferencial) : c[grupo][clave];
      lab.innerHTML = `<span>${etq}</span><input type="number" step="any" value="${+(+val).toFixed(4)}">`;
      const inp = lab.querySelector("input");
      inp.oninput = () => {
        const x = parseFloat(inp.value);
        const ok = Number.isFinite(x) && x > 0 && (grupo !== "eficiencia" || x <= 1);
        inp.classList.toggle("error", !ok);
        if (!ok) return;
        if (grupo === "diferencial") c.diferencial = { pares: [], relacion: x };
        else c[grupo][clave] = x;
        const m = c.motor;
        const coherente = m.rpm_min < m.rpm_max && m.rpm_ref >= m.rpm_min && m.rpm_ref <= m.rpm_max &&
          m.rpm_cambio > m.rpm_min && m.rpm_cambio <= m.rpm_max;
        $("#estado").textContent = coherente ? "" : "Revise los regímenes: mín < ref ≤ máx y mín < cambio ≤ máx.";
        if (coherente) { dibujarCaja(); guardar(); }
      };
      form.appendChild(lab);
    });
  }

  function dibujarCaja() {
    const c = R.cajas[actual];
    const res = MC.calcular(c);
    const cur = MC.curvas(c);
    $("#resumen").innerHTML =
      `i_d = <b>${f(res.i_dif, 3)}</b> · r_d = <b>${f(res.radio, 3)} m</b> · η = <b>${f(res.eta, 3)}</b> · ` +
      `T_m(n_ref) = <b>${f(res.t_ref, 1)} N·m</b> · abertura = <b>${f(res.abertura, 2)}</b> · φ medio = <b>${f(res.phi_medio, 3)}</b>`;
    $("#tabla tbody").innerHTML = res.marchas.map((m, k) => `<tr>
      <td><i class="pt" style="background:${COLORES[k % 8]}"></i>${m.marcha}</td><td>${f(m.i_caja, 4)}</td><td>${f(m.i_total, 3)}</td>
      <td>${f(m.n_salida, 0)}</td><td>${f(m.v_ref, 1)}</td><td>${f(m.v_max, 1)}</td><td>${f(m.t_salida_real, 1)}</td>
      <td>${f(m.t_rueda_teo, 0)}</td><td>${f(m.t_rueda_real, 0)}</td><td>${f(m.fuerza, 0)}</td>
      <td>${f(m.escalonamiento, 3)}</td><td>${f(m.caida_rpm, 0)}</td></tr>`).join("");
    const ser = (campo) => cur.marchas.map((g, k) => ({ nombre: g.marcha, color: COLORES[k % 8], x: campo === "v" ? cur.rpm : g.v, y: campo === "v" ? g.v : g.t }));
    const sub = c.nombre;
    Graficas.barras($("#g1"), res.marchas.map((m) => m.marcha), [{ nombre: "i", colores: res.marchas.map((_, k) => COLORES[k % 8]), valores: res.marchas.map((m) => m.i_caja) }],
      { titulo: "1. Relación de transmisión por marcha", subtitulo: sub, xlab: "Marcha", ylab: "Relación i [-]", etiquetas: true });
    Graficas.lineas($("#g2"), ser("v"), { titulo: "2. Velocidad del vehículo en cada marcha", subtitulo: sub, xlab: "Régimen [rpm]", ylab: "Velocidad [km/h]" });
    Graficas.lineas($("#g3"), cur.marchas.map((g, k) => ({ nombre: g.marcha, color: COLORES[k % 8], x: cur.rpm, y: g.t })),
      { titulo: "3. Torque en el eje motriz en cada marcha", subtitulo: sub, xlab: "Régimen [rpm]", ylab: "Torque [N·m]" });
    Graficas.lineas($("#g4"), ser("t"), { titulo: "4. Torque disponible vs. velocidad", subtitulo: sub, xlab: "Velocidad [km/h]", ylab: "Torque [N·m]", xmin: 0 });
    const s = MC.sierra(c);
    const sierra = [];
    for (let k = 0; k < s.length; k += 2) {
      sierra.push({ nombre: res.marchas[s[k].k].marcha, color: COLORES[s[k].k % 8], x: [s[k].v, s[k + 1].v], y: [s[k].n, s[k + 1].n], grosor: 2.5 });
      if (k + 2 < s.length) sierra.push({ nombre: "cambio", color: "#666", x: [s[k + 1].v, s[k + 2].v], y: [s[k + 1].n, s[k + 2].n], guion: true, grosor: 1, sinLeyenda: true, sinTip: true });
    }
    Graficas.lineas($("#g5"), sierra, { titulo: "5. Escalonamiento y transición entre marchas", subtitulo: sub, xlab: "Velocidad [km/h]", ylab: "Régimen [rpm]", xmin: 0 });
    Graficas.barras($("#g6"), res.marchas.map((m) => m.marcha), [{ nombre: "v", colores: res.marchas.map((_, k) => COLORES[k % 8]), valores: res.marchas.map((m) => m.v_max) }],
      { titulo: "6. Velocidad máxima teórica por marcha", subtitulo: `a ${c.motor.rpm_max} rpm`, xlab: "Marcha", ylab: "Velocidad [km/h]", etiquetas: true });
    Graficas.barras($("#g7"), res.marchas.map((m) => m.marcha), [
      { nombre: "Teórico", color: "#9cc3ef", valores: res.marchas.map((m) => m.t_rueda_teo) },
      { nombre: "Con pérdidas", color: "#257de0", valores: res.marchas.map((m) => m.t_rueda_real) }],
      { titulo: "7. Multiplicación del torque por marcha", subtitulo: `a ${c.motor.rpm_ref} rpm`, xlab: "Marcha", ylab: "Torque [N·m]" });
    verificacion();
  }

  /** Verificación cruzada Python ↔ JavaScript con los datos originales exportados. */
  function verificacion() {
    const py = R.python[actual];
    const js = MC.calcular(originales[actual]);
    const mags = [["i_caja", "Relación"], ["n_salida", "n salida [rpm]"], ["v_ref", "v @ n_ref [km/h]"], ["t_rueda_real", "T eje [N·m]"], ["v_max", "v máx [km/h]"]];
    let emax = 0, filas = "";
    py.forEach((p, k) => {
      mags.forEach(([cl, nom]) => {
        const a = p[cl], b = js.marchas[k][cl];
        const e = Math.abs(a - b) / Math.abs(a) * 100;
        emax = Math.max(emax, e);
        filas += `<tr><td>${p.marcha}</td><td>${nom}</td><td>${a.toFixed(5)}</td><td>${b.toFixed(5)}</td><td>${e.toExponential(2)}</td><td class="${e <= 1 ? "ok" : "mal"}">${e <= 1 ? "✔" : "✘"}</td></tr>`;
      });
    });
    $("#verif tbody").innerHTML = filas;
    $("#verif-res").innerHTML = `Error máximo Python ↔ JavaScript: <b>${emax.toExponential(2)} %</b> ` +
      (emax <= 1 ? `<span class="ok">— cumple el criterio (≤ 1 %)</span>` : `<span class="mal">— NO cumple</span>`);
  }

  function dibujarComparacion() {
    const res = R.cajas.map((c) => MC.calcular(c));
    const zmax = Math.max(...res.map((r) => r.marchas.length));
    const cats = Array.from({ length: zmax }, (_, k) => `${k + 1}.ª`);
    const grupos = (campo) => res.map((r, j) => ({ nombre: `Caja ${j + 1}`, color: CAJAS_COL[j], valores: cats.map((_, k) => r.marchas[k] ? r.marchas[k][campo] : null) }));
    const sub = "Condiciones propias de cada vehículo (parámetros actuales)";
    Graficas.barras($("#c1"), cats, grupos("i_caja"), { titulo: "8a. Relaciones de transmisión", subtitulo: sub, xlab: "Marcha", ylab: "Relación [-]" });
    Graficas.barras($("#c2"), cats, grupos("v_max"), { titulo: "8b. Velocidad máxima teórica", subtitulo: sub, xlab: "Marcha", ylab: "Velocidad [km/h]" });
    Graficas.lineas($("#c3"), R.cajas.map((c, j) => { const s = MC.sierra(c); return { nombre: `Caja ${j + 1}`, color: CAJAS_COL[j], x: s.map((p) => p.v), y: s.map((p) => p.n) }; }),
      { titulo: "8c. Diagrama de dientes de sierra", subtitulo: sub, xlab: "Velocidad [km/h]", ylab: "Régimen [rpm]", xmin: 0 });
    Graficas.lineas($("#c4"), res.map((r, j) => ({ nombre: `Caja ${j + 1}`, color: CAJAS_COL[j], x: r.marchas.slice(0, -1).map((_, k) => k + 1), y: r.marchas.slice(0, -1).map((m) => m.escalonamiento) })),
      { titulo: "8d. Escalonamiento φ por cambio", subtitulo: "cambio k → k+1", xlab: "Cambio k", ylab: "φ [-]" });
    $("#tabla-comp tbody").innerHTML = res.map((r, j) => `<tr><td><i class="pt" style="background:${CAJAS_COL[j]}"></i>Caja ${j + 1}</td><td>${r.nombre}</td>
      <td>${r.marchas.length}</td><td>${f(r.marchas[0].i_total, 2)}</td><td>${f(r.marchas[r.marchas.length - 1].i_total, 3)}</td>
      <td>${f(r.abertura, 2)}</td><td>${f(r.phi_medio, 3)}</td><td>${f(r.marchas[0].t_rueda_real, 0)}</td><td>${f(r.marchas[r.marchas.length - 1].v_max, 1)}</td></tr>`).join("");
    $("#analisis").textContent = R.analisis || "";
  }

  $("#restablecer").onclick = () => { R.cajas[actual] = JSON.parse(JSON.stringify(originales[actual])); guardar(); formulario(); dibujarCaja(); };
  window.addEventListener("resize", () => ($("#vista-caja").hidden ? dibujarComparacion() : dibujarCaja()));
  cabecera();
  vista("caja");
})();
