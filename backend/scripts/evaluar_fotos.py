"""Evalúa la lectura de fotos con eval/casos_fotos.json, con las mismas reglas que la prueba de modelos.

  OPENAI_API_KEY=$(gcloud secrets versions access latest --secret=openai-api-key) \
    uv run python scripts/evaluar_fotos.py [razonamiento: none|low|medium]
"""
import base64
import json
import statistics
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchmark_modelos import revisar  # noqa: E402

from canasta.foto import leer_lista  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]


def main():
    razonamiento = sys.argv[1] if len(sys.argv) > 1 else "low"
    casos = json.loads((RAIZ / "eval" / "casos_fotos.json").read_text(encoding="utf-8"))["casos"]
    filas = []
    for caso in casos:
        datos = base64.b64encode((RAIZ / "eval" / caso["foto"]).read_bytes()).decode()
        nivel = None if razonamiento == "default" else razonamiento
        r = leer_lista(f"data:image/jpeg;base64,{datos}", razonamiento=nivel)
        errores = revisar(caso, r)
        filas.append({"id": caso["id"], "ok": not errores, "errores": errores, "texto": r["texto"],
                      "no_entendido": r["no_entendido"], "latencia_s": r["latencia_s"], "costo_usd": r["costo_usd"]})
        print(f"{'✓' if not errores else '✗'} foto {caso['id']} · {r['latencia_s']} s · US${r['costo_usd']:.5f}\n"
              f"     {r['texto'].replace(chr(10), ' | ')}  · no entendido: {r['no_entendido']}"
              + (f"\n     ERRORES: {'; '.join(errores)}" if errores else ""))
    resumen = {"fecha": str(date.today()), "razonamiento": razonamiento, "correctas": sum(f["ok"] for f in filas),
               "total": len(filas), "latencia_mediana_s": round(statistics.median(f["latencia_s"] for f in filas), 2),
               "costo_por_foto_usd": round(statistics.mean(f["costo_usd"] for f in filas), 6), "detalle": filas}
    (RAIZ / "eval" / f"resultados_fotos_{razonamiento}.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nCorrectas: {resumen['correctas']}/{len(filas)} · latencia mediana {resumen['latencia_mediana_s']} s"
          f" · US${resumen['costo_por_foto_usd']} por foto")


if __name__ == "__main__":
    main()
