"""
The whole model: modules, joints, connectors, and where every group is in each form.

COMBINED frame = the armoured robot (floor Z 0, the robot's own soles at Z 100).  TRAILER frame = truck frame.
A group's armoured pose is the identity; its trailer pose is  module base  x  its parents' joints  x  its own joint.
"""
import numpy as np

import am_base as ab
import am_leg
import am_leg2
import am_panels
import am_upper
from am_base import LIFT, Joint, cyl_between, rig, solid, ybox

import wing as W  # noqa: E402  (mirror helper only)

SIDED = ("leg", "wing", "arm")
MX = np.diag((-1.0, 1.0, 1.0, 1.0))
UP = rig.T(0.0, 0.0, LIFT)
DOWN = rig.T(0.0, 0.0, -LIFT)


def mat(rows):
    m = np.eye(4)
    m[:3, :] = np.array(rows, float)
    assert abs(np.linalg.det(m[:3, :3]) - 1) < 1e-6, rows
    return m


# module base: combined frame -> trailer, for right-hand and middle modules
BASE = {
    "leg": am_leg2.LEG_BASE,
    "wing": mat([[0, -1, 0, 82.0], [1, 0, 0, 205.4], [0, 0, 1, -102.0]]) @ DOWN,
    "arm": mat([[1, 0, 0, 10.0], [0, 0, -1, 626.0], [0, 1, 0, 175.0]]) @ am_upper.UNSPREAD @ DOWN,
    "torso": rig.T(0.0, 326.0, -70.0) @ DOWN,
    "pack": mat([[1, 0, 0, 0.0], [0, 0, -1, 602.0], [0, 1, 0, 137.0]]) @ DOWN,
}


def lifted_joint(j):
    p = j.point + np.array((0.0, 0.0, LIFT))
    return Joint(j.name, j.kind, j.axis, p, j.amount, j.parent)


def joint_table():
    out = {("leg", g): j for g, j in am_leg2.JOINTS.items()}
    for mod, table in (("wing", am_upper.WING_JOINTS), ("arm", am_upper.ARM_JOINTS), ("pack", am_upper.PACK_JOINTS)):
        out.update({(mod, g): lifted_joint(j) for g, j in table.items()})
    return out


JOINTS = joint_table()


def chain(mod, group, t):
    """Product of the joint matrices of a group and its parents.  t: {group: 0..1} (0 armoured, 1 trailer)."""
    j = JOINTS.get((mod, group))
    if j is None:
        return np.eye(4)
    own = j.mat(t.get(group, 0.0))
    return chain(mod, j.parent, t) @ own if j.parent else own


def children(mod, group):
    return [g for (m, g), j in JOINTS.items() if m == mod and j.parent == group]


def trailer_pose(mod, group):
    everything = {g: 1.0 for (m, g) in JOINTS if m == mod}
    return BASE[mod] @ chain(mod, group, everything)


# ------------------------------------------------------------------------------------------------ connectors
SQ, HOLE, DEPTH = 4.6, 4.9, 7.1


def square_bar(p, axis, a, b, side):
    lo, hi = np.array(p, float) - side / 2, np.array(p, float) + side / 2
    lo[axis], hi[axis] = p[axis] + a, p[axis] + b
    return ybox(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])


def dowel_solid(p, axis, half):
    """A square snap dowel: a shallow ridge near each end drops into a groove in its socket."""
    bar = square_bar(p, axis, -half, half, SQ)
    for at in (-4.0, 3.4):
        bar = bar + square_bar(p, axis, at, at + 0.6, SQ + 0.5)
    cut = square_bar(p, axis, half - 4.6, half + 1, 0.9)               # split ends so the ridge can give
    return solid(bar - cut - square_bar(p, axis, -half - 1, -half + 4.6, 0.9))


def socket_solid(p, axis, a, b):
    s = square_bar(p, axis, a, b, HOLE)
    for at in (-4.2, 3.2):
        if a - 0.5 < at < b + 0.5:
            s = s + square_bar(p, axis, at, at + 1.0, HOLE + 0.5)
    return s


# trailer seams: (name, point, axis index, [(module, groups, which half of the dowel: -1 / +1, mirrored)])
SEAMS = [
    ("torsowing", (45.9, 272.0, 196.0), 0, [("torso", ("main",), -1), ("wing", ("main",), +1)]),
    ("packwing", (45.5, 318.0, 198.0), 0, [("pack", ("main",), -1), ("wing", ("main",), +1)]),
]

def cut_socket(mod, groups, socket_trailer, mirrored):
    """Cut a socket given in trailer coordinates out of a right-hand (or middle) module."""
    pose = BASE[mod]
    if mirrored:                       # the left copy of this module sits there: cut its right-hand twin
        pose = MX @ pose @ MX
        local = socket_trailer.moved(rig.location(np.linalg.inv(pose))).mirror(__import__("build123d").Plane.YZ)
    else:
        local = socket_trailer.moved(rig.location(np.linalg.inv(pose)))
    return local


# the loose links that hold the front of the trailer (wings) to the back (arm armour): flat, inside each side wall
LINK_PEGS = ((385.0, 171.0), (421.0, 171.0))              # (Y, Z) in the trailer; the pegs point outwards


def side_link(sign=1.0):
    bar = ybox(88.0, 95.4, 378.0, 428.0, 164.0, 178.0, 1.2)
    for y, z in LINK_PEGS:
        peg = cyl_between((95.0, y, z), (101.6, y, z), 2.2) + cyl_between((98.6, y, z), (99.4, y, z), 2.5)
        bar = bar + (peg - ybox(96.0, 103.0, y - 0.45, y + 0.45, z - 3, z + 3))
    bar = bar - ybox(80.0, 95.9, 394.0, 412.0, 168.5, 173.5, 0.5)
    q = solid(bar)
    return q if sign > 0 else q.mirror(__import__("build123d").Plane.YZ)


def link_seats(mods):
    """Pockets in the wing and the arm armour for the side link and its two pegs."""
    for mod, (y, z) in zip(("wing", "arm"), LINK_PEGS):
        seat = side_link() + ybox(87.6, 95.8, 377.6, 428.4, 163.6, 178.4)
        hole = cyl_between((94.0, y, z), (102.4, y, z), 2.35) + cyl_between((98.4, y, z), (99.6, y, z), 2.65)
        mods[mod].cut(cut_socket(mod, ["main"], seat, False), ["main"])
        mods[mod].cut(cut_socket(mod, ["main"], hole, False), ["main"])


# the two long square pins that tie the legs to each other across the middle of the trailer
# (name, |x| of the face between the pin's boss and the other side, trailer y, trailer z)
LEG_TIES = (("tie_knee", 16.4, 512.0, 116.0), ("tie_brace", 20.3, 639.0, 116.0))
SOLE_LIMIT = 117.0                    # nothing on the trailer reaches further out than this, so the sides can be flat


def leg_bosses(m):
    """Solid places in the boot for the two leg ties.  Given in trailer coordinates (the right boot lies on the -X
    side), carried back into the boot, and kept on its own side of the centre line."""
    back = rig.location(np.linalg.inv(BASE["leg"]))
    for name, face, y, z in LEG_TIES:
        deep = face + DEPTH + 2.4
        boss = ybox(-deep, -face, y - 4.8, y + 4.8, z - 4.8, z + 4.8, 0.8)
        half = "rear" if z < 123.0 else "front"
        m.add(half, f"{name}_boss", "G", boss.moved(back) - ybox(-300.0, 0.8, -200.0, 200.0, -50.0, 600.0), 8.0)


def trim_soles(leg):
    """Shave the outer corner of the exo foot so that, lying on the trailer, it stays inside the side panels."""
    back = rig.location(np.linalg.inv(trailer_pose("leg", "foot")))
    over = ybox(-300.0, -SOLE_LIMIT, 560.0, 840.0, -60.0, 320.0).moved(back)
    leg.cut(over, ["foot"])


def tie_bars():
    """[(name, colour, solid)] in trailer coordinates."""
    out = []
    for name, face, y, z in LEG_TIES:
        end = face + 6.9
        bar = square_bar((0.0, y, z), 0, -end, end, SQ)
        for s_ in (1.0, -1.0):
            lo, hi = sorted((s_ * (face + 3.4), s_ * (face + 4.0)))
            bar = bar + square_bar((0.0, y, z), 0, lo, hi, SQ + 0.5)
            lo, hi = sorted((s_ * (end - 4.6), s_ * (end + 1.0)))
            bar = bar - square_bar((0.0, y, z), 0, lo, hi, 0.9)
        out.append((name, "K", solid(bar)))
    return out


def leg_tie_sockets(mods):
    for name, face, y, z in LEG_TIES:
        outer = socket_solid((-face, y, z), 0, -DEPTH, 0.0)
        mods["leg"].cut(cut_socket("leg", ("front", "rear"), outer, False), ["front", "rear"])


PIN_ITEMS = []


def panel_sockets(mods):
    """The holes for the trailer's push pins, and for the two long pins of the back stack."""
    from build123d import Plane
    PIN_ITEMS.clear()
    for name, pin, tool, host, host_groups, both_sides in am_panels.trailer_pin_list():
        PIN_ITEMS.append((name, "G", pin))
        if both_sides:
            PIN_ITEMS.append((f"{name}_m", "G", pin.mirror(Plane.YZ)))
        centre = tool.bounding_box().center()
        # the pins are listed on the +X side.  Wing and arm: their right-hand module is there.  The right BOOT lies on
        # the -X side, so a boot's tool goes across first.
        if host == "leg" and centre.X > 0:
            tool = tool.mirror(Plane.YZ)
        for g in host_groups:                 # each group has its own place on the trailer (the foot is rolled)
            mods[host].cut(tool.moved(rig.location(np.linalg.inv(trailer_pose(host, g)))), [g])
    for tool in am_panels.back_pins()[1]:
        mods["pack"].cut(tool, ["main"])


def pack_forks(pack):
    """Two snap forks under the backpack that take the thigh struts' cross pins (drawn in the leg frame)."""
    y, z = am_leg.STRUT_HIGH[1], am_leg.STRUT_HIGH[2]
    fork = None
    for x0, x1 in ((39.0, 41.7), (48.3, 51.0)):
        lug = ybox(x0, x1, y - 8.0, y + 7.0, z - 5.0, z + 12.0, 0.6)
        fork = lug if fork is None else fork + lug
    fork = fork + ybox(39.0, 51.0, y - 10.0, y - 4.6, z + 4.0, z + 20.0, 0.8) + ybox(39.0, 51.0, y - 10.0, y + 3.0, z + 8.5, z + 14.0)
    pin = cyl_between((30.0, y, z), (60.0, y, z), 2.2)
    mouth = ybox(30.0, 60.0, y, y + 12.0, z - 1.7, z + 1.7)           # narrower than the pin: it snaps in
    flare = ybox(30.0, 60.0, y + 5.0, y + 12.0, z - 2.3, z + 2.3)
    fork = solid(fork - pin - mouth - flare)
    comb = fork.moved(rig.location(am_leg.LEANED))
    for s, t in ((1, "R"), (-1, "L")):
        part = comb if s > 0 else comb.mirror(__import__("build123d").Plane.YZ)
        pack.add("main", f"strut_fork_{t}", "G", part, 8.0)


# ------------------------------------------------------------------------------------------------ build
def robot_holes(robot):
    """The only changes to the robot: two holes in its chest front and two in its back for the armour's pegs."""
    tools = []
    for x, z in am_upper.TORSO_PEGS:
        tools.append(cyl_between((x, -50.0, z + LIFT), (x, -37.6, z + LIFT), 2.15))
    for x, z in am_upper.PACK_PEGS:
        tools.append(cyl_between((x, 28.0, z + LIFT), (x, 40.0, z + LIFT), 2.15))
    out, touched = [], []
    boxes = [t.bounding_box() for t in tools]
    for n, b, s, p in robot:
        bb = p.bounding_box()
        for t, tb in zip(tools, boxes):
            if (tb.max.X < bb.min.X or tb.min.X > bb.max.X or tb.max.Y < bb.min.Y or tb.min.Y > bb.max.Y
                    or tb.max.Z < bb.min.Z or tb.min.Z > bb.max.Z):
                continue
            cut = p - t
            q = solid(cut, 0.5)
            if q is not None and q.volume < p.volume - 0.05:
                p = q
                touched.append(n)
        out.append((n, b, s, p))
    return out, sorted(set(touched))


def build(jc):
    raw = ab.robot_parts(jc)
    robot = [(n, b, s, p.moved(rig.location(UP))) for n, b, s, p in raw]
    mods = {"leg": am_leg2.build(robot), "wing": am_upper.wing(raw), "arm": am_upper.arm(raw),
            "torso": am_upper.torso(raw), "pack": am_upper.backpack(raw)}
    for name in ("wing", "arm", "torso", "pack"):
        m = mods[name]
        m.groups = {g: [(n, c, p.moved(rig.location(UP))) for n, c, p in items] for g, items in m.groups.items()}
    leg_bosses(mods["leg"])
    trim_soles(mods["leg"])
    pack_forks(mods["pack"])
    robot, holed = robot_holes(robot)

    # sockets for the trailer's seam dowels and for the on-robot backpack-to-wing dowel
    for name, p, axis, members in SEAMS:
        for mod, groups, half in members:
            a, b = (0.0, DEPTH) if half > 0 else (-DEPTH, 0.0)
            tool = socket_solid(p, axis, a, b)
            if mod == "leg":
                # the right boot lies on the trailer's -X side
                point = (-p[0], p[1], p[2])
                if axis == 0:
                    tool = socket_solid(point, axis, -DEPTH, 0.0)
                else:
                    tool = socket_solid(point, axis, a, b)
            mods[mod].cut(cut_socket(mod, groups, tool, False), list(groups))
            if mod in ("torso", "pack"):                      # a middle module gets the mirrored socket too
                other = tool.mirror(__import__("build123d").Plane.YZ)
                mods[mod].cut(cut_socket(mod, groups, other, False), list(groups))
    link_seats(mods)
    leg_tie_sockets(mods)
    panel_sockets(mods)
    return mods, robot, holed


def mirror_items(items):
    return [(f"{n}_L", c, W.mirror_part(p)) for n, c, p in items]


def coupler_items():
    """Trailer only: plugs onto the backpack's two back pegs and drops a kingpin into the truck's fifth wheel."""
    block = ybox(-19.0, 19.0, 332.0, 350.0, 152.0, 173.6, 2.0)
    for x, z in am_upper.PACK_PEGS:
        y = 602.0 - (z)
        block = block - cyl_between((x, y, 163.0), (x, y, 180.0), 2.15) - cyl_between((x, y, 167.2), (x, y, 168.4), 2.45)
    post = ybox(-8.0, 8.0, 332.0, 346.0, 121.0, 153.0, 2.0)
    for k in range(3):
        post = post - ybox(-9.0, 9.0, 336.0, 342.0, 126.0 + 9 * k, 131.0 + 9 * k)
    foot = ybox(-8.0, 8.0, 312.0, 346.0, 120.4, 127.0, 1.6)
    pin = cyl_between((0.0, 321.5, 114.0), (0.0, 321.5, 121.6), 3.9)
    return [("coupler_body", "G", solid(block + post + foot)), ("kingpin", "K", pin)]


def groups_of(mods):
    """{label: dict(mod, group, side, items (combined frame), trailer 4x4 or None, armoured bool)}"""
    out = {}
    for name, m in mods.items():
        for g, items in m.groups.items():
            pose = trailer_pose(name, g)
            if name in SIDED:
                out[f"{name}_R.{g}"] = dict(mod=name, group=g, side="R", items=items, trailer=pose)
                out[f"{name}_L.{g}"] = dict(mod=name, group=g, side="L", items=mirror_items(items), trailer=MX @ pose @ MX)
            else:
                out[f"{name}.{g}"] = dict(mod=name, group=g, side="", items=items, trailer=pose)
    # loose connectors
    strap = [(n, c, p.moved(rig.location(UP))) for n, c, p in am_upper.wing_strap()]
    for side, items in (("R", strap), ("L", mirror_items(strap))):
        bar = [i for i in items if i[0].startswith("wing_strap")]
        screws = [i for i in items if i[0].startswith("strap_screw")]
        out[f"strap_{side}"] = dict(mod="strap", group="armoured", side=side, items=bar, trailer=None)
        out[f"strapscrews_{side}"] = dict(mod="strap", group="armoured", side=side, items=screws, trailer=None)
    seams = []
    for name, p, axis, members in SEAMS:
        d = dowel_solid(p, axis, 6.9)
        seams.append((f"dowel_{name}", "K", d))
        if p[0] > 0.1:
            seams.append((f"dowel_{name}_m", "K", d.mirror(__import__("build123d").Plane.YZ)))
    seams += tie_bars()
    links = [("side_link_R", "G", side_link(1.0)), ("side_link_L", "G", side_link(-1.0))]
    # the nine panels: armoured = stacked on the backpack, trailer = where am_panels draws them
    for name, items in am_panels.panels().items():
        pose = am_panels.stack_pose(name)
        out[f"panel.{name}"] = dict(mod="panel", group=name, side="", items=placed(items, pose),
                                    trailer=np.linalg.inv(pose))
    out["backpins"] = dict(mod="panel", group="armoured", side="", items=am_panels.back_pins()[0], trailer=None)
    out["trailerpins"] = dict(mod="dowel", group="trailer", side="", items=list(PIN_ITEMS), trailer=np.eye(4),
                              only_trailer=True)
    out["sidelinks"] = dict(mod="dowel", group="trailer", side="", items=links, trailer=np.eye(4), only_trailer=True)
    out["seamdowels"] = dict(mod="dowel", group="trailer", side="", items=seams, trailer=np.eye(4), only_trailer=True)
    out["coupler"] = dict(mod="coupler", group="main", side="", items=coupler_items(), trailer=np.eye(4), only_trailer=True)
    return out


def placed(items, m):
    loc = rig.location(m)
    return [(n, c, p.moved(loc)) for n, c, p in items]


def armoured_items(groups):
    return {k: v["items"] for k, v in groups.items() if not v.get("only_trailer")}


def trailer_items(groups):
    return {k: placed(v["items"], v["trailer"]) for k, v in groups.items() if v["trailer"] is not None}
