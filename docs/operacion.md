# Operación: panel, SLO y costos

## Panel
**Cloud Monitoring → Paneles → "Canasta Justa · operación"**
(proyecto `gen-lang-client-0618759182`). Su definición está versionada en `ops/dashboard.json` y se recrea con:

```bash
gcloud monitoring dashboards create --config-from-file=ops/dashboard.json
```

| Gráfico | Fuente | Para qué |
|---|---|---|
| Peticiones por resultado (2xx, 4xx, 5xx) | `run.googleapis.com/request_count` | Errores del servicio |
| Latencia del servicio p50 / p95 | `run.googleapis.com/request_latencies` | SLO de latencia |
| Latencia de la IA p95 por tipo (agente, preguntar, foto) | métrica de registros `cj_ia_latencia_s` | SLO del agente (línea en 15 s) |
| Llamadas a la IA por tipo | `cj_ia_llamadas` | Uso |
| Costo medio por llamada (US$) | `cj_ia_costo_usd` | Costo; × llamadas = gasto |
| Tokens medios por llamada (entrada / salida) | `cj_ia_tokens_entrada`, `cj_ia_tokens_salida` | Detectar prompts que crecen |
| Errores de la IA (modelo caído o tope diario) | `cj_ia_errores` | Errores y frenos activados |
| Instancias activas | `run.googleapis.com/container/instance_count` | Confirma min 0 / max 2 |

Las métricas `cj_ia_*` son **métricas basadas en registros**: cada llamada a la IA escribe una línea JSON
(`registrar()` en `backend/canasta/api.py`) con evento, modelo, latencia, tokens, costo y error, y Cloud Logging
las convierte en series de tiempo. Además, `/api/health` muestra el gasto del día acumulado en Redis.

## SLO
Creados en Cloud Monitoring → Servicios → "Canasta Justa (Cloud Run)":

| SLO | Meta | Ventana | Indicador |
|---|---|---|---|
| Disponibilidad | **99 %** de peticiones sin error 5xx | 28 días | `request_count`, malas = `response_code_class=5xx` |
| Latencia | **95 %** de peticiones bajo **1 s** | 28 días | `request_latencies` entre 0 y 1.000 ms |
| Agente (en el panel) | p95 de un mensaje **< 15 s** | — | `cj_ia_latencia_s` con evento `agente` |

Medido el 20-12-2026: cotizar tarda 0,2 s; el agente, 5 a 7,5 s por mensaje (mediana 6,8 s en los 12 casos tras ampliar el catálogo); una
pregunta a la base de conocimiento, 1,7 s; leer una foto, 2,8 s. **Ojo:** el SLO de 1 s cuenta todas las peticiones,
incluidas las del agente, que tardan más. Se cumple mientras las llamadas a la IA sean menos del 5 % del tráfico; si
no, conviene separar el SLO por ruta.

**Presupuesto de error:** 1 % de 28 días ≈ 6,7 horas. Si se gasta más de la mitad, se congelan los cambios que no
sean arreglos y se revisa el panel de errores.

## Prueba de carga corta (20-12-2026)
300 peticiones a `/api/cotizar` (lista de 8 productos, sin IA), 20 a la vez, desde un notebook en Santiago:

| Resultado | Valor |
|---|---|
| Éxito | **300/300** respuestas 200, 0 errores |
| Rendimiento | 22,5 peticiones por segundo (13,3 s en total) |
| Latencia | p50 0,88 s · p95 **1,06 s** · máximo 1,20 s |

**Lectura:** con 20 personas a la vez la disponibilidad aguanta, pero la latencia p95 queda **justo sobre el SLO de
1 s** (sin carga cotizar tarda 0,2 s). Con 1 CPU, cada cotización compite por el procesador. Opciones si el
tráfico real se acerca a esto: subir `--concurrency` / `--max-instances`, o guardar en memoria el emparejamiento de
las líneas más comunes. Para el uso esperado (pocas personas a la vez) no se cambia nada, pero queda anotado.
La prueba de carga no se hizo sobre el agente para no gastar la clave del profesor.

## Costos
Precios oficiales leídos el 20-12-2026 (`config/modelos.json`, developers.openai.com/api/docs/pricing).
Costos **medidos** con las pruebas de `eval/`:

| Acción | Modelo | Costo medido | Fuente |
|---|---|---|---|
| Un mensaje al agente (con herramientas y evaluador) | gpt-6-luna | US$0,00055 | `eval/resultados_agente.json` (14 mensajes) |
| Una pregunta a la base de conocimiento | gpt-6-luna + text-embedding-3-small | US$0,00019 | `eval/resultados_rag.json` |
| Leer una foto | gpt-6-luna | US$0,00014 | `eval/resultados_fotos_none.json` |
| Cotizar | sin IA | US$0 | — |
| Reconstruir el índice del RAG (22 fichas) | text-embedding-3-small | US$0,0008 | `scripts/construir_indice.py` |
| 3 imágenes de identidad (una vez) | gpt-image-2 | US$0,148 | `assets/imagenes.json` |

**Costo por conversación** (supuesto: 4 mensajes al agente + 1 foto + 1 pregunta):
4 × 0,00055 + 0,00014 + 0,00019 ≈ **US$0,0025**, es decir, unas 390 conversaciones por dólar
(medido de nuevo tras ampliar el catálogo a 150 productos; antes era US$0,0024).

**Costo por mes:**

| Escenario | Conversaciones/mes | IA | Cloud Run | Redis (Upstash) | Total |
|---|---|---|---|---|---|
| Curso y demo | 100 | US$0,25 | ≈ US$0 (min 0, se apaga sin tráfico) | plan gratuito | **≈ US$0,25** |
| 30 familias, 2 compras por semana, 4 conversaciones cada una | 1.000 | US$2,54 | ≈ US$0–1 | plan gratuito | **≈ US$3** |
| Máximo posible de IA por el tope diario | — | US$0,50 × 30 = **US$15** | | | tope duro |

Cloud Run cobra solo mientras atiende (CPU asignada durante la petición, 512 MiB, máximo 2 instancias).
Los valores "≈" de Cloud Run y Upstash se basan en sus niveles gratuitos y **no están verificados contra una
factura**: revisar en Facturación de Google Cloud y en la consola de Upstash al final del mes.

## Frenos de gasto (la clave es de un tercero y la web es pública)
1. **Tope diario de IA:** `TOPE_DIARIO_USD=0.50`. El gasto se acumula en Redis (compartido por las instancias);
   al pasarlo, la IA responde 503 hasta el día siguiente y el comparador sigue funcionando.
2. **Límite por persona:** `LIMITE_POR_HORA=30` mensajes por IP por hora (429).
3. **Cloud Run:** min 0 y max 2 instancias, 512 MiB.
4. **Presupuesto de Google Cloud:** **pendiente de verificar por el dueño de la cuenta** en Facturación →
   Presupuestos y alertas (se recomienda uno de US$10 con alertas al 50 %, 90 % y 100 %). La API de presupuestos no
   está activada en el proyecto, así que no se pudo revisar desde la terminal.

## Secretos
Solo en Secret Manager: `openai-api-key` y `redis-url`. Cloud Run los recibe como variables de entorno
(`--set-secrets`); la cuenta de servicio de Cloud Run tiene solo `secretAccessor` sobre esos dos secretos.
Ningún secreto está en el repositorio, en la imagen Docker (`.dockerignore`) ni en la app móvil.

**Incidente del 20-12-2026:** al guardar la dirección de Redis se pegó por error como versión 2 de
`openai-api-key` y el agente respondió 502. Se detectó probando la API en la nube, se copió la versión 1 (la
clave correcta) como versión 3 y se **desactivó** la versión 2. Lección: revisar en qué secreto se está antes de
pegar, y probar después de cada cambio de secretos.
