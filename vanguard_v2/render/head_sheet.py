"""Contact sheet: head reference views (top rows) against the matching renders.
Usage: python head_sheet.py <out.png> <label:scene_dir> [...]   (uses head_ref_<view>.png in each dir)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ref = Image.open(ROOT / "reference_v16" / "03_head_and_shoulder_final.webp").convert("RGB")
CROPS = {"hero": (20, 40, 305, 325), "front": (321, 48, 440, 167), "three_quarter": (447, 48, 566, 167),
         "side": (569, 48, 688, 167), "back": (321, 197, 440, 316), "top": (447, 197, 566, 316)}
C = 440
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 20)
rows = [("YOUR REFERENCE", {v: ref.crop(b).resize((C, C), Image.LANCZOS) for v, b in CROPS.items()})]
for arg in sys.argv[2:]:
    label, folder = arg.split(":", 1)
    rows.append((label, {v: Image.open(Path(folder) / f"head_ref_{v}.png").convert("RGB").resize((C, C), Image.LANCZOS)
                         for v in CROPS}))
sheet = Image.new("RGB", (C * len(CROPS) + 6 * (len(CROPS) - 1), (C + 34) * len(rows)), (12, 14, 18))
dr = ImageDraw.Draw(sheet)
for r, (label, tiles) in enumerate(rows):
    y = r * (C + 34)
    dr.text((10, y + 4), label, fill=(240, 243, 247), font=font)
    for i, v in enumerate(CROPS):
        sheet.paste(tiles[v], (i * (C + 6), y + 34))
sheet.save(sys.argv[1])
print(sys.argv[1])
