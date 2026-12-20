"""Íconos y pantalla de inicio de la app móvil, desde el logo de assets/ (ver docs/identidad.md).

  uv run --with pillow python scripts/preparar_iconos_movil.py
"""
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
A, M = RAIZ / "assets", RAIZ / "mobile" / "assets"
logo = Image.open(A / "logo-concepto.png").convert("RGB").crop((232, 232, 792, 792))
logo.resize((1024, 1024), Image.LANCZOS).save(M / "icon.png", optimize=True)
# Ícono adaptable de Android: el sistema recorta; el dibujo va al 60 % sobre el verde suave
frente = Image.new("RGB", (1024, 1024), (220, 252, 231))
frente.paste(logo.resize((620, 620), Image.LANCZOS), (202, 202))
frente.save(M / "android-icon-foreground.png", optimize=True)
Image.new("RGB", (1024, 1024), (220, 252, 231)).save(M / "android-icon-background.png")
vacia = Image.open(A / "lista-vacia.png").convert("RGB")
vacia.resize((420, 420), Image.LANCZOS).save(M / "lista-vacia.png", optimize=True)
Image.open(A / "portada.png").convert("RGB").resize((960, 640), Image.LANCZOS).save(M / "portada.png", optimize=True)
logo.resize((48, 48), Image.LANCZOS).save(M / "favicon.png")
print(sorted(p.name for p in M.iterdir()))
