"""Emparejador (SPEC §4): para cada línea de la lista, elige en cada tienda el producto
correcto entre los candidatos que devolvió la búsqueda.

Reglas, en orden:
1. Parecido: el candidato debe contener la palabra principal de la línea (la primera:
   "pan", "queso", "leche"...) y al menos la mitad de sus palabras. Se usan sinónimos
   ("pimiento" = "pimentón", "jugo" = "néctar").
2. Marca: si la línea empieza con "!" (marca fija) o nombra una marca, se respeta.
3. Tamaño: si la línea dice el tamaño ("1 L", "620 g"), se prefieren candidatos con
   ±25 % de ese tamaño. Si no lo dice, se usa el tamaño más común entre las tiendas,
   para comparar productos parecidos y no un sachet contra un bidón.
4. Entre los que quedan, el más barato por unidad de medida (por L, por kg o por unidad).
Si nada cumple, la celda queda "no encontrado": nunca se inventa un precio.
"""
import re
import statistics
import unicodedata

from .medidas import tamano_desde_nombre

PALABRAS_VACIAS = {
    "de", "del", "la", "el", "los", "las", "en", "con", "sin", "para", "y", "x", "a", "al", "o",
    "un", "una", "unidad", "unidades", "g", "gr", "grs", "kg", "ml", "l", "lt", "lts", "cc",
    "pack", "envase", "bolsa", "botella", "frasco", "sobre", "display", "granel", "formato",
}
SINONIMOS = {
    "pimenton": "pimiento", "nectar": "jugo", "gaseosa": "bebida",
    "completo": "hotdog", "hot": "hotdog", "dog": "hotdog",
}
TOLERANCIA_TAMANO = 0.25


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def _raiz(palabra: str) -> str:
    """Singular aproximado: huevos -> huevo, galletas -> galleta, filetes -> filete."""
    if len(palabra) > 4 and palabra.endswith("es") and palabra[-3] in "lnr":  # panes -> pan, jamones -> jamon
        palabra = palabra[:-2]
    elif len(palabra) > 3 and palabra.endswith("s"):
        palabra = palabra[:-1]
    return SINONIMOS.get(palabra, palabra)


def palabras(texto: str) -> list[str]:
    texto = _sin_tildes(texto.lower())
    texto = re.sub(r"\d+([.,]\d+)?", " ", texto)          # los números van por el tamaño
    tokens = re.findall(r"[a-zñ]+", texto)
    vistas, salida = set(), []
    for t in tokens:
        if t in PALABRAS_VACIAS or len(t) < 2:
            continue
        r = _raiz(t)
        if r not in vistas:
            vistas.add(r)
            salida.append(r)
    return salida


def interpretar_linea(linea: str) -> dict:
    """'!queso chanco colun' -> marca fija; 'aceite maravilla 1 L' -> tamaño 1 L."""
    marca_fija = linea.strip().startswith("!")
    texto = linea.strip().lstrip("!").strip()
    cantidad, unidad = tamano_desde_nombre(texto)
    return {"texto": texto, "palabras": palabras(texto), "marca_fija": marca_fija,
            "tamano": cantidad, "unidad": unidad}


def parecido(linea: dict, candidato: dict) -> float:
    """Proporción de palabras de la línea presentes en el candidato (0 a 1).
    Devuelve 0 si falta la palabra principal."""
    pal = linea["palabras"]
    if not pal:
        return 0.0
    cand = set(palabras(f'{candidato["nombre"]} {candidato.get("marca") or ""}'))
    # "hot dog" en la línea y "hotdog" en el candidato quedan iguales por los sinónimos
    if pal[0] not in cand:
        return 0.0
    if linea["marca_fija"] and not all(p in cand for p in pal):
        return 0.0
    return sum(p in cand for p in pal) / len(pal)


RANGO_TAMANO = (0.5, 2.0)  # proporción aceptable entre el envase y el tamaño pedido


def _tamano_cerca(candidato, tamano, unidad):
    if not tamano or candidato.get("unidad") != unidad or not candidato.get("cantidad"):
        return False
    return abs(candidato["cantidad"] - tamano) / tamano <= TOLERANCIA_TAMANO


def _orden_precio(c):
    # Más barato por unidad de medida; si no hay tamaño, por precio del envase
    return (c["precio_por_unidad"] is None, c["precio_por_unidad"] or c["precio"], c["precio"])


def _empieza_con_lo_pedido(linea, candidato):
    """'Romero Deshidratado' sí es romero; 'Pan Tostado Romero' no: es pan."""
    nombre = palabras(candidato["nombre"])
    return bool(nombre) and nombre[0] in linea["palabras"]


def _aptos(linea, candidatos):
    # Con 1 o 2 palabras se exigen todas; con 3 o más, al menos la mitad
    minimo = 1.0 if len(linea["palabras"]) <= 2 else 0.5
    puntuados = [(parecido(linea, c), c) for c in candidatos]
    puntuados = [(p, c) for p, c in puntuados if p >= minimo]
    if not puntuados:
        return [], 0.0
    # Se prefieren los que "son" el producto y no solo lo mencionan
    directos = [(p, c) for p, c in puntuados if _empieza_con_lo_pedido(linea, c)]
    puntuados = directos or puntuados
    mejor = max(p for p, _ in puntuados)
    return [c for p, c in puntuados if p == mejor], mejor


def tamano_referencia(linea, candidatos_por_tienda):
    """Si la línea no dice tamaño, el más común (mediana) entre los candidatos aptos de todas las tiendas."""
    if linea["tamano"]:
        return linea["tamano"], linea["unidad"]
    aptos = [c for cs in candidatos_por_tienda.values() for c in _aptos(linea, cs)[0] if c.get("cantidad")]
    if not aptos:
        return None, None
    unidad = statistics.mode(c["unidad"] for c in aptos)
    return statistics.median(c["cantidad"] for c in aptos if c["unidad"] == unidad), unidad


def elegir(linea: dict, candidatos: list[dict], tamano=None, unidad=None) -> dict:
    """Elige un candidato de una tienda. Devuelve el elegido (o None) con el motivo y alternativas."""
    aptos, puntaje = _aptos(linea, candidatos)
    if aptos and linea.get("tamano"):
        # Si la persona escribió el tamaño, se descartan envases de otra unidad o de menos de la mitad / más del
        # doble: "arroz 1 kg" no puede terminar en un postre de arroz con leche de 130 g.
        # Los envases sin tamaño conocido solo se usan si no hay ninguno de tamaño compatible.
        compatibles = [c for c in aptos if c.get("cantidad") and c.get("unidad") == unidad
                       and RANGO_TAMANO[0] <= c["cantidad"] / tamano <= RANGO_TAMANO[1]]
        aptos = compatibles or [c for c in aptos if not c.get("cantidad")]
        if not aptos:
            return {"elegido": None, "confianza": "no encontrado", "alternativas": [],
                    "motivo": f"hay productos parecidos, pero ninguno de un tamaño cercano a {tamano:g} {unidad}"}
    if not aptos:
        return {"elegido": None, "confianza": "no encontrado", "motivo": "ningún resultado se parece a lo pedido",
                "alternativas": []}
    cerca = [c for c in aptos if _tamano_cerca(c, tamano, unidad)]
    grupo = cerca or aptos
    grupo = sorted(grupo, key=_orden_precio)
    if puntaje == 1 and (cerca or not tamano):
        confianza = "alta"
    elif puntaje == 1 or cerca:
        confianza = "media"
    else:
        confianza = "baja"
    elegido = grupo[0]
    # Costo comparable: el precio llevado al tamaño de referencia (20 huevos vs 30 huevos no es parejo)
    if tamano and elegido.get("unidad") == unidad and elegido.get("precio_por_unidad"):
        comparable = round(elegido["precio"] / elegido["cantidad"] * tamano)
    else:
        comparable = elegido["precio"]
    motivo = f"coinciden {round(puntaje * 100)} % de las palabras"
    if tamano:
        motivo += f"; tamaño {'similar' if cerca else 'distinto'} a {tamano:g} {unidad}"
    return {"elegido": elegido, "costo_comparable": comparable, "confianza": confianza, "motivo": motivo,
            "alternativas": grupo[1:4]}


def emparejar_linea(linea_texto: str, candidatos_por_tienda: dict[str, list[dict]]) -> dict:
    linea = interpretar_linea(linea_texto)
    tamano, unidad = tamano_referencia(linea, candidatos_por_tienda)
    return {
        "linea": linea_texto,
        "tamano_referencia": {"cantidad": tamano, "unidad": unidad} if tamano else None,
        "tiendas": {t: elegir(linea, cs, tamano, unidad) for t, cs in candidatos_por_tienda.items()},
    }
