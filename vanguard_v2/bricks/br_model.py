"""
The block model.  Every block is ONE solid, kept in trailer (box) coordinates; its place on the robot is one rigid
move of that same solid.  So whatever is cut into it for one form is there in the other.
"""
import numpy as np
from build123d import Compound

import br_base as bb
import br_skin
import br_spec as S
from br_base import MX, cyl, kit, mirrored, moved, rig, solid, ybox

INSET = 0.12                                     # every block is this much inside its box: a 0.24 printing seam

# ------------------------------------------------------------------------------------------------ joints
# (block, block, axis the pins lie along).  Trailer axes are box axes.  "|" = the block joins its own mirror image.
TRAILER_JOINTS = [
    # the side wall is built flat: three rows, pins along the wall's length, then the rows are pressed together
    ("foot", "ankle", 1), ("flare", "knee", 1), ("knee", "forearm", 1), ("forearm", "shinlow", 1),
    ("shinlow", "flank", 1), ("pauldron", "wing", 1), ("wing", "winglet", 1),
    ("foot", "flare", 2), ("foot", "knee", 2), ("ankle", "forearm", 2), ("flare", "pauldron", 2), ("knee", "wing", 2),
    ("forearm", "wing", 2), ("flank", "shin", 2),
    # the two walls push sideways onto the middle
    ("shinlow", "stilt", 0), ("vent", "pauldron", 0), ("pack", "pauldron", 0), ("pylon", "wing", 0),
    ("pack", "pylon", 0), ("blade", "pylon", 0),
    ("abdomen", "vent", 2), ("stilt", "beam", 0), ("flank", "heel", 1), ("shin", "heel", 1),
    ("stilt", "|", 0), ("heel", "|", 0), ("vent", "|", 0),
]
# axes in the blocks' own (shared) robot frame
ROBOT_JOINTS = [
    ("stilt", "flare", 0), ("stilt", "shinlow", 1), ("stilt", "heel", 1), ("flank", "heel", 1), ("flank", "shin", 0),
    ("shin", "knee", 2), ("heel", "beam", 1), ("foot", "ankle", 0),
    ("pauldron", "wing", 0), ("wing", "winglet", 2), ("pauldron", "pylon", 1), ("pylon", "pack", 0),
    ("pack", "blade", 1), ("vent", "abdomen", 2),
]

# faces that the nominal boxes do not show: (a, b): (plane, which way a's material lies, low, high of the shared patch)
FACES = {("robot", "stilt", "shinlow"): (-30.0, 1.0, (-1.0, 46.0), (52.0, 82.0)),
         # the wheel beam lies in a notch of the core: their faces meet at x 56 of the box
         ("trailer", "stilt", "beam"): (56.0, -1.0, (244.0, 264.0), (14.0, 40.0))}

# the wheels: trailer centre (axle along +x), and on the robot (frame, centre, axle direction, host block).
# None = the wheel never leaves its socket in the beam: beam and two wheels move to the calf as one bogie.
WHEEL_ON_ROBOT = [
    ("leg", (90.0, -5.0, 188.0), (1, 0, 0), "flank"),        # the third wheel becomes the knee disc
    None,
    None,
]
WHEEL_HOST = ("beam", "beam", "beam")

CANNON_X, CANNON_TILT = 24.0, 40.0
CANNON_HEEL = np.array((0.0, -9.0, 5.0))                     # middle of the slanted heel face, cannon coordinates


def mat_of(cols, origin):
    m = np.eye(4)
    m[:3, :3] = np.array(cols, float).T
    m[:3, 3] = origin
    assert abs(np.linalg.det(m[:3, :3]) - 1) < 1e-6
    return m


def cannon_poses():
    c, s = np.cos(np.radians(CANNON_TILT)), np.sin(np.radians(CANNON_TILT))
    trailer = mat_of(((1, 0, 0), (0, 0, 1), (0, -1, 0)), (CANNON_X, 150.0, S.TOP + 12.0))
    cols = ((1, 0, 0), (0, c, s), (0, -s, c))
    r = np.array(cols, float).T
    mount = np.array((CANNON_X, 60.0, 394.0))                # on top of the backpack, at its back
    combined = mat_of(cols, mount - r @ CANNON_HEEL)
    heel_n = r.T @ np.array((0.0, 0.0, -1.0))                # the heel face looks straight down on the robot
    return trailer, combined, heel_n


def raw_block(name):
    """The block in its own robot frame, before it makes room for anything."""
    frame, b, axes, low, pair, frm = S.BLOCKS[name]
    x0, x1, y0, y1, z0, z1 = b
    body = ybox(x0 + INSET, x1 - INSET, y0 + INSET, y1 - INSET, z0 + INSET, z1 - INSET, 0.8)
    shape = S.SHAPES.get(name, {})
    if "front" in shape:
        body = body & kit.prism_y(shape["front"], y0 - 1, y1 + 1)
    if "side" in shape:
        body = body & kit.prism_x(shape["side"], x0 - 1, x1 + 1)
    if "plan" in shape:
        body = body & kit.prism_z(shape["plan"], z0 - 1, z1 + 1)
    if name == "stilt":
        # the ankle tongue: a narrow blade below the column that sits in the foot's slot
        a = bb.ANKLE_LEG
        lower = ybox(-30, 70, -70, 70, 0, a[2] + 8.0)
        tongue = ybox(a[0] - 10.0, a[0] + 10.0, -9.6, 9.6, z0 + INSET, a[2] + 10.0, 2.0)
        body = (body - lower) + tongue
        body = body - ybox(38.0, 70.0, 12.0, 60.0, 0.0, 130.0)        # the notch the wheel beam lies in (in the box)
        body = body + ybox(x0 + INSET, -5.0, -12.0, 12.0, 52.0, 76.0, 1.0)   # a boss: the two cores pin together
        for k in range(3):                                   # side rails and rungs on the bare lower leg
            body = body - ybox(-40, 80, -31.0, -29.0, 50.0 + 13.0 * k, 55.0 + 13.0 * k)
    ends = {0: (x0, x1), 1: (y0, y1), 2: (z0, z1)}
    for axis, at, outline, depth in S.HIDDEN.get(name, ()):
        lo, hi = ends[axis]
        d0, d1 = (at - depth, at + 0.5) if abs(at - hi) < abs(at - lo) else (at - 0.5, at + depth)
        tool = {0: kit.prism_x, 1: kit.prism_y, 2: kit.prism_z}[axis](outline, d0, d1)
        body = body - tool
    return solid(body)


def foot_slot():
    """The slot in the foot for the ankle tongue, in combined coordinates (the leaned leg, with a printing gap)."""
    a = bb.ANKLE_LEG
    t = ybox(a[0] - 10.35, a[0] + 10.35, -9.9, 9.9, 8.0, a[2] + 22.0)
    return moved(t, bb.FRAMES["leg"])


SWEPT = {"abdomen": ("knee",)}                               # this block is pushed on past these (already placed)
HELD = {"blade": ("beam",)}                                  # these are pushed on later, past this block: keep their path clear


def carve_all(robot, log=print):
    """Blocks in combined coordinates: shaped, clear of the robot, and clear of each other."""
    in_frame = {f: bb.robot_in_frame(robot, f) for f in bb.FRAMES}
    done, share = {}, {}
    for name, (frame, bounds, axes, low, pair, frm) in S.BLOCKS.items():
        body = raw_block(name)
        raw_volume = body.volume
        travel = tuple(-v for v in frm)
        if name == "stilt":                                   # the core: the robot stands on its flat top
            comb = moved(body, bb.FRAMES[frame]) - ybox(-300, 300, -300, 300, bb.LIFT - 0.1, 500)
            near = comb.bounding_box()
            for n_, b_, s_, p_ in robot:
                q = p_.moved(rig.location(rig.T(0, 0, bb.LIFT)))
                qb = q.bounding_box()
                if (qb.min.X > near.max.X or qb.max.X < near.min.X or qb.min.Y > near.max.Y or qb.max.Y < near.min.Y
                        or qb.min.Z > near.max.Z or qb.max.Z < near.min.Z):
                    continue
                comb = comb - q
            comb = moved(bb.keep_big(comb), np.linalg.inv(bb.FRAMES[frame]))
            body = comb
        else:
            for cut in bb.sweep_cavity(in_frame[frame], bounds, travel):
                body = body - cut
                if body is None or not body.solids():
                    break
        body = bb.keep_big(body)
        comb = moved(body, bb.FRAMES[frame])
        if pair:                                             # a left and a right one never cross the middle
            comb = bb.keep_big(comb & ybox(INSET, 400, -300, 300, -20, 600))
        if name == "foot":
            comb = comb - foot_slot()
        box = comb.bounding_box()
        for other, o in done.items():
            copies = [o] + ([mirrored(o)] if (not pair and S.BLOCKS[other][4]) else [])
            for q in copies:
                qb = q.bounding_box()
                if (qb.min.X > box.max.X or qb.max.X < box.min.X or qb.min.Y > box.max.Y or qb.max.Y < box.min.Y
                        or qb.min.Z > box.max.Z or qb.max.Z < box.min.Z):
                    continue
                comb = comb - q
        for other in SWEPT.get(name, ()):                    # also clear it all the way in, not only where it ends up
            for q in (done[other], mirrored(done[other])):
                for step in (2.0, 4.0, 6.0, 9.0, 12.0, 15.0):
                    comb = comb - moved(q, rig.T(*(np.array(travel, float) * step)))
        for other in HELD.get(name, ()):                     # the other block backs off along its own way out
            back = np.array(S.BLOCKS[other][5], float)
            for q in (done[other], mirrored(done[other])):
                for step in (2.0, 4.0, 6.0, 9.0, 12.0, 15.0):
                    comb = comb - moved(q, rig.T(*(back * step)))
        comb = bb.keep_big(comb)
        done[name] = comb
        share[name] = comb.volume / raw_volume
        log(f"  {name:9s} keeps {100 * share[name]:5.1f} % of its box   solids {len(comb.solids())}")
    return done, share


# ------------------------------------------------------------------------------------------------ the box's own edges
EDGE_ROOF_SIDE, EDGE_NOSE_TOP, EDGE_TAIL_TOP, EDGE_UPRIGHT = 6.0, 9.0, 6.0, 6.0


def _wedge(corner, signs, c, lo, hi, axis):
    (u0, v0), (su, sv) = corner, signs
    pts = [(u0 - su * (c + 2), v0 + sv * 2), (u0 + su * 2, v0 - sv * (c + 2)), (u0 + su * 2, v0 + sv * 2)]
    return {0: kit.prism_x, 1: kit.prism_y, 2: kit.prism_z}[axis](pts, lo, hi)


_BEVEL = []


def bevel_box(body):
    """Round off the box's outer edges (roof sides, nose top, tail top, the four upright corners) with 45 degree
    chamfers.  Cut from every block before the design is drawn, so the trailer and the armour share them."""
    if not _BEVEL:
        hw, top, ln = S.HW, S.TOP, S.LENGTH
        for sx in (1, -1):
            _BEVEL.append(_wedge((sx * hw, top), (sx, 1), EDGE_ROOF_SIDE, -2.0, ln + 2.0, 1))
            for y0, sy in ((0.0, -1), (ln, 1)):
                _BEVEL.append(_wedge((sx * hw, y0), (sx, sy), EDGE_UPRIGHT, -2.0, top + 2.0, 2))
        # the nose and tail tops run across x: wedge in (y, z)
        _BEVEL.append(_wedge((0.0, top), (-1, 1), EDGE_NOSE_TOP, -hw - 2.0, hw + 2.0, 0))
        _BEVEL.append(_wedge((ln, top), (1, 1), EDGE_TAIL_TOP, -hw - 2.0, hw + 2.0, 0))
    bx = body.bounding_box()
    for t in _BEVEL:
        tb = t.bounding_box()
        if (tb.min.X > bx.max.X or tb.max.X < bx.min.X or tb.min.Y > bx.max.Y or tb.max.Y < bx.min.Y
                or tb.min.Z > bx.max.Z or tb.max.Z < bx.min.Z):
            continue
        q = body - t
        if q is not None and q.solids():
            body = q
    return body


class Block:
    def __init__(self, name, body, to_arm, pair, extras=()):
        self.name, self.to_arm, self.pair = name, to_arm, pair
        self.body = body                                     # trailer coordinates, right hand
        self.extras = list(extras)                           # [(name, colour, solid)] trailer coordinates
        self.colour = "G"

    def items(self):
        return [(self.name, self.colour, self.body)] + self.extras

    def cut(self, tool):
        q = self.body - tool
        self.body = bb.keep_big(q) if q is not None else q


BASE_COLOUR = {"stilt": "K", "beam": "K"}


def build(jc, log=print):
    robot = bb.ab.robot_parts(jc)
    log("carving the blocks round the robot")
    comb, share = carve_all(robot, log)
    blocks = {}
    cannon_t, cannon_a, heel_n = cannon_poses()
    drawbar_foot = ybox(-17.0, 17.0, -3.0, 2.5, 118.0, 148.0)
    cannon_feet = [ybox(x - 9.0, x + 9.0, 150.0 - 48.0, 150.0 - 3.0, S.TOP - 0.05, S.TOP + 4.0)
                   for x in (CANNON_X, -CANNON_X)]
    log("painting the box design across the blocks")
    for name, (frame, bounds, axes, low, pair, frm) in S.BLOCKS.items():
        place = bb.placement(bounds, axes, low)
        to_box = place @ np.linalg.inv(bb.FRAMES[frame])
        body = moved(comb[name], to_box)
        body = bevel_box(body)
        lo, hi = bb.box_bounds(name)
        extras = []
        if name not in ("stilt", "beam"):
            if pair:
                body, extras = br_skin.decorate(body, lo, hi, name)
            else:                                            # a middle block carries both halves of the design
                right = body & ybox(0.0, 400, -60, 500, -20, 300)
                left = body & ybox(-400, 0.0, -60, 500, -20, 300)
                r_body, r_extra = br_skin.decorate(solid(right), np.array((0.0, lo[1], lo[2])), hi, name)
                l_body, l_extra = br_skin.decorate(mirrored(solid(left)), np.array((0.0, lo[1], lo[2])), hi, name + "m")
                body = solid(r_body + mirrored(l_body))
                extras = r_extra + [(n, c, mirrored(q)) for n, c, q in l_extra]
        trimmed = []
        for n, c, q in extras:                               # keep the pads under the cannons and the drawbar flat
            for tool in cannon_feet + [drawbar_foot]:
                q = solid(q - tool, 1.0)
                if q is None:
                    break
            if q is not None:
                trimmed.append((n, c, q))
        blk = Block(name, bb.keep_big(body), np.linalg.inv(to_box), pair, trimmed)
        blk.colour = BASE_COLOUR.get(name, "B")
        blocks[name] = blk
    clean_extras(blocks, robot, log)
    pins_t = join(blocks, TRAILER_JOINTS, "trailer", log)
    pins_a = join(blocks, ROBOT_JOINTS, "robot", log)
    special = special_parts(blocks, pins_t, pins_a, log, robot)
    tidy_extras(blocks, special, pins_t, pins_a)
    return dict(robot=robot, blocks=blocks, pins_trailer=pins_t, pins_robot=pins_a, special=special, share=share)


def clean_extras(blocks, robot, log):
    """The raised design must not run into the robot or into another block when it is worn."""
    bodies = {}
    for name, b in blocks.items():
        q = moved(b.body, b.to_arm)
        bodies[name] = [(q, q.bounding_box())]
        if not b.pair:
            continue
        m = mirrored(q)
        bodies[name].append((m, m.bounding_box()))
    hard = [(p.moved(rig.location(rig.T(0, 0, bb.LIFT))), None) for _, _, _, p in robot]
    hard = [(p, p.bounding_box()) for p, _ in hard]
    placed = []
    for name, b in blocks.items():
        kept = []
        for n, c, q in b.extras:
            a = moved(q, b.to_arm)
            ab_box = a.bounding_box()
            tools = [t for k, v in bodies.items() if k != name for t in v] + hard + placed
            for t, tb in tools:
                if (tb.min.X > ab_box.max.X or tb.max.X < ab_box.min.X or tb.min.Y > ab_box.max.Y
                        or tb.max.Y < ab_box.min.Y or tb.min.Z > ab_box.max.Z or tb.max.Z < ab_box.min.Z):
                    continue
                a = solid(a - t, 1.0)
                if a is None:
                    break
            if a is not None and b.pair:
                a = solid(a & ybox(INSET, 400, -300, 300, -20, 600), 1.0)
            if a is None:
                continue
            placed.append((a, a.bounding_box()))
            kept.append((n, c, moved(a, np.linalg.inv(b.to_arm))))
        b.extras = kept


def tidy_extras(blocks, special, pins_t, pins_a):
    """Last pass over the raised trim: clear of every pin head and of the knee wheel, and no crumbs left floating."""
    wheel = special["wheel0"]
    disc = bb.tube((S.WHEEL_X[0], S.WHEEL_Y[0], S.WHEEL_R), (1, 0, 0), -0.8, S.WHEEL_W + 1.0, S.WHEEL_R + 0.6)
    disc_a = moved(disc, wheel["to_arm"])
    for name, b in blocks.items():
        tools = []
        for e in pins_t:
            tools += [q for q, *_ in e["solids"]]
        for e in pins_a:
            tools += [moved(q, np.linalg.inv(b.to_arm)) for q, *_ in e["solids"]]
        if name == "flank":
            tools.append(moved(disc_a, np.linalg.inv(b.to_arm)))
        boxes = [(t, t.bounding_box()) for t in tools]
        kept = []
        for n, c, q in b.extras:
            for t, tb in boxes:
                qb = q.bounding_box()
                if (tb.min.X > qb.max.X or tb.max.X < qb.min.X or tb.min.Y > qb.max.Y or tb.max.Y < qb.min.Y
                        or tb.min.Z > qb.max.Z or tb.max.Z < qb.min.Z):
                    continue
                q = solid(q - t, 1.0)
                if q is None:
                    break
            if q is None:
                continue
            for i, s in enumerate(q.solids()):
                if s.volume > 2.0 and s.distance_to(b.body) < 0.3:
                    kept.append((f"{n}_{i}" if i else n, c, s))
        b.extras = kept


# ------------------------------------------------------------------------------------------------ joining
PROBE_R, PROBE_D = 3.7, 7.5


def frame_of(blk, space):
    """4x4 from trailer coordinates into the coordinates the joint list of `space` is written in."""
    if space == "trailer":
        return np.eye(4)
    place = bb.placement(*[S.BLOCKS[blk][i] for i in (1, 2, 3)])
    return np.linalg.inv(place)


def nominal(name, space, mirror=False):
    if space == "trailer":
        lo, hi = bb.box_bounds(name)
    else:
        b = S.BLOCKS[name][1]
        lo, hi = np.array((b[0], b[2], b[4]), float), np.array((b[1], b[3], b[5]), float)
    if mirror:
        lo, hi = np.array((-hi[0], lo[1], lo[2])), np.array((-lo[0], hi[1], hi[2]))
    return lo, hi


def fits(body, p, n, bbox):
    probe = bb.tube(p, n, 0.35, PROBE_D, PROBE_R)
    pb = probe.bounding_box()
    if (pb.min.X < bbox.min.X - 0.4 or pb.max.X > bbox.max.X + 0.4 or pb.min.Y < bbox.min.Y - 0.4
            or pb.max.Y > bbox.max.Y + 0.4 or pb.min.Z < bbox.min.Z - 0.4 or pb.max.Z > bbox.max.Z + 0.4):
        return False
    q = probe & body
    return q is not None and sum(s.volume for s in q.solids()) > 0.93 * probe.volume


def join(blocks, table, space, log, want=2):
    pins = []
    log(f"cutting the {space} joints")
    for a, b, axis in table:
        self_join = b == "|"
        other = a if self_join else b
        la, ha = nominal(a, space)
        lb, hb = nominal(other, space, mirror=self_join)
        patch = FACES.get((space, a, other))
        if patch:
            plane, sa = patch[0], patch[1]
        elif abs(ha[axis] - lb[axis]) < 0.6:
            plane, sa = ha[axis], -1.0                        # a's material lies below the plane
        elif abs(la[axis] - hb[axis]) < 0.6:
            plane, sa = la[axis], 1.0
        else:
            log(f"  !! {a} - {other}: the blocks do not meet on axis {axis} ({la[axis]:.1f}..{ha[axis]:.1f} / "
                f"{lb[axis]:.1f}..{hb[axis]:.1f})")
            pins.append(dict(a=a, b=b, axis=axis, solids=[]))
            continue
        free = [k for k in range(3) if k != axis]
        lo = [max(la[k], lb[k]) + 4.2 for k in free]
        hi = [min(ha[k], hb[k]) - 4.2 for k in free]
        if patch:
            lo = [patch[2][0] + 4.2, patch[3][0] + 4.2]
            hi = [patch[2][1] - 4.2, patch[3][1] - 4.2]
        n_a = np.zeros(3)
        n_a[axis] = sa
        fa, fb = frame_of(a, space), frame_of(other, space)
        body_a = moved(blocks[a].body, fa)
        body_b = moved(blocks[other].body, fb)
        if self_join:
            body_b = mirrored(body_b)
        box_a, box_b = body_a.bounding_box(), body_b.bounding_box()
        found = []
        if hi[0] >= lo[0] and hi[1] >= lo[1]:
            us = np.arange(lo[0], hi[0] + 0.01, max(3.0, (hi[0] - lo[0]) / 9.0))
            vs = np.arange(lo[1], hi[1] + 0.01, max(3.0, (hi[1] - lo[1]) / 9.0))
            cands = [(u, v) for u in us for v in vs]
            # try the points furthest from the middle first, so that two pins end up well apart
            mid = np.array(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2))
            cands.sort(key=lambda c: -np.linalg.norm(np.array(c) - mid))
            for u, v in cands:
                p = np.zeros(3)
                p[axis], p[free[0]], p[free[1]] = plane, u, v
                if any(np.linalg.norm(p - q) < 16.0 for q in found):
                    continue
                if fits(body_a, p, n_a, box_a) and fits(body_b, p, -n_a, box_b):
                    found.append(p)
                if len(found) == (1 if self_join else want):
                    break
        entry = dict(a=a, b=b, axis=axis, solids=[])
        for p in found:
            tool_a = bb.socket_tool(p, n_a)
            blocks[a].cut(moved(tool_a, np.linalg.inv(fa)))
            if not self_join:
                tool_b = bb.socket_tool(p, -n_a)
                blocks[other].cut(moved(tool_b, np.linalg.inv(fb)))
                if not blocks[other].pair and blocks[a].pair:      # a middle block gets the mirror socket too
                    blocks[other].cut(moved(mirrored(tool_b), np.linalg.inv(fb)))
                if not blocks[a].pair and blocks[other].pair:
                    blocks[a].cut(moved(mirrored(tool_a), np.linalg.inv(fa)))
            pin = bb.pin_at(p, n_a)
            to_form = np.linalg.inv(fa) if space == "trailer" else blocks[a].to_arm @ np.linalg.inv(fa)
            q = moved(pin, to_form)
            entry["solids"].append((q, p, n_a, to_form))
            if (blocks[a].pair or blocks[other].pair) and not self_join:
                entry["solids"].append((mirrored(q), p, n_a, to_form))
        for n_, c_, ext in [(None, None, None)]:
            pass
        for blk in {a, other}:                                     # sockets go through the raised design too
            kept = []
            for n, c, q in blocks[blk].extras:
                for p in found:
                    f = frame_of(blk, space)
                    sign = n_a if blk == a else -n_a
                    q = solid(q - moved(bb.socket_tool(p, sign), np.linalg.inv(f)), 0.6)
                    if q is None:
                        break
                if q is not None:
                    kept.append((n, c, q))
            blocks[blk].extras = kept
        log(f"  {a:9s} - {b:9s} along {'xyz'[axis]}: {len(found)} pin place(s)")
        pins.append(entry)
    return pins


# ------------------------------------------------------------------------------------------------ the odd pieces
def special_parts(blocks, pins_t, pins_a, log, model_robot):
    out = {}
    # wheels
    wheel = bb.wheel_parts()
    for i, on_robot in enumerate(WHEEL_ON_ROBOT):
        t_centre = np.array((sum(S.WHEEL_X) / 2, S.WHEEL_Y[i], S.WHEEL_R))
        t_pose = rig.T(*t_centre)
        items = [(f"wheel{i}_{n}", c, moved(q, t_pose)) for n, c, q in wheel]
        # its pin and the socket in the beam
        p_t = t_centre + np.array((bb.WHEEL_PIN_AT, 0.0, 0.0))
        host_t = WHEEL_HOST[i]
        ok_t = bb_fit(blocks[host_t].body, p_t, (-1, 0, 0))
        blocks[host_t].cut(bb.socket_tool(p_t, (-1, 0, 0)))
        pin_t = bb.pin_at(p_t, (1, 0, 0))
        pins_t.append(dict(a=f"wheel{i}", b=host_t, axis=0, solids=[(q, p_t, None, None) for q in both(pin_t)], ok=ok_t))
        if on_robot is None:
            to_arm = blocks[host_t].to_arm                       # it travels with the beam
            pins_a.append(dict(a=f"wheel{i}", b=host_t + " (stays on)", axis=-1,
                               solids=[(q, p_t, None, None) for q in both(moved(pin_t, to_arm))], ok=ok_t))
            out[f"wheel{i}"] = dict(items=items, to_arm=to_arm, pair=True)
            log(f"  wheel{i}: stays in its socket in {host_t} in both forms; full walls {ok_t}")
            continue
        frame, centre, axle, host = on_robot
        ax = np.array(axle, float)
        centre = find_seat(blocks[host], host, centre, ax)
        spin = rig.R((0, 0, 1), 90.0) if axle == (0, 1, 0) else np.eye(4)
        a_pose = bb.FRAMES[frame] @ rig.T(*centre) @ spin
        out[f"wheel{i}"] = dict(items=items, to_arm=a_pose @ np.linalg.inv(t_pose), pair=True)
        p_f = np.array(centre, float) + ax * bb.WHEEL_PIN_AT
        to_frame = np.linalg.inv(bb.placement(*[S.BLOCKS[host][k] for k in (1, 2, 3)]))
        host_body = moved(blocks[host].body, to_frame)
        ok_a = bb_fit(host_body, p_f, -ax)
        blocks[host].cut(moved(bb.socket_tool(p_f, -ax), np.linalg.inv(to_frame)))
        pins_a.append(dict(a=f"wheel{i}", b=host, axis=-1,
                           solids=[(q, p_f, None, None) for q in both(moved(bb.pin_at(p_f, ax), bb.FRAMES[frame]))],
                           ok=ok_a))
        log(f"  wheel{i}: socket in {host_t} (trailer) fits {ok_t}; in {host} (robot) fits {ok_a}")
    # cannons
    t_pose, a_pose, heel_n = cannon_poses()
    parts = bb.cannon_parts()
    n = np.array(heel_n, float)
    heel_cut = None
    # slice the breech's lower back corner off along the heel plane
    big = ybox(-60, 60, -60, 60, 0.0, 80.0)
    m = np.eye(4)
    z = np.array((0.0, 0.0, 1.0))
    v = np.cross(z, n)
    m = rig.R(tuple(v / np.linalg.norm(v)), float(np.degrees(np.arccos(np.clip(n[2], -1, 1)))))
    heel_cut = moved(big, rig.T(*CANNON_HEEL) @ m)
    parts = [(nm, c, solid(q - heel_cut, 1.0)) for nm, c, q in parts]
    parts = [p for p in parts if p[2] is not None]
    heel_socket = bb.socket_tool(CANNON_HEEL, -n)
    roof_p = np.array((0.0, -12.0, 34.0))                       # under the shoe: the pin into the roof of the pack
    roof_socket = bb.socket_tool(roof_p, (0, 1, 0))
    cut_parts = []
    for nm, c, q in parts:
        q = solid(q - heel_socket - roof_socket, 1.0)
        if q is not None:
            cut_parts.append((nm, c, q))
    items = [(nm, c, moved(q, t_pose)) for nm, c, q in cut_parts]
    out["cannon"] = dict(items=items, to_arm=a_pose @ np.linalg.inv(t_pose), pair=True)
    pack = blocks["pack"]
    # trailer: down into the pack's outer face
    p_t = bb.rig.apply(t_pose, roof_p[None, :])[0]
    ok_t = bb_fit(pack.body, p_t, (0, 0, -1))
    for side in (1.0, -1.0):
        q = p_t * np.array((side, 1, 1))
        pack.cut(bb.socket_tool(q, (0, 0, -1)))
    pins_t.append(dict(a="cannon", b="pack", axis=2,
                       solids=[(q, p_t, None, None) for q in both(bb.pin_at(p_t, (0, 0, 1)))], ok=ok_t))
    # robot: heel down onto the top of the backpack
    p_a = bb.rig.apply(a_pose, CANNON_HEEL[None, :])[0]
    ok_a = bb_fit(moved(pack.body, pack.to_arm), p_a, (0, 0, -1))
    for side in (1.0, -1.0):
        q = p_a * np.array((side, 1, 1))
        pack.cut(moved(bb.socket_tool(q, (0, 0, -1)), np.linalg.inv(pack.to_arm)))
    pins_a.append(dict(a="cannon", b="pack", axis=2,
                       solids=[(q, p_a, None, None) for q in both(bb.pin_at(p_a, (0, 0, 1)))], ok=ok_a))
    log(f"  cannon sockets fit: trailer {ok_t}, robot {ok_a}")
    # the ankle: one long axle per foot, pushed in from the heel, is the roll hinge
    foot, stilt = blocks["foot"], blocks["stilt"]
    a = bb.ANKLE_COMB
    f_arm, s_arm = moved(foot.body, foot.to_arm), moved(stilt.body, stilt.to_arm)
    ok = bool(fits(f_arm, np.array((a[0], 9.9, a[2])), np.array((0.0, 1.0, 0.0)), f_arm.bounding_box())
              and fits(s_arm, np.array((a[0], 9.6, a[2])), np.array((0.0, -1.0, 0.0)), s_arm.bounding_box()))
    bore, axle = axle_tool(), axle_part()
    foot.cut(moved(bore, np.linalg.inv(foot.to_arm)))
    stilt.cut(moved(bore, np.linalg.inv(stilt.to_arm)))
    foot.extras = [(n, c, q) for n, c, q in ((n, c, solid(q - moved(bore, np.linalg.inv(foot.to_arm)), 0.6))
                                             for n, c, q in foot.extras) if q is not None]
    pins_a.append(dict(a="ankle axle", b="foot + stilt", axis=1, solids=[(q, a, None, None) for q in both(axle)], ok=ok))
    in_box = moved(axle, np.linalg.inv(foot.to_arm))
    out["axle"] = dict(items=[("axle", "W", in_box)], to_arm=None, pair=True, stored=True)
    log(f"  ankle axle: bore has full walls {ok}")
    out["robot_sockets"] = dict(items=[], to_arm=None, pair=False, report=robot_pins(model_robot, blocks, pins_a, log))
    out["drawbar"] = dict(items=drawbar_parts(blocks, pins_t, log), to_arm=None, pair=False)
    out["lid"] = dict(items=lid_parts(blocks, pins_t, log), to_arm=None, pair=False)
    return out


# the strip of roof between the two shin blocks (round 6).  The shins hug the robot's legs on the armour, so in the box
# they stop 16 mm either side of the middle and leave a 32 mm slot from the roof to the ground.  The lid closes the roof
# part of it: one middle block, pinned sideways into both shins like the backpack is pinned to the pylons.
LID_Y, LID_Z = (242.0, 366.0), (138.0, S.TOP)
LID_HALF = 16.0


def lid_parts(blocks, pins_t, log):
    hw = LID_HALF - INSET
    y0, y1, z0, z1 = LID_Y[0] + INSET, LID_Y[1] - INSET, LID_Z[0] + INSET, LID_Z[1] - INSET
    body = ybox(-hw, hw, y0, y1, z0, z1, 0.8)
    lo, hi = np.array((0.0, LID_Y[0], LID_Z[0])), np.array((LID_HALF, LID_Y[1], LID_Z[1]))
    right = solid(body & ybox(0.0, 400, -60, 500, -20, 300))
    left = solid(body & ybox(-400, 0.0, -60, 500, -20, 300))
    r_body, r_extra = br_skin.decorate(right, lo, hi, "lid")
    l_body, l_extra = br_skin.decorate(mirrored(left), lo, hi, "lidm")
    body = solid(r_body + mirrored(l_body))
    extras = r_extra + [(n, c, mirrored(q)) for n, c, q in l_extra]
    shin = blocks["shin"]
    sbox = shin.body.bounding_box()
    found = []
    spots = [(y, z) for y in (272.0, 336.0, 304.0, 288.0, 320.0, 256.0, 352.0) for z in (157.0, 148.0, 166.0)]
    for y, z in spots:
        p = np.array((LID_HALF, y, z))
        if any(np.linalg.norm(p - q) < 24.0 for q in found):
            continue
        if fits(shin.body, p, np.array((1.0, 0.0, 0.0)), sbox) and fits(body, p, np.array((-1.0, 0.0, 0.0)), body.bounding_box()):
            found.append(p)
        if len(found) == 2:
            break
    entry = dict(a="lid", b="shin", axis=0, solids=[])
    for p in found:
        shin.cut(bb.socket_tool(p, (1.0, 0.0, 0.0)))
        tool = bb.socket_tool(p, (-1.0, 0.0, 0.0))
        body = body - tool - mirrored(tool)
        pin = bb.pin_at(p, (1.0, 0.0, 0.0))
        entry["solids"] += [(pin, p, None, None), (mirrored(pin), p, None, None)]
        shin.extras = [(n, c, q) for n, c, q in ((n, c, solid(q - bb.socket_tool(p, (1.0, 0.0, 0.0)), 0.6))
                                                 for n, c, q in shin.extras) if q is not None]
        extras = [(n, c, q) for n, c, q in ((n, c, solid(q - tool - mirrored(tool), 0.6)) for n, c, q in extras) if q is not None]
    entry["ok"] = len(found) == 2
    pins_t.append(entry)
    log(f"  lid: {len(found)} pin place(s) into each shin; roof strip y {LID_Y[0]:.0f}..{LID_Y[1]:.0f} closed")
    return [("lid", "B", bb.keep_big(body))] + [(n, c, q) for n, c, q in extras]


def axle_tool():
    a = bb.ANKLE_COMB
    o, y = (a[0], 0.0, a[2]), (0.0, 1.0, 0.0)
    return (bb.tube(o, y, -19.6, 58.0, 3.12) + bb.tube(o, y, 51.3, 58.0, 4.75) + bb.tube(o, y, -17.0, -15.0, 3.5))


def axle_part():
    a = bb.ANKLE_COMB
    o, y = (a[0], 0.0, a[2]), (0.0, 1.0, 0.0)
    q = bb.tube(o, y, -18.8, 51.8, 2.95) + bb.tube(o, y, 51.5, 55.4, 4.6) + bb.tube(o, y, -16.6, -15.4, 3.35)
    q = q - ybox(a[0] - 0.6, a[0] + 0.6, -25.0, -9.0, a[2] - 6, a[2] + 6)
    q = q - ybox(a[0] - 4, a[0] + 4, 54.0, 60.0, a[2] - 0.7, a[2] + 0.7)      # a coin slot to pull it out
    return solid(q)


# where the armour pins onto the robot itself: (block, frame, point in that frame, direction INTO the robot,
#  how far to look, spots to try: offsets in the two other axes)
ROBOT_PINS = [
    ("stilt", "body", (66.0, 0.0, 94.0), (0, 0, 1), 12.0,
     [(x, y) for x in (0, 6, -6, 12, -12, 18) for y in (0, 8, -8, 16, -16, 24, -24)]),
    ("vent", "body", (22.0, -56.0, 340.0), (0, 1, 0), 24.0,
     [(x, z) for x in (0, 4, -4, 8, -8, 12) for z in (0, -6, 6, -12, 12, -18, -24, -30)]),
    ("pack", "body", (14.0, 46.0, 350.0), (0, -1, 0), 24.0,
     [(x, z) for x in (0, 6, -6, 12, 18) for z in (0, -8, 8, -16, 16, -24, 24, -32, -40)]),
    ("forearm", "body", (104.0, 0.0, 296.0), (-1, 0, 0), 30.0,
     [(y, z) for y in (0, -7, 7, -13, 13) for z in (0, -8, 8, -16, 16, -24, 24)]),
]


def inside(parts, point):
    from build123d import Vector
    v = Vector(*point)
    for q, b in parts:
        if not (b.min.X <= point[0] <= b.max.X and b.min.Y <= point[1] <= b.max.Y and b.min.Z <= point[2] <= b.max.Z):
            continue
        for s in q.solids():
            if s.is_inside(v):
                return True
    return False


def surface(parts, start, d, span, step=0.25):
    for k in range(int(span / step) + 1):
        if inside(parts, start + d * (k * step)):
            return start + d * (k * step)
    return None


def solid_share(parts, p, d, r=3.0, deep=6.6):
    """How much of a socket's neighbourhood is robot (sampled)."""
    u = np.cross(d, (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    hit = n = 0
    for s in np.linspace(0.8, deep, 5):
        for ang in range(0, 360, 45):
            q = p + d * s + (u * np.cos(np.radians(ang)) + v * np.sin(np.radians(ang))) * r
            hit += inside(parts, q)
            n += 1
    return hit / n


def robot_pins(robot, blocks, pins_a, log):
    """Pin the armour to the robot with the same standard pin; cut the matching sockets into the robot."""
    lift = rig.T(0.0, 0.0, bb.LIFT)
    parts = [moved(p, lift) for _, _, _, p in robot]
    parts = [(q, q.bounding_box()) for q in parts]
    report, tools = [], []
    for name, frame, point, into, span, spots in ROBOT_PINS:
        blk = blocks[name]
        f = bb.FRAMES[frame]
        d = f[:3, :3] @ np.array(into, float)
        free = [k for k in range(3) if into[k] == 0]
        body = moved(blk.body, blk.to_arm)
        bparts = [(body, body.bounding_box())]
        best = None
        for off in spots:
            pt = np.array(point, float)
            pt[free[0]] += off[0]
            pt[free[1]] += off[1]
            start = bb.rig.apply(f, pt[None, :])[0]
            if name == "stilt":
                start = start - d * 3.0
            skin = surface(parts, start, d, span)
            if skin is None:
                continue
            back = surface(bparts, skin, -d, 6.0)                  # the block's face, looking back from the robot
            if back is None:
                continue
            gap = float(np.linalg.norm(skin - back))
            if gap > 2.2:
                continue
            p = (skin + back) / 2.0
            if not fits(body, p, -d, body.bounding_box()):
                continue
            share = solid_share(parts, skin, d)
            score = share - gap * 0.05
            if best is None or score > best[0]:
                best = (score, p, skin, gap, share)
            if share > 0.97 and gap < 1.2:
                break
        if best is None:
            log(f"  robot pin {name}: no good spot")
            report.append((name, None, None))
            continue
        _, p, skin, gap, share = best
        mine = bb.socket_tool(p, -d)
        blk.cut(moved(mine, np.linalg.inv(blk.to_arm)))
        theirs = bb.socket_tool(p, d)
        if not blk.pair:
            blk.cut(moved(mirrored(mine), np.linalg.inv(blk.to_arm)))
        tools += [theirs, mirrored(theirs)]
        pins_a.append(dict(a=name, b="robot", axis=-1, solids=[(q, p, None, None) for q in both(bb.pin_at(p, d))],
                           ok=bool(share > 0.7)))
        log(f"  robot pin {name:8s}: gap {gap:.1f} mm, robot fills {100 * share:.0f} % round the socket, at "
            f"({p[0]:.0f}, {p[1]:.0f}, {p[2]:.0f})")
        report.append((name, round(gap, 2), round(share, 2)))
    # cut the sockets into the robot pieces (given in the robot's own coordinates)
    down = rig.T(0.0, 0.0, -bb.LIFT)
    holed = []
    for tool in tools:
        t = moved(tool, down)
        tb = t.bounding_box()
        for i, (n, b, s, q) in enumerate(robot):
            qb = q.bounding_box()
            if (tb.max.X < qb.min.X or tb.min.X > qb.max.X or tb.max.Y < qb.min.Y or tb.min.Y > qb.max.Y
                    or tb.max.Z < qb.min.Z or tb.min.Z > qb.max.Z):
                continue
            cut = solid(q - t, 0.5)
            if cut is not None and cut.volume < q.volume - 0.05:
                robot[i] = (n, b, s, cut)
                holed.append(n)
    log(f"  robot pieces that get a socket: {', '.join(sorted(set(holed)))}")
    return dict(pins=report, holed=sorted(set(holed)))


def find_seat(blk, host, centre, ax):
    to_frame = np.linalg.inv(bb.placement(*[S.BLOCKS[host][k] for k in (1, 2, 3)]))
    body = moved(blk.body, to_frame)
    offsets = sorted(((dy, dz) for dy in range(-16, 17, 4) for dz in range(-24, 25, 4)), key=lambda o: np.hypot(*o))
    for dy, dz in offsets:
        c = np.array(centre, float) + np.array((0.0, dy, dz))
        if bb_fit(body, c + ax * bb.WHEEL_PIN_AT, -ax):
            return tuple(c)
    return centre


def bb_fit(body, p, n):
    return bool(fits(body, np.array(p, float), np.array(n, float), body.bounding_box()))


def both(q):
    return [q, mirrored(q)]


NOSE_Y = 143.0                                       # the nose is this far behind the kingpin


ARCH_RISE = 12.0                                     # how far the tongue lifts above its two ends at the middle


def arch_z(y, y_pin):
    """Centre height of the tongue at y: 127 at the kingpin eye, 129 at the nose, lifted in a gentle parabola."""
    t = (y - y_pin) / (-7.0 - y_pin)
    return 127.0 + 2.0 * t + ARCH_RISE * 4.0 * t * (1.0 - t)


def drawbar_parts(blocks, pins_t, log):
    """A tongue from the fifth wheel to the nose, arched over the gap and down onto the truck's back.
    Two standard pins into the chest vents."""
    y_pin = -NOSE_Y
    ys = [y_pin + (-7.0 - y_pin) * i / 24 for i in range(25)]
    top = [(y, arch_z(y, y_pin) + 6.0) for y in ys]
    low = [(y, arch_z(y, y_pin) - 6.0) for y in ys]
    bar = kit.prism_x(top + low[::-1], -9.0, 9.0)
    plate = ybox(-16.0, 16.0, -8.0, -0.15, 120.5, 146.0, 1.8)
    eye = bb.tube((0, y_pin, 0), (0, 0, 1), 121.0, 133.0, 12.0)
    gusset = ybox(-13.0, 13.0, -30.0, -6.0, 121.0, 137.0, 6.0)
    # a raised centre rib along the top, and a bolt head over each end of it
    rib_ys = ys[3:-3]
    rib = kit.prism_x([(y, arch_z(y, y_pin) + 5.8) for y in rib_ys] + [(y, arch_z(y, y_pin) + 7.2) for y in rib_ys[::-1]],
                      -3.0, 3.0)
    body = bar + plate + eye + gusset + rib
    # a groove along each flank, just under the top edge, and four bolt heads on each flank
    g_ys = ys[2:-2]
    groove = [(y, arch_z(y, y_pin) + 2.6) for y in g_ys] + [(y, arch_z(y, y_pin) + 3.8) for y in g_ys[::-1]]
    for x0, x1 in ((8.2, 9.5), (-9.5, -8.2)):
        body = body - kit.prism_x(groove, x0, x1)
    for k in range(5):
        y = y_pin + 22.0 + 24.0 * k
        for sx in (1, -1):
            body = body + bb.tube((0.0, y, arch_z(y, y_pin) - 1.6), (1, 0, 0), sx * 8.9, sx * 10.0, 2.0)
    found = []
    for x in (9.5, -9.5):
        p = np.array((x, 0.0, 133.0))
        if x > 0:
            ok = bb_fit(blocks["vent"].body, p, (0, 1, 0))
            blocks["vent"].cut(bb.socket_tool(p, (0, 1, 0)) + mirrored(bb.socket_tool(-p * np.array((1, -1, -1)), (0, 1, 0))))
        body = body - bb.socket_tool(p, (0, -1, 0))
        found.append((bb.pin_at(p, (0, 1, 0)), p, None, None))
    pins_t.append(dict(a="drawbar", b="vent", axis=1, solids=found, ok=ok))
    log(f"  drawbar sockets fit the vents: {ok}")
    pin = bb.tube((0, y_pin, 0), (0, 0, 1), 112.7, 122.0, 3.9) + bb.tube((0, y_pin, 0), (0, 0, 1), 132.0, 136.0, 6.4)
    return [("drawbar", "K", solid(body)), ("kingpin", "G", solid(pin - body))]


# ------------------------------------------------------------------------------------------------ the two forms
def trailer_items(model, pins=True):
    """{group: [(name, colour, solid)]} in box coordinates."""
    out = {}
    for name, b in model["blocks"].items():
        out[f"{name}_R" if b.pair else name] = b.items()
        if b.pair:
            out[f"{name}_L"] = [(n + "_L", c, mirrored(q)) for n, c, q in b.items()]
    for key, s in model["special"].items():
        if not s["items"]:
            continue
        out[f"{key}_R" if s["pair"] else key] = s["items"]
        if s["pair"]:
            out[f"{key}_L"] = [(n + "_L", c, mirrored(q)) for n, c, q in s["items"]]
    if pins:
        out["pins"] = [(f"tpin{i}_{k}", "W", q) for i, e in enumerate(model["pins_trailer"])
                       for k, (q, *_) in enumerate(e["solids"])]
    return out


def armoured_items(model, pins=True):
    out = {}
    for name, b in model["blocks"].items():
        right = [(n, c, moved(q, b.to_arm)) for n, c, q in b.items()]
        out[f"{name}_R" if b.pair else name] = right
        if b.pair:
            out[f"{name}_L"] = [(n + "_L", c, mirrored(q)) for n, c, q in right]
    for key, s in model["special"].items():
        if s["to_arm"] is None:
            continue
        right = [(n, c, moved(q, s["to_arm"])) for n, c, q in s["items"]]
        out[f"{key}_R" if s["pair"] else key] = right
        if s["pair"]:
            out[f"{key}_L"] = [(n + "_L", c, mirrored(q)) for n, c, q in right]
    # the blade's raised roof trim would touch the rear wheels in this form: let the trim give way to them
    tyres = [q for k in ("wheel1_R", "wheel2_R", "wheel1_L", "wheel2_L") for n, c, q in out.get(k, ()) if n.endswith(("tyre", "rim"))
             or n.endswith(("tyre_L", "rim_L"))]
    kept = []
    for n, c, q in out.get("blade", ()):
        if n.startswith(("blade_roof", "bladem_roof")):
            for t in tyres:
                a, b = q.bounding_box(), t.bounding_box()
                if (a.max.X < b.min.X or a.min.X > b.max.X or a.max.Y < b.min.Y or a.min.Y > b.max.Y
                        or a.max.Z < b.min.Z or a.min.Z > b.max.Z):
                    continue
                q = q - t
                if q is None or not q.solids():
                    break
            if q is None or not q.solids():
                continue
        kept.append((n, c, q))
    if "blade" in out:
        out["blade"] = kept
    if pins:
        out["pins"] = [(f"apin{i}_{k}", "W", q) for i, e in enumerate(model["pins_robot"])
                       for k, (q, *_) in enumerate(e["solids"])]
    return out
