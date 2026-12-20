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
