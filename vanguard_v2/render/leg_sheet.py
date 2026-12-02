"""Contact sheet for the legs: reference crops above matching renders.
Usage: python leg_sheet.py <out.png> <label:scene_dir> [...]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
front = Image.open(ROOT / "reference_v16" / "02_robot_normal_and_armored.webp").convert("RGB")
views = Image.open(ROOT / ".user_uploaded" / "media_1795869620183_7d300f4a.jpg").convert("RGB")
REF = {"front": front.crop((318, 370, 522, 815)), "side": views.crop((388, 152, 462, 248)),
       "rear": views.crop((497, 150, 593, 248)), "three_quarter": views.crop((762, 150, 856, 248)),
       "foot": views.crop((900, 232, 976, 282))}
VIEWS = ["front", "side", "rear", "three_quarter", "foot", "inner"]
W, H = 420, 600
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 19)


def fit(im, fill):
    k = min(W / im.width, H / im.height)
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), fill)
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return canvas


rows = [("YOUR REFERENCES (front: robot image; others: your turnaround sheet)",
         {v: fit(im, (99, 98, 113)) for v, im in REF.items()})]
for arg in sys.argv[2:]:
    label, folder = arg.split(":", 1)
    tiles = {}
    for v in VIEWS:
        im = Image.open(Path(folder) / f"leg_ref_{v}.png").convert("RGB")
        tiles[v] = fit(im, im.getpixel((3, 3)))
    rows.append((label, tiles))
sheet = Image.new("RGB", (W * len(VIEWS) + 6 * (len(VIEWS) - 1), (H + 34) * len(rows)), (12, 14, 18))
dr = ImageDraw.Draw(sheet)
for r, (label, tiles) in enumerate(rows):
    y = r * (H + 34)
    dr.text((10, y + 5), label, fill=(240, 243, 247), font=font)
    for i, v in enumerate(VIEWS):
        x = i * (W + 6)
        if v in tiles:
            sheet.paste(tiles[v], (x, y + 34))
        else:
            dr.text((x + 90, y + H // 2), "no reference: inner side", fill=(150, 156, 170), font=font)
sheet.save(sys.argv[1])
print(sys.argv[1])
