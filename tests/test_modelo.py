import math

import pytest
from matplotlib.figure import Figure

from cajas_app import analisis, datos, exportar, graficas, validacion
from cajas_app.modelo import (CurvaTorque, calcular, diagrama_sierra, radio_rodadura_m,
                              relacion_desde_pares, validar_parametros, velocidad_kmh)

DATOS = datos.cargar_predeterminados()
CAJAS = DATOS["cajas"]


def test_relacion_desde_pares():
    assert relacion_desde_pares([[11, 39]]) == pytest.approx(39 / 11)
    assert relacion_desde_pares([[17, 29], [13, 31]]) == pytest.approx(29 / 17 * 31 / 13)
    assert relacion_desde_pares([]) == 1.0
    with pytest.raises(ValueError):
        relacion_desde_pares([[0, 10]])


def test_radio_neumatico():
    # 185/60 R15: D = 381 + 222 = 603 mm
    assert radio_rodadura_m(185, 60, 15, 1.0) == pytest.approx(0.3015)
    assert radio_rodadura_m(185, 60, 15, 1.0, 0.29) == 0.29


def test_velocidad_a_mano():
    # 3000 rpm, i_t = 4, r = 0.3 m -> 3000*2π/60*0.3/4*3.6
    assert float(velocidad_kmh(3000, 4.0, 0.3)) == pytest.approx(3000 * 2 * math.pi / 60 * 0.3 / 4 * 3.6)


def test_curva_constante_e_interpolada():
    c = CurvaTorque([], 150)
    assert c.constante and float(c(2000)) == 150
    c = CurvaTorque([[1000, 100], [3000, 200]], 200, True)
    assert float(c(2000)) == pytest.approx(150)
    assert c.es_real


@pytest.mark.parametrize("caja", CAJAS, ids=lambda c: c["id"])
def test_calculo_consistente(caja):
    p = datos.parametros_desde_caja(caja)
    assert validar_parametros(p)[0] == []
    res = calcular(p)
    for k, m in enumerate(res.marchas):
        assert m.i_total == pytest.approx(m.i_caja * p.i_dif)
        assert m.t_rueda_real == pytest.approx(m.t_rueda_teo * p.eta_total)
        assert m.fuerza_real == pytest.approx(m.t_rueda_real / p.radio)
        if k + 1 < len(res.marchas):
            nxt = res.marchas[k + 1]
            assert m.escalonamiento == pytest.approx(m.i_caja / nxt.i_caja)
            assert m.rpm_tras_cambio == pytest.approx(p.rpm_cambio / m.escalonamiento)
    v, n = diagrama_sierra(p)
    assert len(v) == 2 * len(p.relaciones)
    assert n[-1] == p.rpm_max


@pytest.mark.parametrize("caja", CAJAS, ids=lambda c: c["id"])
def test_validacion_error_menor_1pct(caja):
    filas = validacion.validar(caja)
    assert len({f["marcha"] for f in filas}) >= 3
    assert all(f["cumple"] for f in filas)


def test_errores_de_validacion():
    p = datos.parametros_desde_caja(CAJAS[0])
    p.eta_caja = 1.5
    p.rpm_min = 7000
    err, _ = validar_parametros(p)
    assert len(err) >= 2


def test_comunes():
    comunes = dict(rpm_min=1000, rpm_max=5000, rpm_ref=3000, rpm_cambio=5000, radio=0.3,
                   i_dif=4.0, eta_caja=0.97, eta_dif=0.97, torque=200)
    res = [calcular(datos.parametros_desde_caja(c, comunes)) for c in CAJAS]
    assert all(r.p.i_dif == 4.0 and r.p.curva.constante for r in res)
    txt = analisis.generar_informe(res, "comunes")
    assert "1)" in txt and "10)" in txt


def test_graficas_y_exportacion(tmp_path):
    res = [calcular(datos.parametros_desde_caja(c)) for c in CAJAS]
    for n in range(len(graficas.GRAFICAS)):
        graficas.dibujar(Figure(), n, res[0])
    for n in range(len(graficas.GRAFICAS_COMPARACION)):
        graficas.dibujar_comparacion(Figure(), n, res)
    exportar.exportar_excel(tmp_path / "r.xlsx", res,
                            [("c1", validacion.validar(CAJAS[0]))], "texto",
                            {"titulo": "x", "resultados": res})
    exportar.exportar_csv(tmp_path, res)
    assert (tmp_path / "r.xlsx").exists() and (tmp_path / "resultados_caja1.csv").exists()


def test_reporte_html(tmp_path):
    from cajas_app import multilenguaje
    ruta = multilenguaje.generar_reporte_html(tmp_path / "r.html", DATOS["proyecto"], CAJAS, "texto")
    html = ruta.read_text(encoding="utf-8")
    assert "/*__" not in html and "ModeloCajas" in html


def test_python_vs_javascript(tmp_path):
    """El modelo en JavaScript (web/modelo.js) debe coincidir con el de Python."""
    import json
    import shutil
    import subprocess
    from pathlib import Path
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js no está instalado")
    modelo_js = Path(__file__).resolve().parent.parent / "web" / "modelo.js"
    script = (f"const M=require({json.dumps(str(modelo_js))});"
              f"const c={json.dumps(CAJAS)};"
              "console.log(JSON.stringify(c.map(x=>M.calcular(x).marchas)));")
    js = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)
    for caja, marchas_js in zip(CAJAS, js):
        res = calcular(datos.parametros_desde_caja(caja))
        for m, mj in zip(res.marchas, marchas_js):
            assert mj["v_max"] == pytest.approx(m.v_max, rel=1e-9)
            assert mj["t_rueda_real"] == pytest.approx(m.t_rueda_real, rel=1e-9)
            assert mj["n_salida"] == pytest.approx(m.n_salida_ref, rel=1e-9)


def test_python_vs_matlab_octave():
    from cajas_app import multilenguaje
    if not multilenguaje.buscar_matlab_octave():
        pytest.skip("MATLAB/Octave no está instalado")
    _, filas, _ = multilenguaje.validar_con_matlab(CAJAS)
    assert filas and all(f["cumple"] == "1" for f in filas)
