"""Modalidad extra: leer una lista de compras desde una foto (prompt 02_especificacion, regla 10).

La app achica la foto en el teléfono (máximo 1280 px) y la manda como data URL. Aquí se valida el tipo y el
tamaño, se manda al modelo con salida estructurada y se devuelve la lista para que la persona la revise
antes de cotizar. La foto no se guarda en ningún lado.
"""
import base64
import json
import re

from canasta.llm import ErrorModelo, cargar_esquema, cargar_prompt, chat

MAX_BYTES = 4 * 1024 * 1024
TIPOS = {"image/jpeg", "image/png", "image/webp"}


class FotoInvalida(ValueError):
    pass


def validar(data_url: str) -> str:
    m = re.match(r"^data:(image/[a-z]+);base64,([A-Za-z0-9+/=\s]+)$", data_url or "")
    if not m or m.group(1) not in TIPOS:
        raise FotoInvalida("La foto debe ser JPG, PNG o WEBP.")
    try:
        crudo = base64.b64decode(m.group(2), validate=False)
    except ValueError as e:
        raise FotoInvalida("No pudimos leer la foto.") from e
    if len(crudo) > MAX_BYTES:
        raise FotoInvalida("La foto pesa más de 4 MB. Prueba con una más liviana.")
    return data_url


def leer_lista(data_url: str, modelo: str = "gpt-6-luna", razonamiento: str | None = "none") -> dict:
    meta, sistema = cargar_prompt("02_especificacion")
    sistema = sistema.replace("{{lista_habitual}}", "(no aplica: la entrada es una foto)")
    mensajes = [{"role": "system", "content": sistema},
                {"role": "user", "content": [
                    {"type": "text", "text": "Esta es una foto de mi lista de compras. Conviértela según las reglas."},
                    {"type": "image_url", "image_url": {"url": validar(data_url), "detail": "high"}}]}]
    r = chat(modelo, mensajes, cargar_esquema(meta["esquema_salida"]), "EspecificacionCompra",
             max_tokens=4000, razonamiento=razonamiento)
    try:
        datos = json.loads(r["mensaje"]["content"])
    except (TypeError, json.JSONDecodeError) as e:
        raise ErrorModelo("El modelo no devolvió una lista válida") from e
    lineas = [(f"{i['cantidad']} " if i["cantidad"] > 1 else "") + i["linea_busqueda"] for i in datos["items"]]
    return {**datos, "texto": "\n".join(lineas), "modelo": modelo, "latencia_s": r["latencia_s"],
            "tokens_entrada": r["tokens_entrada"], "tokens_salida": r["tokens_salida"], "costo_usd": r["costo_usd"]}
