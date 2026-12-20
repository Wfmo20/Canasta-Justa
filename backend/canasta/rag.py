"""Base de conocimiento (RAG): fichas en rag/documentos, índice de vectores en rag/indice.json.

1. trocear: cada ficha se corta por secciones "## ", y cada trozo lleva el título de la ficha.
2. construir_indice: pide los vectores de significado (embeddings) y los guarda en rag/indice.json.
3. buscar: compara la pregunta con todos los trozos (similitud coseno) y devuelve los más parecidos.
4. responder: el modelo responde solo con esos trozos y cita documento y sección (prompt 07_conocimiento).
"""
import json
import math
import re
import unicodedata
from datetime import date
from functools import lru_cache

from canasta.llm import RAIZ, cargar_esquema, cargar_prompt, embeddings, llamar

DOCUMENTOS = RAIZ / "rag" / "documentos"
INDICE = RAIZ / "rag" / "indice.json"
MODELO_EMBEDDINGS = "text-embedding-3-small"


def leer_ficha(archivo) -> tuple[dict, str]:
    texto = archivo.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", texto, re.S)
    meta = dict(linea.split(": ", 1) for linea in m.group(1).splitlines())
    return meta, m.group(2)


def trocear() -> list[dict]:
    trozos = []
    for archivo in sorted(DOCUMENTOS.glob("*.md")):
        meta, cuerpo = leer_ficha(archivo)
        partes = re.split(r"\r?\n## ", "\n" + cuerpo)
        intro = re.sub(r"^\s*# .*\n?", "", partes[0]).strip()
        secciones = ([("Introducción", intro)] if intro else []) + [
            (p.split("\n", 1)[0].strip(), p.split("\n", 1)[1].strip() if "\n" in p else "") for p in partes[1:]]
        for seccion, contenido in secciones:
            trozos.append({"documento": archivo.stem, "titulo": meta["titulo"], "seccion": seccion,
                           "fuente": meta["fuente"], "fecha": meta["leido_en"],
                           "texto": f"{meta['titulo']} — {seccion}\n{contenido}"})
    return trozos


def _normalizar(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1
    return [x / n for x in v]


def construir_indice() -> dict:
    trozos = trocear()
    r = embeddings([t["texto"] for t in trozos], MODELO_EMBEDDINGS)
    for t, v in zip(trozos, r["vectores"]):
        t["vector"] = [round(x, 5) for x in _normalizar(v)]
    indice = {"modelo": MODELO_EMBEDDINGS, "construido_en": str(date.today()),
              "documentos": len({t["documento"] for t in trozos}), "trozos": trozos}
    INDICE.write_text(json.dumps(indice, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    cargar_indice.cache_clear()
    return {"documentos": indice["documentos"], "trozos": len(trozos), "tokens": r["tokens"],
            "costo_usd": r["costo_usd"]}


@lru_cache
def cargar_indice() -> dict:
    return json.loads(INDICE.read_text(encoding="utf-8"))


def _palabras(texto: str) -> set[str]:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return {p for p in re.findall(r"[a-z0-9]+", texto) if len(p) > 3}


def buscar(pregunta: str, k: int = 5) -> dict:
    """Los k trozos más parecidos a la pregunta. Suma un pequeño bono si comparten palabras con el título o
    la sección (búsqueda híbrida), útil para nombres de tiendas y productos."""
    indice = cargar_indice()
    r = embeddings([pregunta], indice["modelo"])
    q = _normalizar(r["vectores"][0])
    claves = _palabras(pregunta)
    puntajes = []
    for t in indice["trozos"]:
        similitud = sum(a * b for a, b in zip(q, t["vector"]))
        bono = 0.03 * len(claves & _palabras(t["titulo"] + " " + t["seccion"]))
        puntajes.append((similitud + bono, t))
    mejores = sorted(puntajes, key=lambda x: x[0], reverse=True)[:k]
    return {"trozos": [{**{c: t[c] for c in ("documento", "titulo", "seccion", "fuente", "fecha", "texto")},
                        "puntaje": round(p, 3)} for p, t in mejores],
            "costo_usd": r["costo_usd"]}


def responder(pregunta: str, modelo: str = "gpt-6-luna", k: int = 5) -> dict:
    """Respuesta con citas. Las citas que no correspondan a un trozo recuperado se descartan."""
    encontrados = buscar(pregunta, k)
    meta, plantilla = cargar_prompt("07_conocimiento")
    fragmentos = "\n\n".join(f"[{t['documento']}#{t['seccion']}] ({t['fuente']}, {t['fecha']})\n{t['texto']}"
                             for t in encontrados["trozos"])
    r = llamar(modelo, plantilla.replace("{{fragmentos}}", fragmentos), pregunta,
               cargar_esquema(meta["esquema_salida"]), "RespuestaConocimiento")
    validos = {(t["documento"], t["seccion"]) for t in encontrados["trozos"]}
    datos = r["datos"]
    datos["citas"] = [c for c in datos["citas"] if (c["documento"], c["seccion"]) in validos]
    return {**datos, "recuperados": [{c: t[c] for c in ("documento", "seccion", "puntaje")}
                                     for t in encontrados["trozos"]],
            "latencia_s": r["latencia_s"], "costo_usd": r["costo_usd"] + encontrados["costo_usd"],
            "modelo": modelo}
