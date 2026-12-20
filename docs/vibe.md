# Brief de vibe (UX/UI)

## La sensación que buscamos
**"Una amiga ordenada que ya fue a los cuatro supermercados por ti."** Calma, cero sorpresas en la caja y nada de
letra chica. Carolina (ver `docs/brief.md`) abre la app con el celular en una mano y la lista de papel en la otra:
todo tiene que funcionar con el pulgar y en menos de un minuto.

| Queremos que se sienta | Evitamos |
|---|---|
| Confiable: cada precio dice de dónde salió y cuándo | Ofertas a gritos, rojos y contadores de urgencia |
| Simple: una decisión por pantalla | Tablas eternas sin una conclusión |
| Honesta: "despacho estimado", "no encontrado" | Totales que esconden lo que no se encontró |
| Chilena: palta, lefersa, confort, marraqueta | Jerga técnica (SKU, embedding, matching) |

## Principios
1. **La conclusión primero:** la tarjeta "Te conviene" va arriba; el detalle, después.
2. **Comparar parejo:** mismo producto y mismo tamaño; si no es igual, se dice (marca "?" y nivel de confianza).
3. **La persona decide:** nada se guarda ni se usa sin su revisión (lista leída de una foto, "lo de siempre").
4. **Cada estado tiene salida:** vacío → qué hacer; error → reintentar; cargando → qué está pasando.
5. **Accesible:** contraste AA, objetivos táctiles de 44 px o más, `aria-live` en lo que cambia, foco visible.

## Design tokens
Definidos una sola vez y usados en web (`frontend/src/estilos.css`) y móvil (`mobile/src/tema.js`).
Paleta y contrastes medidos en `docs/identidad.md`.

| Grupo | Tokens |
|---|---|
| Color | `marca #15803d`, `marca-oscuro #166534`, `marca-suave #dcfce7`, `fondo #f7faf8`, `superficie #fff`, `texto #1f2937`, `texto-suave #4b5563`, `borde #d1d5db`, `alerta #b45309` / `#fef3c7`, `error #b91c1c` / `#fee2e2` |
| Texto | xs 0,8 · s 0,9 · m 1 · l 1,25 · xl 1,6 rem; fuente del sistema |
| Espacio | 4 · 8 · 12 · 16 · 24 px |
| Forma | radio 10 px; sombra suave de 1 a 3 px; botones de 44 px (web) y 48 px (móvil) |

## Las 4 pantallas y sus estados
(Más la pantalla **Asistente**, que agrega el agente.)

| Pantalla | Vacío | Cargando | Error | Con datos |
|---|---|---|---|---|
| **Mi lista** | Ilustración + "Tu lista está vacía" + botones *Cargar lista de ejemplo* y *Sacar foto*; *Cotizar* deshabilitado | "Leyendo la foto…" / botón "Cotizando…" | Foto no válida o sin productos: mensaje con qué hacer | Contador de productos; revisión de lo leído en la foto |
| **Resultado** | "Aún no cotizas" + ir a Mi lista | Barra de avance: los productos aparecen uno a uno (streaming) | Sin conexión o servidor caído: mensaje claro + *Reintentar* | "Te conviene", tabla por tienda con despacho estimado, tabla por producto con "?" si la confianza no es alta, exportar CSV |
| **Detalle** | "Elige un producto" + volver a Resultado | — (los datos ya están) | Producto no encontrado en una tienda: "no encontrado", nunca un precio inventado | Producto elegido en cada tienda, tamaño, precio por kg/L/un, motivo y enlace a la tienda |
| **Ajustes** | Valores por defecto (4 tiendas, sin Jumbo Prime) | — | Si se desmarcan todas las tiendas, no se permite | Tiendas, comuna, Jumbo Prime y *Borrar mis datos de este dispositivo* |
| Asistente | Ilustración + 4 preguntas sugeridas | "Buscando precios y revisando la respuesta…" | Tope diario (503), límite por hora (429) o modelo caído (502), con mensaje propio | Respuesta con fuentes, revisión del evaluador y botones Confirmar / Cancelar |

## Decisiones de diseño que salieron de mirar la app funcionando
- **Tamaño bajo cada precio:** el marcador verde "más barato por unidad" confundía cuando el envase era más caro;
  ahora cada precio muestra su tamaño (ej. "$1.890 · 700 g").
- **"Arroz 1 kg" ya no muestra un postre:** si el envase es de otra unidad o menos de la mitad / más del doble de
  lo pedido, la app dice "no encontrado" en vez de un reemplazo absurdo.
- **La foto no va directo a la lista:** primero se muestra lo leído para revisarlo (el modelo leía "!ketchup" como
  "1 ketchup").
