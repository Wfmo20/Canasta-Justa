---
titulo: Cómo se leen los precios de las tiendas
tienda: general
fuente: https://github.com/Wfmo20/Canasta-Justa/blob/main/backend/canasta/lectores.py
leido_en: 2026-12-20
---
# Cómo se leen los precios de las tiendas

## De dónde salen los precios
Los precios se leen de las páginas públicas de búsqueda de cada tienda, las mismas que ve cualquier persona. No se
usan cuentas, contraseñas ni accesos privados.

## Reglas de lectura
- Se respeta el archivo robots.txt de cada tienda: si una ruta está prohibida, no se lee.
- Máximo una petición cada 2 segundos por tienda, con un nombre de programa honesto.
- Nada de proxies, cambio de IP ni resolución de captchas. Si una tienda bloquea o pide captcha, se marca como
  "no disponible hoy" y se sigue con las demás.

## Fecha de los precios
El catálogo vigente se leyó el 20 de diciembre de 2026: 40 productos en 4 tiendas, en 87 segundos y sin errores.
Los precios son de referencia y pueden variar por comuna, sucursal o día.
