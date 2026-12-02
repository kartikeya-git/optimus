"""GIF and step sheet from the fold frames, ending on the winged robot.  python fold_media.py <fold_dir> <winged_png>"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

D, LAST = Path(sys.argv[1]), Path(sys.argv[2])
OUT = Path(__file__).resolve().parent.parent / "renders"
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 26)
data = json.loads((D / "frames.json").read_text(encoding="utf-8"))


def tagged(im, label):
    im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 44), fill=(17, 18, 22))
    d.text((14, 6), label, font=font, fill=(240, 241, 245))
    return im


frames, times = [], []
for k, fr in enumerate(data["frames"]):
    frames.append(tagged(Image.open(D / f"fold_{k:03d}.png"), fr["label"]))
    last_of_step = k + 1 == len(data["frames"]) or data["frames"][k + 1]["step"] != fr["step"]
    times.append(900 if last_of_step else 90)
end = Image.open(LAST).convert("RGB")
canvas = Image.new("RGB", frames[0].size, (113, 115, 128))
end.thumbnail((canvas.width, canvas.height - 44), Image.LANCZOS)
canvas.paste(end, ((canvas.width - end.width) // 2, 44 + (canvas.height - 44 - end.height) // 2))
frames.append(tagged(canvas, "9  Wings push onto the backpack, legs swing down as a rear stand"))
times.append(3200)
small = [f.resize((800, 512), Image.LANCZOS).quantize(colors=160, method=Image.MEDIANCUT) for f in frames]
small[0].save(OUT / "74_trailer_to_wings.gif", save_all=True, append_images=small[1:], duration=times, loop=0, optimize=True)
picks = [0] + [k for k in range(1, len(data["frames"])) if (k + 1 == len(data["frames"]) or data["frames"][k + 1]["step"] != data["frames"][k]["step"])]
chosen = [frames[k] for k in picks] + [frames[-1]]
cols = 2
cw, ch = 930, int(930 * 640 / 1000)
sheet = Image.new("RGB", (cw * cols + 8, (ch + 8) * ((len(chosen) + 1) // cols)), (17, 18, 22))
for i, f in enumerate(chosen):
    sheet.paste(f.resize((cw, ch), Image.LANCZOS), ((i % cols) * (cw + 8), (i // cols) * (ch + 8)))
sheet.save(OUT / "73_trailer_to_wings_steps.png")
print("gif frames", len(small), "sheet", sheet.size)
