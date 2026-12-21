"""Lee la lista de prueba en las tiendas activas y guarda un catálogo con fecha.

Uso (desde la carpeta backend):  uv run python scripts/armar_catalogo.py
Resultado: ../data/catalogo/catalogo_AAAA-MM-DD.json

Para sumar productos al último catálogo sin volver a leer los que ya tiene:
  uv run python scripts/armar_catalogo.py --agregar ../data/catalogo_ampliado.csv

Cada tienda se lee en su propio hilo, con su propia pausa de 2 segundos entre peticiones.
"""
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.lectores import ClienteTienda  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
CONFIG = json.loads((RAIZ / "config" / "tiendas.json").read_text(encoding="utf-8"))
SANTIAGO = ZoneInfo("America/Santiago")


def leer_lista(ruta=RAIZ / "data" / "lista_prueba.csv"):
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def leer_tienda(tienda, consultas, pausa, maximo):
    estado = {"tienda": tienda, "ok": 0, "sin_resultados": 0, "errores": []}
    resultados = {}
    try:
        cliente = ClienteTienda(tienda, pausa)
    except Exception as e:  # no se pudo ni leer robots.txt
        estado["errores"].append(f"no disponible hoy: {e}")
        return estado, resultados
    for i, consulta in enumerate(consultas, 1):
        try:
            productos = cliente.buscar(consulta, maximo)
            resultados[consulta] = productos
            estado["ok" if productos else "sin_resultados"] += 1
            print(f"  [{tienda:11}] {i:2}/{len(consultas)} {consulta:28} -> {len(productos)} productos", flush=True)
        except PermissionError as e:
            estado["errores"].append(str(e))
            print(f"  [{tienda:11}] robots.txt no lo permite: se detiene esta tienda", flush=True)
            break
        except Exception as e:
            estado["errores"].append(f"{consulta}: {e}")
            resultados[consulta] = []
            print(f"  [{tienda:11}] {consulta}: ERROR {e}", flush=True)
            if len(estado["errores"]) >= 3:  # con 3 errores no se insiste: la tienda queda "no disponible hoy"
                estado["errores"].append("tienda marcada como no disponible hoy tras 3 errores")
                break
    return estado, resultados


def main():
    agregar = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--agregar" else None
    anterior, ruta_anterior = None, None
    if agregar:
        ruta_anterior = sorted((RAIZ / "data" / "catalogo").glob("catalogo_*.json"))[-1]
        anterior = json.loads(ruta_anterior.read_text(encoding="utf-8"))
        ya = {p["producto"].lower() for p in anterior["productos"]}
        lista = [f for f in leer_lista(Path(agregar)) if f["producto"].lower() not in ya]
    else:
        lista = leer_lista()
    consultas = [fila["producto"] for fila in lista]
    activas = [t["id"] for t in CONFIG["tiendas"] if t.get("activa")]
    pausa = CONFIG["lectura"]["segundos_entre_peticiones"]
    maximo = CONFIG["lectura"]["resultados_por_busqueda"]
    inicio = datetime.now(SANTIAGO)
    print(f"Leyendo {len(consultas)} productos en {len(activas)} tiendas: {', '.join(activas)}")
    t0 = time.monotonic()

    with ThreadPoolExecutor(max_workers=len(activas)) as pool:
        trabajos = {t: pool.submit(leer_tienda, t, consultas, pausa, maximo) for t in activas}
        por_tienda = {t: f.result() for t, f in trabajos.items()}

    catalogo = {
        "leido_en": inicio.isoformat(timespec="seconds"),
        "fuente": "páginas públicas de búsqueda de cada tienda, respetando robots.txt",
        "aviso": "Precios de referencia a la fecha de lectura; pueden variar por comuna o sucursal.",
        "tiendas": {t: por_tienda[t][0] for t in activas},
        "tiendas_excluidas": {t["id"]: t.get("motivo") for t in CONFIG["tiendas"] if not t.get("activa")},
        "productos": [
            {**fila, "cantidad": int(fila["cantidad"]),
             "resultados": {t: por_tienda[t][1].get(fila["producto"], []) for t in activas}}
            for fila in lista
        ],
    }
    salida = RAIZ / "data" / "catalogo" / f"catalogo_{inicio:%Y-%m-%d}.json"
    if anterior:  # se suman los productos nuevos al catálogo anterior y se deja constancia de ambas lecturas
        for t in activas:
            e, n = anterior["tiendas"][t], catalogo["tiendas"][t]
            anterior["tiendas"][t] = {**e, "ok": e["ok"] + n["ok"],
                                      "sin_resultados": e["sin_resultados"] + n["sin_resultados"],
                                      "errores": e["errores"] + n["errores"]}
        anterior["productos"] += catalogo["productos"]
        anterior["ampliado_en"] = catalogo["leido_en"]
        anterior["aviso"] += f" {len(catalogo['productos'])} productos agregados el {inicio:%d-%m-%Y}."
        catalogo, salida = anterior, ruta_anterior
    salida.write_text(json.dumps(catalogo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nListo en {time.monotonic() - t0:.0f} s. Guardado en {salida}")
    for t in activas:
        e = por_tienda[t][0]
        print(f"  {t:11} con resultados: {e['ok']:2}  sin resultados: {e['sin_resultados']:2}"
              f"  errores: {len(e['errores'])}")


if __name__ == "__main__":
    main()
