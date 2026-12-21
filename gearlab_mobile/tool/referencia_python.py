"""Genera test/referencia_python.json con los resultados del motor Python (referencia de verdad).

Uso (desde la raíz del repositorio):  python gearlab_mobile/tool/referencia_python.py
"""
import copy
import dataclasses
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from cajas_app import analisis, datos, hoja, validacion  # noqa: E402
from cajas_app.datos import parametros_desde_caja  # noqa: E402
from cajas_app.modelo import calcular, curvas, diagrama_sierra, validar_parametros  # noqa: E402

COMUNES = {"rpm_min": 1000.0, "rpm_max": 5000.0, "rpm_ref": 3000.0, "rpm_cambio": 5000.0,
           "torque": 200.0, "radio": 0.30, "i_dif": 4.10, "eta_caja": 0.97, "eta_dif": 0.97}


def marcha(m):
    d = dataclasses.asdict(m)
    return {k: v for k, v in d.items() if k != "marcha" and k != "es_reversa"} | {"marcha": m.marcha}


def caja_ref(c, comunes=None):
    p = parametros_desde_caja(c, comunes)
    r = calcular(p)
    rpm, cur = curvas(p, 25)
    v, n = diagrama_sierra(p)
    err, adv = validar_parametros(p)
    return {
        "radio": p.radio, "i_dif": p.i_dif, "eta_total": p.eta_total,
        "marchas": [marcha(m) for m in r.marchas],
        "reversa": marcha(r.reversa) if r.reversa else None,
        "abertura": r.abertura, "escalonamiento_medio": r.escalonamiento_medio, "caida_media": r.caida_media,
        "sierra_v": v, "sierra_n": [float(x) for x in n],
        "curvas_rpm": [float(x) for x in rpm],
        "curvas": [{"v": [float(x) for x in d["v"]], "t_rueda_real": [float(x) for x in d["t_rueda_real"]]} for d in cur],
        "errores": err, "advertencias": adv,
    }


def main():
    contenido = datos.cargar_predeterminados()
    cajas = contenido["cajas"]
    # Variante con radio manual y sin reversa, para cubrir esas ramas.
    extra = copy.deepcopy(cajas[0])
    extra["nombre"] = "Variante: radio manual"
    extra["neumatico"]["radio_manual"] = 0.31
    extra["reversa"] = None
    todas = cajas + [extra]
    salida = {"cajas": todas, "resultados": [], "comunes": [], "hojas": [], "validacion": []}
    for c in todas:
        salida["resultados"].append(caja_ref(c))
        salida["comunes"].append(caja_ref(c, COMUNES))
        rpm, par = hoja.valores_por_defecto(c)
        h = hoja.calcular_hoja(c, rpm, par)
        salida["hojas"].append({"rpm": rpm, "par": par, "i_dif": h["i_dif"], "zp": h["zp"], "zc": h["zc"],
                                "radios": h["radios"], "loco": h["loco"], "dientes": h["dientes"],
                                "filas": [{k: f[k] for k in ("marcha", "formula", "i_caja", "rpm_salida", "par_salida",
                                                             "par_salida_real", "i_total", "n_arbol", "vv")}
                                          for f in h["filas"]]})
        salida["validacion"].append([{k: f[k] for k in ("marcha", "magnitud", "analitico", "software", "error")}
                                     for f in validacion.validar(c)])
    tres = [calcular(parametros_desde_caja(c, COMUNES)) for c in cajas]
    salida["informe_comunes"] = analisis.generar_informe(
        tres, "Condiciones equivalentes: 1000–5000 rpm, T = 200 N·m, r = 0.30 m, i_d = 4.10")
    propias = [calcular(parametros_desde_caja(c)) for c in cajas]
    salida["informe_propias"] = analisis.generar_informe(propias, "Condiciones propias de cada vehículo")
    destino = Path(__file__).resolve().parents[1] / "test" / "referencia_python.json"
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Referencia escrita en {destino}")


if __name__ == "__main__":
    main()
