"""
The trailer that IS the wings.  Each trailer side is one wing pod:

  wallA / wallB   the front and rear halves of the trailer side, joined by an upright piano hinge in the middle.
                  They fold like a book, so the finished outside of the trailer is the wing's front AND back.
  roofA / roofB   that side's half of the roof, hinged along the top: folds down inside the book
  endA / endB     half of the front wall and half of the rear door: fold flat inside the book
  gear            the three wheels on one beam, one pivot: swings up over the top of its pivot into the book
  blade1..3       the white stepped skirt over the wheels: three blades on one pin that fan out as feathers

  core            the middle block of the trailer (pipe, kingpin, pins, cannon posts) -> the backpack
  cannon_R/L      twin cannons on trunnions
  legs            two telescoping landing legs; their feet unplug and become the robot's heel spurs

Trailer coordinates = truck frame (road Z=0, bumper Y=0, +Y to the tail).  The right side (+X) is built; the left is
its mirror.  Every motion is a rotation or slide about a real pin, so the same code drives the renders and the tests.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Compound, Plane, mirror  # noqa: E402

import greeble  # noqa: E402
import kit  # noqa: E402
import rig  # noqa: E402
from truckform import box, cyl  # noqa: E402
import trailer2 as old  # noqa: E402

# ------------------------------------------------------------------------------------------------ dimensions
XO = 106.0                       # outer face of the trailer side
WALL = 5.0
XI = XO - WALL                   # 101  inner face of the wall
ROOF_X = (96.5, 100.5)           # layer the folded roof lies in
END_X = (92.0, 96.0)             # layer the folded end wall lies in
GAP = 14.0                       # room between the two stacks when the book is shut (the wheels live here)
XH = END_X[0] - GAP / 2          # 85  upright piano hinge: B turns about (XH, YM)
Y0, YM, Y1 = 235.0, 535.0, 835.0
ZT = 219.0                       # roof top
ZR = 215.0                       # roof underside = roof hinge height
ZS = 100.0                       # bottom of the wall panel at the rear; the skirt blades hang below it
SKIRT = (58.0, 99.0)
WHEEL_R, WHEEL_W = 26.0, 12.0
AXLES = (640.0, 700.0, 760.0)
GEAR_PIVOT = (700.0, 108.0)      # (y, z)
BLADE_PIVOT = (550.0, 78.8)      # (y, z)
# blade layers, front-most first: (x0, x1, length, fan angle below the span, colour)
PIVOT2 = (668.0, 78.8)           # (y, z) of the outer fan
# (x0, x1, length, fan angle below the span, colour, pivot)  blades 1-3 inner fan, 4-5 outer fan behind it
BLADES = ((103.6, 106.0, 188.0, 64.0, "W", BLADE_PIVOT), (101.0, 103.4, 232.0, 38.0, "A", BLADE_PIVOT),
          (98.4, 100.8, 276.0, 12.0, "W", BLADE_PIVOT),
          (95.8, 98.2, 150.0, 55.0, "A", PIVOT2), (93.2, 95.6, 160.0, 27.0, "W", PIVOT2))
# the hinge sits above and below the paths of the folding roofs: two barrels low down, two flat straps on the roof
HINGE_Z = {"A": ((101.0, 107.2), (ZR + 0.1, ZR + 1.9)), "B": ((107.6, 113.8), (ZR + 2.1, ZT))}


def px(poly, x0, x1):
    """A plate from its side-view outline [(y, z)] between x0 and x1."""
    return kit.prism_x(poly, x0, x1)


def solidify(shape, min_vol=0.3):
    sols = [s for s in shape.solids() if s.volume >= min_vol]
    if not sols:
        return None
    return sols[0] if len(sols) == 1 else Compound(children=sols)


class Parts:
    """link -> [(name, colour, solid)]"""

    def __init__(self):
        self.links = {}

    def add(self, link, name, colour, part, min_vol=0.3):
        part = solidify(part, min_vol)
        if part is not None:
            self.links.setdefault(link, []).append((name, colour, part))

    def skin(self, link, name, colour, part, **kw):
        """A large armour plate: engraved panel lines and rivets on its flat faces."""
        part = solidify(part)
        part, rivets = greeble.detail(part, **kw)
        self.add(link, name, colour, part)
        for i, r in enumerate(rivets):
            self.add(link, f"{name}_rivet{i}", "G", r, 0.05)


def inlay(shell, outline, colour, depth=1.4, proud=0.35, face=XO, setback=0.0):
    """Cut a socket in a side plate's outer face and return (cut plate, insert).  The insert stands `proud`
    above the face.  Anything that has to stay inside the moving envelope uses proud=0."""
    socket = px(outline, face - depth, face + 2.0)
    insert = px(outline, face - depth, face + proud - setback) & px(outline, face - depth, face + 1.0)
    return shell - socket, (insert, colour)


def band(path, width):
    return [(y, z) for y, z in path] + [(y, z - width) for y, z in reversed(path)]


def grooves(shell, lines, w=0.9, depth=0.9, face=XO):
    for a, b in lines:
        shell = shell - px(kit.line(a, b, w), face - depth, face + 2.0)
    return shell


def slats(P, link, tag, y0, y1, z0, n, pitch, h, shear=6.0, bed="K"):
    """A recessed vent bank on the outer face.  Returns the pocket to cut from the wall."""
    outline = [(y0, z0), (y1, z0), (y1 + shear, z0 + n * pitch), (y0 + shear, z0 + n * pitch)]
    pocket = px(outline, XO - 2.2, XO + 2.0)
    P.add(link, f"{tag}_bed", bed, px(outline, XO - 2.2, XO - 1.4))
    for k in range(n):
        z = z0 + k * pitch + 0.9
        s = shear * (z - z0) / (n * pitch)
        P.add(link, f"{tag}_slat{k}", "G", px([(y0 + s + 0.8, z), (y1 + s - 0.8, z), (y1 + s + 0.4, z + h),
                                               (y0 + s + 2.0, z + h)], XO - 1.5, XO - 0.2))
    return pocket


def lamp(P, link, tag, outline, grow=1.8, proud=0.9):
    """A lamp in a red bezel, recessed in the outer face.  Returns the pocket."""
    ys, zs = [p[0] for p in outline], [p[1] for p in outline]
    cy, cz = sum(ys) / len(ys), sum(zs) / len(zs)
    big_ = [(cy + (y - cy) * (1 + 2 * grow / max(max(ys) - min(ys), 4)), cz + (z - cz) * (1 + 2 * grow / max(max(zs) - min(zs), 4)))
            for y, z in outline]
    pocket = px(big_, XO - 1.6, XO + 2.0)
    P.add(link, f"{tag}_bezel", "A", px(big_, XO - 1.6, XO) - px(outline, XO - 1.2, XO + 2.0))
    P.add(link, f"{tag}_glass", "L", px(outline, XO - 1.2, XO - 0.0 + 0.0))
    return pocket


def bolts(P, link, tag, pts):
    for i, (y, z) in enumerate(pts):
        P.add(link, f"{tag}{i}", "G", cyl((XO - 0.15, y, z), (1, 0, 0), 1.7, 1.3, 0.35), 0.05)


# ------------------------------------------------------------------------------------------------ the two wall halves
A_OUTLINE = [(Y0, 124.0), (Y0, ZT - 6.0), (Y0 + 6.0, ZT), (YM - 0.5, ZT), (YM - 0.5, ZS), (484.0, ZS), (452.0, 122.0), (Y0 + 4.0, 122.0)]
B_OUTLINE = [(YM + 0.5, ZS), (YM + 0.5, ZT), (Y1 - 18.0, ZT), (Y1, 204.0), (Y1, 148.0), (790.0, ZS)]


def wall_a(P):
    shell = px(A_OUTLINE, XI, XO)
    cuts = []
    # white sweep stepping down toward the nose, red light stripe above it
    sweep = [(Y0 + 2.0, 140.0), (300.0, 140.0), (336.0, 124.0 + 16.0), (392.0, 140.0), (430.0, 114.0 + 9), (YM - 1.5, 123.0)]
    shell, ins = inlay(shell, band([(Y0 + 1.0, 146.0), (356.0, 146.0), (396.0, 119.0), (YM - 1.0, 119.0)], 13.0), "W")
    cuts.append(("sweep", ins))
    shell, ins = inlay(shell, band([(Y0 + 1.0, 176.0), (286.0, 176.0), (322.0, 204.0), (YM - 1.0, 204.0)], 14.0), "A")
    cuts.append(("red", ins))
    shell, ins = inlay(shell, band([(Y0 + 6.0, 170.4), (289.0, 170.4), (325.0, 198.4), (YM - 4.0, 198.4)], 3.4), "W",
                       depth=2.2, proud=0.75)
    cuts.append(("redlight", ins))
    # a raised white wedge and a dark service panel
    shell, ins = inlay(shell, [(396.0, 150.0), (470.0, 150.0), (492.0, 172.0), (492.0, 184.0), (420.0, 184.0)], "G", depth=1.2, proud=-0.35)
    cuts.append(("panel", ins))
    for n, (insert, colour) in cuts:
        P.add("wallA", f"a_{n}", colour, insert)
    vp = slats(P, "wallA", "a_vent", 252.0, 296.0, 148.0, 4, 6.0, 3.0, shear=14.0)
    shell = shell - vp
    shell = shell - lamp(P, "wallA", "a_lamp0", [(250.0, 127.0), (292.0, 127.0), (289.0, 132.6), (253.0, 132.6)])
    shell = shell - lamp(P, "wallA", "a_lamp1", [(510.0, 134.0), (516.0, 134.0), (516.0, 166.0), (510.0, 166.0)])
    shell = grooves(shell, [((330.0, 150.0), (330.0, 168.0)), ((330.0, 168.0), (356.0, 186.0)), ((356.0, 186.0), (466.0, 186.0)),
                            ((312.0, 214.0), (520.0, 214.0)), ((488.0, 104.0), (504.0, 118.0)), ((370.0, 124.0), (370.0, 148.0)),
                            ((505.0, 172.0), (YM - 2, 188.0))])
    for k in range(6):
        shell = shell - px([(412.0 + 11 * k, 154.0), (417.0 + 11 * k, 154.0), (425.0 + 11 * k, 166.0), (420.0 + 11 * k, 166.0)], XO - 2.4, XO + 2)
    P.skin("wallA", "a_wall", "B", shell, min_area=900.0, max_faces=4)
    w = P.links["wallA"]
    for k in range(len(w)):                                         # blind holes for the latch pins
        if w[k][0] == "a_wall":
            part = w[k][2]
            for y in (300.0, 311.0, 420.0, 431.0):
                part = part - cyl((XI + 1.6, y, 194.0), (1, 0, 0), 4.25, 3.4, 0)
            w[k] = (w[k][0], w[k][1], solidify(part))
    bolts(P, "wallA", "a_bolt", [(246.0, 196.0), (306.0, 128.0), (344.0, 212.0), (440.0, 191.0), (524.0, 191.0), (500.0, 108.0), (524.0, 108.0)])


def wall_b(P):
    shell = px(B_OUTLINE, XI, XO)
    cuts = []
    shell, ins = inlay(shell, band([(YM + 1.5, 123.0), (590.0, 123.0), (612.0, 136.0), (730.0, 136.0), (756.0, 118.0), (808.0, 118.0)], 11.0), "W")
    cuts.append(("sweep", ins))
    # the wing bar: runs out from the root and breaks downward at the tip
    shell, ins = inlay(shell, [(YM + 1.0, 204.0), (770.0, 204.0), (806.0, 168.0), (826.0, 168.0), (826.0, 154.0), (800.0, 154.0),
                               (764.0, 190.0), (YM + 1.0, 190.0)], "A")
    cuts.append(("red", ins))
    shell, ins = inlay(shell, [(YM + 4.0, 198.4), (767.7, 198.4), (803.7, 162.4), (822.0, 162.4), (822.0, 159.0), (802.3, 159.0),
                               (766.3, 195.0), (YM + 4.0, 195.0)], "W", depth=2.2, proud=0.75)
    cuts.append(("redlight", ins))
    shell, ins = inlay(shell, [(560.0, 143.0), (600.0, 143.0), (620.0, 158.0), (620.0, 184.0), (578.0, 184.0), (560.0, 168.0)], "G",
                       depth=1.2, proud=-0.35)
    cuts.append(("panel", ins))
    # badge on a raised white shield
    outline, holes = old.emblem(668.0, 163.0, 23.0)
    shell = shell - px(outline, XO - 1.6, XO + 2.0)
    badge = px(outline, XO - 1.6, XO + 0.45)
    for h in holes:
        badge = badge - px(h, XO - 0.9, XO + 3.0)
    P.add("wallB", "b_badge", "W", badge)
    for n, (insert, colour) in cuts:
        P.add("wallB", f"b_{n}", colour, insert)
    shell = shell - slats(P, "wallB", "b_vent", 704.0, 742.0, 148.0, 5, 6.4, 3.2, shear=12.0)
    shell = shell - lamp(P, "wallB", "b_lamp0", [(826.0, 178.0), (831.0, 178.0), (831.0, 198.0), (826.0, 198.0)])
    shell = shell - lamp(P, "wallB", "b_lamp1", [(756.0, 104.0), (786.0, 104.0), (790.0, 110.0), (752.0, 110.0)])
    shell = shell - lamp(P, "wallB", "b_lamp2", [(556.0, 127.0), (586.0, 127.0), (583.0, 132.6), (559.0, 132.6)])
    shell = grooves(shell, [((544.0, 140.0), (544.0, 186.0)), ((544.0, 186.0), (636.0, 186.0)), ((636.0, 186.0), (650.0, 188.0)),
                            ((546.0, 214.0), (780.0, 214.0)), ((628.0, 140.0), (650.0, 140.0)), ((690.0, 140.0), (700.0, 148.0)),
                            ((760.0, 124.0), (790.0, 150.0)), ((790.0, 150.0), (832.0, 150.0))])
    for k in range(4):
        shell = shell - px([(762.0 + 9 * k, 142.0), (766.0 + 9 * k, 142.0), (776.0 + 9 * k, 154.0), (772.0 + 9 * k, 154.0)], XO - 2.4, XO + 2)
    P.skin("wallB", "b_wall", "B", shell, min_area=900.0, max_faces=4)
    bolts(P, "wallB", "b_bolt", [(548.0, 212.0), (548.0, 108.0), (640.0, 108.0), (730.0, 108.0), (776.0, 212.0), (828.0, 142.0)])


def hinge(P, half):
    """Knuckles on the hinge line and a leaf from each knuckle to its wall."""
    link = "wall" + half
    s = -1.0 if half == "A" else 1.0
    for k, (z0, z1) in enumerate(HINGE_Z[half]):
        mid, h = (z0 + z1) / 2, z1 - z0
        bore = cyl((XH, YM, mid), (0, 0, 1), 1.25, 30.0, 0)
        knuckle = cyl((XH, YM, mid), (0, 0, 1), 4.0, h, 0.3) - bore
        P.add(link, f"{half}_knuckle{k}", "G", knuckle, 0.05)
        ya, yb = sorted((YM + s * 0.5, YM + s * 4.5))
        leaf = box(XH + 2.6, XI + 0.2, ya, yb, z0, z1, 0) - bore
        P.add(link, f"{half}_leaf{k}", "G" if k else "K", leaf, 0.05)


def leaf_notches(plate, half):
    """A corner notch in each roof flap round the roof hinge straps."""
    s = -1.0 if half == "A" else 1.0
    ya, yb = sorted((YM, YM + s * 5.4))
    return plate - box(XH - 5.0, ROOF_X[1] + 1.0, ya, yb, ZR - 2.0, ZT + 8.0, 0)


# ------------------------------------------------------------------------------------------------ roof and end walls
POST_NOTCH = (36.0, 247.0, 292.0)       # (half width, y0, y1) : the cannon posts come up through the roof here


def roof(P, half):
    y0, y1 = (239.5, 534.4) if half == "A" else (535.6, 830.5)
    link = "roof" + half
    plate = box(1.0, ROOF_X[1], y0, y1, ZR, ZT, 0)
    if half == "A":
        w, a, b = POST_NOTCH
        plate = plate - box(0.0, w, a, b, ZR - 2, ZT + 2, 0)
    plate = leaf_notches(plate, half)
    # everything on the roof is engraved or inlaid, so the folded flap stays inside its 4 mm layer
    rects = ([(48.0, 92.0, 250.0, 300.0), (10.0, 40.0, 306.0, 380.0), (48.0, 92.0, 312.0, 420.0), (10.0, 92.0, 436.0, 522.0)]
             if half == "A" else [(10.0, 92.0, 548.0, 628.0), (10.0, 40.0, 640.0, 760.0), (48.0, 92.0, 640.0, 760.0), (10.0, 92.0, 772.0, 822.0)])
    colours = ("W", "G", "B", "W") if half == "A" else ("B", "G", "W", "A")
    for i, ((x0, x1, a, b), c) in enumerate(zip(rects, colours)):
        socket = kit.prism_z([(x0, a), (x1 - 5, a), (x1, a + 5), (x1, b), (x0 + 5, b), (x0, b - 5)], ZT - 1.4, ZT + 2.0)
        socket = leaf_notches(socket, half)
        plate = plate - socket
        pad = socket & box(x0 - 1, x1 + 1, a - 1, b + 1, ZT - 1.4, ZT, 0)
        rim = pad
        slots = [box(x0 + 6.0, x1 - 6.0, y, y + 2.2, ZT - 0.8, ZT + 1, 0) for y in np.arange(a + 9.0, min(a + 33.0, b - 6), 6.0)]
        for sl in slots:
            rim = rim - sl
        P.add(link, f"{link}_pad{i}", c, rim)
    for i, y in enumerate((y0 + 4.0, y1 - 5.0)):
        for j, x in enumerate((44.0, 70.0)):
            plate = plate - cyl((x, y, ZT), (0, 0, 1), 2.0, 1.6, 0)
            P.add(link, f"{link}_screw{i}{j}", "G", cyl((x, y, ZT - 0.5), (0, 0, 1), 1.6, 0.9, 0.2), 0.05)
    P.add(link, f"{link}_plate", "B", plate)


def end_wall(P, half):
    link = "end" + half
    if half == "A":
        ya, yb, z0, z1, out = Y0, Y0 + 4.0, 124.0, ZT - 0.2, -1.0
    else:
        ya, yb, z0, z1, out = Y1 - 4.0, Y1, ZS + 0.4, ZR - 0.2, 1.0
    plate = box(1.0, END_X[1], ya, yb, z0, z1, 0)
    face = ya if out < 0 else yb
    d = lambda a, b: (min(face - out * a, face - out * b), max(face - out * a, face - out * b))  # a..b mm deep from face  # noqa: E731
    if half == "A":
        plate = plate - box(0.0, 15.0, ya - 1, yb + 1, 100.0, 169.0, 0)          # round the coupling pipe
        zl = (150.0, 196.0)
    else:
        zl = (156.0, 196.0)
    vent = box(24.0, 62.0, *d(-1.0, 1.8), zl[0], zl[1], 0)
    plate = plate - vent
    P.add(link, f"{link}_vent_bed", "K", box(24.0, 62.0, *d(1.2, 1.8), zl[0], zl[1], 0))
    for k, z in enumerate(np.arange(zl[0] + 2.0, zl[1] - 4.0, 6.4)):
        P.add(link, f"{link}_slat{k}", "G", box(25.0, 61.0, *d(0.2, 1.3), z, z + 3.2, 0.2))
    lp = box(68.0, 88.0, *d(-1.0, 1.4), zl[0] + 4.0, zl[1] - 4.0, 0)
    plate = plate - lp
    P.add(link, f"{link}_lamp_bed", "A", box(68.0, 88.0, *d(0.6, 1.4), zl[0] + 4.0, zl[1] - 4.0, 0))
    P.add(link, f"{link}_lamp", "L", box(71.0, 85.0, *d(0.1, 0.7), zl[0] + 8.0, zl[1] - 8.0, 0))
    if half == "B":                                                       # bumper bar and tail lamps along the bottom
        for k, (xa, xb, col) in enumerate(((20.0, 44.0, "L"), (52.0, 62.0, "A"), (68.0, 88.0, "L"))):
            plate = plate - box(xa, xb, *d(-1.0, 1.4), ZS + 8.0, ZS + 18.0, 0)
            P.add(link, f"{link}_tail_bed{k}", "A" if col == "L" else "K", box(xa, xb, *d(0.6, 1.4), ZS + 8.0, ZS + 18.0, 0))
            P.add(link, f"{link}_tail{k}", col, box(xa + 2.0, xb - 2.0, *d(0.1, 0.7), ZS + 10.0, ZS + 16.0, 0))
        for k, z in enumerate((ZS + 28.0, ZS + 36.0)):
            plate = plate - box(2.0, END_X[1] - 2.0, *d(-1.0, 1.0), z, z + 1.4, 0)
    else:
        plate = plate - box(16.0, END_X[1] - 3.0, *d(-1.0, 1.0), 206.0, 207.6, 0)
    P.add(link, f"{link}_plate", "W" if half == "A" else "B", plate)


# ------------------------------------------------------------------------------------------------ wheels
def wheel(y, z):
    x = XH
    tyre = cyl((x, y, z), (1, 0, 0), WHEEL_R, WHEEL_W, 2.4) - cyl((x, y, z), (1, 0, 0), WHEEL_R - 9.0, WHEEL_W + 2.0, 0)
    for k in range(18):
        groove = box(x - 8, x + 8, y - 1.4, y + 1.4, z + WHEEL_R - 2.0, z + WHEEL_R + 3.0, 0)
        tyre = tyre - groove.moved(rig.location(rig.R((1, 0, 0), 20.0 * k, (x, y, z))))
    rim = cyl((x, y, z), (1, 0, 0), WHEEL_R - 8.9, WHEEL_W - 1.4, 0.8)
    for s in (1.0, -1.0):
        rim = rim - (cyl((x + s * (WHEEL_W / 2), y, z), (1, 0, 0), WHEEL_R - 11.0, 5.0, 0) - cyl((x, y, z), (1, 0, 0), 6.4, 40.0, 0))
    out = [("tyre", "K", tyre), ("rim", "G", rim)]
    for s, t in ((1.0, "o"), (-1.0, "i")):
        out.append((f"cap{t}", "W", cyl((x + s * 5.0, y, z), (1, 0, 0), 3.4, 2.0, 0.6)))
        for k in range(6):
            a = np.radians(60 * k + 15)
            out.append((f"lug{t}{k}", "K", cyl((x + s * 4.4, y + 10.6 * np.cos(a), z + 10.6 * np.sin(a)), (1, 0, 0), 1.5, 2.2, 0.3)))
    return out


def gear(P):
    py, pz = GEAR_PIVOT
    for i, y in enumerate(AXLES):
        for n, c, p in wheel(y, WHEEL_R):
            P.add("gear", f"w{i}_{n}", c, p, 0.05)
    P.add("gear", "gear_beam", "K", box(XH - 3.0, XH + 3.0, AXLES[0], AXLES[-1], WHEEL_R - 5.0, WHEEL_R + 5.0, 1.5))
    arm = px([(py - 9.0, WHEEL_R), (py - 5.0, pz + 5.0), (py + 5.0, pz + 5.0), (py + 9.0, WHEEL_R)], XH - 3.0, XH + 3.0)
    P.add("gear", "gear_arm", "K", arm - cyl((XH, py, pz), (1, 0, 0), 2.2, 30.0, 0))
    P.add("wallB", "gear_pin", "G", cyl(((XH - 4.0 + XI) / 2, py, pz), (1, 0, 0), 2.0, XI - XH + 4.4, 0.3))
    P.add("wallB", "gear_boss", "K", cyl(((XH + 3.4 + XI + 0.2) / 2, py, pz), (1, 0, 0), 4.2, XI + 0.2 - XH - 3.4, 0.5))


# ------------------------------------------------------------------------------------------------ skirt blades
def blade_outline(length, pivot):
    y, z = pivot
    pts = [(-13.0, -12.0), (-5.0, -20.0), (length - 52.0, -20.0), (length, -6.0), (length - 22.0, 5.0), (length - 30.0, 20.2),
           (-5.0, 20.2), (-14.0, 10.0)]
    return [(y + a, z + b) for a, b in pts]


def blades(P):
    for i, (x0, x1, length, _, colour, pivot) in enumerate(BLADES):
        y, z = pivot
        link = f"blade{i + 1}"
        plate = px(blade_outline(length, pivot), x0, x1) - cyl(((x0 + x1) / 2, y, z), (1, 0, 0), 2.2, 20.0, 0)
        front = i == 0
        if front:
            plate = plate - cyl((x1, y, z), (1, 0, 0), 4.7, 2.0, 0)
        stripe = [(y + 16.0, z - 7.0), (y + length - 50.0, z - 7.0), (y + length - 20.0, z - 1.0), (y + length - 36.0, z + 2.0),
                  (y + length - 58.0, z - 2.0), (y + 16.0, z - 2.0)]
        sc = "W" if colour == "A" else ("A" if i == 0 else "G")
        plate = plate - px(stripe, x1 - 0.8, x1 + 2.0)
        P.add(link, f"{link}_stripe", sc, px(stripe, x1 - 0.8, x1))
        for a, b in (((y + 14.0, z + 9.0), (y + length - 46.0, z + 9.0)), ((y + 30.0, z - 20.0), (y + 46.0, z + 9.0))):
            plate = plate - px(kit.line(a, b, 0.8), x1 - 0.6, x1 + 2.0)
        if front:
            for k, a in enumerate((64.0, 118.0)):
                g = [(y + a, z + 11.4), (y + a + 34.0, z + 11.4), (y + a + 31.0, z + 17.0), (y + a + 3.0, z + 17.0)]
                plate = plate - px(g, x1 - 1.0, x1 + 2.0)
                P.add(link, f"{link}_lamp{k}", "L", px(g, x1 - 1.0, x1))
        P.add(link, link, colour, plate)
    # inner fan: its pin passes through the three blades into a lug hanging from the bottom edge of the rear wall
    for tag, (y, z), x_in, x_out in (("blade", BLADE_PIVOT, 95.4, XO), ("blade2", PIVOT2, 90.2, 98.2)):
        P.add("wallB", f"{tag}_pin", "G", cyl(((x_in + x_out) / 2, y, z), (1, 0, 0), 2.0, x_out - x_in, 0.2))
        lug_x1 = 98.0 if tag == "blade" else 92.8
        lug = box(x_in, lug_x1, y - 8.0, y + 8.0, z - 6.0, 108.0, 0.8) - cyl((x_in + 1.0, y, z), (1, 0, 0), 2.2, 10.0, 0)
        P.add("wallB", f"{tag}_lug", "K", lug)
        P.add("wallB", f"{tag}_bridge", "K", box(lug_x1 - 0.2, XI + 0.2, y - 8.0, y + 8.0, ZS + 0.2, 108.0, 0))
    y, z = BLADE_PIVOT
    P.add("wallB", "blade_pin_head", "G", cyl((XO - 0.45, y, z), (1, 0, 0), 4.4, 0.8, 0.2), 0.05)


def drill_pegs(P):
    """Holes for the two wing pegs: through each wall, and through each roof flap where it lies when folded down."""
    for half, sgn in (("A", -1.0), ("B", 1.0)):
        for a in PEGS:
            y = YM + sgn * a
            wall_cut = cyl((XO - 2.5, y, 160.0), (1, 0, 0), 2.1, 9.0, 0)
            flat_x = ROOF_X[1] - (ZR - 160.0)
            roof_cut = cyl((flat_x, y, ZT - 2.0), (0, 0, 1), 2.1, 9.0, 0)
            for link, cut in (("wall" + half, wall_cut), ("roof" + half, roof_cut)):
                v = P.links[link]
                for k, (n, c, part) in enumerate(v):
                    if part.bounding_box().max.X < flat_x - 3:
                        continue
                    q = solidify(part - cut, 0.05)
                    if q is not None:
                        v[k] = (n, c, q)


def pod_parts():
    P = Parts()
    wall_a(P); wall_b(P)
    hinge(P, "A"); hinge(P, "B")
    for h in "AB":
        roof(P, h); end_wall(P, h)
    gear(P)
    blades(P)
    drill_pegs(P)
    return P.links


# ------------------------------------------------------------------------------------------------ pod motion
# stage keys, each 0..1: slide, roof, end, gear, fan, shut
SLIDE_X = 74.0


def ang(deg, t):
    return deg * t


def pod_links(s):
    """{link: 4x4} for the right pod in trailer coordinates, with the stage values in `s` (0..1 each)."""
    slide = rig.T(SLIDE_X * s.get("slide", 0.0) + s.get("out", 0.0), 0.0, 0.0)
    roof_a = rig.R((0, 1, 0), -90.0 * s.get("roof", 0.0), (ROOF_X[1], 0.0, ZR))
    end_a = rig.R((0, 0, 1), -90.0 * s.get("end", 0.0), (END_X[1], Y0 + 4.0, 0.0))
    end_b = rig.R((0, 0, 1), 90.0 * s.get("end", 0.0), (END_X[1], Y1 - 4.0, 0.0))
    swing = rig.R((1, 0, 0), 180.0 * s.get("gear", 0.0), (0.0, *GEAR_PIVOT))
    shut = rig.R((0, 0, 1), 180.0 * s.get("shut", 0.0), (XH, YM, 0.0))
    out = {"wallA": slide, "roofA": slide @ roof_a, "endA": slide @ end_a}
    b = slide @ shut
    out.update({"wallB": b, "roofB": b @ roof_a, "endB": b @ end_b, "gear": b @ swing})
    for i, (_, _, _, fan, _, pivot) in enumerate(BLADES):
        out[f"blade{i + 1}"] = b @ rig.R((1, 0, 0), -fan * s.get("fan", 0.0), (0.0, *pivot))
    return out


PEGS = (8.5, 20.0)               # distance out from the hinge line of the two pegs that lock a wing to its hub


# ------------------------------------------------------------------------------------------------ winged placement
ROOT_AT = np.array((64.0, 83.0, 224.0))       # where the hinge line sits on the standing robot (x = +/-)
ROOT_LOCAL_Z = 160.0
TILT = 17.0                                   # tips up


def wing_matrix(s=1.0, tilt=None):
    """Shut pod (trailer coordinates, slid out) -> right wing on the standing robot."""
    tilt = TILT if tilt is None else tilt
    to_origin = rig.T(-(XH + SLIDE_X), -YM, -ROOT_LOCAL_Z)
    turn = rig.R((0, 0, 1), 90.0, (0, 0, 0))            # span (-Y) -> +X, rear half's outside -> robot front
    lift = rig.R((0, 1, 0), -tilt, (0, 0, 0))
    return rig.T(*ROOT_AT) @ lift @ turn @ to_origin


MIRROR = np.diag((-1.0, 1.0, 1.0, 1.0))


def mirrored(m):
    return MIRROR @ m @ MIRROR


def mirror_part(p):
    return mirror(p, about=Plane.YZ)


def both_pods(links):
    """{'R': links, 'L': mirrored links}"""
    left = {k: [(n, c, mirror_part(p)) for n, c, p in v] for k, v in links.items()}
    return {"R": links, "L": left}


# ================================================================================================ middle block
PIPE_Z, CUP_Y, PIPE_R = 158.0, 215.0, 7.6      # coupling height (the cab socket moves to match)
FIFTH_Y, FIFTH_TOP = 321.5, 120.0
CORE_X, CORE_Y, CORE_Z = 38.0, (250.0, 440.0), (150.0, 205.0)
PINS = {1: (300.0, 420.0), -1: (311.0, 431.0)}          # latch pins into the two front wall halves (y), z = PIN_Z
PIN_Z, PIN_PULL = 194.0, 66.0
CANNON_X, CANNON_PIN = 23.0, (258.0, 240.0)             # trunnion (y, z)
CANNON_TILT = 62.0
KING_HINGE = (FIFTH_Y, 150.0)                             # (y, z)
LEG_X, LEG_Y = 25.0, 424.0
PROP_PIVOT_Y = 442.0                             # trailer y of the leg's pivot on the top of the block
HUB_Y_ROBOT = ROOT_AT[1]
CORE_BACK, CORE_TOP = 47.0, 570.0                       # winged: block underside at robot y, and y_t + z_robot


def core_matrix():
    """Middle block, trailer pose -> backpack on the standing robot: stood on end, underside against the back."""
    return rig.T(0.0, CORE_BACK - CORE_Z[0], CORE_TOP) @ rig.R((1, 0, 0), -90.0, (0, 0, 0))


def core_parts():
    P = Parts()
    z0, z1 = CORE_Z
    y0, y1 = CORE_Y
    shell = kit.prism_y([(-CORE_X, z0 + 8), (-CORE_X + 8, z0), (CORE_X - 8, z0), (CORE_X, z0 + 8), (CORE_X, z1 - 6),
                         (CORE_X - 6, z1), (-CORE_X + 6, z1), (-CORE_X, z1 - 6)], y0, y1)
    shell = shell - cyl((0.0, y0 + 36.0, PIPE_Z), (0, 1, 0), PIPE_R + 0.3, 74.0, 0)              # pipe bore
    for s in (1, -1):
        for y in PINS[s]:                                                                      # latch-pin bores
            shell = shell - cyl((0.0, y, PIN_Z), (1, 0, 0), 4.25, 2 * CORE_X + 4, 0)
    shell = shell - box(-6.6, 6.6, KING_HINGE[0] - 6.8, KING_HINGE[0] + 46.0, z0 - 1, z0 + 12.4, 0)   # kingpin recess
    for s in (1, -1):                                                                          # leg rails on top
        shell = shell - box(s * LEG_X - 5.3, s * LEG_X + 5.3, 292.0, y1 + 1, z1 - 4.0, z1 + 2, 0)
        shell = shell - box(s * LEG_X - 7.2, s * LEG_X + 7.2, 292.0, 300.6, z1 - 4.4, z1 + 8, 0)     # the foot's seat
    # the face seen from behind the winged robot: centre rail channel, red light banks, vents
    shell = shell - box(-9.0, 9.0, 296.0, 432.0, z1 - 3.0, z1 + 2, 0)
    P.add("core", "core_rail_bed", "K", box(-9.0, 9.0, 296.0, 432.0, z1 - 3.0, z1 - 2.2, 0))
    for k in range(11):
        P.add("core", f"core_rail_rib{k}", "G", box(-7.6, 7.6, 299.0 + 12 * k, 305.0 + 12 * k, z1 - 2.4, z1 - 0.6, 0.5))
    for s, t in ((1, "R"), (-1, "L")):
        bx = lambda a, b, *r: box(min(s * a, s * b), max(s * a, s * b), *r)  # noqa: E731
        shell = shell - bx(10.5, 18.5, 330.0, 392.0, z1 - 1.8, z1 + 2, 0)
        P.add("core", f"core_light_bed_{t}", "A", bx(10.5, 18.5, 330.0, 392.0, z1 - 1.8, z1 - 1.0, 0))
        for k in range(4):
            P.add("core", f"core_light_{t}{k}", "W" if k % 2 else "L", bx(12.0, 17.0, 334.0 + 14.5 * k, 345.0 + 14.5 * k, z1 - 1.2, z1 - 0.2, 0.3))
        for k in range(5):
            shell = shell - bx(33.0, 40.0, 356.0 + 9 * k, 360.0 + 9 * k, z1 - 9.0, z1 + 2, 0)
            shell = shell - bx(CORE_X - 1.2, CORE_X + 1, 262.0 + 8 * k, 266.0 + 8 * k, 160.0, 182.0, 0)
        # side light strip below the wing hub
        shell = shell - bx(CORE_X - 1.4, CORE_X + 1, 396.0, 436.0, 168.0, 176.0, 0)
        P.add("core", f"core_sidelight_bed_{t}", "A", bx(CORE_X - 1.4, CORE_X - 0.9, 396.0, 436.0, 168.0, 176.0, 0))
        P.add("core", f"core_sidelight_{t}", "L", bx(CORE_X - 1.0, CORE_X - 0.1, 400.0, 432.0, 169.6, 174.4, 0.3))
    # underside: two dock rails that hook on the robot's back
    for s, t in ((1, "R"), (-1, "L")):
        P.add("core", f"dock_rail_{t}", "G", box(s * 22.0 - 4, s * 22.0 + 4, 330.0, 418.0, z0 - 1.6, z0 + 0.2, 0.6))
    P.skin("core", "core_body", "K", shell, min_area=700.0, max_faces=5)
    # kingpin on its fold-away neck
    ky, kz = KING_HINGE
    P.add("king", "king_neck", "K", box(-5.0, 5.0, ky - 5.0, ky + 5.0, FIFTH_TOP + 3.8, kz + 4.0, 2.0)
          - cyl((0.0, ky, kz), (1, 0, 0), 1.8, 20.0, 0))
    P.add("king", "king_flange", "G", cyl((0.0, ky, FIFTH_TOP + 2.4), (0, 0, 1), 6.2, 2.8, 0.6))
    P.add("king", "king_pin", "G", cyl((0.0, ky, FIFTH_TOP - 2.8), (0, 0, 1), 3.9, 7.6, 0.4))
    P.add("core", "king_axle", "G", cyl((0.0, ky, kz), (1, 0, 0), 1.6, 11.0, 0.2))
    # coupling pipe: slides right into the block
    P.add("pipe", "pipe_ball", "G", __import__("build123d").Sphere(6.0).moved(__import__("build123d").Location((0, CUP_Y, PIPE_Z))))
    P.add("pipe", "pipe_neck", "K", cyl((0.0, CUP_Y + 7.0, PIPE_Z), (0, 1, 0), 4.2, 8.0, 0.0))
    P.add("pipe", "pipe_shaft", "G", cyl((0.0, (CUP_Y + 11.0 + y0 + 24.0) / 2, PIPE_Z), (0, 1, 0), PIPE_R, y0 + 13.0 - CUP_Y, 1.0))
    for i, (y, r) in enumerate(((CUP_Y + 13.0, 7.9), (CUP_Y + 22.0, 7.8))):
        P.add("pipe", f"pipe_collar{i}", "A" if i else "G", cyl((0.0, y, PIPE_Z), (0, 1, 0), r, 3.4, 0.7))
    P.add("core", "pipe_gland", "G", cyl((0.0, y0 - 1.5, PIPE_Z), (0, 1, 0), 11.0, 3.4, 0.8) - cyl((0.0, y0, PIPE_Z), (0, 1, 0), 8.2, 12.0, 0))
    # latch pins (retract into the block before the sides come off)
    for s, t in ((1, "R"), (-1, "L")):
        for i, y in enumerate(PINS[s]):
            a, b = sorted((s * 30.0, s * 103.6))
            P.add(f"pin_{t}", f"latch_{t}{i}", "G", cyl(((a + b) / 2, y, PIN_Z), (1, 0, 0), 4.0, b - a, 0.8), 0.05)
    cannons(P)
    for s, t in ((1, "R"), (-1, "L")):
        leg(P, s, t)
        hub(P, s, t)
    # a socket in the underside for each leg when it is plugged in for parking
    body_i = next(k for k, it in enumerate(P.links["core"]) if it[0] == "core_body")
    shell_ = P.links["core"][body_i][2]
    for s_, t_ in ((1, "R"), (-1, "L")):
        for _, _, part in P.links[f"leg_{t_}"]:
            b_ = part.moved(rig.location(leg_parked_matrix(s_))).bounding_box()
            if b_.max.Z > CORE_Z[0] + 0.1:
                shell_ = shell_ - box(b_.min.X - 0.2, b_.max.X + 0.2, b_.min.Y - 0.2, b_.max.Y + 0.2, CORE_Z[0] - 1, b_.max.Z + 0.3, 0)
    P.links["core"][body_i] = ("core_body", "K", solidify(shell_))
    return P.links


def cannons(P):
    py, pz = CANNON_PIN
    for s, t in ((1, "R"), (-1, "L")):
        bx = lambda a, b, *r: box(min(s * a, s * b), max(s * a, s * b), *r)  # noqa: E731
        post = kit.prism_x([(py - 8, CORE_Z[1] - 0.2), (py + 18, CORE_Z[1] - 0.2), (py + 7, pz + 6), (py - 7, pz + 6)],
                           min(s * 4.0, s * 11.0), max(s * 4.0, s * 11.0))
        P.add("core", f"cannon_post_{t}", "G", post - cyl((s * 8.0, py, pz), (1, 0, 0), 2.7, 12.0, 0))
        c = f"cannon_{t}"
        x = s * CANNON_X
        P.add(c, f"{c}_pin", "G", cyl((s * 11.0, py, pz), (1, 0, 0), 2.5, 7.0, 0.2), 0.05)
        breech = bx(14.0, 32.0, py - 12.0, py + 36.0, pz - 10.0, pz + 11.0, 4.0)
        breech = breech - bx(31.0, 33.0, py - 4.0, py + 28.0, pz - 3.0, pz + 3.0, 0)
        for k in range(3):
            breech = breech - bx(13.0, 33.0, py + 14.0 + 6 * k, py + 16.4 + 6 * k, pz + 8.0, pz + 13.0, 0)
        P.skin(c, f"{c}_breech", "B", breech, min_area=300.0, max_faces=3)
        P.add(c, f"{c}_lamp", "L", bx(30.6, 32.2, py - 3.0, py + 27.0, pz - 2.2, pz + 2.2, 0.4))
        P.add(c, f"{c}_cap", "W", bx(17.0, 29.0, py - 6.0, py + 12.0, pz + 10.4, pz + 13.4, 1.0))
        barrel = cyl((x, py - 62.0, pz), (0, 1, 0), 6.6, 102.0, 0.4) - cyl((x, py - 108.0, pz), (0, 1, 0), 4.2, 24.0, 0)
        P.add(c, f"{c}_barrel", "G", barrel)
        sleeve = cyl((x, py - 30.0, pz), (0, 1, 0), 9.0, 38.0, 1.6) - cyl((x, py - 30.0, pz), (0, 1, 0), 6.7, 60.0, 0)
        for k in range(4):
            sleeve = sleeve - bx(CANNON_X - 12, CANNON_X + 12, py - 44.0 + 8 * k, py - 41.0 + 8 * k, pz + 6.4, pz + 12.0, 0)
        P.add(c, f"{c}_sleeve", "K", sleeve)
        for k, (d, r, w) in enumerate(((76.0, 8.2, 5.0), (110.0, 9.4, 9.0))):
            ring = cyl((x, py - d, pz), (0, 1, 0), r, w, 1.2) - cyl((x, py - d, pz), (0, 1, 0), 4.2 if d > 100 else 6.7, w + 4, 0)
            P.add(c, f"{c}_ring{k}", "G" if k else "W", ring)


def leg(P, s, t):
    """A landing leg stored as a rail on the top of the block (the back of the backpack).  Parked, it pulls out of the
    rail and plugs into the socket under the block.  Winged, it swings down on its lower end as a rear stand."""
    x = s * LEG_X
    name = f"leg_{t}"
    bar = box(x - 5.0, x + 5.0, 300.2, 448.0, CORE_Z[1] - 3.8, CORE_Z[1] + 3.6, 2.0)
    for k in range(5):
        bar = bar - box(x - 2.0, x + 2.0, 318.0 + 20 * k, 328.0 + 20 * k, CORE_Z[1] + 2.4, CORE_Z[1] + 6, 0)
    bar = bar - cyl((x, PROP_PIVOT_Y, CORE_Z[1]), (1, 0, 0), 1.65, 14.0, 0)
    P.add(name, f"{name}_bar", "G", bar)
    P.add(name, f"{name}_foot", "K", box(x - 7.0, x + 7.0, 292.4, 300.0, CORE_Z[1] - 4.0, CORE_Z[1] + 6.0, 2.0))


def leg_parked_matrix(s):
    """Stored rail -> standing under the block: foot on the road, top in the socket in the block's underside."""
    x = s * LEG_X
    turn = rig.R((1, 0, 0), 90.0, (x, 368.0, CORE_Z[1]))
    q = rig.apply(turn, np.array([[x, 292.4, CORE_Z[1]]]))
    return rig.T(0.0, LEG_Y - q[0][1], -q[0][2]) @ turn


def prop_angle(part):
    """Swing (degrees from stored) that puts the foot of a winged leg on the floor behind the robot."""
    base = core_matrix()
    low = lambda a: part.moved(rig.location(base @ rig.R((1, 0, 0), a, (0, PROP_PIVOT_Y, CORE_Z[1])))).bounding_box().min.Z  # noqa: E731
    lo, hi = 180.0, 270.0                    # 180 hangs straight down (too long), 270 sticks straight out behind
    assert low(lo) < 0.0 < low(hi)
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if low(mid) < 0.0 else (lo, mid)
    return hi


def hub(P, s, t):
    """Wing hub: a flat tongue on each side of the block that slides into the open root of a shut wing."""
    m = np.linalg.inv(core_matrix()) @ (wing_matrix() if s > 0 else mirrored(wing_matrix()))
    # drawn in pod coordinates (right side), then carried to the block's trailer pose through the winged placement
    u = lambda a: YM - a                     # distance a out along the wing  # noqa: E731
    gx = (XH + SLIDE_X - 5.6, XH + SLIDE_X + 5.6)
    tongue = box(gx[0], gx[1], u(30.0), u(-9.0), 134.0, 186.0, 2.0)
    for a_ in PEGS:
        tongue = tongue - cyl((XH + SLIDE_X, u(a_), 160.0), (1, 0, 0), 2.1, 30.0, 0)
    place = m if s > 0 else m @ MIRROR
    tongue = tongue.moved(rig.location(place)) if s > 0 else mirror_part(tongue).moved(rig.location(m))
    root = rig.apply(core_matrix() @ np.eye(4), np.array([[0.0, 0.0, 0.0]]))  # noqa: F841
    # neck from the side of the block to the tongue (built on the standing robot, then carried back)
    x0, x1 = CORE_X + 0.02, 58.0
    neck = box(min(s * x0, s * x1), max(s * x0, s * x1), HUB_Y_ROBOT - 8.0, HUB_Y_ROBOT + 8.0, ROOT_AT[2] - 20.0, ROOT_AT[2] + 14.0, 3.0)
    neck = neck.moved(rig.location(np.linalg.inv(core_matrix())))
    P.add(f"hub_{t}", f"hub_tongue_{t}", "G", tongue)
    P.add(f"hub_{t}", f"hub_neck_{t}", "K", neck)


# ================================================================================================ whole assemblies
def trailer_items(parked=False):
    """[(name, colour, part, link)] of the whole trailer, driving (or parked on its legs)."""
    pods = both_pods(pod_parts())
    core = core_parts()
    out = []
    for side, links in pods.items():
        out += [(f"{n}_{side}", c, p, f"{k}_{side}") for k, v in links.items() for n, c, p in v]
    for k, v in core.items():
        if k.startswith("hub_"):
            continue                                       # the hubs ride inside the block until winged
        m = leg_parked_matrix(1 if k.endswith("R") else -1) if parked and k.startswith("leg_") else None
        out += [(n, c, p if m is None else p.moved(rig.location(m)), k) for n, c, p in v]
    return out


WING_DONE = {"slide": 1.0, "roof": 1.0, "end": 1.0, "fan": 1.0, "gear": 1.0, "shut": 1.0}


def core_stowed(links):
    """The middle block as it rides on the robot (still in trailer coordinates): pins and pipe in, kingpin folded."""
    mats = {"pipe": rig.T(0.0, 38.0, 0.0), "pin_R": rig.T(-PIN_PULL, 0.0, 0.0), "pin_L": rig.T(PIN_PULL, 0.0, 0.0),
            "king": rig.R((1, 0, 0), 90.0, (0.0, *KING_HINGE)),
            "cannon_R": rig.R((1, 0, 0), CANNON_TILT, (0.0, *CANNON_PIN)),
            "cannon_L": rig.R((1, 0, 0), CANNON_TILT, (0.0, *CANNON_PIN))}
    return {k: mats.get(k, np.eye(4)) for k in links}


def winged_items(prop=True):
    """Everything the trailer becomes, placed on the standing robot."""
    pods = pod_parts()
    mats = pod_links(WING_DONE)
    w = wing_matrix()
    out = []
    for side in "RL":
        for k, v in pods.items():
            m = w @ mats[k]
            if side == "R":
                out += [(f"{n}_R", c, p.moved(rig.location(m)), f"{k}_R") for n, c, p in v]
            else:
                out += [(f"{n}_L", c, mirror_part(p).moved(rig.location(mirrored(m))), f"{k}_L") for n, c, p in v]
    core = core_parts()
    stow = core_stowed(core)
    if prop:
        for t in "RL":
            a = prop_angle(Compound(children=[p.moved(rig.location(np.eye(4))) for _, _, p in core[f"leg_{t}"]]))
            stow[f"leg_{t}"] = rig.R((1, 0, 0), a, (0, PROP_PIVOT_Y, CORE_Z[1]))
    for k, v in core.items():
        m = core_matrix() @ stow[k]
        out += [(n, c, p.moved(rig.location(m)), k) for n, c, p in v]
    return out
