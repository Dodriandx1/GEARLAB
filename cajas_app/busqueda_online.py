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
        self.nivel = 0
        self.captura = None

    def handle_starttag(self, tag, attrs):
        clases = dict(attrs).get("class", "").split()
        if tag == "div" and "result" in clases and "results_links" in clases:
            self.actual = {"title": "", "snippet": "", "url": ""}
            self.nivel = 1
            return
        if self.actual is None:
            return
        self.nivel += 1
        if tag == "a" and "result__a" in clases:
            self.captura = "title"
            self.actual["url"] = _url_resultado(dict(attrs).get("href", ""))
        elif "result__snippet" in clases:
            self.captura = "snippet"

    def handle_endtag(self, tag):
        if self.actual is None:
            return
        if tag == "a" and self.captura == "title":
            self.captura = None
        elif tag == "div" and self.captura == "snippet":
            self.captura = None
        self.nivel -= 1
        if self.nivel <= 0:
            if self.actual.get("title") and self.actual.get("url"):
                self.items.append(self.actual)
            self.actual = None
            self.nivel = 0
            self.captura = None

    def handle_data(self, data):
        if self.actual is not None and self.captura:
            self.actual[self.captura] += data + " "



class _TextoPlanoHTML(HTMLParser):
    """Convierte HTML en texto sin ejecutar ni conservar scripts."""
    def __init__(self):
        super().__init__()
        self.partes = []
        self.omitir = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.omitir += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.omitir:
            self.omitir -= 1

    def handle_data(self, data):
        if not self.omitir and data.strip():
            self.partes.append(data.strip())

    def texto(self):
        return re.sub(r"\s+", " ", " ".join(self.partes))


def _leer_pagina_publica(url):
    """Lee una página HTML pública con límites de tiempo y tamaño."""
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; GearLab/1.0)"})
        with urlopen(req, timeout=5) as respuesta:
            tipo = respuesta.headers.get("Content-Type", "").lower()
            if "html" not in tipo:
                return ""
            html = respuesta.read(1_200_000).decode("utf-8", errors="replace")
        parser = _TextoPlanoHTML()
        parser.feed(html)
        return parser.texto()
    except Exception:
        return ""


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
    texto = re.sub(r"\s+", " ", texto or "").replace(",", ".")
    patrones = {
        1: r"(?:1st|first|1(?:st)?\s+gear|gear\s*1|1[.ªa]?\s*marcha|primera\s+marcha)\s*(?:gear|marcha)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})",
        2: r"(?:2nd|second|2(?:nd)?\s+gear|gear\s*2|2[.ªa]?\s*marcha|segunda\s+marcha)\s*(?:gear|marcha)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})",
        3: r"(?:3rd|third|3(?:rd)?\s+gear|gear\s*3|3[.ªa]?\s*marcha|tercera\s+marcha)\s*(?:gear|marcha)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})",
        4: r"(?:4th|fourth|4(?:th)?\s+gear|gear\s*4|4[.ªa]?\s*marcha|cuarta\s+marcha)\s*(?:gear|marcha)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})",
        5: r"(?:5th|fifth|5(?:th)?\s+gear|gear\s*5|5[.ªa]?\s*marcha|quinta\s+marcha)\s*(?:gear|marcha)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})",
        6: r"(?:6th|sixth|6(?:th)?\s+gear|gear\s*6|6[.ªa]?\s*marcha|sexta\s+marcha)\s*(?:gear|marcha)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})",
        7: r"(?:7th|seventh|7(?:th)?\s+gear|gear\s*7|7[.ªa]?\s*marcha|séptima\s+marcha|septima\s+marcha)\s*(?:gear|marcha)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})",
        8: r"(?:8th|eighth|8(?:th)?\s+gear|gear\s*8|8[.ªa]?\s*marcha|octava\s+marcha)\s*(?:gear|marcha)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})",
    }
    marchas = {}
    for numero, patron in patrones.items():
        m = re.search(patron, texto, re.I)
        if m:
            valor = float(m.group(1))
            if 0.2 <= valor <= 15:
                marchas[numero] = valor
    m = re.search(r"(?:reverse|revers(?:e|a)|reverse gear|R\s*gear|marcha\s+atr[aá]s)\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})", texto, re.I)
    reversa = float(m.group(1)) if m and 0.2 <= float(m.group(1)) <= 15 else None
    m = re.search(r"(?:final\s+drive|differential|axle\s+ratio|drive\s+ratio|relaci[oó]n\s+(?:del\s+)?diferencial|grupo\s+final)\s*(?:ratio)?\s*[:=\-]?\s*(\d{1,2}\.\d{1,4})", texto, re.I)
    diferencial = float(m.group(1)) if m and 0.2 <= float(m.group(1)) <= 15 else None
    return {"marchas": marchas, "reversa": reversa, "diferencial": diferencial}


def _calidad_fuente(url):
    """Clasifica el tipo de fuente; no declara verificados los datos mecánicos."""
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    oficiales = (".toyota.com", ".ford.com", ".gm.com", ".chevrolet.com",
                 ".honda.com", ".nissan-global.com", ".hyundai.com",
                 ".kia.com", ".volkswagen.com", ".vw.com", ".stellantis.com",
                 ".subaru.com", ".mazda.com", ".mitsubishi-motors.com")
    tecnicas = ("media.toyota", "toyota-tech.eu", "workshop-manuals.com",
                "manualslib.com", "carfolio.com", "automobile-catalog.com",
                "amsoil.com", "zf.com", "aisin.com", "jatco.co.jp")
    if any(host.endswith(d) for d in oficiales) or host in ("zf.com", "aisin.com"):
        return "Fabricante / proveedor"
    if any(d in host for d in tecnicas):
        return "Documentación / base técnica"
    return "Fuente secundaria — verificar"


def buscar_relaciones(marca, modelo, anio=None, max_resultados=15):
    """Busca por marca y modelo; el año refina la búsqueda cuando está disponible.

    Los resultados son propuestas documentales, nunca datos certificados.
    Se conserva la URL y el tipo de fuente para que el usuario pueda contrastarlos.
    """
    marca = (marca or "").strip()
    modelo = (modelo or "").strip()
    anio = str(anio or "").strip()
    if not marca or not modelo:
        raise ValueError("Indica al menos la marca y el modelo del vehículo.")
    base = f'"{marca}" "{modelo}"'
    if anio:
        base += f' "{anio}"'
    consultas = (
        f"{base} transmission specifications gear ratios",
        f"{base} gearbox transmission code gear ratio final drive",
        f"{base} workshop service manual transmission specifications",
        f"{base} ficha técnica caja cambios relaciones transmisión",
        f"{base} transmission gear ratios engine market",
    )
    resultados = []
    vistos = set()
    for consulta in consultas:
        url = "https://html.duckduckgo.com/html/?" + urlencode({"q": consulta})
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; GearLab/1.0)"})
        with urlopen(req, timeout=12) as respuesta:
            html = respuesta.read().decode("utf-8", errors="replace")
        parser = _ResultadosHTML()
        parser.feed(html)
        for item in parser.items:
            if not item["url"] or item["url"] in vistos:
                continue
            vistos.add(item["url"])
            texto_base = (item["title"] + " " + item["snippet"]).strip()
            valores = extraer_relaciones(texto_base)
            pagina = _leer_pagina_publica(item["url"]) if len(resultados) < 8 else ""
            valores_pagina = extraer_relaciones(pagina)
            for clave in ("marchas", "reversa", "diferencial"):
                if valores_pagina[clave]:
                    if clave == "marchas":
                        valores[clave].update(valores_pagina[clave])
                    else:
                        valores[clave] = valores_pagina[clave]
            fragmento = item["snippet"].strip()
            if pagina and (valores_pagina["marchas"] or valores_pagina["reversa"] is not None
                           or valores_pagina["diferencial"] is not None):
                fragmento = pagina[:1800]
            resultados.append({
                "titulo": item["title"].strip(),
                "url": item["url"],
                "fragmento": fragmento,
                "tipo_fuente": _calidad_fuente(item["url"]),
                "requiere_verificacion": True,
                **valores,
            })
            if len(resultados) >= max_resultados:
                return resultados
        time.sleep(0.25)
    return resultados
