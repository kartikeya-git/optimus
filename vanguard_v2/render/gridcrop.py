"""Crop a reference and overlay a pixel grid (labels are ORIGINAL image pixels), for tracing.
usage: gridcrop.py <image> <out.png> x0 y0 x1 y1 [scale] [step]"""
import sys
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(int, sys.argv[3:7])
k = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
step = int(sys.argv[8]) if len(sys.argv) > 8 else 50
im = Image.open(src).convert("RGB").crop((x0, y0, x1, y1))
im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
d = ImageDraw.Draw(im, "RGBA")
for u in range((x0 // step + 1) * step, x1, step):
    X = (u - x0) * k
    d.line([(X, 0), (X, im.height)], fill=(0, 255, 255, 60))
    d.text((X + 2, 2), str(u), fill=(0, 255, 255, 255))
for v in range((y0 // step + 1) * step, y1, step):
    Y = (v - y0) * k
    d.line([(0, Y), (im.width, Y)], fill=(0, 255, 255, 60))
    d.text((2, Y + 1), str(v), fill=(0, 255, 255, 255))
im.save(out)
