"""Construye rag/indice.json con los vectores de las fichas de rag/documentos.

  OPENAI_API_KEY=$(gcloud secrets versions access latest --secret=openai-api-key) \
    uv run python scripts/construir_indice.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.rag import construir_indice  # noqa: E402

print(construir_indice())
