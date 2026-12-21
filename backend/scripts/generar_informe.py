"""Genera docs/informe.pdf (máximo 4 páginas) con los números medidos en eval/ y docs/operacion.md.

  uv run --with reportlab python scripts/generar_informe.py
"""
import json
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RAIZ = Path(__file__).resolve().parents[2]
FUENTES = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", FUENTES / "arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-B", FUENTES / "arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Arial-I", FUENTES / "ariali.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-B", italic="Arial-I")

VERDE, OSCURO, SUAVE = colors.HexColor("#15803d"), colors.HexColor("#166534"), colors.HexColor("#dcfce7")
TEXTO, GRIS = colors.HexColor("#1f2937"), colors.HexColor("#4b5563")

base = ParagraphStyle("b", fontName="Arial", fontSize=9.3, leading=12.4, textColor=TEXTO,
                      alignment=TA_LEFT, spaceAfter=4)
h1 = ParagraphStyle("h1", base, fontName="Arial-B", fontSize=19, leading=23, textColor=OSCURO, spaceAfter=2)
h2 = ParagraphStyle("h2", base, fontName="Arial-B", fontSize=12.5, leading=15, textColor=OSCURO,
                    spaceBefore=8, spaceAfter=4)
sub = ParagraphStyle("s", base, textColor=GRIS, fontSize=9)
celda = ParagraphStyle("c", base, fontSize=8.4, leading=10.6, spaceAfter=0)
celdab = ParagraphStyle("cb", celda, fontName="Arial-B", textColor=colors.white)


def leer(ruta):
    return json.loads((RAIZ / ruta).read_text(encoding="utf-8"))


def tabla(filas, anchos):
    datos = [[Paragraph(str(x), celdab if i == 0 else celda) for x in f] for i, f in enumerate(filas)]
    t = Table(datos, colWidths=[a * cm for a in anchos], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VERDE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f7f4")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def caja(d, x, y, w, h, titulo, detalle, fondo=SUAVE):
    d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=fondo, strokeColor=VERDE, strokeWidth=1))
    d.add(String(x + w / 2, y + h - 14, titulo, fontName="Arial-B", fontSize=8.6, fillColor=OSCURO,
                 textAnchor="middle"))
    for i, linea in enumerate(detalle):
        d.add(String(x + w / 2, y + h - 26 - i * 10, linea, fontName="Arial", fontSize=7.4, fillColor=TEXTO,
                     textAnchor="middle"))


def flecha(d, x1, y1, x2, y2):
    d.add(Line(x1, y1, x2, y2, strokeColor=GRIS, strokeWidth=1.1))
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    p = [x2, y2, x2 - 6 * math.cos(a - 0.4), y2 - 6 * math.sin(a - 0.4), x2 - 6 * math.cos(a + 0.4),
         y2 - 6 * math.sin(a + 0.4)]
    d.add(Polygon(p, fillColor=GRIS, strokeColor=GRIS))


def diagrama():
    d = Drawing(17.5 * cm, 6.4 * cm)
    caja(d, 0, 112, 105, 52, "Web (React + PWA)", ["streaming NDJSON", "instalable"])
    caja(d, 0, 30, 105, 52, "App Expo (Android)", ["mismas pantallas", "cámara para la foto"])
    caja(d, 160, 40, 150, 120, "API FastAPI · Cloud Run", ["min 0 · max 2 · 512 MiB", "cotizador (sin IA)",
                                                             "agente: 5 herramientas", "evaluador + 1 corrección",
                                                             "RAG con citas", "foto → lista", "logs JSON → métricas"],
         fondo=colors.white)
    derecha = [("OpenAI gpt-6-luna", ["texto, herramientas, visión"]),
               ("Catálogo + RAG", ["150 productos · 22 fichas"]),
               ("Redis (Upstash)", ["memoria · tope diario"]), ("Secret Manager", ["clave · URL de Redis"])]
    for i, (t, det) in enumerate(derecha):
        y = 140 - i * 42
        caja(d, 365, y, 130, 34, t, det)
        flecha(d, 310, 100, 365, y + 17)
    flecha(d, 105, 138, 160, 112)
    flecha(d, 105, 56, 160, 88)
    caja(d, 160, 0, 150, 30, "Cloud Monitoring", ["panel · 2 SLO"])
    flecha(d, 235, 40, 235, 30)
    return d


def construir():
    bench = leer("eval/benchmark_modelos.json")["resultados"]
    rag = leer("eval/resultados_rag.json")
    ag = leer("eval/resultados_agente.json")
    foto = leer("eval/resultados_fotos_none.json")
    img = leer("assets/imagenes.json")
    costo_img = sum(x.get("costo_usd", 0) for x in img)

    h = []
    cab = Table([[Image(str(RAIZ / "mobile/assets/icon.png"), 1.6 * cm, 1.6 * cm),
                  [Paragraph("Canasta Justa", h1),
                   Paragraph("Tu lista de supermercado, al mejor precio de Santiago · Informe de la tarea final · "
                             "AI Context &amp; Vibe Engineering 2026 (UAI) · Wilfri Martínez · 20-12-2026", sub)]]],
                colWidths=[2 * cm, 15.5 * cm])
    cab.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    h += [cab, Spacer(1, 6)]

    h.append(Paragraph("1. El problema", h2))
    h.append(Paragraph(
        "Una familia de Santiago que compra online no sabe en qué supermercado le sale más barata <b>su</b> lista: "
        "comparar 30 o 40 productos en cuatro sitios toma más de una hora, los envases tienen tamaños distintos y el "
        "despacho cambia el total. Con el catálogo leído el 20-12-2026, la misma canasta de 30 productos comunes "
        "costaba <b>$76.193 en aCuenta y $88.593 en Jumbo: $12.400 (14 %) de diferencia</b>. Canasta Justa recibe la "
        "lista escrita o como foto, la empareja con productos de Jumbo, Santa Isabel, Tottus y aCuenta, lleva cada "
        "uno al mismo tamaño y dice dónde conviene, con el despacho estimado y el detalle por producto. Un asistente "
        "responde preguntas con fuentes y guarda la \"lista de siempre\" solo si la persona lo confirma.", base))
    h.append(Paragraph(
        "<b>Usuario:</b> quien hace la compra del mes desde el celular. <b>Pantallas:</b> Mi lista, Resultado, "
        "Detalle y Ajustes (más Asistente), en web y Android. <b>Fuera de alcance:</b> Lider (su robots.txt lo "
        "prohíbe y usa fila virtual; no se salta el bloqueo), comprar por la persona y precios en vivo.", base))

    h.append(Paragraph("2. Arquitectura", h2))
    h.append(diagrama())
    h.append(Paragraph(
        "Un solo contenedor sirve la web y la API (una URL https). La cotización no usa IA: es rápida, gratis y "
        "repetible. La IA se usa donde aporta: entender listas y fotos, conversar y explicar con fuentes. La clave y "
        "la URL de Redis viven en Secret Manager; la app móvil no guarda secretos.", base))

    h.append(Paragraph("3. Una decisión por sesión", h2))
    h.append(tabla([
        ["Sesión", "Decisión", "Por qué (evidencia)"],
        ["S1 · Prompts", "Modelo <b>gpt-6-luna</b> con salida JSON estricta; 7 prompts versionados",
         f"Benchmark de 20 listas: luna {bench['gpt-6-luna']['aciertos']}/20, "
         f"{bench['gpt-6-luna']['latencia_mediana_s']} s, "
         f"US${bench['gpt-6-luna']['costo_por_lista_usd']:.5f} por lista; "
         "gpt-6.1-terra también 20/20 pero 6,6 veces más caro; nano 13/20; 4o-mini 10/20"],
        ["S2 · RAG", "22 fichas propias (9 escritas, 13 desde el catálogo), trozos por sección, búsqueda por coseno + "
         "bono léxico; se borran las citas a trozos no recuperados",
         f"{rag['correctas']}/{rag['total']} preguntas correctas con cita, mediana {rag['latencia_mediana_s']} s"],
        ["S3 · Multimodal", "Foto de la lista escrita (visión) con <b>revisión antes de usarla</b>; identidad con "
         "3 imágenes de gpt-image-2", f"3/3 fotos, {foto['latencia_mediana_s']} s; el modelo leía \"!ketchup\" como "
         f"\"1 ketchup\" y por eso se revisa; imágenes US${costo_img:.3f}"],
        ["S4 · Agente", "La herramienta de guardar solo <b>propone</b>; escribe el botón Confirmar (endpoint aparte, "
         "no el modelo). Evaluador con una corrección. Memoria en Redis",
         f"{ag['correctos']}/{ag['total']} casos; el evaluador aprobó {ag['aprobados_por_evaluador']} y corrigió "
         f"{ag['corregidas']}; mediana {ag['latencia_mediana_s']} s"],
        ["S5 · UX y GitHub", "Decir \"no encontrado\" antes que un reemplazo absurdo: se descartan tamaños fuera "
         "de 0,5×–2×. Main protegida, un PR por cambio, CI con lint, pruebas y Docker",
         "\"arroz 1 kg\" terminaba en un postre de 130 g; 53 pruebas automáticas; PR #1 a #12"],
        ["S6 · Web", "Streaming NDJSON: los productos aparecen a medida que se cotizan; PWA instalable",
         "La persona ve avance en vez de una pantalla en blanco"],
        ["S7 · Móvil", "Expo SDK 58 sobre la <b>misma API</b>; sin streaming en el teléfono (más simple y robusto)",
         "APK generado con EAS; expo-doctor 20/20; CI compila el bundle de Android"],
        ["S8 · Operación", "Logs JSON → métricas en Cloud Monitoring; <b>tope diario de US$0,50</b> en Redis y 30 "
         "mensajes/hora por IP, porque la clave es de un tercero y la web es pública",
         "Panel con latencia, tokens, errores y costo; SLO 99 % disponibilidad y 95 % &lt; 1 s"],
    ], [2.6, 7.4, 7.5]))

    h.append(Paragraph("4. Métricas", h2))
    h.append(tabla([
        ["Qué", "Resultado", "Meta de la pauta"],
        ["RAG (10 preguntas con respuesta esperada)", f"{rag['correctas']}/10 con citas", "≥ 8/10"],
        ["Agente (12 casos)", f"{ag['correctos']}/12", "≥ 9/12"],
        ["Foto de la lista (3 fotos sintéticas)", "3/3", "una modalidad extra"],
        ["Prueba de carga: 300 cotizaciones, 20 a la vez", "300/300 OK · p50 0,88 s · p95 1,06 s", "SLO p95 &lt; 1 s: "
         "justo encima con carga"],
        ["Costo por conversación (4 mensajes + 1 foto + 1 pregunta)", "≈ US$0,0025", "—"],
        ["Costo mensual (1.000 conversaciones)", "≈ US$3 (IA US$2,54 + Cloud Run en capa gratuita)", "—"],
        ["Tope duro de IA", "US$0,50/día → máximo US$15/mes", "tope de gasto definido"],
    ], [6.6, 6.0, 4.9]))

    h.append(Paragraph("5. Aprendizajes", h2))
    for t in [
        "<b>Medir antes de confiar.</b> El emparejador parecía bien hasta que una evaluación mostró \"arroz 1 kg\" → "
        "postre de arroz con leche. Los casos de prueba encontraron también un evaluador demasiado estricto (rechazaba "
        "900 ml por 1 L) que forzaba una tienda equivocada.",
        "<b>Leer la documentación vigente, no la memoria.</b> gpt-6-luna exige <i>reasoning_effort: none</i> con "
        "herramientas, Upstash exige TLS y Expo SDK 58 ya no acepta la clave <i>splash</i>: los tres errores se "
        "resolvieron leyendo la documentación actual.",
        "<b>El humano decide lo que escribe o compra.</b> Separar \"proponer\" (modelo) de \"confirmar\" (botón) "
        "hizo que una instrucción inyectada en el chat no pueda guardar nada.",
        "<b>Los secretos se rompen en la consola, no en el código.</b> La URL de Redis terminó pegada como versión "
        "de la clave del modelo; se detectó probando la nube y se desactivó esa versión sin borrar nada.",
        "<b>Honestidad en la interfaz:</b> \"despacho estimado\", \"no encontrado\" y la fecha del catálogo dan más "
        "confianza que un total perfecto.",
    ]:
        h.append(Paragraph("• " + t, base))

    h.append(KeepTogether([Paragraph("6. Pendientes declarados", h2), Paragraph(
        "• <b>Prueba con 3 usuarios:</b> el protocolo está listo (docs/prueba_usuarios.md); sus resultados se suman al "
        "hacerla. Los hallazgos corregidos hasta ahora vienen de la revisión propia. "
        "• <b>Precios:</b> catálogo del 20-12-2026 con 150 productos comunes, no en vivo ni completo; "
        "despacho estimado. "
        "• <b>Jugo vs néctar</b> aún se comparan como el mismo producto. "
        "• <b>Retiro en tienda y compra repartida</b> entre tiendas: no implementados. "
        "• <b>iOS:</b> sin build (solo APK de Android). "
        "• <b>Latencia con carga:</b> p95 1,06 s con 20 personas a la vez. "
        "• <b>Presupuesto de Google Cloud:</b> por verificar en Facturación. "
        "• <b>Repositorio público</b> (la pauta pide privado): con cuenta gratuita, la protección de main solo se "
        "aplica en repositorios públicos; no tiene secretos ni datos personales y el profesor es colaborador.", base),
        Paragraph("Construido con Claude Code (Claude Opus 5.5); el README detalla qué hizo el agente y qué revisó el "
                  "autor. Repositorio: github.com/Wfmo20/Canasta-Justa · Web: "
                  "canasta-justa-111149739894.us-east1.run.app", sub)]))

    salida = RAIZ / "docs" / "informe.pdf"
    doc = SimpleDocTemplate(str(salida), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.5 * cm,
                            bottomMargin=1.5 * cm, title="Canasta Justa · Informe", author="Wilfri Martínez")
    doc.build(h, onLaterPages=pie, onFirstPage=pie)
    return salida


def pie(canvas, doc):
    canvas.setFont("Arial", 7.5)
    canvas.setFillColor(GRIS)
    canvas.drawRightString(A4[0] - 1.8 * cm, 0.9 * cm, f"Canasta Justa · página {doc.page}")


if __name__ == "__main__":
    print(construir())
