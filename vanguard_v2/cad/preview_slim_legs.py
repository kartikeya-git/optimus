"""
PREVIEW ONLY (not part of the model): what "slim the inner legs" would look like.  Every leg and foot piece is cut by
the plane where the two straight legs would meet.  Usage: python preview_slim_legs.py <out_dir>
"""
import contextlib
import io
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Box, Location, Vector, export_stl  # noqa: E402

import kit  # noqa: E402
import model  # noqa: E402
import skeleton as sk  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    items = model.build()


def forbidden(body, side):
    """The space on the far side of the meeting plane, carried back from the neutral pose to the display pose."""
    box = Box(80, 200, 260).moved(Location((side * (0.15 - 40), 0, 80)))
    if body == "foot":
        length = math.hypot(sk.ANKLE[0] - sk.HIP[0], sk.ANKLE[2] - sk.HIP[2])
        return box.moved(Location(-Vector(side * (sk.HIP[0] - sk.ANKLE[0]), 0, (sk.HIP[2] - length) - sk.ANKLE[2])))
    return sk.add_lean(box, (side * sk.HIP[0], 0, sk.HIP[2]), side * sk.LEG_LEAN)


out, before, after, gone = [], 0.0, 0.0, 0
for name, colour, part in items:
    body = model.BODY[name]
    if body in sk.LEG_BODIES + ("foot",):
        side = -1 if name.endswith("_L") else 1
        before += part.volume
        cut = kit.keep(part - forbidden(body, side), 0.2)
        if cut is None:
            gone += 1
            continue
        part = cut
        after += part.volume
    out.append((name, colour, part))

dst = Path(sys.argv[1])
dst.mkdir(parents=True, exist_ok=True)
parts = []
for name, colour, part in model.export_scale(out):
    stl = dst / f"{name}.stl"
    export_stl(part, str(stl), tolerance=0.03, angular_tolerance=0.1)
    parts.append({"name": name, "region": model.REGION[name], "body": model.BODY[name], "color": colour, "stl": str(stl),
                  "volume": part.volume})
(dst / "scene.json").write_text(json.dumps({"user_colours": model.USER_COLOURS, "ref_colours": model.REF_COLOURS,
                                            "parts": parts}), encoding="utf-8")
print(f"slim-leg preview: {gone} small pieces removed completely, {100 * (1 - after / before):.0f}% of leg volume cut away")
