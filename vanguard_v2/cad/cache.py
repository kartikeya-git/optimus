"""Build the robot once (straight-limb pose, print mm) and cache every piece as BREP so the rig tools start fast.
Usage: python cache.py <cache_dir>"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import export_brep, import_brep  # noqa: E402


def make(dst):
    import model
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    items = model.export_scale(model.neutral(model.build()))
    meta = []
    for name, colour, part in items:
        export_brep(part, str(dst / f"{name}.brep"))
        side = -1 if name.endswith("_L") else (1 if name.endswith("_R") else 0)
        meta.append({"name": name, "color": colour, "body": model.BODY[name], "side": side, "region": model.REGION[name]})
    (dst / "parts.json").write_text(json.dumps(meta), encoding="utf-8")
    print(f"cached {len(meta)} robot pieces")


def load(src):
    src = Path(src)
    meta = json.loads((src / "parts.json").read_text(encoding="utf-8"))
    for m in meta:
        m["part"] = import_brep(str(src / f"{m['name']}.brep"))
    return meta


if __name__ == "__main__":
    make(sys.argv[1])
