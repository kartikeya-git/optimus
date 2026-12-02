"""Rough standing balance from an exported scene folder: volume-weighted centre of mass of all pieces (solid-fill
approximation, overlaps counted twice) against the front-to-back extent of the foot soles.
Usage: python balance.py <scene_dir> [...]"""
import json
import sys
from pathlib import Path

import numpy as np


def mesh_moment(path):
    """(volume, first moment) of a closed STL mesh, binary or ASCII."""
    data = Path(path).read_bytes()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = np.array([[float(c) for c in line.split()[1:4]] for line in data.decode().splitlines()
                      if line.strip().startswith("vertex")]).reshape(-1, 3, 3)
    else:
        n = int.from_bytes(data[80:84], "little")
        rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
        v = rec["v"].astype(float)
    a, b, c = v[:, 0], v[:, 1], v[:, 2]
    tet = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0
    return tet.sum(), ((a + b + c) / 4.0 * tet[:, None]).sum(axis=0), v


for folder in sys.argv[1:]:
    parts = json.loads((Path(folder) / "scene.json").read_text())["parts"]
    vol, moment, soles = 0.0, np.zeros(3), []
    for p in parts:
        tv, tm, tris = mesh_moment(p["stl"])
        vol += tv
        moment += tm
        if "foot_sole" in p["name"]:
            low = tris.reshape(-1, 3)
            soles.append(low[low[:, 2] < 1.5])
    com = moment / vol
    pts = np.concatenate(soles)
    front, back = pts[:, 1].min(), pts[:, 1].max()
    print(f"{Path(folder).name:16s} centre of mass: {com[1]:+6.1f} mm front(-)/back(+), height {com[2]:5.1f} mm;  "
          f"soles reach {front:+.1f} to {back:+.1f};  margin to the heel edge {back - com[1]:.1f} mm")
