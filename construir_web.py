"""Genera la aplicación web instalable de GEARLAB (Android, iPhone, iPad y navegadores).

Uso:  python construir_web.py [carpeta]      (por defecto: sitio/)

La carpeta resultante se publica en GitHub Pages. También puede abrirse localmente
con cualquier servidor web, p. ej.:  python -m http.server -d sitio
"""
import sys
from pathlib import Path

from cajas_app import analisis, datos, multilenguaje
from cajas_app.datos import parametros_desde_caja
from cajas_app.modelo import calcular


def main():
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "sitio")
    d = datos.cargar_predeterminados()   # datos del repositorio, no los del usuario
    lista = [calcular(parametros_desde_caja(c)) for c in d["cajas"]]
    informe = analisis.generar_informe(lista, "Condiciones propias de cada vehículo")
    indice = multilenguaje.generar_sitio_web(destino, d["proyecto"], d["cajas"], informe)
    print(f"Aplicación web generada en: {indice}")


if __name__ == "__main__":
    main()
