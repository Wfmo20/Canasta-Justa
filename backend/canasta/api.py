"""API de Canasta Justa (FastAPI).

Correr en local (desde la carpeta backend):  uv run uvicorn canasta.api:app --reload
Documentación automática: http://localhost:8000/docs
"""
import os
import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .cotizador import cargar_catalogo, cotizar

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
    resultado = cotizar(pedido.lista)
    if not resultado["lineas"]:
        raise HTTPException(status_code=422, detail="La lista está vacía: escribe un producto por línea.")
    return resultado
