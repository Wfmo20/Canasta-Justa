"""Evalúa el RAG con eval/preguntas_rag.csv: documento correcto recuperado y citado, y respuesta correcta.

Criterios por pregunta:
- recuperado: el documento esperado está entre los 5 trozos recuperados.
- citado: la respuesta cita el documento esperado.
- contenido: la respuesta contiene cada dato esperado (separados por ';', alternativas por '|').
- sabe: la respuesta dice saber o no saber, según lo esperado (la pregunta 10 no está en la base).
Una pregunta es correcta si cumple todos los criterios que le aplican.

  OPENAI_API_KEY=$(gcloud secrets versions access latest --secret=openai-api-key) \
    uv run python scripts/evaluar_rag.py
"""
import csv
import json
import statistics
import sys
import unicodedata
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.rag import responder  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]


def normal(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def main():
    with open(RAIZ / "eval" / "preguntas_rag.csv", encoding="utf-8") as f:
        preguntas = list(csv.DictReader(f))
    filas = []
    for p in preguntas:
        r = responder(p["pregunta"])
        errores = []
        esperado = p["documento_esperado"]
        if esperado:
            if esperado not in [t["documento"] for t in r["recuperados"]]:
                errores.append("no recuperó el documento")
            if esperado not in [c["documento"] for c in r["citas"]]:
                errores.append("no lo citó")
        for dato in filter(None, p["debe_contener"].split(";")):
            if not any(normal(a) in normal(r["respuesta"]) for a in dato.split("|")):
                errores.append(f"falta '{dato}'")
        if r["sabe"] != (p["sabe"] == "si"):
            errores.append(f"sabe={r['sabe']}")
        if p["sabe"] == "si" and not r["citas"]:
            errores.append("sin citas")
        filas.append({"id": p["id"], "pregunta": p["pregunta"], "ok": not errores, "errores": errores,
                      "respuesta": r["respuesta"], "citas": r["citas"], "recuperados": r["recuperados"],
                      "latencia_s": r["latencia_s"], "costo_usd": r["costo_usd"]})
        print(f"{'✓' if not errores else '✗'} {p['id']:>2} {p['pregunta']}\n     {r['respuesta']}\n"
              f"     citas: {[c['documento'] + '#' + c['seccion'] for c in r['citas']]} {'; '.join(errores)}")
    correctas = sum(f["ok"] for f in filas)
    resumen = {"fecha": str(date.today()), "correctas": correctas, "total": len(filas),
               "latencia_mediana_s": round(statistics.median(f["latencia_s"] for f in filas), 2),
               "costo_total_usd": round(sum(f["costo_usd"] for f in filas), 6), "detalle": filas}
    (RAIZ / "eval" / "resultados_rag.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1),
                                                       encoding="utf-8")
    print(f"\nCorrectas: {correctas}/{len(filas)} · latencia mediana {resumen['latencia_mediana_s']} s · "
          f"costo total US${resumen['costo_total_usd']}")


if __name__ == "__main__":
    main()
