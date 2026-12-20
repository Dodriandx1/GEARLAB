/*
 * Mini-biblioteca de gráficas SVG sin dependencias (funciona sin Internet).
 * Líneas y barras agrupadas con ejes, rejilla, leyenda y tooltip al pasar el ratón.
 */
(function (raiz) {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";
  const M = { t: 46, r: 18, b: 46, l: 62 };

  function el(tag, attrs, padre) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (padre) padre.appendChild(e);
    return e;
  }

  /** Marcas de eje "bonitas" (1, 2, 2.5, 5 × 10^n). */
  function marcas(min, max, n = 6) {
    if (max === min) max = min + 1;
    const paso0 = (max - min) / n;
    const mag = Math.pow(10, Math.floor(Math.log10(paso0)));
    const paso = [1, 2, 2.5, 5, 10].map((f) => f * mag).find((p) => p >= paso0);
    const ini = Math.floor(min / paso) * paso, fin = Math.ceil(max / paso) * paso;
    const out = [];
    for (let v = ini; v <= fin + paso * 1e-9; v += paso) out.push(+v.toFixed(10));
    return out;
  }

  const fmtMarca = (v) => (Number.isInteger(v) ? String(v) : +v.toFixed(3) + "");
  const fmt = (v) => (Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(2));

  function lienzo(cont, opc) {
    cont.innerHTML = "";
    const W = cont.clientWidth || 600, H = opc.alto || 340;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: H, class: "grafica" }, cont);
    el("text", { x: M.l, y: 18, class: "g-titulo" }, svg).textContent = opc.titulo || "";
    if (opc.subtitulo) el("text", { x: M.l, y: 34, class: "g-sub" }, svg).textContent = opc.subtitulo;
    const tip = document.createElement("div");
    tip.className = "g-tip";
    cont.style.position = "relative";
    cont.appendChild(tip);
    return { svg, W, H, tip, iw: W - M.l - M.r, ih: H - M.t - M.b };
  }

  function ejes(c, xs, ys, opc, categorias) {
    const g = el("g", {}, c.svg);
    ys.forEach((v) => {
      const y = c.sy(v);
      el("line", { x1: M.l, x2: M.l + c.iw, y1: y, y2: y, class: "g-rejilla" }, g);
      el("text", { x: M.l - 6, y: y + 4, class: "g-marca", "text-anchor": "end" }, g).textContent = fmtMarca(v);
    });
    if (categorias) {
      categorias.forEach((t, k) => {
        el("text", { x: c.sxCat(k), y: M.t + c.ih + 16, class: "g-marca", "text-anchor": "middle" }, g).textContent = t;
      });
    } else {
      xs.forEach((v) => {
        const x = c.sx(v);
        el("line", { x1: x, x2: x, y1: M.t, y2: M.t + c.ih, class: "g-rejilla" }, g);
        el("text", { x, y: M.t + c.ih + 16, class: "g-marca", "text-anchor": "middle" }, g).textContent = fmtMarca(v);
      });
    }
    el("line", { x1: M.l, x2: M.l + c.iw, y1: M.t + c.ih, y2: M.t + c.ih, class: "g-eje" }, g);
    el("text", { x: M.l + c.iw / 2, y: c.H - 8, class: "g-etq", "text-anchor": "middle" }, g).textContent = opc.xlab || "";
    el("text", { x: 14, y: M.t + c.ih / 2, class: "g-etq", "text-anchor": "middle",
      transform: `rotate(-90 14 ${M.t + c.ih / 2})` }, g).textContent = opc.ylab || "";
  }

  function leyenda(cont, items) {
    const d = document.createElement("div");
    d.className = "g-leyenda";
    d.innerHTML = items.map((s) =>
      `<span><i style="background:${s.color};${s.guion ? "height:0;border-top:2px dashed " + s.color : ""}"></i>${s.nombre}</span>`).join("");
    cont.insertBefore(d, cont.querySelector(".g-tip"));
  }

  function mostrarTip(c, x, y, html) {
    c.tip.innerHTML = html;
    c.tip.style.display = "block";
    const cw = c.svg.getBoundingClientRect().width / c.W;
    let px = x * cw + 12;
    if (px + 180 > c.svg.getBoundingClientRect().width) px = x * cw - 190;
    c.tip.style.left = px + "px";
    c.tip.style.top = Math.max(0, y * cw - 10) + "px";
  }

  /** series: [{nombre, color, x:[], y:[], guion?, grosor?, sinLeyenda?}] */
  function lineas(cont, series, opc = {}) {
    const c = lienzo(cont, opc);
    const allX = series.flatMap((s) => s.x), allY = series.flatMap((s) => s.y);
    const xs = marcas(opc.xmin ?? Math.min(...allX), Math.max(...allX));
    const ys = marcas(opc.ymin ?? Math.min(0, ...allY), Math.max(...allY) * 1.05);
    const x0 = xs[0], x1 = xs[xs.length - 1], y0 = ys[0], y1 = ys[ys.length - 1];
    c.sx = (v) => M.l + ((v - x0) / (x1 - x0)) * c.iw;
    c.sy = (v) => M.t + c.ih - ((v - y0) / (y1 - y0)) * c.ih;
    ejes(c, xs, ys, opc);
    series.forEach((s) => {
      const d = s.x.map((v, k) => `${k ? "L" : "M"}${c.sx(v).toFixed(1)},${c.sy(s.y[k]).toFixed(1)}`).join("");
      el("path", { d, fill: "none", stroke: s.color, "stroke-width": s.grosor || 2,
        "stroke-dasharray": s.guion ? "5 4" : "none", "stroke-linejoin": "round", opacity: s.opacidad || 1 }, c.svg);
    });
    // Tooltip: punto más cercano entre todas las series
    const cruz = el("line", { y1: M.t, y2: M.t + c.ih, class: "g-cruz", visibility: "hidden" }, c.svg);
    const punto = el("circle", { r: 5, class: "g-punto", visibility: "hidden" }, c.svg);
    const zona = el("rect", { x: M.l, y: M.t, width: c.iw, height: c.ih, fill: "transparent" }, c.svg);
    zona.addEventListener("mousemove", (ev) => {
      const pt = c.svg.createSVGPoint();
      pt.x = ev.clientX; pt.y = ev.clientY;
      const p = pt.matrixTransform(c.svg.getScreenCTM().inverse());
      let mejor = null;
      series.forEach((s) => {
        if (s.sinTip) return;
        s.x.forEach((v, k) => {
          const d = Math.hypot(c.sx(v) - p.x, c.sy(s.y[k]) - p.y);
          if (!mejor || d < mejor.d) mejor = { d, s, k };
        });
      });
      if (!mejor) return;
      const X = c.sx(mejor.s.x[mejor.k]), Y = c.sy(mejor.s.y[mejor.k]);
      cruz.setAttribute("x1", X); cruz.setAttribute("x2", X); cruz.setAttribute("visibility", "visible");
      punto.setAttribute("cx", X); punto.setAttribute("cy", Y);
      punto.setAttribute("stroke", mejor.s.color); punto.setAttribute("visibility", "visible");
      mostrarTip(c, X, Y, `<b>${mejor.s.nombre}</b><br>${opc.xlab}: ${fmt(mejor.s.x[mejor.k])}<br>${opc.ylab}: ${fmt(mejor.s.y[mejor.k])}`);
    });
    zona.addEventListener("mouseleave", () => {
      c.tip.style.display = "none"; cruz.setAttribute("visibility", "hidden"); punto.setAttribute("visibility", "hidden");
    });
    leyenda(cont, series.filter((s) => !s.sinLeyenda));
  }

  /** grupos: [{nombre, color | colores[], valores:[]}] sobre «categorias». */
  function barras(cont, categorias, grupos, opc = {}) {
    const c = lienzo(cont, opc);
    const vals = grupos.flatMap((g) => g.valores.filter((v) => v != null));
    const ys = marcas(0, Math.max(...vals) * 1.12);
    const y1 = ys[ys.length - 1];
    const banda = c.iw / categorias.length;
    c.sxCat = (k) => M.l + banda * (k + 0.5);
    c.sy = (v) => M.t + c.ih - (v / y1) * c.ih;
    ejes(c, null, ys, opc, categorias);
    const ancho = Math.min(46, (banda * 0.75) / grupos.length);
    grupos.forEach((g, j) => {
      g.valores.forEach((v, k) => {
        if (v == null) return;
        const x = c.sxCat(k) + (j - (grupos.length - 1) / 2) * ancho - ancho / 2 + 1;
        const y = c.sy(v), h = M.t + c.ih - y;
        const color = g.colores ? g.colores[k] : g.color;
        const rr = el("path", { d: barraRedondeada(x, y, ancho - 2, h, 4), fill: color, class: "g-barra" }, c.svg);
        rr.addEventListener("mousemove", () => mostrarTip(c, x + ancho, y,
          `<b>${grupos.length > 1 ? g.nombre + " · " : ""}${categorias[k]}</b><br>${opc.ylab}: ${fmt(v)}`));
        rr.addEventListener("mouseleave", () => (c.tip.style.display = "none"));
        if (opc.etiquetas) el("text", { x: x + (ancho - 2) / 2, y: y - 4, class: "g-valor", "text-anchor": "middle" }, c.svg).textContent = fmt(v);
      });
    });
    if (grupos.length > 1) leyenda(cont, grupos);
  }

  function barraRedondeada(x, y, w, h, r) {
    r = Math.min(r, w / 2, h);
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  }

  raiz.Graficas = { lineas, barras };
})(typeof self !== "undefined" ? self : this);
