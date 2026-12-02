"""
The box is designed ONCE, in trailer coordinates, and every block cuts its share out of the design: raised bands,
stripes, lamps, panel grooves and vents run straight across the block seams (reference_v23/trailer_box.png).
Right half only; the left half is the mirror.  Faces: side (y,z), roof (x,y), nose (x,z), tail (x,z).
Colours (round 6): B = blue field, W = white, A = red (stripe, shield, nose column, tail lights), L = yellow lamps,
G = grey panels, K = dark recesses.
"""
import numpy as np

import br_base as bb
import br_spec as S
from am_base import kit, solid, ybox

P = S.poly
HW, TOP, L = S.HW, S.TOP, S.LENGTH


def band(points, width):
    """A band of constant height under a polyline (y, z): its upper edge follows the points."""
    return [(float(a), float(b)) for a, b in points] + [(float(a), float(b - width)) for a, b in reversed(points)]


def bar(a0, b0, a1, b1, c=1.2):
    return P((a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c), (a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c))


def slots(a0, b0, n, w, h, pitch, lean=0.0, along=0):
    out = []
    for i in range(n):
        a, b = (a0 + i * pitch, b0) if along == 0 else (a0, b0 + i * pitch)
        out.append(P((a, b), (a + w, b), (a + w + lean, b + h), (a + lean, b + h)))
    return out


# ------------------------------------------------------------------------------------------------ side wall (y, z)
SIDE_RELIEF = [
    # the white cap rail along the roof edge, with its raised step toward the tail
    ("W", 1.3, P((3, 164), (30, 164), (38, 170), (236, 170), (248, 163), (397, 163), (397, 174), (3, 174))),
    # the big white shoulder band: a wedge rising from low on the nose to run under the cap rail
    ("W", 1.3, P((3, 98), (24, 98), (70, 140), (292, 140), (308, 154), (397, 154), (397, 160), (305, 160), (290, 147),
                 (68, 147), (30, 112), (3, 112))),
    # the stripe
    ("A", 0.9, band([(30, 138), (66, 161), (286, 161), (300, 168), (340, 168)], 5.5)),
    # the lower white band: along the bottom of the front, then rising to run over the wheels
    ("W", 1.6, P((3, 14), (176, 14), (214, 54), (397, 54), (397, 70), (208, 70), (170, 29), (3, 29))),
    # grey step plate under the lower band and the dark lower recess
    ("K", 0.7, P((40, 34), (158, 34), (190, 68), (178, 80), (62, 80), (40, 56))),
    # lamps let into the lower band and the rear
    ("L", 2.2, bar(10, 18.5, 38, 24.5)),
    ("L", 2.2, bar(120, 18.5, 150, 24.5)),
    ("L", 2.2, bar(216, 59, 246, 65)),
    ("A", 2.2, bar(384, 106, 393, 142)),
    # the emblem plate (a plain shield, not anyone's trade mark)
    ("W", 1.4, P((176, 130), (186, 134), (194, 130), (204, 134), (202, 112), (190, 94), (178, 112))),
    ("A", 1.9, P((186, 128), (194, 128), (193, 108), (190, 103), (187, 108))),
    # armour patches
    ("G", 0.8, P((92, 90), (150, 90), (166, 104), (166, 130), (150, 136), (92, 136), (82, 122), (82, 100))),
    ("G", 0.8, P((222, 86), (292, 86), (306, 100), (300, 132), (232, 132), (222, 116))),
    ("G", 0.8, P((316, 84), (376, 84), (376, 140), (340, 140), (316, 118))),
]
SIDE_CUTS = (
    slots(8, 58, 5, 36, 3.0, 6.4, along=1)          # nose-corner grille
    + slots(8, 118, 4, 22, 2.6, 5.6, along=1)
    + slots(96, 96, 6, 4.0, 22, 8.2, lean=7.0)
    + slots(236, 96, 5, 5.0, 24, 10.5, lean=8.0)
    + slots(326, 94, 3, 40, 3.2, 8.0, along=1)
    + slots(48, 40, 7, 6.0, 16, 11.0, lean=6.0)
)
SIDE_LINES = [
    [(60, 84), (86, 138)], [(172, 84), (172, 138), (214, 138)], [(212, 74), (240, 100)], [(308, 80), (308, 134)],
    [(120, 176), (120, 150)], [(262, 150), (262, 176)], [(58, 12), (70, 32)], [(250, 72), (300, 72), (312, 82)],
]

# ------------------------------------------------------------------------------------------------ roof (x, y)
ROOF_RELIEF = [
    ("W", 1.3, P((74, 4), (91, 4), (91, 112), (82, 122), (74, 112))),
    ("W", 1.3, P((78, 130), (91, 138), (91, 250), (78, 258))),
    ("W", 1.3, P((60, 268), (90, 268), (90, 300), (76, 312), (60, 300))),
    ("W", 1.0, P((22, 270), (52, 270), (52, 354), (44, 362), (22, 362))),
    ("K", 1.0, P((66, 316), (88, 316), (88, 360), (66, 360))),
    ("G", 0.9, P((8, 138), (36, 138), (36, 250), (22, 258), (8, 250))),
    ("W", 1.4, P((50, 90), (62, 96), (62, 218), (50, 226))),
    ("L", 1.8, bar(78, 10, 88, 34)),
    ("A", 1.8, bar(26, 373, 54, 381)),
]
ROOF_CUTS = (
    slots(26, 280, 5, 22, 3.4, 8.6, along=1)
    + slots(68, 320, 4, 18, 3.0, 10.0, along=1)
    + slots(12, 150, 7, 20, 3.0, 9.0, along=1)
    + slots(52, 18, 5, 18, 3.0, 8.0, along=1)
)
ROOF_LINES = [[(20, 262), (20, 366)], [(58, 262), (58, 366)], [(44, 130), (44, 262)], [(4, 372), (90, 372)],
              [(4, 128), (40, 128)], [(76, 124), (92, 124)]]

# ------------------------------------------------------------------------------------------------ nose (x, z)
NOSE_RELIEF = [
    ("W", 1.2, P((54, 164), (91, 164), (91, 173), (54, 173))),
    ("W", 1.2, P((80, 60), (91, 60), (91, 104), (80, 96))),
    ("A", 1.0, P((3, 56), (13, 56), (13, 102), (3, 102))),              # the red centre column ...
    ("A", 1.0, P((3, 112), (16, 112), (16, 150), (3, 150))),
    ("W", 1.4, P((22, 150), (44, 150), (44, 172), (22, 172))),
    ("L", 1.9, bar(26, 156, 40, 166)),                                  # ... and its window
    ("L", 2.0, bar(30, 16, 56, 24)),
    ("W", 1.3, P((62, 13), (91, 13), (91, 30), (70, 30), (62, 22))),
    ("W", 1.0, P((18, 62), (36, 62), (40, 70), (40, 96), (18, 96))),
]
NOSE_CUTS = (
    slots(54, 118, 5, 34, 3.2, 8.2, along=1)
    + slots(21, 66, 4, 15, 3.0, 7.4, along=1)
    + slots(46, 62, 5, 22, 3.0, 7.6, along=1)
    + slots(19, 112, 4, 22, 3.0, 8.0, along=1)
)
NOSE_LINES = [[(50, 112), (50, 176)], [(2, 108), (46, 108)], [(66, 32), (66, 52)]]

# ------------------------------------------------------------------------------------------------ tail (x, z)
TAIL_RELIEF = [
    ("W", 1.2, P((70, 150), (91, 150), (91, 173), (62, 173))),
    ("W", 1.2, P((60, 58), (91, 58), (91, 74), (68, 74))),
    ("A", 1.8, bar(72, 82, 86, 96)),
    ("G", 0.9, P((16, 74), (52, 74), (60, 90), (60, 150), (16, 150), (8, 138), (8, 86))),
]
TAIL_CUTS = slots(20, 90, 6, 30, 3.2, 9.0, along=1)
TAIL_LINES = [[(4, 160), (60, 160)], [(64, 64), (64, 146)]]

FACES = {
    #        axis, plane, outward, (a axis, b axis), relief, cuts, lines
    "side": (0, HW, 1, (1, 2), SIDE_RELIEF, SIDE_CUTS, SIDE_LINES),
    "roof": (2, TOP, 1, (0, 1), ROOF_RELIEF, ROOF_CUTS, ROOF_LINES),
    "nose": (1, 0.0, -1, (0, 2), NOSE_RELIEF, NOSE_CUTS, NOSE_LINES),
    "tail": (1, L, 1, (0, 2), TAIL_RELIEF, TAIL_CUTS, TAIL_LINES),
}
SEAM = 0.12
TIER, TIER_INSET = 1.0, 1.8          # big raised plates get a second, smaller step on top: a faceted plate, not a flat slab


def inset(outline, d):
    """The outline pulled in by d (mitred corners), or None when it would collapse."""
    from build123d import Kind, Vector, Wire
    try:
        w = Wire.make_polygon([Vector(a, b, 0) for a, b in outline], close=True).offset_2d(-d, kind=Kind.INTERSECTION)
        w = w[0] if isinstance(w, list) else w
        pts = [(e.position_at(0).X, e.position_at(0).Y) for e in w.edges()]
    except Exception:
        return None
    if len(pts) < 3:
        return None
    area = lambda q: abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]))) / 2  # noqa: E731
    if area(pts) < 0.25 * area(outline):
        return None
    return pts


def prism(face, outline, d0, d1):
    """The outline of a face pushed from d0 to d1 (measured outward from the face plane)."""
    axis, plane, out, _, _, _, _ = FACES[face]
    lo, hi = sorted((plane + out * d0, plane + out * d1))
    if axis == 0:
        return kit.prism_x(outline, lo, hi)
    if axis == 2:
        return kit.prism_z(outline, lo, hi)
    return kit.prism_y(outline, lo, hi)


def line_outlines(line, w=0.55):
    out = []
    for (a0, b0), (a1, b1) in zip(line, line[1:]):
        d = np.array((a1 - a0, b1 - b0), float)
        d /= np.linalg.norm(d)
        n = np.array((-d[1], d[0])) * w
        e = d * w
        p0, p1 = np.array((a0, b0)) - e, np.array((a1, b1)) + e
        out.append([tuple(p0 + n), tuple(p1 + n), tuple(p1 - n), tuple(p0 - n)])
    return out


def touches(face, lo, hi, reach=3.0):
    """Does a block with trailer bounds lo..hi lie on this face?"""
    axis, plane, out, _, _, _, _ = FACES[face]
    edge = hi[axis] if out > 0 else lo[axis]
    return abs(edge - plane) < reach


def overlaps(face, outline, lo, hi):
    a, b = FACES[face][3]
    pts = np.array(outline)
    return pts[:, 0].max() > lo[a] and pts[:, 0].min() < hi[a] and pts[:, 1].max() > lo[b] and pts[:, 1].min() < hi[b]


def decorate(body, lo, hi, tag):
    """Cut the master grooves and vents into a block (in trailer coordinates) and make its share of the raised
    design.  Returns (block, [(name, colour, solid)])."""
    faces = [f for f in FACES if touches(f, lo, hi)]
    for face in faces:
        _, _, _, _, _, cuts, lines = FACES[face]
        tools = [(o, 2.6) for o in cuts] + [(o, 0.7) for ln in lines for o in line_outlines(ln)]
        for outline, depth in tools:
            if overlaps(face, outline, lo, hi):
                cut = body - prism(face, outline, -depth, 0.5)
                if cut is not None and cut.solids():
                    body = cut
    extras = []
    for face in faces:
        axis, plane, out, _, relief, _, _ = FACES[face]
        mins, maxs = [-300.0, -50.0, -10.0], [300.0, 500.0, 300.0]
        if out > 0:
            mins[axis], maxs[axis] = plane - 2.6, plane + 0.2     # thick enough that lifted trim still meets the face
        else:
            mins[axis], maxs[axis] = plane - 0.2, plane + 2.6
        slab = solid(body & ybox(mins[0], maxs[0], mins[1], maxs[1], mins[2], maxs[2]), 1.0)
        if slab is None:
            continue
        taken = []                                       # later entries lie on top of earlier ones
        shift = [0.0, 0.0, 0.0]
        for i in range(len(relief) - 1, -1, -1):
            colour, proud, outline = relief[i]
            if not overlaps(face, outline, lo, hi):
                continue
            shift[axis] = out * (proud + SEAM - 0.1)
            lifted = slab.moved(bb.Location(tuple(shift)))
            piece = solid(lifted & prism(face, outline, -0.2, proud), 1.5)
            if piece is None:
                continue
            for t in taken:
                piece = solid(piece - t, 1.5)
                if piece is None:
                    break
            if piece is None:
                continue
            top = None
            inner = inset(outline, TIER_INSET) if colour in ("G", "W") and proud >= 0.8 else None
            if inner is not None:
                shift2 = list(shift)
                shift2[axis] = out * (proud + TIER + SEAM - 0.1)
                top = solid(slab.moved(bb.Location(tuple(shift2))) & prism(face, inner, proud - 0.3, proud + TIER), 1.0)
                if top is not None:
                    top = solid(top - piece, 1.0)
                for t in taken:
                    if top is not None:
                        top = solid(top - t, 1.0)
            taken.append(piece)
            extras.append((f"{tag}_{face}{i}", colour, piece))
            if top is not None:
                taken.append(top)
                extras.append((f"{tag}_{face}{i}t", colour, top))
    return body, extras
