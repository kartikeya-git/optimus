"""The middle block's own motions, with exact solids: latch pins in, sides off, pipe in, kingpin folded, cannons up."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig  # noqa: E402
import wing  # noqa: E402
import wingsim  # noqa: E402


def run(steps=16, verbose=True):
    pods = wing.both_pods(wing.pod_parts())
    core = wing.core_parts()
    cc = {k: wingsim.Cloud([(n, p) for n, c, p in v]) for k, v in core.items() if not k.startswith("hub_")}
    pc = {f"{k}_{side}": wingsim.Cloud([(n, p) for n, c, p in v]) for side, links in pods.items() for k, v in links.items()}
    found, count = {}, 0

    def note(stage, t, a, b, v, worst):
        if v > max(1.0, found.get((a, b), (0,))[0]):
            found[(a, b)] = (v, stage, t, worst)

    stow = lambda t: {"pin_R": rig.T(-wing.PIN_PULL * t, 0, 0), "pin_L": rig.T(wing.PIN_PULL * t, 0, 0)}  # noqa: E731
    # 1. pins pull in with the trailer whole
    for t in np.linspace(0, 1, steps + 1):
        count += 1
        for k, m in stow(t).items():
            moved = cc[k].moved(m)
            for other, cloud in list(pc.items()) + [(o, c) for o, c in cc.items() if o != k]:
                note("latch pins pull in", t, k, other, *wingsim.overlap(moved, cloud))
    # 2. both sides slide straight off the block (cannons still lying flat)
    still = {k: (cc[k].moved(stow(1.0)[k]) if k in stow(1.0) else cc[k]) for k in cc}
    for t in np.linspace(0, 1, steps + 1):
        count += 1
        for side in "RL":
            m = rig.T(wing.SLIDE_X * t, 0, 0)
            m = m if side == "R" else wing.mirrored(m)
            for k in [k for k in pc if k.endswith("_" + side)]:
                moved = pc[k].moved(m)
                for other, cloud in still.items():
                    note("sides slide off", t, k, other, *wingsim.overlap(moved, cloud))
    # 3. on the free block: pipe in, kingpin folds, cannons swing up
    moves = {"pipe": lambda t: rig.T(0, 38.0 * t, 0), "king": lambda t: rig.R((1, 0, 0), 90.0 * t, (0, *wing.KING_HINGE)),
             "cannon_R": lambda t: rig.R((1, 0, 0), wing.CANNON_TILT * t, (0, *wing.CANNON_PIN)),
             "cannon_L": lambda t: rig.R((1, 0, 0), wing.CANNON_TILT * t, (0, *wing.CANNON_PIN))}
    done = []
    for key, f in moves.items():
        for t in np.linspace(0, 1, steps + 1):
            count += 1
            moved = still[key].moved(f(t))
            for other, cloud in still.items():
                if other != key:
                    note(f"{key} stows", t, key, other, *wingsim.overlap(moved, cloud))
        still[key] = still[key].moved(f(1.0))
        done.append(key)
    if verbose:
        print(f"middle block: {count} positions, overlapping pairs over 1 mm3: {len(found)}")
        for (a, b), (v, stage, t, worst) in sorted(found.items(), key=lambda kv: -kv[1][0])[:20]:
            print(f"  {a:10s} x {b:10s} {v:8.1f} mm3  '{stage}' t={t:.2f}  {worst[1]} / {worst[2]}")
    return found, count


if __name__ == "__main__":
    run()
