from pypdf import PdfReader

from cajas_app import analisis, datos, graficas, informe_pdf, validacion
from cajas_app.modelo import calcular


def test_informe_pdf_completo(tmp_path):
    base = datos.cargar_predeterminados()
    cajas = base["cajas"]
    propias = [calcular(datos.parametros_desde_caja(c)) for c in cajas]
    comunes = {"rpm_min": 1000, "rpm_max": 5000, "rpm_ref": 3000, "rpm_cambio": 5000, "torque": 200,
               "radio": 0.30, "i_dif": 4.10, "eta_caja": 0.97, "eta_dif": 0.97}
    lista = [calcular(datos.parametros_desde_caja(c, comunes)) for c in cajas]
    txt = analisis.generar_informe(lista, "Condiciones equivalentes")
    ruta = informe_pdf.generar(tmp_path / "informe.pdf", base["proyecto"], cajas, propias,
                               [validacion.validar(c) for c in cajas], txt,
                               {"titulo": "Condiciones equivalentes", "resultados": lista}, "9.9")
    pdf = PdfReader(ruta)
    n_graf = len(cajas) * (1 + len(graficas.GRAFICAS)) + len(graficas.GRAFICAS_COMPARACION)
    assert len(pdf.pages) >= 1 + n_graf + len(cajas) + 1  # portada, cajas y gráficas, validación, análisis
    texto = " ".join(p.extract_text() for p in pdf.pages)
    for esperado in (base["proyecto"]["docente"], "Validación analítica", "1)", "10)", "Página 1"):
        assert esperado in texto
    assert "datos de ejemplo" in texto.lower()
