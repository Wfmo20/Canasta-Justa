# Canasta Justa: web React (PWA) + backend FastAPI en un solo contenedor para Cloud Run.
# Construir:  docker build -t canasta-justa .
# Correr:     docker run -p 8080:8080 canasta-justa   ->  http://localhost:8080  y  /api/health

# ---------- Etapa 1: compilar la web ----------
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---------- Etapa 2: backend que también sirve la web ----------
FROM python:3.12-slim

# uv instala las dependencias exactamente como en uv.lock (imagen reproducible)
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    CANASTA_RAIZ=/app \
    PORT=8080

WORKDIR /app/backend

# 1) Dependencias primero (se reutilizan en caché si solo cambia el código)
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# 2) Código, configuración y catálogo (sin secretos: ver .dockerignore)
COPY backend/canasta ./canasta
COPY config /app/config
COPY data/catalogo /app/data/catalogo
# Prompts versionados y base de conocimiento (fichas + índice de vectores)
COPY prompts /app/prompts
COPY rag/documentos /app/rag/documentos
COPY rag/indice.json /app/rag/indice.json
COPY --from=web /web/dist /app/frontend/dist

# Usuario sin privilegios
RUN useradd --create-home canasta && chown -R canasta /app
USER canasta

EXPOSE 8080
# Cloud Run entrega el puerto en $PORT
CMD ["sh", "-c", "exec /app/backend/.venv/bin/uvicorn canasta.api:app --host 0.0.0.0 --port ${PORT}"]
