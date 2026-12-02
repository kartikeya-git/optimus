"""
Fit, balance and joint-load checks on every mode.
Usage: python checks.py <jointed_cache> <body_dir> <trailer_dir> <report.json>
Voxel size 2 mm.  Printed mass = solid volume x 40 % x 1.25 g/cm3.  Joint loads are a static hand calculation
from those masses (no finite-element analysis, nothing test printed).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tow  # noqa: E402,F401
import numpy as np  # noqa: E402
from scipy.spatial import ConvexHull  # noqa: E402

import body  # noqa: E402
import cache  # noqa: E402
import loose  # noqa: E402
import rig  # noqa: E402
import voxel  # noqa: E402

RES, CM3 = 2.0, 2.0 ** 3 / 1000.0
GRAMS = 0.40 * 1.25                       # grams per cm3 of solid model


def grouped(items):
    by = {}
    for name, colour, part, group in items:
        by.setdefault(group, []).append(part)
    return {g: voxel.union([voxel.fill(p, RES) for p in ps]) for g, ps in by.items()}


def overlaps(groups, pick):
    names = list(groups)
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if not pick(a, b):
                continue
            v = voxel.member(groups[a], groups[b]).sum() * CM3
            if v > 0.5:
                out.append((round(float(v), 1), a, b))
    return sorted(out, reverse=True)


def balance(groups):
    keys = voxel.union(list(groups.values()))
    pts = voxel.centres_of(keys, RES)
    com, mass = pts.mean(0), len(keys) * CM3 * GRAMS
    floor = pts[pts[:, 2] < pts[:, 2].min() + 2.5][:, :2]
    hull = ConvexHull(floor)
    # distance from the centre of mass (seen from above) to each edge of the footprint; negative = outside
    margins = [-(eq[:2] @ com[:2] + eq[2]) for eq in hull.equations]
    margin = float(min(margins))
    y0, y1 = floor[:, 1].min(), floor[:, 1].max()
    return dict(mass_g=round(float(mass)), com=[round(float(v), 1) for v in com], margin_mm=round(margin, 1),
                tip_deg=round(float(np.degrees(np.arctan2(margin, com[2] - pts[:, 2].min()))), 1),
                support_y=[round(float(y0)), round(float(y1))])


def mass_of(groups, names):
    keys = voxel.union([groups[n] for n in names if n in groups])
    if not len(keys):
        return 0.0, np.zeros(3)
    pts = voxel.centres_of(keys, RES)
    return len(keys) * CM3 * GRAMS, pts.mean(0)


def torque(mass_g, com, at, axis):
    """Gravity torque in Nm about the line through `at` along `axis`."""
    r = (com - np.array(at)) / 1000.0
    f = np.array((0.0, 0.0, -mass_g / 1000.0 * 9.81))
    a = np.array(axis, float) / np.linalg.norm(axis)
    return abs(float(np.cross(r, f) @ a))


if __name__ == "__main__":
    meta, pieces = cache.load(sys.argv[1]), body.load(sys.argv[2])
    report = {}
    robot_names = None
    for mode in ("truck", "robot", "robot_clean", "winged", "trailer", "convoy"):
        if mode == "robot_clean":
            import modes
            items = modes.robot_core(meta, pieces)
        else:
            items = loose.mode_items(meta, pieces, sys.argv[3], mode)
        groups = grouped(items)
        rec = {"balance": balance(groups)}
        if mode != "robot_clean":
            rec["loose"] = len(loose.components(items))
        if mode in ("truck", "robot", "winged"):
            # body piece / trailer module against robot bodies and against each other (robot-robot is the joint test)
            rec["overlaps"] = overlaps(groups, lambda a, b: not (a.startswith("core_") and b.startswith("core_")))
        if mode == "convoy":
            rec["overlaps"] = overlaps(groups, lambda a, b: a.startswith("T") != b.startswith("T"))
        if mode == "trailer":
            rec["overlaps"] = overlaps(groups, lambda a, b: True)
        report[mode] = rec
        b = rec["balance"]
        print(f"\n{mode.upper():12s} {b['mass_g']:5d} g  balance margin {b['margin_mm']:6.1f} mm  tips at {b['tip_deg']:5.1f} deg"
              f"  loose clusters {rec.get('loose', '-')}")
        ov = rec.get("overlaps", [])
        print(f"  overlaps over 0.5 cm3: {len(ov)}, total {sum(v for v, _, _ in ov):.1f} cm3")
        for v, a, b_ in ov[:10]:
            print(f"    {a:20s} x {b_:20s} {v:6.1f}")
        if mode in ("robot", "winged"):
            robot_names = groups

            def sel(*prefixes):
                return [g for g in groups if g.startswith(prefixes)]
            loads = []

            def load(name, names, at, axis):
                m, c = mass_of(groups, names)
                t = torque(m, c, at, axis)
                loads.append((name, round(float(m)), round(t, 2)))
            arm = ["core_upper_arm", "core_forearm", "core_hand", "core_arm_block"]
            if mode == "robot":
                hand_side = max(("core_hand",), key=len)
                load("both arms hang on the shoulder links (per side, half)", sel(*arm), (55.75, 0, 243), (1, 0, 0))
                load("left arm holding the hood shield, at the shoulder (sideways)", ["nose"], (55.75, 0, 233), (0, 1, 0))
                load("left arm holding the hood shield, at the elbow", ["nose"], (55.75, 0, 215), (1, 0, 0))
            else:
                for s in "R", "L":
                    wing = [g for g in groups if g.startswith("T") and g.endswith("_" + s) and not g.startswith("Tcannon")]
                    load(f"wing {s} on its hub (about the front-back axis)", wing, (60 if s == "R" else -60, 110, 250), (0, 1, 0))
                pack = [g for g in groups if g.startswith("T")] + ["cab"]
                load("whole trailer gear on the back dock (tipping backward)", pack, (0, 40, 240), (1, 0, 0))
            rec["loads"] = loads
            for name, m, t in loads:
                print(f"  load: {name:62s} {m:5d} g {t:6.2f} Nm")
    Path(sys.argv[4]).write_text(json.dumps(report, indent=1), encoding="utf-8")
