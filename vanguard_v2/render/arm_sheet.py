"""Contact sheet for the arms: reference crops (front only) above matching renders.
Usage: python arm_sheet.py <out.png> <label:scene_dir> [...]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ref = Image.open(ROOT / "reference_v16" / "02_robot_normal_and_armored.webp").convert("RGB")
CROPS = {"front": (418, 240, 548, 482), "rifle": (52, 232, 222, 656)}
VIEWS = ["front", "rifle", "three_quarter", "outer", "back", "rifle_side"]
NAMES = ["fist arm - front", "rifle arm - front", "fist arm - 3/4", "fist arm - outer side", "fist arm - back", "rifle - side"]
W, H = 420, 600
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 19)


def fit(im, fill):
    k = min(W / im.width, H / im.height)
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), fill)
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return canvas


rows = [("YOUR REFERENCE (front views only)", {v: fit(ref.crop(CROPS[v]), (99, 98, 113)) for v in CROPS})]
for arg in sys.argv[2:]:
    label, folder = arg.split(":", 1)
    tiles = {}
    for v in VIEWS:
        im = Image.open(Path(folder) / f"arm_ref_{v}.png").convert("RGB")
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
            dr.text((x + 70, y + H // 2), f"no reference: {NAMES[i]}", fill=(150, 156, 170), font=font)
sheet.save(sys.argv[1])
print(sys.argv[1])
