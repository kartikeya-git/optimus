"""
Sculpting kit for Vanguard V2.

Design frame: +X viewer's right, -Y front, +Z up, mm at the 240 mm design scale (scaled by K at export).
The robot is symmetric: masses with pair=True are authored on the +X side only and mirrored at export.

  armour()   traced front outline, chamfered front/back
  profile()  cuts a side-view silhouette into a mass (so the side is sculpted, not an extrusion wall)
  plate()    raised plate that follows the parent's angled surface (front / back / outer side)
  groove()   engraved panel line / slot that follows the parent's surface
"""
import math

from build123d import (BuildLine, BuildPart, BuildSketch, Compound, Cylinder, Location, Locations, Mode, Plane, Polyline,
                       Vector, extrude, loft, make_face)

HEIGHT_DESIGN, GROUND_PY, TOP_PY = 240.0, 807.0, 118.0
S = HEIGHT_DESIGN / (GROUND_PY - TOP_PY)          # design mm per reference pixel
K = 300.0 / HEIGHT_DESIGN                          # export scale -> 300 mm robot
CX = {"head": 315, "chest": 305, "pelvis": 308, "arm": 316, "leg": 320, "mid": 0}

M = {}          # name -> [colour, part, pair]
WARP = None     # (front(x, z) -> (x, z), side_z(z) -> z) applied to traced geometry while it is set
THICK = {}      # plate name -> its thickness (limits the thickness of plates stacked on it)


def Z(py):
    return (GROUND_PY - py) * S


def X(x_px, band):
    return (x_px - CX[band]) * S


def px(poly, band):
    return [(X(x, band), Z(y)) for x, y in poly]


def sym(half_uy):
    """Centre-line outline from its half: (u_px, py), u >= 0, listed top to bottom."""
    right = [(u * S, Z(y)) for u, y in half_uy]
    left = [(-x, z) for x, z in reversed(right) if x > 1e-6]
    return right + left


def side_px(poly):
    """Side-view outline given as (y_mm, ref_py)."""
    return [(y, Z(py)) for y, py in poly]


def octagon(c0, c1, r0, r1=None, n=8):
    r1 = r0 if r1 is None else r1
    return [(c0 + r0 * math.cos(math.tau * (i + 0.5) / n), c1 + r1 * math.sin(math.tau * (i + 0.5) / n)) for i in range(n)]


# ------------------------------------------------------------------------------------------------ primitives
def _warped(plane, pts):
    if WARP is None:
        return pts
    normal = plane.z_dir
    if abs(normal.Y) > 0.9:                       # front outlines (x, z)
        return [WARP[0](x, z) for x, z in pts]
    if abs(normal.X) > 0.9:                       # side outlines (y, z)
        return [(y, WARP[1](z)) for y, z in pts]
    return pts


def _point(p):
    if WARP is None:
        return p
    x, z = WARP[0](p[0], p[2])
    return (x, p[1], z)


def _sketch(plane, pts):
    pts = _warped(plane, pts)
    with BuildSketch(plane) as sk:
        with BuildLine():
            Polyline(*pts, close=True)
        make_face()
    return sk.sketch


def loft_y(stations):
    with BuildPart() as bp:
        loft([_sketch(Plane.XZ.offset(-y), p) for y, p in stations], ruled=True)
    return bp.part


def prism_y(xz, y0, y1):
    return loft_y([(y0, xz), (y1, xz)])


def prism_x(yz, x0, x1):
    with BuildPart() as bp:
        extrude(_sketch(Plane.YZ.offset(x0), yz), amount=x1 - x0)
    return bp.part


def prism_z(xy, z0, z1):
    with BuildPart() as bp:
        extrude(_sketch(Plane.XY.offset(z0), xy), amount=z1 - z0)
    return bp.part


def carve(front=None, side=None, plan=None, reach=(-40.0, 30.0, 40.0, 0.0, 330.0)):
    """Solid that matches up to three traced views at once: front (x,z), side (y,z), top plan (x,y), all in mm."""
    y0, y1, hw, z0, z1 = reach
    views = []
    if front:
        views.append(prism_y(front, y0, y1))
    if side:
        views.append(prism_x(side, -hw, hw))
    if plan:
        views.append(prism_z(plan, z0, z1))
    out = views[0]
    for v in views[1:]:
        out = out & v
    return out


def inset(pts, c):
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    mx, mz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    kx = max(0.35, 1 - 2 * c / max(max(xs) - min(xs), 1e-3))
    kz = max(0.35, 1 - 2 * c / max(max(zs) - min(zs), 1e-3))
    return [(mx + (x - mx) * kx, mz + (z - mz) * kz) for x, z in pts]


def armour(pts, y0, y1, cf=3.0, cb=2.0):
    cf, cb = min(cf, (y1 - y0) * 0.4), min(cb, (y1 - y0) * 0.4)
    return loft_y([(y0, inset(pts, cf)), (y0 + cf, pts), (y1 - cb, pts), (y1, inset(pts, cb))])


def rod(a, b, r):
    a, b = Vector(*_point(a)), Vector(*_point(b))
    with BuildPart() as bp:
        with Locations(Plane(origin=(a + b) * 0.5, z_dir=(b - a).normalized())):
            Cylinder(r, (b - a).length)
    return bp.part


def disc(c, axis, r, h, ring=True):
    """Mechanical joint disc: stepped rim, recessed ring, raised hub. `axis` is the outward direction."""
    c, n = Vector(*_point(c)), Vector(*axis).normalized()
    with BuildPart() as bp:
        with Locations(Plane(origin=c, z_dir=n)):
            Cylinder(r, h)
        if ring:
            with Locations(Plane(origin=c + n * (h / 2), z_dir=n)):
                Cylinder(r * 0.74, 1.8, mode=Mode.SUBTRACT)
            with Locations(Plane(origin=c + n * (h / 2 - 0.2), z_dir=n)):
                Cylinder(r * 0.50, 1.8)
            with Locations(Plane(origin=c + n * (h / 2 + 1.0), z_dir=n)):
                Cylinder(r * 0.24, 1.0)
    return bp.part


# ------------------------------------------------------------------------------------------------ registry + sculpting
def keep(shape, min_vol=0.25):
    """Drop boolean slivers; return one shape."""
    if shape is None:
        return None
    sols = [s for s in shape.solids() if s.volume > min_vol]
    if not sols:
        return None
    return sols[0] if len(sols) == 1 else Compound(children=sols)


def add(name, col, part, pair=True, min_vol=0.25):
    assert name not in M, f"duplicate mass {name}"
    part = keep(part, min_vol)
    if part is None:
        print(f"  [warn] empty mass skipped: {name}")
        return
    M[name] = [col, part, pair]


def pair(name, col, band, poly, y0, y1, cf=3.0, cb=2.0):
    add(name, col, armour(px(poly, band), y0, y1, cf, cb), True)


def single(name, col, half, y0, y1, cf=3.0, cb=2.0):
    add(name, col, armour(sym(half), y0, y1, cf, cb), False)


def profile(name, shape):
    """Cut a side silhouette into a mass. `shape` = [(v, w)], v: 0 front -> 1 back, w: 0 bottom -> 1 top."""
    col, part, is_pair = M[name]
    bb = part.bounding_box()
    dy, dz = bb.max.Y - bb.min.Y, bb.max.Z - bb.min.Z
    yz = [(bb.min.Y + v * dy, bb.min.Z + w * dz) for v, w in shape]
    global WARP
    held, WARP = WARP, None                       # these coordinates come from the finished part: do not warp them again
    cut = keep(part & prism_x(yz, bb.min.X - 1, bb.max.X + 1))
    WARP = held
    assert cut is not None, name
    M[name][1] = cut


_DIR = {"front": (0, -1, 0), "back": (0, 1, 0), "outer": (1, 0, 0), "inner": (-1, 0, 0), "top": (0, 0, 1)}


def _cutter(bb, outline, face, reach):
    my = (bb.min.Y + bb.max.Y) / 2
    mx = (bb.min.X + bb.max.X) / 2
    mz = (bb.min.Z + bb.max.Z) / 2
    if face == "front":
        return prism_y(outline, bb.min.Y - reach, my)
    if face == "back":
        return prism_y(outline, my, bb.max.Y + reach)
    if face == "outer":
        return prism_x(outline, mx, bb.max.X + reach)
    if face == "inner":
        return prism_x(outline, bb.min.X - reach, mx)
    with BuildPart() as bp:                                   # top: outline in (x, y)
        extrude(_sketch(Plane.XY.offset(mz), outline), amount=bb.max.Z + reach - mz)
    return bp.part


def plate(name, parent, col, outline, t, face="front", pair_=None):
    """Raised plate of thickness t that follows the parent's surface inside `outline`.
    outline: (x,z) for front/back, (y,z) for outer, (x,y) for top. All in design mm."""
    pcol, p, is_pair = M[parent]
    # a shifted copy minus the parent leaves a GAP if t exceeds a thin parent's own thickness - so clamp to it
    if parent in THICK:
        t = min(t, THICK[parent] - 0.04)
    d = Vector(*_DIR[face]) * t
    shell = p.moved(Location(d)) - p
    res = keep(shell & _cutter(p.bounding_box(), outline, face, t + 1))
    if res is None:
        print(f"  [warn] plate {name} on {parent} produced nothing")
        return
    add(name, col, res, is_pair if pair_ is None else pair_)
    THICK[name] = t


def groove(parent, outlines, depth=0.8, face="front"):
    """Engrave one or more outlines into the parent's surface."""
    col, p, is_pair = M[parent]
    d = Vector(*_DIR[face]) * -depth
    shell = p - p.moved(Location(d))
    bb = p.bounding_box()
    for outline in outlines:
        cut = shell & _cutter(bb, outline, face, 2.0)
        if cut is not None and cut.solids():
            nxt = keep(p - cut)
            if nxt is not None:
                p = nxt
    M[parent][1] = p


def inlay(name, parent, col, socket, inner, depth=1.0, setback=0.3, face="front", pair_=None):
    """Cut a socket into the parent and seat a separate (differently coloured) insert in it, following the surface.
    The insert fills `inner`, sits `setback` below the surface and rests on the socket floor."""
    pcol, p, is_pair = M[parent]
    into = Vector(*_DIR[face]) * -1
    bb = p.bounding_box()
    removed = keep((p - p.moved(Location(into * depth))) & _cutter(bb, socket, face, 2.0), 0.05)
    if removed is None:
        print(f"  [warn] inlay {name} on {parent} produced nothing")
        return
    M[parent][1] = keep(p - removed)
    body = removed & _cutter(bb, inner, face, 2.0)
    res = keep(body & body.moved(Location(into * setback)), 0.05) if body.solids() else None
    if res is None:
        print(f"  [warn] inlay {name} on {parent} has no insert")
        return
    add(name, col, res, is_pair if pair_ is None else pair_, min_vol=0.05)
    THICK[name] = depth - setback


def line(a, b, w=0.55):
    """Thin quadrilateral from point a to b (2D), width w — for panel-line outlines."""
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / L * w / 2, (bx - ax) / L * w / 2
    return [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]


def mirror_x(outline):
    return [(-x, z) for x, z in reversed(outline)]


def rect(c0, c1, w, h, ang=0.0):
    a = math.radians(ang)
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return [(c0 + x * math.cos(a) - y * math.sin(a), c1 + x * math.sin(a) + y * math.cos(a)) for x, y in pts]
