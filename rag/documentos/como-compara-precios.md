---
titulo: Cómo compara precios Canasta Justa
tienda: general
fuente: https://github.com/Wfmo20/Canasta-Justa/blob/main/backend/canasta/emparejador.py
leido_en: 2026-12-20
---
# Cómo compara precios Canasta Justa

## Precio por unidad de medida
La app no compara envases: compara el precio por kilo, por litro o por unidad. Un pan de molde de 700 g a $1.790
cuesta $2.557 por kilo y le gana a uno de 500 g a $1.490, que cuesta $2.980 por kilo, aunque el envase sea más caro.

## Cómo elige el producto en cada tienda
Para cada línea de tu lista, la app toma hasta 10 resultados de la búsqueda de cada tienda y aplica 4 reglas:
1. El producto tiene que ser lo pedido, no solo nombrarlo: un "pan tostado sabor romero" no cuenta como romero.
2. Si la línea empieza con "!", se respeta la marca.
3. Si escribiste el tamaño, se prefieren envases con hasta 25 % de diferencia (para "1 L" sirven de 750 ml a 1,25 L).
4. Entre los que quedan, elige el más barato por kilo, litro o unidad.

## Total comparable
Para sumar de forma pareja, cada producto se lleva al mismo tamaño de referencia: 20 huevos a $6.990 equivalen a
$10.485 por 30 huevos. La recomendación usa solo los productos encontrados en todas las tiendas comparadas.
