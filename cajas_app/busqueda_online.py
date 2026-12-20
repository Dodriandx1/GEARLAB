"""Búsqueda web internacional y extracción conservadora de relaciones de transmisión.

Solo se extraen cifras explícitamente etiquetadas en los fragmentos del buscador.
Cada resultado conserva su URL para que el usuario pueda verificarlo antes de aplicarlo.
"""
from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urlencode, urlparse
from urllib.request import Request, urlopen
import re
import time


class _ResultadosHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.actual = None
        self.destino = None
        self.profundidad = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        clases = attrs.get("class", "")
        if tag == "div" and "result" in clases.split() and "results_links" in clases:
            self.actual = {"title": "", "snippet": "", "url": ""}
        if self.actual is None:
            return
        if tag == "a" and "result__a" in clases.split():
            self.destino = "title"
            self.actual["url"] = _url_resultado(attrs.get("href", ""))
        elif tag in ("a", "div") and "result__snippet" in clases.split():
            self.destino = "snippet"
        if self.destino:
            self.profundidad += 1

    def handle_endtag(self, tag):
        if self.destino:
            self.profundidad -= 1
            if self.profundidad <= 0:
                self.destino = None
                self.profundidad = 0
        if tag == "div" and self.actual is not None and self.destino is None:
            if self.actual.get("title") and self.actual.get("url"):
                self.items.append(self.actual)
            self.actual = None

    def handle_data(self, data):
        if self.actual is not None and self.destino:
            self.actual[self.destino] += data.strip() + " "


def _url_resultado(href):
    if not href:
        return ""
    parsed = urlparse(href)
    if "duckduckgo.com" in parsed.netloc:
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        return unquote(target) if target else href
    return href


def extraer_relaciones(texto):
    """Devuelve solo relaciones etiquetadas; evita inferir valores por posición."""
    texto = re.sub(r"\\s+", " ", texto or "").replace(",", ".")
    patrones = {
        1: r"(?:1st|first|1(?:st)?\\s+gear|gear\\s*1)\\s*(?:gear)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})",
        2: r"(?:2nd|second|2(?:nd)?\\s+gear|gear\\s*2)\\s*(?:gear)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})",
        3: r"(?:3rd|third|3(?:rd)?\\s+gear|gear\\s*3)\\s*(?:gear)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})",
        4: r"(?:4th|fourth|4(?:th)?\\s+gear|gear\\s*4)\\s*(?:gear)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})",
        5: r"(?:5th|fifth|5(?:th)?\\s+gear|gear\\s*5)\\s*(?:gear)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})",
        6: r"(?:6th|sixth|6(?:th)?\\s+gear|gear\\s*6)\\s*(?:gear)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})",
        7: r"(?:7th|seventh|7(?:th)?\\s+gear|gear\\s*7)\\s*(?:gear)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})",
        8: r"(?:8th|eighth|8(?:th)?\\s+gear|gear\\s*8)\\s*(?:gear)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})",
    }
    marchas = {}
    for numero, patron in patrones.items():
        m = re.search(patron, texto, re.I)
        if m:
            valor = float(m.group(1))
            if 0.2 <= valor <= 15:
                marchas[numero] = valor
    m = re.search(r"(?:reverse|revers(?:e|a)|reverse gear|R\\s*gear)\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})", texto, re.I)
    reversa = float(m.group(1)) if m and 0.2 <= float(m.group(1)) <= 15 else None
    m = re.search(r"(?:final\\s+drive|differential|axle\\s+ratio|drive\\s+ratio)\\s*(?:ratio)?\\s*[:=\\-]?\\s*(\\d{1,2}\\.\\d{1,4})", texto, re.I)
    diferencial = float(m.group(1)) if m and 0.2 <= float(m.group(1)) <= 15 else None
    return {"marchas": marchas, "reversa": reversa, "diferencial": diferencial}


def buscar_relaciones(marca, modelo, anio, max_resultados=12):
    """Consulta DuckDuckGo HTML y reúne resultados con cifras etiquetadas."""
    base = f'"{marca}" "{modelo}" {anio}'
    consultas = (
        f"{base} transmission gear ratios 1st 2nd 3rd 4th 5th 6th",
        f"{base} gearbox reverse gear ratio final drive ratio",
        f"{base} transmission specifications workshop manual gear ratios",
    )
    resultados = []
    vistos = set()
    for consulta in consultas:
        url = "https://html.duckduckgo.com/html/?" + urlencode({"q": consulta})
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; GearLab/1.0)"})
        with urlopen(req, timeout=15) as respuesta:
            html = respuesta.read().decode("utf-8", errors="replace")
        parser = _ResultadosHTML()
        parser.feed(html)
        for item in parser.items:
            if not item["url"] or item["url"] in vistos:
                continue
            vistos.add(item["url"])
            texto = (item["title"] + " " + item["snippet"]).strip()
            valores = extraer_relaciones(texto)
            resultados.append({
                "titulo": item["title"].strip(),
                "url": item["url"],
                "fragmento": item["snippet"].strip(),
                **valores,
            })
            if len(resultados) >= max_resultados:
                return resultados
        time.sleep(0.25)
    return resultados
