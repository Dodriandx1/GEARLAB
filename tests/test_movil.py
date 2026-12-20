"""App móvil nativa (Toga): se prueba con el backend de pruebas «toga_dummy», sin teléfono."""
import os

import pytest

pytest.importorskip("toga_dummy")
os.environ["TOGA_BACKEND"] = "toga_dummy"


@pytest.fixture
def app(tmp_path, monkeypatch):
    from gearlab_movil import app as modulo
    monkeypatch.setattr(modulo.GearlabMovil, "_archivo", lambda self: tmp_path / "cajas_movil.json")
    return modulo.main()


def test_arranca_con_resultados(app):
    assert [t.text for t in app.pestanas.content] == ["Caja", "Resultados", "Gráficas", "Comparar", "Hoja"]
    assert len(app.pestanas.content) <= 5          # límite de pestañas de Android
    assert len(app.tabla_res.data) == 7           # 6 marchas + reversa de la Caja 1
    assert app.tabla_res.data[0].i_caja == "4.6799"
    # Comparar y Hoja quedan calculadas desde el inicio (sin depender del cambio de pestaña).
    assert len(app.tabla_comp.data) == 3
    assert len(app.tabla_hoja.data) > 0


def test_todas_las_graficas_se_dibujan(app):
    from gearlab_movil.app import GRAFICAS, GRAFICAS_COMP
    for g in GRAFICAS:
        app.sel_graf.value = g
        app.dibujar()
        assert len(app.lienzo.root_state.drawing_actions) > 20, g
    app.comparar()
    for g in GRAFICAS_COMP:
        app.sel_comp.value = g
        app._dibujar_comp()
        assert len(app.lienzo_comp.root_state.drawing_actions) > 20, g
    assert "ANÁLISIS COMPARATIVO" in app.txt_informe.value


def test_hoja_igual_al_excel_del_docente(app):
    app.in_h_rpm.value, app.in_h_par.value = 200, 100
    app.calcular_hoja()
    primera = app.tabla_hoja.data[0]
    assert primera.i_caja == "4.68 : 1" and primera.vv_kmh == "1.11"


def test_edicion_validacion_y_guardado(app, tmp_path):
    app.entradas[("motor", "rpm_ref")].value = 3500
    app.calcular(app)
    assert (tmp_path / "cajas_movil.json").is_file()
    assert app.datos["cajas"][0]["motor"]["rpm_ref"] == 3500
    app.entradas[("eficiencia", "caja")].value = 1.5
    app.calcular(app)
    assert "eficiencias" in app.lbl_estado.text
