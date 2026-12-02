"""Scene + per-frame matrices of the trailer turning into the two wings and the backpack.  python foldframes.py <out>"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig  # noqa: E402
import scene  # noqa: E402
import wing  # noqa: E402
import wingsim  # noqa: E402

N = 9                                        # frames per step
OUT_FAR = 150.0
LABELS = ["Trailer, ready to change", "1  Latch pins pull into the middle block", "2  Each side lifts off as one piece"]
LABELS += [f"{i + 3}  {t}" for i, (_, t) in enumerate(wingsim.STAGES[1:])]
LABELS += ["8  Middle block: pipe in, kingpin flat, cannons up"]


def pod_mats(state):
    m = wing.pod_links(state)
    out = {f"{k}_R": v for k, v in m.items()}
    out.update({f"{k}_L": wing.mirrored(v) for k, v in m.items()})
    return out


def frame(pins=0.0, state=None, stow=0.0, step=0):
    mats = pod_mats(state or {})
    mats["pin_R"] = rig.T(-wing.PIN_PULL * pins, 0, 0)
    mats["pin_L"] = rig.T(wing.PIN_PULL * pins, 0, 0)
    a, b, c = min(stow * 3, 1), min(max(stow * 3 - 1, 0), 1), min(max(stow * 3 - 2, 0), 1)
    mats["pipe"] = rig.T(0, 38.0 * a, 0)
    mats["king"] = rig.R((1, 0, 0), 90.0 * b, (0, *wing.KING_HINGE))
    for t in "RL":
        mats[f"cannon_{t}"] = rig.R((1, 0, 0), wing.CANNON_TILT * c, (0, *wing.CANNON_PIN))
    return {"label": LABELS[step], "step": step, "mats": {k: np.asarray(v).tolist() for k, v in mats.items()}}


def main(out):
    ease = lambda i: float(0.5 - 0.5 * np.cos(np.pi * i / (N - 1)))  # noqa: E731
    frames = [frame()]
    frames += [frame(pins=ease(i), step=1) for i in range(N)]
    frames += [frame(1.0, {"slide": ease(i), "out": OUT_FAR * ease(i)}, step=2) for i in range(N)]
    done = {"slide": 1.0, "out": OUT_FAR}
    for k, (key, _) in enumerate(wingsim.STAGES[1:]):
        frames += [frame(1.0, {**done, key: ease(i)}, step=3 + k) for i in range(N)]
        done[key] = 1.0
    frames += [frame(1.0, done, stow=ease(i), step=len(LABELS) - 1) for i in range(N)]
    scene.write(out, wing.trailer_items())
    (Path(out) / "frames.json").write_text(json.dumps({"per_step": N, "frames": frames}), encoding="utf-8")
    print(len(frames), "frames")


if __name__ == "__main__":
    main(sys.argv[1])
