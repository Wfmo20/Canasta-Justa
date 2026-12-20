# Cotizador del supermercado (Santiago) · "Canasta Justa"

También es el proyecto para la tarea final del curso Vibe Coding (UAI · AI Context & Vibe Engineering): una app con IA, web y móvil, publicada. Ver `VIBE_CODING.md`.

Proyecto preparado el 19 de diciembre de 2026 para que Claude Code lo construya.

**Qué hace:** pegas tu lista de compras y el programa te dice dónde sale más barata en Santiago:
- la tienda más barata para comprar todo junto, con el despacho estimado incluido;
- la mejor combinación repartiendo la compra entre tiendas, con lo que ahorras;
- si conviene despacho a domicilio o retiro en tienda, y en qué local retirar.

Cada usuario ingresa su comuna y dirección en la página, así que sirve para cualquier persona de Santiago.

**Tiendas incluidas:** Jumbo, Santa Isabel, Tottus y aCuenta.
**Tiendas que quedan fuera:** Lider (bloquea la lectura automática con una fila virtual), Unimarc, Alvi y Mercado Libre (rechazaron la lectura en la prueba del 19 de diciembre).

## Archivos
| Archivo | Qué es |
|---|---|
| `PROMPT_CLAUDE_CODE.md` | El mensaje para pegar en Claude Code |
| `VIBE_CODING.md` | Qué pide el curso y qué parte del proyecto lo cumple |
| `ficha_app.json` | Ficha de la app (nombre, público, pantallas, fuentes RAG, riesgos) |
| `prompts/` | Librería de prompts versionada v1.0.0 + CHANGELOG |
| `SPEC.md` | La especificación completa |
| `config/tiendas.json` | Tiendas, cómo se leen y si están activas |
| `config/despacho.json` | Costos de despacho y de retiro por tienda (valores de ejemplo, para completar) |
| `config/ubicacion.example.json` | Ubicación de ejemplo, se puede subir al repositorio |
| `config/ubicacion.local.json` | Tu dirección (Santiago Centro). Está en `.gitignore`: no se sube al repositorio |
| `.gitignore` | Evita subir tu dirección y archivos temporales |
| `data/lista_prueba.csv` | Lista borrador de 40 productos, sacada de tus boletas de Lider |

## Cómo usarlo
1. Completa `config/despacho.json`: por tienda, el costo de despacho, el monto desde el que es gratis y el costo de retiro (lo ves en el carro de cada tienda con tu dirección). Si no lo completas, el programa usa los valores de ejemplo y lo marca como estimado.
2. Copia esta carpeta a un repositorio nuevo de GitHub (o a una carpeta en tu computador). Si el repositorio va a ser público, revisa que `config/ubicacion.local.json` no se haya subido.
3. Abre Claude Code en esa carpeta y pega el contenido de `PROMPT_CLAUDE_CODE.md`.
4. El despliegue en Render lo hace Claude Code solo cuando tú se lo digas.
