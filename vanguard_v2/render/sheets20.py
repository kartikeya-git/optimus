"""Comparison sheets renders/60..64 from the final render folders.  python sheets20.py <scratch_dir>"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
S = Path(sys.argv[1])
OUT = ROOT / "vanguard_v2" / "renders"
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 24)
ref = {n: Image.open(ROOT / p).convert("RGB") for n, p in
       (("five", "reference_v18/01_truck_5view.webp"), ("ft", "reference_v18/02_truck_front_top.webp"),
        ("cft", "reference_v18/03_convoy_front_top.webp"), ("hero", "reference_v18/04_convoy_hero.webp"),
        ("rw", "reference_v17/01_robot_standard_and_winged_updated.webp"))}


def subject(folder, name, pad=14):
    im = Image.open(S / folder / name).convert("RGB")
    edges = im.convert("L").filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 38 else 0)
    box = edges.crop((4, 4, im.width - 4, im.height - 4)).getbbox()
    box = (box[0] + 4, box[1] + 4, box[2] + 4, box[3] + 4)
    return im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.width), min(box[3] + pad, im.height)))


def fit(im, w, h, fill=(40, 42, 52)):
    k = min(w / im.width, h / im.height)
    im = im.resize((max(int(im.width * k), 1), max(int(im.height * k), 1)), Image.LANCZOS)
    canvas = Image.new("RGB", (w, h), fill)
    canvas.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return canvas


def grid(rows, cw, heights, out):
    cols = max(len(r) for r in rows)
    sheet = Image.new("RGB", (cols * cw + (cols - 1) * 8, sum(h + 38 for h in heights)), (12, 14, 18))
    draw = ImageDraw.Draw(sheet)
    y = 0
    for row, h in zip(rows, heights):
        for i, (label, im) in enumerate(row):
            x = i * (cw + 8)
            sheet.paste(fit(im, cw, h), (x, y + 38))
            draw.text((x + 10, y + 4), label, fill=(240, 243, 247), font=font)
        y += h + 38
    sheet.save(OUT / out)
    print(out)


OLD = ROOT / "vanguard_v2" / "renders"


def old(sheet, box):
    return Image.open(OLD / sheet).convert("RGB").crop(box)


def last(sheet, x0, y0, x1, y1):
    return old(sheet, (x0, y0, x1, y1))


A19 = ROOT / "vanguard_v2" / "archive_v19"
W = Image.open(OLD / "50_truck_vs_reference.png").size[0]


def panel(sheet, row, heights, col, cw=900):
    """Crop one cell back out of an earlier sheet."""
    y = sum(h + 38 for h in heights[:row]) + 38
    x = col * (cw + 8)
    return Image.open(OLD / sheet).convert("RGB").crop((x, y, x + cw, y + heights[row]))


H50, H51, H52 = [520, 400, 640, 520, 440], [520, 640, 330, 460, 420], [700, 640, 700, 700]
grid([[("YOUR TRUCK", ref["five"].crop((190, 0, 1190, 560))), ("last attempt", panel("50_truck_vs_reference.png", 0, H50, 1)), ("NOW", subject("z_truck", "v_ref_hero.png"))],
      [("YOUR CONVOY", ref["hero"].crop((40, 60, 1730, 800))), ("last attempt", panel("51_convoy_vs_reference.png", 0, H51, 1)), ("NOW", subject("z_convoy", "v_ref_hero.png"))],
      [("YOUR ROBOT", ref["rw"].crop((90, 0, 500, 575))), ("last attempt", panel("52_robot_and_winged.png", 2, H52, 1)), ("NOW (cab and stacks on its back)", subject("z_robot_clean", "v_ref_front.png"))],
      [("YOUR WINGED", ref["rw"].crop((560, 0, 1210, 575))), ("last attempt", panel("52_robot_and_winged.png", 0, H52, 1)), ("NOW", subject("z_winged", "v_ref_front.png"))]],
     760, [470, 420, 620, 520], "60_yours_last_now.png")

grid([[("YOUR SIDE", ref["five"].crop((190, 567, 890, 880))), ("MODEL side", subject("z_truck", "v_ref_left.png"))],
      [("YOUR FRONT", ref["ft"].crop((75, 70, 695, 775))), ("MODEL front", subject("z_truck", "v_ref_front.png"))],
      [("YOUR REAR", ref["five"].crop((1340, 285, 1670, 555))), ("MODEL rear", subject("z_truck", "v_ref_rear.png"))],
      [("YOUR TOP", ref["ft"].crop((755, 140, 1745, 660))), ("MODEL top", subject("z_truck", "v_ref_top.png"))],
      [("MODEL convoy side", subject("z_convoy", "v_ref_left.png")), ("MODEL convoy from behind", subject("z_convoy", "v_ref_rear34.png"))],
      [("trailer parked, landing legs down", subject("z_trailer", "v_ref_left.png")), ("trailer parked", subject("z_trailer", "v_ref_hero.png"))]],
     900, [400, 640, 520, 440, 440, 420], "61_vehicles_all_views.png")

grid([[("robot, cab and stacks only", subject("z_robot_clean", "v_ref_three_quarter.png")), ("same, from behind", subject("z_robot_clean", "v_ref_rear34.png"))],
      [("every truck piece worn: front", subject("z_robot", "v_ref_front.png")), ("every truck piece worn: from behind", subject("z_robot", "v_ref_rear34.png"))],
      [("winged 3/4", subject("z_winged", "v_ref_three_quarter.png")), ("winged from behind", subject("z_winged", "v_ref_back.png"))]],
     900, [700, 700, 640], "62_robot_options_and_winged.png")

grid([[("robot - your filament", subject("z_robot_clean", "v_user_front.png")), ("winged - your filament", subject("z_winged", "v_user_front.png"))],
      [("truck - your filament", subject("z_truck", "v_user_hero.png")), ("convoy - your filament", subject("z_convoy", "v_user_hero.png"))]],
     900, [700, 520], "63_your_filament.png")
