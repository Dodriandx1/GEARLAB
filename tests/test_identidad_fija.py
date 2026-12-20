import json

from cajas_app import datos


def test_cargar_fija_identidad_academica_aunque_el_json_haya_sido_editado(tmp_path):
    ruta = tmp_path / "cajas_usuario.json"
    ruta.write_text(json.dumps({
        "proyecto": {
            "institucion": "Otra institución",
            "curso": "Otro curso",
            "autores": ["Autor falso"],
            "docente": "Otro docente",
        },
        "cajas": [],
    }), encoding="utf-8")

    contenido = datos.cargar(ruta)

    assert contenido["proyecto"]["institucion"] == "UIDE"
    assert contenido["proyecto"]["curso"] == "Sistemas Automotrices 5-EIA-X — II-GYE-2026"
    assert contenido["proyecto"]["autores"] == ["LUIS ADRIAN PEÑAFIEL FAJARDO"]
    assert contenido["proyecto"]["docente"] == "ING ERASMO ISRAEL GARCIA OCHOA"


def test_guardar_no_permite_alterar_identidad_academica(tmp_path):
    ruta = tmp_path / "cajas_usuario.json"
    contenido = {
        "proyecto": {
            "institucion": "Modificada",
            "curso": "Modificado",
            "autores": ["Otro"],
            "docente": "Otro",
        },
        "cajas": [],
    }

    datos.guardar(contenido, ruta)
    guardado = json.loads(ruta.read_text(encoding="utf-8"))

    assert guardado["proyecto"]["institucion"] == "UIDE"
    assert guardado["proyecto"]["curso"] == "Sistemas Automotrices 5-EIA-X — II-GYE-2026"
    assert guardado["proyecto"]["autores"] == ["LUIS ADRIAN PEÑAFIEL FAJARDO"]
    assert guardado["proyecto"]["docente"] == "ING ERASMO ISRAEL GARCIA OCHOA"
