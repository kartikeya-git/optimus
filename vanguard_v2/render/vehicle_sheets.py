"""Comparison sheets: your truck / trailer / armoured references against the renders.
Usage: python vehicle_sheets.py <scratch_dir>   (expects <scratch>/{truck,trailer,convoy,armored}/v_*.png)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
S, OUT = Path(sys.argv[1]), ROOT / "vanguard_v2" / "renders"
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 22)
sheet_ref = Image.open(ROOT / ".user_uploaded" / "media_1795869372253_8e25bb90.jpg").convert("RGB")
convoy_ref = Image.open(ROOT / "reference_v16" / "01_truck_and_convoy.webp").convert("RGB")


def fit(im, w, h, fill=(52, 54, 66)):
    k = min(w / im.width, h / im.height)
    im = im.resize((max(int(im.width * k), 1), max(int(im.height * k), 1)), Image.LANCZOS)
    c = Image.new("RGB", (w, h), fill)
    c.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return c


def grid(rows, cell_w, cell_h, out):
    """rows = [[(label, image), ...], ...]"""
    cols = max(len(r) for r in rows)
    o = Image.new("RGB", (cols * cell_w + (cols - 1) * 8, len(rows) * (cell_h + 36)), (12, 14, 18))
    d = ImageDraw.Draw(o)
    for j, row in enumerate(rows):
        for i, (label, im) in enumerate(row):
            x, y = i * (cell_w + 8), j * (cell_h + 36)
            o.paste(fit(im, cell_w, cell_h), (x, y + 36))
            d.text((x + 10, y + 5), label, fill=(240, 243, 247), font=font)
    o.save(OUT / out)
    print(out)


def r(folder, view, pal="ref"):
    return Image.open(S / folder / f"v_{pal}_{view}.png").convert("RGB")


def trim(im, pad=30):
    """Crop a wide render to its subject."""
    bg = Image.new("RGB", im.size, im.getpixel((3, 3)))
    from PIL import ImageChops
    box = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not box:
        return im
    return im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.width), min(box[3] + pad, im.height)))


grid([[("YOUR TRUCK", convoy_ref.crop((0, 100, 760, 667))), ("TRUCK MODE (reference colours)", r("truck", "hero")),
       ("TRUCK MODE (your filament)", r("truck", "hero", "user"))],
      [("YOUR TRUCK - front", sheet_ref.crop((372, 14, 478, 112))), ("front", r("truck", "front")), ("rear", r("truck", "rear"))],
      [("YOUR TRUCK - side", sheet_ref.crop((12, 270, 172, 366))), ("side", r("truck", "left")), ("top", r("truck", "top"))]],
     900, 580, "20_truck_mode.png")

grid([[("YOUR CONVOY", convoy_ref.crop((770, 40, 2000, 667))), ("CONVOY (reference colours)", r("convoy", "hero"))],
      [("YOUR TRAILER - side", sheet_ref.crop((524, 272, 692, 366))), ("trailer on its own - side", r("trailer", "left"))],
      [("trailer on its own", r("trailer", "hero")), ("convoy - side", r("convoy", "left"))]],
     1100, 640, "21_trailer_and_convoy.png")

armoured_ref = Image.open(ROOT / "reference_v16" / "07_robot_normal_and_armored_target.webp").convert("RGB").crop((500, 0, 1476, 665))
rear_ref = Image.open(ROOT / "reference_v16" / "06_rear_attachment_points.webp").convert("RGB").crop((0, 0, 1170, 649))
grid([[("YOUR ARMOURED MODE", armoured_ref), ("front (reference colours)", r("armored", "front")),
       ("front (your filament)", r("armored", "front", "user"))],
      [("YOUR REAR VIEW", rear_ref), ("back", r("armored", "back")), ("3/4 from behind", r("armored", "rear34"))]],
     900, 720, "22_armored_wings.png")

# how the robot's own parts are reused in the truck
