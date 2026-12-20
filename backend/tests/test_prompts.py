"""La librería de prompts está completa, versionada y con esquemas válidos."""
import json
import re
from pathlib import Path

import pytest

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"
TIPOS = ["01_sistema", "02_especificacion", "03_contenido", "04_interfaz", "05_codigo", "06_evaluacion",
         "07_conocimiento"]


def encabezado(archivo: Path) -> dict:
    texto = archivo.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", texto, re.S)
    assert m, f"{archivo.name} no tiene encabezado"
    return dict(linea.split(": ", 1) for linea in m.group(1).splitlines())


@pytest.mark.parametrize("nombre", TIPOS)
def test_prompt_versionado_y_con_esquema(nombre):
    meta = encabezado(PROMPTS / f"{nombre}.md")
    assert re.fullmatch(r"\d+\.\d+\.\d+", meta["version"])
    esquema = PROMPTS / meta["esquema_salida"]
    datos = json.loads(esquema.read_text(encoding="utf-8"))
    assert datos["type"] == "object" and datos["required"]


def test_changelog_menciona_todos():
    changelog = (PROMPTS / "CHANGELOG.md").read_text(encoding="utf-8")
    for nombre in TIPOS:
        assert nombre.split("_", 1)[1] in changelog


def test_ejemplo_del_sistema_cumple_su_esquema():
    """El ejemplo dentro del prompt usa todos los campos obligatorios del esquema."""
    texto = (PROMPTS / "01_sistema.md").read_text(encoding="utf-8")
    ejemplo = json.loads(re.search(r"```json\r?\n(.*?)\r?\n```", texto, re.S).group(1))
    esquema = json.loads((PROMPTS / "esquemas" / "recomendacion.json").read_text(encoding="utf-8"))
    assert set(esquema["required"]) <= set(ejemplo)
    assert set(ejemplo) <= set(esquema["properties"])
