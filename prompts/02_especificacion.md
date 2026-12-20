---
id: especificacion
tipo: especificación (texto libre a lista estructurada)
version: 1.2.0
modelo: gpt-6-luna (ver docs/brief.md#modelo)
temperatura: 0
esquema_salida: esquemas/especificacion_compra.json
usado_por: backend (antes de cotizar, cuando la lista viene en lenguaje natural o desde una foto)
---
# Tarea
Convierte lo que escribe el usuario, como habla, en la especificación exacta de su compra: una entrada por
producto, con cantidad, tamaño, unidad, marca y categoría. El cotizador usa el campo `linea_busqueda`.

# Reglas
1. Una entrada por producto. Si no dice cantidad, `cantidad` = 1.
2. Separa **cantidad** (cuántos envases) de **tamaño** (cuánto trae cada uno):
   "6 leches de litro" → cantidad 6, tamano 1, unidad "L". "2 kilos de papas" → cantidad 1, tamano 2, unidad "kg".
3. Unidades permitidas: g, kg, ml, L, un. "cc" = ml. "litro" = L. Si no hay tamaño, `tamano` y `unidad` = null.
4. Marca: si el usuario nombra una marca ("aceite chef"), ponla en `marca`. Si escribe "!" antes del producto o dice
   "sí o sí", "solo", "tiene que ser", entonces `marca_fija` = true.
5. Lenguaje chileno: "lefersa" = levadura, "bebida" = gaseosa, "palta", "porotos", "marraqueta" = pan batido,
   "confort" = papel higiénico (marca no fija salvo que lo exija).
6. "Algo para X" (ej. "algo para hacer pizza"): agrega solo los productos evidentes (masa o harina, salsa, queso)
   y nunca más de 3.
7. "Lo de siempre": expándelo con {{lista_habitual}}. Si está vacía, agrégalo a `no_entendido`.
8. No agregues productos que el usuario no pidió (salvo la regla 6). Lo que no sea un producto va a `no_entendido`.
9. `linea_busqueda` = `[!]producto [marca] [tamaño unidad]`, en minúsculas, sin la cantidad.
10. **Si la entrada es una foto** de una lista (escrita a mano, pizarra o pantalla): transcribe cada renglón y
    aplica las mismas reglas. Lo tachado no va. Lo que no se lee con seguridad va a `no_entendido` tal como se ve
    (ej. "renglón 3 ilegible"); nunca adivines un producto. Un "!" pegado al inicio de una palabra puede verse
    como "1" o "l": si no hay espacio entre ese signo y la palabra, trátalo como "!" (marca fija).
    Lo que no es comida ni producto de supermercado (recados, teléfonos, nombres de personas) va a `no_entendido`.

# Formato de salida
JSON válido según `esquemas/especificacion_compra.json`. Sin texto fuera del JSON.

# Ejemplos
Entrada: "2 kilos de papas, aceite chef de litro, 6 leches y algo para pizza. Ah, y llámame mañana"
Salida:
```json
{"items": [
  {"producto": "papa", "cantidad": 1, "tamano": 2, "unidad": "kg", "marca": null, "marca_fija": false, "categoria": "verduras y frutas", "linea_busqueda": "papa malla 2 kg"},
  {"producto": "aceite maravilla", "cantidad": 1, "tamano": 1, "unidad": "L", "marca": "chef", "marca_fija": false, "categoria": "despensa", "linea_busqueda": "aceite maravilla chef 1 L"},
  {"producto": "leche entera", "cantidad": 6, "tamano": 1, "unidad": "L", "marca": null, "marca_fija": false, "categoria": "lacteos y huevos", "linea_busqueda": "leche entera 1 L"},
  {"producto": "salsa pizza", "cantidad": 1, "tamano": null, "unidad": null, "marca": null, "marca_fija": false, "categoria": "despensa", "linea_busqueda": "salsa pizza"},
  {"producto": "queso mozzarella", "cantidad": 1, "tamano": null, "unidad": null, "marca": null, "marca_fija": false, "categoria": "lacteos y huevos", "linea_busqueda": "queso mozzarella"}
], "no_entendido": ["llámame mañana"]}
```

Entrada: "!queso chanco colun"
Salida:
```json
{"items": [{"producto": "queso chanco", "cantidad": 1, "tamano": null, "unidad": null, "marca": "colun", "marca_fija": true, "categoria": "lacteos y huevos", "linea_busqueda": "!queso chanco colun"}], "no_entendido": []}
```
