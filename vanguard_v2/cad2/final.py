"""
Whole-pose checks with exact solids, balance, and the render scenes of this round.
python final.py <jointed_robot_cache> <truck_panel_dir> <out_dir>
"""
import itertools
import sys
from pathlib import Path

import numpy as np
from build123d import Compound  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body  # noqa: E402
import cache  # noqa: E402
import modes  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402
import tow  # noqa: E402
import wear  # noqa: E402
import wing  # noqa: E402
import wingsim  # noqa: E402

RHO, FILL = 1.25e-3, 0.40                  # g/mm3 and the share of the solid volume assumed printed


def clouds(items, key):
    d = {}
    for it in items:
        d.setdefault(key(it), []).append((it[0], it[2]))
    return {k: wingsim.Cloud(v) for k, v in d.items()}


def cross(title, a, b=None, floor=1.0):
    pairs = itertools.combinations(sorted(a), 2) if b is None else itertools.product(sorted(a), sorted(b))
    hits = []
    for ka, kb in pairs:
        v, worst = wingsim.overlap(a[ka], (a if b is None else b)[kb])
        if v > floor:
            hits.append((v, ka, kb))
    total = sum(h[0] for h in hits) / 1000
    print(f"{title:44s} {len(hits):3d} pairs, {total:6.2f} cm3" + ("" if not hits else "   worst: " + ", ".join(
        f"{a_} x {b_} {v / 1000:.2f}" for v, a_, b_ in sorted(hits, reverse=True)[:4])))
    return total


def balance(title, items, support):
    mass, com = 0.0, np.zeros(3)
    for it in items:
        for s in it[2].solids():
            c = s.center()
            m = s.volume * RHO * FILL
            mass += m
            com += m * np.array((c.X, c.Y, c.Z))
    com /= mass
    lo, hi = support
    front, back = com[1] - lo, hi - com[1]
    print(f"{title:30s} {mass / 1000:5.2f} kg   centre of mass y {com[1]:6.1f} z {com[2]:6.1f}   feet y {lo:.0f}..{hi:.0f}   "
          f"margin front {front:.0f} / back {back:.0f} mm   tips at {np.degrees(np.arctan2(min(front, back), com[2])):.0f} deg")


def floor_span(items, groups):
    ys = []
    for n, c, p, g in items:
        if g.startswith(groups):
            for v in p.vertices():
                if v.Z < 0.6:
                    ys.append(v.Y)
    return min(ys), max(ys)


def attach_paths(bare_c, worn_c, wing_c, steps=12):
    """The two hand movements on the robot: each wing pushed onto its hub, and each leg swung down as a rear stand."""
    t_ = np.radians(wing.TILT)
    for side, s in (("R", 1.0), ("L", -1.0)):
        mine = {k: c for k, c in wing_c.items() if k.endswith("_" + side) and k.startswith(("wall", "roof", "end", "gear", "blade"))}
        rest = [c for k, c in wing_c.items() if k not in mine] + list(bare_c.values()) + list(worn_c.values())
        peak = 0.0
        for d in np.linspace(45.0, 0.0, steps + 1):
            move = rig.T(s * d * np.cos(t_), 0.0, d * np.sin(t_))            # straight along the wing's own span
            v = 0.0
            for c in mine.values():
                m = c.moved(move)
                v += sum(wingsim.overlap(m, other)[0] for other in rest)
            peak = max(peak, v)
        print(f"wing {side} pushed 45 mm onto its hub: {steps + 1} positions, worst overlap {peak:.1f} mm3")
    core = wing.core_parts()
    to_robot = wing.core_matrix()
    for tag in "RL":
        bar = wingsim.Cloud([(n, p) for n, c, p in core[f"leg_{tag}"]])
        end = wing.prop_angle(Compound(children=[p.moved(rig.location(np.eye(4))) for _, _, p in core[f"leg_{tag}"]])) - 360.0
        others = [o for k, o in wing_c.items() if k != f"leg_{tag}"] + list(bare_c.values()) + list(worn_c.values())
        peak = (0.0, 0.0)
        for a_ in np.linspace(0.0, end, 3 * steps + 1):                       # swings away from the block, not through it
            m = bar.moved(to_robot @ rig.R((1, 0, 0), a_, (0.0, wing.PROP_PIVOT_Y, wing.CORE_Z[1])))
            v = sum(wingsim.overlap(m, o)[0] for o in others)
            if v > peak[0]:
                peak = (v, a_)
        print(f"rear stand {tag} swung {abs(end):.0f} deg: {3 * steps + 1} positions, worst overlap {peak[0]:.1f} mm3 at {peak[1]:.0f} deg")


def main(jc, bd, out):
    out = Path(out)
    meta, pieces = cache.load(jc), body.load(bd)
    tow.PIPE_Z = wing.PIPE_Z                                    # the cab's coupling socket sits at the new pipe height
    pieces["cab"].items = [i for i in pieces["cab"].items if not i[0].startswith("drawbar_")] + tow.cab_socket()
    w = rig.world(rig.ROBOT)
    bare = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), "core_" + m["body"]) for m in meta]
    worn = []
    for k, (items, m) in wear.plates(pieces, wear.CFG).items():
        worn += [(n, c, rig.place(p, m), k) for n, c, p in items]
    truck = modes.truck_items(meta, pieces)
    trailer, parked, winged = wing.trailer_items(), wing.trailer_items(parked=True), wing.winged_items()
    bare_c, worn_c, wing_c = (clouds(v, lambda i: i[3]) for v in (bare, worn, winged))
    print("overlaps between separate parts (exact solids)")
    cross("trailer, driving", clouds(trailer, lambda i: i[3]))
    cross("trailer, parked on its legs", clouds(parked, lambda i: i[3]))
    cross("truck against trailer (convoy)", clouds(truck, lambda i: i[3]), clouds(trailer, lambda i: i[3]))
    cross("wings and backpack among themselves", wing_c)
    cross("worn truck pieces against the robot", worn_c, bare_c)
    cross("worn truck pieces among themselves", worn_c)
    cross("wings and backpack against the robot", wing_c, bare_c)
    cross("wings and backpack against worn pieces", wing_c, worn_c)
    robot = bare + worn
    winged_all = robot + winged
    attach_paths(bare_c, worn_c, wing_c)
    print("\nbalance (40 % of solid volume at 1.25 g/cm3)")
    feet = floor_span(robot, ("core_foot", "core_ankle"))
    balance("robot with worn pieces", robot, feet)
    legs = floor_span(winged_all, ("leg_",))
    print(f"rear stand feet touch the floor at y {legs[0]:.0f}..{legs[1]:.0f}")
    balance("winged, feet only", winged_all, feet)
    balance("winged, rear stand down", winged_all, (feet[0], legs[1]))
    pack = sum(s.volume for i in winged for s in i[2].solids()) * RHO * FILL
    one = sum(s.volume for i in winged if i[3].endswith("_R") for s in i[2].solids()) * RHO * FILL
    com_x = sum(s.volume * s.center().X for i in winged if i[3].endswith("_R") for s in i[2].solids()) * RHO * FILL / one
    print(f"one wing {one:.0f} g, its weight {com_x - wing.ROOT_AT[0]:.0f} mm out from the hinge = "
          f"{one * 9.81e-3 * (com_x - wing.ROOT_AT[0]) / 1000:.2f} Nm (held by two pegs, not by friction); wings + backpack {pack / 1000:.2f} kg")
    sizes = {"trailer": trailer, "convoy": truck + trailer, "robot": robot, "winged": winged_all}
    print()
    for k, v in sizes.items():
        lo, hi = wear.bounds([i[:3] for i in v])
        print(f"{k:10s} W x L x H  {hi[0] - lo[0]:.0f} x {hi[1] - lo[1]:.0f} x {hi[2] - lo[2]:.0f} mm")
    scene.write(out / "n_truck", truck)
    scene.write(out / "n_trailer", parked)
    scene.write(out / "n_convoy", truck + trailer)
    scene.write(out / "n_robot", robot)
    scene.write(out / "n_winged", winged_all)


if __name__ == "__main__":
    main(*sys.argv[1:4])
