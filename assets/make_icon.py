"""Render the app icon to assets/photovault.ico: a vault's combination dial around a photo, on the
violet-to-blue gradient. Same drawing as the LOGO svg in site/build.py and the logo in web/index.html
(coordinates below are in that svg's 64 x 64 box)."""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

S = 1024            # drawn large, then scaled down: smooth edges
k = S / 64


def grad(size, a, b, box=None, diagonal=True) -> Image.Image:
    """Linear gradient a -> b, diagonal over the image, or vertical over box=(y0, y1)."""
    g = Image.new("RGBA", (size, size))
    px = g.load()
    for y in range(size):
        for x in range(size):
            if diagonal:
                t = (x + y) / (2 * size - 2)
            else:
                t = min(1, max(0, (y - box[0]) / (box[1] - box[0])))
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
    return g


def circle_mask(cx, cy, r) -> Image.Image:
    m = Image.new("L", (S, S))
    ImageDraw.Draw(m).ellipse(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), fill=255)
    return m


img = Image.new("RGBA", (S, S))
mask = Image.new("L", (S, S))
ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(15 * k), fill=255)
img.paste(grad(S, (139, 124, 255), (62, 197, 255)), (0, 0), mask)

d = ImageDraw.Draw(img)
# the dial: a ring and 8 notches
r, w = 19, 4.5
d.ellipse(((32 - r - w / 2) * k, (32 - r - w / 2) * k, (32 + r + w / 2) * k, (32 + r + w / 2) * k), fill="white")
d.ellipse(((32 - r + w / 2) * k, (32 - r + w / 2) * k, (32 + r - w / 2) * k, (32 + r - w / 2) * k), fill=(0, 0, 0, 0))
img.paste(grad(S, (139, 124, 255), (62, 197, 255)), (0, 0), circle_mask(32, 32, r - w / 2))  # gradient shows inside the ring
for a in range(0, 360, 45):
    t = math.radians(a)
    for y in (9.5, 11.5):  # a short bar with round ends, from y=8.5 to 12.5, 2 wide
        cx, cy = 32 + (32 - y) * math.sin(t), 32 - (32 - y) * math.cos(t)
        d.ellipse(((cx - 1) * k, (cy - 1) * k, (cx + 1) * k, (cy + 1) * k), fill="white")
    x0, y0 = 32 + (32 - 9.5) * math.sin(t), 32 - (32 - 9.5) * math.cos(t)
    x1, y1 = 32 + (32 - 11.5) * math.sin(t), 32 - (32 - 11.5) * math.cos(t)
    d.line([(x0 * k, y0 * k), (x1 * k, y1 * k)], fill="white", width=int(2 * k))

# the photo inside: white disc, mountains, sun
photo = circle_mask(32, 32, 14)
img.paste((255, 255, 255, 255), (0, 0), photo)
mount = Image.new("L", (S, S))
ImageDraw.Draw(mount).polygon([(x * k, y * k) for x, y in [(14, 46), (26, 33), (33, 40), (38, 35), (50, 46)]], fill=255)
img.paste(grad(S, (122, 108, 245), (74, 63, 196), box=(33 * k, 46 * k), diagonal=False), (0, 0), ImageChops.multiply(mount, photo))
ImageDraw.Draw(img).ellipse(((38 - 3.2) * k, (26 - 3.2) * k, (38 + 3.2) * k, (26 + 3.2) * k), fill=(62, 197, 255, 255))

img = img.resize((512, 512), Image.LANCZOS)
out = Path(__file__).with_name("photovault.ico")
img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", out)
