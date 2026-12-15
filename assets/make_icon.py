"""Render the app icon (gradient rounded square + camera) to assets/photovault.ico."""
from pathlib import Path

from PIL import Image, ImageDraw

S = 512
img = Image.new("RGBA", (S, S))
grad = Image.new("RGBA", (S, S))
px = grad.load()
a, b = (124, 108, 255), (62, 197, 255)
for y in range(S):
    for x in range(S):
        t = (x + y) / (2 * S - 2)
        px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
mask = Image.new("L", (S, S))
ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=118, fill=255)
img.paste(grad, (0, 0), mask)
d = ImageDraw.Draw(img)
w = 34
d.line([(128, 196), (190, 196), (222, 150), (290, 150), (322, 196), (384, 196), (384, 372), (128, 372), (128, 196)],
       fill="white", width=w, joint="curve")
d.ellipse((206, 214, 306, 314), outline="white", width=w)
out = Path(__file__).with_name("photovault.ico")
img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", out)
