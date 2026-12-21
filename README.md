# Canasta Justa

**Tu lista de supermercado, al mejor precio de Santiago.** Escribes (o le sacas una foto a) tu lista y la app te dice
en cuál de cuatro supermercados online te sale más barata, con el despacho estimado incluido y el detalle de cada
producto. Un asistente responde preguntas, cita sus fuentes y guarda tu "lista de siempre" solo si lo confirmas.

Tarea final individual · Certificado AI Context & Vibe Engineering 2026 (UAI).

## Enlaces
| Qué | Dónde |
|---|---|
| Web pública (PWA instalable) | https://canasta-justa-111149739894.us-east1.run.app |
| Salud del backend | https://canasta-justa-111149739894.us-east1.run.app/api/health |
| App Android (APK) | https://expo.dev/artifacts/eas/57wjQej1vHBibhtQss13mnetaF89w93P-UHJIByy4MQ.apk |
| Build en Expo | https://expo.dev/accounts/wfmo/projects/canasta-justa/builds/a22ed693-edc6-42c7-a5f2-838dbaf55df5 |
| Hoja para probar (QR del APK y de la web + tareas) | `docs/hoja_prueba.pdf` |
| Panel de operación | Cloud Monitoring → Paneles → "Canasta Justa · operación" (definición en `ops/dashboard.json`) |
| Informe (PDF, 2 páginas; máximo 4) | `docs/informe.pdf` |
| Video demo (3 min) | _por agregar después de grabarlo_ (guion en `docs/guion_video.md`) |

<img src="docs/qr-apk.png" alt="QR para descargar el APK" width="160"> <img src="docs/qr-web.png" alt="QR de la web" width="160">

## Cómo funciona
```
 Web (React + PWA) ─┐                          ┌─ catálogo de precios (JSON leído el 20-12-2026)
                    ├─► API FastAPI en Cloud Run ┼─ RAG: 22 fichas → 202 trozos con embeddings
 App Expo (Android) ┘     (min 0 · max 2)       ├─ OpenAI gpt-6-luna (texto, herramientas, visión)
                                                ├─ Redis (Upstash): memoria, gasto diario, límites
                                                └─ Secret Manager: clave del modelo y URL de Redis
```
- **Cotizar** (`/api/cotizar`, `/api/cotizar/stream`): sin IA. Empareja cada línea de la lista con productos de
  Jumbo, Santa Isabel, Tottus y aCuenta, lleva todo al mismo tamaño y suma el despacho estimado.
- **Asistente** (`/api/agente`): 5 herramientas (cotizar_lista, buscar_producto, consultar_conocimiento,
  ver_lista_habitual, guardar_lista_habitual). Guardar solo **propone**: lo escribe el botón Confirmar
  (`/api/agente/confirmar`). Un evaluador (prompt 06) revisa cada respuesta y pide una corrección si falla.
- **Base de conocimiento** (`/api/preguntar`): RAG con citas; descarta citas que no vienen de lo recuperado.
- **Foto de la lista** (`/api/foto-lista`): visión → lista para revisar antes de usarla.

Tiendas fuera: **Lider** (su robots.txt lo prohíbe y usa fila virtual), Unimarc, Alvi y Mercado Libre (rechazaron la
lectura el 19-12-2026). No se usan proxies ni se evitan captchas.

## Carpetas
| Carpeta | Qué hay |
|---|---|
| `prompts/` | 7 prompts versionados con front matter, esquemas JSON y `CHANGELOG.md` |
| `rag/` | 22 fichas (`documentos/`), índice de embeddings y cómo se construye |
| `backend/` | API, agente, RAG, foto, cotizador; 53 pruebas (`uv run pytest`) y scripts de evaluación |
| `frontend/` | Web React 19 + Vite + PWA: Mi lista, Resultado, Detalle, Asistente, Ajustes |
| `mobile/` | App Expo SDK 58 con las mismas pantallas y el mismo backend |
| `docs/` | brief, identidad, vibe, prueba con usuarios, operación, informe |
| `eval/` | casos y resultados de modelos, RAG, agente y fotos |
| `ops/` | panel de Cloud Monitoring |
| `assets/` | logo e imágenes generadas (con su costo en `imagenes.json`) |

## Resultados medidos (20-12-2026)
| Prueba | Resultado | Archivo |
|---|---|---|
| Elección de modelo (20 listas × 4 modelos) | gpt-6-luna 20/20, 2,3 s, US$0,00014 por lista | `eval/benchmark_modelos.json` |
| RAG (10 preguntas) | **10/10** con citas, 1,65 s | `eval/resultados_rag.json` |
| Agente (12 casos) | **12/12**; el evaluador aprobó 9 y corrigió 3 | `eval/resultados_agente.json` |
| Foto de la lista (3 fotos sintéticas) | 3/3, 2,8 s, US$0,00014 por foto | `eval/resultados_fotos_none.json` |
| Pruebas automáticas | 53 pasan; ruff limpio; CI en cada pull request | `.github/workflows/ci.yml` |
| Costo | ≈ US$0,0025 por conversación; ≈ US$3/mes con 1.000 conversaciones | `docs/operacion.md` |

## Correrlo en local
```bash
cd backend && uv sync && uv run uvicorn canasta.api:app --reload --port 8080   # OPENAI_API_KEY en el entorno
cd frontend && npm install && npm run dev
cd mobile && npm install && npx expo start
```
Sin `REDIS_URL` usa una memoria local; sin `OPENAI_API_KEY` el comparador funciona y la IA responde 503.

## Seguridad y costos
- Secretos solo en **Secret Manager** (`openai-api-key`, `redis-url`), nunca en el repositorio ni en la app móvil.
- **Tope de gasto de IA en la app:** US$0,50 por día (compartido en Redis) y 30 mensajes por hora por IP.
- Cloud Run con **min-instances 0** y máximo 2.
- La dirección personal (`config/ubicacion.local.json`) está en `.gitignore`. Fotos e imágenes de prueba son sintéticas.

## Qué hizo el agente y qué revisé yo
Construido con **Claude Code** (Claude Opus 5.5), una rama y un pull request por cambio (PR #1 a #12).

| El agente (Claude Code) | Yo (Wilfri) |
|---|---|
| Escribió el código del backend, web, app móvil, CI, Docker y scripts | Elegí el problema, el público y las tiendas; aprobé el plan de cada etapa |
| Leyó los catálogos respetando robots.txt y armó el emparejador | Decidí dejar fuera Lider en vez de saltar su bloqueo |
| Corrió el benchmark de modelos y propuso gpt-6-luna | Conseguí la clave del modelo y la guardé en Secret Manager |
| Escribió prompts, fichas del RAG, casos de prueba y evaluadores | Revisé y fusioné cada pull request en GitHub (main protegida) |
| Generó las 3 imágenes con gpt-image-2 y los íconos | Revisé la app publicada en web y móvil |
| Desplegó en Cloud Run, creó el panel y los SLO | Creé Redis (Upstash), inicié sesión en Google Cloud y Expo |
| Detectó y corrigió errores (arroz → postre, evaluador muy estricto, logs, TLS de Redis) | Probé la app y reporté lo que confundía; la prueba con 3 personas está pendiente |
| Redactó los documentos y este README | Revisé que los textos dijeran la verdad y declaré lo pendiente |

## Pendientes declarados
- **Repositorio público (la pauta pide privado):** se dejó público a propósito. Con una cuenta gratuita de GitHub,
  las reglas que protegen `main` (exigir pull request y CI) solo se aplican en repositorios públicos; al pasarlo a
  privado se perdería esa protección, que también se evalúa. El repositorio no tiene secretos ni datos personales
  (revisado el 20-12-2026) y el profesor tiene acceso como colaborador. Si se obtiene GitHub Pro (GitHub Education),
  se pasa a privado manteniendo la protección.
- **Prueba con usuarios:** protocolo listo en `docs/prueba_usuarios.md`; los resultados de las 3 personas se
  agregan al hacerla.
- **Catálogo:** el catálogo es una foto del 20-12-2026 (no precios en vivo) con **150 productos comunes** (los 40 de la lista de prueba + 110 de `data/catalogo_ampliado.csv`), no el supermercado completo; algunos emparejamientos fuera de esos 40 son flojos (ej. "plátano" → plátano frito) y se muestran con confianza baja; el despacho es estimado.
- **Jugo vs néctar** todavía se comparan como el mismo producto.
- **Retiro en tienda y compra repartida entre tiendas:** no implementados (la comuna aún no se usa).
- **iPhone:** no hay build de iOS (solo APK de Android).
- **Presupuesto de Google Cloud:** por verificar en Facturación.

## Archivos del inicio del proyecto
`PROMPT_CLAUDE_CODE.md`, `SPEC.md`, `VIBE_CODING.md` y `ficha_app.json` son la especificación del 19-12-2026 con la
que empezó el trabajo; algunas ideas de ahí (compra repartida, retiro) quedaron como pendientes.
