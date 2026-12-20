"""Lectores de precios de las páginas públicas de búsqueda de cada tienda.

Reglas (SPEC §3): se respeta robots.txt, máximo 1 petición cada 2 segundos por tienda,
User-Agent honesto, sin proxies ni nada para saltar bloqueos. Si una tienda falla,
se registra el error y se sigue con las demás.
"""
import json
import re
import time
import urllib.parse
import urllib.robotparser

import httpx

from .medidas import normalizar_unidad, precio_por_unidad, tamano_desde_nombre

USER_AGENT = "CanastaJusta/0.1 (proyecto academico, comparador de precios)"


# ---------- Lectura de cada formato de página ----------

def _producto(tienda, nombre, marca, precio, url, precio_normal=None, cantidad=None, unidad=None, sku=None):
    if cantidad is None:
        cantidad, unidad = tamano_desde_nombre(nombre)
    return {
        "tienda": tienda,
        "nombre": nombre.strip(),
        "marca": (marca or "").strip(),
        "precio": int(precio),
        "precio_normal": int(precio_normal) if precio_normal and precio_normal > precio else None,
        "cantidad": cantidad,
        "unidad": unidad,
        "precio_por_unidad": precio_por_unidad(precio, cantidad),
        "url": url,
        "sku": str(sku) if sku is not None else None,
    }


def _a_entero(texto):
    """'2.990' -> 2990"""
    return int(re.sub(r"[^\d]", "", texto)) if texto else None


def leer_tottus(html: str, maximo: int = 10):
    """Tottus (Next.js): los resultados vienen en el bloque __NEXT_DATA__."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return []
    datos = json.loads(m.group(1))
    resultados = datos.get("props", {}).get("pageProps", {}).get("results") or []
    productos = []
    for r in resultados:
        precios = r.get("prices") or []
        # Precio que paga cualquiera (sin tarjeta de la tienda) y no tachado
        vigentes = [p for p in precios if not p.get("crossed") and p.get("type") != "cmrPrice" and p.get("price")]
        tachados = [p for p in precios if p.get("crossed") and p.get("price")]
        if not vigentes:
            continue
        precio = _a_entero(vigentes[0]["price"][0])
        normal = _a_entero(tachados[0]["price"][0]) if tachados else None
        productos.append(_producto("tottus", r.get("displayName", ""), r.get("brand"), precio,
                                   r.get("url"), normal, sku=r.get("skuId")))
        if len(productos) >= maximo:
            break
    return productos


def leer_cencosud(html: str, tienda: str, maximo: int = 10):
    """Jumbo y Santa Isabel: lista de productos en formato estándar schema.org (ld+json)."""
    productos = []
    for bloque in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            datos = json.loads(bloque)
        except json.JSONDecodeError:
            continue
        if datos.get("@type") != "ItemList":
            continue
        for elemento in datos.get("itemListElement", []):
            p = elemento.get("item", elemento)
            oferta = p.get("offers") or {}
            precio = oferta.get("price") or oferta.get("lowPrice")
            if not precio or p.get("name") is None:
                continue
            marca = p.get("brand")
            marca = marca.get("name") if isinstance(marca, dict) else marca
            productos.append(_producto(tienda, p["name"], marca, float(precio),
                                       p.get("url") or elemento.get("url"), sku=p.get("sku")))
            if len(productos) >= maximo:
                return productos
    return productos


def leer_acuenta(html: str, maximo: int = 10):
    """aCuenta (Next.js con React Server Components): los productos vienen dentro de
    los trozos self.__next_f.push([1,"..."]). Se unen y se buscan los objetos de producto."""
    trozos = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', html, re.S)
    texto = "".join(json.loads('"' + t + '"') for t in trozos)
    productos, vistos = [], set()
    for m in re.finditer(r'\{"name":"[^"]+","price":\d+', texto):
        inicio, nivel, fin = m.start(), 0, None
        for j in range(inicio, min(len(texto), inicio + 50000)):
            if texto[j] == "{":
                nivel += 1
            elif texto[j] == "}":
                nivel -= 1
                if nivel == 0:
                    fin = j + 1
                    break
        if fin is None:
            continue
        try:
            o = json.loads(texto[inicio:fin])
        except json.JSONDecodeError:
            continue
        if o.get("sku") in vistos or o.get("isAvailable") is False:
            continue
        vistos.add(o.get("sku"))
        # Si el nombre trae el tamaño ("620 g") manda el nombre: el dato propio de aCuenta a veces dice "1 un"
        cantidad, unidad = tamano_desde_nombre(o["name"])
        if cantidad is None:
            cantidad, unidad = normalizar_unidad(o.get("subQty"), o.get("subUnit"))
        url = f"https://www.acuenta.cl/p/{o['slug']}" if o.get("slug") else None
        productos.append(_producto("acuenta", o["name"], o.get("brand"), o["price"], url,
                                   o.get("previousPrice"), cantidad, unidad, sku=o.get("sku")))
        if len(productos) >= maximo:
            break
    return productos


LECTORES = {
    "tottus": lambda html, n: leer_tottus(html, n),
    "jumbo": lambda html, n: leer_cencosud(html, "jumbo", n),
    "santaisabel": lambda html, n: leer_cencosud(html, "santaisabel", n),
    "acuenta": lambda html, n: leer_acuenta(html, n),
}

URLS_BUSQUEDA = {
    "tottus": "https://www.tottus.cl/tottus-cl/buscar?Ntt={consulta}",
    "jumbo": "https://www.jumbo.cl/busqueda?ft={consulta}",
    "santaisabel": "https://www.santaisabel.cl/busqueda?ft={consulta}",
    "acuenta": "https://www.acuenta.cl/search?name={consulta}",
}


# ---------- Cliente que respeta las reglas ----------

class ClienteTienda:
    """Un cliente por tienda: revisa robots.txt y espera entre peticiones."""

    def __init__(self, tienda: str, segundos_entre_peticiones: float = 2.0):
        self.tienda = tienda
        self.plantilla = URLS_BUSQUEDA[tienda]
        self.pausa = segundos_entre_peticiones
        self._ultima = 0.0
        self.http = httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=30)
        sitio = urllib.parse.urlsplit(self.plantilla)
        self.robots = urllib.robotparser.RobotFileParser()
        r = self._get(f"{sitio.scheme}://{sitio.netloc}/robots.txt")
        self.robots.parse(r.text.splitlines())

    def _get(self, url):
        espera = self.pausa - (time.monotonic() - self._ultima)
        if espera > 0:
            time.sleep(espera)
        self._ultima = time.monotonic()
        return self.http.get(url)

    def buscar(self, consulta: str, maximo: int = 10):
        url = self.plantilla.format(consulta=urllib.parse.quote_plus(consulta))
        if not self.robots.can_fetch(USER_AGENT, url):
            raise PermissionError(f"robots.txt de {self.tienda} no permite {url}")
        r = self._get(url)
        if r.status_code != 200:
            raise RuntimeError(f"{self.tienda} respondió HTTP {r.status_code}")
        if "captcha" in r.text[:5000].lower() or "queue-it" in str(r.url):
            raise RuntimeError(f"{self.tienda} pidió captcha o fila virtual: no se insiste")
        return LECTORES[self.tienda](r.text, maximo)
