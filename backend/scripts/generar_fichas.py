"""Genera fichas de la base de conocimiento (RAG) con la cotización de la lista de prueba sobre el catálogo vigente.

Crea rag/documentos/catalogo-tienda-<tienda>.md (4) y rag/documentos/catalogo-categoria-<categoria>.md (9),
con el formato del prompt 03_contenido (parte B): front matter con título, tienda, fuente y fecha de lectura.
Usa el mismo cotizador que la app, así las cifras de las fichas coinciden con las de la pantalla Resultado.
Uso: uv run python scripts/generar_fichas.py
"""
import csv
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.cotizador import cotizar  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]
NOMBRES = {"jumbo": "Jumbo", "santaisabel": "Santa Isabel", "tottus": "Tottus", "acuenta": "aCuenta"}
SITIOS = {"jumbo": "https://www.jumbo.cl", "santaisabel": "https://www.santaisabel.cl",
          "tottus": "https://www.tottus.cl", "acuenta": "https://www.acuenta.cl"}
# Las líneas "por confirmar" y "hogar" de la lista de prueba van a su categoría natural
CATEGORIA_FIJA = {"leche entera 1 L": "lacteos y huevos", "detergente": "hogar y limpieza",
                  "papel higienico": "hogar y limpieza", "toalla de papel": "hogar y limpieza"}
TITULOS = {"bebidas": "bebidas", "despensa": "despensa", "fiambres y carnes": "fiambres y carnes",
           "lacteos y huevos": "lácteos y huevos", "panaderia": "panadería", "verduras": "verduras",
           "hogar y limpieza": "hogar y limpieza", "cuidado personal": "cuidado personal",
           "mascotas": "mascotas"}


def clp(n: float) -> str:
    return "$" + f"{round(n):,}".replace(",", ".")


def tam(e: dict) -> str:
    c, u = e.get("cantidad"), e.get("unidad")
    if not c:
        return "tamaño no informado"
    if u in ("kg", "L") and c < 1:
        return f"{round(c * 1000)} {'g' if u == 'kg' else 'ml'}"
    return f"{c:g} {u}"


def slug(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip("-")


def encabezado(titulo: str, tienda: str, fuente: str, fecha: str) -> str:
    return f"---\ntitulo: {titulo}\ntienda: {tienda}\nfuente: {fuente}\nleido_en: {fecha}\n---\n# {titulo}\n\n"


def main():
    with open(RAIZ / "data" / "lista_prueba.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    categoria = {r["producto"]: CATEGORIA_FIJA.get(r["producto"], r["categoria"]) for r in filas}
    texto_lista = "\n".join((f"{r['cantidad']} " if r["cantidad"] != "1" else "") + r["producto"] for r in filas)
    r = cotizar(texto_lista, None, False)
    fecha = r["catalogo"]["leido_en"][:10]
    fuente_cat = f"{r['catalogo']['archivo'].removesuffix('.json')} (data/catalogo/{r['catalogo']['archivo']})"
    salida = RAIZ / "rag" / "documentos"

    por_categoria, gana = defaultdict(list), defaultdict(list)
    for linea in r["lineas"]:
        por_categoria[categoria.get(linea["producto"], "despensa")].append(linea)
        con_precio = {t: d for t, d in linea["tiendas"].items() if d}
        if len(con_precio) == len(NOMBRES):
            gana[min(con_precio, key=lambda t: con_precio[t]["costo_comparable"])].append(linea["producto"])

    # Productos agregados al catálogo (data/catalogo_ampliado.csv): van a las fichas por categoría, pero no a los
    # totales por tienda, que siguen siendo los de la lista de prueba
    ampliado = RAIZ / "data" / "catalogo_ampliado.csv"
    if ampliado.exists():
        with open(ampliado, encoding="utf-8") as f:
            extra = list(csv.DictReader(f))
        cat_extra = {e["producto"]: "hogar y limpieza" if e["categoria"] == "hogar" else e["categoria"] for e in extra}
        for linea in cotizar("\n".join(cat_extra), None, False)["lineas"]:
            por_categoria[cat_extra.get(linea["producto"], "despensa")].append(linea)

    for cat, items in por_categoria.items():
        texto = encabezado(f"Precios de {TITULOS[cat]} por tienda", "todas", fuente_cat, fecha)
        texto += (f"Precios leídos el {fecha} en las páginas públicas de búsqueda de cada tienda. Para cada producto "
                  "se muestra el elegido por la app en cada tienda: el más barato por kilo, litro o unidad entre los "
                  "que corresponden a lo pedido.\n")
        for linea in items:
            cant = f" (cantidad {linea['cantidad']})" if linea["cantidad"] != 1 else ""
            texto += f"\n## {linea['producto']}{cant}\n"
            costos = {}
            for t in NOMBRES:
                e = linea["tiendas"].get(t)
                if not e:
                    texto += f"- {NOMBRES[t]}: no encontrado.\n"
                    continue
                costos[t] = e["costo_comparable"]
                pu = f", {clp(e['precio_por_unidad'])} por {e['unidad']}" if e.get("precio_por_unidad") else ""
                texto += f"- {NOMBRES[t]}: {e['nombre']} ({tam(e)}) a {clp(e['precio'])}{pu}. {e['url']}\n"
            if len(costos) > 1:
                texto += f"- Más barato por unidad de medida: {NOMBRES[min(costos, key=costos.get)]}.\n"
        (salida / f"catalogo-categoria-{slug(cat)}.md").write_text(texto, encoding="utf-8")

    resumen = {x["tienda"]: x for x in r["resumen"]}
    orden = [x["tienda"] for x in r["resumen"]]
    comunes = sum(len(v) for v in gana.values())
    ranking = ", ".join(f"{NOMBRES[t]} {clp(resumen[t]['total_comparable'])}" for t in orden)
    for t in NOMBRES:
        x = resumen[t]
        no_enc = [ln["producto"] for ln in r["lineas"] if not ln["tiendas"].get(t)]
        texto = encabezado(f"{NOMBRES[t]}: resumen de precios", t, SITIOS[t], fecha)
        texto += (f"## Cobertura\n{NOMBRES[t]} tuvo {x['encontrados']} de los {len(r['lineas'])} productos de la "
                  f"lista de prueba en el catálogo del {fecha}.")
        texto += f" No se encontró: {', '.join(no_enc)}.\n" if no_enc else "\n"
        texto += (f"\n## Total comparable\nEn los {comunes} productos que tienen las 4 tiendas, {NOMBRES[t]} suma "
                  f"{clp(x['total_comparable'])} (puesto {orden.index(t) + 1} de 4; 1 es la más barata), antes de "
                  f"despacho. Ranking: {ranking}.\n")
        texto += (f"\n## Productos donde es la más barata\n{NOMBRES[t]} es la más barata por unidad de medida en "
                  f"{len(gana[t])} productos: {', '.join(gana[t]) if gana[t] else 'ninguno'}.\n")
        texto += (f"\n## Despacho\nLa app usa un despacho estimado de {clp(x['despacho']['costo'])} para {NOMBRES[t]}; "
                  "el costo real depende de la dirección y del monto. Ver la ficha de despacho y retiro.\n")
        (salida / f"catalogo-tienda-{t}.md").write_text(texto, encoding="utf-8")
    print(f"{len(por_categoria)} fichas por categoría y {len(NOMBRES)} por tienda. Ranking: {ranking}")


if __name__ == "__main__":
    main()
