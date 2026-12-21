# Base de conocimiento (RAG)

**22 fichas** en `documentos/`, cada una con front matter `titulo`, `tienda`, `fuente` y `leido_en`
(formato del prompt `prompts/03_contenido.md`, parte B).

| Fichas | Cuántas | Origen |
|---|---|---|
| Cómo funciona la app (comparación, lectura de precios, tiendas excluidas, despacho, lista, sinónimos, privacidad, confianza, lista habitual) | 9 | Escritas a partir del código y la configuración del repo |
| Precios por categoría (`catalogo-categoria-*`) | 9 | Generadas con `backend/scripts/generar_fichas.py` desde el catálogo del 20-12-2026, con la URL de cada producto |
| Resumen por tienda (`catalogo-tienda-*`) | 4 | Mismo script: cobertura, total comparable, ranking y productos donde cada tienda es la más barata |

## Cómo funciona
1. **Trozos:** cada ficha se corta por secciones `## ` (202 trozos). Cada trozo lleva el título de su ficha.
2. **Vectores:** `text-embedding-3-small` con 512 dimensiones → `indice.json` (US$0,0003 por reconstrucción).
3. **Búsqueda:** similitud coseno entre la pregunta y los trozos, más un bono pequeño por palabras compartidas
   con el título o la sección (búsqueda híbrida). Se toman los 5 mejores.
4. **Respuesta:** `gpt-6-luna` con el prompt `07_conocimiento` responde solo con esos trozos y cita documento y
   sección. El backend descarta cualquier cita a un trozo que no fue recuperado.

## Reconstruir y evaluar
```bash
cd backend
export OPENAI_API_KEY=$(gcloud secrets versions access latest --secret=openai-api-key)
uv run python scripts/generar_fichas.py      # solo si cambió el catálogo
uv run python scripts/construir_indice.py
uv run python scripts/evaluar_rag.py         # 10 preguntas de eval/preguntas_rag.csv → eval/resultados_rag.json
```
