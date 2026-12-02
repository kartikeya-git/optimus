"""Robot core + armour units = every piece of Vanguard; any pose can be produced from it.

  python cache.py <cache>       build the robot pieces
  python assembly.py <cache>    build, trim and save the armour units
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import export_brep, import_brep  # noqa: E402

import cache  # noqa: E402
import rig  # noqa: E402
import units  # noqa: E402

# unit-name prefix -> robot bodies it must be cut clear of
TRIM = {"cab": ("chest", "head", "pelvis", "waist_rotor", "forearm", "upper_arm", "shoulder", "thigh", "skirt"),
        "hood": ("chest", "head", "forearm", "shoulder"),
        "fender": ("shin", "thigh", "wheel_front", "wheel_rear", "foot", "ankle_flap"),
        "fifth": ("shin", "thigh"),
        "tank": ("thigh", "shin", "skirt", "forearm", "pelvis"),
        "corner": ("shoulder", "shoulder_wheel", "chest", "head"),
        "arch": ("shoulder", "shoulder_wheel", "forearm", "upper_arm", "chest"),
        "stack": ("chest", "head", "shoulder"),
        "face": ("pelvis", "skirt", "thigh")}

# armour that also has to be cut clear of other armour: unit -> units it must never run into
CLEAR_OF = {"archR": ("cornerR", "hoodsideR", "stackR"), "archL": ("cornerL", "hoodsideL", "stackL"),
            "cab": ("hood", "hoodsideR", "hoodsideL", "tankR", "tankL"),
            "tankR": ("fender0R", "stackL"), "tankL": ("fender0L", "stackR")}


def stowed(armour, value):
    return {"u_" + u.name: value for u in armour}


def robot_pose(armour, **kw):
    return rig.pose(**{**stowed(armour, 1.0), **kw})


def truck_pose(armour, **kw):
    p = dict(rig.TRUCK)
    p.update(stowed(armour, 0.0))
    p.update(kw)
    return p


def build_armour(cache_dir):
    import sequence
    import trim
    import truck2
    meta = cache.load(cache_dir)
    face, core = truck2.chest_face(meta)
    armour = [face] + truck2.build()
    byname = {u.name: u for u in armour}
    slotted = cut_arm_slots(core, face)
    path = ([p for *_, p in sequence.frames(armour, 7)] + [truck_pose(armour), robot_pose(armour)]
            + [p for stage, title, t, p in sequence.frames(armour, 24) if "Lamp" in title or "Hood" in title])
    for u in armour:
        prefix = next((k for k in TRIM if u.name.startswith(k)), None)
        if prefix is None:
            continue
        others = [byname[n] for n in CLEAR_OF.get(u.name, ())]
        if u.name == "face":                               # only the added bumper is cut, never the chest itself
            own = [x for x in u.pieces if not x[0].startswith("bmp_")]
            u.pieces = [x for x in u.pieces if x[0].startswith("bmp_")]
            trim.trim(u, core, [robot_pose(armour)], TRIM[prefix], verbose=True)
            u.pieces = own + u.pieces
            continue
        trim.trim(u, core, path, TRIM[prefix], others=others, verbose=True)
    dst = Path(cache_dir) / "armour"
    dst.mkdir(exist_ok=True)
    out = []
    for u in armour:
        for i, (n, c, p) in enumerate(u.pieces):
            export_brep(p, str(dst / f"{u.name}__{i}.brep"))
        out.append({"name": u.name, "carrier": u.carrier, "ops": u.ops, "mechanism": u.mechanism,
                    "pieces": [(n, c) for n, c, _ in u.pieces]})
    (dst / "units.json").write_text(json.dumps(out), encoding="utf-8")
    (dst / "core.json").write_text(json.dumps([m["name"] for m in core]), encoding="utf-8")
    for m in core:
        if m["name"] in slotted:
            export_brep(m["part"], str(dst / f"core__{m['name']}.brep"))
    (dst / "slotted.json").write_text(json.dumps(sorted(slotted)), encoding="utf-8")
    print(f"armour saved: {len(armour)} units, {sum(len(u.pieces) for u in armour)} pieces")


def cut_arm_slots(core, face):
    """Slots through the chest shell for the whole travel of the two chest-face swing arms."""
    from build123d import Compound
    arms = [p for n, _, p in face.pieces if n.startswith("face_arm")]
    chest = [m for m in core if m["body"] == "chest"]
    changed = set()
    for i in range(0, 25):
        pose = rig.pose(u_face=i / 24)
        mat = units.matrix(face, rig.world(pose), pose)
        for arm in arms:
            swept = rig.place(arm, mat)
            a = swept.bounding_box()
            for m in chest:
                if m["part"] is None:
                    continue
                b = m["part"].bounding_box()
                if (a.max.X < b.min.X or a.min.X > b.max.X or a.max.Y < b.min.Y or a.min.Y > b.max.Y
                        or a.max.Z < b.min.Z or a.min.Z > b.max.Z):
                    continue
                try:
                    cut = m["part"] - swept
                    left = [s for s in cut.solids() if s.volume > 2.0] if cut is not None else []
                except Exception:                             # noqa: BLE001
                    continue
                if abs(sum(s.volume for s in left) - m["part"].volume) < 0.5:
                    continue
                changed.add(m["name"])
                m["part"] = None if not left else (left[0] if len(left) == 1 else Compound(children=left))
    core[:] = [m for m in core if m["part"] is not None]
    changed &= {m["name"] for m in core}
    print(f"  arm slots cut through {len(changed)} chest pieces", flush=True)
    return changed


def load(cache_dir):
    meta = cache.load(cache_dir)
    dst = Path(cache_dir) / "armour"
    keep = set(json.loads((dst / "core.json").read_text(encoding="utf-8")))
    core = [m for m in meta if m["name"] in keep]
    slotted = set(json.loads((dst / "slotted.json").read_text(encoding="utf-8")))
    for m in core:
        if m["name"] in slotted:
            m["part"] = import_brep(str(dst / f"core__{m['name']}.brep"))
    armour = []
    for d in json.loads((dst / "units.json").read_text(encoding="utf-8")):
        u = units.Unit(d["name"], tuple(d["carrier"]), d["ops"], d["mechanism"])
        u.pieces = [(n, c, import_brep(str(dst / f"{u.name}__{i}.brep"))) for i, (n, c) in enumerate(d["pieces"])]
        armour.append(u)
    return core, armour


def pose_all(core, armour, pose):
    """[(name, colour, part, group)] for one pose."""
    w = rig.world(pose)
    out = [(m["name"], m["color"], rig.place(m["part"], rig.matrix_of(w, m)), m["body"]) for m in core]
    for u in armour:
        mat = units.matrix(u, w, pose)
        out += [(f"{n}__{u.name}_{i}", c, rig.place(p, mat), u.name) for i, (n, c, p) in enumerate(u.pieces)]
    return out


if __name__ == "__main__":
    build_armour(sys.argv[1])
