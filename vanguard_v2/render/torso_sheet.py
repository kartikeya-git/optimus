"""Contact sheet: torso / waist reference views against matching renders.
Usage: python torso_sheet.py <out.png> <label:scene_dir> [...]   (uses to_ref_<view>.png in each dir)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ref = Image.open(ROOT / "reference_v16" / "08_torso_shoulder_waist_mechanical.webp").convert("RGB")
CROPS = {"hero": (176, 505, 548, 785), "front": (413, 100, 590, 255), "side": (598, 100, 720, 255),
         "back": (742, 100, 897, 255), "top": (418, 296, 580, 412), "bottom": (598, 296, 720, 412),
         "waist": (762, 505, 1102, 778)}
C = 380
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 20)


def fit(im):
    side = max(im.size)
    canvas = Image.new("RGB", (side, side), (31, 37, 50))
    canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return canvas.resize((C, C), Image.LANCZOS)


rows = [("YOUR REFERENCE", {v: fit(ref.crop(b)) for v, b in CROPS.items()})]
for arg in sys.argv[2:]:
    label, folder = arg.split(":", 1)
    rows.append((label, {v: fit(Image.open(Path(folder) / f"to_ref_{v}.png").convert("RGB")) for v in CROPS}))
sheet = Image.new("RGB", (C * len(CROPS) + 6 * (len(CROPS) - 1), (C + 34) * len(rows)), (12, 14, 18))
dr = ImageDraw.Draw(sheet)
for r, (label, tiles) in enumerate(rows):
    y = r * (C + 34)
    dr.text((10, y + 4), label, fill=(240, 243, 247), font=font)
    for i, v in enumerate(CROPS):
        sheet.paste(tiles[v], (i * (C + 6), y + 34))
sheet.save(sys.argv[1])
print(sys.argv[1])
