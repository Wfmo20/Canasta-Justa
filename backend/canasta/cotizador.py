"""Cotizador: toma una lista de compras y la compara en las tiendas usando el catálogo guardado.

Si una línea de la lista está en el catálogo, se usan los resultados de su búsqueda.
Si no está (el usuario escribió algo nuevo), se busca entre todos los productos del
catálogo de esa tienda. Nunca se inventan precios: lo que no se encuentra queda así.
"""
import json
import os
import re
from functools import lru_cache
from pathlib import Path

from .emparejador import emparejar_linea

RAIZ = Path(os.environ.get("CANASTA_RAIZ", Path(__file__).resolve().parents[2]))
NOMBRES = {"jumbo": "Jumbo", "santaisabel": "Santa Isabel", "tottus": "Tottus", "acuenta": "aCuenta"}


@lru_cache
def cargar_catalogo() -> dict:
    archivos = sorted((RAIZ / "data" / "catalogo").glob("catalogo_*.json"))
    if not archivos:
        raise FileNotFoundError("No hay catálogo en data/catalogo/. Corre scripts/armar_catalogo.py")
    catalogo = json.loads(archivos[-1].read_text(encoding="utf-8"))
    catalogo["archivo"] = archivos[-1].name
    # Índice por línea y "pozo" de todos los productos por tienda (sin repetir)
    catalogo["por_linea"] = {_clave(p["producto"]): p["resultados"] for p in catalogo["productos"]}
    pozo = {t: {} for t in catalogo["tiendas"]}
    for p in catalogo["productos"]:
        for t, resultados in p["resultados"].items():
            for r in resultados:
                pozo[t].setdefault(r.get("url") or r["nombre"], r)
    catalogo["pozo"] = {t: list(v.values()) for t, v in pozo.items()}
    return catalogo


@lru_cache
def cargar_despacho() -> dict:
    return json.loads((RAIZ / "config" / "despacho.json").read_text(encoding="utf-8"))


def _clave(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.strip().lower())


def leer_lista(texto: str) -> list[dict]:
    """Una línea por producto. Cantidad opcional al inicio: '6 leche entera 1 L' o '2 x ketchup'."""
    lineas = []
    for cruda in texto.splitlines():
        cruda = cruda.strip().lstrip("-•*").strip()
        if not cruda:
            continue
        m = re.match(r"^(\d{1,2})\s*(?:x\s+|\s+)(?![.,]?\d*\s*(?:l|lt|kg|g|ml|cc)\b)(.+)$", cruda, re.I)
        cantidad, producto = (int(m.group(1)), m.group(2).strip()) if m else (1, cruda)
        lineas.append({"producto": producto, "cantidad": max(cantidad, 1)})
    return lineas


def _costo_entrega(tienda: str, subtotal: int, jumbo_prime: bool = False) -> dict:
    conf = cargar_despacho()
    d = conf["tiendas"].get(tienda, {}).get("despacho", {})
    if tienda == "jumbo" and (jumbo_prime or conf.get("jumbo_prime")):
        return {"costo": 0, "estimado": False, "nota": "Jumbo Prime: despacho gratis"}
    gratis = d.get("gratis_desde")
    if gratis and subtotal >= gratis:
        return {"costo": 0, "estimado": True, "nota": f"gratis desde ${gratis:,}".replace(",", ".")}
    nota = "despacho estimado, por confirmar en la tienda"
    if d.get("compra_minima") and subtotal < d["compra_minima"]:
        nota = "no alcanza la compra mínima para despacho"
    return {"costo": d.get("costo_estimado") or 0, "estimado": True, "nota": nota}


def _resumen_producto(eleccion: dict) -> dict | None:
    c = eleccion["elegido"]
    if not c:
        return None
    return {
        "nombre": c["nombre"], "marca": c.get("marca"), "precio": c["precio"],
        "precio_normal": c.get("precio_normal"), "precio_por_unidad": c.get("precio_por_unidad"),
        "cantidad": c.get("cantidad"), "unidad": c.get("unidad"), "costo_comparable": eleccion["costo_comparable"],
        "confianza": eleccion["confianza"], "motivo": eleccion["motivo"], "url": c.get("url"),
        "alternativas": [{"nombre": a["nombre"], "precio": a["precio"], "url": a.get("url")}
                         for a in eleccion["alternativas"]],
    }


def tiendas_validas(pedidas: list[str] | None = None) -> list[str]:
    todas = list(cargar_catalogo()["tiendas"])
    elegidas = [t for t in todas if not pedidas or t in pedidas]
    return elegidas or todas


def cotizar_linea(item: dict, tiendas: list[str] | None = None) -> dict:
    """Empareja una línea de la lista en las tiendas elegidas (todas si no se indica)."""
    catalogo = cargar_catalogo()
    tiendas = tiendas_validas(tiendas)
    en_catalogo = _clave(item["producto"]) in catalogo["por_linea"]
    candidatos = catalogo["por_linea"][_clave(item["producto"])] if en_catalogo else catalogo["pozo"]
    r = emparejar_linea(item["producto"], {t: candidatos[t] for t in tiendas})
    return {
        "producto": item["producto"], "cantidad": item["cantidad"], "en_catalogo": en_catalogo,
        "tiendas": {t: _resumen_producto(r["tiendas"][t]) for t in tiendas},
    }


def resumir(lineas: list[dict], tiendas: list[str] | None = None, jumbo_prime: bool = False) -> dict:
    """Totales por tienda (comparables y con despacho) y la recomendación."""
    tiendas = tiendas_validas(tiendas)
    comunes = [ln for ln in lineas if all(ln["tiendas"][t] for t in tiendas)]
    resumen = []
    for t in tiendas:
        encontrados = [ln for ln in lineas if ln["tiendas"][t]]
        subtotal = sum(ln["tiendas"][t]["precio"] * ln["cantidad"] for ln in encontrados)
        comparable = sum(ln["tiendas"][t]["costo_comparable"] * ln["cantidad"] for ln in comunes)
        entrega = _costo_entrega(t, subtotal, jumbo_prime)
        resumen.append({
            "tienda": t, "nombre": NOMBRES.get(t, t),
            "encontrados": len(encontrados), "no_encontrados": len(lineas) - len(encontrados),
            "subtotal": subtotal, "total_comparable": comparable,
            "despacho": entrega, "total_comparable_con_despacho": comparable + entrega["costo"],
        })
    resumen.sort(key=lambda x: x["total_comparable_con_despacho"])

    recomendacion = None
    if comunes and len(resumen) > 1:
        mejor, segunda = resumen[0], resumen[1]
        recomendacion = {
            "tienda": mejor["tienda"], "nombre": mejor["nombre"],
            "ahorro_vs_siguiente": segunda["total_comparable_con_despacho"] - mejor["total_comparable_con_despacho"],
            "ahorro_vs_mas_cara": resumen[-1]["total_comparable_con_despacho"] - mejor["total_comparable_con_despacho"],
            "base": f"{len(comunes)} de {len(lineas)} productos encontrados en las {len(tiendas)} tiendas",
        }
    return {"resumen": resumen, "recomendacion": recomendacion}


def info_catalogo() -> dict:
    c = cargar_catalogo()
    return {"archivo": c["archivo"], "leido_en": c["leido_en"], "aviso": c["aviso"],
            "tiendas_excluidas": c.get("tiendas_excluidas", {})}


def cotizar(texto_lista: str, tiendas: list[str] | None = None, jumbo_prime: bool = False) -> dict:
    lineas = [cotizar_linea(item, tiendas) for item in leer_lista(texto_lista)]
    info = info_catalogo()
    return {
        "catalogo": {k: info[k] for k in ("archivo", "leido_en", "aviso")},
        "tiendas_excluidas": info["tiendas_excluidas"],
        "lineas": lineas,
        **resumir(lineas, tiendas, jumbo_prime),
    }
