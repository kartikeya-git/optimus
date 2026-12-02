"""Cut armour pieces back wherever they would run into the robot, in every pose of the transformation."""
import numpy as np
from build123d import Compound

import rig
import units
import voxel

RES = 1.5


def _keys(part):
    return np.sort(voxel.fill(part, RES))


def trim(unit, core, poses, bodies, others=(), min_cm3=0.06, verbose=False):
    """Subtract every core piece of `bodies` (and every piece of the `others` units) from the unit's pieces, as it sits
    relative to the unit in each pose.  Passing the poses of the whole transformation cuts the swept clearance.
    Cutters that move together (one robot body, or one armour unit) are tested as one cloud of voxel points."""
    movers = {}                                           # key -> [(solid, voxel centres)]
    for m in core:
        if m["body"] in bodies:
            movers.setdefault(("core", rig.key_of(m)), []).append((m, m["part"]))
    for o in others:
        movers[("unit", o.name)] = [(o, p) for _, _, p in o.pieces]
    clouds = {}
    for key, solids in movers.items():
        pts = [voxel.centres_of(voxel.fill(s, RES), RES) for _, s in solids]
        owner = np.concatenate([np.full(len(p), i) for i, p in enumerate(pts)])
        clouds[key] = (solids, np.concatenate(pts), owner)
    pieces = [[n, c, p, _keys(p), None] for n, c, p in unit.pieces]
    seen, done, cuts = set(), set(), 0
    for pose in poses:
        pose = {**pose, "lie": 0}
        w = rig.world(pose)
        inv = np.linalg.inv(units.matrix(unit, w, pose))
        for key, (solids, pts, owner) in clouds.items():
            if not len(pts):
                continue
            ref = solids[0][0]
            rel = inv @ (rig.matrix_of(w, ref) if key[0] == "core" else units.matrix(ref, w, pose))
            tag = (key, tuple(np.round(rel, 2).ravel()))
            if tag in seen:                                # same relative position as already tested
                continue
            seen.add(tag)
            moved = rig.apply(rel, pts)
            lo, hi = moved.min(0), moved.max(0)
            keys = None
            for k, rec in enumerate(pieces):
                if rec[2] is None:
                    continue
                if rec[4] is None:
                    bb = rec[2].bounding_box()
                    rec[4] = (np.array((bb.min.X, bb.min.Y, bb.min.Z)), np.array((bb.max.X, bb.max.Y, bb.max.Z)))
                if np.any(hi < rec[4][0]) or np.any(lo > rec[4][1]):
                    continue
                if keys is None:
                    keys = voxel.keys_of(moved, RES)
                hit = voxel.member(keys, rec[3])
                if hit.sum() * RES ** 3 / 1000 < min_cm3:
                    continue
                share = np.bincount(owner[hit], minlength=len(solids)) * RES ** 3 / 1000
                for i in np.flatnonzero(share >= min_cm3 / 2):
                    if (k, key, i, tag[1]) in done or rec[2] is None:
                        continue
                    done.add((k, key, i, tag[1]))
                    try:
                        cut = rec[2] - rig.place(solids[i][1], rel)
                        left = [s for s in cut.solids() if s.volume > 6.0] if cut is not None else []
                    except Exception:                      # noqa: BLE001 - keep the piece if the boolean fails
                        continue
                    cuts += 1
                    rec[2] = None if not left else (left[0] if len(left) == 1 else Compound(children=left))
                    rec[3] = _keys(rec[2]) if rec[2] is not None else np.empty(0, np.int64)
                    rec[4] = None
    unit.pieces = [(n, c, p) for n, c, p, _, _ in pieces if p is not None]
    if verbose:
        print(f"  trimmed {unit.name:10s} {cuts} cuts, {len(unit.pieces)} pieces kept", flush=True)
