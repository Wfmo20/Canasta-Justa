# Prueba con usuarios

> **Estado:** protocolo listo; las 3 sesiones las hace Wilfri con personas reales (familia, amigos o compañeros
> de trabajo) y anota aquí lo que vio. No se inventan participantes ni resultados.

## Protocolo (15 minutos por persona)
- **Quiénes:** 3 personas que compren supermercado al menos una vez al mes. Se anota solo un alias y su rango de
  edad (ej. "P1, 30–40"), nunca nombre completo, RUT ni dirección.
- **Dónde:** en su propio celular, con la URL pública (o con el APK). Pantalla compartida o mirando por encima del
  hombro. Se pide pensar en voz alta.
- **Regla de oro:** no ayudar. Si se traba más de 1 minuto, se anota y se pasa a la siguiente tarea.

## Tareas
| # | Tarea (se lee tal cual) | Se cumple si… |
|---|---|---|
| T1 | "Escribe 5 cosas que compraste la última vez y averigua dónde te sale más barato." | Llega a "Te conviene" y sabe decir cuánto ahorra |
| T2 | "¿Por qué la app eligió ese producto para la leche en Tottus?" | Abre Detalle y lee el motivo o el tamaño |
| T3 | "Saca una foto a esta lista de papel y cotízala." (lista escrita a mano, sin datos personales) | Revisa lo leído y cotiza |
| T4 | "Pregúntale al asistente cuánto cuesta el ketchup en Tottus." | Recibe precio con fuente |
| T5 | "Pídele al asistente que guarde tu lista habitual y después pídele 'lo de siempre'." | Usa Confirmar y la recupera |

Después de las tareas: "Del 1 al 5, ¿qué tan fácil fue?" y "¿Qué cambiarías primero?".

## Resultados por persona
| Persona | Celular | T1 | T2 | T3 | T4 | T5 | Facilidad (1–5) | Comentario textual |
|---|---|---|---|---|---|---|---|---|
| P1 | | | | | | | | |
| P2 | | | | | | | | |
| P3 | | | | | | | | |

(✓ la cumplió sola · ≈ con dudas · ✗ no la cumplió)

## Hallazgos y corrección (5)
| # | Hallazgo (qué pasó, quiénes) | Gravedad | Corrección hecha | Pull request |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
| 5 | | | | |

## Hallazgos de la revisión propia (antes de la prueba, no cuentan como prueba con usuarios)
Encontrados usando la app durante el desarrollo; ya corregidos:
1. El marcador "más barato por unidad" confundía cuando el envase era más caro → se muestra el tamaño bajo cada precio.
2. "arroz 1 kg" terminaba en un postre de arroz con leche de 130 g → se descartan tamaños fuera de 0,5×–2× (PR #7).
3. La foto de la lista leía "!ketchup" como "1 ketchup" → regla 10 del prompt 02 y paso de revisión antes de usar la lista (PR #9).
4. Tras publicar una versión nueva, la web seguía mostrando la anterior por el service worker → se recarga sola en la segunda visita; anotado como mejora pendiente ("hay una versión nueva, toca para actualizar").
5. Jugo y néctar se comparan como el mismo producto (aCuenta salía cara por tener solo jugo de verdad) → pendiente: separar "jugo" de "néctar" en el emparejador.
