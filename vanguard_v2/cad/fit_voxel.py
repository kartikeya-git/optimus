"""
FIT CHECK in every mode, with 1 mm voxels: how much do different moving bodies share the same space?
  robot    standing: only bodies that share a joint should overlap
  armored  winged equipment against the robot
  truck    packed robot bodies against each other and against the new vehicle parts
  convoy   trailer against tractor
Right half and centre pieces only (the model is symmetric).  Volumes are cm^3 at print scale.  Usage: python fit_voxel.py
"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402
import vehicle  # noqa: E402
import voxel  # noqa: E402

JOINTED = {frozenset(p) for p in (
    ("head", "chest"), ("chest", "shoulder"), ("chest", "waist_rotor"), ("chest", "pelvis"), ("waist_rotor", "pelvis"),
    ("shoulder", "upper_arm"), ("shoulder", "shoulder_wheel"), ("upper_arm", "forearm"), ("forearm", "hand"),
    ("pelvis", "thigh"), ("pelvis", "skirt"), ("thigh", "shin"), ("shin", "foot"), ("shin", "wheel_front"),
    ("shin", "wheel_rear"), ("shin", "ankle_flap"), ("foot", "ankle_flap"), ("chest", "stack"))}


def bodies(items, key):
    groups = {}
    for it in items:
        name = it[0]
        if name.endswith("_L"):
            continue
        groups.setdefault(key(it), []).append(voxel.fill(it[2]))
    return {g: voxel.union(v) for g, v in groups.items()}


def pairs(groups, keep=lambda a, b: True, floor=0.3):
    names = sorted(groups)
    out = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if keep(a, b):
                vol = voxel.member(groups[a], groups[b]).sum() / 1000.0
                if vol >= floor:
                    out.append((vol, a, b))
    return sorted(out, reverse=True)


def show(rows, limit=14):
    for vol, a, b in rows[:limit]:
        print(f"    {a:14s} / {b:14s} {vol:6.1f}")
    if not rows:
        print("    none above 0.3 cm^3")


ONLY = sys.argv[1] if len(sys.argv) > 1 else ""          # e.g. "armored" to check one mode

# ---- standing robot
with contextlib.redirect_stdout(io.StringIO()):
    display = model.build()
robot = model.export_scale(display)
BODY = dict(model.BODY)
g = bodies(robot, lambda it: BODY[it[0]])
found = pairs(g) if ONLY in ("", "robot") else []
print("STANDING ROBOT" if ONLY in ("", "robot") else "(standing robot skipped)")
print("  bodies that do NOT share a joint but overlap (real clashes):")
show([r for r in found if frozenset((r[1], r[2])) not in JOINTED])
print("  bodies that share a joint (clearance still to be cut there):")
show([r for r in found if frozenset((r[1], r[2])) in JOINTED])

if ONLY == "robot":
    sys.exit()

# ---- winged mode
with contextlib.redirect_stdout(io.StringIO()):
    items = vehicle.items_for("armored")
equip = {"wing", "blade", "core", "cannon"}
g = bodies([(n, c, p, grp if grp in equip else "robot:" + BODY.get(n, "?")) for n, c, p, grp in items], lambda it: it[3])
print("WINGED MODE: equipment against the robot")
show(pairs(g, lambda a, b: a.startswith("robot:") != b.startswith("robot:")))

if ONLY == "armored":
    sys.exit()

# ---- truck and convoy
with contextlib.redirect_stdout(io.StringIO()):
    items = vehicle.items_for("truck")
g = bodies(items, lambda it: it[3])
print("TRUCK: shared space between packed bodies and new parts (each needs a hollow, a re-layout or another fold)")
show(pairs(g), 18)
with contextlib.redirect_stdout(io.StringIO()):
    items = vehicle.items_for("convoy")
tr = {"wing", "blade", "core", "cannon", "bogie"}
g = bodies(items, lambda it: "trailer" if it[3] in tr else "tractor")
print("CONVOY: trailer against tractor")
show(pairs(g, floor=0.05))
