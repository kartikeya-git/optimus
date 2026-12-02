"""GIF and the seven-step sheet under your seven steps.  python barn_media.py <anim_dir>"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

D = Path(sys.argv[1])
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
    times.append((3000 if k + 1 == len(data["frames"]) else 1100) if last else 90)
    if last:
        ends.append(k)
small = [f.resize((800, 512), Image.LANCZOS).quantize(colors=160, method=Image.MEDIANCUT) for f in frames]
small[0].save(OUT / "92_barn_door_transformation.gif", save_all=True, append_images=small[1:], duration=times, loop=0, optimize=True)

cw, ch = 930, int(930 * 640 / 1000)
W = cw * 2 + 8
ref = Image.open(ROOT / "reference_v20" / "01_seven_step_transformation.webp").convert("RGB")
ref = ref.resize((W, int(ref.height * W / ref.width)), Image.LANCZOS)
chosen = [frames[k] for k in ends]
rows = (len(chosen) + 1) // 2
sheet = Image.new("RGB", (W, ref.height + 78 + rows * (ch + 8)), (17, 18, 22))
d = ImageDraw.Draw(sheet)
d.text((10, 6), "YOUR reference steps", font=font, fill=(240, 241, 245))
sheet.paste(ref, (0, 42))
d.text((10, ref.height + 48), "NOW: the same jointed model that was collision tested", font=font, fill=(240, 241, 245))
for i, f in enumerate(chosen):
    x = (i % 2) * (cw + 8) if i < len(chosen) - 1 or len(chosen) % 2 == 0 else (W - cw) // 2
    sheet.paste(f.resize((cw, ch), Image.LANCZOS), (x, ref.height + 78 + (i // 2) * (ch + 8)))
sheet.save(OUT / "91_seven_steps.png")
print("gif frames", len(small), "sheet", sheet.size)
