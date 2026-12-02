"""Updated design (reference_v17) beside renders.  Usage: python compare17.py <out.png> <label:render.png> [...]"""
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
H = 1100
ref = Image.open(ROOT / "reference_v17" / "01_robot_standard_and_winged_updated.webp").convert("RGB").crop((92, 8, 478, 546))
ref = ref.resize((int(ref.width * H / ref.height), H), Image.LANCZOS)
tiles = [("YOUR UPDATED DESIGN", ref)]
for arg in sys.argv[2:]:
    label, path = arg.split("=", 1)
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((5, 5)))
    mask = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 28 else 0)
    box = mask.crop((int(im.width * .05), 0, int(im.width * .95), int(im.height * .86))).getbbox()
    top = box[1]
    full = mask.crop((int(im.width * .2), int(im.height * .6), int(im.width * .8), int(im.height * .97))).getbbox()
    bot = int(im.height * .6) + full[3] if full else int(im.height * .95)
    cx = int(im.width * .05) + (box[0] + box[2]) // 2
    h = bot - top
    top, bot = top - int(h * .02), bot + int(h * .01)
    half = int((bot - top) * ref.width / H / 2)
    tiles.append((label, im.crop((cx - half, top, cx + half, bot)).resize((ref.width, H), Image.LANCZOS)))
sheet = Image.new("RGB", (sum(t.width for _, t in tiles) + 8 * (len(tiles) - 1), H + 40), (12, 14, 18))
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 21)
x = 0
for label, t in tiles:
    sheet.paste(t, (x, 40))
    draw.text((x + 10, 8), label, fill=(235, 238, 242), font=font)
    x += t.width + 8
sheet.save(sys.argv[1])
print(sys.argv[1])
