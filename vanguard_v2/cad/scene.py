"""Write posed pieces as STL + scene.json for the renderer."""
import json
from pathlib import Path

from build123d import export_stl

import model


def write(dst, items, tolerance=0.05):
    """items: (name, colour, part, group)."""
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    parts, lo, hi = [], [1e9] * 3, [-1e9] * 3
    for name, colour, part, group in items:
        bb = part.bounding_box()
        lo = [min(a, b) for a, b in zip(lo, (bb.min.X, bb.min.Y, bb.min.Z))]
        hi = [max(a, b) for a, b in zip(hi, (bb.max.X, bb.max.Y, bb.max.Z))]
        stl = dst / f"{group}__{name}.stl"
        export_stl(part, str(stl), tolerance=tolerance, angular_tolerance=0.15)
        parts.append({"name": f"{group}__{name}", "region": group, "body": group, "color": colour, "stl": str(stl),
                      "volume": 0})
    (dst / "scene.json").write_text(json.dumps({"user_colours": model.USER_COLOURS, "ref_colours": model.REF_COLOURS,
                                                "parts": parts}), encoding="utf-8")
    print(f"scene {dst.name}: {len(items)} pieces, size {[round(h - l, 1) for l, h in zip(lo, hi)]}, "
          f"x {lo[0]:.0f}..{hi[0]:.0f} y {lo[1]:.0f}..{hi[1]:.0f} z {lo[2]:.0f}..{hi[2]:.0f}")
