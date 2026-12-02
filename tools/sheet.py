from pathlib import Path
import sys
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = []
for a in sys.argv[4:]:
    im = Image.open(a).convert("RGB"); im = im.resize((w, int(im.height * w / im.width))); ims.append((Path(a).parent.name + ' ' + Path(a).name, im))
rows = [ims[i:i+cols] for i in range(0, len(ims), cols)]
H = sum(max(i.height for _, i in r) + 22 for r in rows)
S = Image.new("RGB", (w * cols, H), (20, 22, 26)); d = ImageDraw.Draw(S); y = 0
for r in rows:
    for k, (n, im) in enumerate(r):
        S.paste(im, (k * w, y + 22)); d.text((k * w + 6, y + 5), n, fill=(255, 255, 255))
    y += max(i.height for _, i in r) + 22
S.save(out); print(out, S.size)
