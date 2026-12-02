"""
Checks on the finished forms:  balance, joint loads, module connection, form clashes and slide-on assembly.

  python physics.py <cache> <report.json>

Masses assume printed parts weigh PRINT_FILL of the solid shape (walls + light infill) at DENSITY.
Joint loads are static gravity loads (hand calculation from the model's volumes), not a finite-element analysis.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assembly  # noqa: E402
import rig  # noqa: E402
import voxel  # noqa: E402

RES = 2.0
CM3 = RES ** 3 / 1000.0
DENSITY, PRINT_FILL, G = 1.25, 0.40, 9.81            # g/cm3, share of solid volume actually printed, m/s2


def group_forms(cache_dir):
    """{form: {group: voxel keys}} for robot, winged, truck, trailer and convoy."""
    import trailer2
    core, armour = assembly.load(cache_dir)
    halves, mats = trailer2.load_trailer(cache_dir)
    with contextlib.redirect_stdout(io.StringIO()):
        winged = trailer2.winged_items(halves, mats)

    def collect(items):
        by = {}
        for group, part in items:
            by.setdefault(group, []).append(part)
        return {g: voxel.union([voxel.fill(p, RES) for p in ps]) for g, ps in by.items()}

    def robot_items(pose):
        w = rig.world(pose)
        out = []
        for m in core:
            side = {1: "_R", -1: "_L", 0: ""}[rig.key_of(m)[1]]
            out.append((m["body"] + side, rig.place(m["part"], rig.matrix_of(w, m))))
        import units
        for u in armour:
            mat = units.matrix(u, w, pose)
            out += [("+" + u.name, rig.place(p, mat)) for _, _, p in u.pieces]
        return out

    print("  voxelising robot", flush=True)
    robot = collect(robot_items(assembly.robot_pose(armour)))
    print("  voxelising truck", flush=True)
    truck = collect(robot_items(assembly.truck_pose(armour)))
    print("  voxelising trailer and winged", flush=True)
    trailer = collect([("T:" + m, p) for _, _, p, m in halves])
    parked = collect([("T:" + ("landing_leg" if n.startswith(("tr_leg_", "tr_legfoot_")) else m), p)
                      for n, _, p, m in trailer2.lower_legs(halves)])
    wing_only = collect([("T:" + m, p) for _, _, p, m in winged])
    return {"robot": robot, "winged": {**robot, **wing_only}, "truck": truck, "trailer": trailer, "parked": parked,
            "convoy": {**truck, **trailer}}


def mass_and_com(groups):
    total, moment = 0.0, np.zeros(3)
    for keys in groups.values():
        if not len(keys):
            continue
        m = len(keys) * CM3 * DENSITY * PRINT_FILL
        total += m
        moment += m * voxel.centres_of(keys, RES).mean(0)
    return total, moment / total


def balance(groups, on_wheels=False):
    mass, com = mass_and_com(groups)
    pts = np.concatenate([voxel.centres_of(k, RES) for k in groups.values() if len(k)])
    ground = pts[:, 2].min()
    low = pts[pts[:, 2] < ground + 3.0]
    feet = low[:, :2]
    hull = ConvexHull(feet)
    # signed distance of the centre of mass from each edge of the support polygon (positive = inside)
    margin = min(-(eq[0] * com[0] + eq[1] * com[1] + eq[2]) for eq in hull.equations)
    y0, y1 = feet[:, 1].min(), feet[:, 1].max()
    tip_back = np.degrees(np.arctan2(y1 - com[1], com[2] - ground))
    tip_front = np.degrees(np.arctan2(com[1] - y0, com[2] - ground))
    return {"mass_g": mass, "com": com.round(1).tolist(), "ground_z": float(ground), "margin_mm": float(margin),
            "support_y": [float(y0), float(y1)], "tip_forward_deg": float(tip_front), "tip_back_deg": float(tip_back)}


def balance_wheels(groups, wheels, name):
    """A vehicle: the support polygon is where its tyres (and the trailer's landing foot) meet the road."""
    mass, com = mass_and_com(groups)
    pts = np.concatenate([voxel.centres_of(k, RES) for k in wheels.values() if len(k)])
    everything = np.concatenate([voxel.centres_of(k, RES) for k in groups.values() if len(k)])
    ground = pts[:, 2].min()
    feet = pts[pts[:, 2] < ground + 3.0][:, :2]
    if name == "convoy" or name == "truck":
        pass
    hull = ConvexHull(feet)
    margin = min(-(eq[0] * com[0] + eq[1] * com[1] + eq[2]) for eq in hull.equations)
    y0, y1 = feet[:, 1].min(), feet[:, 1].max()
    return {"mass_g": mass, "com": com.round(1).tolist(), "ground_z": float(ground), "margin_mm": float(margin),
            "support_y": [float(y0), float(y1)], "lowest_point_z": float(everything[:, 2].min()),
            "tip_forward_deg": float(np.degrees(np.arctan2(com[1] - y0, com[2] - ground))),
            "tip_back_deg": float(np.degrees(np.arctan2(y1 - com[1], com[2] - ground)))}


# ------------------------------------------------------------------------------------------------ joints
def load_on(groups, distal, pivot, axis):
    """Gravity torque about `axis` through `pivot`, and total moment, from the groups hanging on a joint (N.m)."""
    present = {g: groups[g] for g in distal if g in groups and len(groups[g])}
    if not present:
        return 0.0, 0.0, 0.0
    mass, com = mass_and_com(present)
    arm = (com - np.asarray(pivot)) / 1000.0
    force = np.array((0.0, 0.0, -mass / 1000.0 * G))
    moment = np.cross(arm, force)
    a = np.asarray(axis, float)
    return float(abs(moment @ (a / np.linalg.norm(a)))), float(np.linalg.norm(moment)), float(mass)


# what each joint style can hold (design targets to confirm with a printed test joint)
JOINT_TYPES = (("single #4 screw friction pivot", 0.22), ("clevis friction pivot, two faces", 0.45),
               ("toothed detent disc, 24 teeth, 24 mm", 1.2), ("two detent discs (both sides)", 2.4),
               ("hard lock: 6 mm pin through both cheeks", 6.0))


def choose(torque, safety=2.0):
    for name, cap in JOINT_TYPES:
        if cap >= torque * safety:
            return name, cap
    return "OVER CAPACITY", JOINT_TYPES[-1][1]


def joints(forms):
    robot, winged = forms["robot"], forms["winged"]

    def both(base):
        return [base + "_R"]

    arm = ["upper_arm_R", "forearm_R", "hand_R", "rifle"]
    shoulder = ["shoulder_R", "shoulder_wheel_R", "+cornerR", "+archR"] + arm
    upper = [g for g in robot if g.startswith(("chest", "head", "shoulder", "upper_arm", "forearm", "hand", "+face", "+cab",
                                               "+hood", "+stack", "+corner", "+arch"))]
    leg_r = ["thigh_R", "shin_R", "wheel_front_R", "wheel_rear_R", "foot_R", "ankle_flap_R", "+fender0L", "+fender1L",
             "+fifthL", "+tankL"]
    above_hips = [g for g in robot if g not in set(leg_r) | {x.replace("_R", "_L") for x in leg_r}
                  | {"+fender0R", "+fender1R", "+fifthR", "+tankR"}]
    hip = tuple(rig.HIP)
    ankle = (rig.FOOT_X, 1.25, rig.ANKLE_Z)
    wing_side = ["T:wing_R", "T:shellF_R", "T:roofF_R"]
    back = [g for g in winged if g.startswith("T:")]
    pylon = ["T:shellR_R", "T:roofR_R", "T:bogie_R"]
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    table = [
        ("elbow", robot, ["forearm_R", "hand_R"], (55.75, 0, 215.1), X),
        ("shoulder pitch", robot, arm, (55.75, 0, 243.5), X),
        ("arm spread", robot, arm, (40.0, 0, 270.0), Y),
        ("clavicle swing arm (new)", robot, shoulder, (36.0, 0, 284.0), X),
        ("chest-face swing arms (new)", robot, ["+face"], (40.0, 61.5, 285.5), X),
        ("waist", robot, upper, (0, 0, rig.WAIST_Z), X),
        ("hip pitch, one leg standing on both", robot, above_hips, hip, X),
        ("ankle pitch (half the robot)", robot, [g for g in robot if g not in ("foot_R", "foot_L")], ankle, X),
        ("hood drawer rails", robot, ["+hood", "+hoodsideR", "+hoodsideL"], (0, 40, 240), X),
        ("stack hinge", robot, ["+stackR"], (50, 41, 204), X),
        ("winged: backpack dock to cab", winged, back, (0.0, 84.0, 250.0), X),
        ("winged: wing hub", winged, wing_side, (98.0, 88.0, 250.0), Y),
        ("winged: wing arm root", winged, wing_side, (45.0, 99.0, 235.0), Y),
        ("winged: booster pylon bracket", winged, pylon, (55.0, 110.0, 236.0), X),
        ("winged: ankle pitch (half of everything)", winged,
         [g for g in winged if g not in ("foot_R", "foot_L")], ankle, X),
    ]
    out = []
    for name, groups, distal, pivot, axis in table:
        torque, total, mass = load_on(groups, distal, pivot, axis)
        if "ankle" in name:
            torque, total, mass = torque / 2, total / 2, mass / 2
        kind, cap = choose(torque)
        out.append({"joint": name, "carried_g": mass, "torque_Nm": torque, "moment_Nm": total, "type": kind,
                    "capacity_Nm": cap, "safety": cap / torque if torque > 1e-6 else 99.0,
                    # bending stress in a round pin / boss of 8 mm carrying the whole moment
                    "stress_8mm_MPa": total * 1000.0 / (np.pi * 8.0 ** 3 / 32.0)})
    return out


# ------------------------------------------------------------------------------------------------ connection and fit
def dilate(keys, steps=1):
    pts = voxel.centres_of(keys, RES)
    offs = np.array([(i, j, k) for i in range(-steps, steps + 1) for j in range(-steps, steps + 1) for k in range(-steps, steps + 1)])
    return np.unique(np.concatenate([voxel.keys_of(pts + o * RES, RES) for o in offs]))


def connection(groups):
    """Which groups touch (within about 2-4 mm); returns the groups not linked to the largest connected set."""
    names = [n for n, k in groups.items() if len(k)]
    grown = {n: dilate(groups[n]) for n in names}
    link = {n: set() for n in names}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if voxel.member(groups[b], grown[a]).any():
                link[a].add(b)
                link[b].add(a)
    left, sets = set(names), []
    while left:
        stack, got = [left.pop()], set()
        while stack:
            n = stack.pop()
            got.add(n)
            for m in link[n] & left:
                left.remove(m)
                stack.append(m)
        sets.append(got)
    sets.sort(key=len, reverse=True)
    return [sorted(s) for s in sets[1:]]


def clashes(groups, prefix_a, minimum=1.0):
    """Overlap volume (cm3) between every group starting with prefix_a and every other group."""
    out = []
    names = list(groups)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if not (a.startswith(prefix_a) or b.startswith(prefix_a)):
                continue
            v = voxel.member(groups[a], groups[b]).sum() * CM3
            if v >= minimum:
                out.append((a, b, round(float(v), 1)))
    return sorted(out, key=lambda r: -r[2])


def slide_on(groups, module, reach=36.0, step=4.0):
    """Can this module be slid straight off (so also on) in one of six directions, with everything else in place?"""
    mine = voxel.centres_of(groups[module], RES)
    others = voxel.union([k for n, k in groups.items() if n != module])
    start = voxel.member(groups[module], others).sum() * CM3
    best = None
    for name, d in (("+x", (1, 0, 0)), ("-x", (-1, 0, 0)), ("+y (back)", (0, 1, 0)), ("-y (front)", (0, -1, 0)),
                    ("+z (up)", (0, 0, 1)), ("-z (down)", (0, 0, -1))):
        worst = 0.0
        for dist in np.arange(step, reach + 0.1, step):
            moved = voxel.keys_of(mine + np.array(d) * dist, RES)
            worst = max(worst, voxel.member(moved, others).sum() * CM3 - start)
        if best is None or worst < best[1]:
            best = (name, float(worst))
    return {"module": module, "direction": best[0], "new_overlap_cm3": round(best[1], 2)}


def main():
    cache_dir, dst = sys.argv[1], Path(sys.argv[2])
    forms = group_forms(cache_dir)
    report = {"balance": {}, "unconnected": {}}
    for name, groups in forms.items():
        if name == "parked":
            wheels = {g: k for g, k in groups.items() if g.startswith(("T:bogie", "T:landing"))}
        elif name in ("truck", "trailer", "convoy"):                 # vehicles stand on their tyres only
            wheels = {g: k for g, k in groups.items() if "wheel" in g or g.startswith("T:bogie")}
        report["balance"][name] = balance(groups) if name in ("robot", "winged") else balance_wheels(groups, wheels, name)
        if name == "trailer":
            report["unconnected"][name] = connection(groups)
        report["unconnected"][name] = connection(groups)
        b = report["balance"][name]
        print(f"{name:8s} mass {b['mass_g']:6.0f} g  CoM {b['com']}  support y {b['support_y']}  margin {b['margin_mm']:.0f} mm"
              f"  tips fwd {b['tip_forward_deg']:.0f} deg / back {b['tip_back_deg']:.0f} deg")
        print(f"           unconnected sets: {report['unconnected'][name] or 'none'}")
    report["joints"] = joints(forms)
    print("\nJOINT LOADS (static, gravity)")
    for j in report["joints"]:
        print(f"  {j['joint']:42s} carries {j['carried_g']:5.0f} g  torque {j['torque_Nm']:.2f} Nm  -> {j['type']} "
              f"(x{j['safety']:.1f})  8 mm boss stress {j['stress_8mm_MPa']:.1f} MPa")
    report["winged_clashes"] = clashes(forms["winged"], "T:")
    report["trailer_clashes"] = clashes(forms["trailer"], "T:")
    report["convoy_clashes"] = [r for r in clashes(forms["convoy"], "T:", 0.3) if r[0].startswith("T:") != r[1].startswith("T:")]
    for key in ("winged_clashes", "trailer_clashes", "convoy_clashes"):
        print(f"\n{key}: total {sum(r[2] for r in report[key]):.1f} cm3")
        for r in report[key][:16]:
            print(f"  {r[0]:18s} x {r[1]:18s} {r[2]:6.1f}")
    report["slide_on"] = {"winged": [slide_on(forms["winged"], m) for m in forms["winged"] if m.startswith("T:")],
                          "trailer": [slide_on(forms["trailer"], m) for m in forms["trailer"]]}
    print("\nSLIDE-ON ASSEMBLY (36 mm straight pull)")
    for form, rows in report["slide_on"].items():
        for r in rows:
            print(f"  {form:8s} {r['module']:16s} best {r['direction']:11s} new overlap {r['new_overlap_cm3']:7.2f} cm3")
    dst.write_text(json.dumps(report), encoding="utf-8")


if __name__ == "__main__":
    main()
