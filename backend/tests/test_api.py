"""Pruebas de la API con el catálogo guardado (no llama a las tiendas)."""
from fastapi.testclient import TestClient

from canasta.api import app
from canasta.cotizador import leer_lista

cliente = TestClient(app)


def test_health():
    r = cliente.get("/api/health")
    assert r.status_code == 200
    datos = r.json()
    assert datos["status"] == "ok"
    assert datos["catalogo"]["productos"] > 0


def test_leer_lista_con_cantidades():
    assert leer_lista("6 leche entera 1 L\n- 2 x ketchup\naceite maravilla 1 L\n\n") == [
        {"producto": "leche entera 1 L", "cantidad": 6},
        {"producto": "ketchup", "cantidad": 2},
        {"producto": "aceite maravilla 1 L", "cantidad": 1},
    ]


def test_cotizar_lista_del_catalogo():
    r = cliente.post("/api/cotizar", json={"lista": "aceite maravilla 1 L\n6 leche entera 1 L"})
    assert r.status_code == 200
    d = r.json()
    assert len(d["lineas"]) == 2 and d["lineas"][0]["en_catalogo"]
    assert d["recomendacion"]["tienda"] in {"jumbo", "santaisabel", "tottus", "acuenta"}
    # el resumen viene ordenado del más barato al más caro
    totales = [t["total_comparable_con_despacho"] for t in d["resumen"]]
    assert totales == sorted(totales)


def test_producto_fuera_del_catalogo_no_inventa():
    r = cliente.post("/api/cotizar", json={"lista": "caviar beluga"})
    linea = r.json()["lineas"][0]
    assert not linea["en_catalogo"]
    assert all(v is None for v in linea["tiendas"].values())


def test_lista_vacia():
    assert cliente.post("/api/cotizar", json={"lista": "   \n  "}).status_code == 422


def test_cotizar_en_streaming():
    import json
    with cliente.stream("POST", "/api/cotizar/stream", json={"lista": "aceite maravilla 1 L\nketchup"}) as r:
        assert r.status_code == 200
        eventos = [json.loads(x) for x in r.iter_lines() if x]
    tipos = [e["tipo"] for e in eventos]
    assert tipos == ["inicio", "linea", "linea", "resumen", "fin"]
    assert eventos[0]["total"] == 2
    assert eventos[3]["recomendacion"]["tienda"]


def test_ajustes_tiendas_y_jumbo_prime():
    r = cliente.post("/api/cotizar", json={"lista": "aceite maravilla 1 L", "tiendas": ["jumbo", "tottus"],
                                           "jumbo_prime": True}).json()
    assert set(r["lineas"][0]["tiendas"]) == {"jumbo", "tottus"}
    jumbo = next(t for t in r["resumen"] if t["tienda"] == "jumbo")
    assert jumbo["despacho"]["costo"] == 0
