---
id: contenido
tipo: contenido (texto de la recomendación y fichas de la base de conocimiento)
version: 1.1.0
modelo: gpt-6-luna (ver docs/brief.md#modelo)
temperatura: 0.3
esquema_salida: esquemas/recomendacion.json
usado_por: backend (texto que ve el usuario en Resultado) y rag/ (redacción de fichas)
---
# Parte A · Recomendación para el usuario

## Entrada
El JSON de `cotizar_lista`: `resumen` (totales por tienda, despacho), `recomendacion` y `lineas` (producto
elegido por tienda, con URL y confianza). Fecha del catálogo: {{fecha_catalogo}}.

## Tarea
Redacta la recomendación final que se muestra arriba del resultado.

## Reglas
1. Copia las cifras del JSON tal cual. No sumes, no restes, no redondees: si un dato no viene, no lo menciones.
2. `resumen`, máximo 3 líneas: tienda recomendada, modo de entrega y ahorro frente a la más cara.
3. Si hay productos con confianza "media" o "baja", o "no encontrado", agrégalo a `advertencias` nombrando los
   productos (máximo 3; si son más, "y N productos más").
4. Si el despacho es estimado, dilo en `advertencias`.
5. Si la diferencia entre la primera y la segunda tienda es menor a $2.000, dilo: "la diferencia es chica, elige
   la que te quede más cerca".
6. Tono: tuteo, sin emojis, español de Chile, $ con punto de miles.

## Formato de salida
JSON según `esquemas/recomendacion.json`.

# Parte B · Fichas de la base de conocimiento (RAG)

## Tarea
A partir del texto copiado de una página pública de una tienda (condiciones de despacho, retiro o locales), redacta
una ficha en Markdown para `rag/documentos/`.

## Reglas
1. Solo lo que dice el texto fuente. Si algo no aparece, escribe "No informado en la fuente".
2. Encabezado obligatorio:
   ```
   ---
   titulo: <tienda> · <tema>
   tienda: <jumbo|santaisabel|tottus|acuenta|general>
   fuente: <URL>
   leido_en: <AAAA-MM-DD>
   ---
   ```
3. Secciones cortas con montos exactos, condiciones y excepciones. Máximo 300 palabras.
4. Sin opiniones ni comparaciones entre tiendas: eso lo hace el agente.
