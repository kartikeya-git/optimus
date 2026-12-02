"""GIF and six-step sheet of the snap-apart transformation.  python snap_media.py <anim_dir> <winged_png>"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

D, LAST = Path(sys.argv[1]), Path(sys.argv[2])
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "vanguard_v2" / "renders"
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 26)
data = json.loads((D / "frames.json").read_text(encoding="utf-8"))


def tagged(im, label):
    im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 44), fill=(17, 18, 22))
    d.text((14, 6), label, font=font, fill=(240, 241, 245))
    return im


frames, times, ends = [], [], []
for k, fr in enumerate(data["frames"]):
    frames.append(tagged(Image.open(D / f"fold_{k:03d}.png"), fr["label"]))
    last = k + 1 == len(data["frames"]) or data["frames"][k + 1]["step"] != fr["step"]
    times.append(1200 if last else 90)
    if last:
        ends.append(k)
end = Image.open(LAST).convert("RGB")
canvas = Image.new("RGB", frames[0].size, (113, 115, 128))
end.thumbnail((canvas.width, canvas.height - 44), Image.LANCZOS)
canvas.paste(end, ((canvas.width - end.width) // 2, 44 + (canvas.height - 44 - end.height) // 2))
frames.append(tagged(canvas, "6  Merged: wings, cannons and leg armour on the robot"))
times.append(3500)
small = [f.resize((800, 512), Image.LANCZOS).quantize(colors=160, method=Image.MEDIANCUT) for f in frames]
small[0].save(OUT / "83_snap_transformation.gif", save_all=True, append_images=small[1:], duration=times, loop=0, optimize=True)

chosen = [frames[k] for k in ends] + [frames[-1]]
cw, ch = 930, int(930 * 640 / 1000)
ref = Image.open(ROOT / "reference_v19" / "01_trailer_to_wings_and_armor.webp").convert("RGB").crop((0, 305, 1536, 605))
W = cw * 2 + 8
ref = ref.resize((W, int(ref.height * W / ref.width)), Image.LANCZOS)
rows = (len(chosen) + 1) // 2
sheet = Image.new("RGB", (W, ref.height + 78 + rows * (ch + 8)), (17, 18, 22))
d = ImageDraw.Draw(sheet)
d.text((10, 6), "YOUR steps", font=font, fill=(240, 241, 245))
sheet.paste(ref, (0, 42))
d.text((10, ref.height + 48), "NOW", font=font, fill=(240, 241, 245))
for i, f in enumerate(chosen):
    sheet.paste(f.resize((cw, ch), Image.LANCZOS), ((i % 2) * (cw + 8), ref.height + 78 + (i // 2) * (ch + 8)))
sheet.save(OUT / "82_snap_steps.png")
print("gif frames", len(small), "sheet", sheet.size)
