"""Comparison sheets against the updated design (reference_v17).  Usage: python sheets17.py <scratch_dir>"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
S, OUT = Path(sys.argv[1]), ROOT / "vanguard_v2" / "renders"
std = Image.open(ROOT / "reference_v17" / "01_robot_standard_and_winged_updated.webp").convert("RGB")
turn = Image.open(ROOT / "reference_v17" / "02_winged_360_and_closeups.webp").convert("RGB")
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 22)


def fit(im, w, h, fill=(52, 54, 66)):
    k = min(w / im.width, h / im.height)
    im = im.resize((max(int(im.width * k), 1), max(int(im.height * k), 1)), Image.LANCZOS)
    c = Image.new("RGB", (w, h), fill)
    c.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return c


def grid(rows, cw, ch, out):
    cols = max(len(r) for r in rows)
    o = Image.new("RGB", (cols * cw + (cols - 1) * 8, len(rows) * (ch + 36)), (12, 14, 18))
    d = ImageDraw.Draw(o)
    for j, row in enumerate(rows):
        for i, (label, im) in enumerate(row):
            x, y = i * (cw + 8), j * (ch + 36)
            o.paste(fit(im, cw, ch), (x, y + 36))
            d.text((x + 10, y + 5), label, fill=(240, 243, 247), font=font)
    o.save(OUT / out)
    print(out)


def img(folder, name):
    return Image.open(S / folder / name).convert("RGB")


def subject(folder, name):
    """Crop a render to its subject so it can be compared with the reference at the same size."""
    from PIL import ImageChops
    im = img(folder, name)
    bg = Image.new("RGB", im.size, im.getpixel((3, 3)))
    box = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 30 else 0).getbbox()
    return im.crop((max(box[0] - 8, 0), max(box[1] - 8, 0), min(box[2] + 8, im.width), min(box[3] + 8, im.height)))


def crop_robot(im):
    return im.crop((120, 20, 880, 1290))


grid([[("YOUR UPDATED ROBOT", std.crop((92, 8, 478, 546))), ("MODEL (reference colours)", crop_robot(img("final_robot", "ref_match.png"))),
       ("MODEL (your filament)", crop_robot(img("final_robot", "user_match.png")))]], 760, 1100, "30_robot_updated.png")

grid([[("YOUR WINGED MODE", std.crop((488, 0, 1216, 546))), ("MODEL - front", img("final_armored", "v_ref_front.png")),
       ("MODEL - your filament", img("final_armored", "v_user_front.png"))],
      [("YOUR WING DETAILS (spread)", turn.crop((1150, 385, 1755, 640))), ("MODEL - back", img("final_armored", "v_ref_back.png")),
       ("MODEL - 3/4 from behind", img("final_armored", "v_ref_rear34.png"))]], 900, 700, "31_winged_updated.png")

# the 360 turnaround, same eight angles as the sheet
cuts = [(25, 30, 350, 340), (390, 30, 612, 340), (622, 30, 750, 340), (788, 30, 1052, 340),
        (1055, 30, 1318, 340), (1322, 30, 1568, 340), (1572, 30, 1710, 340), (1712, 30, 1990, 340)]
angles = ["000", "045", "090", "135", "180", "225", "270", "315"]
titles = ["0 front", "45", "90 side", "135", "180 rear", "225", "270 side", "315"]
rows = []
for start in (0, 4):
    rows.append([(f"YOURS {titles[i]}", turn.crop(cuts[i])) for i in range(start, start + 4)])
    rows.append([(f"MODEL {titles[i]}", subject("final_armored", f"around_ref_{angles[i]}.png")) for i in range(start, start + 4)])
grid(rows, 620, 700, "32_winged_turnaround.png")

grid([[("truck", img("final_truck", "v_ref_hero.png")), ("side", img("final_truck", "v_ref_left.png"))],
      [("convoy", img("final_convoy", "v_ref_hero.png")), ("convoy - side", img("final_convoy", "v_ref_left.png"))]],
     1200, 640, "33_vehicles_updated.png")
