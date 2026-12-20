"""Genera las 3 imágenes de identidad de Canasta Justa con gpt-image-2 y anota su costo real.

  OPENAI_API_KEY=$(gcloud secrets versions access latest --secret=openai-api-key) \
    uv run python scripts/generar_imagenes.py
Salida: assets/*.png y assets/imagenes.json (prompt, tamaño, tokens y costo de cada una).
"""
import base64
import json
import os
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from canasta.llm import registrar_gasto, revisar_tope  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[2]
MODELO = "gpt-image-2"
# USD por millón de tokens (developers.openai.com/api/docs/pricing, 20-12-2026)
PRECIO = {"entrada_texto": 5.00, "salida_imagen": 30.00}
ESTILO = ("Ilustración plana y amable, formas redondeadas, sin texto ni letras, sin logos de marcas reales. "
          "Paleta: verde #15803d, verde claro #dcfce7, crema #f7faf8, acentos ámbar #b45309. Fondo limpio.")
IMAGENES = [
    {"archivo": "portada.png", "tamano": "1536x1024",
     "prompt": "Una bolsa reutilizable de supermercado con pan marraqueta, leche en caja, paltas, tomates y una "
               "botella de aceite, junto a un teléfono que muestra tres barras de precios donde la más baja tiene "
               "un check verde. Ambiente de Santiago de Chile: la cordillera nevada se ve suave al fondo. " + ESTILO},
    {"archivo": "lista-vacia.png", "tamano": "1024x1024",
     "prompt": "Una libreta con una lista de compras escrita a mano (renglones sin texto legible) y un lápiz, y un "
               "teléfono sacándole una foto con un marco de enfoque. Sirve para la pantalla de lista vacía. " + ESTILO},
    {"archivo": "logo-concepto.png", "tamano": "1024x1024",
     "prompt": "Ícono de app: una canasta de supermercado simple y geométrica, de frente, con un pequeño check "
               "dentro de un círculo. Centrado, mucho espacio alrededor, se debe reconocer en 48 píxeles. " + ESTILO},
]


def main():
    clave = os.environ["OPENAI_API_KEY"]
    registro = []
    for img in IMAGENES:
        revisar_tope()
        r = httpx.post("https://api.openai.com/v1/images/generations", timeout=240,
                       headers={"Authorization": f"Bearer {clave}"},
                       json={"model": MODELO, "prompt": img["prompt"], "size": img["tamano"], "quality": "medium",
                             "n": 1})
        if r.status_code != 200:
            raise SystemExit(f"{img['archivo']}: HTTP {r.status_code} {r.text[:300]}")
        datos = r.json()
        (RAIZ / "assets" / img["archivo"]).write_bytes(base64.b64decode(datos["data"][0]["b64_json"]))
        uso = datos.get("usage", {})
        costo = (uso.get("input_tokens", 0) * PRECIO["entrada_texto"]
                 + uso.get("output_tokens", 0) * PRECIO["salida_imagen"]) / 1_000_000
        registrar_gasto(costo)
        registro.append({**img, "modelo": MODELO, "calidad": "medium", "uso": uso, "costo_usd": round(costo, 4)})
        print(f"{img['archivo']}: {uso} → US${costo:.4f}", flush=True)
    (RAIZ / "assets" / "imagenes.json").write_text(json.dumps(registro, ensure_ascii=False, indent=1),
                                                   encoding="utf-8")
    print(f"Total: US${sum(x['costo_usd'] for x in registro):.4f}")


if __name__ == "__main__":
    main()
