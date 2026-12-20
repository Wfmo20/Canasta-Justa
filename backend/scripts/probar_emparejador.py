"""Corre el emparejador sobre el último catálogo y muestra qué eligió en cada tienda.

Uso (desde la carpeta backend):  uv run python scripts/probar_emparejador.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.emparejador import emparejar_linea  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]
archivo = sorted((RAIZ / "data" / "catalogo").glob("catalogo_*.json"))[-1]
catalogo = json.loads(archivo.read_text(encoding="utf-8"))
tiendas = list(catalogo["tiendas"])
print(f"Catálogo: {archivo.name}\n")

conteo = {t: {"alta": 0, "media": 0, "baja": 0, "no encontrado": 0} for t in tiendas}
resultado = []
for p in catalogo["productos"]:
    r = emparejar_linea(p["producto"], p["resultados"])
    r["cantidad"] = p["cantidad"]
    resultado.append(r)
    print(f'■ {p["producto"]}  (x{p["cantidad"]})')
    for t in tiendas:
        e = r["tiendas"][t]
        conteo[t][e["confianza"]] += 1
        if e["elegido"]:
            c = e["elegido"]
            print(f'   {t:11} {e["confianza"]:6} ${c["precio"]:>6,}  {c["nombre"][:55]}'.replace(",", "."))
        else:
            print(f'   {t:11} —       no encontrado')

print("\nConfianza por tienda:")
for t in tiendas:
    print(f"  {t:11} {conteo[t]}")

# Total comparable: solo las líneas encontradas en las 4 tiendas
comunes = [r for r in resultado if all(r["tiendas"][t]["elegido"] for t in tiendas)]
print(f"\nTotal comparable de las {len(comunes)} líneas encontradas en las {len(tiendas)} tiendas"
      " (mismo tamaño, sin despacho):")
totales = {t: sum(r["tiendas"][t]["costo_comparable"] * r["cantidad"] for r in comunes) for t in tiendas}
for t, v in sorted(totales.items(), key=lambda x: x[1]):
    print(f"  {t:11} ${v:,}".replace(",", "."))

salida = archivo.with_name(archivo.name.replace("catalogo_", "emparejado_"))
salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"\nGuardado en {salida.name}")
