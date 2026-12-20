import random
import sys

from PIL import Image, ImageDraw, ImageFont

salida, lineas = sys.argv[1], sys.argv[2].split("|")
random.seed(len(lineas))
img = Image.new("RGB", (900, 120 + 90 * len(lineas)), (250, 246, 228))
d = ImageDraw.Draw(img)
for y in range(100, img.height, 90):
    d.line([(40, y + 60), (860, y + 60)], fill=(170, 200, 230), width=2)
try:
    f = ImageFont.truetype("C:/Windows/Fonts/segoepr.ttf", 46)
except OSError:
    f = ImageFont.truetype("C:/Windows/Fonts/comic.ttf", 46)
d.text((60, 20), "Lista super", font=f, fill=(30, 30, 120))
for i, t in enumerate(lineas):
    d.text((70 + random.randint(-8, 8), 110 + 90 * i), t, font=f, fill=(20, 20, 90))
img = img.rotate(random.uniform(-3, 3), expand=True, fillcolor=(80, 80, 80))
img.convert("RGB").save(salida, quality=80)
