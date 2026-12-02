"""
Scene + per-frame matrices: the trailer coming apart and snapping together as the wings and armour.
The paths between steps show where each piece goes; they are NOT collision tested (the pieces are moved by hand).
python snapframes.py <jointed_robot_cache> <truck_panel_dir> <out>
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body  # noqa: E402
import cache  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402
import snapkit  # noqa: E402
import wear  # noqa: E402

N = 11                                       # frames per step
STAGE = rig.T(0.0, 470.0, 0.0)               # where the finished robot stands, relative to the trailer
PAIRS = (("up_side", "up_roof"), ("lo_side", "lo_roof"), ("mid_side", "mid_roof"), ("fin_side", "fin_roof"),
         ("fill_front", "roof_front"))
LABELS = ["1  Detach: the trailer off the truck", "2  Split: every piece unsnaps",
          "3  Blades shut: side and roof halves close back to back", "4  Wings and armour take shape",
          "5  Merge with the robot"]


def between(a, b, t, c):
    """Rigid in-between of two placements: the piece's own centre c travels straight while it turns."""
    ra, rb = Rotation.from_matrix(a[:3, :3]), Rotation.from_matrix(b[:3, :3])
    r = Slerp([0.0, 1.0], Rotation.concatenate([ra, rb]))(t).as_matrix()
    pa, pb = rig.apply(a, c[None, :])[0], rig.apply(b, c[None, :])[0]
    m = np.eye(4)
    m[:3, :3] = r
    m[:3, 3] = pa + (pb - pa) * t - r @ c
    return m


def main(jc, bd, out):
    P, M = snapkit.kit_pieces()
    cen = {}
    for k, v in P.items():
        lo, hi = wear.bounds(v)
        cen[k] = (lo + hi) / 2
    # exploded trailer: sideways, along and up, in proportion to where the piece sits
    E = {}
    for k, c in cen.items():
        side = np.sign(c[0]) if abs(c[0]) > 6 else 0.0
        E[k] = rig.T(side * (70.0 + 1.5 * abs(c[0])), (c[1] - 505.0) * 0.55, 20.0 + max(c[2] - 50.0, 0.0) * 1.05)
    for k, dz in (("spine", 0.0), ("hatch", 70.0), ("coupler", -30.0), ("tail", 0.0), ("saddle", 120.0), ("pipe", -60.0), ("stand", 40.0)):
        E[k] = rig.T(0.0, (cen[k][1] - 505.0) * 0.55, 70.0 + dz)
    for i in (1, 2, 3):
        for t_ in "RL":
            E[f"wheel{i}_{t_}"] = E[f"{'boot_b' if i < 3 else 'heel'}_{t_}"] if i == 3 else E[f"wheel{i}_{t_}"]
    paired = dict(E)
    folding = {}
    for a, b in PAIRS:
        for t_ in "RL":
            sa, sb = f"{a}_{t_}", f"{b}_{t_}"
            paired[sb] = E[sa] @ np.linalg.inv(M[sa]) @ M[sb]
            folding[sb] = (sa, a in ("up_side", "lo_side"))
    final = {k: STAGE @ M[k] for k in P}

    def step2(k, t):                        # pairs closing
        if k not in folding:
            return E[k]
        sa, hinged = folding[k]
        if hinged:                          # a real hinge: the roof half turns about it while the offsets even out
            off = np.eye(4)
            off[:3, 3] = E[k][:3, 3] + (E[sa][:3, 3] - E[k][:3, 3]) * t
            fold = snapkit.fold_matrix(t) if k.endswith("_R") else snapkit.MIRROR @ snapkit.fold_matrix(t) @ snapkit.MIRROR
            return off @ fold
        return between(E[k], paired[k], t, cen[k])

    ease = lambda i: float(0.5 - 0.5 * np.cos(np.pi * i / (N - 1)))  # noqa: E731
    frames = []

    def add(step, mats, robot=False):
        frames.append({"label": LABELS[step], "step": step, "hide": [] if robot else ["robot"],
                       "mats": {k: np.asarray(v).tolist() for k, v in mats.items()}})

    add(0, {k: np.eye(4) for k in P})
    for i in range(N):
        add(1, {k: between(np.eye(4), E[k], ease(i), cen[k]) for k in P})
    for i in range(N):
        add(2, {k: step2(k, ease(i)) for k in P})
    for i in range(N):
        add(3, {k: between(paired[k], final[k], ease(i), cen[k]) for k in P})
    for i in range(4):
        add(4, final, robot=True)

    meta, panels = cache.load(jc), body.load(bd)
    w = rig.world(rig.ROBOT)
    robot = [(m["name"], m["color"], rig.place(m["part"], STAGE @ rig.matrix_of(w, m)), "robot") for m in meta]
    for k, (items, m) in wear.plates(panels, wear.CFG).items():
        robot += [(n + "_" + k, c, rig.place(p, STAGE @ m), "robot") for n, c, p in items]
    scene.write(out, snapkit.trailer_items(P) + robot)
    (Path(out) / "frames.json").write_text(json.dumps({"per_step": N, "frames": frames}), encoding="utf-8")
    print(len(frames), "frames")


if __name__ == "__main__":
    main(*sys.argv[1:4])
