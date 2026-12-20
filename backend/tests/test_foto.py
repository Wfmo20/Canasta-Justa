"""Pruebas de la lectura de fotos sin llamar a OpenAI."""
import base64
import json
from pathlib import Path

import pytest

from canasta import foto

FOTO = Path(__file__).resolve().parents[2] / "eval" / "fotos" / "lista_1.jpg"


def _data_url(tipo="image/jpeg", datos=None):
    return f"data:{tipo};base64,{base64.b64encode(datos or FOTO.read_bytes()).decode()}"


def test_valida_tipo_y_tamano():
    assert foto.validar(_data_url()).startswith("data:image/jpeg")
    with pytest.raises(foto.FotoInvalida):
        foto.validar(_data_url("image/gif"))
    with pytest.raises(foto.FotoInvalida):
        foto.validar("no es una foto")
    with pytest.raises(foto.FotoInvalida, match="4 MB"):
        foto.validar(_data_url(datos=b"x" * (foto.MAX_BYTES + 1)))


def test_arma_el_texto_para_mi_lista(monkeypatch):
    salida = {"items": [
        {"producto": "leche entera", "cantidad": 6, "tamano": 1, "unidad": "L", "marca": None, "marca_fija": False,
         "categoria": "lacteos y huevos", "linea_busqueda": "leche entera 1 L"},
        {"producto": "ketchup", "cantidad": 1, "tamano": None, "unidad": None, "marca": "hellmanns",
         "marca_fija": True, "categoria": "despensa", "linea_busqueda": "!ketchup hellmanns"}],
        "no_entendido": ["llamar a mamá"]}

    def chat_falso(modelo, mensajes, *a, **k):
        assert mensajes[1]["content"][1]["image_url"]["url"].startswith("data:image/jpeg")
        return {"mensaje": {"content": json.dumps(salida)}, "latencia_s": 1, "tokens_entrada": 1,
                "tokens_salida": 1, "costo_usd": 0.0}
    monkeypatch.setattr(foto, "chat", chat_falso)
    r = foto.leer_lista(_data_url())
    assert r["texto"] == "6 leche entera 1 L\n!ketchup hellmanns"
    assert r["no_entendido"] == ["llamar a mamá"]


def test_api_rechaza_foto_invalida():
    from fastapi.testclient import TestClient

    from canasta.api import app
    r = TestClient(app).post("/api/foto-lista", json={"imagen": "data:image/gif;base64,AAAA"})
    assert r.status_code == 422
