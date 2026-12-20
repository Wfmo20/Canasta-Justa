# Identidad de Canasta Justa

![Portada](../assets/portada.png)

## Marca
- **Nombre:** Canasta Justa. "Justa" en los dos sentidos: el precio justo y la lista exacta que necesitas.
- **Lema:** *Tu lista, al mejor precio de Santiago.*
- **Promesa:** comparar de verdad (mismo producto, mismo tamaño), con la fuente de cada precio a la vista.

## Voz y tono
| Sí | No |
|---|---|
| Tuteo, español de Chile ("palta", "lefersa", "confort") | Tecnicismos ("SKU", "embedding", "matching") |
| Cifras exactas con su fuente ("$2.990 en Tottus, 20-12-2026") | Promesas sin respaldo ("¡el más barato garantizado!") |
| Decir lo que no sabemos ("despacho estimado") | Emojis o mayúsculas para vender |
| Máximo 3 líneas por respuesta del asistente | Párrafos largos |

## Paleta
Los colores viven como tokens en `frontend/src/estilos.css`. Contraste medido con la fórmula WCAG 2.1:
todas las combinaciones de texto cumplen **AA (≥ 4,5:1)**.

| Token | Color | Uso | Combinación | Contraste |
|---|---|---|---|---|
| `--color-marca` | `#15803d` | Botones, pestaña activa | texto blanco encima | 5,02 |
| `--color-marca-oscuro` | `#166534` | Títulos, tienda recomendada | sobre blanco / sobre `#dcfce7` | 7,13 / 6,49 |
| `--color-marca-suave` | `#dcfce7` | Fila recomendada, fondo del ícono | — | — |
| `--color-texto` | `#1f2937` | Texto principal | sobre fondo `#f7faf8` | 13,97 |
| `--color-texto-suave` | `#4b5563` | Ayudas y notas | sobre blanco | 7,56 |
| `--color-alerta` | `#b45309` | Despacho estimado, advertencias | sobre `#fef3c7` | 4,51 |
| `--color-error` | `#b91c1c` | Errores | sobre `#fee2e2` | 5,30 |

## Tipografía y forma
- Fuente del sistema (`system-ui`): carga instantánea y se ve nativa en Android, iOS y Windows.
- Escala: 0,8 / 0,9 / 1 / 1,25 / 1,6 rem. Bordes redondeados de 10 px. Botones de al menos 44 px de alto (táctiles).

## Logo e íconos
![Logo](../assets/logo-concepto.png)

Un carro simple con un check: "ya comparamos por ti". Se recorta del centro del concepto y se exporta a
`icono-192`, `icono-512`, `apple-touch-icon` (180), `favicon` (48) y `icono-maskable-512` (dibujo al 60 % sobre
verde suave, para que Android pueda recortarlo en círculo). Script: `backend/scripts/preparar_identidad.py`.

## Imágenes generadas con IA
Generadas con **gpt-image-2** (calidad media) por `backend/scripts/generar_imagenes.py`; los prompts exactos,
tokens y costo de cada una están en `assets/imagenes.json`. Todas comparten un bloque de estilo:
*"Ilustración plana y amable, formas redondeadas, sin texto ni letras, sin logos de marcas reales. Paleta: verde
#15803d, verde claro #dcfce7, crema #f7faf8, acentos ámbar #b45309."*

| Imagen | Dónde se usa | Tokens de salida | Costo |
|---|---|---|---|
| `portada.png` (1536×1024) | README, informe y pantalla Asistente sin mensajes | 1.372 | US$0,042 |
| `lista-vacia.png` (1024×1024) | Estado vacío de Mi lista (invita a sacar foto) | 1.756 | US$0,053 |
| `logo-concepto.png` (1024×1024) | Logo, íconos de la app y favicon | 1.756 | US$0,053 |
| **Total** | | | **US$0,148** |

En la web se usan versiones WEBP livianas (24 KB y 10 KB en vez de 1,6 MB y 0,9 MB).

### Revisión humana de las imágenes
- **Portada:** el pan parece baguette y no marraqueta, como pedía el prompt. Se acepta porque se reconoce como
  pan y no confunde; queda anotado como mejora. Al fondo aparecen el cerro San Cristóbal y la torre Costanera
  (lugares públicos, sin marcas). No hay textos inventados ni logos de supermercados reales.
- **Lista vacía:** cumple; los renglones no tienen texto legible, tal como se pidió.
- **Logo:** pedimos una canasta y salió un carro. Se acepta porque se reconoce a 48 px y el check calza con la
  promesa; reemplaza al ícono provisorio que se dibujaba con código.
