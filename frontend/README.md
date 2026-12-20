# frontend/ · Canasta Justa web

React 19 + Vite, instalable como PWA (vite-plugin-pwa). Cuatro pantallas: **Mi lista**, **Resultado**, **Detalle** y **Ajustes**, cada una con sus estados vacío, cargando y error.

- La cotización llega en **streaming** desde `POST /api/cotizar/stream` (NDJSON: `inicio` → `linea` → `resumen` → `fin`).
- La lista y los ajustes se guardan solo en el navegador (`localStorage`).
- En producción la web la sirve el mismo backend FastAPI en Cloud Run (una sola URL).

```bash
npm install
npm run dev      # http://localhost:5173 (la API debe correr en :8000: cd ../backend && uv run uvicorn canasta.api:app --port 8000)
npm run build    # genera dist/
```
