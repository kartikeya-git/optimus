"""
Export the robot -> truck transformation for rendering.   python animate.py <cache> <out_dir> [steps_per_stage]
Each motion group is written once in its own frame; every frame of the animation is a list of group matrices
computed by the same rig and unit hinges the collision simulator uses.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import export_stl  # noqa: E402

import assembly  # noqa: E402
import model  # noqa: E402
import rig  # noqa: E402
import sequence  # noqa: E402
import units  # noqa: E402


def base(t, lift):
    """Rigid lay-down of the whole finished figure from standing (t=0) onto its wheels (t=1)."""
    m = rig.R((1, 0, 0), 90.0 * t)
    return rig.T(0, (rig.spec.YH + 205.0) * t, rig.spec.ZH * t + lift) @ m


def main():
    cache_dir, dst = sys.argv[1], Path(sys.argv[2])
    steps = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    dst.mkdir(parents=True, exist_ok=True)
    core, armour = assembly.load(cache_dir)
    groups, refs, corners = [], {}, {}
    for m in core:
        k = rig.key_of(m)
        refs.setdefault(f"{k[0]}{k[1]:+d}", ("core", k, []))[2].append((m["name"], m["color"], m["part"]))
    for u in armour:
        refs["unit_" + u.name] = ("unit", u, u.pieces)
    for gname, (kind, ref, pieces) in refs.items():
        parts, pts = [], []
        for i, (n, c, p) in enumerate(pieces):
            stl = dst / f"{gname}__{i}.stl"
            export_stl(p, str(stl), tolerance=0.08, angular_tolerance=0.2)
            parts.append({"stl": str(stl), "color": c})
            b = p.bounding_box()
            pts += [(x, y, z) for x in (b.min.X, b.max.X) for y in (b.min.Y, b.max.Y) for z in (b.min.Z, b.max.Z)]
        groups.append({"name": gname, "parts": parts})
        corners[gname] = np.array(pts)

    def solve(pose):
        w = rig.world({**pose, "lie": 0})
        out = {}
        for gname, (kind, ref, _) in refs.items():
            out[gname] = (w[ref] if ref in w else w[(ref[0], 0)]) if kind == "core" else units.matrix(ref, w, pose)
        return out

    frames, last = [], None
    for stage, title, t, pose in sequence.frames(armour, steps):
        frames.append({"stage": stage, "title": title, "mats": solve(pose)})
        last = pose
    stand = solve(last)
    for n in range(1, steps + 5):
        t = n / (steps + 4)
        b = base(t, 0.0)
        low = min(rig.apply(b @ stand[g], corners[g])[:, 2].min() for g in refs)
        lift = -low if low < 0 or t >= 1 else 0.0
        frames.append({"stage": len(sequence.stages(armour)) + 1, "title": "Lie down onto the wheels",
                       "mats": {g: base(t, lift) @ m for g, m in stand.items()}})
    span = 0.0
    for f in frames:                                      # the camera follows the middle of the model in each frame
        pts = np.concatenate([rig.apply(f["mats"][g], corners[g]) for g in refs])
        a, b = pts.min(0), pts.max(0)
        f["centre"] = ((a + b) / 2).tolist()
        span = max(span, float(np.linalg.norm(b - a)) * 0.86)
    for f in frames:
        f["mats"] = {g: [float(v) for v in m.ravel()] for g, m in f["mats"].items()}
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for f in frames[::3] + [frames[-1]]:
        for g in refs:
            p = rig.apply(np.array(f["mats"][g]).reshape(4, 4), corners[g])
            lo, hi = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0))
    (dst / "anim.json").write_text(json.dumps({"colours": model.REF_COLOURS, "groups": groups, "frames": frames,
                                               "lo": lo.tolist(), "hi": hi.tolist(), "span": span}), encoding="utf-8")
    print(f"animation: {len(groups)} groups, {len(frames)} frames")


if __name__ == "__main__":
    main()
