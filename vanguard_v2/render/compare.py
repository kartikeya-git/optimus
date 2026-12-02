"""Side-by-side sheet: the reference robot next to renders, all scaled to the same robot height.
Usage: python compare.py <scene_dir> <out.png> <label:render.png> [...]"""
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
H = 1100
ref = Image.open(ROOT / "reference_v16" / "02_robot_normal_and_armored.webp").convert("RGB").crop((60, 80, 580, 830))
ref = ref.resize((int(ref.width * H / ref.height), H), Image.LANCZOS)
d, out = Path(sys.argv[1]), sys.argv[2]
tiles = [("YOUR REFERENCE", ref)]
for arg in sys.argv[3:]:
    label, name = arg.split(":", 1)
    im = Image.open(d / name).convert("RGB")
    corner = Image.new("RGB", im.size, im.getpixel((5, 5)))
    box = ImageChops.difference(im, corner).convert("L").point(lambda v: 255 if v > 28 else 0)
    bb = box.crop((int(im.width * 0.05), 0, int(im.width * 0.95), int(im.height * 0.97))).getbbox()
    cx = int(im.width * 0.05) + (bb[0] + bb[2]) // 2
    h = (bb[3] - bb[1])
    top, bot = bb[1] - int(h * 0.04), bb[3] + int(h * 0.03)
    half = int((bot - top) * ref.width / H / 2)
    tiles.append((label, im.crop((cx - half, top, cx + half, bot)).resize((ref.width, H), Image.LANCZOS)))
sheet = Image.new("RGB", (sum(t.width for _, t in tiles) + 8 * (len(tiles) - 1), H + 40), (12, 14, 18))
dr = ImageDraw.Draw(sheet)
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 21)
x = 0
for label, t in tiles:
    sheet.paste(t, (x, 40))
    dr.text((x + 10, 8), label, fill=(235, 238, 242), font=font)
    x += t.width + 8
sheet.save(out)
print(out)
