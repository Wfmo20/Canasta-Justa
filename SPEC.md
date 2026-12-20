# Especificación: Cotizador del supermercado (Santiago)

## 1. Objetivo
Una página web donde el usuario pega una lista de productos (texto libre, uno por línea, con cantidad opcional) y recibe:
1. El precio de cada producto en cada tienda, comparado por precio por unidad de medida (por kg, por litro o por unidad).
2. **Mejor tienda única:** total de la lista en cada tienda + despacho estimado, ordenado de menor a mayor.
3. **Mejor combinación:** la combinación de tiendas con menor total (productos + un despacho por cada tienda usada), y cuánto ahorra frente a la mejor tienda única.
4. Si el despacho es gratis en cada caso (según `config/despacho.json`) o su costo estimado.
Solo región de Santiago (Región Metropolitana).

## 2. Tiendas
Ver `config/tiendas.json`. Resultado de la prueba manual del 19-12-2026 con "aceite maravilla 1 L":

| Tienda | Lectura | Observado |
|---|---|---|
| Jumbo | Página pública de búsqueda (`/busqueda?ft=...`) trae precios en el HTML | Chef 1 L $3.090 (oferta) |
| Santa Isabel | Misma plataforma que Jumbo (Cencosud), búsqueda `/busqueda?ft=...` | Precios visibles en HTML |
| Tottus | Páginas de categoría y producto traen precios en el HTML | Chef 1 L $2.990 |
| aCuenta | Los precios se cargan con JavaScript: requiere navegador sin cabeza (Playwright) | Natura 1 L $2.990 |
| Lider | robots.txt lo prohíbe y redirige a fila virtual | **Excluida** |
| Unimarc, Alvi, Mercado Libre | Rechazaron la lectura | **Excluidas** |

Claude Code debe inspeccionar cada página pública y elegir el método más simple que funcione. No usar endpoints privados que requieran cuenta.

## 3. Reglas de lectura (obligatorias)
- Respetar `robots.txt` de cada tienda; si una ruta está prohibida, no leerla.
- No usar proxies, rotación de IP, resolución de captchas, ni nada para saltar bloqueos o filas virtuales.
- Máximo 1 petición cada 2 segundos por tienda; User-Agent honesto que identifique el proyecto.
- Si una tienda bloquea, da error o devuelve captcha: marcarla como "no disponible hoy" en el resultado y seguir con las demás.
- Guardar en caché los resultados por búsqueda durante 12 horas (archivo SQLite o JSON).
- Activar o desactivar tiendas desde `config/tiendas.json` sin cambiar código.

## 4. Emparejar productos
- Para cada línea de la lista, buscar en cada tienda y tomar hasta 10 resultados.
- Extraer del nombre: marca, tamaño y unidad (g, kg, ml, L, un, "x 6"). Normalizar a precio por kg, por L o por unidad.
- Elegir el resultado más parecido (palabras de la línea + tamaño similar, ±25 %) y más barato por unidad.
- Si la línea trae marca (ej. "aceite chef 1 L"), respetar la marca. Permitir marcar una línea como "marca fija" con `!` (ej. `!queso chanco colun`).
- Mostrar el producto elegido con su nombre exacto, para que el usuario vea si es el correcto, y permitir cambiar a otro candidato.
- Si no hay coincidencia, mostrar "no encontrado" en esa celda; no inventar precios.

## 5. Ubicación, despacho y retiro en tienda
**Ubicación (editable):**
- Cada usuario ingresa su comuna (lista de comunas de la Región Metropolitana) y, si quiere, su dirección, en la misma página. Se guarda en el navegador (localStorage), no en el servidor.
- Valor por defecto: el de `config/ubicacion.local.json` si existe; si no, `config/ubicacion.example.json` (comuna Santiago, sin dirección).
- `config/ubicacion.local.json` está en `.gitignore`: la dirección personal nunca se sube al repositorio ni aparece en el código, los logs ni las pruebas.
- La herramienta debe servir para cualquier persona de Santiago, porque podría promocionarse.

**Despacho:**
- `config/despacho.json` define por tienda `despacho.costo_estimado`, `despacho.gratis_desde` y `despacho.compra_minima`.
- Despacho = 0 si el total en esa tienda ≥ `gratis_desde`; si no, `costo_estimado`.
- Si el total es menor a `compra_minima`, marcar "no alcanza el mínimo para despacho".
- Opción `jumbo_prime: true` → despacho gratis en Jumbo.

**Retiro en tienda:**
- `config/despacho.json` define por tienda `retiro.disponible` y `retiro.costo` (0 si es gratis, null si se desconoce).
- Mostrar el local más cercano a la comuna del usuario. Claude Code debe buscar si cada tienda publica su lista de locales en una página pública; si no, guardar una lista de locales en `config/locales.json` (nombre, dirección, comuna) armada desde páginas públicas, y elegir el de la misma comuna o una comuna vecina.
- Si no se puede saber el local, mostrar "retiro disponible, local por confirmar".

**Decisión despacho o retiro:**
- Para cada tienda (y para cada tienda de la mejor combinación), calcular total con despacho y total con retiro, y recomendar la opción más barata, con la diferencia en pesos.
- Siempre mostrar "despacho estimado" y "costo de retiro estimado" cuando los valores no estén confirmados.

## 6. Combinación óptima
- Son 4 tiendas: probar las 15 combinaciones posibles.
- Para cada combinación, asignar cada producto a la tienda más barata dentro de la combinación, y sumar productos + el costo de entrega de cada tienda usada (la opción más barata entre despacho y retiro, revisando `gratis_desde` y `compra_minima`).
- Mostrar la mejor combinación y el ahorro frente a la mejor tienda única. Si ahorra menos de $2.000, recomendar la tienda única (configurable).

## 7. Interfaz
- Una página: campo de comuna y dirección (editable, con el valor por defecto), selector "despacho / retiro / lo más barato", área de texto para la lista, botón "Cotizar", y tres bloques de resultado: tabla por producto, totales por tienda (con despacho y con retiro, y cuál conviene), mejor combinación.
- Español de Chile, montos en CLP con punto de miles ($3.090).
- Botón para cargar `data/lista_prueba.csv` como ejemplo.
- Exportar el resultado a CSV.
- Funciona bien en el celular.

## 8. Tecnología sugerida
- Python 3.12, FastAPI, httpx, selectolax (o BeautifulSoup), Playwright solo para aCuenta.
- Plantilla HTML simple (Jinja2) o un frontend mínimo; sin base de datos externa.
- Despliegue en Render como Web Service con Dockerfile (Playwright necesita su imagen). El plan gratis de Render se duerme y tiene poca memoria: si Playwright no cabe, dejar aCuenta desactivada en el despliegue y activa en local.
- Pruebas: pytest con HTML guardado de cada tienda (no llamar a las tiendas en las pruebas).

## 9. Fuera de alcance (v1)
- Comprar, agregar al carro, iniciar sesión o ingresar direcciones en los sitios de las tiendas (la dirección solo se usa dentro de la herramienta).
- Lider, Unimarc, Alvi, Mercado Libre.
- Revisión mensual automática (posible v2: un cron en Render que cotiza la lista guardada el día 1 y envía un resumen).

---

# Parte 2: Adaptación a la tarea final del curso Vibe Coding (UAI · AI Context & Vibe Engineering)

Fuente: presentación de la Sesión 1 del curso (Drive, "Sesion1_AI_Context_Vibe_Engineering_2026.pdf"). La regla del programa es pasar "de la idea a una aplicación funcional, bien diseñada y publicada, con prompts, contexto, agentes y cloud". La tarea individual (40 % de la nota) es una "App con IA, web y móvil". No se encontró una pauta con fecha de entrega; confirmar con el profesor.

## 10. Capa de IA (agente)
El cotizador deja de ser solo un comparador y pasa a tener un asistente:
- **Entrada en lenguaje natural:** el usuario escribe "lo de siempre para la semana, 2 kilos de papas y algo para hacer pizza". El modelo convierte eso en una lista estructurada con **structured outputs** (JSON schema: `producto`, `cantidad`, `unidad`, `marca_fija`, `categoria`). El esquema está en `prompts/02_parser_lista.md`.
- **Agente con herramientas (tool calling):** `buscar_producto(tienda, consulta)`, `estimar_entrega(tienda, total, comuna, modo)`, `optimizar_canasta(items)`, `buscar_local_cercano(tienda, comuna)`. Patrón planner–executor o ReAct (LangGraph o el SDK de agentes de Anthropic/OpenAI). Las herramientas son las funciones de las secciones 2 a 6; el modelo nunca inventa precios: solo los toma de las herramientas.
- **Explicación:** el agente explica la recomendación en 3 líneas ("Conviene Tottus con retiro en el local X: ahorras $4.200 frente a Jumbo con despacho") y cita de dónde sale cada precio y la fecha de lectura.
- **Personalidad del sistema** (`prompts/01_sistema_asistente.md`): tono cercano, tuteo, sin emojis, español de Chile, cifras siempre con fuente, dice cuando un precio o un despacho es estimado, nunca compra ni pide datos de pago.
- **Memoria:** guarda (en el navegador o en Supabase) la última lista y las marcas fijas del usuario para "lo de siempre".

## 11. Contexto y RAG
Base de conocimiento pequeña e indexada con embeddings (pgvector en Supabase o Redis, como en la Sesión 3 del curso):
- Condiciones de despacho y retiro de cada tienda, tomadas de sus páginas públicas (con fecha de lectura).
- Lista de locales por comuna (`config/locales.json`).
- Fichas de producto de la lista habitual (nombre, tamaños comunes, sinónimos: "bebida" = gaseosa, "lefersa" = levadura).
El agente responde preguntas como "¿Tottus cobra por retirar?" solo con esa base y cita la fuente; si no está, dice que no lo sabe.

## 12. Web y móvil
- **Back-end:** FastAPI (secciones 2 a 6 + agente), desplegado en Render.
- **Web:** Next.js (o Lovable/v0 exportado a Next) desplegado en Vercel, que consume la API.
- **Móvil:** app Expo (React Native) mínima con las mismas 3 pantallas: lista, resultado, ajustes de ubicación. Si no alcanza el tiempo, la web como PWA instalable, y documentarlo.
- Mismo tono y componentes en web y móvil.

## 13. Diseño y marca (vibe engineering)
- Nombre de trabajo: **"Canasta Justa"** (editable en `ficha_app.json`).
- Kit de marca: paleta, tipografía y logo (Canva), descrito en `ficha_app.json`.
- Estados de cada pantalla: vacío, cargando (con progreso por tienda), error, tienda no disponible, éxito.
- Las 4 pruebas del curso antes del Demo Day: accesibilidad, claridad (entender qué hacer en 5 segundos), consistencia, confianza (fuentes, límites y errores visibles).

## 14. Observabilidad y costo
- Registrar por cada cotización: `prompt_id` + versión, modelo, tokens de entrada y salida, latencia, costo estimado en USD, tiendas leídas y tiendas que fallaron.
- Página `/admin/metricas` (protegida con una clave en variable de entorno) con un dashboard simple de tokens, latencia y costo por día.

## 15. Prompts versionados
- Carpeta `prompts/` con versión semántica y `CHANGELOG.md` (ver archivos incluidos, v1.0.0).
- `prompts/evals/`: 20 casos de prueba de entrada → salida esperada para el parser de listas; meta ≥ 0,90 de aciertos y 0 violaciones del JSON schema.

## 16. Entregables para la tarea
1. Repositorio en GitHub con código, `prompts/`, `ficha_app.json` y README.
2. App web publicada (Vercel) y API publicada (Render).
3. App móvil (Expo Go o build) o PWA.
4. Dashboard de métricas.
5. Pitch de 60 segundos y demo para el Demo Day.
