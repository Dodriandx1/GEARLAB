from cajas_app.busqueda_online import extraer_relaciones


def test_extrae_relaciones_etiquetadas_en_ingles():
    datos = extraer_relaciones(
        "1st gear: 3.545, 2nd gear: 1.904, 3rd: 1.280, "
        "Reverse: 3.250, Final drive ratio: 4.100"
    )
    assert datos["marchas"] == {1: 3.545, 2: 1.904, 3: 1.280}
    assert datos["reversa"] == 3.250
    assert datos["diferencial"] == 4.100


def test_no_inventa_relaciones_sin_etiquetas():
    datos = extraer_relaciones("Toyota Corolla 2018, 1.8L, 132 hp, 6 speed")
    assert datos == {"marchas": {}, "reversa": None, "diferencial": None}


def test_acepta_etiquetas_alternativas():
    datos = extraer_relaciones("Gear 1 3.80; Gear 2 2.10; axle ratio 4.30")
    assert datos["marchas"] == {1: 3.8, 2: 2.1}
    assert datos["diferencial"] == 4.3



def test_busqueda_acepta_marca_modelo_sin_anio(monkeypatch):
    from cajas_app import busqueda_online

    consultas = []
    class Respuesta:
        headers = {}
        def read(self, *args):
            return b""
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    def fake_urlopen(request, timeout=0):
        consultas.append(request.full_url)
        return Respuesta()

    monkeypatch.setattr(busqueda_online, "urlopen", fake_urlopen)
    resultados = busqueda_online.buscar_relaciones("Toyota", "Corolla", None)
    assert resultados == []
    assert consultas
    assert all("Toyota" in url and "Corolla" in url for url in consultas)


def test_busqueda_exige_marca_y_modelo():
    from cajas_app.busqueda_online import buscar_relaciones
    import pytest

    with pytest.raises(ValueError):
        buscar_relaciones("Toyota", "", None)


def test_extrae_etiquetas_en_espanol():
    datos = extraer_relaciones(
        "1a marcha: 3.545, segunda marcha: 1.904, tercera marcha: 1.280, "
        "marcha atrás: 3.250, relación del diferencial: 4.100"
    )
    assert datos["marchas"] == {1: 3.545, 2: 1.904, 3: 1.280}
    assert datos["reversa"] == 3.250
    assert datos["diferencial"] == 4.100


def test_importa_relaciones_desde_csv(tmp_path):
    from cajas_app.importacion_documentos import extraer

    archivo = tmp_path / "relaciones.csv"
    archivo.write_text(
        "Marcha,Relación\\n1st gear,3.545\\n2nd gear,1.904\\n"
        "Reverse,3.250\\nFinal drive ratio,4.100\\n",
        encoding="utf-8",
    )
    resultado = extraer(archivo)
    assert resultado["datos"]["marchas"] == {1: 3.545, 2: 1.904}
    assert resultado["datos"]["reversa"] == 3.250
    assert resultado["datos"]["diferencial"] == 4.100


def test_importacion_no_inventa_valores_sin_etiquetas(tmp_path):
    from cajas_app.importacion_documentos import extraer

    archivo = tmp_path / "sin_datos.txt"
    archivo.write_text("Vehicle engine 2.0L, 150 hp, six speed", encoding="utf-8")
    resultado = extraer(archivo)
    assert resultado["datos"]["marchas"] == {}
    assert resultado["datos"]["reversa"] is None
    assert resultado["datos"]["diferencial"] is None
