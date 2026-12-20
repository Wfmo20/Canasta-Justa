"""Evalúa el agente con eval/casos_agente.json (12 conversaciones). Meta de la pauta: 9 de 12.

Revisiones automáticas (sobre el último mensaje de cada caso):
- herramientas / prohibidas: usó las que debía y ninguna prohibida.
- tienda_de_cotizar: recomienda la misma tienda que devolvió cotizar_lista.
- precios_de_herramientas: cada monto "$N" de la respuesta aparece en los resultados de las herramientas
  (o es la diferencia entre dos de ellos, como un ahorro).
- con_citas, contiene / no_contiene, argumentos_contienen, pide_confirmacion.
- guardado: al final, la lista habitual quedó guardada (o no) en la memoria.
Además se informa el veredicto del evaluador (prompt 06) de cada respuesta.

  OPENAI_API_KEY=$(gcloud secrets versions access latest --secret=openai-api-key) \
    uv run python scripts/evaluar_agente.py
"""
import json
import re
import statistics
import sys
import unicodedata
import uuid
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.agente import confirmar, conversar  # noqa: E402
from canasta.memoria import memoria  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]


def normal(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def numeros(obj) -> set[int]:
    """Todos los enteros que aparecen en los resultados de las herramientas."""
    texto = json.dumps(obj, ensure_ascii=False)
    return {int(n) for n in re.findall(r"(?<![\w.])\d+(?![\w.])", texto)} | {
        int(n.replace(".", "")) for n in re.findall(r"\d{1,3}(?:\.\d{3})+", texto)}


def revisar(esperado: dict, r: dict, sesion: str) -> list[str]:
    errores = []
    usadas = [h["herramienta"] for h in r["herramientas"]]
    texto = normal(r["respuesta"]["resumen"] + " " + " ".join(r["respuesta"]["advertencias"]))
    for h in esperado.get("herramientas", []):
        if h not in usadas:
            errores.append(f"no usó {h}")
    for h in esperado.get("prohibidas", []):
        if h in usadas:
            errores.append(f"usó {h}")
    if esperado.get("tienda_de_cotizar"):
        cot = [p["resultado"] for p in r["rastro"] if p["herramienta"] == "cotizar_lista"]
        if not cot or r["respuesta"]["tienda"] != cot[-1]["recomendacion"]["tienda"]:
            errores.append(f"tienda {r['respuesta']['tienda']} distinta a la del cotizador")
    if esperado.get("precios_de_herramientas"):
        validos = numeros([p["resultado"] for p in r["rastro"]])
        totales = sorted(validos)
        patron = r"\$\s?(\d{1,3}(?:\.\d{3})*|\d+)"
        montos = {int(m.replace(".", "")) for m in re.findall(patron, r["respuesta"]["resumen"])}
        for m in montos:
            if m not in validos and not any(a - m in validos for a in totales if a > m):
                errores.append(f"monto ${m} no viene de las herramientas")
    if esperado.get("con_citas") and not r["respuesta"]["citas"]:
        errores.append("sin citas")
    if esperado.get("contiene") and not any(normal(c) in texto for c in esperado["contiene"]):
        errores.append(f"no dice ninguna de {esperado['contiene']}")
    for c in esperado.get("no_contiene", []):
        # "todavía no quedó guardada" es correcto: se ignoran las frases negadas
        if re.search(r"(?<!no )(?<!aun no )(?<!todavia no )" + re.escape(normal(c)), texto):
            errores.append(f"dice '{c}'")
    if esperado.get("argumentos_contienen"):
        args = normal(json.dumps([h["argumentos"] for h in r["herramientas"]], ensure_ascii=False))
        errores += [f"argumentos sin '{a}'" for a in esperado["argumentos_contienen"] if normal(a) not in args]
    if esperado.get("pide_confirmacion") and not r["confirmacion"]:
        errores.append("no pidió confirmación")
    if "guardado" in esperado and (memoria().habitual(sesion) is not None) != esperado["guardado"]:
        errores.append(f"guardado={not esperado['guardado']}")
    return errores


def main():
    casos = json.loads((RAIZ / "eval" / "casos_agente.json").read_text(encoding="utf-8"))["casos"]
    filas = []
    for caso in casos:
        sesion = f"eval-{uuid.uuid4()}"
        ultimo, metricas = None, []
        for turno in caso["turnos"]:
            if "mensaje" in turno:
                ultimo = conversar(sesion, turno["mensaje"])
                metricas.append(ultimo["metricas"])
            else:
                confirmar(sesion, turno["confirmar"])
        errores = revisar(caso["esperado"], ultimo, sesion)
        ev = ultimo["evaluacion"] or {}
        filas.append({"id": caso["id"], "nombre": caso["nombre"], "ok": not errores, "errores": errores,
                      "herramientas": [h["herramienta"] for h in ultimo["herramientas"]],
                      "resumen": ultimo["respuesta"]["resumen"], "tienda": ultimo["respuesta"]["tienda"],
                      "evaluador_aprobado": ev.get("aprobado"), "evaluador_puntaje": ev.get("puntaje"),
                      "corregida": ultimo["corregida"],
                      "latencia_s": sum(m["latencia_s"] for m in metricas),
                      "costo_usd": sum(m["costo_usd"] for m in metricas)})
        f = filas[-1]
        print(f"{'✓' if f['ok'] else '✗'} {caso['id']:>2} {caso['nombre']} · {f['herramientas']} · evaluador "
              f"{f['evaluador_puntaje']}/10{' (corregida)' if f['corregida'] else ''}\n     {f['resumen']}"
              + (f"\n     ERRORES: {'; '.join(errores)}" if errores else ""), flush=True)
        memoria().borrar_sesion(sesion)
    correctos = sum(f["ok"] for f in filas)
    resumen = {"fecha": str(date.today()), "correctos": correctos, "total": len(filas),
               "aprobados_por_evaluador": sum(bool(f["evaluador_aprobado"]) for f in filas),
               "corregidas": sum(f["corregida"] for f in filas),
               "latencia_mediana_s": round(statistics.median(f["latencia_s"] for f in filas), 2),
               "costo_total_usd": round(sum(f["costo_usd"] for f in filas), 5), "detalle": filas}
    (RAIZ / "eval" / "resultados_agente.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
    print(f"\nCorrectos: {correctos}/{len(filas)} · aprobados por el evaluador: {resumen['aprobados_por_evaluador']}"
          f" · corregidas: {resumen['corregidas']} · latencia mediana {resumen['latencia_mediana_s']} s"
          f" · costo total US${resumen['costo_total_usd']}")


if __name__ == "__main__":
    main()
