"""Frames -> captioned GIF and a stage sheet.  python make_gif.py <anim_dir> <out.gif> <sheet.png>"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

D, GIF, SHEET = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
anim = json.loads((D / "anim.json").read_text(encoding="utf-8"))
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 24)
small = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 19)
frames, ends = [], {}
for i, f in enumerate(anim["frames"]):
    im = Image.open(D / f"f{i:03d}.png").convert("RGB")
    ends[f["stage"]] = (f["title"], im.copy())
    ImageDraw.Draw(im).rectangle((0, 0, im.width, 40), fill=(12, 14, 18))
    ImageDraw.Draw(im).text((12, 4), f"{f['stage']:2d}.  {f['title']}", fill=(240, 243, 247), font=font)
    frames.append(im.resize((660, 495), Image.LANCZOS))
durations = [110] * len(frames)
durations[0] = 1200
durations[-1] = 2200
for i in range(1, len(frames) - 1):
    if anim["frames"][i]["stage"] != anim["frames"][i + 1]["stage"]:
        durations[i] = 450
sequence = frames + frames[-2:0:-1]                       # play forward, then back to the robot
durations = durations + [80] * (len(frames) - 2)
palette = [f.quantize(colors=192, method=Image.MEDIANCUT) for f in sequence]
palette[0].save(GIF, save_all=True, append_images=palette[1:], duration=durations, loop=0, optimize=True)

keys = sorted(ends)
cols = 4
w, h = 440, 330
sheet = Image.new("RGB", (cols * w + (cols - 1) * 6, ((len(keys) + cols - 1) // cols) * (h + 34)), (12, 14, 18))
draw = ImageDraw.Draw(sheet)
for n, k in enumerate(keys):
    x, y = (n % cols) * (w + 6), (n // cols) * (h + 34)
    title, im = ends[k]
    sheet.paste(im.resize((w, h), Image.LANCZOS), (x, y + 34))
    draw.text((x + 6, y + 6), f"{k}. {title}"[:40] + ("..." if len(title) > 37 else ""), fill=(240, 243, 247), font=small)
sheet.save(SHEET)
print("gif", GIF, "sheet", SHEET)
