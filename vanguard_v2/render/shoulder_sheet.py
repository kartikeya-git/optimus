"""Contact sheet: SHOULDER DESIGN reference views against matching renders.
Usage: python shoulder_sheet.py <out.png> <label:scene_dir> [...]   (uses sh_ref_<view>.png in each dir)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ref = Image.open(ROOT / "reference_v16" / "03_head_and_shoulder_final.webp").convert("RGB")
CROPS = {"hero": (30, 420, 330, 720), "front": (345, 422, 468, 545), "outer": (465, 422, 588, 545),
         "inner": (598, 422, 690, 545), "top": (345, 578, 468, 701), "bottom": (468, 578, 591, 701),
         "back": (595, 578, 690, 701)}
C = 360
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 20)


def fit(im):
    w, h = im.size
    side = max(w, h)
    canvas = Image.new("RGB", (side, side), (31, 37, 50))
    canvas.paste(im, ((side - w) // 2, (side - h) // 2))
    return canvas.resize((C, C), Image.LANCZOS)


rows = [("YOUR REFERENCE", {v: fit(ref.crop(b)) for v, b in CROPS.items()})]
for arg in sys.argv[2:]:
    label, folder = arg.split(":", 1)
    rows.append((label, {v: fit(Image.open(Path(folder) / f"sh_ref_{v}.png").convert("RGB")) for v in CROPS}))
sheet = Image.new("RGB", (C * len(CROPS) + 6 * (len(CROPS) - 1), (C + 34) * len(rows)), (12, 14, 18))
dr = ImageDraw.Draw(sheet)
for r, (label, tiles) in enumerate(rows):
    y = r * (C + 34)
    dr.text((10, y + 4), label, fill=(240, 243, 247), font=font)
    for i, v in enumerate(CROPS):
        sheet.paste(tiles[v], (i * (C + 6), y + 34))
sheet.save(sys.argv[1])
print(sys.argv[1])
