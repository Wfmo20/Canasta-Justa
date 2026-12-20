# Brief de producto · Canasta Justa

**Versión:** 1.0 · 20-12-2026 · **App:** https://canasta-justa-111149739894.us-east1.run.app

> Escribes tu lista del supermercado como hablas y la app te dice dónde sale más barata en Santiago,
> cuánto ahorras y de dónde sale cada precio.

## 1. Problema
Comparar la compra del mes entre supermercados es lento y casi nadie lo hace. Cada tienda tiene su buscador,
los tamaños cambian ("900 ml" contra "1 L") y el despacho puede dar vuelta cuál es la opción más barata. Además,
el precio del mismo producto varía bastante de una tienda a otra.

**Evidencia (catálogo leído el 20-12-2026, 40 productos de una compra real):**
- El mismo aceite Chef 1 L cuesta $2.990 en Tottus, $3.090 en Jumbo, $3.150 en aCuenta y $3.190 en Santa Isabel.
- Para 31 productos encontrados en las 4 tiendas, la diferencia entre la más barata (aCuenta, $78.443) y
  la más cara (Jumbo, $89.281) es de **$10.838 por compra, 12 %**, antes de despacho.
- Hacer esta comparación a mano toma más de una hora (40 productos × 4 tiendas = 160 búsquedas).

## 2. Usuario
**Principal:** personas y familias de la Región Metropolitana que hacen una compra grande al mes, en línea o en
tienda, y quieren gastar menos sin perder horas comparando.

**Persona de referencia:** Carolina, 38 años, Maipú. Compra una vez al mes desde el celular, en la noche. Le
importa el total y no quiere equivocarse de producto (tamaño o marca). Desconfía de las apps que "inventan"
ofertas: quiere ver de dónde sale el precio.

**Fuera del público objetivo (v1):** regiones distintas a la RM, compras mayoristas y restaurantes.

## 3. Propuesta de valor
1. **Rápido:** pega o dicta la lista y en segundos ves la tienda más barata.
2. **Justo:** compara por kilo, litro o unidad, no por envase.
3. **Confiable:** cada precio lleva su tamaño, su link a la tienda y la fecha de lectura. Lo estimado se marca
   como estimado, y lo que no se encuentra se dice: nunca se inventa un precio.

## 4. Las 4 pantallas
| # | Pantalla | Qué hace el usuario | Estados |
|---|---|---|---|
| 1 | **Mi lista** | Escribe la lista como habla (cantidad al inicio, `!` para marca fija) o carga un ejemplo | vacío · listo para cotizar |
| 2 | **Resultado** | Ve la tienda recomendada, el ahorro, los totales con despacho y la tabla por producto; descarga CSV | vacío · cargando (streaming) · error · éxito |
| 3 | **Detalle** | Revisa qué producto se eligió en cada tienda, por qué, su tamaño y el link a la fuente | vacío · éxito · no encontrado |
| 4 | **Ajustes** | Elige comuna, tiendas a comparar y Jumbo Prime; todo queda solo en su dispositivo | normal |

## 5. Alcance
**Incluido (v1):** Jumbo, Santa Isabel, Tottus y aCuenta; catálogo leído de las páginas públicas respetando
robots.txt; tienda única más barata con despacho estimado; web PWA y app móvil Expo; agente que responde
preguntas sobre condiciones de despacho y retiro con citas (RAG); lista desde una foto (multimodal).

**Fuera de alcance:** comprar o agregar al carro, iniciar sesión en las tiendas, Lider (su robots.txt no permite
la lectura automática y la app lo respeta), Unimarc, Alvi y Mercado Libre, y precios en vivo minuto a minuto
(v2: lectura programada una vez al día).

## 6. Métricas de éxito
| Métrica | Meta | Cómo se mide |
|---|---|---|
| Productos bien emparejados | ≥ 85 % de las celdas con confianza alta o media correctas | revisión manual de la lista de prueba |
| Tiempo hasta el resultado | < 3 s para 40 productos (p95) | logs de Cloud Run |
| Respuestas del agente aprobadas por el evaluador | ≥ 9 de 12 casos | `eval/casos_agente.json` |
| Preguntas del RAG correctas y con cita | ≥ 8 de 10 | `eval/preguntas_rag.csv` |
| Costo del modelo por conversación | < US$0,01 | registro de tokens (ver `docs/operacion.md`) |

## 7. Riesgos y cómo se manejan
| Riesgo | Mitigación |
|---|---|
| Las tiendas cambian su página o bloquean la lectura | Catálogo con fecha; si una tienda falla, se marca "no disponible hoy" y se sigue; sin saltar bloqueos |
| El modelo inventa precios | Solo puede citar precios devueltos por las herramientas; un evaluador revisa cada respuesta |
| Producto equivocado (otro tamaño o marca) | Emparejador con reglas + tamaño visible + nivel de confianza + link a la fuente |
| Datos personales | La dirección queda en el dispositivo; nunca en el servidor ni en el repositorio |
| Gasto en la nube o en el modelo | Cloud Run con mínimo 0 instancias y máximo 2; tope de gasto en la API del modelo |

## 7b. Arquitectura (resumen)
Navegador o app Expo → **Cloud Run** (FastAPI + web React compilada) → catálogo JSON con fecha · base de
conocimiento (RAG) · modelo de lenguaje (agente y evaluador) · Redis (memoria de sesión). Claves en Secret Manager.

## 8. Modelo
<a id="modelo"></a>
**Elegido: `gpt-6-luna` (OpenAI)** para la especificación de la lista, el agente y el evaluador.

**Cómo se eligió.** Se corrió el prompt `02_especificacion` v1.1.0 con los mismos **10 casos** de
`eval/casos_especificacion.json` (listas escritas como habla la gente, con chilenismos como "confort", "lefersa",
"sí o sí", "lo de siempre" y "algo para hacer completos"), **2 veces cada uno**, en 4 modelos, con salida estructurada
estricta. Script: `backend/scripts/benchmark_modelos.py`. Resultados completos: `eval/benchmark_modelos.json`.
Precios oficiales leídos el 20-12-2026 en developers.openai.com/api/docs/pricing (`config/modelos.json`).

| Modelo | Aciertos | JSON válido | Latencia mediana | Latencia p95 | Tokens entrada / salida | US$ por lista |
|---|---|---|---|---|---|---|
| **gpt-6-luna** | **20/20** | 20/20 | 2,29 s | 3,51 s | 1.265 / 245 | **0,000142** |
| gpt-4o-mini | 10/20 | 20/20 | 1,92 s | 2,29 s | 1.269 / 118 | 0,000183 |
| gpt-5.4-nano | 13/20 | 20/20 | 1,49 s | 1,91 s | 1.265 / 114 | 0,000395 |
| gpt-6.1-terra | 20/20 | 20/20 | 3,22 s | 3,89 s | 1.265 / 160 | 0,000933 |

**Justificación.**
- **Calidad:** `gpt-6-luna` y `gpt-6.1-terra` aciertan los 20 intentos. Los otros dos fallan en lo que más importa
  aquí: confunden cantidad con tamaño ("una docena de huevos" → 12 envases), inventan productos con "lo de siempre"
  o, en "algo para hacer completos", agregan palta y porotos pero olvidan las vienesas.
- **Costo:** con la misma calidad, `gpt-6-luna` cuesta **6,6 veces menos** que `gpt-6.1-terra`
  (US$0,000142 contra US$0,000933 por lista) y es el más barato de los cuatro.
- **Latencia:** 2,3 s de mediana, 0,9 s más rápido que `gpt-6.1-terra`. Es más lento que `gpt-5.4-nano` (1,5 s),
  pero ese modelo falla 7 de 20 casos. La espera se compensa en la interfaz con el resultado en streaming.

**Limitaciones de la prueba.** Son solo 10 casos escritos por el equipo, y algunas respuestas esperadas son
convenciones de la app: por ejemplo, "huevos (30)" se interpreta como 1 bandeja de 30 unidades, no como 30 envases.
Cada vez que cambie el prompt (ver `prompts/CHANGELOG.md`) se vuelve a correr la prueba.

**Plan B:** si `gpt-6-luna` no está disponible, se usa `gpt-6.1-terra` (misma calidad, más caro). El nombre del modelo
va en la variable de entorno `MODELO`, así que se cambia sin tocar el código.

## 9. Librería de prompts
Ver `prompts/` (6 prompts versionados + `esquemas/` con la salida estructurada de cada uno + `CHANGELOG.md`).
