"""Saca el tamaño de un producto desde su nombre y calcula el precio por unidad de medida.

Ejemplos: "Aceite Chef 1 L" -> (1.0, "L"); "Aceite 900 cc" -> (0.9, "L");
"Pan de molde 620 g" -> (0.62, "kg"); "Huevos 30 un" -> (30, "un"); "Bebida 6 x 1,5 L" -> (9.0, "L").
"""
import re

# unidad escrita -> (unidad base, factor para llevarla a la base)
UNIDADES = {
    "kg": ("kg", 1.0), "kilo": ("kg", 1.0), "kilos": ("kg", 1.0),
    "g": ("kg", 0.001), "gr": ("kg", 0.001), "grs": ("kg", 0.001), "gramos": ("kg", 0.001),
    "l": ("L", 1.0), "lt": ("L", 1.0), "lts": ("L", 1.0), "litro": ("L", 1.0), "litros": ("L", 1.0),
    "ml": ("L", 0.001), "cc": ("L", 0.001),
    "un": ("un", 1.0), "u": ("un", 1.0), "und": ("un", 1.0), "unid": ("un", 1.0),
    "unidad": ("un", 1.0), "unidades": ("un", 1.0), "rollos": ("un", 1.0), "hojas": ("un", 1.0),
}
_U = "|".join(sorted(UNIDADES, key=len, reverse=True))
_NUM = r"(\d+(?:[.,]\d+)?)"
_RE_PACK = re.compile(rf"(\d+)\s*x\s*{_NUM}\s*({_U})\b", re.I)
_RE_MEDIDA = re.compile(rf"{_NUM}\s*({_U})\b", re.I)


def _num(texto: str) -> float:
    return float(texto.replace(",", "."))


def tamano_desde_nombre(nombre: str):
    """Devuelve (cantidad, unidad_base) o (None, None) si el nombre no trae tamaño."""
    m = _RE_PACK.search(nombre)
    if m:
        base, factor = UNIDADES[m.group(3).lower()]
        return round(int(m.group(1)) * _num(m.group(2)) * factor, 4), base
    m = _RE_MEDIDA.search(nombre)
    if m:
        base, factor = UNIDADES[m.group(2).lower()]
        return round(_num(m.group(1)) * factor, 4), base
    return None, None


def normalizar_unidad(cantidad, unidad):
    """Para tiendas que ya traen el tamaño separado (ej. aCuenta: 0.9, "LT")."""
    if cantidad in (None, 0) or not unidad:
        return None, None
    u = unidad.strip().lower()
    if u not in UNIDADES:
        return None, None
    base, factor = UNIDADES[u]
    return round(float(cantidad) * factor, 4), base


def precio_por_unidad(precio, cantidad):
    if not precio or not cantidad:
        return None
    return round(precio / cantidad)
