"""Hoja de una página para quienes prueban la app (y para el profesor): QR del APK y de la web + tareas.

  uv run --with reportlab --with "qrcode[pil]" python scripts/generar_hoja_prueba.py
"""
from pathlib import Path

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

RAIZ = Path(__file__).resolve().parents[2]
APK = "https://expo.dev/artifacts/eas/57wjQej1vHBibhtQss13mnetaF89w93P-UHJIByy4MQ.apk"
WEB = "https://canasta-justa-111149739894.us-east1.run.app"
VERDE, OSCURO, TEXTO, GRIS = (colors.HexColor(c) for c in ("#15803d", "#166534", "#1f2937", "#4b5563"))
F = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", F / "arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-B", F / "arialbd.ttf"))


def qr(url, archivo):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=2)
    q.add_data(url)
    q.make(fit=True)
    ruta = RAIZ / "docs" / archivo
    q.make_image(fill_color="#166534", back_color="white").save(ruta)
    return ruta


def texto(c, x, y, t, fuente="Arial", tam=10.5, color=TEXTO, ancho=17 * cm, interlinea=14):
    c.setFont(fuente, tam)
    c.setFillColor(color)
    palabras, linea = t.split(), ""
    for p in palabras:
        if pdfmetrics.stringWidth(linea + " " + p, fuente, tam) > ancho:
            c.drawString(x, y, linea)
            y, linea = y - interlinea, p
        else:
            linea = (linea + " " + p).strip()
    c.drawString(x, y, linea)
    return y - interlinea


def main():
    qa, qw = qr(APK, "qr-apk.png"), qr(WEB, "qr-web.png")
    salida = RAIZ / "docs" / "hoja_prueba.pdf"
    c = canvas.Canvas(str(salida), pagesize=A4)
    c.setTitle("Canasta Justa · prueba la app")
    w, h = A4
    c.drawImage(str(RAIZ / "mobile/assets/icon.png"), 2 * cm, h - 3.6 * cm, 1.8 * cm, 1.8 * cm)
    c.setFont("Arial-B", 24)
    c.setFillColor(OSCURO)
    c.drawString(4.2 * cm, h - 2.6 * cm, "Canasta Justa")
    texto(c, 4.2 * cm, h - 3.3 * cm, "Tu lista de supermercado, al mejor precio de Santiago", color=GRIS)

    for i, (img, titulo, pasos) in enumerate([
        (qa, "App Android", ["Escanea con la cámara del celular.", "Descarga el APK e instálalo.",
                             "Android pedirá permitir \"instalar apps", "desconocidas\": acepta solo para esto."]),
        (qw, "Web (cualquier celular o PC)", ["Escanea o abre el enlace.", "En el celular puedes instalarla:",
                                              "menú del navegador → \"Agregar a", "la pantalla principal\"."]),
    ]):
        x = 2 * cm + i * 8.7 * cm
        c.setStrokeColor(VERDE)
        c.roundRect(x, h - 13.6 * cm, 8.2 * cm, 9.2 * cm, 8, stroke=1, fill=0)
        c.setFont("Arial-B", 13)
        c.setFillColor(OSCURO)
        c.drawCentredString(x + 4.1 * cm, h - 5.1 * cm, titulo)
        c.drawImage(str(img), x + 1.35 * cm, h - 10.9 * cm, 5.5 * cm, 5.5 * cm)
        y = h - 11.6 * cm
        for p in pasos:
            c.setFont("Arial", 9.5)
            c.setFillColor(TEXTO)
            c.drawCentredString(x + 4.1 * cm, y, p)
            y -= 12

    y = h - 14.8 * cm
    c.setFont("Arial-B", 14)
    c.setFillColor(OSCURO)
    c.drawString(2 * cm, y, "Prueba (15 minutos) · piensa en voz alta, no te vamos a ayudar")
    y -= 22
    for n, t in enumerate([
        "Escribe 5 cosas que compraste la última vez y averigua dónde te sale más barato.",
        "¿Por qué la app eligió ese producto para la leche en Tottus?",
        "Sácale una foto a una lista escrita a mano y cotízala.",
        "Pregúntale al asistente cuánto cuesta el ketchup en Tottus.",
        "Pídele al asistente que guarde tu lista habitual y después pídele \"lo de siempre\".",
    ], 1):
        c.setFont("Arial-B", 11)
        c.setFillColor(VERDE)
        c.drawString(2 * cm, y, f"{n}.")
        y = texto(c, 2.7 * cm, y, t, tam=11, ancho=16.3 * cm, interlinea=15) - 5
    y -= 6
    y = texto(c, 2 * cm, y, "Al final: del 1 al 5, ¿qué tan fácil fue? ¿Qué cambiarías primero?", "Arial-B", 11)
    y -= 10
    for t in ["No escribas datos personales (RUT, dirección, tarjetas). La app nunca compra ni pide datos de pago.",
              "Precios del catálogo leído el 20-12-2026; el despacho es estimado. Lider no está incluido.",
              f"Web: {WEB}", "Repositorio: github.com/Wfmo20/Canasta-Justa"]:
        y = texto(c, 2 * cm, y, t, tam=9, color=GRIS, interlinea=12)
    c.save()
    print(salida)


if __name__ == "__main__":
    main()
