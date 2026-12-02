"""
Joint-readiness audit.
  1. In the neutral pose, every axle-type feature must be square: a part turning about X must be exactly as thick in X
     as it was designed (a tilted disc or wheel reads thicker).
  2. Overlap between different rigid bodies, in both poses.  The appearance model overlaps freely; each overlap is
     something the jointed design has to cut away (jointed neighbours) or redesign (everything else).
All volumes and lengths are at the 300 mm print scale.  Usage: python audit_joints.py [--no-overlap]
"""
import contextlib
import io
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402
import skeleton as sk  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    display = model.build()
neutral = model.neutral(display)
body = dict(model.BODY)
K = model.kit.K
byname = {n: p for n, _, p in neutral}

# ---------------------------------------------------------------- 1. squareness of axle features (neutral pose)
EXPECT_X = {"tyre0": 15.6, "tyre1": 15.6, "knee_disc": None, "ankle_disc": None, "elbow_drum": 10.8, "hip_ball": None,
            "socket_drum": 2.0}
print("axle squareness in the neutral pose (width along the axle vs designed, print mm)")
for nm, width in EXPECT_X.items():
    key = f"{nm}_R" if f"{nm}_R" in byname else nm
    if key not in byname or width is None:
        continue
    bb = byname[key].bounding_box()
    got = bb.size.X
    tilt = abs(got - width) / max(bb.size.Z, 1)
    print(f"  {nm:12s} designed {width * K:6.2f}  measured {got * K:6.2f}  ->  tilt about {math.degrees(math.asin(min(tilt, 1))):4.1f} deg")
c0, c1 = byname["tyre0_R"].bounding_box().center(), byname["tyre1_R"].bounding_box().center()
print(f"  wheel mid-planes: front x={c0.X * K:.2f}  rear x={c1.X * K:.2f}  (difference {abs(c0.X - c1.X) * K:.2f})")
print(f"  axle spacing {math.dist((c0.Y, c0.Z), (c1.Y, c1.Z)) * K:.1f}, tyre diameter {37 * K:.1f}, "
      f"gap {(math.dist((c0.Y, c0.Z), (c1.Y, c1.Z)) - 37) * K:.1f}")
leg_inner = min(p.bounding_box().min.X for n, _, p in neutral if n.endswith("_R") and body[n] in sk.LEG_BODIES + ("foot",))
print(f"  innermost point of the straight right leg: x = {leg_inner * K:.1f}  "
      f"({'legs clear each other' if leg_inner >= 0 else f'the two legs overlap by {-2 * leg_inner * K:.1f}'})")

if "--no-overlap" in sys.argv:
    sys.exit()

# ---------------------------------------------------------------- 2. overlap between rigid bodies
JOINTED = {frozenset(p) for p in (("head", "chest"), ("chest", "shoulder"), ("shoulder", "upper_arm"),
                                  ("upper_arm", "forearm"), ("forearm", "hand"), ("hand", "rifle"),
                                  ("chest", "waist_rotor"), ("waist_rotor", "pelvis"), ("chest", "pelvis"),
                                  ("pelvis", "thigh"), ("thigh", "shin"), ("shin", "foot"), ("shin", "wheel_front"),
                                  ("shin", "wheel_rear"))}


def overlaps(items):
    use = [(n, p, p.bounding_box()) for n, _, p in items if not n.endswith("_L") or body[n] == "rifle"]
    use = [u for u in use if body[u[0]] != "rifle"]
    total = {}
    for i, (na, pa, a) in enumerate(use):
        for nb, pb, b in use[i + 1:]:
            if body[na] == body[nb]:
                continue
            if a.max.X <= b.min.X or b.max.X <= a.min.X or a.max.Y <= b.min.Y or b.max.Y <= a.min.Y or \
                    a.max.Z <= b.min.Z or b.max.Z <= a.min.Z:
                continue
            common = pa & pb
            vol = 0.0 if common is None else sum(s.volume for s in common.solids())
            if vol * K ** 3 > 1.0:
                key = frozenset((body[na], body[nb]))
                total.setdefault(key, []).append((vol * K ** 3, na, nb))
    return total


for label, items in (("DISPLAY (A-stance)", display), ("NEUTRAL (straight limbs)", neutral)):
    found = overlaps(items)
    print(f"\noverlap between rigid bodies, {label}: mm^3 at print scale")
    for jointed, title in ((True, "joint neighbours (clearance has to be cut at the joint)"),
                           (False, "NOT joint neighbours (a real clash to design out)")):
        rows = sorted(((sum(v for v, _, _ in hits), key, hits) for key, hits in found.items() if (key in JOINTED) == jointed),
                      reverse=True, key=lambda r: r[0])
        print(f"  {title}: {len(rows)} body pairs")
        for vol, key, hits in rows:
            worst = max(hits)
            print(f"    {' / '.join(sorted(key)):28s} {vol:8.0f}   biggest: {worst[1]} x {worst[2]} ({worst[0]:.0f})")
