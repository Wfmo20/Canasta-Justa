"""API de Canasta Justa (FastAPI).

Correr en local (desde la carpeta backend):  uv run uvicorn canasta.api:app --reload
Documentación automática: http://localhost:8000/docs
"""
import json
import os
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .cotizador import cargar_catalogo, cotizar, cotizar_linea, info_catalogo, leer_lista, resumir

VERSION = "0.1.0"
INICIO = time.time()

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
    }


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
