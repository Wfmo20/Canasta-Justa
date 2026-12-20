"""Llamadas al modelo de lenguaje (OpenAI, API REST) con salida estructurada y registro de costo.

La clave se lee de la variable de entorno OPENAI_API_KEY. En Cloud Run esa variable viene de
Secret Manager (secreto `openai-api-key`); en local se carga desde el mismo secreto. Nunca va en un archivo.
"""
import copy
import json
import os
import re
import time
from functools import lru_cache
from pathlib import Path

import httpx

RAIZ = Path(os.environ.get("CANASTA_RAIZ", Path(__file__).resolve().parents[2]))
URL = "https://api.openai.com/v1/chat/completions"
# Palabras de JSON Schema que el modo estricto de salida estructurada no necesita (o no acepta)
_NO_ESTRICTO = {"$schema", "title", "minimum", "maximum", "maxLength", "minLength", "pattern"}


class ErrorModelo(RuntimeError):
    pass


class TopeAlcanzado(ErrorModelo):
    """Se alcanzó el tope de gasto diario: la IA se apaga hasta mañana y el comparador sigue funcionando."""


# Freno de gasto: la clave es de un tercero y la URL es pública, así que la app se pone su propio tope diario.
# Este contador vive en memoria de cada instancia (Cloud Run tiene como máximo 2); el agente lo comparte en Redis.
_gasto: dict[str, float] = {}


def tope_diario() -> float:
    return float(os.environ.get("TOPE_DIARIO_USD", "0.50"))


def gasto_hoy() -> float:
    return _gasto.get(time.strftime("%Y-%m-%d"), 0.0)


def registrar_gasto(usd: float) -> None:
    hoy = time.strftime("%Y-%m-%d")
    _gasto.clear() if hoy not in _gasto else None
    _gasto[hoy] = _gasto.get(hoy, 0.0) + usd


def revisar_tope() -> None:
    if gasto_hoy() >= tope_diario():
        raise TopeAlcanzado(f"Se alcanzó el tope diario de US${tope_diario():.2f}; la IA vuelve mañana")


def _clave() -> str:
    clave = os.environ.get("OPENAI_API_KEY")
    if not clave:
        raise ErrorModelo("Falta OPENAI_API_KEY (viene del secreto openai-api-key)")
    return clave


@lru_cache
def precios() -> dict:
    return json.loads((RAIZ / "config" / "modelos.json").read_text(encoding="utf-8"))


@lru_cache
def cargar_prompt(nombre: str) -> tuple[dict, str]:
    """Devuelve (encabezado, cuerpo) de prompts/<nombre>.md."""
    texto = (RAIZ / "prompts" / f"{nombre}.md").read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", texto, re.S)
    meta = dict(linea.split(": ", 1) for linea in m.group(1).splitlines())
    return meta, m.group(2).strip()


@lru_cache
def cargar_esquema(archivo: str) -> dict:
    return json.loads((RAIZ / "prompts" / archivo).read_text(encoding="utf-8"))


def esquema_estricto(esquema: dict) -> dict:
    """Quita palabras que el modo estricto no usa, conservando la validación completa aparte."""
    def limpiar(nodo):
        if isinstance(nodo, dict):
            return {k: limpiar(v) for k, v in nodo.items() if k not in _NO_ESTRICTO}
        if isinstance(nodo, list):
            return [limpiar(x) for x in nodo]
        return nodo
    return limpiar(copy.deepcopy(esquema))


def costo_usd(modelo: str, uso: dict) -> float:
    p = precios()["modelos"].get(modelo)
    if not p:
        return 0.0
    cache = (uso.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
    entrada = uso.get("prompt_tokens", 0) - cache
    salida = uso.get("completion_tokens", 0)
    return (entrada * p["entrada"] + cache * p["entrada_cache"] + salida * p["salida"]) / 1_000_000


def llamar(modelo: str, sistema: str, usuario: str, esquema: dict, nombre_esquema: str,
           temperatura: float | None = 0, max_tokens: int = 2000, timeout: float = 60) -> dict:
    """Una llamada con salida estructurada. Devuelve datos, uso de tokens, latencia y costo."""
    clave = _clave()
    revisar_tope()
    cuerpo = {
        "model": modelo,
        "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
        "response_format": {"type": "json_schema", "json_schema": {
            "name": nombre_esquema, "strict": True, "schema": esquema_estricto(esquema)}},
        "max_completion_tokens": max_tokens,
    }
    if temperatura is not None:
        cuerpo["temperature"] = temperatura
    inicio = time.perf_counter()
    r = httpx.post(URL, json=cuerpo, headers={"Authorization": f"Bearer {clave}"}, timeout=timeout)
    if r.status_code == 400 and temperatura is not None and "temperature" in r.text:
        # Algunos modelos de razonamiento solo aceptan la temperatura por defecto
        return llamar(modelo, sistema, usuario, esquema, nombre_esquema, None, max_tokens, timeout)
    latencia = time.perf_counter() - inicio
    if r.status_code != 200:
        raise ErrorModelo(f"{modelo}: HTTP {r.status_code} {r.text[:300]}")
    respuesta = r.json()
    mensaje = respuesta["choices"][0]["message"]
    if mensaje.get("refusal"):
        raise ErrorModelo(f"{modelo} se negó: {mensaje['refusal']}")
    uso = respuesta.get("usage", {})
    registrar_gasto(costo_usd(modelo, uso))
    return {
        "datos": json.loads(mensaje["content"]),
        "modelo": modelo,
        "latencia_s": round(latencia, 3),
        "tokens_entrada": uso.get("prompt_tokens", 0),
        "tokens_salida": uso.get("completion_tokens", 0),
        "costo_usd": costo_usd(modelo, uso),
        "temperatura_usada": temperatura,
    }


def embeddings(textos: list[str], modelo: str = "text-embedding-3-small", dimensiones: int = 512) -> dict:
    """Vectores de significado para el RAG. Devuelve vectores, tokens y costo."""
    clave = _clave()
    revisar_tope()
    vectores, tokens = [], 0
    for i in range(0, len(textos), 100):
        r = httpx.post("https://api.openai.com/v1/embeddings", timeout=60,
                       headers={"Authorization": f"Bearer {clave}"},
                       json={"model": modelo, "input": textos[i:i + 100], "dimensions": dimensiones})
        if r.status_code != 200:
            raise ErrorModelo(f"{modelo}: HTTP {r.status_code} {r.text[:300]}")
        datos = r.json()
        vectores += [d["embedding"] for d in sorted(datos["data"], key=lambda d: d["index"])]
        tokens += datos["usage"]["prompt_tokens"]
    costo = costo_usd(modelo, {"prompt_tokens": tokens})
    registrar_gasto(costo)
    return {"vectores": vectores, "tokens": tokens, "costo_usd": costo}
