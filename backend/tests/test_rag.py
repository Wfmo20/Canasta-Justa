"""Pruebas del RAG sin llamar a OpenAI: los vectores se simulan."""
import pytest

from canasta import rag


def test_base_tiene_15_o_mas_fichas_con_fuente_y_fecha():
    trozos = rag.trocear()
    documentos = {t["documento"] for t in trozos}
    assert len(documentos) >= 15
    for t in trozos:
        assert t["fuente"] and t["fecha"] and t["seccion"] and t["texto"].startswith(t["titulo"])


def test_indice_cubre_todas_las_fichas():
    indice = rag.cargar_indice()
    assert {t["documento"] for t in indice["trozos"]} == {t["documento"] for t in rag.trocear()}
    assert all(len(t["vector"]) == 512 for t in indice["trozos"])


@pytest.fixture
def vectores_falsos(monkeypatch):
    """La 'pregunta' se convierte en el vector del trozo de Lider, así la búsqueda debe devolverlo primero."""
    indice = rag.cargar_indice()
    objetivo = next(t for t in indice["trozos"] if t["seccion"] == "Lider no está incluido")
    monkeypatch.setattr(rag, "embeddings", lambda textos, modelo: {"vectores": [objetivo["vector"]],
                                                                  "tokens": 5, "costo_usd": 0.0})
    return objetivo


def test_buscar_devuelve_el_trozo_mas_parecido(vectores_falsos):
    r = rag.buscar("¿por qué no está Lider?", k=3)
    assert r["trozos"][0]["seccion"] == "Lider no está incluido"
    assert len(r["trozos"]) == 3


def test_responder_descarta_citas_inventadas(vectores_falsos, monkeypatch):
    def llamar_falso(modelo, sistema, usuario, esquema, nombre):
        assert "[tiendas-incluidas-y-excluidas#Lider no está incluido]" in sistema
        return {"datos": {"respuesta": "Por robots.txt.", "sabe": True, "citas": [
            {"documento": "tiendas-incluidas-y-excluidas", "seccion": "Lider no está incluido", "fuente": "x",
             "fecha": "2026-12-20"},
            {"documento": "inventado", "seccion": "nada", "fuente": "x", "fecha": "2026-12-20"}]},
            "latencia_s": 0.1, "costo_usd": 0.0}
    monkeypatch.setattr(rag, "llamar", llamar_falso)
    r = rag.responder("¿por qué no está Lider?")
    assert [c["documento"] for c in r["citas"]] == ["tiendas-incluidas-y-excluidas"]
