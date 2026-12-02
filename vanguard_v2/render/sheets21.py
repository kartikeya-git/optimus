"""Comparison sheets renders/70..72 : your reference, the last version, now.   python sheets21.py <work_dir>"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
W = Path(sys.argv[1])
OUT = ROOT / "vanguard_v2" / "renders"
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 24)


def ref(p, box):
    return Image.open(ROOT / p).convert("RGB").crop(box)


def subject(path, pad=14):
    im = Image.open(path).convert("RGB")
    edges = im.convert("L").filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 38 else 0)
    x0, y0, x1, y1 = edges.crop((4, 4, im.width - 4, im.height - 4)).getbbox()
    return im.crop((max(x0 + 4 - pad, 0), max(y0 + 4 - pad, 0), min(x1 + 4 + pad, im.width), min(y1 + 4 + pad, im.height)))


def old(sheet, box):
    return Image.open(OUT / sheet).convert("RGB").crop(box)


def grid(rows, out, width=1860, row_h=None):
    """rows: [[(label, image), ...]]; every row is scaled to one height that makes it fill the width."""
    laid = []
    for row in rows:
        gap = 8
        h = (width - gap * (len(row) - 1)) / sum(i.width / i.height for _, i in row)
        h = int(min(h, row_h or 640))
        laid.append([(l, i.resize((int(i.width * h / i.height), h), Image.LANCZOS)) for l, i in row])
    total = sum(r[0][1].height + 36 for r in laid) + 8
    sheet = Image.new("RGB", (width, total), (17, 18, 22))
    d = ImageDraw.Draw(sheet)
    y = 4
    for r in laid:
        w = sum(i.width for _, i in r) + 8 * (len(r) - 1)
        x = max((width - w) // 2, 0)
        for label, im in r:
            d.text((x + 4, y + 2), label, font=font, fill=(235, 236, 240))
            sheet.paste(im, (x, y + 34))
            x += im.width + 8
        y += r[0][1].height + 36
    sheet.save(OUT / out)
    print(out, sheet.size)


def half(sheet, row, col, rows=3, cols=2):
    im = Image.open(OUT / sheet).convert("RGB")
    cw, ch = im.width // cols, im.height // rows
    return im.crop((col * cw + 4, row * ch + 40, (col + 1) * cw - 4, (row + 1) * ch - 4))


rw = "reference_v17/01_robot_standard_and_winged_updated.webp"
grid([[("YOUR robot", ref(rw, (60, 0, 500, 545))),
       ("LAST version, from behind", half("62_robot_options_and_winged.png", 0, 1)),
       ("NOW, from behind", subject(W / "n_robot" / "v_ref_back.png"))],
      [("NOW, front", subject(W / "n_robot" / "v_ref_front.png")), ("NOW, three-quarter", subject(W / "n_robot" / "v_ref_three_quarter.png")),
       ("NOW, rear three-quarter", subject(W / "n_robot" / "v_ref_rear34.png"))]], "70_robot_no_backpack.png")
grid([[("YOUR winged robot", ref(rw, (560, 0, 1210, 545))), ("NOW, front", subject(W / "n_winged" / "v_ref_front.png"))],
      [("LAST version, from behind", half("62_robot_options_and_winged.png", 2, 1)), ("NOW, from behind", subject(W / "n_winged" / "v_ref_back.png"))],
      [("NOW, three-quarter", subject(W / "n_winged" / "v_ref_three_quarter.png")), ("NOW, rear three-quarter", subject(W / "n_winged" / "v_ref_rear34.png"))]],
     "71_winged.png")
hero = ref("reference_v18/04_convoy_hero.webp", (40, 60, 1730, 800))
grid([[("YOUR convoy", hero), ("NOW", subject(W / "n_convoy" / "v_ref_hero.png"))],
      [("NOW, side", subject(W / "n_convoy" / "v_ref_left.png"))],
      [("NOW, trailer parked on its legs", subject(W / "n_trailer" / "v_ref_hero.png")), ("NOW, trailer from behind", subject(W / "n_trailer" / "v_ref_rear34.png"))]],
     "72_convoy_and_trailer.png")
