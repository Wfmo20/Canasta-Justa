"""Pruebas del módulo llm sin llamar a OpenAI (el CI no tiene ni necesita la clave)."""
import pytest

from canasta.llm import ErrorModelo, cargar_esquema, cargar_prompt, costo_usd, esquema_estricto, llamar


def test_esquema_estricto_quita_lo_que_no_se_usa():
    e = esquema_estricto(cargar_esquema("esquemas/especificacion_compra.json"))
    assert "$schema" not in e and "title" not in e
    assert "minimum" not in e["properties"]["items"]["items"]["properties"]["cantidad"]
    assert e["additionalProperties"] is False


def test_costo_con_precios_oficiales():
    # gpt-6-luna: US$0,10 entrada y US$0,50 salida por millón de tokens
    assert costo_usd("gpt-6-luna", {"prompt_tokens": 1_000_000, "completion_tokens": 1_000_000}) == pytest.approx(0.60)
    assert costo_usd("modelo-desconocido", {"prompt_tokens": 10}) == 0


def test_prompt_se_carga_sin_encabezado():
    meta, cuerpo = cargar_prompt("02_especificacion")
    assert meta["id"] == "especificacion" and not cuerpo.startswith("---")


def test_sin_clave_avisa(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ErrorModelo, match="OPENAI_API_KEY"):
        llamar("gpt-6-luna", "s", "u", {"type": "object"}, "x")


def test_tope_diario_corta_las_llamadas(monkeypatch):
    from canasta import llm
    monkeypatch.setenv("OPENAI_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("TOPE_DIARIO_USD", "0.01")
    from canasta import memoria
    monkeypatch.setattr(memoria, "memoria", lambda: memoria.Memoria())
    m = memoria.Memoria()
    monkeypatch.setattr(memoria, "memoria", lambda: m)
    llm.registrar_gasto(0.02)
    with pytest.raises(llm.TopeAlcanzado):
        llamar("gpt-6-luna", "s", "u", {"type": "object"}, "x")
