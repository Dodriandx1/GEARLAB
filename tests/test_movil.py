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
    assert len(app.filas_res) == 7                # 6 marchas + reversa de la Caja 1
    assert len(app.box_res.children) == 7
    assert round(app.filas_res[0].i_caja, 4) == 4.6799
    # Comparar y Hoja quedan calculadas desde el inicio (sin depender del cambio de pestaña).
    assert len(app.box_comp.children) == 3
    assert len(app.filas_hoja) > 0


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
    primera = app.filas_hoja[0]
    assert f"{primera['i_caja']:.2f}" == "4.68" and f"{primera['vv']:.2f}" == "1.11"


def test_edicion_validacion_y_guardado(app, tmp_path):
    app.entradas[("motor", "rpm_ref")].value = 3500
    app.calcular(app)
    assert (tmp_path / "cajas_movil.json").is_file()
    assert app.datos["cajas"][0]["motor"]["rpm_ref"] == 3500
    app.entradas[("eficiencia", "caja")].value = 1.5
    app.calcular(app)
    assert "eficiencias" in app.lbl_estado.text


def test_leer_relacion():
    from gearlab_movil.app import leer_relacion, texto_relacion
    pares, rel = leer_relacion("31:41 13:46")
    assert pares == [[31, 41], [13, 46]] and round(rel, 4) == 4.6799
    assert leer_relacion("1") == ([], 1.0)
    assert leer_relacion("0,8367")[1] == 0.8367
    for malo in ("", "abc", "31:0", "31:41:2", "1 2"):
        with pytest.raises(ValueError):
            leer_relacion(malo)
    assert texto_relacion({"pares": [[9, 43]], "relacion": 4.7778}) == "9:43"
    assert texto_relacion({"pares": [], "relacion": 1}) == "1"


def test_editar_relaciones_de_la_caja(app, tmp_path):
    # Cambiar los dientes de la 1.ª y la relación del diferencial, y quitar una marcha.
    app.filas_marchas[0][0].value = "31:41 13:50"
    app.ent_dif.value = "4.1"
    app._quitar_marcha(None)
    app.calcular(app)
    caja = app.datos["cajas"][0]
    assert len(caja["marchas"]) == 5 and caja["marchas"][0]["pares"] == [[31, 41], [13, 50]]
    assert round(app.res.marchas[0].i_caja, 4) == round(41 / 31 * 50 / 13, 4)
    assert caja["diferencial"] == {"pares": [], "relacion": 4.1}
    assert "dientes" not in caja                     # la tabla Z1…Zn ya no corresponde
    assert len(app.filas_hoja) == 6                  # 5 marchas + reversa
    # Agregar una marcha y quitar la reversa.
    app._agregar_marcha(None)
    app.ent_rev.value = ""
    app.calcular(app)
    assert len(app.datos["cajas"][0]["marchas"]) == 6 and app.res.reversa is None
    # Un error de escritura se informa y no se calcula.
    app.filas_marchas[1][0].value = "23:x"
    app.calcular(app)
    assert "2.ª" in app.lbl_estado.text
