"""Corrige en un catálogo ya guardado el tamaño de aCuenta usando el nombre del producto
(misma regla que el lector desde el 20-12-2026). Uso: uv run python scripts/corregir_tamanos_acuenta.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.medidas import precio_por_unidad, tamano_desde_nombre  # noqa: E402

for archivo in sorted((Path(__file__).resolve().parents[2] / "data" / "catalogo").glob("catalogo_*.json")):
    c = json.loads(archivo.read_text(encoding="utf-8"))
    cambios = 0
    for p in c["productos"]:
        for r in p["resultados"].get("acuenta", []):
            cantidad, unidad = tamano_desde_nombre(r["nombre"])
            if cantidad is not None and (cantidad, unidad) != (r["cantidad"], r["unidad"]):
                r["cantidad"], r["unidad"] = cantidad, unidad
                r["precio_por_unidad"] = precio_por_unidad(r["precio"], cantidad)
                cambios += 1
    archivo.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{archivo.name}: {cambios} productos de aCuenta corregidos")
