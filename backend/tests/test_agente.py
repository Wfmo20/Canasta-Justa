"""Pruebas del agente sin llamar a OpenAI: el modelo se reemplaza por respuestas guionadas."""
import json

import pytest
from fastapi.testclient import TestClient

from canasta import agente, memoria

FINAL = {"tienda": "ninguna", "modo_entrega": "sin_definir", "total_estimado": None, "ahorro_vs_mas_cara": None,
         "resumen": "Revisa la lista y aprieta Confirmar.", "citas": [], "advertencias": []}
APROBADO = {"aprobado": True, "puntaje": 10, "criterios": {k: True for k in (
    "precios_de_herramientas", "citas", "pide_confirmacion", "advierte_estimados", "tono", "responde_la_pregunta")},
    "problemas": [], "sugerencia": ""}


def _respuesta(mensaje: dict) -> dict:
    return {"mensaje": mensaje, "costo_usd": 0.0, "latencia_s": 0.0, "tokens_entrada": 1, "tokens_salida": 1}


@pytest.fixture
def modelo_guionado(monkeypatch):
    """1) el modelo pide guardar_lista_habitual, 2) responde, 3) el evaluador aprueba."""
    m = memoria.Memoria()
    monkeypatch.setattr(agente, "memoria", lambda: m)
    guion = [
        _respuesta({"tool_calls": [{"id": "1", "type": "function", "function": {
            "name": "guardar_lista_habitual", "arguments": json.dumps({"lista": ["arroz 1 kg", "ketchup"]})}}]}),
        _respuesta({"content": json.dumps(FINAL)}),
        _respuesta({"content": json.dumps(APROBADO)}),
    ]
    monkeypatch.setattr(agente, "chat", lambda *a, **k: guion.pop(0))
    return m


def test_guardar_no_escribe_sin_confirmacion(modelo_guionado):
    r = agente.conversar("sesion-prueba-1", "guarda mi lista: arroz 1 kg y ketchup")
    assert r["confirmacion"] == {"accion": "guardar_lista_habitual", "lista": ["arroz 1 kg", "ketchup"]}
    assert modelo_guionado.habitual("sesion-prueba-1") is None          # todavía no se guarda
    assert agente.confirmar("sesion-prueba-1", True)["guardado"] is True  # solo al confirmar
    assert modelo_guionado.habitual("sesion-prueba-1") == ["arroz 1 kg", "ketchup"]


def test_cancelar_no_guarda(modelo_guionado):
    agente.conversar("sesion-prueba-2", "guarda mi lista")
    assert agente.confirmar("sesion-prueba-2", False)["guardado"] is False
    assert modelo_guionado.habitual("sesion-prueba-2") is None


def test_memoria_guarda_la_conversacion(modelo_guionado):
    agente.conversar("sesion-prueba-3", "guarda mi lista")
    historial = modelo_guionado.historial("sesion-prueba-3")
    assert historial[0] == {"role": "user", "content": "guarda mi lista"}
    assert historial[1]["role"] == "assistant"


def test_herramientas_de_lectura():
    r = agente.ejecutar("cotizar_lista", {"lista": ["aceite maravilla 1 L", "6 leche entera 1 L"]}, "s", {})
    assert r["recomendacion"]["tienda"] in agente.NOMBRES and len(r["productos"]) == 2
    b = agente.ejecutar("buscar_producto", {"consulta": "ketchup", "tienda": "tottus"}, "s", {})
    assert list(b["tiendas"]) == ["tottus"] and b["tiendas"]["tottus"]["precio"] > 0


def test_api_limita_mensajes_por_hora(monkeypatch):
    from canasta import api
    m = memoria.Memoria()
    monkeypatch.setattr(api, "memoria", lambda: m)
    monkeypatch.setattr(api, "LIMITE_POR_HORA", 2)
    monkeypatch.setattr(agente, "conversar", lambda s, t: {"respuesta": FINAL, "confirmacion": None,
                        "herramientas": [], "evaluacion": None, "corregida": False, "rastro": [],
                        "metricas": {"latencia_s": 0, "costo_usd": 0}})
    cliente = TestClient(api.app)
    cuerpo = {"sesion": "sesion-prueba-4", "mensaje": "hola"}
    assert [cliente.post("/api/agente", json=cuerpo).status_code for _ in range(3)] == [200, 200, 429]


def test_api_confirmar_y_sesion_invalida():
    from canasta import api
    cliente = TestClient(api.app)
    assert cliente.post("/api/agente/confirmar", json={"sesion": "x", "confirmar": True}).status_code == 422
    r = cliente.post("/api/agente/confirmar", json={"sesion": "sesion-sin-pendiente", "confirmar": True})
    assert r.json() == {"guardado": False, "lista": None}


def test_url_de_upstash_usa_conexion_cifrada():
    assert memoria.url_segura("redis://default:x@algo.upstash.io:6379\n") == "rediss://default:x@algo.upstash.io:6379"
    assert memoria.url_segura("redis://localhost:6379") == "redis://localhost:6379"
