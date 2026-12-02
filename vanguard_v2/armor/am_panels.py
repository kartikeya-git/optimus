"""
TRAILER SKIN as flat panels, and the same panels stacked on the backpack in the armoured form.  Trailer frame.

Nine flat panels close the trailer into one box: three along each side (nose, upper tail, skirt), two roof halves over
the boots and a tail door between the soles.  Each side is ONE design from nose to tail, cut into the three panels, so
its lines run straight across the seams.

JOINT: every panel is perfectly flat inside and has two pin holes 64 mm apart.
  trailer    each hole takes a snap push pin; its thick shank is the spacer down to the part underneath (nothing on it is
             wider than the hole, so it can go in from outside) and the step at its end stops it there.
  armoured   all nine lie on top of each other on the backpack, holes in line, held by two long pins ("the back stack").
The nose and upper-tail panels also hook together with two flat dovetails.
"""
import numpy as np

import kit
from am_base import cyl_between, solid, ybox

T_PLATE, RELIEF = 1.4, 1.2                    # thin: nine of these hang on the back and print almost solid
IN = 117.4                                    # sides: inner face; outer face; top of the raised detail
OUT, PROUD = IN + T_PLATE, IN + T_PLATE + RELIEF
ROOF_IN = 219.0
TAIL_IN = 725.4
HOLE, BORE_R, HEAD_R, SHANK = 3.15, 4.6, 4.4, 3.0
SPACING = 64.0

WHEEL_Y = (573.1, 616.0, 658.9)

# ------------------------------------------------------------------------------------------------ outlines
SIDE_OUTLINE = {
    # the front panel reaches down OUTSIDE the truck: behind its nose the truck is never wider than 184 mm
    "nose": [(252.0, 100.0), (282.0, 70.0), (487.9, 70.0), (487.9, 222.0), (270.0, 222.0), (252.0, 204.0)],
    "upper": [(488.1, 122.0), (724.0, 122.0), (724.0, 206.0), (708.0, 222.0), (488.1, 222.0)],
    "skirt": [(488.1, 121.85), (724.0, 121.85), (724.0, 48.0), (708.0, 30.0), (530.0, 30.0), (488.1, 70.0)],
}
TABS = ((134.0, 150.0), (190.0, 204.0))       # dovetails of the upper panel into the nose panel: (z0, z1) at the tip


def tab(z0, z1, grow=0.0):
    return [(488.4, z0 + 2.5 - grow), (480.0 - grow, z0 - grow), (480.0 - grow, z1 + grow), (488.4, z1 - 2.5 + grow)]


# ------------------------------------------------------------------------------------------------ the side design (y, z)
# (name, colour, outline, height above the plate)
SIDE_RELIEF = [
    ("cap_rail", "G", [(262, 212), (270, 209), (430, 209), (444, 213), (714, 213), (718, 216), (712, 219.4),
                       (268, 219.4)], 1.2),
    ("stripe", "K", [(250, 178), (296, 178), (322, 194), (706, 194), (726, 180), (726, 190), (710, 206), (318, 206),
                     (292, 190), (250, 190)], 1.2),
    # the broad band: one line from nose to tail - low along the front, stepping down to run over the wheels
    ("broad_band", "G", [(250, 116), (296, 116), (310, 106), (456, 106), (468, 100), (530, 50), (702, 50), (716, 63),
                         (726, 63), (726, 87), (709, 87), (691, 68), (545, 68), (478, 124), (464, 130), (318, 130),
                         (304, 138), (250, 138)], 1.2),
    ("rocker", "G", [(278, 72), (448, 72), (462, 80), (487, 80), (487, 86), (458, 86), (444, 78), (278, 78)], 1.2),
    ("rocker_box", "G", [(312, 80), (398, 80), (406, 88), (406, 98), (320, 98), (312, 90)], 0.8),
    ("vent_frame", "G", [(262, 152), (292, 152), (298, 158), (298, 175), (262, 175)], 1.2),
    ("plate_mid", "G", [(384, 142), (446, 142), (461, 158), (461, 188), (399, 188), (384, 173)], 0.8),
    ("plate_mid_cap", "W", [(402, 177), (452, 177), (452, 184), (409, 184)], 1.2),
    ("field_vent", "G", [(496, 140), (515, 140), (515, 188), (496, 188)], 1.2),
    ("shield", "G", [(610, 138), (624, 126), (698, 126), (710, 138), (710, 188), (622, 188), (610, 176)], 0.8),
    ("emblem", "W", [(650, 182), (668, 182), (676, 168), (659, 134), (642, 168)], 1.2),
    ("shield_bar", "W", [(686, 132), (702, 132), (702, 137), (686, 137)], 1.2),
    ("flank_bar0", "G", [(540, 126), (546, 126), (568, 156), (562, 156)], 1.2),
    ("flank_bar1", "G", [(554, 126), (560, 126), (582, 156), (576, 156)], 1.2),
    ("flank_bar2", "G", [(568, 126), (574, 126), (596, 156), (590, 156)], 1.2),
    ("chin", "G", [(489, 73), (489, 82), (531, 42), (544, 33), (533, 33), (527, 37)], 0.8),
    ("rear_foot", "G", [(682, 33), (704, 33), (718, 47), (682, 47)], 0.8),
    ("skirt_plate", "G", [(556, 100), (604, 100), (612, 108), (700, 108), (708, 100), (708, 94), (556, 94)], 0.8),
]
# cuts through the raised detail (and 0.6 into the plate): vent slots, the emblem's face, panel lines
SIDE_CUTS = (
    [[(266, 155 + 5 * k), (294, 155 + 5 * k), (294, 157.2 + 5 * k), (266, 157.2 + 5 * k)] for k in range(4)]
    + [[(498.5, 145 + 7 * k), (512.5, 145 + 7 * k), (512.5, 148.4 + 7 * k), (498.5, 148.4 + 7 * k)] for k in range(6)]
    + [[(324 + 14 * k, 83), (330 + 14 * k, 83), (336 + 14 * k, 95), (330 + 14 * k, 95)] for k in range(5)]
    + [[(401 + 12 * k, 158), (406 + 12 * k, 158), (414 + 12 * k, 173), (409 + 12 * k, 173)] for k in range(3)]
    + [[(652, 177), (666, 177), (670, 168), (659, 146), (648, 168)]]
)
SIDE_LINES = (
    [(462, 142), (463.2, 142), (463.2, 192), (462, 192)],
    [(366, 132), (367.2, 132), (367.2, 192), (366, 192)],
    [(604, 124), (605.2, 124), (605.2, 192), (604, 192)],
    [(318, 150), (360, 150), (368, 158), (368, 159.2), (359.5, 151.2), (318, 151.2)],
    [(630, 76), (700, 76), (700, 77.2), (630, 77.2)],
    [(566, 112), (704, 112), (704, 113.2), (566, 113.2)],
)
# lamp slots: recessed inserts in a second colour (name of the band they sit in, y0, y1, z0, z1)
SIDE_LAMPS = (("stripe", 346, 436, 197.6, 202.4), ("stripe", 622, 688, 197.6, 202.4), ("broad_band", 360, 420, 113, 123),
              ("broad_band", 606, 652, 55, 63), ("rear_foot", 686, 700, 36, 43), ("cap_rail", 540, 566, 214.4, 217.6),
              ("rocker_box", 372, 398, 85, 93))

# ------------------------------------------------------------------------------------------------ pins
# panel -> [(position, z of the seat it snaps into, host module, host groups)]   position: (y, z) on the sides,
# (x, y) on the roof, (x, z) on the tail door.  The first two of every panel are 64 mm apart and are the ones the back
# stack uses; "seat" is the face on the part underneath that the pin's collar stops against.
PINS = {
    "nose": [((308.0, 152.0), 115.0, "wing", ("main",)), ((372.0, 152.0), 111.6, "wing", ("main",))],
    "upper": [((528.0, 168.0), 97.7, "leg", ("front",)), ((592.0, 168.0), 100.4, "leg", ("front",))],
    "skirt": [((524.0, 80.0), 100.9, "leg", ("rear",)), ((588.0, 80.0), 99.5, "leg", ("rear",))],
    "roof": [((55.0, 540.0), 194.5, "leg", ("front",)), ((55.0, 604.0), 205.0, "leg", ("front",))],
}
TAIL_STACK = ((0.0, 168.0), (0.0, 104.0))                    # the tail door's two stack holes (open on the trailer)
TAIL_PINS = [((40.0, 130.0), 724.7, "leg", ("foot",)), ((-40.0, 130.0), 724.7, "leg", ("foot",))]


def pin_solid(outer, inward, length_to_inner, seat_gap, shank=SHANK, tip=2.1, reach=4.0):
    """A snap push pin.  outer: the point on the panel's plate face under the head.  inward: unit vector into the model.
    length_to_inner: plate (or stack) thickness; seat_gap: from the panel's inner face down to the seat.  Everything
    below the head must pass through the panel's hole."""
    o, d = np.array(outer, float), np.array(inward, float)
    at = lambda s: tuple(o + d * s)  # noqa: E731
    head = cyl_between(at(-RELIEF), at(0.0), HEAD_R) - cyl_between(at(-RELIEF - 1.0), at(-RELIEF + 0.6), 1.7)
    end = length_to_inner + seat_gap
    body = head + cyl_between(at(-0.2), at(end), shank)
    nose = cyl_between(at(end - 0.2), at(end + reach), tip) + cyl_between(at(end + reach - 1.5), at(end + reach - 0.8), tip + 0.3)
    side = np.cross(d, (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0))
    side /= np.linalg.norm(side)
    corners = [o + d * s + side * w for s in (end + 0.6, end + reach + 1.0) for w in (-0.45, 0.45)]
    lo, hi = np.min(corners, axis=0), np.max(corners, axis=0)
    for i in range(3):
        if abs(side[i]) < 0.5 and abs(d[i]) < 0.5:
            lo[i], hi[i] = o[i] - tip - 1.0, o[i] + tip + 1.0
    return solid(body + nose - ybox(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))


def socket_tool(inner, inward, seat_gap, tip=2.1, reach=4.0):
    """What the part underneath loses: a flat spot face where the pin's step stops, the hole and the groove for the ridge."""
    o, d = np.array(inner, float), np.array(inward, float)
    at = lambda s: tuple(o + d * s)  # noqa: E731
    tool = cyl_between(at(seat_gap), at(seat_gap + reach + 0.5), tip + 0.15) \
        + cyl_between(at(seat_gap + reach - 1.7), at(seat_gap + reach - 0.5), tip + 0.45)
    if seat_gap > 0.9:
        tool = tool + cyl_between(at(-0.3), at(seat_gap), SHANK + 0.2)
    return tool


# ------------------------------------------------------------------------------------------------ panels
def sheet_with_detail(extrude, outline, relief, cuts, lines, lamps, holes, base_colour="W", extra=None, extra_cut=None):
    """extrude(poly, h0, h1) makes a prism between heights h0..h1 above the panel's inner face.  holes: tools through."""
    plate = extrude(outline, 0.0, T_PLATE)
    if extra:
        for poly in extra:
            plate = plate + extrude(poly, 0.0, T_PLATE)
    full = extrude(outline, -1.0, PROUD)
    if extra:
        for poly in extra:
            full = full + extrude(poly, -1.0, PROUD)
    if extra_cut:
        for poly in extra_cut:
            plate = plate - extrude(poly, -2.0, PROUD + 2)
            full = full - extrude(poly, -2.0, PROUD + 2)
    for poly in list(cuts) + list(lines):
        plate = plate - extrude(poly, T_PLATE - 0.6, T_PLATE + 3.0)
    drill = None
    for through, bore in holes:
        drill = through + bore if drill is None else drill + through + bore
    plate = solid(plate - drill, 4.0)
    out = [("plate", base_colour, plate)]
    inserts = []
    for name, colour, poly, h in relief:
        band = extrude(poly, T_PLATE - 0.2, T_PLATE + h) & full
        if band is None or not band.solids():
            continue
        for cut in cuts:
            band = band - extrude(cut, T_PLATE - 0.6, T_PLATE + 3.0)
        for k, (host, a0, a1, b0, b1) in enumerate(lamps):
            if host != name:
                continue
            slot = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
            lit = [(a0 + 0.3, b0 + 0.3), (a1 - 0.3, b0 + 0.3), (a1 - 0.3, b1 - 0.3), (a0 + 0.3, b1 - 0.3)]
            glass = extrude(lit, T_PLATE - 0.2, T_PLATE + h - 0.4) & full
            if glass is None or not glass.solids():
                continue
            band = band - extrude(slot, T_PLATE - 0.05, T_PLATE + 3.0)
            ins = solid(glass - drill, 4.0)
            if ins is not None:
                inserts.append((f"lamp_{name}{k}", "K", ins))
        q = solid(band - drill, 4.0)
        if q is not None:
            out.append((name, colour, q))
    return out + inserts


def side_holes(panel):
    holes = []
    for (y, z), seat, host, groups in PINS[panel]:
        holes.append((cyl_between((IN - 2.0, y, z), (PROUD + 2.0, y, z), HOLE),
                      cyl_between((OUT, y, z), (PROUD + 2.0, y, z), BORE_R)))
    return holes


def side_panel(panel):
    """[(name, colour, solid)] of one panel of the +X side."""
    ex = lambda poly, h0, h1: kit.prism_x(poly, IN + h0, IN + h1)  # noqa: E731
    holes = side_holes(panel)
    relief = list(SIDE_RELIEF)
    extra = [tab(*t) for t in TABS] if panel == "upper" else None
    extra_cut = [tab(t[0], t[1], 0.2) for t in TABS] if panel == "nose" else None
    cuts = list(SIDE_CUTS)
    if panel == "skirt":
        for y in WHEEL_Y:
            ring = lambda r, h0, h1: cyl_between((IN + h0, y, 18.0), (IN + h1, y, 18.0), r)  # noqa: E731,B023
            holes.append((ring(22.0, -2.0, PROUD - IN + 2.0), ring(22.0, -2.0, PROUD - IN + 2.0)))
    items = sheet_with_detail(ex, SIDE_OUTLINE[panel], relief, cuts, SIDE_LINES, SIDE_LAMPS, holes, "W", extra, extra_cut)
    if panel == "skirt":
        clip = ex(SIDE_OUTLINE[panel], -1.0, PROUD - IN)
        for k, y in enumerate(WHEEL_Y):
            lip = (cyl_between((OUT - 0.2, y, 18.0), (PROUD - 0.3, y, 18.0), 23.6)
                   - cyl_between((OUT - 3.0, y, 18.0), (PROUD + 3.0, y, 18.0), 22.0)) & clip
            items.append((f"arch_lip{k}", "G", solid(lip, 2.0)))
    return items


# ---- the roof half over a boot (+X), drawn in plan (x, y) and symmetric about the pin line
ROOF_OUTLINE = [(0.2, 482.0), (117.2, 482.0), (117.2, 664.0), (107.0, 674.0), (12.0, 674.0), (0.2, 662.0)]


def mirror_x(poly, c=55.0):
    return [(2 * c - x, y) for x, y in poly][::-1]


ROOF_RELIEF = [
    ("edge_rail", "G", [(108.5, 486), (116, 486), (116, 662), (112, 666), (108.5, 662)], 1.2),
    ("inner_rail", "G", [(1.4, 486), (9, 486), (9, 660), (5, 664), (1.4, 660)], 1.2),
    ("roof_plate", "G", [(25, 492), (85, 492), (91, 500), (91, 636), (71, 668), (39, 668), (19, 636), (19, 500)], 0.8),
    ("roof_nose", "W", [(40, 644), (70, 644), (63, 662), (47, 662)], 1.2),
    ("spar_a", "G", [(11, 500), (16, 500), (16, 620), (11, 628)], 1.2),
    ("spar_b", "G", mirror_x([(11, 500), (16, 500), (16, 620), (11, 628)]), 1.2),
    ("head_bar", "G", [(26, 486), (84, 486), (84, 490.5), (26, 490.5)], 1.2),
]
ROOF_CUTS = ([[(31, 506 + 6 * k), (79, 506 + 6 * k), (79, 509 + 6 * k), (31, 509 + 6 * k)] for k in range(4)]
             + [[(31 + 8 * k, 560), (35 + 8 * k, 560), (35 + 8 * k, 584), (31 + 8 * k, 584)] for k in (0, 1)]
             + [mirror_x([(31 + 8 * k, 560), (35 + 8 * k, 560), (35 + 8 * k, 584), (31 + 8 * k, 584)]) for k in (0, 1)])
ROOF_LINES = ([(22, 551), (88, 551), (88, 552.2), (22, 552.2)], [(22, 592.4), (88, 592.4), (88, 593.6), (22, 593.6)])
ROOF_LAMPS = (("roof_plate", 50, 60, 618, 640),)


def roof_panel():
    ex = lambda poly, h0, h1: kit.prism_z(poly, ROOF_IN + h0, ROOF_IN + h1)  # noqa: E731
    holes = [(cyl_between((x, y, ROOF_IN - 2), (x, y, ROOF_IN + 6), HOLE),
              cyl_between((x, y, ROOF_IN + T_PLATE), (x, y, ROOF_IN + 6), BORE_R)) for (x, y), *_ in PINS["roof"]]
    return sheet_with_detail(ex, ROOF_OUTLINE, ROOF_RELIEF, ROOF_CUTS, ROOF_LINES, ROOF_LAMPS, holes, "W")


# ---- the tail door between the soles, drawn from behind (x, z)
TAIL_OUTLINE = [(-50.0, 54.0), (-36.0, 40.0), (36.0, 40.0), (50.0, 54.0), (50.0, 208.0), (42.0, 216.0), (-42.0, 216.0),
                (-50.0, 208.0)]
TAIL_RELIEF = [
    ("tail_spine", "G", [(-14, 56), (14, 56), (22, 70), (22, 192), (12, 204), (-12, 204), (-22, 192), (-22, 70)], 0.8),
    ("tail_brow", "W", [(-36, 196), (-18, 196), (-12, 207), (12, 207), (18, 196), (36, 196), (36, 212), (-36, 212)], 1.2),
    ("tail_bumper", "G", [(-34, 43), (34, 43), (44, 53), (-44, 53)], 1.2),
    ("tail_wing_r", "G", [(26, 62), (46, 62), (46, 116), (26, 100)], 1.2),
    ("tail_wing_l", "G", [(-46, 62), (-26, 62), (-26, 100), (-46, 116)], 1.2),
]
TAIL_CUTS = ([[(-10, 116 + 9 * k), (10, 116 + 9 * k), (10, 121 + 9 * k), (-10, 121 + 9 * k)] for k in range(5)]
             + [[(s * 28, 150 + 8 * k), (s * 45, 150 + 8 * k), (s * 45, 153.4 + 8 * k), (s * 28, 153.4 + 8 * k)]
                for s in (1, -1) for k in range(5)]
             + [[(s * 30, 70 + 8 * k), (s * 43, 70 + 8 * k), (s * 43, 73 + 8 * k), (s * 30, 73 + 8 * k)]
                for s in (1, -1) for k in range(4)])


def tail_panel():
    ex = lambda poly, h0, h1: kit.prism_y(poly, TAIL_IN + h0, TAIL_IN + h1)  # noqa: E731
    holes = [(cyl_between((x, TAIL_IN - 2, z), (x, TAIL_IN + 6, z), HOLE),
              cyl_between((x, TAIL_IN + T_PLATE, z), (x, TAIL_IN + 6, z), BORE_R))
             for x, z in list(TAIL_STACK) + [p for p, *_ in TAIL_PINS]]
    items = sheet_with_detail(ex, TAIL_OUTLINE, TAIL_RELIEF, TAIL_CUTS, (), (), holes, "W")
    for k in range(5):                                                       # the lamp ladder, set into its slots
        z = 116 + 9 * k
        items.append((f"tail_lamp{k}", "K", ybox(-9.7, 9.7, TAIL_IN + T_PLATE - 0.7, TAIL_IN + T_PLATE + 0.2,
                                                 z + 0.3, z + 4.7, 0.2)))
    return items


# ------------------------------------------------------------------------------------------------ where they are
def frame(origin, along, normal):
    """4x4 of a panel's own frame: along = hole 1 -> hole 2, normal = out of the detailed face."""
    u, n = np.array(along, float), np.array(normal, float)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = u, np.cross(n, u), n, origin
    return m


def trailer_frames():
    out = {}
    for panel, tag in (("nose", "nose"), ("upper", "upper"), ("skirt", "skirt")):
        (y, z), *_ = PINS[panel][0]
        out[f"{tag}_R"] = frame((IN, y, z), (0, 1, 0), (1, 0, 0))
        out[f"{tag}_L"] = frame((-IN, y, z), (0, 1, 0), (-1, 0, 0))
    (x, y), *_ = PINS["roof"][0]
    out["roof_R"] = frame((x, y, ROOF_IN), (0, 1, 0), (0, 0, 1))
    out["roof_L"] = frame((-x, y, ROOF_IN), (0, 1, 0), (0, 0, 1))
    x, z = TAIL_STACK[0]
    out["tail"] = frame((x, TAIL_IN, z), (0, 0, -1), (0, 1, 0))
    return out


STACK = ("tail", "skirt_R", "skirt_L", "nose_R", "nose_L", "upper_R", "upper_L", "roof_L", "roof_R")  # inner -> outer
BACK_Y = 81.0                                 # the flat back of the backpack
PITCH = T_PLATE + RELIEF + 0.2
BACK_Z = (314.0, 314.0 - SPACING)             # the two long pins
BACK_TIP, BACK_REACH = 2.6, 6.0


def stack_layer(name):
    return BACK_Y + 0.2 + PITCH * STACK.index(name)


def stack_pose(name):
    """4x4 taking a panel from its place on the trailer to its place in the back stack (combined frame)."""
    back = frame((0.0, stack_layer(name), BACK_Z[0]), (0, 0, -1), (0, 1, 0))
    return back @ np.linalg.inv(trailer_frames()[name])


def panels():
    """{name: [(piece, colour, solid)]} of all nine panels where they sit on the TRAILER."""
    from build123d import Plane
    mirrored = lambda items: [(n, c, p.mirror(Plane.YZ)) for n, c, p in items]  # noqa: E731
    out = {}
    for kind in ("nose", "upper", "skirt"):
        items = side_panel(kind)
        out[f"{kind}_R"], out[f"{kind}_L"] = items, mirrored(items)
    roof = roof_panel()
    out["roof_R"], out["roof_L"] = roof, mirrored(roof)
    out["tail"] = tail_panel()
    return {n: [(f"{p}_{n}", c, q) for p, c, q in v] for n, v in out.items()}


def trailer_pin_list():
    """[(name, pin solid, socket tool, host module, host groups)] for the +X side and the tail door; the sides and the
    roof are mirrored for -X by the caller."""
    out = []
    for panel in ("nose", "upper", "skirt"):
        for k, ((y, z), seat, host, groups) in enumerate(PINS[panel]):
            gap = IN - seat
            out.append((f"pin_{panel}{k}", pin_solid((OUT, y, z), (-1, 0, 0), T_PLATE, gap),
                        socket_tool((IN, y, z), (-1, 0, 0), gap), host, groups, True))
    for k, ((x, y), seat, host, groups) in enumerate(PINS["roof"]):
        gap = ROOF_IN - seat
        out.append((f"pin_roof{k}", pin_solid((x, y, ROOF_IN + T_PLATE), (0, 0, -1), T_PLATE, gap),
                    socket_tool((x, y, ROOF_IN), (0, 0, -1), gap), host, groups, True))
    for k, ((x, z), seat, host, groups) in enumerate(TAIL_PINS):
        gap = TAIL_IN - seat
        out.append((f"pin_tail{k}", pin_solid((x, TAIL_IN + T_PLATE, z), (0, -1, 0), T_PLATE, gap),
                    socket_tool((x, TAIL_IN, z), (0, -1, 0), gap), host, groups, False))
    return out


def back_pins():
    """The two long pins of the back stack and the backpack's sockets for them (combined frame)."""
    top = stack_layer(STACK[-1]) + T_PLATE
    thick = top - stack_layer(STACK[0])
    gap = stack_layer(STACK[0]) - BACK_Y
    pins, tools = [], []
    for k, z in enumerate(BACK_Z):
        pins.append((f"back_pin{k}", "G", pin_solid((0.0, top, z), (0, -1, 0), thick, gap, SHANK, BACK_TIP, BACK_REACH)))
        tools.append(socket_tool((0.0, stack_layer(STACK[0]), z), (0, -1, 0), gap, BACK_TIP, BACK_REACH))
    return pins, tools
