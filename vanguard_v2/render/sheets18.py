"""
Sheets for the rebuilt truck / trailer (reference_v18).  Usage:
  python sheets18.py maps  <scratch_dir>   write "same parts" colour-map scenes (map_cv, map_ar) from cv and ar
  python sheets18.py sheets <scratch_dir>  compose renders/40..44 from the rendered folders
Folders: tf truck, cv convoy, rb robot, ar winged, final_robot = robot before this change.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
CMD, S = sys.argv[1], Path(sys.argv[2])
OUT = ROOT / "vanguard_v2" / "renders"
EQUIP = ("wing", "blade", "core", "cannon")

if CMD == "maps":
    for src, dst in (("cv", "map_cv"), ("ar", "map_ar")):
        desc = json.loads((S / src / "scene.json").read_text(encoding="utf-8"))
        for part in desc["parts"]:
            if part["region"] in EQUIP:
                part["color"] = "A"
            elif part["color"] != "K":
                part["color"] = "G"
        (S / dst).mkdir(exist_ok=True)
        (S / dst / "scene.json").write_text(json.dumps(desc), encoding="utf-8")
    print("maps written")
    sys.exit()

font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 24)
ref = {n: Image.open(ROOT / "reference_v18" / f).convert("RGB") for n, f in
       (("five", "01_truck_5view.webp"), ("ft", "02_truck_front_top.webp"), ("cft", "03_convoy_front_top.webp"),
        ("hero", "04_convoy_hero.webp"))}


def img(folder, name):
    return Image.open(S / folder / name).convert("RGB")


def subject(folder, name, pad=14):
    """Crop a render to the model (the floor and sky gradients are soft; the model has hard edges)."""
    from PIL import ImageFilter
    im = img(folder, name)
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


grid([[("YOUR TRUCK", ref["five"].crop((190, 0, 1190, 560))), ("REBUILT MODEL", subject("tf", "v_ref_hero.png"))],
      [("YOUR SIDE", ref["five"].crop((190, 567, 890, 880))), ("MODEL side", subject("tf", "v_ref_left.png"))],
      [("YOUR FRONT", ref["ft"].crop((75, 70, 695, 775))), ("MODEL front", subject("tf", "v_ref_front.png"))],
      [("YOUR REAR", ref["five"].crop((1340, 285, 1670, 555))), ("MODEL rear", subject("tf", "v_ref_rear.png"))],
      [("YOUR TOP", ref["ft"].crop((755, 140, 1745, 660))), ("MODEL top", subject("tf", "v_ref_top.png"))]],
     900, [520, 400, 640, 520, 440], "40_truck_vs_reference.png")

grid([[("YOUR CONVOY", ref["hero"].crop((40, 60, 1730, 800))), ("REBUILT MODEL", subject("cv", "v_ref_hero.png"))],
      [("YOUR FRONT", ref["cft"].crop((60, 90, 560, 790))), ("MODEL front", subject("cv", "v_ref_front.png"))],
      [("YOUR TOP", ref["cft"].crop((600, 250, 1760, 610))), ("MODEL top", subject("cv", "v_ref_top.png"))],
      [("MODEL side", subject("cv", "v_ref_left.png")), ("MODEL from behind", subject("cv", "v_ref_rear34.png"))]],
     900, [520, 640, 330, 460], "41_convoy_vs_reference.png")

grid([[("truck - your filament", subject("tf", "v_user_hero.png")), ("convoy - your filament", subject("cv", "v_user_hero.png"))],
      [("robot", subject("rb", "v_user_front.png")), ("winged", subject("ar", "v_user_front.png"))]],
     900, [560, 720], "42_your_filament.png")

grid([[("WINGED: orange = wings, blades, backpack, cannons", subject("map_ar", "v_user_rear34.png")),
       ("TRAILER: the same orange pieces, moved on their joints", subject("map_cv", "v_user_hero.png"))],
      [("winged, from the front", subject("map_ar", "v_user_front.png")), ("convoy, side", subject("map_cv", "v_user_left.png"))]],
     900, [640, 520], "43_same_parts_winged_and_trailer.png")

grid([[("robot BEFORE (39 mm wheels)", subject("final_robot", "v_ref_front.png")), ("robot NOW (truck's 46 mm wheels)", subject("rb", "v_ref_front.png"))],
      [("from behind, BEFORE", subject("final_robot", "v_ref_rear34.png")), ("from behind, NOW", subject("rb", "v_ref_rear34.png"))],
      [("winged NOW", subject("ar", "v_ref_front.png")), ("winged NOW, from behind", subject("ar", "v_ref_rear34.png"))]],
     820, [760, 760, 700], "44_robot_and_winged_update.png")
