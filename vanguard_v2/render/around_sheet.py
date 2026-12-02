"""Usage: python around_sheet.py <scene_dir> <out.png> [views per row]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

d, out = Path(sys.argv[1]), sys.argv[2]
names = ["000", "045", "090", "135", "180", "225", "270", "315", "low", "high"]
labels = ["front", "front-right 45", "right side", "back-right", "back", "back-left", "left side", "front-left",
          "from below", "from above, rear"]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 5
W, H = 600, 800
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 22)
sheet = Image.new("RGB", (W * n, (H + 32) * ((len(names) + n - 1) // n)), (12, 14, 18))
dr = ImageDraw.Draw(sheet)
for i, (nm, label) in enumerate(zip(names, labels)):
    x, y = (i % n) * W, (i // n) * (H + 32)
    sheet.paste(Image.open(d / f"around_ref_{nm}.png").convert("RGB").resize((W, H), Image.LANCZOS), (x, y + 32))
    dr.text((x + 10, y + 3), label, fill=(240, 243, 247), font=font)
sheet.save(out)
print(out)
