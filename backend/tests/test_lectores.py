"""Pruebas con páginas guardadas el 20-12-2026: no se llama a las tiendas."""
from pathlib import Path

import pytest

from canasta.lectores import leer_acuenta, leer_cencosud, leer_tottus
from canasta.medidas import tamano_desde_nombre

FIX = Path(__file__).parent / "fixtures"


def html(nombre):
    return (FIX / nombre).read_text(encoding="utf-8")


def buscar(productos, texto):
    return next(p for p in productos if texto.lower() in p["nombre"].lower())


def test_tottus():
    ps = leer_tottus(html("tottus_aceite.html"))
    chef = buscar(ps, "Maravilla Chef 1 L")
    assert chef["precio"] == 2990 and chef["precio_normal"] == 3490
    assert (chef["cantidad"], chef["unidad"]) == (1.0, "L")


def test_jumbo():
    ps = leer_cencosud(html("jumbo_aceite.html"), "jumbo")
    assert buscar(ps, "Maravilla Chef 1 L")["precio"] == 3090


def test_santaisabel():
    ps = leer_cencosud(html("santaisabel_aceite.html"), "santaisabel")
    coliseo = buscar(ps, "Coliseo 900 cc")
    assert coliseo["precio"] == 2390 and coliseo["unidad"] == "L"
    assert coliseo["precio_por_unidad"] == round(2390 / 0.9)


def test_acuenta_sin_duplicados():
    ps = leer_acuenta(html("acuenta_aceite.html"))
    assert buscar(ps, "1 L Natura")["precio"] == 2990
    skus = [p["sku"] for p in ps]
    assert len(skus) == len(set(skus))


@pytest.mark.parametrize("nombre,esperado", [
    ("Aceite Chef 1 L", (1.0, "L")),
    ("Aceite Coliseo 900 cc", (0.9, "L")),
    ("Pan de molde 620 g", (0.62, "kg")),
    ("Bebida 6 x 1,5 L", (9.0, "L")),
    ("Huevos extra 30 unidades", (30.0, "un")),
    ("Pan ciabatta", (None, None)),
])
def test_tamano(nombre, esperado):
    assert tamano_desde_nombre(nombre) == esperado
