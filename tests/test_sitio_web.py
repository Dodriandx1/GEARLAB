"""La aplicación web instalable (PWA) se genera completa y con los datos incrustados."""
import json

from cajas_app import datos, multilenguaje


def test_generar_sitio_web(tmp_path):
    d = datos.cargar_predeterminados()
    indice = multilenguaje.generar_sitio_web(tmp_path, d["proyecto"], d["cajas"], "informe de prueba")
    html = indice.read_text(encoding="utf-8")
    assert '<link rel="manifest" href="manifest.webmanifest">' in html
    assert 'serviceWorker.register("sw.js")' in html
    assert '"app": true' in html
    assert "/*__" not in html  # no quedan marcadores sin reemplazar
    manifiesto = json.loads((tmp_path / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifiesto["display"] == "standalone"
    assert manifiesto["start_url"] == "./"
    sw = (tmp_path / "sw.js").read_text(encoding="utf-8")
    assert "index.html" in sw and "__VERSION__" not in sw


def test_reporte_de_escritorio_no_es_app(tmp_path):
    d = datos.cargar_predeterminados()
    ruta = multilenguaje.generar_reporte_html(tmp_path / "r.html", d["proyecto"], d["cajas"])
    html = ruta.read_text(encoding="utf-8")
    assert "manifest.webmanifest" not in html
    assert '"app": false' in html
