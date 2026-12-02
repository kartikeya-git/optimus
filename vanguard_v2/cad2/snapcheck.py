"""
Checks of the snap-apart trailer, with exact solids, and the render scenes.
python snapcheck.py <jointed_robot_cache> <truck_panel_dir> <out_dir>
"""
import itertools
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body  # noqa: E402
import cache  # noqa: E402
import modes  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402
import snapkit  # noqa: E402
import tow  # noqa: E402
import wear  # noqa: E402
import wingsim  # noqa: E402

RHO, FILL, BED = 1.25e-3, 0.40, 250.0


def clouds(items):
    d = {}
    for n, c, p, g in items:
        d.setdefault(g, []).append((n, p))
    return {k: wingsim.Cloud(v) for k, v in d.items()}


def check(title, a, b=None, floor=1.0):
    pairs = itertools.combinations(sorted(a), 2) if b is None else itertools.product(sorted(a), sorted(b))
    hits = []
    for ka, kb in pairs:
        v, _ = wingsim.overlap(a[ka], (a if b is None else b)[kb])
        if v > floor:
            hits.append((v, ka, kb))
    total = sum(h[0] for h in hits) / 1000
    print(f"  {title:46s} {len(hits):2d} pairs {total:6.2f} cm3" + ("" if not hits else "   worst: " + ", ".join(
        f"{x} x {y} {v / 1000:.2f}" for v, x, y in sorted(hits, reverse=True)[:3])))
    return total


def mass_com(items):
    mass, com = 0.0, np.zeros(3)
    for it in items:
        for s in it[2].solids():
            c = s.center()
            m = s.volume * RHO * FILL
            mass += m
            com += m * np.array((c.X, c.Y, c.Z))
    return mass, com / mass


def floor_points(items, prefix):
    ys = [v.Y for n, c, p, g in items if g.startswith(prefix) for v in p.vertices() if v.Z < 0.8]
    return (min(ys), max(ys)) if ys else None


def bed_size(items):
    """Smallest square the piece fits in when laid on its flattest side and turned on the plate -> (side, height)."""
    pts = []
    for _, _, p in items:
        v, _tri = p.tessellate(0.25, 0.3)
        pts.extend((q.X, q.Y, q.Z) for q in v)
    pts = np.array(pts)
    up = int(np.argmin(np.ptp(pts, axis=0)))          # lying on its flattest side, never stood on end
    flat = np.delete(pts, up, axis=1)
    best = None
    for a in np.radians(np.arange(0.0, 90.0, 1.0)):
        r = flat @ np.array(((np.cos(a), -np.sin(a)), (np.sin(a), np.cos(a))))
        side = max(np.ptp(r[:, 0]), np.ptp(r[:, 1]))
        if best is None or side < best[0]:
            best = (side, np.ptp(pts[:, up]))
    return best


def main(jc, bd, out):
    out = Path(out)
    meta, panels = cache.load(jc), body.load(bd)
    tow.PIPE_Z = snapkit.PIPE_Z
    panels["cab"].items = [i for i in panels["cab"].items if not i[0].startswith("drawbar_")] + tow.cab_socket()
    w = rig.world(rig.ROBOT)
    bare = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), "core_" + m["body"]) for m in meta]
    worn = []
    for k, (items, m) in wear.plates(panels, wear.CFG).items():
        worn += [(n, c, rig.place(p, m), k) for n, c, p in items]
    truck = modes.truck_items(meta, panels)
    P, M = snapkit.kit_pieces()
    tr, wg = snapkit.trailer_items(P), snapkit.winged_items(P, M)
    print(f"snap-apart pieces: {len(P)}   without a place on the winged robot: {snapkit.unplaced(P, M) or 'none'}")
    print("overlaps between separate pieces (exact solids)")
    ct, cw = clouds(tr), clouds(wg)
    check("trailer", ct)
    check("truck against trailer (convoy)", clouds(truck), ct)
    check("winged: trailer pieces among themselves", cw)
    check("winged: trailer pieces against the bare robot", cw, clouds(bare))
    check("winged: trailer pieces against worn truck pieces", cw, clouds(worn))

    print("two-layer blades shutting")
    for tag in ("up", "lo"):
        side, roof = ct[f"{tag}_side_R"], ct[f"{tag}_roof_R"]
        worst = max((wingsim.overlap(side, roof.moved(snapkit.fold_matrix(float(t))))[0], float(t)) for t in np.linspace(0, 1, 31))
        print(f"  {tag} blade, 31 positions: worst {worst[0]:.1f} mm3")

    print("printer bed (every piece laid flat, turned on a 250 mm plate)")
    sizes = {k: bed_size(v) for k, v in P.items() if not k.endswith("_L")}
    too_big = {k: v for k, v in sizes.items() if v is None or v[0] > BED}
    print(f"  {len(sizes)} different pieces, too big: {sorted(too_big) or 'none'}")
    print("  largest: " + ", ".join(f"{k} {v[0]:.0f} mm" for k, v in sorted(sizes.items(), key=lambda kv: -(kv[1] or (999,))[0])[:5]))

    print("balance (40 % of solid volume at 1.25 g/cm3)")
    robot = bare + worn
    full = robot + wg
    feet = floor_points(robot, ("core_foot", "core_ankle"))
    heels = floor_points(full, ("wheel",))
    stand = floor_points(full, ("stand",))
    m, com = mass_com(full)
    print(f"  winged {m / 1000:.2f} kg, centre of mass y {com[1]:.0f} z {com[2]:.0f}; floor: feet y {feet[0]:.0f}..{feet[1]:.0f}, "
          f"heel wheels {None if heels is None else tuple(round(v) for v in heels)}, rear stand {None if stand is None else tuple(round(v) for v in stand)}")
    for title, back in (("feet only", feet[1]), ("feet and heel wheels", max(feet[1], heels[1])),
                        ("with the rear stand", max(feet[1], heels[1], stand[1]))):
        margin = min(com[1] - feet[0], back - com[1])
        print(f"    {title:22s} margin front {com[1] - feet[0]:.0f} / back {back - com[1]:.0f} mm, tips at {np.degrees(np.arctan2(margin, com[2])):.0f} deg")
    side_items = [i for i in wg if i[3].endswith("_R") and i[3].split("_")[0] in ("up", "lo", "mid", "fin", "arm") or
                  i[3] in ("fill_front_R", "roof_front_R", "fill_rear_R")]
    wm, wc = mass_com(side_items)
    lever = abs(wc[0]) - 40.0
    print(f"  one wing group {wm:.0f} g, {lever:.0f} mm out from the backpack = {wm * 9.81e-3 * lever / 1000:.2f} Nm")
    for title, v in (("trailer", tr), ("convoy", truck + tr), ("winged", full)):
        lo, hi = wear.bounds([i[:3] for i in v])
        print(f"  {title:8s} W x L x H {hi[0] - lo[0]:.0f} x {hi[1] - lo[1]:.0f} x {hi[2] - lo[2]:.0f} mm, lowest z {lo[2]:.1f}")
    rl, rh = wear.bounds([i[:3] for i in robot])
    print(f"  robot height {rh[2] - rl[2]:.0f} mm")
    scene.write(out / "s_trailer", tr)
    scene.write(out / "s_convoy", truck + tr)
    scene.write(out / "s_winged", full)


if __name__ == "__main__":
    main(*sys.argv[1:4])
