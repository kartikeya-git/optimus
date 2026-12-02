"""
Build Vanguard V2 (robot appearance model, 300 mm) and export one STL per piece + scene.json.
Not yet jointed or printable: this stage is the look. Usage: python model.py <out_dir>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Plane, export_stl, mirror, scale  # noqa: E402

import arms  # noqa: E402
import head  # noqa: E402
import kit  # noqa: E402
import legs  # noqa: E402
import shoulder  # noqa: E402
import skeleton  # noqa: E402
import torso  # noqa: E402
import waist  # noqa: E402

USER_COLOURS = {"A": (0.80, 0.23, 0.020), "B": (0.055, 0.180, 0.110), "W": (0.70, 0.69, 0.66),
                "G": (0.19, 0.21, 0.24), "K": (0.022, 0.025, 0.030), "L": (0.90, 0.88, 0.80)}
REF_COLOURS = {**USER_COLOURS, "A": (0.50, 0.012, 0.012), "B": (0.012, 0.045, 0.28), "G": (0.30, 0.31, 0.34),
               "L": (1.0, 0.45, 0.02)}


REGION = {}       # piece name -> region module that made it
BODY = {}         # piece name -> rigid body (see skeleton.body_of)

# armour traced a degree or two off its limb line is swung onto it: body -> (pivot, extra outward lean in degrees)
ALIGN = {"shin": (skeleton.KNEE, -1.0), "upper_arm": (skeleton.ELBOW, 1.9), "forearm": (skeleton.ELBOW, -1.1)}
JOINT_FEATURES = ("knee_disc", "ankle_disc", "tyre", "hub", "shin_axle", "elbow_drum", "elbow_end", "elbow_pin", "arm_swivel_ring")


def build():
    kit.M.clear()
    kit.THICK.clear()
    REGION.clear()
    for region in (head, torso, shoulder, arms, waist, legs):
        before = set(kit.M)
        region.build()
        REGION.update({n: region.__name__ for n in kit.M if n not in before})
        print(f"  built {region.__name__}: {len(kit.M)} masses so far", flush=True)
    BODY.clear()
    for name, entry in kit.M.items():
        body = skeleton.body_of(name, REGION[name])
        BODY[name] = body
        if body in ALIGN and not name.startswith(JOINT_FEATURES):
            pivot, delta = ALIGN[body]
            entry[1] = skeleton.add_lean(entry[1], pivot, delta)
    out = []
    for name, (colour, part, is_pair) in kit.M.items():
        if is_pair:
            out.append((f"{name}_R", colour, part))
            out.append((f"{name}_L", colour, mirror(part, about=Plane.YZ)))
            REGION[f"{name}_R"] = REGION[f"{name}_L"] = REGION[name]
            BODY[f"{name}_R"] = BODY[f"{name}_L"] = BODY[name]
        else:
            out.append((name, colour, part))
    return out


def neutral(items):
    """The same pieces posed with straight, vertical limbs (design scale in, design scale out)."""
    return [(n, c, skeleton.to_neutral(p, BODY[n], -1 if n.endswith("_L") else 1)) for n, c, p in items]


def export_scale(items):
    return [(n, c, scale(p, by=kit.K, about=(0, 0, 0))) for n, c, p in items]


def main():
    dst = Path(sys.argv[1])
    dst.mkdir(parents=True, exist_ok=True)
    items = build()
    if "--neutral" in sys.argv:
        items = neutral(items)
    items = export_scale(items)
    parts, invalid = [], []
    lo, hi = [1e9] * 3, [-1e9] * 3
    for name, colour, part in items:
        if not part.is_valid or not part.solids():
            invalid.append(name)
        bb = part.bounding_box()
        lo = [min(a, b) for a, b in zip(lo, (bb.min.X, bb.min.Y, bb.min.Z))]
        hi = [max(a, b) for a, b in zip(hi, (bb.max.X, bb.max.Y, bb.max.Z))]
        stl = dst / f"{name}.stl"
        export_stl(part, str(stl), tolerance=0.03, angular_tolerance=0.1)
        parts.append({"name": name, "region": REGION[name], "body": BODY[name], "color": colour, "stl": str(stl), "volume": part.volume})
    (dst / "scene.json").write_text(json.dumps({"user_colours": USER_COLOURS, "ref_colours": REF_COLOURS,
                                                "parts": parts}), encoding="utf-8")
    print(f"pieces: {len(items)}  invalid: {invalid}")
    print("size mm  W x D x H = " + " x ".join(f"{hi[i] - lo[i]:.1f}" for i in range(3)) + f"   zmin={lo[2]:.2f}")


if __name__ == "__main__":
    main()
