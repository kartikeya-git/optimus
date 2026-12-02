"""
Fit to the robot and the truck, printer size, balance and wing loads of the barn-door trailer; writes render scenes.
python barncheck.py <jointed_robot_cache> <truck_panel_dir> <out>
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import barn  # noqa: E402
import body  # noqa: E402
import cache  # noqa: E402
import modes  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402
import snapcheck as sc  # noqa: E402
import tow  # noqa: E402
import wear  # noqa: E402

DOOR = ("upA", "roofA", "tipA", "upB", "roofB", "carriage", "lower", "floor", "tipL", "fair")


def main(jc, bd, out):
    out = Path(out)
    meta, panels = cache.load(jc), body.load(bd)
    tow.PIPE_Z = barn.PIPE_Z
    panels["cab"].items = [i for i in panels["cab"].items if not i[0].startswith("drawbar_")] + tow.cab_socket()
    w = rig.world(rig.ROBOT)
    bare = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), "core_" + m["body"]) for m in meta]
    worn = []
    for k, (items, m) in wear.plates(panels, wear.CFG).items():
        worn += [(n, c, rig.place(p, m), k) for n, c, p in items]
    truck = modes.truck_items(meta, panels)
    P = barn.all_parts()
    D = barn.to_robot()
    mats = barn.all_poses(barn.DONE, barn.LOWER_ANGLE)
    onrobot = barn.winged_mats()
    trailer = [(n, c, p, k) for k, v in P.items() for n, c, p in v]
    winged = [(n, c, p.moved(rig.location(onrobot[k])), k) for k, v in P.items() for n, c, p in v]
    print("overlaps (exact solids)")
    cw = sc.clouds(winged)
    sc.check("winged: backpack and wings against the bare robot", cw, sc.clouds(bare))
    sc.check("winged: against the worn truck pieces", cw, sc.clouds(worn))
    sc.check("convoy: truck against trailer", sc.clouds(truck), sc.clouds(trailer))

    print("printer: each moving part lying flat, turned on a 250 mm plate")
    sizes = {k: sc.bed_size(v) for k, v in P.items() if not k.endswith("_L")}
    big = sorted(k for k, v in sizes.items() if v[0] > 250.0)
    print(f"  {len(sizes)} different moving parts, too big: {big or 'none'}")
    print("  largest: " + ", ".join(f"{k} {v[0]:.0f} mm" for k, v in sorted(sizes.items(), key=lambda kv: -kv[1][0])[:5]))

    boots = {k: v for k, v in cw.items() if k.split("_")[0] in barn.barn_tail.TAIL_LINKS}
    pack = {k: v for k, v in cw.items() if k not in boots}
    sc.check("winged: leg armour against backpack and wings", boots, pack)
    sc.check("winged: right leg armour against left", {k: v for k, v in boots.items() if k.endswith("_R")},
             {k: v for k, v in boots.items() if k.endswith("_L")})
    full = bare + worn + winged
    print("balance (40 % of solid volume at 1.25 g/cm3)")
    m, com = sc.mass_com(full)
    pm, _ = sc.mass_com(winged)
    feet = sc.floor_points(bare, ("core_foot", "core_ankle"))
    tips = [v.Y for n, c, p, g in winged if g.startswith(("lower", "tipL", "floor", "carriage", "rdoor")) for v in p.vertices() if v.Z < 1.0]
    print(f"  winged {m / 1000:.2f} kg of which backpack and wings {pm / 1000:.2f} kg; centre of mass y {com[1]:.0f} z {com[2]:.0f}")
    print(f"  floor contact: feet y {feet[0]:.0f}..{feet[1]:.0f}; lower wing tips y {min(tips):.0f}..{max(tips):.0f}" if tips else
          f"  floor contact: feet y {feet[0]:.0f}..{feet[1]:.0f}; the wing tips do not reach the floor")
    boot_y = [v.Y for n, c, p, g in winged if g.startswith("tail_") for v in p.vertices() if v.Z < 1.0]
    print(f"  leg armour floor contact y {min(boot_y):.0f}..{max(boot_y):.0f}" if boot_y else "  the leg armour does not reach the floor")
    cases = [("feet only", feet[0], feet[1]), ("feet and wing tips", feet[0], max([feet[1]] + tips))]
    if boot_y:
        cases.append(("leg armour on the floor", min(feet[0], min(boot_y)), max([feet[1]] + boot_y)))
    for title, front, back in cases:
        fm, bm = com[1] - front, back - com[1]
        side_mm = max(abs(v.X) for n, c, p, g in winged if g.startswith("tail_") for v in p.vertices() if v.Z < 1.0) if boot_y else 0.0
        print(f"    {title:26s} front {fm:.0f} / back {bm:.0f} mm, tips at {np.degrees(np.arctan2(min(fm, bm), com[2])):.0f} deg"
              + (f"; sideways {side_mm:.0f} mm each way" if title.startswith("leg") else ""))
    door = [i for i in winged if i[3].endswith("_R") and i[3][:-2] in DOOR]
    dm, dc = sc.mass_com(door)
    pin = rig.apply(D @ mats["yoke_R"], np.array([[barn.H[0], barn.PITCH_AT[0], barn.PITCH_AT[1]]]))[0]
    lever = abs(dc[0] - pin[0])
    print(f"  one wing pair {dm:.0f} g, {lever:.0f} mm out from its lift pin = {dm * 9.81e-3 * lever / 1000:.2f} Nm on that one pin")
    for title, v in (("trailer", trailer), ("convoy", truck + trailer), ("winged", full)):
        lo, hi = wear.bounds([i[:3] for i in v])
        print(f"  {title:8s} W x L x H {hi[0] - lo[0]:.0f} x {hi[1] - lo[1]:.0f} x {hi[2] - lo[2]:.0f} mm, lowest z {lo[2]:.1f}")
    lo, hi = wear.bounds([i[:3] for i in bare])
    print(f"  robot height {hi[2] - lo[2]:.0f} mm; trailer body {barn.Y1 - barn.Y0:.0f} mm long")
    print(f"  moving links: {len(P)}")
    scene.write(out / "b_trailer", trailer)
    scene.write(out / "b_convoy", truck + trailer)
    scene.write(out / "b_winged", full)
    scene.write(out / "b_pack", winged)


if __name__ == "__main__":
    main(*sys.argv[1:4])
