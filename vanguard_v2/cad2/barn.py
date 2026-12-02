"""
Barn-door trailer (reference_v20): a plain box that opens down the middle.  Nothing comes off; every moving part
stays on a joint.

  core        the middle block with the cannon trunnions          -> the backpack
  link0/1     two swing links a side (a parallelogram)           push each wall out from the core
  block       front corner post with its lamp                    -> the lamp block beside the backpack
  yoke        universal joint: upright pin (door swing) + side pin (wing lift)
  upA         front half of the side wall                        -> upper wing
  roofA/B     half roofs: fold down inside
  upB         rear half of the side wall on a piano hinge: folds behind to shorten the upper wing
  endB        half of the rear door: folds flat inside
  tipA        pointed plate that lies on the roof while towing and slides out as the upper wing tip
  carriage    slides along a groove under the wall
  lower       rear skirt below the wall                          -> lower wing, hung from the carriage pin
  wheels      three wheels on one beam that slides up inside the skirt
  floor       floor flap: closes the box, folds up over the wheels; its underside is the front of the lower wing
  tipL        pointed plate under the floor that slides out as the lower wing tip
  cannon      swings up and forward on the core's trunnions
  coupler     pipe and kingpin under the front, swings down to hang under the backpack

Frame = truck frame (road Z=0, +Y to the tail).  The right side (+X) is built; the left is its mirror.  Every motion
is a turn about a modelled pin or a slide along a modelled guide.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Location, Sphere  # noqa: E402

import greeble  # noqa: E402
import kit  # noqa: E402
import rig  # noqa: E402
import trailer2 as old  # noqa: E402
import wing as W  # noqa: E402  (Parts, wheel, mirror helpers)
import barn_locks  # noqa: E402
import barn_tail  # noqa: E402
from truckform import box, cyl  # noqa: E402

XO, XI = 106.0, 101.0
Y0, YM, Y1 = 235.0, 460.0, 668.0       # front, book hinge, tail
Z_BOT, Z_SPLIT, Z_TOP = 44.0, 121.8, 219.0
ZR, ROOF_X = 215.0, 100.5              # roof underside, roof hinge
XH = 94.2                              # book hinge: shut, the rear half lies at x 82.4..96.4
H = np.array((95.0, 243.0))            # upright door pin (x, y)
PITCH_AT = (243.0, 170.0)              # wing-lift pin (y, z), pointing sideways while the door is shut
LINK_FROM = (70.0, 262.0)              # core end of the swing links
LINK_L, LINK_SWING = 24.0, 65.0
LINK_Z = ((147.0, 153.0), (183.0, 189.0))
WHEEL_Y = (524.0, 580.0, 636.0)
POST_Y = (552.0, 608.0)
WHEEL_X, WHEEL_R, WHEEL_UP = 94.4, 26.0, 48.0
CARRY_PIN = (471.0, 112.0)             # (y, z)
CARRY_RUN = 223.0
FLOOR_PIN = (81.6, 48.0)               # (x, z)
TIP_RUN = 60.0
CAN_PIN = (268.0, 236.0)               # (y, z)
CAN_X = 25.0
CAN_UP = 118.0
CAN_SPLAY = 14.0                       # slant of each trunnion (degrees)
CAN_Q = 14.7                           # where each trunnion axis is taken, out from the middle
COUPLER_PIN = (243.0, 122.0)           # (y, z)
PIPE_Z, CUP_Y, FIFTH_Y, FIFTH_TOP = 131.0, 215.0, 321.5, 120.0
UP_LIFT = 14.0
LOWER_ANGLE = 34.0                      # swept X-wing lower blade angle below level (0.0mm3 wheel clearance!)


def solid(shape, min_vol=0.3):
    return W.solidify(shape, min_vol)


def ybox(x0, x1, y0, y1, z0, z1, c=0.0):
    return box(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), c)


def pin_x(y, z, x0, x1, r):
    return cyl(((x0 + x1) / 2, y, z), (1, 0, 0), r, abs(x1 - x0), min(0.3, r / 4))


def pin_y(x, z, y0, y1, r):
    return cyl((x, (y0 + y1) / 2, z), (0, 1, 0), r, abs(y1 - y0), min(0.3, r / 4))


def pin_z(x, y, z0, z1, r):
    return cyl((x, y, (z0 + z1) / 2), (0, 0, 1), r, abs(z1 - z0), min(0.3, r / 4))


def sift(items, tool):
    """Cut a tool out of a list of (name, colour, part)."""
    out = []
    for n, c, p in items:
        q = solid(p - tool, 0.1)
        if q is not None:
            out.append((n, c, q))
    return out


# ------------------------------------------------------------------------------------------------ painted side faces
class Face:
    """A side plate being dressed on its outer face (x = 106): inlaid colours standing a little proud."""

    def __init__(self, P, link, name, colour, shell):
        self.P, self.link, self.name, self.colour, self.shell = P, link, name, colour, shell
        self.inserts = []
        self.bb = shell.bounding_box()

    def paint(self, tag, pts, colour, proud=0.5, depth=1.4):
        """pts are (Y, Z).  Only the part that falls on the plate is kept."""
        pocket = kit.prism_x(pts, XO - depth, XO + 3.0)
        window = ybox(XO - depth, XO + max(proud, 0.0), self.bb.min.Y, self.bb.max.Y, self.bb.min.Z, self.bb.max.Z)
        sheet = kit.prism_x(pts, XO - depth, XO + max(proud, 0.0))
        self.shell = solid(self.shell - pocket)
        self.inserts = sift(self.inserts, pocket)
        ins = solid(sheet & window, 0.5)
        if ins is not None:
            self.inserts.append((f"{self.name}_{tag}", colour, ins))

    def cut(self, tool):
        self.shell = solid(self.shell - tool)
        self.inserts = sift(self.inserts, tool)

    def slats(self, tag, y0, y1, z0, n, pitch=6.4, shear=8.0):
        self.paint(f"{tag}_bed", [(y0, z0), (y1, z0), (y1 + shear, z0 + n * pitch), (y0 + shear, z0 + n * pitch)], "K", -0.9, 2.4)
        for k in range(n):
            z = z0 + k * pitch + 1.2
            s = shear * (z - z0) / (n * pitch)
            self.inserts.append((f"{self.name}_{tag}{k}", "G", kit.prism_x(
                [(y0 + s + 1.0, z), (y1 + s - 1.0, z), (y1 + s + 0.2, z + 3.0), (y0 + s + 2.2, z + 3.0)], XO - 2.4, XO - 0.2)))

    def lamp(self, tag, pts, grow=2.2):
        cy, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        wy = max(p[0] for p in pts) - min(p[0] for p in pts)
        wz = max(p[1] for p in pts) - min(p[1] for p in pts)
        outer = [(cy + (y - cy) * (1 + 2 * grow / max(wy, 3)), cz + (z - cz) * (1 + 2 * grow / max(wz, 3))) for y, z in pts]
        self.paint(f"{tag}_bezel", outer, "G", 1.2)
        self.paint(f"{tag}_glass", pts, "L", 1.7)

    def groove(self, a, b):
        self.cut(kit.prism_x(kit.line(a, b, 1.0), XO - 0.9, XO + 3.0))

    def done(self, rivets=True):
        shell, extra = self.shell, []
        if rivets:
            shell, extra = greeble.detail(shell, min_area=1500.0, max_faces=1, inset=2.4)
        self.P.add(self.link, self.name, self.colour, shell)
        for n, c, p in self.inserts:
            self.P.add(self.link, n, c, p, 0.1)
        for i, r in enumerate(extra):
            if r.bounding_box().max.X > XO - 0.8:
                self.P.add(self.link, f"{self.name}_rivet{i}", "G", r, 0.05)


def stripes(f):
    """The bands that run the whole length of the trailer: white top rail, red light stripe, white lower step."""
    f.paint("rail", [(Y0 - 2, 208.0), (Y1 + 2, 208.0), (Y1 + 2, 222.0), (Y0 - 2, 222.0)], "W", 1.4)
    f.paint("red", [(Y0 - 2, 178.0), (268.0, 178.0), (286.0, 190.0), (Y1 + 2, 190.0), (Y1 + 2, 203.0), (281.0, 203.0),
                    (263.0, 191.0), (Y0 - 2, 191.0)], "A", 1.2)
    f.paint("redline", [(Y0 - 2, 183.4), (269.6, 183.4), (287.6, 195.4), (Y1 + 2, 195.4), (Y1 + 2, 198.2), (286.0, 198.2),
                        (268.0, 186.2), (Y0 - 2, 186.2)], "W", 1.9, 2.0)
    f.paint("step", [(Y0 - 2, 137.0), (292.0, 137.0), (306.0, 126.0), (Y1 + 2, 126.0), (Y1 + 2, 139.0), (310.0, 139.0),
                     (296.0, 150.0), (Y0 - 2, 150.0)], "W", 1.4)


# ------------------------------------------------------------------------------------------------ the side wall
def t_groove(y0, y1):
    return ybox(102.65, 104.35, y0, y1, Z_SPLIT - 1.0, Z_SPLIT + 2.0) + ybox(101.9, 105.1, y0, y1, Z_SPLIT + 1.6, Z_SPLIT + 4.6)


def wall_a(P):
    shell = ybox(XI, XO, Y0, YM - 0.4, Z_SPLIT, Z_TOP)
    shell = shell + ybox(88.0, XI + 0.2, Y0, Y0 + 3.0, Z_SPLIT, Z_TOP)                       # front lip
    shell = shell - t_groove(YM + 2.0 - CARRY_RUN, YM + 1)                                              # the carriage groove
    f = Face(P, "upA", "a_wall", "B", solid(shell))
    stripes(f)
    f.paint("panel", [(330.0, 150.0), (446.0, 150.0), (446.0, 170.0), (432.0, 183.0), (346.0, 183.0)], "B", 1.4, 1.2)
    outline, holes = old.emblem(392.0, 164.0, 15.5)
    f.paint("badge", outline, "W", 2.2, 1.8)
    for k, h in enumerate(holes):
        f.paint(f"badge_cut{k}", h, "B", 1.4, 0.8)
    f.slats("vent", 250.0, 300.0, 152.0, 4, 6.0, 8.0)
    f.lamp("lamp_front", [(312.0, 154.0), (320.0, 154.0), (320.0, 176.0), (312.0, 176.0)])
    f.lamp("lamp_low", [(336.0, 129.4), (388.0, 129.4), (385.0, 135.6), (339.0, 135.6)])
    for a, b in (((326.0, 142.0), (326.0, 187.0)), ((452.0, 141.0), (452.0, 188.0)), ((326.0, 187.0), (452.0, 187.0)),
                 ((240.0, 168.0), (300.0, 168.0)), ((330.0, 205.8), (452.0, 205.8))):
        f.groove(a, b)
    f.done()
    for k, y in enumerate((322.0, 406.0)):
        P.add("upA", f"a_bolt{k}", "G", pin_x(y, 145.0, XO - 0.4, XO + 1.0, 1.8), 0.05)


def wall_b(P):
    shell = solid(ybox(XI, XO, YM + 0.4, Y1, Z_SPLIT, Z_TOP) - t_groove(YM - 1, YM + 20.4))
    f = Face(P, "upB", "b_wall", "B", shell)
    stripes(f)
    f.paint("wedge", [(470.0, 142.0), (548.0, 142.0), (586.0, 186.0), (470.0, 186.0)], "G", 0.9)
    f.paint("white", [(560.0, 142.0), (620.0, 142.0), (646.0, 172.0), (646.0, 186.0), (598.0, 186.0)], "W", 1.3)
    f.slats("vent", 486.0, 528.0, 150.0, 5, 6.2, 10.0)
    f.lamp("lamp_tail", [(656.0, 146.0), (662.0, 146.0), (662.0, 184.0), (656.0, 184.0)])
    f.lamp("lamp_low", [(566.0, 129.4), (610.0, 129.4), (607.0, 135.6), (569.0, 135.6)])
    for a, b in (((468.0, 141.0), (468.0, 188.0)), ((648.0, 141.0), (648.0, 188.0)), ((470.0, 205.8), (660.0, 205.8))):
        f.groove(a, b)
    f.done()


BOOK_Z = {"A": ((126.0, 134.0), (219.2, 221.0)), "B": ((134.4, 142.4), (221.2, 223.0))}


def book_hinge(P):
    """The piano hinge of the upper wall: barrels at the bottom, flat straps on the roof, each on its own wall."""
    for half, link, s in (("A", "upA", -1.0), ("B", "upB", 1.0)):
        for k, (z0, z1) in enumerate(BOOK_Z[half]):
            bore = pin_z(XH, YM, z0 - 3, z1 + 3, 1.1)
            P.add(link, f"{half}_knuckle{k}", "G", pin_z(XH, YM, z0, z1, 3.4) - bore, 0.05)
            ya, yb = sorted((YM + s * 0.4, YM + s * 4.0))
            P.add(link, f"{half}_leaf{k}", "G", ybox(XH + 1.6, XI + 0.6, ya, yb, z0, z1) - bore, 0.05)
            if k:                                   # the roof strap turns down onto the wall's top edge
                P.add(link, f"{half}_drop{k}", "G", ybox(XI + 0.1, XI + 1.6, ya, yb, Z_TOP, z1), 0.05)
    P.add("upA", "book_pin_low", "G", pin_z(XH, YM, 126.0, 142.4, 1.0), 0.05)
    P.add("upA", "book_pin_top", "G", pin_z(XH, YM, 219.2, 223.0, 1.0), 0.05)


def roof_flap(P, link, y0, y1, designs, notch=None):
    plate = ybox(2.0, ROOF_X, y0, y1, ZR, Z_TOP)
    if notch:
        plate = plate - ybox(0.0, notch[0], y0 - 1, notch[1], ZR - 2, Z_TOP + 2)
    for z0, z1 in (BOOK_Z["A"][0], BOOK_Z["B"][0]):                                   # round the lower hinge leaves
        plate = plate - ybox(ROOF_X - (ZR - z0) - 0.4, ROOF_X - (ZR - z1) + 0.4, YM - 5.0, YM + 5.0, ZR - 2, Z_TOP + 2)
    plate = plate - ybox(XH - 4.4, ROOF_X + 1, YM - 5.0, YM + 5.0, ZR - 2, Z_TOP + 2)
    inserts = []
    whole = plate
    for i, (pts, colour) in enumerate(designs):                  # all flush: folded, the flap lies in a 4 mm layer
        xy = [(x, y) for y, x in pts]
        pocket = kit.prism_z(xy, Z_TOP - 1.4, Z_TOP + 3)
        pad = solid(whole & kit.prism_z(xy, Z_TOP - 1.4, Z_TOP), 0.5)
        plate = solid(plate - pocket)
        inserts = sift(inserts, pocket)
        if pad is not None:
            inserts.append((f"{link}_pad{i}", colour, pad))
    P.add(link, f"{link}_plate", "B", solid(plate))
    for n, c, p in inserts:
        P.add(link, n, c, p, 0.1)


def roofs(P):
    a = [([(258.0, 52.0), (330.0, 52.0), (340.0, 94.0), (258.0, 94.0)], "W"),
         ([(262.0, 60.0), (322.0, 60.0), (326.0, 84.0), (262.0, 84.0)], "G"),
         ([(346.0, 58.0), (452.0, 58.0), (452.0, 94.0), (356.0, 94.0)], "W"),
         ([(310.0, 46.0), (452.0, 46.0), (452.0, 53.0), (316.0, 53.0)], "A"),
         ([(356.0, 30.0), (388.0, 30.0), (388.0, 40.0), (356.0, 40.0)], "K")]
    roof_flap(P, "roofA", 252.0, YM - 0.8, a, notch=(38.0, 292.0))
    b = [([(470.0, 58.0), (566.0, 58.0), (566.0, 94.0), (470.0, 94.0)], "W"),
         ([(470.0, 46.0), (660.0, 46.0), (660.0, 53.0), (470.0, 53.0)], "A"),
         ([(576.0, 58.0), (660.0, 58.0), (660.0, 94.0), (588.0, 94.0)], "W"),
         ([(590.0, 64.0), (648.0, 64.0), (648.0, 84.0), (596.0, 84.0)], "G"),
         ([(482.0, 10.0), (560.0, 10.0), (554.0, 34.0), (488.0, 34.0)], "G"),
         ([(600.0, 14.0), (640.0, 14.0), (640.0, 30.0), (600.0, 30.0)], "L")]
    roof_flap(P, "roofB", YM + 0.8, Y1 - 0.4, b)


# the pointed tips, drawn as (Y, x) on the roof and on the floor
TIP_A = [(345.0, 30.0), (398.0, 30.0), (455.0, 80.0), (455.0, 94.0), (345.0, 94.0)]
TIP_L = [(555.0, 22.0), (606.0, 22.0), (660.0, 54.0), (660.0, 66.0), (555.0, 66.0)]


def tip_plate(P, link, outline, z0, z1):
    """A pointed plate: white, with a yellow blade of light along its slanted edge, and a stop ear at its tail."""
    body = kit.prism_z([(x, y) for y, x in outline], z0, z1)
    (y_a, x_a), (y_b, x_b) = outline[1], outline[2]
    d = np.array((y_b - y_a, x_b - x_a))
    d = d / np.linalg.norm(d)
    nrm = np.array((-d[1], d[0]))                      # into the plate from the slanted edge
    glow = [(y_a + 6 * d[0], x_a + 6 * d[1]), (y_b, x_b), outline[3], (outline[3][0] - 13.0, outline[3][1]),
            (y_b - 4 * d[0] + 11 * nrm[0], x_b - 4 * d[1] + 11 * nrm[1]),
            (y_a + 18 * d[0] + 11 * nrm[0], x_a + 18 * d[1] + 11 * nrm[1])]
    lamp_ = kit.prism_z([(x, y) for y, x in glow], z0 - 1, z1 + 1)
    P.add(link, f"{link}_blade", "W", solid(body - lamp_))
    P.add(link, f"{link}_point", "L", solid(body & lamp_, 0.1), 0.1)
    y0, xlo, xhi = outline[0][0], outline[0][1], outline[-1][1]
    for k, (a, b) in enumerate(((xlo - 1.6, xlo + 0.4), (xhi - 0.4, xhi + 1.6))):
        P.add(link, f"{link}_ear{k}", "A", ybox(a, b, y0, y0 + 5.0, z0, z1), 0.05)


def tips(P):
    tip_plate(P, "tipA", TIP_A, Z_TOP + 0.05, Z_TOP + 2.8)
    # guide rails with lips on the roof flap; the tip's tail ears hit their near end at full travel
    for k, (x0, x1, l0, l1) in enumerate(((25.0, 29.95, 29.9, 31.6), (94.05, 98.4, 92.4, 94.1))):
        rail = ybox(x0, x1, 410.0, 450.0, Z_TOP - 0.05, Z_TOP + 3.9)
        lip = ybox(l0, l1, 410.0, 450.0, Z_TOP + 2.95, Z_TOP + 3.9)
        P.add("roofA", f"tip_guide{k}", "G", solid(rail + lip))


# ------------------------------------------------------------------------------------------------ skirt, wheels, floor
def carriage(P):
    """A flush corner block that runs in the groove under the wall; the skirt hangs from its pin."""
    y0, y1 = YM + 2.0, YM + 20.0
    plate = ybox(XI, XO, y0, y1, 103.0, Z_SPLIT - 0.2)
    tongue = ybox(102.9, 104.1, y0, y1, Z_SPLIT - 0.4, Z_SPLIT + 2.3) + ybox(102.2, 104.8, y0, y1, Z_SPLIT + 2.0, Z_SPLIT + 4.3)
    c = solid(plate + tongue)
    P.add("carriage", "carriage", "G", c - pin_x(CARRY_PIN[0], CARRY_PIN[1], 90.0, 104.0, 2.7))
    P.add("carriage", "carriage_pin", "G", pin_x(CARRY_PIN[0], CARRY_PIN[1], 96.9, 104.2, 2.5), 0.05)
    P.add("carriage", "carriage_cap", "W", ybox(XO - 0.1, XO + 1.4, y0 + 4.0, y1 - 4.0, 106.0, 116.0, 0.5), 0.05)


def lower_skirt(P):
    shell = ybox(XI, XO, YM + 0.4, Y1, Z_BOT, Z_SPLIT - 0.2)
    shell = shell - ybox(100.0, XO + 3, YM + 1.6, YM + 20.4, 102.6, Z_SPLIT + 1)               # the carriage corner
    f = Face(P, "lower", "l_wall", "B", solid(shell))
    f.paint("white", [(Y0, 100.0), (484.0, 100.0), (512.0, 74.0), (Y1 + 2, 74.0), (Y1 + 2, 86.0), (517.0, 86.0),
                      (489.0, 112.0), (Y0, 112.0)], "W", 1.4)
    f.paint("dark", [(Y0, 40.0), (478.0, 40.0), (484.0, 96.0), (Y0, 96.0)], "G", 0.8)
    f.paint("upper", [(530.0, 90.0), (640.0, 90.0), (660.0, 108.0), (660.0, 115.0), (530.0, 115.0), (516.0, 102.0)], "B", 1.8, 1.4)
    f.paint("belly", [(520.0, 44.0), (650.0, 44.0), (636.0, 60.0), (534.0, 60.0)], "G", 1.0)
    f.slats("vent", 530.0, 556.0, 46.0, 2, 5.6, 4.0)
    f.paint("red", [(Y0, 90.0), (488.0, 90.0), (514.0, 64.0), (Y1 + 2, 64.0), (Y1 + 2, 71.0), (517.0, 71.0), (491.0, 97.0), (Y0, 97.0)], "A", 1.7, 1.4)
    f.lamp("lamp0", [(546.0, 96.0), (586.0, 96.0), (590.0, 104.0), (550.0, 104.0)])
    f.lamp("lamp1", [(612.0, 96.0), (640.0, 96.0), (644.0, 104.0), (616.0, 104.0)])
    f.lamp("lamp_rear", [(658.0, 56.0), (663.0, 56.0), (663.0, 70.0), (658.0, 70.0)])
    for a, b in (((466.0, 60.0), (466.0, 96.0)), ((526.0, 78.0), (526.0, 88.0)), ((476.0, 108.0), (500.0, 116.0))):
        f.groove(a, b)
    f.done()
    cy_, cz_ = CARRY_PIN                                  # the strap behind the carriage that hangs the skirt on its pin
    strap = ybox(97.0, XI + 0.2, cy_ - 5.0, cy_ + 5.0, 92.0, cz_, 0.0) + pin_x(cy_, cz_, 97.0, XI - 0.1, 4.2)
    P.add("lower", "carry_strap", "K", solid(strap - pin_x(cy_, cz_, 90.0, 104.0, 2.65)), 0.05)
    fx, fz = FLOOR_PIN
    for k, (ya, yb) in enumerate(((YM + 0.6, YM + 5.4), (Y1 - 5.4, Y1 - 0.2))):      # end ribs that carry the floor pin
        rib = ybox(fx - 2.4, XI + 0.2, ya, yb, Z_BOT, 51.6, 0.6) - pin_y(fx, fz, ya - 2, yb + 2, 1.5)
        P.add("lower", f"floor_rib{k}", "K", rib)
        P.add("lower", f"floor_pin{k}", "G", pin_y(fx, fz, ya, yb + 2.0 if k == 0 else yb, 1.35) if k == 0 else
              pin_y(fx, fz, ya - 2.0, yb, 1.35), 0.05)


def floor_flap(P):
    fx, fz = FLOOR_PIN
    plate = ybox(11.6, fx - 0.1, YM + 5.8, Y1 - 6.1, Z_BOT, fz)
    designs = [([(466.0, 11.0), (662.0, 11.0), (662.0, 20.0), (466.0, 20.0)], "B"),
               ([(466.0, 24.0), (560.0, 24.0), (600.0, 46.0), (662.0, 46.0), (662.0, 76.0), (560.0, 76.0), (466.0, 58.0)], "W"),
               ([(466.0, 62.0), (560.0, 78.0), (662.0, 78.0), (662.0, 79.6), (466.0, 79.6)], "B"),
               ([(476.0, 34.0), (566.0, 34.0), (590.0, 46.0), (484.0, 46.0)], "A"),
               ([(484.0, 52.0), (540.0, 58.0), (538.0, 64.0), (484.0, 58.0)], "K")]
    ins = []
    whole = plate
    for i, (pts, colour) in enumerate(designs):                        # flush with the underside
        xy = [(x, y) for y, x in pts]
        pocket = kit.prism_z(xy, Z_BOT - 3, Z_BOT + 1.3)
        pad = solid(whole & kit.prism_z(xy, Z_BOT, Z_BOT + 1.3), 0.5)
        plate = solid(plate - pocket)
        ins = sift(ins, pocket)
        if pad is not None:
            ins.append((f"floor_pad{i}", colour, pad))
    bore = pin_y(fx, fz, YM, Y1, 1.5)
    P.add("floor", "floor_plate", "B", solid(plate - bore))
    for n, c, p in sift(ins, bore):
        P.add("floor", n, c, p, 0.1)
    tip_plate(P, "tipL", TIP_L, Z_BOT - 2.8, Z_BOT - 0.05)
    for k, (x0, x1, l0, l1) in enumerate(((16.0, 21.95, 21.9, 23.6), (66.05, 70.4, 64.4, 66.1))):
        rail = ybox(x0, x1, 620.0, 655.0, Z_BOT - 3.9, Z_BOT + 0.05)
        lip = ybox(l0, l1, 620.0, 655.0, Z_BOT - 3.9, Z_BOT - 2.95)
        P.add("floor", f"floor_guide{k}", "G", solid(rail + lip))


# ------------------------------------------------------------------------------------------------ links, block, yoke
def link_end(theta):
    t = np.radians(theta)
    return np.array((LINK_FROM[0] + LINK_L * np.sin(t), LINK_FROM[1] + LINK_L * np.cos(t)))


def swing_links(P):
    """Two flat links with round pivot bosses, like the close-up in the reference."""
    for k, (z0, z1) in enumerate(LINK_Z):
        name = f"link{k}"
        a, b = np.array(LINK_FROM), link_end(0.0)
        bar = ybox(a[0] - 3.6, a[0] + 3.6, a[1], b[1], z0 + 0.6, z1 - 0.6, 0.8)
        for q in (a, b):
            bar = bar + pin_z(q[0], q[1], z0, z1, 5.6)
        for q in (a, b):
            bar = bar - pin_z(q[0], q[1], z0 - 3, z1 + 3, 2.15)
        stripe = ybox(a[0] - 1.4, a[0] + 1.4, a[1] + 6.4, b[1] - 6.4, z1 - 1.2, z1 + 0.05)
        recess = pin_z(a[0], a[1], z0 - 1.0, z0 + 2.4, 3.35) if k == 0 else pin_z(a[0], a[1], z1 - 2.4, z1 + 1.0, 3.35)
        P.add(name, f"{name}_bar", "G", solid(bar - stripe - recess))
        P.add(name, f"{name}_stripe", "W", ybox(a[0] - 1.4, a[0] + 1.4, a[1] + 6.4, b[1] - 6.4, z1 - 1.2, z1 - 0.1), 0.05)


def corner_block(P):
    """The front corner post with the tall lamp; it hangs on the far ends of the links and carries the door pin."""
    b = link_end(0.0)
    pillar = ybox(56.0, 84.0, Y0, Y0 + 8.6, 141.0, 214.0, 3.0)
    pillar = pillar - ybox(63.0, 77.0, Y0 - 1, Y0 + 2.0, 148.0, 207.0)
    out = [("pillar", "B", pillar), ("pillar_bed", "G", ybox(63.0, 77.0, Y0 + 1.2, Y0 + 2.0, 148.0, 207.0)),
           ("pillar_lamp", "L", ybox(66.0, 74.0, Y0 - 0.4, Y0 + 1.3, 152.0, 203.0, 0.8)),
           ("pillar_cap", "W", ybox(56.0, 84.0, Y0 + 0.4, Y0 + 16.8, 213.9, Z_TOP, 1.6)),
           ("pillar_foot", "W", ybox(56.0, 84.0, Y0, Y0 + 8.6, Z_SPLIT + 8.0, 141.1, 2.0)),
           ("pillar_web", "K", ybox(74.0, 83.0, Y0 + 8.4, Y0 + 13.0, 131.0, 214.2))]
    for k, (z0, z1) in enumerate(((140.2, 146.8), (189.2, 195.8))):          # two forks: to the links and to the door pin
        fork = ybox(78.0, H[0] + 1.0, H[1] - 4.6, H[1] + 4.6, z0, z1, 1.0)
        rear = ybox(66.4, 73.6, Y0 + 8.4, b[1] + 3.6, z0, z1, 1.0) + ybox(66.4, 82.0, Y0 + 8.4, H[1] + 3.0, z0, z1)
        part = solid(fork + rear + pin_z(b[0], b[1], z0, z1, 5.0))
        part = part - pin_z(H[0], H[1], 100.0, 250.0, 2.65)
        out.append((f"fork{k}", "K", solid(part)))
    out.append(("link_pin0", "G", pin_z(b[0], b[1], 146.6, 153.2, 2.0)))
    out.append(("link_pin1", "G", pin_z(b[0], b[1], 182.8, 189.4, 2.0)))
    out.append(("door_pin", "G", pin_z(H[0], H[1], 140.2, 195.8, 2.5)))
    out.append(("roof_cap", "B", solid(ybox(0.4, 56.4, Y0 + 0.2, 251.6, 214.0, Z_TOP, 1.0))))
    out.append(("roof_cap_pad", "W", ybox(10.0, 48.0, Y0 + 3.0, 249.0, Z_TOP - 0.4, Z_TOP + 1.0, 0.4)))
    for n, c, p in out:
        P.add("block", n, c, p, 0.05)


def yoke(P):
    """Knuckle on the upright door pin, with the wing-lift boss pointing into the wall."""
    py, pz = PITCH_AT
    knuckle = pin_z(H[0], H[1], 147.2, 188.8, 4.6)
    disc = pin_x(py, pz, H[0] + 2.6, XI - 0.1, 7.6)
    body = solid(knuckle + disc) - pin_z(H[0], H[1], 100.0, 250.0, 2.65)
    P.add("yoke", "yoke_knuckle", "G", solid(body))
    P.add("yoke", "lift_pin", "G", pin_x(py, pz, XI - 0.4, XI + 3.2, 3.0), 0.05)


ROOF_KNUCKLES = {"A": ((300.0, 316.0), (368.0, 384.0), (424.0, 440.0)), "B": ((486.0, 502.0), (554.0, 570.0), (622.0, 638.0))}
END_KNUCKLES = ((140.0, 150.0), (186.0, 196.0))
KNUCKLE_R, PIN_BORE = 2.4, 1.0


def knuckle_hinge(links, tag, wall, flap, axis_cyl, lanes_wall, lanes_flap, line):
    """Interleaved knuckles on one hinge line: `wall` keeps lanes_wall, `flap` keeps lanes_flap, a filament pin
    through all of them (it belongs to the wall).  axis_cyl(a, b, r) is a cylinder on the hinge line from a to b."""
    for mine, theirs, link in ((lanes_wall, lanes_flap, wall), (lanes_flap, lanes_wall, flap)):
        for a_, b_ in theirs:                               # room for the other side's knuckles
            links[link] = sift(links[link], axis_cyl(a_ - 0.25, b_ + 0.25, KNUCKLE_R + 0.25))
        links[link] = sift(links[link], axis_cyl(line[0], line[1], PIN_BORE))
        for k, (a_, b_) in enumerate(mine):
            kn = solid(axis_cyl(a_, b_, KNUCKLE_R) - axis_cyl(a_ - 1, b_ + 1, PIN_BORE))
            links[link].append((f"{tag}_knuckle_{link}{k}", "G", kn))
    links[wall].append((f"{tag}_pin", "G", axis_cyl(line[0] + 0.1, line[1] - 0.1, PIN_BORE - 0.1)))


def hinges(P):
    for half in "AB":
        y_wall = {"A": ((318.0, 332.0), (386.0, 400.0)), "B": ((504.0, 518.0), (572.0, 586.0))}[half]
        flap = ROOF_KNUCKLES[half]
        cyl_y = lambda a_, b_, r: pin_y(ROOF_X, ZR, a_, b_, r)  # noqa: E731
        knuckle_hinge(P.links, f"roofh{half}", "up" + half, "roof" + half, cyl_y, y_wall, flap,
                      (flap[0][0] - 1.0, flap[-1][1] + 1.0))


def wall_pockets(P):
    """The blind hole in the wall for the lift pin."""
    py, pz = PITCH_AT
    P.links["upA"] = sift(P.links["upA"], pin_x(py, pz, XI - 1.0, XI + 3.4, 3.2))


def wheels_beam(P):
    """3-axle rear trailer wheels on a single sliding beam that retracts WHEEL_UP inside the lower wing skirt (ZERO leg boxes!)."""
    beam = ybox(WHEEL_X - 11.0, WHEEL_X - 5.0, WHEEL_Y[0] - 8.0, WHEEL_Y[-1] + 8.0, WHEEL_R - 5.0, WHEEL_R + 5.0, 1.0)
    P.add("wheels", "wheel_beam", "K", beam)
    for k, wy in enumerate(WHEEL_Y):
        P.add("wheels", f"axle_{k}", "G", pin_x(wy, WHEEL_R, WHEEL_X - 11.0, WHEEL_X + 6.0, 3.0), 0.05)
        for n, c, p in W.wheel(wy, WHEEL_R):
            P.add("wheels", f"w{k}_{n}", c, p, 0.05)
    for k, py in enumerate(POST_Y):
        post = ybox(WHEEL_X - 10.0, WHEEL_X - 6.0, py - 3.0, py + 3.0, WHEEL_R + 4.0, WHEEL_R + WHEEL_UP + 10.0, 0.6)
        P.add("wheels", f"wheel_post_{k}", "G", post, 0.05)
        # Guide bracket on lower_R inner wall so wheel_post stays physically guided at all travel positions (0mm gap!)
        guide = ybox(WHEEL_X - 11.5, XI + 0.2, py - 4.5, py + 4.5, Z_BOT + 14.0, Z_BOT + 28.0, 0.6) \
            - ybox(WHEEL_X - 10.3, WHEEL_X - 5.7, py - 3.3, py + 3.3, Z_BOT + 12.0, Z_BOT + 30.0)
        P.add("lower", f"wheel_guide_{k}", "K", guide, 0.05)


def side_parts(relieve_motion=True):
    P = W.Parts()
    wall_a(P); wall_b(P); book_hinge(P); roofs(P); tips(P)
    carriage(P); lower_skirt(P); floor_flap(P); wheels_beam(P)
    me = sys.modules[__name__]
    barn_tail.fairing(me, P)
    swing_links(P); corner_block(P); yoke(P); wall_pockets(P); hinges(P)
    barn_locks.prepare_side(sys.modules[__name__], P)
    if relieve_motion:
        # (part that gives way, part that sweeps into it, movement)
        for host, guest, stage in (("upA", "block", "yaw"), ("upA", "yoke", "pitch"), ("upA", "block", "pitch"), ("lower", "carriage", "pitch"),
                                   ("upA", "lower", "pitch"), ("upA", "yoke", "yaw"), ("roofA", "yoke", "roof"),
                                   ("roofA", "yoke", "pitch"), ("roofA", "block", "pitch")):
            relieve(P.links, host, guest, stage)
        # the yaw stop's tab needs a path through the corner post on its way to the stop face
        path = {"block": [q for q in P.links["block"] if q[0] != "yaw_stop_face"],
                "yoke": [q for q in P.links["yoke"] if q[0] == "yaw_stop"]}
        relieve(path, "block", "yoke", "yaw", 60)
        P.links["block"] = path["block"] + [q for q in P.links["block"] if q[0] == "yaw_stop_face"]
    return P.links


def stage_state(key, t):
    keys = [k for k, _ in ORDER]
    s = {k: 1.0 for k in keys[:keys.index(key)]}
    s[key] = t
    return s


def relieve(links, host, guest, stage, samples=30):
    """Cut out of `host` whatever `guest` passes through during one movement."""
    tools = []
    for t in np.linspace(0.0, 1.0, samples + 1):
        m = poses(stage_state(stage, float(t)), LOWER_ANGLE)
        rel = rig.location(np.linalg.inv(m[host]) @ m[guest])
        tools += [(p.moved(rel)) for _, _, p in links[guest]]
    boxes = [q.bounding_box() for q in tools]
    out, removed = [], 0.0
    for n, c, p in links[host]:
        before = p.volume
        for q, b in zip(tools, boxes):
            a = p.bounding_box()
            if a.max.X <= b.min.X or a.min.X >= b.max.X or a.max.Y <= b.min.Y or a.min.Y >= b.max.Y or a.max.Z <= b.min.Z or a.min.Z >= b.max.Z:
                continue
            p = solid(p - q, 0.1)
            if p is None:
                break
        if p is not None:
            out.append((n, c, p))
        removed += before - (p.volume if p is not None else 0.0)
    links[host] = out
    return removed


# ------------------------------------------------------------------------------------------------ the middle
def core_parts():
    out = []
    add = lambda n, c, p: out.append((n, c, solid(p, 0.05)))  # noqa: E731
    body = ybox(-62.0, 62.0, 244.0, 292.0, 150.0, 205.0, 4.0)
    nose = ybox(-52.0, 52.0, Y0 + 0.2, 244.4, 141.0, 213.8, 2.4)
    shell = solid(body + nose)
    shell = shell - ybox(-10.0, 10.0, Y0 - 1, 264.0, 136.0, 158.0)                                  # room for the pipe
    for z0, z1 in LINK_Z:                                                                           # slots for the links
        for s in (1, -1):
            shell = shell - ybox(s * 55.0, s * 90.0, 250.0, 300.0, z0 - 1.0, z1 + 1.0)
    # the face that becomes the back of the backpack
    shell = shell - ybox(-19.0, 19.0, Y0 - 1, Y0 + 3.0, 176.0, 211.0)
    add("face_red", "A", ybox(-18.6, 18.6, Y0 - 1.4, Y0 + 3.0, 176.4, 210.6, 2.0) - ybox(-7.6, 7.6, Y0 - 3, Y0 + 0.4, 186.4, 200.6))
    add("face_lamp_bed", "G", ybox(-7.6, 7.6, Y0 - 0.2, Y0 + 0.4, 186.4, 200.6))
    add("face_lamp", "L", ybox(-5.2, 5.2, Y0 - 1.6, Y0 - 0.1, 188.8, 198.2, 0.5))
    shell = shell - ybox(-44.0, 44.0, Y0 - 1, Y0 + 3.2, 153.0, 173.0)
    add("vent_bed", "K", ybox(-44.0, 44.0, Y0 + 2.4, Y0 + 3.2, 153.0, 173.0))
    for k in range(4):
        add(f"vent_slat{k}", "B", ybox(-43.0, 43.0, Y0 + 0.2, Y0 + 2.6, 154.4 + 4.8 * k, 157.4 + 4.8 * k, 0.3))
    for s, t in ((1, "R"), (-1, "L")):
        shell = shell - ybox(s * 24.0, s * 47.0, Y0 - 1, Y0 + 1.6, 178.0, 210.0)
        add(f"face_plate_{t}", "W", ybox(s * 24.4, s * 46.6, Y0 - 0.6, Y0 + 1.7, 178.4, 209.6, 1.2)
            - ybox(s * 28.0, s * 31.0, Y0 - 3, Y0 + 0.2, 181.0, 207.0))
        add(f"face_stripe_{t}", "A", ybox(s * 28.0, s * 31.0, Y0 - 1.0, Y0 + 0.2, 181.0, 207.0, 0.2))
        for k in range(5):
            shell = shell - ybox(s * 60.6, s * 64.0, 250.0 + 8 * k, 254.0 + 8 * k, 160.0, 177.0)
    for k in range(5):                                        # ribbed face against the robot's back
        shell = shell - ybox(-40.0, 40.0, 290.6, 294.0, 156.0 + 9.4 * k, 160.0 + 9.4 * k)
    # Physical Twin-Lug Backpack Dock onto the robot's upper back (positive shear & cantilever lock!)
    add("dock_saddle", "K", ybox(-32.0, 32.0, 291.5, 296.5, 162.0, 196.0, 1.2))
    for s, t in ((1, "R"), (-1, "L")):
        add(f"dock_lug_{t}", "G", pin_y(s * 22.0, 179.0, 291.0, 303.0, 3.0))
    for k, (z0, z1) in enumerate(LINK_Z):                     # ears with the core-end link pins
        for s, t in ((1, "R"), (-1, "L")):
            ez = (z1 + 0.2, z1 + 6.2) if k == 0 else (z0 - 6.2, z0 - 0.2)
            ear = ybox(s * 50.0, s * (LINK_FROM[0] + 3.6), LINK_FROM[1] - 6.0, LINK_FROM[1] + 6.0, ez[0], ez[1]) \
                + pin_z(s * LINK_FROM[0], LINK_FROM[1], ez[0], ez[1], 5.4)
            add(f"ear_{t}{k}", "G", ear)
            zp = (z0, ez[0] + 0.3) if k == 0 else (ez[1] - 0.3, z1)
            span_ = (z0 + 2.3, zp[1]) if k == 0 else (zp[0], z1 - 2.3)
            add(f"ear_pin_{t}{k}", "G", pin_z(s * LINK_FROM[0], LINK_FROM[1], span_[0], span_[1], 2.0))
            head = (z0 + 0.05, z0 + 2.3) if k == 0 else (z1 - 2.3, z1 - 0.05)
            add(f"ear_screw_{t}{k}", "W", pin_z(s * LINK_FROM[0], LINK_FROM[1], head[0], head[1], 3.2))
    add("core_body", "K", shell)
    py, pz = CAN_PIN
    for s, t in ((1, "R"), (-1, "L")):                       # cannon trunnion posts
        post = kit.prism_x([(py - 11.0, 204.6), (py + 12.0, 204.6), (py + 7.0, pz + 7.0), (py - 7.0, pz + 7.0)],
                           min(s * 6.0, s * 12.6), max(s * 6.0, s * 12.6))
        tilt = rig.location(trunnion_tilt(s))
        add(f"post_{t}", "G", post - pin_x(py, pz, s * CAN_Q - 20.0, s * CAN_Q + 20.0, 3.15).moved(tilt))
        add(f"trunnion_{t}", "K", pin_x(py, pz, min(s * 5.4, s * 17.4), max(s * 5.4, s * 17.4), 3.0).moved(tilt))
    cy, cz = COUPLER_PIN
    for s, t in ((1, "R"), (-1, "L")):                       # lugs for the coupling arm
        add(f"cp_lug_{t}", "G", ybox(s * 10.2, s * 16.0, cy - 5.0, cy + 5.0, cz - 4.0, 150.2, 1.0) - pin_x(cy, cz, -30, 30, 2.5))
    add("cp_axle", "G", pin_x(cy, cz, -16.0, 16.0, 2.4))
    room = ybox(-10.0, 10.0, Y0 - 3, 264.0, 136.0, 158.0)
    return [(n, c, p) if not n.startswith("vent") else (n, c, solid(p - room, 0.05)) for n, c, p in out]


def cannon_parts(s):
    """One cannon, drawn lying forward on the roof."""
    py, pz = CAN_PIN
    x = s * CAN_X
    bx = lambda a, b, *r: ybox(s * a, s * b, *r)  # noqa: E731
    px_ = lambda a, b, r: pin_x(py, pz, min(s * a, s * b), max(s * a, s * b), r)  # noqa: E731
    tilt = rig.location(trunnion_tilt(s))
    bore = pin_x(py, pz, s * CAN_Q - 30.0, s * CAN_Q + 30.0, 3.15).moved(tilt)
    eye = px_(13.2, 17.4, 8.6).moved(tilt) - bore
    out = [("eye", "K", eye)]
    breech = bx(16.6, 34.4, py - 24.0, py + 22.0, pz - 11.0, pz + 13.0, 5.0) - bore
    for k in range(3):
        breech = breech - bx(15.0, 36.0, py + 6.0 + 6 * k, py + 8.8 + 6 * k, pz + 9.4, pz + 16.0, 0)
    out += [("breech", "K", breech), ("breech_cap", "G", bx(19.0, 32.0, py - 18.0, py + 2.0, pz + 12.6, pz + 16.4, 1.4)),
            ("breech_disc", "G", px_(34.2, 36.4, 8.0)), ("breech_hub", "W", px_(36.2, 37.6, 3.4))]
    barrel = cyl((x, py - 86.0, pz), (0, 1, 0), 9.4, 126.0, 0.6) - cyl((x, py - 148.0, pz), (0, 1, 0), 6.2, 36.0, 0)
    out.append(("barrel", "G", barrel))
    for k, (d, r, w, c) in enumerate(((36.0, 11.4, 22.0, "K"), (78.0, 10.8, 6.0, "B"), (90.0, 10.2, 3.0, "W"), (112.0, 10.6, 8.0, "K"), (140.0, 12.4, 17.0, "G"))):
        ring = cyl((x, py - d, pz), (0, 1, 0), r, w, 1.2) - cyl((x, py - d, pz), (0, 1, 0), 6.2 if d > 130 else 9.3, w + 4, 0)
        out.append((f"ring{k}", c, ring))
    return [(f"can_{n}", c, solid(p, 0.05)) for n, c, p in out]


def coupler_parts():
    cy, cz = COUPLER_PIN
    bar = ybox(-9.8, 9.8, cy - 3.0, 362.0, cz + 0.2, 139.6, 3.0)
    tail = ybox(-10.8, 10.8, 262.0, 336.0, cz + 0.2, 139.6, 3.0)
    shell = solid(bar + tail) - pin_x(cy, cz, -30.0, 30.0, 2.65)
    shell = shell - ybox(-4.6, 4.6, 276.0, 322.0, 137.0, 142.0)
    out = [("cp_lamp_bed", "G", ybox(-4.6, 4.6, 276.0, 322.0, 137.0, 137.6))]
    for k in range(5):
        out.append((f"cp_lamp{k}", "L" if k % 2 == 0 else "A", ybox(-3.6, 3.6, 278.0 + 9 * k, 284.0 + 9 * k, 137.5, 139.2, 0.4)))
    for k in range(4):
        for s in (1, -1):
            shell = shell - ybox(s * 9.4, s * 12.0, 268.0 + 16 * k, 276.0 + 16 * k, cz - 1, 139.8)
    end = ybox(-11.0, 11.0, 356.0, 364.0, cz + 0.3, 139.4, 2.0) - shell
    out += [("cp_body", "G", shell), ("cp_end", "A", end),
            ("cp_ball", "G", Sphere(6.0).moved(Location((0.0, CUP_Y, PIPE_Z)))),
            ("cp_neck", "K", pin_y(0.0, PIPE_Z, CUP_Y + 3.0, CUP_Y + 12.0, 4.2)),
            ("cp_pipe", "G", pin_y(0.0, PIPE_Z, CUP_Y + 10.0, cy - 2.2, 7.4)),
            ("cp_king", "G", pin_z(0.0, FIFTH_Y, 114.0, cz + 1.0, 3.9)),
            ("cp_kingflange", "G", pin_z(0.0, FIFTH_Y, 120.2, cz + 0.4, 6.4))]
    return [(n, c, solid(p, 0.05)) for n, c, p in out]


# ------------------------------------------------------------------------------------------------ motion
ORDER = (("fair", "Front side panels fold back onto the skirts"), ("wheels", "Rear 3-axle wheels slide up inside lower wings"),
         ("cannon", "Cannons swing up"),
         ("floor", "Floor flaps fold up"), ("slide", "Skirts slide forward on their carriages"),
         ("link", "Swing links push both walls out"), ("yaw", "Both walls swing open like barn doors"),
         ("roof", "Half roofs fold down against the walls"), ("pitch", "Walls split: top lifts, skirt swings down"),
         ("book", "Rear halves fold behind: the upper wings shorten"),
         ("compact", "Compact: the links pull both wings in"), ("coupler", "Coupling arm swings down"),
         ("tip", "Swept wing tips slide out"))
# what each part hangs on (its joint)
PARENT = {"link0": "core", "link1": "core", "block": "link0", "yoke": "block", "upA": "yoke", "roofA": "upA", "tipA": "roofA",
          "upB": "upA", "roofB": "upB", "endB": "upB", "carriage": "upA", "lower": "carriage", "wheels": "lower",
          "floor": "lower", "tipL": "floor", "fair": "lower"}


def poses(s, lower_angle):
    """{link: 4x4} for the right side in trailer coordinates, for stage values s (0..1 each)."""
    g = lambda k: s.get(k, 0.0)  # noqa: E731
    theta = LINK_SWING * (g("link") - g("compact"))
    swing = rig.R((0, 0, 1), -theta, (LINK_FROM[0], LINK_FROM[1], 0.0))
    move = link_end(theta) - link_end(0.0)
    block = rig.T(move[0], move[1], 0.0)
    door = block @ rig.R((0, 0, 1), -90.0 * g("yaw"), (H[0], H[1], 0.0))
    up_a = door @ rig.R((1, 0, 0), UP_LIFT * g("pitch"), (0.0, *PITCH_AT))
    roof = rig.R((0, 1, 0), -90.0 * g("roof"), (ROOF_X, 0.0, ZR))
    up_b = up_a @ rig.R((0, 0, 1), 180.0 * g("book"), (XH, YM, 0.0))
    # the carriage stays on the wall while the wall lifts, but the skirt's own angle is set from level
    carr = up_a @ rig.T(0.0, -CARRY_RUN * g("slide"), 0.0)
    low = carr @ rig.R((1, 0, 0), -(lower_angle + UP_LIFT) * g("pitch"), (0.0, *CARRY_PIN))
    floor = low @ rig.R((0, 1, 0), 90.0 * g("floor"), (FLOOR_PIN[0], 0.0, FLOOR_PIN[1]))
    fair = low @ rig.R((0, 0, 1), 180.0 * g("fair"), (barn_tail.FAIR_HINGE_X, YM, 0.0))
    whl = low @ rig.T(0.0, 0.0, WHEEL_UP * g("wheels"))
    out = {"link0": swing, "link1": swing, "block": block, "yoke": door, "upA": up_a, "roofA": up_a @ roof,
           "tipA": up_a @ roof @ rig.T(0.0, TIP_RUN * g("tip"), 0.0), "upB": up_b, "roofB": up_b @ roof,
           "carriage": carr, "lower": low, "wheels": whl, "floor": floor, "fair": fair,
           "tipL": floor @ rig.T(0.0, TIP_RUN * g("tip"), 0.0)}
    return out


def trunnion_tilt(s_):
    """Turns a pin lying along X into the slanted trunnion axis of one side."""
    return rig.R((0, 1, 0), CAN_SPLAY * s_, (s_ * CAN_Q, CAN_PIN[0], CAN_PIN[1]))


def cannon_axis(s_):
    return tuple(trunnion_tilt(s_)[:3, 0])


def middle_poses(s):
    g = lambda k: s.get(k, 0.0)  # noqa: E731
    up = {t: rig.R(cannon_axis(s_), -CAN_UP * g("cannon"), (s_ * CAN_Q, *CAN_PIN)) for s_, t in ((1, "R"), (-1, "L"))}
    return {"core": np.eye(4), "cannon_R": up["R"], "cannon_L": up["L"],
            "coupler": rig.R((1, 0, 0), -90.0 * g("coupler"), (0.0, *COUPLER_PIN))}


def all_poses(s, lower_angle):
    side = poses(s, lower_angle)
    out = {f"{k}_R": v for k, v in side.items()}
    out.update({f"{k}_L": W.mirrored(v) for k, v in side.items()})
    out.update(middle_poses(s))
    return out


def all_parts():
    """{link: [(name, colour, solid)]} with the trailer closed."""
    side = side_parts()
    out = {f"{k}_R": v for k, v in side.items()}
    out.update({f"{k}_L": [(f"{n}_L", c, W.mirror_part(p)) for n, c, p in v] for k, v in side.items()})
    out["core"] = barn_locks.prepare_core(sys.modules[__name__], core_parts())
    out["cannon_R"] = cannon_parts(1)
    out["cannon_L"] = [(f"{n}_L", c, p) for n, c, p in cannon_parts(-1)]
    out["coupler"] = barn_locks.prepare_coupler(sys.modules[__name__], coupler_parts())
    # the breeches swing on slanted axes: give them room past their own trunnion posts
    for s_, t_ in ((1, "R"), (-1, "L")):
        posts = [p for n, c, p in out["core"] if n == f"post_{t_}"]
        for a_ in np.linspace(0.0, 1.0, 31):
            back = rig.location(np.linalg.inv(middle_poses({"cannon": float(a_)})[f"cannon_{t_}"]))
            for q in posts:
                out[f"cannon_{t_}"] = [(n, c, x) for n, c, x in ((n, c, x if n not in ("can_breech", "can_eye") else solid(x - q.moved(back), 0.1))
                                                               for n, c, x in out[f"cannon_{t_}"]) if x is not None]
    return out


def parent_of(link):
    if link in ("cannon_R", "cannon_L", "coupler"):
        return "core"
    if link == "core":
        return None
    base, side = link.rsplit("_", 1)
    p = PARENT[base]
    return p if p == "core" else f"{p}_{side}"


DONE = {k: 1.0 for k, _ in ORDER}
# trailer -> standing robot: the front of the trailer becomes the back of the backpack
ROBOT_BACK_Y, ROBOT_LIFT = 337.0, 68.0


def to_robot():
    return rig.T(0.0, ROBOT_BACK_Y, ROBOT_LIFT) @ rig.R((0, 0, 1), 180.0, (0, 0, 0))


def winged_mats(lower=None):
    """{link: trailer -> standing robot}.  Everything folds compactly into the X-Wing Backpack (ZERO boxy leg shells!)."""
    lower = LOWER_ANGLE if lower is None else lower
    done = all_poses(DONE, lower)
    return {k: to_robot() @ m for k, m in done.items()}
