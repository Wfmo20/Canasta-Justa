"""API de Canasta Justa (FastAPI).

Correr en local (desde la carpeta backend):  uv run uvicorn canasta.api:app --reload
Documentación automática: http://localhost:8000/docs
"""
import json
import os
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .cotizador import cargar_catalogo, cotizar, cotizar_linea, info_catalogo, leer_lista, resumir
from .llm import ErrorModelo, TopeAlcanzado, tope_diario
from .memoria import memoria

VERSION = "0.1.0"
INICIO = time.time()
LIMITE_POR_HORA = int(os.environ.get("LIMITE_POR_HORA", "30"))


def registrar(evento: str, **datos) -> None:
    """Una línea JSON por evento: Cloud Logging la lee como registro estructurado (panel de operación)."""
    # print directo a stdout: uvicorn configura el logging antes que la app y basicConfig no tendría efecto
    print(json.dumps({"evento": evento, "severity": "ERROR" if datos.get("error") else "INFO", **datos},
                     ensure_ascii=False), flush=True)

app = FastAPI(title="Canasta Justa API", version=VERSION,
              description="Compara tu lista del supermercado en Jumbo, Santa Isabel, Tottus y aCuenta.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class PedidoCotizacion(BaseModel):
    lista: str = Field(..., min_length=2, max_length=4000,
                       description="Un producto por línea. Cantidad opcional al inicio: '6 leche entera 1 L'.",
                       examples=["aceite maravilla 1 L\n6 leche entera 1 L\npapa malla 2 kg"])
    tiendas: list[str] | None = Field(None, description="Tiendas a comparar (ids). Vacío = todas.",
                                      examples=[["jumbo", "tottus", "acuenta"]])
    jumbo_prime: bool = Field(False, description="Si el usuario tiene Jumbo Prime (despacho gratis en Jumbo).")


@app.get("/api/health")
def health():
    """Para Cloud Run y la pauta: responde si el servicio está vivo y con qué catálogo trabaja."""
    try:
        c = cargar_catalogo()
        catalogo = {"archivo": c["archivo"], "leido_en": c["leido_en"], "productos": len(c["productos"])}
        estado = "ok"
    except Exception as e:  # el servicio vive, pero sin datos
        catalogo, estado = {"error": str(e)}, "degradado"
    return {
        "status": estado,
        "servicio": "canasta-justa",
        "version": VERSION,
        "revision": os.environ.get("K_REVISION", "local"),
        "segundos_activo": round(time.time() - INICIO),
        "catalogo": catalogo,
        "ia": _estado_ia(),
    }


def _estado_ia() -> dict:
    try:
        m = memoria()
        return {"memoria": m.tipo, "gasto_hoy_usd": round(m.gasto_hoy(), 4), "tope_diario_usd": tope_diario(),
                "clave": bool(os.environ.get("OPENAI_API_KEY"))}
    except Exception as e:  # Redis caído no debe botar el health
        return {"error": str(e)[:200]}


@app.get("/api/tiendas")
def tiendas():
    c = cargar_catalogo()
    return {"activas": c["tiendas"], "excluidas": c.get("tiendas_excluidas", {}), "leido_en": c["leido_en"]}


@app.post("/api/cotizar")
def api_cotizar(pedido: PedidoCotizacion):
    resultado = cotizar(pedido.lista, pedido.tiendas, pedido.jumbo_prime)
    if not resultado["lineas"]:
        raise HTTPException(status_code=422, detail="La lista está vacía: escribe un producto por línea.")
    return resultado


@app.post("/api/cotizar/stream")
def api_cotizar_stream(pedido: PedidoCotizacion):
    """Igual que /api/cotizar, pero en streaming (NDJSON: un objeto JSON por línea).
    Eventos: inicio -> linea (uno por producto) -> resumen -> fin."""
    items = leer_lista(pedido.lista)
    if not items:
        raise HTTPException(status_code=422, detail="La lista está vacía: escribe un producto por línea.")

    def evento(datos: dict) -> str:
        return json.dumps(datos, ensure_ascii=False) + "\n"

    def eventos():
        yield evento({"tipo": "inicio", "total": len(items), "catalogo": info_catalogo()})
        lineas = []
        for i, item in enumerate(items, 1):
            linea = cotizar_linea(item, pedido.tiendas)
            lineas.append(linea)
            yield evento({"tipo": "linea", "n": i, "linea": linea})
        yield evento({"tipo": "resumen", **resumir(lineas, pedido.tiendas, pedido.jumbo_prime)})
        yield evento({"tipo": "fin"})

    return StreamingResponse(eventos(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ---------- Página web (frontend React compilado) ----------
SESION = Field(..., min_length=8, max_length=64, pattern=r"^[A-Za-z0-9-]+$",
               description="Id de sesión generado por la app (uuid)")


class MensajeAgente(BaseModel):
    sesion: str = SESION
    mensaje: str = Field(..., min_length=1, max_length=1000, examples=["¿Dónde me conviene comprar aceite y leche?"])


class Confirmacion(BaseModel):
    sesion: str = SESION
    confirmar: bool


class Pregunta(BaseModel):
    pregunta: str = Field(..., min_length=3, max_length=500, examples=["¿Por qué no está Lider?"])


def _ip(request: Request) -> str:
    return (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0]


def _limite(request: Request) -> None:
    if memoria().contar_mensaje(_ip(request)) > LIMITE_POR_HORA:
        raise HTTPException(429, f"Llegaste al máximo de {LIMITE_POR_HORA} mensajes por hora. Intenta más tarde.")


def _con_ia(evento: str, funcion, **contexto):
    inicio = time.perf_counter()
    try:
        return funcion()
    except TopeAlcanzado as e:
        registrar(evento, error="tope", **contexto)
        raise HTTPException(503, f"{e}. El comparador de precios sigue funcionando.") from e
    except ErrorModelo as e:
        registrar(evento, error="modelo", detalle=str(e)[:200], latencia_s=round(time.perf_counter() - inicio, 2),
                  **contexto)
        raise HTTPException(502, "El asistente no está disponible ahora. El comparador sigue funcionando.") from e


@app.post("/api/agente")
def api_agente(pedido: MensajeAgente, request: Request):
    """El asistente: usa herramientas, pide confirmación para guardar y recuerda la sesión (Redis)."""
    from .agente import conversar
    _limite(request)
    r = _con_ia("agente", lambda: conversar(pedido.sesion, pedido.mensaje))
    registrar("agente", **r["metricas"], herramientas=[h["herramienta"] for h in r["herramientas"]],
              aprobado=r["evaluacion"]["aprobado"] if r["evaluacion"] else None, corregida=r["corregida"],
              pide_confirmacion=bool(r["confirmacion"]))
    r.pop("rastro")
    return r


@app.post("/api/agente/confirmar")
def api_confirmar(pedido: Confirmacion):
    """La única forma de escribir la lista habitual: la persona aprieta Confirmar (o Cancelar)."""
    from .agente import confirmar
    r = confirmar(pedido.sesion, pedido.confirmar)
    registrar("confirmacion", guardado=r["guardado"])
    return r


@app.post("/api/agente/olvidar")
def api_olvidar(pedido: Confirmacion):
    """Borra la conversación, la lista habitual y lo pendiente de esta sesión (confirmar debe ser true)."""
    if pedido.confirmar:
        memoria().borrar_sesion(pedido.sesion)
    return {"borrado": pedido.confirmar}


class Foto(BaseModel):
    imagen: str = Field(..., max_length=6_000_000, description="Foto como data URL (image/jpeg, png o webp, base64)")


@app.post("/api/foto-lista")
def api_foto_lista(pedido: Foto, request: Request):
    """Multimodal: convierte la foto de una lista escrita en texto para Mi lista. La foto no se guarda."""
    from .foto import FotoInvalida, leer_lista
    _limite(request)
    try:
        r = _con_ia("foto", lambda: leer_lista(pedido.imagen))
    except FotoInvalida as e:
        raise HTTPException(422, str(e)) from e
    registrar("foto", modelo=r["modelo"], latencia_s=r["latencia_s"], costo_usd=round(r["costo_usd"], 6),
              tokens_entrada=r["tokens_entrada"], tokens_salida=r["tokens_salida"], productos=len(r["items"]))
    return r


@app.post("/api/preguntar")
def api_preguntar(pedido: Pregunta, request: Request):
    """Pregunta directa a la base de conocimiento (RAG) con citas."""
    from .rag import responder
    _limite(request)
    r = _con_ia("preguntar", lambda: responder(pedido.pregunta))
    registrar("preguntar", modelo=r["modelo"], latencia_s=r["latencia_s"], costo_usd=round(r["costo_usd"], 6),
              sabe=r["sabe"], citas=len(r["citas"]))
    return r


WEB = Path(os.environ.get("CANASTA_WEB", Path(__file__).resolve().parents[2] / "frontend" / "dist"))

if WEB.is_dir():
    app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def web(ruta: str):
        """Sirve los archivos de la web; cualquier otra ruta devuelve index.html (app de una página)."""
        if ruta.startswith("api/"):
            raise HTTPException(status_code=404)
        archivo = (WEB / ruta).resolve()
        if ruta and archivo.is_file() and WEB.resolve() in archivo.parents:
            return FileResponse(archivo)
        return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})
