"""Prepara las imágenes de identidad para la web: versiones livianas (WEBP) e íconos de la app desde el logo.

  uv run --with pillow python scripts/preparar_identidad.py
"""
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
A, P = RAIZ / "assets", RAIZ / "frontend" / "public"

Image.open(A / "portada.png").convert("RGB").resize((960, 640), Image.LANCZOS).save(P / "portada.webp", quality=80)
Image.open(A / "lista-vacia.png").convert("RGB").resize((360, 360), Image.LANCZOS).save(P / "lista-vacia.webp",
                                                                                        quality=82)
logo = Image.open(A / "logo-concepto.png").convert("RGB")
centro = logo.crop((232, 232, 792, 792))          # el carro ocupa el centro; se deja margen
for lado, nombre in ((192, "icono-192.png"), (512, "icono-512.png"), (180, "apple-touch-icon.png")):
    centro.resize((lado, lado), Image.LANCZOS).save(P / nombre, optimize=True)
# Maskable: el sistema recorta un círculo, así que el dibujo va al 60 % con fondo de la marca suave
fondo = Image.new("RGB", (512, 512), (220, 252, 231))
fondo.paste(centro.resize((340, 340), Image.LANCZOS), (86, 86))
fondo.save(P / "icono-maskable-512.png", optimize=True)
centro.resize((48, 48), Image.LANCZOS).save(P / "favicon.png")
print(sorted(p.name for p in P.iterdir()))
