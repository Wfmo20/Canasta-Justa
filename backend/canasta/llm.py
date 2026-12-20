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
# El contador vive en Redis (canasta.memoria) y lo comparten todas las instancias de Cloud Run.
def tope_diario() -> float:
    return float(os.environ.get("TOPE_DIARIO_USD", "0.50"))


def gasto_hoy() -> float:
    from canasta.memoria import memoria
    return memoria().gasto_hoy()


def registrar_gasto(usd: float) -> None:
    from canasta.memoria import memoria
    memoria().sumar_gasto(usd)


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


def chat(modelo: str, mensajes: list[dict], esquema: dict | None = None, nombre_esquema: str = "Salida",
         herramientas: list[dict] | None = None, temperatura: float | None = 0, max_tokens: int = 2000,
         timeout: float = 60, razonamiento: str | None = None) -> dict:
    """Una llamada a chat completions, con herramientas y/o salida estructurada. Registra el gasto."""
    clave = _clave()
    revisar_tope()
    cuerpo = {"model": modelo, "messages": mensajes, "max_completion_tokens": max_tokens}
    if esquema:
        cuerpo["response_format"] = {"type": "json_schema", "json_schema": {
            "name": nombre_esquema, "strict": True, "schema": esquema_estricto(esquema)}}
    if herramientas:
        cuerpo["tools"] = herramientas
        # gpt-6-luna solo acepta herramientas en chat completions sin razonamiento extendido
        cuerpo["reasoning_effort"] = "none"
    if razonamiento:
        cuerpo["reasoning_effort"] = razonamiento
    if temperatura is not None:
        cuerpo["temperature"] = temperatura
    inicio = time.perf_counter()
    r = httpx.post(URL, json=cuerpo, headers={"Authorization": f"Bearer {clave}"}, timeout=timeout)
    if r.status_code == 400 and temperatura is not None and "temperature" in r.text:
        # Algunos modelos de razonamiento solo aceptan la temperatura por defecto
        return chat(modelo, mensajes, esquema, nombre_esquema, herramientas, None, max_tokens, timeout, razonamiento)
    latencia = time.perf_counter() - inicio
    if r.status_code != 200:
        raise ErrorModelo(f"{modelo}: HTTP {r.status_code} {r.text[:300]}")
    respuesta = r.json()
    mensaje = respuesta["choices"][0]["message"]
    if mensaje.get("refusal"):
        raise ErrorModelo(f"{modelo} se negó: {mensaje['refusal']}")
    uso = respuesta.get("usage", {})
    costo = costo_usd(modelo, uso)
    registrar_gasto(costo)
    return {"mensaje": mensaje, "modelo": modelo, "latencia_s": round(latencia, 3),
            "tokens_entrada": uso.get("prompt_tokens", 0), "tokens_salida": uso.get("completion_tokens", 0),
            "costo_usd": costo, "temperatura_usada": temperatura}


def llamar(modelo: str, sistema: str, usuario: str, esquema: dict, nombre_esquema: str,
           temperatura: float | None = 0, max_tokens: int = 2000, timeout: float = 60) -> dict:
    """Una llamada con salida estructurada. Devuelve datos, uso de tokens, latencia y costo."""
    r = chat(modelo, [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
             esquema, nombre_esquema, None, temperatura, max_tokens, timeout)
    return {"datos": json.loads(r.pop("mensaje")["content"]), **r}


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
