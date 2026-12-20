"""Exportación de resultados a Excel/CSV y de gráficas a PNG/PDF."""
from __future__ import annotations

import csv
from pathlib import Path

from . import graficas
from .modelo import Resultados, curvas

ENCABEZADO = ["Marcha", "i caja", "i total", "n salida caja [rpm]", "ω salida [rad/s]", "n rueda [rpm]",
              "v @ n_ref [km/h]", "v @ n_min [km/h]", "v máx @ n_max [km/h]",
              "T salida caja teórico [N·m]", "T salida caja real [N·m]",
              "T eje motriz teórico [N·m]", "T eje motriz real [N·m]", "F tracción [N]",
              "Escalonamiento φ", "rpm tras cambio", "Caída rpm"]


def filas_resultados(res: Resultados):
    filas = []
    todas = res.marchas + ([res.reversa] if res.reversa else [])
    for m in todas:
        filas.append([m.marcha, m.i_caja, m.i_total, m.n_salida_ref, m.w_salida_ref, m.n_rueda_ref,
                      m.v_ref, m.v_min, m.v_max, m.t_salida_teo, m.t_salida_real,
                      m.t_rueda_teo, m.t_rueda_real, m.fuerza_real,
                      m.escalonamiento, m.rpm_tras_cambio, m.caida_rpm])
    return filas


def filas_parametros(res: Resultados):
    p = res.p
    return [["Caja", p.nombre], ["Relación diferencial i_d", p.i_dif], ["Eficiencia caja", p.eta_caja],
            ["Eficiencia grupo final", p.eta_dif], ["Eficiencia total", p.eta_total],
            ["rpm mínimo", p.rpm_min], ["rpm máximo", p.rpm_max], ["rpm referencia", p.rpm_ref],
            ["rpm de cambio", p.rpm_cambio], ["Radio de rodadura [m]", p.radio],
            ["Torque del motor @ n_ref [N·m]", float(p.curva(p.rpm_ref))], ["Modelo de torque", p.curva.descripcion],
            ["Abertura i1/iz", res.abertura], ["Escalonamiento medio", res.escalonamiento_medio]]


def exportar_excel(ruta: Path, resultados: list, validacion=None, analisis: str = "", comparacion=None,
                   hojas=None):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    wb.remove(wb.active)
    negrita = Font(bold=True)
    relleno = PatternFill("solid", fgColor="DDEBF7")

    def encabezado(ws, fila):
        ws.append(fila)
        for c in ws[ws.max_row]:
            c.font = negrita
            c.fill = relleno

    for j, res in enumerate(resultados):
        ws = wb.create_sheet(f"Caja {j + 1}")
        ws.append(["Parámetros"])
        ws["A1"].font = Font(bold=True, size=12)
        for f in filas_parametros(res):
            ws.append(f)
        ws.append([])
        ws.append(["Resultados por marcha (régimen de referencia)"])
        ws.cell(ws.max_row, 1).font = Font(bold=True, size=12)
        encabezado(ws, ENCABEZADO)
        for f in filas_resultados(res):
            ws.append([round(x, 4) if isinstance(x, float) else x for x in f])
        ws.column_dimensions["A"].width = 32
        # curvas
        wc = wb.create_sheet(f"Curvas caja {j + 1}")
        rpm, cs = curvas(res.p, 60)
        cab = ["rpm", "T motor [N·m]"]
        for c in cs:
            cab += [f"v {c['marcha']} [km/h]", f"T eje {c['marcha']} [N·m]"]
        encabezado(wc, cab)
        for k, n in enumerate(rpm):
            fila = [round(float(n), 1), round(float(res.p.curva(n)), 2)]
            for c in cs:
                fila += [round(float(c["v"][k]), 3), round(float(c["t_rueda_real"][k]), 2)]
            wc.append(fila)

    if comparacion:
        ws = wb.create_sheet("Comparación")
        ws.append(["Condiciones", comparacion.get("titulo", "")])
        encabezado(ws, ["Caja", "Marchas", "i 1.ª", "i última", "Abertura", "φ medio", "Caída media [rpm]",
                        "T eje 1.ª [N·m]", "v máx última [km/h]"])
        for j, r in enumerate(comparacion["resultados"]):
            ws.append([r.p.nombre, len(r.marchas), round(r.marchas[0].i_caja, 4), round(r.marchas[-1].i_caja, 4),
                       round(r.abertura, 3), round(r.escalonamiento_medio, 3), round(r.caida_media, 1),
                       round(r.marchas[0].t_rueda_real, 1), round(r.marchas[-1].v_max, 2)])
        ws.column_dimensions["A"].width = 45

    if validacion:
        ws = wb.create_sheet("Validación")
        encabezado(ws, ["Caja", "Marcha", "Magnitud", "Unidad", "Analítico", "Software", "Error [%]", "Cumple ≤1 %"])
        for caja, filas in validacion:
            for f in filas:
                ws.append([caja, f["marcha"], f["magnitud"], f["unidad"], round(f["analitico"], 4),
                           round(f["software"], 4), round(f["error"], 5), "Sí" if f["cumple"] else "NO"])

    for nombre, h in (hojas or []):
        ws = wb.create_sheet(f"Formato docente {nombre}"[:31])
        ws.append([f"RELACIÓN DE TRANSMISIÓN EN LA CAJA DE VELOCIDADES — {nombre}"])
        ws.cell(ws.max_row, 1).font = Font(bold=True, size=12)
        ws.append(["RPM DEL MOTOR", h["rpm_motor"], "PAR MOTOR [N·m]", h["par_motor"]])
        ws.append([])
        encabezado(ws, ["Piñón", "# de dientes"])
        for z, n in h["dientes"]:
            ws.append([z, n])
        ws.append([])
        encabezado(ws, ["Marcha", "Engranajes", "Relación (x : 1)", "RPM", "Par motor [N·m]", "Par con pérdidas [N·m]"])
        for f in h["filas"]:
            ws.append([f["marcha"], f["formula"], round(f["i_caja"], 4), round(f["rpm_salida"], 1),
                       round(f["par_salida"], 2), round(f["par_salida_real"], 2)])
        ws.append([])
        ws.append(["i_difer = # dientes corona / # dientes piñón de ataque", "Zp", h["zp"], "Zc", h["zc"],
                   "i_dif", round(h["i_dif"], 4)])
        ws.append([])
        encabezado(ws, ["Marcha", "i caja", "i diferencial", "i total = i_caja·i_difer",
                        "n_A = n_M / i_total [rpm]", "Vv = 2π·R_din·n_M·6e-5 / i_total [km/h]"])
        for f in h["filas"]:
            ws.append([f["marcha"], round(f["i_caja"], 4), round(h["i_dif"], 4), round(f["i_total"], 3),
                       round(f["n_arbol"], 2), round(f["vv"], 3)])
        ws.append([])
        r = h["radios"]
        n = h["neumatico"]
        encabezado(ws, ["Neumático", "Valor"])
        for fila in (["Designación", n.get("designacion", "")], ["Rin [pulg]", n["rin"]], ["Ancho [mm]", n["ancho"]],
                     ["Relación de aspecto [%]", n["perfil"]], ["R nominal [mm]", round(r["r_nominal"], 3)],
                     ["R estático [mm]", round(r["r_estatico"], 3)], ["R dinámico [mm]", round(r["r_dinamico"], 3)]):
            ws.append(fila)
        ws.column_dimensions["A"].width = 24
        ws.column_dimensions["B"].width = 44

    if analisis:
        ws = wb.create_sheet("Análisis")
        for linea in analisis.splitlines():
            ws.append([linea])
        ws.column_dimensions["A"].width = 120

    wb.save(ruta)
    return ruta


def exportar_csv(carpeta: Path, resultados: list):
    rutas = []
    for j, res in enumerate(resultados):
        ruta = Path(carpeta) / f"resultados_caja{j + 1}.csv"
        with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            for fila in filas_parametros(res):
                w.writerow(fila)
            w.writerow([])
            w.writerow(ENCABEZADO)
            for fila in filas_resultados(res):
                w.writerow(["" if x is None else (f"{x:.4f}" if isinstance(x, float) else x) for x in fila])
        rutas.append(ruta)
    return rutas


def exportar_graficas(carpeta: Path, resultados: list, comparacion=None, dpi=200):
    """Guarda todas las gráficas en PNG y en un único PDF."""
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.figure import Figure

    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    pdf_ruta = carpeta / "graficas.pdf"
    with graficas.tema_claro(), PdfPages(pdf_ruta) as pdf:
        for j, res in enumerate(resultados):
            for n in range(len(graficas.GRAFICAS)):
                fig = Figure(figsize=(9, 5.5))
                graficas.dibujar(fig, n, res)
                fig.savefig(carpeta / f"caja{j + 1}_grafica{n + 1}.png", dpi=dpi)
                pdf.savefig(fig)
        if comparacion:
            for n in range(len(graficas.GRAFICAS_COMPARACION)):
                fig = Figure(figsize=(11, 7) if n == 5 else (9, 5.5))
                graficas.dibujar_comparacion(fig, n, comparacion["resultados"], comparacion.get("titulo", ""))
                fig.savefig(carpeta / f"comparacion_8{'abcdef'[n]}.png", dpi=dpi)
                pdf.savefig(fig)
    return pdf_ruta


def exportar_validacion_csv(ruta: Path, cajas: list):
    """Resultados del software por marcha, para la validación en MATLAB/Octave y JavaScript.

    ``cajas`` es la lista de diccionarios de caja (ya con «usar_curva» aplicado).
    """
    from .datos import parametros_desde_caja
    from .modelo import calcular

    with open(ruta, "w", newline="", encoding="utf-8") as f:
        f.write("caja;marcha;relacion;n_salida;velocidad;torque;v_max\n")
        for j, c in enumerate(cajas):
            res = calcular(parametros_desde_caja(c))
            for m in res.marchas:
                f.write(f"Caja {j + 1};{m.marcha};{m.i_caja:.10g};{m.n_salida_ref:.10g};{m.v_ref:.10g};"
                        f"{m.t_rueda_real:.10g};{m.v_max:.10g}\n")
    return ruta
