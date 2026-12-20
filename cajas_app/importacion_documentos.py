"""Importación conservadora de relaciones desde documentos locales."""
from __future__ import annotations

import csv
from pathlib import Path

from .busqueda_online import extraer_relaciones


def _texto_excel(ruta: Path) -> str:
    from openpyxl import load_workbook

    libro = load_workbook(ruta, read_only=True, data_only=True)
    partes = []
    try:
        for hoja in libro.worksheets:
            partes.append(f"Hoja: {hoja.title}")
            for fila in hoja.iter_rows(values_only=True):
                celdas = [str(valor).strip() for valor in fila if valor is not None and str(valor).strip()]
                if celdas:
                    partes.append(" : ".join(celdas))
    finally:
        libro.close()
    return "\n".join(partes)


def _texto_pdf(ruta: Path) -> tuple[str, str]:
    from pypdf import PdfReader

    lector = PdfReader(str(ruta))
    paginas = []
    for numero, pagina in enumerate(lector.pages, 1):
        texto = pagina.extract_text() or ""
        if texto.strip():
            paginas.append((numero, texto))
    if not paginas:
        raise ValueError("El PDF no contiene texto seleccionable. Si es un escaneo, se necesitará OCR.")
    return "\n".join(texto for _, texto in paginas), ", ".join(str(n) for n, _ in paginas)


def extraer(ruta_archivo: str | Path) -> dict:
    """Lee PDF/XLSX/XLSM/CSV/TXT y extrae solo valores con etiquetas explícitas."""
    ruta = Path(ruta_archivo)
    extension = ruta.suffix.lower()
    ubicacion = "Documento completo"
    if extension == ".pdf":
        texto, paginas = _texto_pdf(ruta)
        ubicacion = f"Página(s): {paginas}"
    elif extension in (".xlsx", ".xlsm"):
        texto = _texto_excel(ruta)
    elif extension == ".csv":
        with ruta.open("r", encoding="utf-8-sig", newline="") as archivo:
            filas = csv.reader(archivo)
            texto = "\n".join(" : ".join(celda.strip() for celda in fila if celda.strip()) for fila in filas)
    elif extension == ".txt":
        texto = ruta.read_text(encoding="utf-8-sig")
    else:
        raise ValueError("Formato no compatible. Usa PDF, XLSX, XLSM, CSV o TXT.")

    return {"archivo": str(ruta), "ubicacion": ubicacion, "datos": extraer_relaciones(texto)}
