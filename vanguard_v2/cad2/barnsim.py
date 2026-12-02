"""
Collision test of the whole barn-door change, with exact solids: every movement in order, every pair of links.
python barnsim.py [steps] [lower_angle] [only_stage]
"""
import itertools
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import barn  # noqa: E402
import wingsim  # noqa: E402

LOWER = barn.LOWER_ANGLE


def state(i, t):
    s = {k: 1.0 for k, _ in barn.ORDER[:i]}
    s[barn.ORDER[i][0]] = t
    return s


def run(clouds, steps=12, lower=LOWER, only=None, verbose=True):
    """-> {(a, b): (peak mm3, stage, t, parts)}.  Left-left pairs are skipped (mirror of right-right)."""
    names = sorted(clouds)
    pairs = [(a, b) for a, b in itertools.combinations(names, 2) if not (a.endswith("_L") and b.endswith("_L"))
             and not (a.endswith("_L") and not b.endswith("_R")) and not (b.endswith("_L") and not a.endswith("_R"))]
    found, tested, count = {}, set(), 0
    for i, (key, title) in enumerate(barn.ORDER):
        if only and key not in only:
            continue
        t0 = time.time()
        for t in np.linspace(0.0, 1.0, steps + 1):
            mats = barn.all_poses(state(i, float(t)), lower)
            posed = {}
            count += 1
            for a, b in pairs:
                rel = np.round(np.linalg.inv(mats[a]) @ mats[b], 5)
                sig = (a, b, rel.tobytes())
                if sig in tested:                       # these two have already been tested in this relative position
                    continue
                tested.add(sig)
                for k in (a, b):
                    if k not in posed:
                        posed[k] = clouds[k].moved(mats[k])
                v, worst = wingsim.overlap(posed[a], posed[b])
                if v > 0.5 and v > found.get((a, b), (0,))[0]:
                    found[(a, b)] = (v, key, round(float(t), 2), worst)
        if verbose:
            print(f"  {i + 1:2d} {title:55s} {time.time() - t0:5.1f} s", flush=True)
    return found, count


def report(found, count, top=60):
    print(f"\n{count} positions tested.  Link pairs that overlap: {len(found)}")
    for (a, b), (v, key, t, worst) in sorted(found.items(), key=lambda kv: -kv[1][0])[:top]:
        print(f"  {a:10s} x {b:10s} {v:9.1f} mm3  first worst in '{key}' t={t}   {worst[1]} / {worst[2]}")


def clouds_of(parts):
    return {k: wingsim.Cloud([(n, p) for n, c, p in v]) for k, v in parts.items()}


if __name__ == "__main__":
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    lower = float(sys.argv[2]) if len(sys.argv) > 2 else LOWER
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    report(*run(clouds_of(barn.all_parts()), steps, lower, only))
