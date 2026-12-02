"""
Does everything actually get there?
  1. every joint is swept from its trailer position to its armoured one against the rest of its own module;
  2. the joints that move while the module is on the robot are swept against the robot and all the armour;
  3. every module is backed off along the straight line it is fitted from, against the robot and what is already on it.
python am_motion.py <jointed_robot_cache> [steps]
"""
import sys

import numpy as np

import am_base as ab
import am_model as M
from am_base import rig
from am_forms import cloud, robot_clouds  # noqa: E402

import wingsim  # noqa: E402

# the order the joints move going from trailer (1) to armoured (0)
# In each leg the strut is raised FIRST: swung up while the strut still lies folded, a wheel arm runs into it.  Afterwards
# the strut folds down again over the stowed wheels so that the rear half can go on (that direction is clear too).
ORDER = {"leg": ("strut", "wheels", "foot"), "wing": ("tip", "skirt", "cap"), "arm": ("lid",),
         "pack": ("cannon_R", "cannon_L")}
ON_ROBOT = {"leg": ("strut",), "wing": (), "pack": ("cannon_R", "cannon_L"), "arm": (), "torso": ()}


def moved_state(groups, mod, state, side):
    """{label: items} of one module (one side) with its joints at `state` (combined frame)."""
    out = {}
    for k, v in groups.items():
        if v["mod"] != mod or v["side"] not in (side, "") or v.get("only_trailer"):
            continue
        T = M.chain(mod, v["group"], state)
        if v["side"] == "L":
            T = M.MX @ T @ M.MX
        out[k] = (v["group"], M.placed(v["items"], T))
    return out


def worst_overlap(moving, fixed, limit):
    total, worst = 0.0, None
    for a, ca in moving.items():
        for b, cb in fixed.items():
            v, w = wingsim.overlap(ca, cb)
            if v > total:
                total, worst = v, (a, b, w)
    return total, worst


def sweeps(groups, robot, steps):
    rc = robot_clouds(robot)
    bad = 0
    # The back stack (the nine trailer panels and their two pins) goes on LAST and comes off FIRST: with it on, the thigh
    # struts cannot be folded.  So it is left out of the joint sweeps and tested as the final fitting step instead.
    on_robot = {k: cloud(v) for k, v in M.armoured_items(groups).items()
                if not k.startswith(("strapscrews", "panel", "backpins"))}
    for mod, order in ORDER.items():
        state = {g: 1.0 for g in order}
        for joint in order:
            moving_names = [joint] + M.children(mod, joint)
            worst_alone, worst_full = (0.0, None, 0), (0.0, None, 0)
            for t in np.linspace(1.0, 0.0, steps + 1):
                now = {**state, joint: float(t)}
                parts = moved_state(groups, mod, now, "R")
                mov = {k: cloud(it) for k, (g, it) in parts.items() if g in moving_names}
                fix = {k: cloud(it) for k, (g, it) in parts.items() if g not in moving_names and g != "lockpin"}
                v, w = worst_overlap(mov, fix, 0.5)
                if v > worst_alone[0]:
                    worst_alone = (v, w, float(t))
                if joint in ON_ROBOT[mod]:
                    mine = set(mov)
                    others = {k: c for k, c in on_robot.items() if k not in mine and not (k.split(".")[0] in {m.split(".")[0] for m in mine})}
                    v, w = worst_overlap(mov, {**rc, **others}, 0.5)
                    if v > worst_full[0]:
                        worst_full = (v, w, float(t))
            state[joint] = 0.0
            line = f"  {mod:5s} {joint:9s} own module: {worst_alone[0]:8.1f} mm3"
            if worst_alone[0] > 3.0:
                bad += 1
                line += f"  BLOCKED at t={worst_alone[2]:.2f} {worst_alone[1][:2]} {worst_alone[1][2]}"
            if joint in ON_ROBOT[mod]:
                line += f" | on the robot: {worst_full[0]:8.1f} mm3"
                if worst_full[0] > 3.0:
                    bad += 1
                    line += f"  BLOCKED at t={worst_full[2]:.2f} {worst_full[1][:2]} {worst_full[1][2]}"
            print(line, flush=True)
    return bad


def paths(groups, robot):
    """Assembly order.  Each step: what goes on, from which direction (the way it is backed off)."""
    from am_leg import comb_dir
    arm = M.armoured_items(groups)
    rc = robot_clouds(robot)
    pick = lambda *keys: {k: v for k, v in arm.items() if any(k == a or (a.endswith(".") and k.startswith(a)) for a in keys)}  # noqa: E731
    feet = pick("leg_R.foot", "leg_L.foot")
    installed = {**rc, **{k: cloud(v) for k, v in feet.items()}}
    mirror = lambda d: np.array((-d[0], d[1], d[2]))  # noqa: E731
    fwd, aft = comb_dir((0, -1, 0)), comb_dir((0, 1, 0))
    steps = []
    for s, flip in (("R", False), ("L", True)):
        d0, d1 = (mirror(fwd), mirror(aft)) if flip else (fwd, aft)
        steps.append((f"boot front half {s}", pick(f"leg_{s}.front"), [d0]))
        rear = dict(pick(f"leg_{s}.rear", f"leg_{s}.wheels"))
        down = M.JOINTS[("leg", "strut")].mat(1.0)
        if s == "L":
            down = M.MX @ down @ M.MX
        rear[f"leg_{s}.strut"] = M.placed(arm[f"leg_{s}.strut"], down)
        steps.append((f"boot rear half {s} (strut folded)", rear, [d1]))
    steps.append(("backpack with both wing straps", pick("pack.", "strap_R", "strap_L"), [(0, 1, 0)]))
    steps.append(("torso armour", pick("torso."), [(0, -1, 0)]))
    for s, x in (("R", 1.0), ("L", -1.0)):
        steps.append((f"arm armour {s}", pick(f"arm_{s}."), [(x, 0, 0), (0, -1, 0), (0, 1, 0), (x * 0.7, -0.7, 0)]))
    for s, x in (("R", 1.0), ("L", -1.0)):
        steps.append((f"shoulder/wing {s}", pick(f"wing_{s}."), [(x, 0, 0), (x * 0.7, 0, 0.7), (0, 0, 1)]))
    # last: the nine trailer panels, already pinned together, onto the back of the backpack
    steps.append(("back stack: the 9 panels, piled up", pick("panel."), [(0, 1, 0)]))
    steps.append(("the 2 long pins through the pile", pick("backpins"), [(0, 1, 0)]))
    bad = 0
    for title, parts, directions in steps:
        results = []
        for d in directions:
            d = np.array(d, float) / np.linalg.norm(d)
            worst = (0.0, None, 0.0)
            for back in (60.0, 44.0, 32.0, 22.0, 15.0, 10.0, 7.0, 5.0, 3.5, 2.0, 1.0, 0.0):
                loc = rig.T(*(d * back))
                mov = {k: cloud(M.placed(v, loc)) for k, v in parts.items()}
                v, w = worst_overlap(mov, installed, 0.5)
                if v > worst[0]:
                    worst = (v, w, back)
            results.append((worst, d))
            if worst[0] <= 8.0:
                break
        (v, w, back), d = min(results, key=lambda r: r[0][0])
        ok = v <= 8.0
        bad += not ok
        line = f"  {title:34s} from ({d[0]:+.1f} {d[1]:+.1f} {d[2]:+.1f}): worst {v:8.1f} mm3 -> {'goes on' if ok else 'DOES NOT GO ON'}"
        if v > 0.5:
            line += f"   at {back:.0f} mm out: {w[0]} x {w[1]} {w[2]}"
        print(line, flush=True)
        # afterwards it sits at its armoured pose - except the struts, which stay folded until the pack is on
        installed.update({k: cloud(parts[k] if k.endswith(".strut") else arm[k]) for k in parts})
    return bad


if __name__ == "__main__":
    jc, steps = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12
    mods, robot, _ = M.build(jc)
    groups = M.groups_of(mods)
    print(f"JOINT SWEEPS ({steps + 1} positions each; over 3 mm3 counts as blocked)")
    a = sweeps(groups, robot, steps)
    print("FITTING ON (straight line, 12 positions; up to 8 mm3 is a snap ridge or grip giving way)")
    b = paths(groups, robot)
    print(f"blocked joint sweeps: {a}   modules that do not go on: {b}")
