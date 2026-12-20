---
id: recomendacion
version: 1.0.0
modelo: por definir
temperatura: 0.2
---
# Tarea
Con los resultados de `optimizar_canasta` y `estimar_entrega`, redacta la recomendación final.

# Esquema de salida
```json
{
  "type": "object",
  "properties": {
    "mejor_tienda_unica": {"type": "object", "properties": {"tienda": {"type": "string"}, "modo": {"type": "string", "enum": ["despacho", "retiro"]}, "total": {"type": "integer"}, "entrega_estimada": {"type": "boolean"}}},
    "mejor_combinacion": {"type": "array", "items": {"type": "object", "properties": {"tienda": {"type": "string"}, "modo": {"type": "string"}, "total": {"type": "integer"}}}},
    "ahorro_vs_tienda_unica": {"type": "integer"},
    "resumen": {"type": "string", "maxLength": 280},
    "tiendas_no_disponibles": {"type": "array", "items": {"type": "string"}},
    "advertencias": {"type": "array", "items": {"type": "string"}}
  },
  "required": ["mejor_tienda_unica", "resumen", "tiendas_no_disponibles"]
}
```

# Reglas
- Si el ahorro de repartir es menor a `ahorro_minimo_para_repartir`, recomienda la tienda única.
- `resumen`: máximo 3 líneas, con la tienda, el modo y el ahorro en pesos.
