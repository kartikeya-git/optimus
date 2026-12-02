"""
Two extra checks on the finished forms.
  1. Assembly order: repeatedly pull off any one module that can leave along a straight 36 mm path without running into
     what is still there.  Reversing the order found is a way to put the form together.
  2. Winged stance: whether the trailer gear can stand on its own rear supports, and what the robot's dock then holds.

  python assembly_order.py <cache> <report.json>
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

sys.path.insert(0, str(Path(__file__).resolve().parent))
import physics  # noqa: E402
import voxel  # noqa: E402

RES, CM3 = physics.RES, physics.CM3
LIMIT = 2.5                  # cm3 of new contact tolerated on the way out: pins, pegs and clearances still to be cut
DIRS = (("+x", (1, 0, 0)), ("-x", (-1, 0, 0)), ("+y", (0, 1, 0)), ("-y", (0, -1, 0)), ("+z", (0, 0, 1)), ("-z", (0, 0, -1)))


def pull_cost(keys, others, direction, reach=36.0, step=4.0):
    pts = voxel.centres_of(keys, RES)
    start = voxel.member(keys, others).sum() * CM3
    worst = 0.0
    for dist in np.arange(step, reach + 0.1, step):
        moved = voxel.keys_of(pts + np.array(direction) * dist, RES)
        worst = max(worst, voxel.member(moved, others).sum() * CM3 - start)
        if worst > LIMIT:
            break
    return worst


def order(groups, removable):
    present = dict(groups)
    left, taken = [m for m in removable if m in groups and len(groups[m])], []
    while left:
        found = None
        for m in sorted(left, key=lambda n: len(groups[n])):
            others = voxel.union([k for n, k in present.items() if n != m])
            for name, d in DIRS:
                cost = pull_cost(groups[m], others, d)
                if cost <= LIMIT:
                    found = (m, name, round(float(cost), 2))
                    break
            if found:
                break
        if not found:
            break
        taken.append(found)
        left.remove(found[0])
        del present[found[0]]
    return {"order": taken[::-1], "stuck": left}


def stance(winged):
    pack = {g: k for g, k in winged.items() if g.startswith("T:")}
    mass, com = physics.mass_and_com(pack)
    pts = np.concatenate([voxel.centres_of(k, RES) for k in pack.values() if len(k)])
    ground = min(pts[:, 2].min(), 0.0)
    feet = pts[pts[:, 2] < ground + 3.0][:, :2]
    hull = ConvexHull(feet)
    margin = min(-(e[0] * com[0] + e[1] * com[1] + e[2]) for e in hull.equations)
    return {"pack_mass_g": float(mass), "pack_com": com.round(1).tolist(),
            "prop_y": [float(feet[:, 1].min()), float(feet[:, 1].max())],
            "prop_x": [float(feet[:, 0].min()), float(feet[:, 0].max())], "pack_margin_mm": float(margin)}


def main():
    forms = physics.group_forms(sys.argv[1])
    out = {"stance": stance(forms["winged"])}
    print("winged stance:", out["stance"], flush=True)
    jobs = {
        "armour onto the robot": (forms["robot"], [g for g in forms["robot"] if g.startswith("+")]),
        "trailer gear onto the winged robot": (forms["winged"], [g for g in forms["winged"] if g.startswith("T:")]),
        "trailer modules": (forms["trailer"], [g for g in forms["trailer"] if g not in ("T:spine",)]),
    }
    for title, (groups, removable) in jobs.items():
        result = order(groups, removable)
        out[title] = result
        print(f"\n{title}: {len(result['order'])} of {len(removable)} found a straight-line place in the order", flush=True)
        print("  build order:", " -> ".join(f"{m.lstrip('T:+')}({d})" for m, d, _ in result["order"]))
        if result["stuck"]:
            print("  need their hinge, a split or a different path:", ", ".join(s.lstrip("T:+") for s in result["stuck"]))
    Path(sys.argv[2]).write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
