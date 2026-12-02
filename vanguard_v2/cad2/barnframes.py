"""
Frames of the barn-door change, grouped like the steps of reference_v20, plus the leg armour.  Every frame is the same mechanism the
tests move.  python barnframes.py <jointed_robot_cache> <truck_panel_dir> <out>
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import barn  # noqa: E402
import body  # noqa: E402
import cache  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402
import wear  # noqa: E402

N = 6                                        # frames per movement
STEPS = (("1  Trailer, closed", ()),
         ("2  Retract: front side panels fold back, rear 3-axle wheels slide up", ("fair", "wheels")),
         ("3  Cannons up, floor flaps fold in, skirts slide forward", ("cannon", "floor", "slide")),
         ("4  Swing links push both walls out", ("link",)),
         ("5  Walls swing open like barn doors; half roofs fold in", ("yaw", "roof")),
         ("6  Split: upper wing lifts, lower wing swings down into X-wing", ("pitch",)),
         ("7  Compact: rear halves fold behind, arm down, swept tips out", ("book", "compact", "coupler", "tip")),
         ("8  Docked on the robot back (clean sleek legs, zero leg boxes!)", ()))


def main(jc, bd, out):
    parts = barn.all_parts()
    lower = barn.LOWER_ANGLE
    ease = lambda t: float(0.5 - 0.5 * np.cos(np.pi * t))  # noqa: E731
    frames, done = [], {}

    def add(step, state, lift=0.0, robot=False):
        mats = {k: rig.T(0.0, 0.0, lift) @ m for k, m in barn.all_poses(state, lower).items()}
        frames.append({"label": STEPS[step][0], "step": step, "hide": [] if robot else ["robot"],
                       "mats": {k: np.asarray(v).tolist() for k, v in mats.items()}})

    add(0, {})
    for step, (_, keys) in enumerate(STEPS):
        for key in keys:
            for i in range(1, N):
                add(step, {**done, key: ease(i / (N - 1))})
            done[key] = 1.0
    # Lift X-Wing backpack smoothly to docking height onto the robot's upper back
    start = barn.all_poses(done, lower)
    M = 10
    for i in range(M + 3):
        t = ease(min(i / (M - 1), 1.0))
        mats = {k: rig.T(0.0, 0.0, barn.ROBOT_LIFT * t) @ m for k, m in start.items()}
        frames.append({"label": STEPS[7][0], "step": 7, "hide": [] if i >= M else ["robot"],
                       "mats": {k: np.asarray(v).tolist() for k, v in mats.items()}})

    meta, panels = cache.load(jc), body.load(bd)
    place = rig.T(0.0, 0.0, barn.ROBOT_LIFT) @ np.linalg.inv(barn.to_robot())
    w = rig.world(rig.ROBOT)
    robot = [(m["name"], m["color"], rig.place(m["part"], place @ rig.matrix_of(w, m)), "robot") for m in meta]
    for k, (items, m) in wear.plates(panels, wear.CFG).items():
        robot += [(n + "_" + k, c, rig.place(p, place @ m), "robot") for n, c, p in items]
    scene.write(out, [(n, c, p, k) for k, v in parts.items() for n, c, p in v] + robot)
    (Path(out) / "frames.json").write_text(json.dumps({"per_step": N, "frames": frames}), encoding="utf-8")
    print(len(frames), "frames")


if __name__ == "__main__":
    main(*sys.argv[1:4])
