# Mensaje para pegar en Claude Code

Construye el proyecto "Cotizador del supermercado (Santiago)", nombre de producto "Canasta Justa", en esta carpeta. Es también mi tarea final del curso Vibe Coding (UAI): una app con IA, web y móvil, publicada.

Lee primero `SPEC.md` (la especificación), `config/tiendas.json`, `config/despacho.json`, `config/ubicacion.example.json`, `config/ubicacion.local.json` (si existe) `data/lista_prueba.csv`, `ficha_app.json`, `VIBE_CODING.md` y la carpeta `prompts/`. Síguelos al pie de la letra; si algo no se puede hacer como dice la especificación, pregúntame antes de cambiarlo.

Trabaja por etapas y muéstrame el resultado al final de cada una antes de seguir.

Etapa A · Núcleo (SPEC §1 a §9):
1. Para cada tienda activa (Jumbo, Santa Isabel, Tottus, aCuenta), revisa su `robots.txt` y su página pública de búsqueda, y escribe un lector que devuelva nombre, marca, tamaño, precio y precio por unidad. Guarda un HTML de ejemplo de cada tienda en `tests/fixtures/` para las pruebas.
2. Respeta las reglas de lectura de la sección 3 de `SPEC.md`: nada de proxies, captchas ni saltar bloqueos o filas virtuales; si una tienda bloquea, se marca como "no disponible hoy" y se sigue.
3. Implementa el emparejamiento (sección 4), la ubicación editable con despacho y retiro en tienda (sección 5) y la combinación óptima (sección 6), con pruebas en pytest. Para el retiro, busca en páginas públicas los locales de cada tienda y elige el más cercano a la comuna del usuario.
4. Haz la página web (sección 7) con FastAPI.
5. Pruébalo en local con `data/lista_prueba.csv` y muéstrame el resultado: qué productos encontró en cada tienda, cuáles no, y los totales.
6. Prepara el `Dockerfile` y un `render.yaml` para Render, pero no despliegues ni crees nada en Render hasta que yo te lo diga.

Etapa B · IA (SPEC §10, §11, §15):
7. Implementa el parser de listas con structured outputs usando `prompts/02_parser_lista.md`, y 20 casos en `prompts/evals/` con su script de evaluación (meta ≥ 0,90).
8. Implementa el agente con tool calling (herramientas de §10) y la recomendación con `prompts/03_recomendacion.md`. El modelo nunca inventa precios. La clave del modelo va en variable de entorno, nunca en el código.
9. Implementa el RAG pequeño de §11 y la memoria de "lo de siempre".

Etapa C · Web, móvil y operación (SPEC §12 a §14, §16):
10. Front-end web en Next.js con las pantallas de `ficha_app.json` y los estados de §13.
11. App Expo mínima que consume la misma API (o PWA si no alcanza, y lo documentas).
12. Registro de tokens, latencia y costo, y la página `/admin/metricas`.
13. README final con arquitectura, cómo correrlo, capturas y el pitch de 60 segundos.
14. Prepara la configuración de Vercel y Render, pero no publiques nada hasta que yo te lo diga.

No agregues al carro, no inicies sesión y no ingreses direcciones en ninguna tienda.

La dirección personal está solo en `config/ubicacion.local.json`, que está en `.gitignore`. No la copies a ningún otro archivo, prueba, log ni commit. La herramienta debe servir para cualquier usuario de Santiago, que ingresa su propia comuna y dirección en la página.
