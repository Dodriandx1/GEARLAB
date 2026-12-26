import hashlib
import json

import pytest

from cajas_app import actualizacion, datos


def test_version_instalada_es_la_primera_de_novedades():
    with open(datos.carpeta_recursos() / "novedades.json", encoding="utf-8") as f:
        lista = json.load(f)
    assert actualizacion.version_instalada() == lista[0]["version"]
    claves = [actualizacion._clave(v["version"]) for v in lista]
    assert claves == sorted(claves, reverse=True), "novedades.json debe ir de la versión más nueva a la más antigua"
    assert all(v.get("cambios") for v in lista)


def test_pendientes_solo_versiones_mas_nuevas_y_ordenadas():
    remotas = [{"version": "2.0"}, {"version": "2.10"}, {"version": "2.9"}, {"version": "1.5"}]
    assert [v["version"] for v in actualizacion.pendientes(remotas, "2.1")] == ["2.10", "2.9"]
    assert actualizacion.pendientes(remotas, "2.10") == []


def test_hash_esperado_y_rechazo_de_archivo_ausente():
    suma = hashlib.sha256(b"x").hexdigest().upper()
    sumas = f"{suma}  AnalisisCajasCambios.exe\nabc  otro.bin\n"
    assert actualizacion.hash_esperado(sumas, "AnalisisCajasCambios.exe") == suma.lower()
    with pytest.raises(ValueError):
        actualizacion.hash_esperado("abc  GEARLAB\n", "AnalisisCajasCambios.exe")


def test_descarga_con_hash_incorrecto_no_escribe_nada(tmp_path, monkeypatch):
    archivos = {"SHA256SUMS.txt": b"0" * 64 + b"  AnalisisCajasCambios.exe", "AnalisisCajasCambios.exe": b"exe"}
    monkeypatch.setattr(actualizacion, "_descargar", lambda url, t: archivos[url.rsplit("/", 1)[1]])
    destino = tmp_path / "nuevo.exe"
    with pytest.raises(ValueError):
        actualizacion.descargar_exe(destino)
    assert not destino.exists()
    archivos["SHA256SUMS.txt"] = hashlib.sha256(b"exe").hexdigest().encode() + b"  AnalisisCajasCambios.exe"
    assert actualizacion.descargar_exe(destino).read_bytes() == b"exe"


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="El reemplazo usa cmd.exe")
def test_script_reemplaza_y_vuelve_a_abrir_en_windows(tmp_path):
    import subprocess
    import time
    carpeta = tmp_path / "Peñafiel con espacios"
    carpeta.mkdir()
    marca = carpeta / "abierto.txt"
    actual, nuevo = carpeta / "programa.cmd", carpeta / "nuevo.cmd"
    actual.write_text("@echo vieja>\"%~dp0abierto.txt\"\r\n", encoding="oem")
    nuevo.write_text("@echo nueva>\"%~dp0abierto.txt\"\r\n", encoding="oem")
    script = tmp_path / "act.bat"
    script.write_text(actualizacion.script_reemplazo(nuevo, actual), encoding="oem")
    subprocess.run(["cmd", "/c", str(script)], check=True, timeout=30)
    for _ in range(50):
        if marca.exists():
            break
        time.sleep(0.2)
    assert not nuevo.exists()
    assert "nueva" in actual.read_text(encoding="oem")
    assert marca.read_text(encoding="oem").strip() == "nueva"
