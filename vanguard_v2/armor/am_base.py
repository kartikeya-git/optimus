"""
Shared tools of the armour-module trailer (reference_v22).

Everything is modelled in the STANDING ROBOT frame (+X right, -Y front, +Z up, robot soles at Z 0), in the place the
part takes in the combined form.  am_pack.py then gives each module the one rigid move that puts it in the trailer.
Only right-hand modules are modelled; the left ones are mirrors.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT / "cad", ROOT / "cad2", Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
from build123d import Box, Compound, Location  # noqa: E402

import cache  # noqa: E402
import greeble  # noqa: E402
import kit  # noqa: E402
import rig  # noqa: E402
from truckform import box, cyl  # noqa: E402

REACH = (-160.0, 160.0, 230.0, -80.0, 420.0)


LIFT = 100.0                                    # the robot stands this much higher inside the exoskeleton


class Joint:
    """One real axis.  Defined in the ARMOURED frame: t = 0 is the armoured form, t = 1 the trailer.
    hinge: turns `amount` degrees about the line (point, axis).  slide: moves `amount` mm along axis."""

    def __init__(self, name, kind, axis, point, amount, parent=None):
        self.name, self.kind, self.amount, self.parent = name, kind, float(amount), parent
        a = np.array(axis, float)
        self.axis, self.point = a / np.linalg.norm(a), np.array(point, float)

    def mat(self, t):
        if self.kind == "slide":
            return rig.T(*(self.axis * self.amount * t))
        return rig.R(tuple(self.axis), self.amount * t, tuple(self.point))


def cyl_between(a, b, r):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = np.linalg.norm(d)
    return cyl(tuple((a + b) / 2), tuple(d / n), r, n, min(0.25, r / 5))


def knuckles(m, base, moving, a, b, count=5, r=2.4, bore=1.0, colour="G", tag="hinge"):
    """A piano hinge from a to b: knuckles alternate between the two groups round a 1.75 mm filament pin."""
    a, b = np.array(a, float), np.array(b, float)
    step = (b - a) / count
    unit = step / np.linalg.norm(step)
    lanes = [(a + step * i, a + step * (i + 1)) for i in range(count)]
    for i, (p, q) in enumerate(lanes):
        mine, other = (base, moving) if i % 2 == 0 else (moving, base)
        room = cyl_between(p - unit * 0.15, q + unit * 0.15, r + 0.25)
        m.cut(room, [other])
    m.cut(cyl_between(a - unit, b + unit, bore), [base, moving])
    for i, (p, q) in enumerate(lanes):
        mine = base if i % 2 == 0 else moving
        k = cyl_between(p + unit * 0.15, q - unit * 0.15, r) - cyl_between(p - unit, q + unit, bore)
        m.add(mine, f"{tag}_knuckle{i}", colour, k)
    m.add(base, f"{tag}_pin", "K", cyl_between(a + unit * 0.3, b - unit * 0.3, 0.9))


def sweep_relief(m, host_groups, tool_items, joint, steps=16):
    """Cut out of the host groups everything the tools pass through while `joint` turns."""
    for t in np.linspace(0.0, 1.0, steps + 1):
        loc = rig.location(joint.mat(float(t)))
        for _, _, p in tool_items:
            m.cut(p.moved(loc), host_groups)


def relieve_moving(m, moving, statics, joint, steps=14):
    """Slot the MOVING group so that fixed pieces (hinge leaves) never meet it anywhere on its way."""
    for t in np.linspace(0.0, 1.0, steps + 1):
        loc = rig.location(np.linalg.inv(joint.mat(float(t))))
        for q in statics:
            m.cut(q.moved(loc), [moving])


def solid(shape, min_vol=3.0):
    """The pieces of a boolean result worth keeping, or None."""
    if shape is None:
        return None
    s = [q for q in shape.solids() if q.volume > min_vol]
    if not s:
        return None
    return s[0] if len(s) == 1 else Compound(children=s)


def largest(shape):
    if shape is None or not shape.solids():
        return None
    return max(shape.solids(), key=lambda q: q.volume)


def ybox(x0, x1, y0, y1, z0, z1, c=0.0):
    return box(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), c)


def mass(front=None, side=None, plan=None):
    """A faceted block that matches the front (x,z), side (y,z) and top (x,y) outlines together."""
    return kit.carve(front, side, plan, reach=REACH)


def chamfered_rect(x0, x1, y0, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


# ------------------------------------------------------------------------------------------------ the robot to clear
def robot_parts(jointed_cache, skip=("blaster",)):
    """[(name, body, side, solid)] of the standing robot.  The hand blasters come off in the armoured form."""
    meta = cache.load(jointed_cache)
    w = rig.world(rig.ROBOT)
    out = []
    for m in meta:
        if m["name"].startswith(skip):
            continue
        k = rig.key_of(m)
        out.append((m["name"], m["body"], m["side"], rig.place(m["part"], w[k] if k in w else w[(k[0], 0)])))
    return out


def envelope(parts, axis=2, step=8.0, gap=1.2, grow=1.2, window=None, mode="box"):
    """Clearance boxes around `parts`, slice by slice along `axis`: what a shell must leave empty.
    window: a box solid; only what lies inside it counts."""
    solids = []
    for p in parts:
        q = p if window is None else solid(p & window, 0.5)
        if q is not None:
            solids.append((q, q.bounding_box()))
    if not solids:
        return []
    lo = min((b.min.X, b.min.Y, b.min.Z)[axis] for _, b in solids)
    hi = max((b.max.X, b.max.Y, b.max.Z)[axis] for _, b in solids)
    out = []
    a = lo
    while a < hi - 1e-3:
        dims = [600.0, 600.0, 600.0]
        dims[axis] = step
        centre = [0.0, 0.0, 0.0]
        centre[axis] = a + step / 2
        knife = Box(*dims).moved(Location(tuple(centre)))
        mins, maxs = np.full(3, 1e9), np.full(3, -1e9)
        for q, b in solids:
            if (b.max.X, b.max.Y, b.max.Z)[axis] <= a or (b.min.X, b.min.Y, b.min.Z)[axis] >= a + step:
                continue
            cut = q & knife
            if cut is None or not cut.solids():
                continue
            for s in cut.solids():
                bb = s.bounding_box()
                mins = np.minimum(mins, (bb.min.X, bb.min.Y, bb.min.Z))
                maxs = np.maximum(maxs, (bb.max.X, bb.max.Y, bb.max.Z))
        if maxs[0] > -1e8:
            mins, maxs = mins - grow, maxs + grow
            mins[axis], maxs[axis] = a - gap, a + step + gap
            out.append(ybox(mins[0], maxs[0], mins[1], maxs[1], mins[2], maxs[2]))
        a += step
    return out


def hollow(shape, cutters):
    for c in cutters:
        if shape is None:
            break
        shape = shape - c
    return shape


# ------------------------------------------------------------------------------------------------ a module under work
class Module:
    """Named parts in groups.  A group is what moves as one piece when the module is packed into the trailer."""

    def __init__(self, name):
        self.name = name
        self.groups = {}

    def add(self, group, name, colour, shape, min_vol=3.0):
        q = solid(shape, min_vol)
        if q is None:
            print(f"   ! {self.name}.{group}.{name} came out empty")
            return None
        self.groups.setdefault(group, []).append((name, colour, q))
        return q

    def shell(self, group, name, colour, shape, rivets=True):
        """Add an armour plate with an inset panel line and rivets on its biggest faces."""
        q = solid(shape)
        if q is None:
            print(f"   ! {self.name}.{group}.{name} came out empty")
            return None
        extra = []
        if rivets and len(q.solids()) == 1:
            q, extra = greeble.detail(q, min_area=420.0, max_faces=5, inset=2.2)
        self.add(group, name, colour, q)
        body = self.groups[group][-1][2]
        for i, r in enumerate(extra):
            if r.distance_to(body) < 0.05:
                self.add(group, f"{name}_rivet{i}", "G", r, 0.05)
        return body

    def cut(self, tool, groups=None):
        for g in list(self.groups):
            if groups and g not in groups:
                continue
            out = []
            for n, c, p in self.groups[g]:
                q = solid(p - tool, 0.4)
                if q is not None:
                    out.append((n, c, q))
            self.groups[g] = out


def plate_on(base_big, base, region):
    """A raised plate: the layer between a grown and the plain block, inside `region`."""
    return (base_big - base) & region


def grill(m, group, name, plate, axis, slots, deep, face_min, tool_of, colour_bed="K", bar_colour="G"):
    """Cut slats into a plate and lay a lamp bar in each.  tool_of(a, b) returns the cutting box for one slot a..b."""
    bars = []
    for i, (a, b) in enumerate(slots):
        tool = tool_of(a, b)
        bar = solid(plate & tool, 0.4)
        plate = plate - tool
        if bar is not None:
            bars.append(bar)
    m.add(group, name, "W", plate)
    return plate, bars
