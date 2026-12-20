"""Compara modelos con el prompt 02_especificacion sobre eval/casos_especificacion.json.

Mide calidad (casos correctos y JSON válido), latencia y costo. La clave viene de Secret Manager:
  OPENAI_API_KEY=$(gcloud secrets versions access latest --secret=openai-api-key) \
    uv run python scripts/benchmark_modelos.py [repeticiones]
Resultado: eval/benchmark_modelos.json y una tabla en pantalla.
"""
import json
import statistics
import sys
import unicodedata
from datetime import date
from pathlib import Path

import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.llm import ErrorModelo, cargar_esquema, cargar_prompt, llamar, precios  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]
BASE = {"g": ("kg", 0.001), "kg": ("kg", 1), "ml": ("L", 0.001), "L": ("L", 1), "l": ("L", 1), "un": ("un", 1)}


def normal(texto: str) -> str:
    texto = unicodedata.normalize("NFD", (texto or "").lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def a_base(tamano, unidad):
    if tamano is None or unidad is None or unidad not in BASE:
        return None
    u, f = BASE[unidad]
    return round(tamano * f, 4), u


def revisar(caso: dict, salida: dict) -> list[str]:
    """Lista de errores (vacía = caso correcto)."""
    errores, items, usados = [], salida.get("items", []), set()
    for esp in caso["esperado"]:
        alternativas = esp["clave"].split("|")
        candidato = next((i for n, i in enumerate(items) if n not in usados and any(
            normal(a) in normal(i["producto"] + " " + i.get("linea_busqueda", "")) for a in alternativas)), None)
        if candidato is None:
            errores.append(f"falta '{esp['clave']}'")
            continue
        usados.add(items.index(candidato))
        if candidato["cantidad"] != esp["cantidad"]:
            errores.append(f"{esp['clave']}: cantidad {candidato['cantidad']} (esperado {esp['cantidad']})")
        if a_base(candidato["tamano"], candidato["unidad"]) != a_base(esp["tamano"], esp["unidad"]):
            errores.append(f"{esp['clave']}: tamaño {candidato['tamano']} {candidato['unidad']} "
                           f"(esperado {esp['tamano']} {esp['unidad']})")
        if candidato["marca_fija"] != esp["marca_fija"]:
            errores.append(f"{esp['clave']}: marca_fija {candidato['marca_fija']}")
    extras = len(items) - len(usados)
    if extras > caso.get("extras_permitidos", 0):
        errores.append(f"{extras} productos de más: {[i['producto'] for n, i in enumerate(items) if n not in usados]}")
    if caso.get("debe_tener_no_entendido") and not salida.get("no_entendido"):
        errores.append("no avisó lo que no entendió")
    return errores


def main():
    repeticiones = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    casos = json.loads((RAIZ / "eval" / "casos_especificacion.json").read_text(encoding="utf-8"))["casos"]
    meta, sistema = cargar_prompt("02_especificacion")
    sistema = sistema.replace("{{lista_habitual}}", "(vacía: el usuario no ha guardado una lista)")
    esquema = cargar_esquema(meta["esquema_salida"])
    modelos = [m for m in precios()["modelos"] if "embedding" not in m]
    resultados = {}
    for modelo in modelos:
        filas = []
        for rep in range(repeticiones):
            for caso in casos:
                try:
                    r = llamar(modelo, sistema, caso["texto"], esquema, "EspecificacionCompra")
                    try:
                        jsonschema.validate(r["datos"], esquema)
                        valido = True
                    except jsonschema.ValidationError:
                        valido = False
                    errores = revisar(caso, r["datos"]) if valido else ["JSON no cumple el esquema"]
                    filas.append({"caso": caso["id"], "rep": rep, "ok": not errores, "errores": errores,
                                  "json_valido": valido, **{k: r[k] for k in
                                  ("latencia_s", "tokens_entrada", "tokens_salida", "costo_usd")}})
                except ErrorModelo as e:
                    filas.append({"caso": caso["id"], "rep": rep, "ok": False, "errores": [str(e)[:200]],
                                  "json_valido": False, "latencia_s": None, "tokens_entrada": 0,
                                  "tokens_salida": 0, "costo_usd": 0})
                marca = "✓" if filas[-1]["ok"] else "✗"
                print(f"  {modelo:14} caso {caso['id']:2} {marca} {'; '.join(filas[-1]['errores'])[:110]}", flush=True)
        lat = [f["latencia_s"] for f in filas if f["latencia_s"] is not None]
        resultados[modelo] = {
            "aciertos": sum(f["ok"] for f in filas), "total": len(filas),
            "json_valido": sum(f["json_valido"] for f in filas),
            "latencia_mediana_s": round(statistics.median(lat), 2) if lat else None,
            "latencia_p95_s": round(sorted(lat)[max(0, int(len(lat) * 0.95) - 1)], 2) if lat else None,
            "tokens_entrada_prom": round(statistics.mean(f["tokens_entrada"] for f in filas)),
            "tokens_salida_prom": round(statistics.mean(f["tokens_salida"] for f in filas)),
            "costo_por_lista_usd": statistics.mean(f["costo_usd"] for f in filas),
            "detalle": filas,
        }
    salida = {"fecha": str(date.today()), "prompt": f"02_especificacion v{meta['version']}",
              "repeticiones": repeticiones, "precios": precios(), "resultados": resultados}
    (RAIZ / "eval" / "benchmark_modelos.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1),
                                                         encoding="utf-8")
    print("\n| Modelo | Aciertos | JSON válido | Latencia mediana | p95 | Tokens entrada/salida | US$ por lista |")
    print("|---|---|---|---|---|---|---|")
    for m, r in resultados.items():
        print(f"| {m} | {r['aciertos']}/{r['total']} | {r['json_valido']}/{r['total']} | {r['latencia_mediana_s']} s "
              f"| {r['latencia_p95_s']} s | {r['tokens_entrada_prom']}/{r['tokens_salida_prom']} "
              f"| {r['costo_por_lista_usd']:.6f} |")


if __name__ == "__main__":
    main()
