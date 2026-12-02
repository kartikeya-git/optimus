"""
Collision test of the pod fold and of the whole trailer / winged poses, with exact solids (no voxels).
python wingsim.py [steps]
"""
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig  # noqa: E402
import wing  # noqa: E402

STAGES = (("slide", "Pull the side pod off the middle block"),
          ("roof", "Fold the half roofs down inside"),
          ("end", "Fold the front wall and rear door halves flat inside"),
          ("fan", "Fan the five skirt blades out"),
          ("gear", "Swing the three wheels up into the wing"),
          ("shut", "Close the side like a book"))


class Cloud:
    """Solids with bounding boxes, for fast exact overlap tests."""

    def __init__(self, items):
        """items: [(label, solid)]"""
        self.items = []
        for label, p in items:
            for sol in p.solids():
                b = sol.bounding_box()
                self.items.append((label, sol, np.array((b.min.X, b.min.Y, b.min.Z)), np.array((b.max.X, b.max.Y, b.max.Z))))

    def moved(self, m):
        c = Cloud([])
        loc = rig.location(m)
        for label, sol, lo, hi in self.items:
            corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            q = rig.apply(m, corners)
            c.items.append((label, sol.moved(loc), q.min(0), q.max(0)))
        return c


def overlap(a, b, tol=0.02):
    """Total shared volume (mm3) between two clouds."""
    total, worst = 0.0, None
    if not a.items or not b.items:
        return 0.0, None
    blo = np.array([i[2] for i in b.items]); bhi = np.array([i[3] for i in b.items])
    for label, sol, lo, hi in a.items:
        hits = np.nonzero(np.all((blo < hi - tol) & (bhi > lo + tol), axis=1))[0]
        for k in hits:
            other = b.items[k]
            try:
                inter = sol & other[1]
            except Exception:                                    # noqa: BLE001
                continue
            if inter is None:
                continue
            v = sum(s.volume for s in inter.solids())
            if v > tol:
                total += v
                if worst is None or v > worst[0]:
                    worst = (v, label, other[0])
    return total, worst


def pod_clouds(links):
    return {k: Cloud([(n, p) for n, c, p in v]) for k, v in links.items()}


def state_at(i, t):
    s = {k: 1.0 for k, _ in STAGES[:i]}
    s[STAGES[i][0]] = t
    if i > 0:
        s["out"] = 160.0                      # once it is off the core the pod is in your hands, clear of everything
    return s


def check_pod(links, steps=24, extra=None, verbose=True):
    """-> {(linkA, linkB): (peak mm3, stage, t, worst part pair)}"""
    clouds = pod_clouds(links)
    names = sorted(clouds)
    found, count = {}, 0
    for i, (key, title) in enumerate(STAGES):
        t0 = time.time()
        moving_before = None
        for t in np.linspace(0.0, 1.0, steps + 1):
            mats = wing.pod_links(state_at(i, float(t)))
            posed = {k: clouds[k].moved(mats[k]) for k in names}
            count += 1
            for a_i, a in enumerate(names):
                for b in names[a_i + 1:]:
                    # links that do not move relative to each other only need testing once per stage
                    rel = np.linalg.inv(mats[a]) @ mats[b]
                    if t > 0:
                        first = wing.pod_links(state_at(i, 0.0))
                        if np.allclose(rel, np.linalg.inv(first[a]) @ first[b], atol=1e-7):
                            continue
                    v, worst = overlap(posed[a], posed[b])
                    if v > 0.05 and v > found.get((a, b), (0,))[0]:
                        found[(a, b)] = (v, key, round(float(t), 2), worst)
            if extra:
                extra(i, float(t), posed)
        if verbose:
            print(f"  stage {i + 1} {title:52s} {time.time() - t0:5.1f} s", flush=True)
    return found, count


if __name__ == "__main__":
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    t = time.time()
    links = wing.pod_parts()
    print(f"built {sum(len(v) for v in links.values())} pod parts in {time.time() - t:.0f} s")
    for k, v in sorted(links.items()):
        bad = [n for n, c, p in v if not p.is_valid]
        if bad:
            print("  INVALID", k, bad)
    found, count = check_pod(links, steps)
    print(f"\n{count} positions tested.  Overlapping link pairs: {len(found)}")
    for (a, b), (v, key, tt, worst) in sorted(found.items(), key=lambda kv: -kv[1][0]):
        print(f"  {a:8s} x {b:8s} {v:9.1f} mm3  in '{key}' at t={tt}   {worst[1]} / {worst[2]}")
