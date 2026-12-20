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


def test_carpeta_usuario_usa_directorio_localappdata_en_windows(monkeypatch, tmp_path):
    monkeypatch.setattr(datos.sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert datos.carpeta_usuario() == tmp_path / "Local" / "GEARLAB"


def test_carpeta_usuario_respeta_xdg_data_home_en_linux(monkeypatch, tmp_path):
    monkeypatch.setattr(datos.sys, "platform", "linux")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "datos"))
    assert datos.carpeta_usuario() == tmp_path / "datos" / "gearlab"


def test_ruta_usuario_migra_datos_antiguos(monkeypatch, tmp_path):
    proyecto = tmp_path / "proyecto"
    datos_dir = proyecto / "datos"
    datos_dir.mkdir(parents=True)
    antigua = datos_dir / datos.NOMBRE_USUARIO
    antigua.write_text('{"proyecto": {}, "cajas": []}', encoding="utf-8")
    monkeypatch.setattr(datos.sys, "platform", "linux")
    monkeypatch.setattr(datos, "__file__", str(proyecto / "cajas_app" / "datos.py"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "usuario"))
    nueva = datos.ruta_usuario()
    assert nueva.is_file()
    assert json.loads(nueva.read_text(encoding="utf-8"))["cajas"] == []
    assert antigua.is_file()


def test_guardar_crea_respaldo_y_recupera_json_danado(tmp_path):
    ruta = tmp_path / "cajas_usuario.json"
    datos.guardar({"proyecto": {"titulo": "Versión uno"}, "cajas": []}, ruta)
    datos.guardar({"proyecto": {"titulo": "Versión dos"}, "cajas": []}, ruta)
    respaldo = ruta.with_name("cajas_usuario_respaldo.json")
    assert json.loads(respaldo.read_text(encoding="utf-8"))["proyecto"]["titulo"] == "Versión uno"

    ruta.write_text("{ JSON incompleto", encoding="utf-8")
    recuperado = datos.cargar(ruta)

    assert recuperado["proyecto"]["titulo"] == "Versión uno"
    assert json.loads(ruta.read_text(encoding="utf-8"))["proyecto"]["titulo"] == "Versión uno"
