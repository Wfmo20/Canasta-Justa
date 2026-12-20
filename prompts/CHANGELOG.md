# CHANGELOG de prompts

Versionado semántico por prompt: MAYOR cambia el esquema de salida, MENOR cambia reglas o ejemplos,
PARCHE corrige redacción.

## 2026-12-20 · lista desde una foto
- `02_especificacion` 1.1.0 → 1.2.0: regla 10 para fotos (renglones tachados, ilegibles a `no_entendido`, el "!"
  que el modelo leía como "1", recados fuera de la lista). Mismo esquema de salida.

## 2026-12-20 · agente
- `01_sistema` 1.1.0 → 1.2.0: nueva herramienta `ver_lista_habitual`; la confirmación de
  `guardar_lista_habitual` la hace la app con botones Confirmar/Cancelar (el modelo no puede guardar por su
  cuenta); regla 8 contra instrucciones dentro de datos; `tienda: "ninguna"` para preguntas que no son cotizar.
- `01_sistema`: la tienda recomendada es siempre la de `cotizar_lista` (no la recalcula el modelo).
- `06_evaluacion` 1.0.0 → 1.1.0: el juez acepta la recomendación del cotizador y la regla de ±25 % de tamaño.
  En la primera prueba rechazó un aceite de 900 ml pedido como 1 L y forzó una corrección equivocada.

## 2026-12-20 · base de conocimiento
- Nuevo `07_conocimiento` v1.0.0: responde solo con los fragmentos recuperados del RAG, con citas
  (documento, sección, fuente y fecha) y `sabe: false` cuando no alcanza. Esquema `esquemas/respuesta_conocimiento.json`.

## 2026-12-20 · modelo elegido
- Encabezado `modelo` de los prompts: `gpt-6-luna`, elegido con la prueba comparativa
  (`eval/benchmark_modelos.json`, ver `docs/brief.md#modelo`). Sin cambios en reglas ni esquemas.

## 2026-12-20 · librería completa (6 prompts + 5 esquemas)
- Renombrados a los 6 tipos de la pauta: `01_sistema`, `02_especificacion`, `03_contenido`, `04_interfaz`,
  `05_codigo`, `06_evaluacion`.
- Esquemas JSON separados en `esquemas/` para que el backend los use directamente (salida estructurada).
- `sistema` 1.0.0 → **1.1.0**: herramientas reales del agente (`cotizar_lista`, `buscar_producto`,
  `consultar_conocimiento`, `guardar_lista_habitual` con confirmación), regla de citas y "no lo sé".
- `especificacion` (antes `parser_lista`) 1.0.0 → **1.1.0**: separa cantidad de tamaño, agrega `linea_busqueda`
  y `no_entendido`, sinónimos chilenos y límite de 3 productos para "algo para X".
- `contenido` (antes `recomendacion`) 1.0.0 → **1.1.0**: el esquema pasa a `recomendacion.json` con `citas`;
  se suma la parte B para redactar fichas del RAG.
- `interfaz` **1.0.0**: nuevo. Especificación de pantallas con los 4 estados y accesibilidad.
- `codigo` **1.0.0**: nuevo. Reglas para el agente de programación (rama + PR, secretos, pruebas).
- `evaluacion` **1.0.0**: nuevo. El modelo como juez, con 6 criterios y regla de aprobación.

## 1.0.0 (19-12-2026)
- `01_sistema_asistente`: personalidad y límites del asistente.
- `02_parser_lista`: texto libre a lista estructurada con JSON schema.
- `03_recomendacion`: recomendación final con JSON schema.
