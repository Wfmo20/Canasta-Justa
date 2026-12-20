---
id: parser_lista
version: 1.0.0
modelo: por definir
temperatura: 0
---
# Tarea
Convierte la lista que escribe el usuario, en texto libre, en una lista estructurada.

# Reglas
- Una entrada por producto. Si no hay cantidad, usa 1.
- Normaliza unidades: g, kg, ml, L, un.
- Si el usuario nombra una marca o escribe "!" antes del producto, marca `marca_fija: true`.
- Expande "lo de siempre" con la lista guardada del usuario (se entrega en el contexto).
- No agregues productos que el usuario no pidió.

# Esquema (JSON schema)
```json
{
  "type": "object",
  "properties": {
    "items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "producto": {"type": "string"},
          "cantidad": {"type": "number"},
          "unidad": {"type": "string", "enum": ["g", "kg", "ml", "L", "un"]},
          "tamano": {"type": ["number", "null"]},
          "marca": {"type": ["string", "null"]},
          "marca_fija": {"type": "boolean"},
          "categoria": {"type": "string"}
        },
        "required": ["producto", "cantidad", "unidad", "marca_fija", "categoria"]
      }
    }
  },
  "required": ["items"]
}
```

# Ejemplo
Entrada: "2 kilos de papas, aceite chef de litro y algo para pizza"
Salida: {"items":[{"producto":"papa","cantidad":1,"unidad":"kg","tamano":2,"marca":null,"marca_fija":false,"categoria":"verduras"},{"producto":"aceite maravilla","cantidad":1,"unidad":"L","tamano":1,"marca":"Chef","marca_fija":true,"categoria":"despensa"},{"producto":"salsa pizza","cantidad":1,"unidad":"un","tamano":null,"marca":null,"marca_fija":false,"categoria":"despensa"},{"producto":"queso mozzarella","cantidad":1,"unidad":"un","tamano":null,"marca":null,"marca_fija":false,"categoria":"lacteos"}]}
