"""
Checks of the block model on exact solids.  python br_check.py <model_folder> <jointed_robot_cache> <truck_panel_dir>
 1 nothing overlaps in the trailer, in the armoured form, against the robot or against the truck
 2 every group is one piece, and which pieces the pins hold together
 3 the trailer and the armour can be put together: each step is backed off along the way it goes on
 4 the truck can turn; balance, weight, printer size
"""
import sys
from pathlib import Path

import numpy as np

import br_base as bb
import br_export
import br_model as M
import br_spec as S
from br_base import moved, rig

import am_forms as F  # noqa: E402
from am_motion import worst_overlap  # noqa: E402

LIMIT = 8.0


def say(*a):
    print(*a, flush=True)


def clouds(d):
    return {k: F.cloud(v) for k, v in d.items() if v}


# ------------------------------------------------------------------------------------------------ 1 and 2
def overlaps(model, jc, bd):
    tr = M.trailer_items(model)
    arm = M.armoured_items(model)
    robot = [(n, "G", moved(p, rig.T(0, 0, bb.LIFT))) for n, b, s, p in model["robot"]]
    say("1  OVERLAPS (exact solids, over 0.5 mm3 listed)")
    ct, ca = clouds(tr), clouds(arm)
    F.pairs("  trailer: part against part", ct)
    F.pairs("  armoured: part against part", ca)
    F.pairs("  armoured: armour against the robot", ca, {"robot": F.cloud(robot)})
    truck, towed = br_export.convoy_items(model, jc, bd)
    tc = F.cloud([t[:3] for t in truck])
    F.pairs("  convoy: trailer against truck", clouds(towed), {"truck": tc})
    say("2  LOOSE PIECES inside a part (pieces that do not touch the rest of their part)")
    n = 0
    for form, d in (("trailer", tr), ("armoured", arm)):
        for k, v in d.items():
            if k == "pins" or k.endswith("_L"):
                continue
            for s in F.loose_in_group(v):
                say(f"    {form} {k}: {s}")
                n += 1
    say(f"    total {n}")
    return tr, arm, robot, towed, tc


def graph(model):
    say("   WHAT THE PINS HOLD TOGETHER")
    for table, form in (("pins_trailer", "trailer"), ("pins_robot", "robot")):
        links = {}
        count = 0
        for e in model[table]:
            if not e["solids"]:
                say(f"    {form}: NO PIN between {e['a']} and {e['b']}")
                continue
            count += len(e["solids"])
        say(f"    {form}: {count} pins or axles")
        bad = [f"{e['a']}-{e['b']}" for e in model[table] if e.get("ok") is False]
        if bad:
            say(f"    {form}: sockets without full walls: {', '.join(bad)}")


# ------------------------------------------------------------------------------------------------ 3
STEPS = (60.0, 40.0, 28.0, 18.0, 12.0, 8.0, 5.0, 3.5, 2.0, 1.0, 0.0)


def assemble(title, installed, steps, d_all):
    """steps: [(label, [group names], direction the set is backed off toward)]"""
    say(f"  {title}")
    have = {k: F.cloud(d_all[k]) for k in installed if k in d_all}
    bad = 0
    for label, groups, d in steps:
        d = np.array(d, float) / np.linalg.norm(d)
        worst = (0.0, None, 0.0)
        for back in STEPS:
            mov = {k: F.cloud(M_placed(d_all[k], d * back)) for k in groups if k in d_all}
            v, w = worst_overlap(mov, have, 0.5)
            if v > worst[0]:
                worst = (v, w, back)
        ok = worst[0] <= LIMIT
        bad += not ok
        line = f"    {label:58s} worst {worst[0]:7.1f} mm3 -> {'goes on' if ok else 'DOES NOT GO ON'}"
        if worst[0] > 0.5:
            line += f"   at {worst[2]:.0f} mm out: {worst[1][0]} x {worst[1][1]}"
        say(line)
        have.update({k: F.cloud(d_all[k]) for k in groups if k in d_all})
    say(f"    steps that do not go on: {bad}")
    return bad


def M_placed(items, off):
    return [(n, c, moved(p, rig.T(*off))) for n, c, p in items]


def trailer_steps():
    s = []
    both = lambda k: [f"{k}_R", f"{k}_L"]  # noqa: E731
    s.append(("second core pushed onto the first", ["stilt_L"], (-1, 0, 0)))
    for t, x in (("R", 1), ("L", -1)):
        s.append((f"wheel beam {t} into its notch from the side", [f"beam_{t}"], (x, 0, 0)))
        s.append((f"three wheels {t} onto the beam", [f"wheel0_{t}", f"wheel1_{t}", f"wheel2_{t}"], (x, 0, 0)))
    # the roof and nose middle: put together on the bench
    bench = [("pylon R onto the backpack", ["pylon_R"], (1, 0, 0)), ("tail blade against pylon R", ["blade"], (-1, 0, 0)),
             ("pylon L onto both", ["pylon_L"], (-1, 0, 0))]
    s_walls = []
    for t, x in (("R", 1), ("L", -1)):
        w = [("row A: ankle plate behind the foot", [f"ankle_{t}"], (0, 1, 0))]
        row_b = ["knee", "forearm", "shinlow", "flank"]
        w += [(f"row B: {k}", [f"{k}_{t}"], (0, 1, 0)) for k in row_b]
        w += [(f"row C: {k}", [f"{k}_{t}"], (0, 1, 0)) for k in ("wing", "winglet")]
        w += [("row B pressed down onto row A", [f"{k}_{t}" for k in ["flare"] + row_b], (0, 0, 1))]
        w += [("row C and the shin pressed down onto row B", [f"{k}_{t}" for k in ("pauldron", "wing", "winglet", "shin")], (0, 0, 1))]
        s_walls.append((t, x, w))
    return s, bench, s_walls


def trailer_assembly(tr):
    say("3a TRAILER, can it be put together")
    pins = tr["pins"]
    d = {k: v for k, v in tr.items() if k != "pins"}
    core, bench, walls = trailer_steps()
    bad = assemble("core and wheels", ["stilt_R", "axle_R", "axle_L"], core, d)
    bad += assemble("middle of the roof (on the bench)", ["pack"], bench, d)
    for t, x, w in walls:
        # each row is slid together on its own, then the rows are pressed together
        rows = [("ankle", ["foot"], w[0:1]), ("rowB", ["flare"], w[1:5]), ("rowC", ["pauldron"], w[5:7])]
        for name, start, steps in rows:
            bad += assemble(f"side wall {t}, {name}", [f"{start[0]}_{t}"], steps, d)
        bad += assemble(f"side wall {t}: shin onto the flank", [f"flank_{t}"],
                        [("shin pressed down onto the flank", [f"shin_{t}"], (0, 0, 1))], d)
        bad += assemble(f"side wall {t}: row B onto row A", [f"foot_{t}", f"ankle_{t}"], w[7:8], d)
        bad += assemble(f"side wall {t}: top row onto row B",
                        [f"{k}_{t}" for k in ("foot", "ankle", "flare", "knee", "forearm", "shinlow", "flank")], w[8:9], d)
    wall = lambda t: [f"{k}_{t}" for k in ("foot", "ankle", "flare", "knee", "forearm", "shinlow", "flank",  # noqa: E731
                                          "pauldron", "wing", "winglet", "shin")]
    middle = ["stilt_R", "stilt_L", "beam_R", "beam_L", "pack", "pylon_R", "pylon_L", "blade", "lid"] + \
        [f"wheel{i}_{t}" for i in range(3) for t in "RL"]
    final = [("side wall R pushed onto the middle", wall("R"), (1, 0, 0)),
             ("side wall L pushed onto the middle", wall("L"), (-1, 0, 0)),
             ("chest vents and hip plate (pinned together), into the nose", ["vent_R", "vent_L", "abdomen"], (0, -1, 0)),
             ("the two tail blocks (pinned to each other), from behind", ["heel_R", "heel_L"], (0, 1, 0)),
             ("two cannons down onto the roof", ["cannon_R", "cannon_L"], (0, 0, 1)),
             ("drawbar into the nose", ["drawbar"], (0, -1, 0))]
    bad += assemble("closing the box", middle, final, d)
    return bad


def armour_assembly(arm):
    say("3b ARMOUR, can it go on the robot (straight-line moves, robot standing)")
    d = {k: v for k, v in arm.items() if k != "pins"}
    legs_of = lambda t: [f"{k}_{t}" for k in ("stilt", "shinlow", "flare", "heel", "flank", "shin", "knee", "foot",  # noqa: E731
                                              "ankle")]
    bad_total = assemble("back first, before the wheels go on the legs", ["robot"],
                         [("backpack and tail blade (pinned together), onto the back", ["pack", "blade"], (0, 1, 0))], d)
    for t, x in (("R", 1), ("L", -1)):
        steps = [(f"front shin block {t} onto the core, from the front", [f"shinlow_{t}"], (0, -1, 0)),
                 (f"outer lower plate {t}, from the side", [f"flare_{t}"], (x, 0, 0)),
                 (f"tail block {t} onto the back of the leg", [f"heel_{t}"], (0, 1, 0)),
                 (f"flank and shin {t} (pinned together), from the front", [f"flank_{t}", f"shin_{t}"], (0, -1, 0)),
                 (f"knee {t} down onto the shin block", [f"knee_{t}"], (0, 0, 1)),
                 (f"wheel bogie {t} (beam and two wheels) onto the tail block",
                  [f"beam_{t}", f"wheel1_{t}", f"wheel2_{t}"], (0, 1, 0)),
                 (f"knee wheel {t}", [f"wheel0_{t}"], (x, 0, 0))]
        bad_total += assemble(f"leg {t} (core under the foot first)", [f"stilt_{t}", "robot", "pack", "blade"], steps, d)
        bad_total += assemble(f"foot {t}", [], [(f"ankle plate onto the foot {t}", [f"ankle_{t}"], (x, 0, 0))], d)
    on = ["robot", "pack", "blade"] + legs_of("R") + legs_of("L") +         [f"{k}_{t}" for k in ("beam", "wheel0", "wheel1", "wheel2") for t in "RL"]
    torso = []
    for t, x in (("R", 1), ("L", -1)):
        torso.append((f"pylon and shoulder {t} (pinned together), from the side", [f"pylon_{t}", f"pauldron_{t}"], (x, 0, 0)))
        torso.append((f"forearm shield {t}", [f"forearm_{t}"], (x, 0, 0)))
        torso.append((f"wing and winglet {t} onto the shoulder", [f"wing_{t}", f"winglet_{t}"], (x, 0, 0)))
    torso += [("chest vents and hip plate (pinned together), from the front", ["vent_R", "vent_L", "abdomen"], (0, -1, 0)),
              ("two cannons down onto the backpack", ["cannon_R", "cannon_L"], (0, 0, 1))]
    bad_total += assemble("body", on, torso, d)
    return bad_total


# ------------------------------------------------------------------------------------------------ 4
def mass_com(items, fill):
    m, c = 0.0, np.zeros(3)
    for p in items:
        for s in p.solids():
            q = s.center()
            d = s.volume * fill * 1.25e-3
            m += d
            c += d * np.array((q.X, q.Y, q.Z))
    return m, c / m


def turning(towed, tc):
    say("4a TURNING: the trailer swung about the kingpin against the truck")
    pivot = (0.0, 321.5, 0.0)
    free = 0
    for side in (1, -1):
        reach = 0
        for ang in (5, 10, 15, 20, 30, 40, 50, 60):
            r = rig.R((0, 0, 1), side * ang, pivot)
            mov = {k: F.cloud([(n, c, moved(p, r)) for n, c, p in v if n != "kingpin"]) for k, v in towed.items()
                   if k != "pins" and v}
            v, w = worst_overlap(mov, {"truck": tc}, 0.5)
            if v > 1.0:
                say(f"    swinging {'one' if side > 0 else 'the other'} way: free to {reach} deg, at {ang} deg {w[0]} meets the truck ({v:.0f} mm3)")
                break
            reach = ang
        else:
            say(f"    swinging {'one' if side > 0 else 'the other'} way: free to {reach} deg (as far as tried)")
        free = max(free, reach)


def balance(tr, arm, robot):
    say("4b WEIGHT AND BALANCE (40 % of solid volume is the usual estimate; solid is the worst case)")
    flat = lambda d, skip=(): [p for k, v in d.items() if k not in skip for _, _, p in v]  # noqa: E731
    trailer = flat(tr, ("drawbar",))
    for fill in (0.4, 1.0):
        m, c = mass_com(trailer, fill)
        wheels = np.array(S.WHEEL_Y)
        say(f"    trailer at {int(fill * 100)} %: {m:5.0f} g, centre of mass {c[1]:.0f} mm behind the nose, "
            f"{wheels.mean() - c[1]:.0f} mm ahead of the middle axle; on the drawbar "
            f"{100 * (wheels.mean() - c[1]) / (wheels.mean() + M.NOSE_Y):.0f} % of the weight")
    feet = np.array([(v.X, v.Y) for k, v in arm.items() if k.startswith("foot_") for _, _, p in v
                     for v in p.vertices() if v.Z < 0.7])
    armour = flat(arm)
    rob = [p for _, _, p in robot]
    for fill in (0.4, 1.0):
        am, ac = mass_com(armour, fill)
        rm, rc = mass_com(rob, 0.4)
        m = am + rm
        com = (ac * am + rc * rm) / m
        front, back = com[1] - feet[:, 1].min(), feet[:, 1].max() - com[1]
        side = np.abs(feet[:, 0]).max() - abs(com[0])
        say(f"    armoured, armour at {int(fill * 100)} %: {m:5.0f} g (armour {am:.0f} g); tips at "
            f"{np.degrees(np.arctan2(front, com[2])):.0f} deg forward, {np.degrees(np.arctan2(back, com[2])):.0f} deg back, "
            f"{np.degrees(np.arctan2(side, com[2])):.0f} deg sideways")


def sizes(model):
    say("4c PRINTER: longest side of each block (bed 250)")
    import snapcheck as sc
    got = {n: sc.bed_size(b.items()) for n, b in model["blocks"].items()}
    big = [n for n, v in got.items() if v[0] > 250]
    top = sorted(got.items(), key=lambda kv: -kv[1][0])[:3]
    say(f"    {len(got)} block shapes, too big: {big or 'none'}; largest "
        + ", ".join(f"{k} {v[0]:.0f}" for k, v in top))


def main(folder, jc, bd, which="all"):
    model = br_export.load(folder, jc)
    tr, arm, robot, towed, tc = overlaps(model, jc, bd) if which in ("all", "overlap") else (
        M.trailer_items(model), M.armoured_items(model),
        [(n, "G", moved(p, rig.T(0, 0, bb.LIFT))) for n, b, s, p in model["robot"]], None, None)
    if which in ("all", "overlap"):
        graph(model)
    if which in ("all", "fit"):
        arm_r = dict(arm)
        arm_r["robot"] = robot
        trailer_assembly(tr)
        armour_assembly(arm_r)
    if which in ("all", "balance"):
        if towed is None:
            truck, towed = br_export.convoy_items(model, jc, bd)
            tc = F.cloud([t[:3] for t in truck])
        turning(towed, tc)
        balance(tr, arm, robot)
        sizes(model)


if __name__ == "__main__":
    main(*sys.argv[1:])
