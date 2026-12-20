---
titulo: Niveles de confianza y productos no encontrados
tienda: general
fuente: https://github.com/Wfmo20/Canasta-Justa/blob/main/backend/canasta/emparejador.py
leido_en: 2026-12-20
---
# Niveles de confianza y productos no encontrados

## Confianza
Cada producto elegido trae un nivel de confianza:
- Alta: coinciden todas las palabras y el tamaño es parecido al pedido.
- Media: coinciden todas las palabras pero el tamaño es distinto, o coincide el tamaño pero no todas las palabras.
- Baja: el parecido es parcial. Revisa el producto antes de comprar.
En la tabla de Resultado, los productos con confianza media o baja llevan un signo "?".

## No encontrado
Si ningún resultado de una tienda se parece a lo pedido, la app muestra "no encontrado". Nunca inventa un precio.
Por ejemplo, en la prueba del 20 de diciembre de 2026, "queso romano 80 g" solo se encontró en Tottus.
