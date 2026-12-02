"""
Make the truck pieces separable: where two of them share space, the lower one in this list is cut back to the
other's surface (the cut faces are hidden inside the joint line).
Usage: python separate.py <body_in> <body_out>
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Compound  # noqa: E402

import body  # noqa: E402

ORDER = ("nose", "side_R", "side_L", "pod_R", "pod_L", "deck", "stack_R", "stack_L", "cab")


def meet(a, b):
    return not (a.min.X > b.max.X or a.max.X < b.min.X or a.min.Y > b.max.Y or a.max.Y < b.min.Y
                or a.min.Z > b.max.Z or a.max.Z < b.min.Z)


def separate(pieces):
    done, cuts = [], 0
    for key in ORDER:
        kept = []
        for name, colour, part in pieces[key].items:
            bb = part.bounding_box()
            for solid, sb in done:
                if part is None or not meet(bb, sb):
                    continue
                hit = part & solid
                if hit is None or sum(s.volume for s in hit.solids()) < 3.0:
                    continue
                left = part - solid
                sols = [s for s in left.solids() if s.volume > 8.0] if left is not None else []
                part = None if not sols else (sols[0] if len(sols) == 1 else Compound(children=sols))
                cuts += 1
                if part is not None:
                    bb = part.bounding_box()
            if part is not None:
                kept.append((name, colour, part))
        pieces[key].items = kept
        done += [(p, p.bounding_box()) for _, _, p in kept]
        print(f"  {key:8s} done, {cuts} cuts so far", flush=True)
    return pieces


if __name__ == "__main__":
    body.save(separate(body.load(sys.argv[1])), sys.argv[2])
