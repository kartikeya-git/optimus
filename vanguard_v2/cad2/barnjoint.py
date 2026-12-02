"""
Does everything stay joined?  At the closed trailer and after every movement (and half way through each):
  1. every link touches the link it is jointed to (its parent), within TOUCH mm (the rear section only until the
     step that unclips it);
  2. inside each link, every part hangs together with the rest (no loose decoration).
An overlap test cannot see either of these.   python barnjoint.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import barn  # noqa: E402
import barnsim  # noqa: E402
import snaphold  # noqa: E402
import wingsim  # noqa: E402

TOUCH = 0.6


def loose_parts(clouds):
    """{link: [(gap, part, nearest)]} for parts that do not hang together with their link."""
    out = {}
    for link, cloud in clouds.items():
        by = {}
        for item in cloud.items:
            by.setdefault(item[0], []).append(item)
        parts = {}
        for name, items in by.items():
            c = wingsim.Cloud([])
            c.items = items
            parts[name] = c
        biggest = max(parts, key=lambda n: sum(i[1].volume for i in parts[n].items))
        seed = {biggest: parts.pop(biggest)}
        links, left = [], dict(parts)
        reach = {k: (snaphold.gap(c, seed[biggest], 40.0), biggest) for k, c in left.items()}
        while left:
            k = min(left, key=lambda n: reach[n][0])
            d, onto = reach[k]
            links.append((d, k, onto))
            done = left.pop(k)
            for n, c in left.items():
                if reach[n][0] > TOUCH:
                    g = snaphold.gap(c, done, reach[n][0])
                    if g < reach[n][0]:
                        reach[n] = (g, k)
        bad = [x for x in links if x[0] > TOUCH]
        if bad:
            out[link] = bad
    return out


def main(parts=None, lower=barn.LOWER_ANGLE, verbose=True):
    parts = parts or barn.all_parts()
    clouds = barnsim.clouds_of(parts)
    names = [k for k in clouds if not k.endswith("_L")]
    loose = loose_parts({k: clouds[k] for k in names})
    print(f"loose parts inside a link: {sum(len(v) for v in loose.values())}")
    for link, bad in sorted(loose.items()):
        for d, k, onto in sorted(bad, reverse=True):
            print(f"    {link:10s} {k:26s} -> {onto:26s} gap {d:5.1f} mm")
    poses = [("closed", {})]
    for i, (key, _) in enumerate(barn.ORDER):
        poses += [(f"{key} half way", barnsim.state(i, 0.5)), (f"{key} done", barnsim.state(i, 1.0))]
    worst = {}
    for label, s in poses:
        mats = barn.all_poses(s, lower)
        for k in names:
            p = barn.parent_of(k)
            if p is None:
                continue
            if k.startswith("tail_") and s.get("unclip", 0.0) > 0.0:
                continue                         # the rear section is meant to come off at this point, and stays off
            mine = clouds[k].moved(mats[k])
            g = snaphold.gap(mine, clouds[p].moved(mats[p]), 40.0)
            if k.startswith("carriage"):        # it starts in the rear half's groove and runs into the front half's
                other = p.replace("upA", "upB")
                g = min(g, snaphold.gap(mine, clouds[other].moved(mats[other]), 40.0))
            if g > worst.get((k, p), (0.0, ""))[0]:
                worst[(k, p)] = (g, label)
    bad = {k: v for k, v in worst.items() if v[0] > TOUCH}
    print(f"joints checked: {len(names) - 1} per side-and-middle at {len(poses)} positions; joints that come apart: {len(bad)}")
    for (k, p), (g, label) in sorted(bad.items(), key=lambda kv: -kv[1][0]):
        print(f"    {k:10s} leaves {p:10s} by {g:5.1f} mm ({label})")
    return loose, bad


if __name__ == "__main__":
    main()
