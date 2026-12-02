"""Render scenes of the block model.  python br_export.py <jointed_robot_cache> <truck_panel_dir> <out_dir>"""
import pickle
import sys
from pathlib import Path

import numpy as np
from build123d import export_brep, import_brep

import br_base as bb
import br_model as M
import br_spec as S
from br_base import moved, rig

import am_forms  # noqa: E402
import scene  # noqa: E402

# one colour per block for the "which block goes where" pictures
MAP = {"stilt": "K", "beam": "K", "shin": "B", "flank": "A", "heel": "L", "shinlow": "W", "flare": "B", "ankle": "A",
       "foot": "W", "knee": "L", "pauldron": "A", "wing": "B", "winglet": "L", "forearm": "W", "vent": "L",
       "abdomen": "A", "pack": "B", "pylon": "A", "blade": "W", "lid": "W"}


def items_of(d, by_block=False):
    out = []
    for k, v in d.items():
        base = k[:-2] if k.endswith(("_R", "_L")) else k
        for n, c, p in v:
            colour = c
            if by_block and base in MAP:
                colour = MAP[base]
            out.append((n, colour, p, k))
    return out


def main(jc, bd, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    model = M.build(jc, log=lambda *a: print(*a, flush=True))
    save(model, out / "model")
    write_scenes(model, jc, bd, out)


def save(model, folder):
    """Keep the built solids so that checks and pictures need not build again."""
    folder.mkdir(parents=True, exist_ok=True)
    lean = dict(blocks={}, special={}, pins_trailer=[], pins_robot=[], share=model["share"])
    k = [0]

    def keep(q):
        k[0] += 1
        export_brep(q, str(folder / f"s{k[0]}.brep"))
        return f"s{k[0]}"

    for name, b in model["blocks"].items():
        lean["blocks"][name] = dict(body=keep(b.body), to_arm=b.to_arm, pair=b.pair, colour=b.colour,
                                    extras=[(n, c, keep(q)) for n, c, q in b.extras])
    for key, s in model["special"].items():
        lean["special"][key] = dict({k_: v_ for k_, v_ in s.items() if k_ != "items"},
                                    items=[(n, c, keep(q)) for n, c, q in s["items"]])
    lean["robot"] = [(n, b_, s_, keep(p_)) for n, b_, s_, p_ in model["robot"]]
    for table in ("pins_trailer", "pins_robot"):
        for e in model[table]:
            lean[table].append(dict(a=e["a"], b=e["b"], axis=e["axis"], ok=e.get("ok"),
                                    solids=[(keep(q), p, n, f) for q, p, n, f in e["solids"]]))
    (folder / "model.pkl").write_bytes(pickle.dumps(lean))


def load(folder, jc):
    folder = Path(folder)
    lean = pickle.loads((folder / "model.pkl").read_bytes())
    get = lambda s: import_brep(str(folder / f"{s}.brep"))  # noqa: E731
    blocks = {}
    for name, d in lean["blocks"].items():
        b = M.Block(name, get(d["body"]), d["to_arm"], d["pair"], [(n, c, get(s)) for n, c, s in d["extras"]])
        b.colour = d["colour"]
        blocks[name] = b
    special = {k: dict(v, items=[(n, c, get(s)) for n, c, s in v["items"]]) for k, v in lean["special"].items()}
    pins = {t: [dict(e, solids=[(get(q), p, n, f) for q, p, n, f in e["solids"]]) for e in lean[t]]
            for t in ("pins_trailer", "pins_robot")}
    robot = [(n, b_, s_, get(p_)) for n, b_, s_, p_ in lean["robot"]]
    return dict(robot=robot, blocks=blocks, special=special, share=lean["share"], **pins)


def robot_items(model, jc, dark=False):
    meta = bb.ab.cache.load(jc)
    colour = {m["name"]: m["color"] for m in meta}
    up = rig.T(0.0, 0.0, bb.LIFT)
    return [(n, "K" if dark else colour[n], moved(p, up), "robot") for n, b, s, p in model["robot"]]


def convoy_items(model, jc, bd):
    truck, _ = am_forms.truck_items(jc, bd)
    truck = [t for t in truck if not t[0].startswith("drawbar_")]
    shift = rig.T(0.0, 321.5 + M.NOSE_Y, 0.0)
    towed = {k: [(n, c, moved(q, shift)) for n, c, q in v] for k, v in M.trailer_items(model).items()}
    return truck, towed


def write_scenes(model, jc, bd, out):
    tr = M.trailer_items(model)
    arm = M.armoured_items(model)
    scene.write(out / "trailer", items_of(tr))
    scene.write(out / "trailer_map", items_of(tr, True))
    scene.write(out / "armoured", items_of(arm) + robot_items(model, jc))
    scene.write(out / "armoured_map", items_of(arm, True) + robot_items(model, jc, dark=True))
    if bd:
        truck, towed = convoy_items(model, jc, bd)
        scene.write(out / "convoy", [i[:4] for i in truck] + items_of(towed))
    # the blocks of the trailer, pulled apart by rows
    ex = []
    away = {"foot": (60, -10, 0), "ankle": (60, 0, 0), "flare": (95, -25, 25), "knee": (95, 0, 25),
            "forearm": (95, 10, 25), "shinlow": (95, 30, 25), "pauldron": (130, -40, 60), "wing": (130, 0, 60),
            "winglet": (130, 40, 60), "flank": (95, 55, 25), "shin": (55, 60, 95), "heel": (20, 135, 20),
            "stilt": (20, 0, 0), "beam": (20, 55, -5), "vent": (15, -95, 25), "abdomen": (0, -95, -10),
            "pack": (0, -10, 125), "pylon": (40, 10, 105), "blade": (0, 55, 125), "wheel0": (120, 0, -15),
            "wheel1": (120, 15, -15), "wheel2": (120, 30, -15), "cannon": (10, -50, 175), "drawbar": (0, -150, -10), "lid": (0, 0, 80)}
    for k, v in M.trailer_items(model, pins=False).items():
        base = k[:-2] if k.endswith(("_R", "_L")) else k
        mv = np.array(away.get(base, (0, 0, 0)), float)
        if k.endswith("_L"):
            mv = mv * np.array((-1, 1, 1))
        for n, c, p in v:
            ex.append((n, MAP.get(base, c), moved(p, rig.T(*mv)), k))
    scene.write(out / "exploded", ex)


if __name__ == "__main__":
    main(*sys.argv[1:4])
