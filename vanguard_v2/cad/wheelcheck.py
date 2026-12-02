"""Standing robot after the wheel swap: how much do the bigger wheels share with their neighbours (1 mm voxels)?"""
import contextlib, io, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model, voxel  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    items = model.export_scale(model.build())
groups = {}
for n, c, p in items:
    if not n.endswith("_L"):
        groups.setdefault(model.BODY[n], []).append((n, voxel.fill(p)))
u = {k: voxel.union([v for _, v in rows]) for k, rows in groups.items()}
for wheel in ("wheel_front", "wheel_rear", "shoulder_wheel"):
    hits = []
    for other, keys in u.items():
        if other != wheel:
            shared = u[wheel][voxel.member(u[wheel], keys)]
            if len(shared) > 100:
                worst = sorted(((int(voxel.member(shared, v).sum()), n) for n, v in groups[other]), reverse=True)[:3]
                hits.append(f"{other} {len(shared) / 1000:.2f} cm^3 [" + ", ".join(f"{n} {c / 1000:.1f}" for c, n in worst if c > 50) + "]")
    print(f"{wheel:15s}", "; ".join(hits) or "clear of every other body")
