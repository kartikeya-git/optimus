"""Verify the joints.  Usage: python jcheck.py <robot_cache> <jointed_cache>
1. apply the joints to the cached robot and save the jointed robot
2. every joint's two halves: overlap with each other at steps through the travel
3. every rigid body: which hardware parts are not touching the rest of their body"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from build123d import export_brep  # noqa: E402
from scipy import ndimage  # noqa: E402

import cache  # noqa: E402
import joints  # noqa: E402
import rig  # noqa: E402
import voxel  # noqa: E402

meta = cache.load(sys.argv[1])
kit_ = joints.build()
done = joints.apply(meta, kit_, verbose=True)
bad = [m["name"] for m in done if not m["part"].is_valid]
print("  invalid pieces:", bad[:10])
dst = Path(sys.argv[2]); dst.mkdir(parents=True, exist_ok=True)
for m in done:
    export_brep(m["part"], str(dst / f"{m['name']}.brep"))
(dst / "parts.json").write_text(json.dumps([{k: m[k] for k in ("name", "color", "body", "side", "region")} for m in done]))
hw = {n: p for n, c, p, k in kit_.hw}


def vol(a, b):
    x = a & b
    return 0.0 if x is None else sum(s.volume for s in x.solids())


print("\nJOINT HALVES (overlap between the male and female part, mm3; click bumps are meant to touch)")
rows = []
for j in kit_.joints:
    a = hw.get(j["male"]); b = hw.get(j["female"])
    if a is None or b is None:
        # slides whose sleeve is named after another joint
        print(f"  {j['name']:18s} MISSING {j['male'] if a is None else j['female']}")
        continue
    worst = 0.0
    kind = j["kind"]
    if "clevis" in kind or "turntable" in kind or "knuckle" in kind or "pin pivot" in kind:
        nums = [float(t) for t in __import__("re").findall(r"\d+", j["travel"])]
        top = max(nums) if nums else 90.0
        for ang in np.linspace(-top, top, 9):
            m = rig.R(j["axis"], float(ang), j["at"])
            worst = max(worst, vol(rig.place(a, m), b))
    else:
        travel = j.get("slide", 15.0)
        if j["name"].startswith("hip_slide"):
            a = a + hw[f"j_hip_splay_{j['name'][-1]}_tongue"]
        pin = hw.get(f"j_{j['name']}_pin")
        for f in np.linspace(0, 1, 7):
            m = rig.T(*(np.array(j["axis"], float) * travel * f))
            moved = rig.place(a, m)
            worst = max(worst, vol(moved, b))
            if pin is not None:                       # the stop screw must stay in its slot over the whole travel
                worst = max(worst, vol(moved, pin))
        if pin is not None:                           # ... and must stop the part 1 mm past each end
            for over in (-1.6, abs(travel) + 1.6):
                m = rig.T(*(np.array(j["axis"], float) * np.sign(travel) * over))
                if vol(rig.place(a, m), pin) < 0.3:
                    print(f"  {j['name']:18s} NO END STOP at {over:+.1f} mm")
    rows.append((j["name"], worst))
    print(f"  {j['name']:18s} {kind:34s} #4x{j['screw']:<3}  {j['size']:34s} travel {j['travel']:26s} overlap {worst:6.1f}")

print("\nSLIDE ENGAGEMENT (length of the moving part still inside its guide at full travel)")
for j in kit_.joints:
    if "slide" not in j or j["name"].startswith("rear_carrier"):
        continue
    a, b = hw[j["male"]], hw[j["female"]]
    ax = int(np.argmax(np.abs(j["axis"])))
    lo = lambda bb: (bb.min.X, bb.min.Y, bb.min.Z)[ax]                                        # noqa: E731
    hi = lambda bb: (bb.max.X, bb.max.Y, bb.max.Z)[ax]                                        # noqa: E731
    m = rig.T(*(np.array(j["axis"], float) * j["slide"]))
    p, q = rig.place(a, m).bounding_box(), b.bounding_box()
    print(f"  {j['name']:18s} {min(hi(p), hi(q)) - max(lo(p), lo(q)):5.1f} mm")

print("\nALL JOINT PARTS against all joint parts on other bodies, at every stage and half stage of the transformation")
import importlib.util  # noqa: E402
_s = importlib.util.spec_from_file_location("movetest", Path(__file__).resolve().parent / "sim.py")
mt = importlib.util.module_from_spec(_s); _s.loader.exec_module(mt)
worst_pairs = {}
poses = [p for i, (_, _, p) in enumerate(mt.frames(2))]
for pose in poses:
    w = rig.world({**pose, "lie": 0})
    placed = []
    for n, c, q, key in kit_.hw:
        m = w[key] if key in w else w[(key[0], 0)]
        g = rig.place(q, m)
        placed.append((n, key, g, g.bounding_box()))
    for i, (n1, k1, g1, b1) in enumerate(placed):
        for n2, k2, g2, b2 in placed[i + 1:]:
            if k1 == k2 or b1.min.X > b2.max.X or b1.max.X < b2.min.X or b1.min.Y > b2.max.Y or b1.max.Y < b2.min.Y \
                    or b1.min.Z > b2.max.Z or b1.max.Z < b2.min.Z:
                continue
            v = vol(g1, g2)
            if v > worst_pairs.get((n1, n2), 0.0):
                worst_pairs[(n1, n2)] = v
bad = sorted(((v, k) for k, v in worst_pairs.items() if v > 2.0), reverse=True)
print(f"  {len(poses)} poses; pairs overlapping by more than 2 mm3: {len(bad)}")
for v, (n1, n2) in bad[:30]:
    print(f"    {n1:30s} x {n2:30s} {v:8.1f} mm3")

print("\nBODIES (are all hardware parts joined to their body?)")
groups = {}
for m in done:
    groups.setdefault(rig.key_of(m), []).append(m)
for key, ms in sorted(groups.items()):
    if not any(m["region"] == "joint" for m in ms):
        continue
    keys = [voxel.fill(m["part"], 1.0) for m in ms]
    allk = voxel.union(keys)
    pts = voxel.centres_of(allk, 1.0)
    idx = np.floor(pts - pts.min(0)).astype(int) + 2
    grid = np.zeros(idx.max(0) + 3, bool); grid[tuple(idx.T)] = True
    lab, n = ndimage.label(ndimage.binary_dilation(grid, iterations=1), structure=np.ones((3, 3, 3)))
    of = lab[tuple(idx.T)]
    main = np.bincount(of).argmax()
    loose = []
    for m, kk in zip(ms, keys):
        if m["region"] != "joint" or not len(kk):
            continue
        p = voxel.centres_of(kk, 1.0)
        q = np.floor(p - pts.min(0)).astype(int) + 2
        if not np.any(lab[tuple(q.T)] == main):
            loose.append(m["name"])
    print(f"  {key[0]:16s} {key[1]:+d}  solid groups {n:3d}  loose joint parts: {loose if loose else 'none'}")
print("\nscrews:", len(kit_.screws), " 13 mm:", sum(1 for _, l in kit_.screws if l == 13), " 19 mm:", sum(1 for _, l in kit_.screws if l == 19))
