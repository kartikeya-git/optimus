"""
Can the trailer actually be put together?  Each part is backed off along the straight line it goes on, against what is
already there.  Starting point: the front modules and the two boots in their trailer places.  Then: leg ties are part of
the boots' step, the roof halves, the six side panels (the upper ones slide their dovetails in sideways), the tail door,
and last every push pin along its own axis.  python am_trailerfit.py <jointed_robot_cache>
"""
import sys

import numpy as np

import am_base as ab  # noqa: F401
import am_model as M
import am_panels
from am_base import rig
from am_forms import cloud  # noqa: E402
from am_motion import worst_overlap  # noqa: E402

LIMIT = 8.0
STEPS = (60.0, 40.0, 28.0, 18.0, 12.0, 8.0, 5.0, 3.5, 2.0, 1.0, 0.0)


def main(jc):
    mods, robot, _ = M.build(jc)
    tr = M.trailer_items(M.groups_of(mods))
    have = {k: v for k, v in tr.items() if k.split(".")[0].split("_")[0] in ("wing", "arm", "torso", "pack")
            or k in ("sidelinks", "coupler")}
    installed = {k: cloud(v) for k, v in have.items()}
    steps = []
    # the right boot lies on the -X side
    steps.append(("right boot onto the trailer's front, from the side", {k: v for k, v in tr.items() if k.startswith("leg_R.")}, (-1, 0, 0)))
    steps.append(("left boot beside it", {k: v for k, v in tr.items() if k.startswith("leg_L.")}, (1, 0, 0)))
    for tag, x in (("R", 1.0), ("L", -1.0)):
        steps.append((f"roof half {tag}", {f"panel.roof_{tag}": tr[f"panel.roof_{tag}"]}, (0, 0, 1)))
    for kind in ("nose", "upper", "skirt"):
        for tag, x in (("R", 1.0), ("L", -1.0)):
            steps.append((f"{kind} panel {tag}", {f"panel.{kind}_{tag}": tr[f"panel.{kind}_{tag}"]}, (x, 0, 0)))
    steps.append(("tail door", {"panel.tail": tr["panel.tail"]}, (0, 1, 0)))
    bad = 0

    def run(title, parts, d, fixed):
        d = np.array(d, float) / np.linalg.norm(d)
        worst = (0.0, None, 0.0)
        for back in STEPS:
            mov = {k: cloud(M.placed(v, rig.T(*(d * back)))) for k, v in parts.items()}
            v, w = worst_overlap(mov, fixed, 0.5)
            if v > worst[0]:
                worst = (v, w, back)
        return worst

    for title, parts, d in steps:
        v, w, back = run(title, parts, d, installed)
        bad += v > LIMIT
        line = f"  {title:52s} worst {v:7.1f} mm3 -> {'goes on' if v <= LIMIT else 'DOES NOT GO ON'}"
        if v > 0.5:
            line += f"   at {back:.0f} mm out: {w[0]} x {w[1]} {w[2]}"
        print(line, flush=True)
        installed.update({k: cloud(i) for k, i in parts.items()})

    # the push pins, each backed straight out of its hole
    worst_pin, count, stuck = (0.0, None), 0, []
    for name, c, pin in tr["trailerpins"]:
        base = name.replace("_m", "")
        axis = (1, 0, 0) if base.startswith(("pin_nose", "pin_upper", "pin_skirt")) else \
               (0, 0, 1) if base.startswith("pin_roof") else (0, 1, 0)
        if axis == (1, 0, 0) and pin.bounding_box().center().X < 0:
            axis = (-1, 0, 0)
        v, w, back = run(name, {name: [(name, c, pin)]}, axis, installed)
        count += 1
        if v > LIMIT:
            stuck.append(name)
        if v > worst_pin[0]:
            worst_pin = (v, (name, w, back))
    bad += len(stuck)
    if stuck:
        print("  pins that do not go in:", ", ".join(stuck))
    print(f"  {count} push pins, worst {worst_pin[0]:.1f} mm3 on the way in -> {'all go in' if worst_pin[0] <= LIMIT else 'BLOCKED'}"
          f"   {worst_pin[1]}")
    print(f"steps that do not go on: {bad}")


if __name__ == "__main__":
    main(sys.argv[1])
