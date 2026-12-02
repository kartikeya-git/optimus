"""
SUPERSEDED by am_panels.py: the model no longer imports this file (round 3 copy: ../archive_walls_v1/).

TRAILER-ONLY side walls of the rear half.  Frame: TRAILER (truck) frame.

The boots stay slim, so the trailer's box over them is closed by two separate walls.  Each wall hooks on with three
snap pegs: one into the arm armour (this one also takes the pull along the trailer's bottom), one into the boot's knee
disc and one into the boot's ankle brace.  It carries the trailer's side detail from the reference: roof lip, upper
stripe, the broad stepped band, lamp slots, skirt louvres and three wheel arches.

NOT worn in the armoured form: where they go then is still open.
"""
import kit
from am_base import cyl_between, solid, ybox

IN, OUT, PROUD = 114.6, 116.6, 117.8          # wall inner face, outer face, top of the raised bands
WHEEL_Y = (573.1, 616.0, 658.9)
# (kind, y, z, face the post stops at, tip of the peg)
PEGS = (("arm", 471.0, 140.0, 114.6, 110.6),
        ("knee", 512.0, 114.0, 106.2, 100.4),
        ("brace", 639.0, 117.0, 102.8, 97.2))

OUTLINE = [(480.0, 108.0), (480.0, 218.0), (484.0, 222.0), (668.0, 222.0), (672.0, 218.0), (672.0, 32.0), (668.0, 28.0),
           (556.0, 28.0)]


def plate(poly, x0, x1):
    return kit.prism_x(poly, x0, x1)


def wall_pieces():
    """[(name, colour, solid)] of the wall on the +X side."""
    base = plate(OUTLINE, IN, OUT)
    base = base + ybox(IN, OUT, 463.0, 482.0, 131.0, 149.0, 0.6)                          # tongue to the arm armour
    base = base + ybox(101.0 + 3.0, IN + 0.2, 486.0, 668.0, 219.2, 222.0, 0.8)           # roof lip, turned inwards
    for y in WHEEL_Y:                                                                    # wheel arches
        base = base - cyl_between((IN - 6.0, y, 18.0), (OUT + 6.0, y, 18.0), 22.0)
    cut = (OUT - 0.7, OUT + 3.0)
    # panel lines
    for poly in ([(486, 202.0), (560, 202.0), (578, 188.0), (668, 188.0), (668, 189.2), (578.4, 189.2), (560.4, 203.2),
                  (486, 203.2)],
                 [(486, 146.0), (524, 146.0), (552, 116.0), (668, 116.0), (668, 117.2), (552.4, 117.2), (524.4, 147.2),
                  (486, 147.2)],
                 [(612, 117.2), (613.2, 117.2), (613.2, 188.0), (612, 188.0)]):
        base = base - plate(poly, *cut)

    out = []
    bands = {
        "roof_band": [(486, 208.0), (662, 208.0), (668, 214.0), (668, 217.0), (486, 217.0)],
        "stripe": [(486, 188.0), (556, 188.0), (574, 174.0), (668, 174.0), (668, 184.0), (578, 184.0), (560, 198.0),
                   (486, 198.0)],
        "broad_band": [(486, 120.0), (514, 120.0), (544, 88.0), (640, 88.0), (654, 74.0), (668, 74.0), (668, 108.0),
                       (550, 108.0), (522, 140.0), (486, 140.0)],
        "skirt_band": [(520, 82.0), (540, 62.0), (636, 62.0), (644, 54.0), (668, 54.0), (668, 62.0), (652, 76.0),
                       (640, 82.0)],
    }
    lamps = {"broad_band": [(492.0, 510.0, 126.5, 133.5), (586.0, 626.0, 94.0, 101.0)],
             "skirt_band": [(560.0, 592.0, 69.0, 75.0)],
             "stripe": [(496.0, 530.0, 190.8, 195.2)]}
    inserts = []
    for name, poly in bands.items():
        band = plate(poly, OUT - 0.2, PROUD)
        for k, (y0, y1, z0, z1) in enumerate(lamps.get(name, [])):
            band = band - ybox(OUT, PROUD + 2.0, y0, y1, z0, z1)
            inserts.append((f"lamp_{name}{k}", "K", ybox(OUT - 0.2, PROUD - 0.4, y0 + 0.3, y1 - 0.3, z0 + 0.3, z1 - 0.3, 0.3)))
        for y in WHEEL_Y:
            band = band - cyl_between((IN - 6.0, y, 18.0), (PROUD + 6.0, y, 18.0), 23.4)
        out.append((name, "G", solid(band, 2.0)))
    # raised emblem on the upper panel, and the louvres of the middle panel
    badge = plate([(584, 168.0), (598, 168.0), (604, 156.0), (591, 136.0), (578, 156.0)], OUT - 0.2, PROUD)
    badge = badge - plate([(587, 163.0), (595, 163.0), (598, 156.0), (591, 145.0), (584, 156.0)], PROUD - 0.6, PROUD + 2)
    out.append(("emblem", "W", badge))
    for k in range(4):
        y = 624.0 + 10.0 * k
        out.append((f"louvre{k}", "G", plate([(y, 126.0), (y + 5, 126.0), (y + 13, 166.0), (y + 8, 166.0)], OUT - 0.2, PROUD)))
    for k in range(3):                                                                    # arch lips
        y = WHEEL_Y[k]
        lip = (cyl_between((OUT - 0.2, y, 18.0), (PROUD - 0.3, y, 18.0), 23.4)
               - cyl_between((OUT - 3.0, y, 18.0), (PROUD + 3.0, y, 18.0), 22.0)) & plate(OUTLINE, IN, PROUD + 1.0)
        out.append((f"arch_lip{k}", "G", solid(lip, 2.0)))

    # ---- the three pegs on the inner face
    pegs = None
    for kind, y, z, face, tip in PEGS:
        peg = cyl_between((IN + 0.6, y, z), (tip, y, z), 2.1) + cyl_between((tip + 1.0, y, z), (tip + 1.8, y, z), 2.4)
        peg = peg - ybox(tip - 1.0, face - 0.6, y - 0.45, y + 0.45, z - 3.0, z + 3.0)     # split so the ridge gives
        if face < IN - 0.1:                                                               # standing post to the boot
            peg = peg + cyl_between((face, y, z), (IN + 0.6, y, z), 4.4)
        pegs = peg if pegs is None else pegs + peg
    out.append(("wall_plate", "W", solid(base + pegs, 8.0)))
    out += inserts
    return out


def wall(sign=1.0):
    """[(name, colour, solid)] for the +X side (sign +1) or the -X side."""
    items = wall_pieces()
    if sign > 0:
        return [(f"{n}_R", c, p) for n, c, p in items]
    from build123d import Plane
    return [(f"{n}_L", c, p.mirror(Plane.YZ)) for n, c, p in items]


def wall_tools():
    """(kind, y, z, tip, hole) on the +X side: the hole each peg snaps into."""
    out = []
    for kind, y, z, face, tip in PEGS:
        mouth = 115.6 if kind == "arm" else face + 0.6
        hole = cyl_between((tip - 0.4, y, z), (mouth, y, z), 2.25) + cyl_between((tip + 0.9, y, z), (tip + 2.1, y, z), 2.55)
        out.append((kind, y, z, tip, hole))
    return out
