"""
Export a vehicle scene.  Usage: python vehicle.py <out_dir> <truck|convoy|trailer|armored|wings>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import export_stl  # noqa: E402

import model  # noqa: E402
import truck  # noqa: E402


def items_for(mode):
    if mode in ("trailerform", "convoyform"):
        import trailerform
        return trailerform.build("convoy" if mode == "convoyform" else "trailer", verbose=True)
    if mode == "truckform":
        import truckform
        return truckform.build(verbose=True)
    if mode == "truck":
        return truck.build()
    import trailer
    return trailer.build(mode)


def main():
    dst, mode = Path(sys.argv[1]), sys.argv[2]
    dst.mkdir(parents=True, exist_ok=True)
    items = items_for(mode)
    parts, invalid = [], []
    lo, hi = [1e9] * 3, [-1e9] * 3
    for name, colour, part, group in items:
        if not part.is_valid or not part.solids():
            invalid.append(name)
        bb = part.bounding_box()
        lo = [min(a, b) for a, b in zip(lo, (bb.min.X, bb.min.Y, bb.min.Z))]
        hi = [max(a, b) for a, b in zip(hi, (bb.max.X, bb.max.Y, bb.max.Z))]
        stl = dst / f"{group}__{name}.stl"
        export_stl(part, str(stl), tolerance=0.04, angular_tolerance=0.12)
        parts.append({"name": f"{group}__{name}", "region": group, "body": group, "color": colour, "stl": str(stl),
                      "volume": part.volume})
    (dst / "scene.json").write_text(json.dumps({"user_colours": model.USER_COLOURS, "ref_colours": model.REF_COLOURS,
                                                "parts": parts}), encoding="utf-8")
    print(f"{mode}: pieces {len(items)}  invalid: {invalid}")
    print("size mm  W x L x H = " + " x ".join(f"{hi[i] - lo[i]:.1f}" for i in range(3))
          + f"   y {lo[1]:.1f}..{hi[1]:.1f}  z {lo[2]:.1f}..{hi[2]:.1f}")


if __name__ == "__main__":
    main()
