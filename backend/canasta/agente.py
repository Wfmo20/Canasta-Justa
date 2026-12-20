"""Agente Canasta Justa: herramientas, confirmación humana, memoria en Redis y evaluador.

Ciclo de un mensaje:
1. Arma la conversación: prompt 01_sistema + historial de la sesión (Redis) + mensaje nuevo.
2. El modelo pide herramientas; el backend las ejecuta y le devuelve el resultado (máximo 6 pasos).
   `guardar_lista_habitual` NO escribe: deja la lista "pendiente" y la app muestra Confirmar / Cancelar.
3. El modelo responde con JSON según esquemas/recomendacion.json.
4. El evaluador (prompt 06_evaluacion) revisa la respuesta contra los resultados de las herramientas.
   Si no la aprueba, el agente la corrige una vez con los problemas señalados.
"""
import json
import os
import time

from canasta import rag
from canasta.cotizador import cotizar, info_catalogo
from canasta.llm import cargar_esquema, cargar_prompt, chat
from canasta.memoria import memoria

MODELO = os.environ.get("MODELO", "gpt-6-luna")
MAX_PASOS = 6
NOMBRES = {"jumbo": "Jumbo", "santaisabel": "Santa Isabel", "tottus": "Tottus", "acuenta": "aCuenta"}


def _herramienta(nombre: str, descripcion: str, propiedades: dict, requeridas: list[str]) -> dict:
    return {"type": "function", "function": {"name": nombre, "description": descripcion, "strict": True,
            "parameters": {"type": "object", "properties": propiedades, "required": requeridas,
                           "additionalProperties": False}}}


HERRAMIENTAS = [
    _herramienta("cotizar_lista", "Compara una lista de supermercado en Jumbo, Santa Isabel, Tottus y aCuenta.",
                 {"lista": {"type": "array", "items": {"type": "string"},
                            "description": "Un producto por elemento, con cantidad al inicio si es más de 1: "
                                           "'6 leche entera 1 L'"}}, ["lista"]),
    _herramienta("buscar_producto", "Busca un producto en el catálogo y devuelve el elegido en cada tienda.",
                 {"consulta": {"type": "string"},
                  "tienda": {"type": ["string", "null"], "enum": [*NOMBRES, None],
                             "description": "null para todas las tiendas"}}, ["consulta", "tienda"]),
    _herramienta("consultar_conocimiento", "Busca en la base de conocimiento de Canasta Justa: cómo funciona, "
                 "tiendas, despacho, sinónimos chilenos y precios por categoría.",
                 {"pregunta": {"type": "string"}}, ["pregunta"]),
    _herramienta("ver_lista_habitual", "Devuelve la lista habitual ('lo de siempre') guardada por el usuario.",
                 {}, []),
    _herramienta("guardar_lista_habitual", "Propone guardar la lista habitual. ESCRITURA: la app pide al usuario "
                 "que confirme con un botón; no se guarda hasta que confirme.",
                 {"lista": {"type": "array", "items": {"type": "string"}}}, ["lista"]),
]


def _cotizar_lista(lista: list[str]) -> dict:
    r = cotizar("\n".join(lista), None, False)
    return {
        "catalogo": r["catalogo"]["archivo"].removesuffix(".json"), "fecha": r["catalogo"]["leido_en"][:10],
        "recomendacion": r["recomendacion"],
        "resumen": [{k: x[k] for k in ("tienda", "nombre", "encontrados", "no_encontrados", "total_comparable",
                                       "total_comparable_con_despacho")} | {"despacho": x["despacho"]}
                    for x in r["resumen"]],
        "productos": [{"producto": ln["producto"], "cantidad": ln["cantidad"], "tiendas": {
            t: ({"nombre": d["nombre"], "precio": d["precio"], "url": d["url"]} if d else "no encontrado")
            for t, d in ln["tiendas"].items()}} for ln in r["lineas"]],
    }


def _buscar_producto(consulta: str, tienda: str | None) -> dict:
    r = cotizar(consulta, [tienda] if tienda else None, False)
    linea = r["lineas"][0]
    return {"catalogo": r["catalogo"]["archivo"].removesuffix(".json"), "fecha": r["catalogo"]["leido_en"][:10],
            "producto": linea["producto"], "tiendas": {
                t: ({k: d[k] for k in ("nombre", "precio", "precio_por_unidad", "unidad", "confianza", "url")}
                    if d else "no encontrado") for t, d in linea["tiendas"].items()}}


def ejecutar(nombre: str, args: dict, sesion: str, estado: dict) -> dict:
    mem = memoria()
    if nombre == "cotizar_lista":
        return _cotizar_lista(args["lista"])
    if nombre == "buscar_producto":
        return _buscar_producto(args["consulta"], args.get("tienda"))
    if nombre == "consultar_conocimiento":
        return {"fragmentos": [{k: t[k] for k in ("documento", "seccion", "fuente", "fecha", "texto")}
                               for t in rag.buscar(args["pregunta"], k=4)["trozos"]]}
    if nombre == "ver_lista_habitual":
        lista = mem.habitual(sesion)
        return {"lista": lista} if lista else {"lista": None, "nota": "El usuario no ha guardado una lista habitual"}
    if nombre == "guardar_lista_habitual":
        mem.proponer(sesion, args["lista"])
        estado["confirmacion"] = {"accion": "guardar_lista_habitual", "lista": args["lista"]}
        return {"estado": "esperando_confirmacion",
                "nota": "La app muestra la lista con botones Confirmar y Cancelar. Aún NO está guardada."}
    return {"error": f"herramienta desconocida: {nombre}"}


def _sistema() -> str:
    _, texto = cargar_prompt("01_sistema")
    return texto.replace("{{fecha_catalogo}}", info_catalogo()["leido_en"][:10]).replace("{{comuna}}", "no informada")


def evaluar(pregunta: str, rastro: list[dict], respuesta: dict, esperado: str = "(no aplica)",
            modelo: str = MODELO) -> dict:
    """El evaluador: prompt 06_evaluacion como juez de la respuesta."""
    meta, plantilla = cargar_prompt("06_evaluacion")
    resultados = json.dumps([{"herramienta": p["herramienta"], "argumentos": p["argumentos"],
                              "resultado": p["resultado"]} for p in rastro], ensure_ascii=False)[:30000]
    sistema = (plantilla.replace("{{pregunta}}", pregunta).replace("{{resultados_herramientas}}", resultados)
               .replace("{{respuesta}}", json.dumps(respuesta, ensure_ascii=False)).replace("{{esperado}}", esperado))
    r = chat(modelo, [{"role": "system", "content": sistema},
                      {"role": "user", "content": "Evalúa la respuesta del agente."}],
             cargar_esquema(meta["esquema_salida"]), "Evaluacion")
    return {**json.loads(r["mensaje"]["content"]), "costo_usd": r["costo_usd"], "latencia_s": r["latencia_s"]}


def conversar(sesion: str, mensaje: str, modelo: str = MODELO, con_evaluador: bool = True) -> dict:
    inicio = time.perf_counter()
    mem = memoria()
    esquema = cargar_esquema(cargar_prompt("01_sistema")[0]["esquema_salida"])
    mensajes = [{"role": "system", "content": _sistema()}, *mem.historial(sesion),
                {"role": "user", "content": mensaje}]
    rastro, estado, costo, tokens = [], {}, 0.0, [0, 0]
    respuesta = None
    for _ in range(MAX_PASOS):
        r = chat(modelo, mensajes, esquema, "Recomendacion", HERRAMIENTAS, temperatura=0.2, max_tokens=3000)
        costo += r["costo_usd"]
        tokens[0] += r["tokens_entrada"]
        tokens[1] += r["tokens_salida"]
        m = r["mensaje"]
        if not m.get("tool_calls"):
            respuesta = json.loads(m["content"])
            break
        mensajes.append({"role": "assistant", "content": m.get("content"), "tool_calls": m["tool_calls"]})
        for llamada in m["tool_calls"]:
            nombre = llamada["function"]["name"]
            args = json.loads(llamada["function"]["arguments"] or "{}")
            resultado = ejecutar(nombre, args, sesion, estado)
            rastro.append({"herramienta": nombre, "argumentos": args, "resultado": resultado})
            mensajes.append({"role": "tool", "tool_call_id": llamada["id"],
                             "content": json.dumps(resultado, ensure_ascii=False)})
    if respuesta is None:
        respuesta = {"tienda": "ninguna", "modo_entrega": "sin_definir", "total_estimado": None,
                     "ahorro_vs_mas_cara": None, "resumen": "No alcancé a terminar. ¿Puedes reformular tu pregunta?",
                     "citas": [], "advertencias": []}

    evaluacion, corregida = None, False
    if con_evaluador:
        evaluacion = evaluar(mensaje, rastro, respuesta, modelo=modelo)
        costo += evaluacion["costo_usd"]
        if not evaluacion["aprobado"]:
            # Una sola corrección, con los problemas que encontró el evaluador
            mensajes += [{"role": "assistant", "content": json.dumps(respuesta, ensure_ascii=False)},
                         {"role": "system", "content": "Un revisor rechazó tu respuesta. Problemas: "
                          + "; ".join(evaluacion["problemas"]) + ". Sugerencia: " + evaluacion["sugerencia"]
                          + ". Corrígela usando solo los resultados de las herramientas."}]
            r = chat(modelo, mensajes, esquema, "Recomendacion", temperatura=0.2, max_tokens=3000)
            costo += r["costo_usd"]
            respuesta, corregida = json.loads(r["mensaje"]["content"]), True

    mem.agregar(sesion, [{"role": "user", "content": mensaje},
                         {"role": "assistant", "content": json.dumps(
                             {k: respuesta[k] for k in ("tienda", "total_estimado", "resumen")}, ensure_ascii=False)}])
    return {"respuesta": respuesta, "confirmacion": estado.get("confirmacion"),
            "herramientas": [{"herramienta": p["herramienta"], "argumentos": p["argumentos"]} for p in rastro],
            "evaluacion": evaluacion and {k: evaluacion[k] for k in ("aprobado", "puntaje", "criterios", "problemas")},
            "corregida": corregida, "rastro": rastro,
            "metricas": {"modelo": modelo, "latencia_s": round(time.perf_counter() - inicio, 2),
                         "tokens_entrada": tokens[0], "tokens_salida": tokens[1], "costo_usd": round(costo, 6)}}


def confirmar(sesion: str, si: bool) -> dict:
    """La acción de escritura: solo ocurre cuando la persona aprieta Confirmar en la app."""
    mem = memoria()
    lista = mem.confirmar(sesion, si)
    nota = (f"El usuario confirmó y se guardó su lista habitual ({len(lista)} productos)." if lista
            else "El usuario canceló: no se guardó nada.")
    mem.agregar(sesion, [{"role": "system", "content": nota}])
    return {"guardado": bool(lista), "lista": lista}
