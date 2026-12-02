"""Shared tools of the block trailer: frames, the one standard pin and its socket, wheels, cannons, robot carving."""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "armor"))

import am_base as ab  # noqa: E402
import am_leg  # noqa: E402
from build123d import Box, Compound, Location  # noqa: E402

import br_spec as S  # noqa: E402
from am_base import LIFT, cyl, cyl_between, kit, rig, solid, ybox  # noqa: E402

# ------------------------------------------------------------------------------------------------ frames
ANKLE_Z = 34.0                                              # exo ankle height above the road
_lz = am_leg.HIP[2] - (am_leg.HIP[2] - ANKLE_Z) / np.cos(np.radians(am_leg.LEAN))
ANKLE_LEG = np.array((22.34, 0.0, _lz))                     # the same point in the leg frame
ANKLE_COMB = am_leg.to_comb(ANKLE_LEG)
FOOT_DX = float(ANKLE_COMB[0] - ANKLE_LEG[0])

FRAMES = {"body": np.eye(4), "leg": np.linalg.inv(am_leg.UNLEAN), "foot": rig.T(FOOT_DX, 0.0, 0.0)}
MX = np.diag((-1.0, 1.0, 1.0, 1.0))


def moved(shape, m):
    return shape.moved(rig.location(m))


def mirrored(shape):
    from build123d import Plane
    return shape.mirror(Plane.YZ)


def corners(b):
    x0, x1, y0, y1, z0, z1 = b
    return np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)


def placement(bounds, axes, low):
    """4x4 taking a block's own robot-frame coordinates into the trailer box."""
    r = np.array(axes, float).T
    assert abs(np.linalg.det(r) - 1) < 1e-6, axes
    m = np.eye(4)
    m[:3, :3] = r
    m[:3, 3] = np.array(low, float) - (corners(bounds) @ r.T).min(0)
    return m


def box_bounds(name):
    """The block's nominal trailer box: (low, high) corners."""
    frame, b, axes, low, *_ = S.BLOCKS[name]
    m = placement(b, axes, low)
    pts = corners(b) @ m[:3, :3].T + m[:3, 3]
    return pts.min(0), pts.max(0)


# ------------------------------------------------------------------------------------------------ the standard pin
PIN_R, PIN_HALF, COLLAR_R, RIDGE_R = 2.45, 6.7, 3.2, 2.74
HOLE_R, HOLE_D, CBORE_R, CBORE_D, GROOVE_R = 2.62, 7.0, 3.35, 0.75, 2.88


def tube(p, n, a, b, r):
    """Cylinder of radius r from p + n*a to p + n*b."""
    p, n = np.array(p, float), np.array(n, float)
    return cyl_between(p + n * a, p + n * b, r)


def socket_tool(p, n):
    """Cut this out of a block whose mating face is at p and whose material lies toward n (unit vector)."""
    return (tube(p, n, -0.6, HOLE_D, HOLE_R) + tube(p, n, -0.6, CBORE_D, CBORE_R)
            + tube(p, n, 4.5, 6.1, GROOVE_R))


def _build_pin():
    """One pin, along z, centred: two split snap ends and a middle collar.  Every block joint uses this part."""
    z = (0.0, 0.0, 1.0)
    o = (0.0, 0.0, 0.0)
    p = tube(o, z, -PIN_HALF, PIN_HALF, PIN_R) + tube(o, z, -0.65, 0.65, COLLAR_R)
    for s in (-1, 1):
        a, b = sorted((s * 4.8, s * 5.7))
        p = p + tube(o, z, a, b, RIDGE_R)
    for s in (-1, 1):
        a, b = sorted((s * (PIN_HALF - 4.4), s * (PIN_HALF + 1)))
        p = p - ybox(-0.5, 0.5, -4, 4, a, b)
    return solid(p)


_PIN = None


def pin_at(p, n):
    global _PIN
    if _PIN is None:
        _PIN = _build_pin()
    n = np.array(n, float)
    z = np.array((0.0, 0.0, 1.0))
    v = np.cross(z, n)
    if np.linalg.norm(v) < 1e-6:
        m = np.eye(4) if n[2] > 0 else rig.R((1, 0, 0), 180.0)
    else:
        m = rig.R(tuple(v / np.linalg.norm(v)), float(np.degrees(np.arccos(np.clip(n[2], -1, 1)))))
    m = rig.T(*p) @ m
    return moved(_PIN, m)


# ------------------------------------------------------------------------------------------------ wheels
def wheel_parts():
    """A wheel, axle along x, centred.  Outer face toward +x.  It turns on the standard pin (inner end)."""
    R, W = S.WHEEL_R, S.WHEEL_W
    h = W / 2.0
    c = (0.0, 0.0, 0.0)
    tyre = cyl(c, (1, 0, 0), R, W - 1.0, 2.6) - cyl(c, (1, 0, 0), R * 0.62, W + 2, 0)
    for k in range(22):                                          # tread blocks: cross grooves round the crown
        cut = ybox(-h - 1, h + 1, -0.85, 0.85, R - 1.5, R + 2).moved(rig.location(rig.R((1, 0, 0), k * 360.0 / 22)))
        tyre = tyre - cut
    for x in (-3.0, 3.0):                                        # two grooves round the tread
        tyre = tyre - (cyl((x, 0, 0), (1, 0, 0), R + 2, 1.2, 0) - cyl((x, 0, 0), (1, 0, 0), R - 1.2, 1.6, 0))
    tyre = tyre - (cyl((h - 0.5, 0, 0), (1, 0, 0), R - 3.2, 1.6, 0) - cyl((h - 0.5, 0, 0), (1, 0, 0), R - 4.4, 2.0, 0))
    rim = cyl((-0.25, 0, 0), (1, 0, 0), R * 0.62 + 0.05, W - 2.5, 0.5)
    rim = rim - (cyl((h - 1.5, 0, 0), (1, 0, 0), R * 0.53, 5.0, 0) - cyl((h - 1.5, 0, 0), (1, 0, 0), 5.4, 6.0, 0))
    for k in range(8):                                           # eight windows between the spokes
        a = np.radians(k * 45.0 + 22.5)
        rim = rim - cyl((h - 5.0, np.cos(a) * R * 0.39, np.sin(a) * R * 0.39), (1, 0, 0), 2.2, 6.0, 0)
    hub = cyl((h - 2.6, 0, 0), (1, 0, 0), 5.4, 5.0, 0.9)
    nuts = None
    for k in range(6):
        a = np.radians(k * 60.0)
        n = cyl((h - 0.1, np.cos(a) * 3.6, np.sin(a) * 3.6), (1, 0, 0), 0.95, 1.4, 0.3)
        nuts = n if nuts is None else nuts + n
    cap = cyl((h + 0.3, 0, 0), (1, 0, 0), 2.1, 1.6, 0.6)
    rim = rim + tube(c, (1, 0, 0), -h, -h + 2.0, 5.6)             # the boss it runs on, a hair proud of the tyre
    bore = socket_tool((-h, 0.0, 0.0), (1, 0, 0))
    out = [("tyre", "K", solid(tyre)), ("rim", "G", solid(rim - bore)), ("hub", "W", solid(hub - bore)),
           ("nuts", "K", solid(nuts)), ("cap", "G", solid(cap))]
    return out


WHEEL_PIN_AT = -S.WHEEL_W / 2                                    # the pin's middle, along the wheel's axle


# ------------------------------------------------------------------------------------------------ cannons
CANNON_LEN = 120.0


def cannon_parts():
    """A cannon along +z from its breech (z 0); its mounting face is at y -12."""
    z = (0.0, 0.0, 1.0)
    o = (0.0, 0.0, 0.0)
    breech = ybox(-11.5, 11.5, -9.0, 10.5, 0.0, 52.0, 3.2)
    breech = breech - ybox(-12, -10.6, -3.0, 4.0, 8.0, 44.0) - ybox(10.6, 12, -3.0, 4.0, 8.0, 44.0)
    for k in range(4):
        breech = breech - ybox(-7.0, 7.0, 9.4, 12.0, 8.0 + 9.0 * k, 12.5 + 9.0 * k)
    shoe = ybox(-8.0, 8.0, -12.0, -8.0, 4.0, 46.0, 0.8)
    sleeve = tube(o, z, 50.0, 78.0, 9.6)
    for a in (56.0, 64.0, 72.0):
        sleeve = sleeve - (tube(o, z, a, a + 2.2, 11.0) - tube(o, z, a - 1, a + 3.2, 8.4))
    barrel = tube(o, z, 76.0, CANNON_LEN, 7.2)
    muzzle = tube(o, z, CANNON_LEN - 20.0, CANNON_LEN, 9.4) - tube(o, z, CANNON_LEN - 14.0, CANNON_LEN - 11.0, 12.0) \
        + tube(o, z, CANNON_LEN - 14.5, CANNON_LEN - 10.5, 8.2)
    bore = tube(o, z, CANNON_LEN - 26.0, CANNON_LEN + 2.0, 4.6)
    lamp = ybox(-3.5, 3.5, 10.1, 11.4, 44.0, 50.0, 0.3)
    side = ybox(-13.0, -10.8, -4.5, 5.5, 14.0, 38.0, 0.7) + ybox(10.8, 13.0, -4.5, 5.5, 14.0, 38.0, 0.7)
    return [("cannon_breech", "G", solid(breech + shoe - bore)), ("cannon_sleeve", "K", solid(sleeve - bore - breech)),
            ("cannon_barrel", "G", solid(barrel - bore - sleeve)), ("cannon_muzzle", "W", solid(muzzle - bore)),
            ("cannon_lamp", "K", solid(lamp - breech)), ("cannon_cheek", "W", solid(side - breech))]


# ------------------------------------------------------------------------------------------------ the robot
def robot_in_frame(robot, frame):
    """Robot pieces (standing robot coordinates) moved into a block frame, with their bounding boxes."""
    m = np.linalg.inv(FRAMES[frame]) @ rig.T(0.0, 0.0, LIFT)
    out = []
    for n, b, s, p in robot:
        q = moved(p, m)
        out.append((n, b, s, q, q.bounding_box()))
    return out


def sweep_cavity(parts, bounds, travel, step=4.0, grow=0.9, gap=0.5):
    """Boxes a block must leave empty so it can be pushed on in direction `travel` without meeting the robot.
    The robot is sliced across an axis that is not the direction of travel; each slice's cross-section is boxed and
    stretched along `travel` to the far side of the block."""
    lo = np.array((bounds[0], bounds[2], bounds[4]), float)
    hi = np.array((bounds[1], bounds[3], bounds[5]), float)
    travel = np.array(travel, float)
    t_axis = int(np.argmax(np.abs(travel))) if travel.any() else None
    s_axis = 2 if t_axis != 2 else 0
    wlo, whi = lo - 0.2, hi + 0.2
    if t_axis is not None:                                       # look upstream too: where the block comes from
        if travel[t_axis] > 0:
            wlo[t_axis] -= 120.0
        else:
            whi[t_axis] += 120.0
    window = ybox(wlo[0], whi[0], wlo[1], whi[1], wlo[2], whi[2])
    near = []
    for _, _, _, p, bb in parts:
        pl = np.array((bb.min.X, bb.min.Y, bb.min.Z))
        ph = np.array((bb.max.X, bb.max.Y, bb.max.Z))
        if (ph < wlo).any() or (pl > whi).any():
            continue
        q = solid(p & window, 0.5)
        if q is not None:
            near.append((q, q.bounding_box()))
    out = []
    a = lo[s_axis]
    while a < hi[s_axis] - 1e-3:
        dims, centre = [900.0, 900.0, 900.0], [0.0, 0.0, 0.0]
        dims[s_axis], centre[s_axis] = step, a + step / 2
        knife = Box(*dims).moved(Location(tuple(centre)))
        # the remaining free axis is split into lanes so that the cavity follows the robot's outline
        other = [k for k in range(3) if k != s_axis and k != t_axis]
        lanes = [None]
        if t_axis is not None and other:
            k = other[0]
            n = max(1, int(np.ceil((hi[k] - lo[k]) / 8.0)))
            lanes = [(k, lo[k] + (hi[k] - lo[k]) * i / n, lo[k] + (hi[k] - lo[k]) * (i + 1) / n) for i in range(n)]
        cuts = []
        for q, b in near:
            bl = (b.min.X, b.min.Y, b.min.Z)
            bh = (b.max.X, b.max.Y, b.max.Z)
            if bh[s_axis] <= a - gap or bl[s_axis] >= a + step + gap:
                continue
            c = solid(q & knife, 0.2)
            if c is not None:
                cuts.append(c)
        for lane in lanes:
            mn, mx = np.full(3, 1e9), np.full(3, -1e9)
            for c in cuts:
                pieces = [c]
                if lane is not None:
                    k, la, lb = lane
                    d2, c2 = [900.0, 900.0, 900.0], [0.0, 0.0, 0.0]
                    d2[k], c2[k] = lb - la + 2 * gap, (la + lb) / 2
                    cb = c.bounding_box()
                    if (cb.max.X, cb.max.Y, cb.max.Z)[k] <= la - gap or (cb.min.X, cb.min.Y, cb.min.Z)[k] >= lb + gap:
                        continue
                    piece = solid(c & Box(*d2).moved(Location(tuple(c2))), 0.2)
                    pieces = [] if piece is None else [piece]
                for q in pieces:
                    bb = q.bounding_box()
                    mn = np.minimum(mn, (bb.min.X, bb.min.Y, bb.min.Z))
                    mx = np.maximum(mx, (bb.max.X, bb.max.Y, bb.max.Z))
            if mx[0] < -1e8:
                continue
            mn, mx = mn - grow, mx + grow
            mn[s_axis], mx[s_axis] = a - 0.02, a + step + 0.02
            if t_axis is not None:                               # stretch to the far side of the block
                if travel[t_axis] > 0:
                    mx[t_axis] = max(mx[t_axis], hi[t_axis] + 2.0)
                else:
                    mn[t_axis] = min(mn[t_axis], lo[t_axis] - 2.0)
            if (mx <= lo).any() or (mn >= hi).any():
                continue
            out.append(ybox(mn[0], mx[0], mn[1], mx[1], mn[2], mx[2]))
        a += step
    return out


def keep_big(shape, share=0.04, floor=40.0):
    """Drop slivers left by carving; returns the kept solids (a Compound if more than one)."""
    if shape is None:
        return None
    s = list(shape.solids())
    if not s:
        return None
    big = max(q.volume for q in s)
    s = [q for q in s if q.volume > max(floor, big * share)]
    if not s:
        return None
    return s[0] if len(s) == 1 else Compound(children=s)
