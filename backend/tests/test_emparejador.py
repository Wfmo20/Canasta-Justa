"""Pruebas del emparejador con candidatos escritos a mano (casos reales del catálogo del 20-12-2026)."""
from canasta.emparejador import elegir, emparejar_linea, interpretar_linea, palabras
from canasta.medidas import precio_por_unidad, tamano_desde_nombre


def cand(nombre, precio, marca=""):
    cantidad, unidad = tamano_desde_nombre(nombre)
    return {"nombre": nombre, "marca": marca, "precio": precio, "cantidad": cantidad, "unidad": unidad,
            "precio_por_unidad": precio_por_unidad(precio, cantidad)}


def test_palabras_singular_sin_tildes_y_sinonimos():
    assert palabras("Filetes de Anchoas") == ["filete", "anchoa"]
    assert palabras("Pimentón Verde") == ["pimiento", "verde"]
    assert palabras("Pan Hot Dog 8 un.") == ["pan", "hotdog"]


def test_no_elige_un_producto_que_solo_menciona_lo_pedido():
    linea = interpretar_linea("romero")
    r = elegir(linea, [cand("Pan Tostado Valentina Romero 150 g", 1690), cand("Romero Deshidratado 10 g", 460)])
    assert r["elegido"]["nombre"].startswith("Romero")


def test_promocionado_que_no_corresponde_se_descarta():
    linea = interpretar_linea("bebida 1.5 L")
    r = elegir(linea, [cand("Pack Cerveza Royal Guard Lager 6 x 355 ml", 14990),
                       cand("Bebida Pepsi Desechable 1.5 L", 1990)], 1.5, "L")
    assert r["elegido"]["nombre"] == "Bebida Pepsi Desechable 1.5 L"
    assert r["confianza"] == "alta"


def test_prefiere_tamano_similar_y_luego_el_mas_barato_por_litro():
    linea = interpretar_linea("aceite maravilla 1 L")
    r = elegir(linea, [cand("Aceite Maravilla Chef 1 L", 3090), cand("Aceite Maravilla Natura 3 L", 6000),
                       cand("Aceite Maravilla Coliseo 900 cc", 2390)], 1.0, "L")
    assert r["elegido"]["nombre"] == "Aceite Maravilla Coliseo 900 cc"   # $2.656/L, y 3 L queda fuera por tamaño


def test_dos_palabras_exige_ambas_y_no_inventa():
    linea = interpretar_linea("pan ciabatta")
    r = elegir(linea, [cand("Pan De Molde Blanco XL 750 g", 2150)])
    assert r["elegido"] is None and r["confianza"] == "no encontrado"


def test_marca_fija():
    linea = interpretar_linea("!queso chanco colun")
    r = elegir(linea, [cand("Queso Chanco Quillayes 250 g", 2790, "Quillayes"),
                       cand("Queso Chanco Colun 250 g", 3100, "Colun")])
    assert r["elegido"]["marca"] == "Colun"


def test_costo_comparable_lleva_al_mismo_tamano():
    r = emparejar_linea("huevos extra 30 unidades", {"jumbo": [cand("Huevos Extra Grandes 20 un.", 6990)]})
    assert r["tiendas"]["jumbo"]["costo_comparable"] == round(6990 / 20 * 30)


def test_tamano_muy_distinto_no_se_elige():
    """'arroz 1 kg' no puede terminar en un postre de arroz con leche de 130 g."""
    from canasta.emparejador import elegir, interpretar_linea
    linea = interpretar_linea("arroz 1 kg")
    postre = {"nombre": "Postre Arroz con Leche 130 g", "marca": "Soprole", "precio": 810, "cantidad": 0.13,
              "unidad": "kg", "precio_por_unidad": 6231}
    r = elegir(linea, [postre], 1, "kg")
    assert r["elegido"] is None and "tamaño cercano" in r["motivo"]
    bolsa = {**postre, "nombre": "Arroz Grado 1 1 kg", "cantidad": 1, "precio": 1290, "precio_por_unidad": 1290}
    assert elegir(linea, [postre, bolsa], 1, "kg")["elegido"]["nombre"] == "Arroz Grado 1 1 kg"
