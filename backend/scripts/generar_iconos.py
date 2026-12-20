"""Genera los íconos PNG provisorios de la PWA (canasta blanca sobre verde) sin librerías externas.
Uso: python scripts/generar_iconos.py ../frontend/public
"""
import math
import struct
import sys
import zlib
from pathlib import Path

VERDE = (21, 128, 61)
BLANCO = (255, 255, 255)


def png(ancho, alto, pixeles):
    filas = b"".join(b"\x00" + bytes(c for p in fila for c in p) for fila in pixeles)
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas, 9)) + trozo(b"IEND", b""))


def dentro_canasta(x, y):
    """Coordenadas normalizadas 0..1. Canasta: trapecio + borde + asa en arco."""
    if 0.30 <= y <= 0.36 and 0.20 <= x <= 0.80:  # borde superior
        return True
    if 0.38 <= y <= 0.72:  # cuerpo en trapecio, con 3 ranuras verticales
        t = (y - 0.38) / 0.34
        izq, der = 0.23 + 0.06 * t, 0.77 - 0.06 * t
        if izq <= x <= der:
            ranura = any(abs(x - cx) < 0.025 for cx in (0.38, 0.50, 0.62)) and 0.44 <= y <= 0.66
            return not ranura
    d = math.hypot(x - 0.5, (y - 0.33) * 1.1)  # asa
    return y <= 0.31 and 0.17 <= d <= 0.215


def icono(tam, margen=0.0):
    filas = []
    for j in range(tam):
        fila = []
        for i in range(tam):
            x, y = (i + 0.5) / tam, (j + 0.5) / tam
            x, y = (x - margen) / (1 - 2 * margen), (y - margen) / (1 - 2 * margen)
            fila.append(BLANCO if 0 <= x <= 1 and 0 <= y <= 1 and dentro_canasta(x, y - 0.08) else VERDE)
        filas.append(fila)
    return png(tam, tam, filas)


if __name__ == "__main__":
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for tam in (192, 512):
        (destino / f"icono-{tam}.png").write_bytes(icono(tam))
    (destino / "icono-maskable-512.png").write_bytes(icono(512, margen=0.1))
    (destino / "apple-touch-icon.png").write_bytes(icono(180))
    print("Íconos generados en", destino)
