"""
Snap-apart trailer (reference_v19): every piece of the trailer is cut to the shape of a wing or armour piece, and is
re-snapped onto the robot.  The trailer's skin is a jigsaw of those pieces.

  upper / lower blade   two skins hinged along their leading edge.  Open at 90 degrees they are one stretch of trailer
                        side and half roof; shut they are a thin wing with a finished front and back.
  mid blade             a strip of trailer side and a strip of roof that snap back to back
  front vent blocks     -> the two lamp blocks on the backpack
  hatch, coupler, tail  -> the backpack          chassis spine -> backpack spine, two chassis rails -> wing arms
  cannons + saddle      -> shoulder cannons
  lower skirt           -> leg armour (two plates a side), a heel plate with its wheel
  wedge fillers         -> rear leg armour and wing-root armour
  wheels                two a side snap off into the leg armour, one stays on the heel plate

Trailer frame = truck frame.  Skins are drawn in their own (u along the blade, v from the leading edge, n outward)
coordinates; each has one frame in the trailer and one on the robot, and the part is only ever moved rigidly.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Compound, Location, Plane, Sphere, mirror  # noqa: E402

import greeble  # noqa: E402
import kit  # noqa: E402
import rig  # noqa: E402
import trailer2 as old  # noqa: E402
import wear  # noqa: E402
from truckform import box, cyl  # noqa: E402

XO, T = 106.0, 5.0
XI = XO - T                      # 101
ZT = 219.0
ZH = ZT - T                      # 214  the blades' hinge line is (x = XI, z = ZH)
Y0, Y1 = 235.0, 800.0
UP_ROOT_Y, LO_ROOT_Y, MID_Y = 570.0, 590.0, 609.0
WHEEL_R, WHEEL_W, WHEEL_X = 26.0, 12.0, 85.0
AXLES = (640.0, 700.0, 760.0)
PIPE_Z, CUP_Y = 150.0, 215.0
FIFTH_Y, FIFTH_TOP = 321.5, 120.0
MIRROR = np.diag((-1.0, 1.0, 1.0, 1.0))


def solidify(shape, min_vol=0.2):
    if shape is None:
        return None
    sols = [s for s in shape.solids() if s.volume >= min_vol]
    if not sols:
        return None
    return sols[0] if len(sols) == 1 else Compound(children=sols)


def frame(origin, u, v, n):
    m = np.eye(4)
    for i, a in enumerate((u, v, n)):
        a = np.asarray(a, float)
        m[:3, i] = a / np.linalg.norm(a)
    m[:3, 3] = origin
    assert abs(abs(np.linalg.det(m[:3, :3])) - 1) < 1e-6, "frame axes are not square to each other"
    return m


def to_world(part, f):
    """Put a part drawn in local (u, v, n) into a frame that may be left-handed."""
    if np.linalg.det(f[:3, :3]) < 0:
        part = mirror(part, about=Plane.XZ)
        f = f @ np.diag((1.0, -1.0, 1.0, 1.0))
    return part.moved(rig.location(f))


def between(trailer_frame, robot_frame):
    """The rigid move trailer -> robot that carries one frame onto the other."""
    m = robot_frame @ np.linalg.inv(trailer_frame)
    assert np.linalg.det(m[:3, :3]) > 0.99, "that placement would need a mirrored part"
    return m


def poly(pts, n0, n1):
    return kit.prism_z(pts, n0, n1)


# ------------------------------------------------------------------------------------------------ plates in local frame
class Plate:
    """A skin drawn flat: outer face at n = 0, body down to n = -thick, raised armour above."""

    def __init__(self, outline, colour="B", thick=T, name="skin"):
        self.outline, self.colour, self.name = outline, colour, name
        self.body = poly(outline, -thick, 0.0)
        self.clip = poly(outline, -thick - 1, 6.0)
        self.items = []

    def inlay(self, tag, pts, colour, depth=1.3, proud=0.0):
        """Cut a pocket in the face and seat a different colour in it."""
        pocket = poly(pts, -depth, 6.0) & self.clip
        insert = solidify(pocket & poly(pts, -depth, proud)) if proud > 0 else solidify(pocket & poly(pts, -depth, 0.0))
        insert = solidify(insert & poly(self.outline, -depth, max(proud, 0.0))) if insert is not None else None
        # later pockets also cut earlier inserts, so the colours never share space
        self.items = [(n, c, q) for n, c, q in ((n, c, solidify(p - pocket)) for n, c, p in self.items) if q is not None]
        self.body = self.body - pocket
        if insert is not None:
            self.items.append((tag, colour, insert))

    def raised(self, tag, pts, colour, h=2.2, chamfer=1.0):
        """An armour block standing proud of the face, with a stepped top edge."""
        base = poly(pts, 0.0, h * 0.55)
        top = poly(shrink(pts, chamfer), h * 0.55, h)
        part = solidify((base + top) & poly(self.outline, 0.0, 6.0))
        if part is not None:
            self.items = [(n, c, q) for n, c, q in ((n, c, solidify(p - poly(pts, 0.0, 6.0))) for n, c, p in self.items) if q is not None]
            self.items.append((tag, colour, part))

    def groove(self, a, b, w=0.9, depth=0.8):
        cut = poly(kit.line(a, b, w), -depth, 6.0)
        self.body = self.body - cut

    def slots(self, u0, v0, n, pitch, length, width=2.2, shear=4.0):
        for k in range(n):
            u = u0 + k * pitch
            self.inlay(f"slot{int(u)}_{int(v0)}", [(u, v0), (u + width, v0), (u + width + shear, v0 + length), (u + shear, v0 + length)], "K", 1.8)

    def bolts(self, pts):
        for k, (u, v) in enumerate(pts):
            self.body = self.body - cyl((u, v, 0.0), (0, 0, 1), 1.9, 2.0, 0)
            self.items.append((f"bolt{k}", "G", cyl((u, v, -0.5), (0, 0, 1), 1.5, 1.1, 0.25)))

    def parts(self, detail=True):
        body = solidify(self.body)
        rivets = []
        if detail:
            body, rivets = greeble.detail(body, min_area=1500.0, max_faces=2, inset=2.2)
        out = [(self.name, self.colour, body)] + self.items
        out += [(f"{self.name}_rivet{i}", "G", r) for i, r in enumerate(rivets) if r.bounding_box().min.Z > -1.2]
        return out


def shrink(pts, d):
    """Move every corner towards the middle by about d."""
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    out = []
    for x, y in pts:
        r = max(np.hypot(x - cx, y - cy), 1e-3)
        out.append((x - (x - cx) * min(d / r, 0.4), y - (y - cy) * min(d / r, 0.4)))
    return out


# ------------------------------------------------------------------------------------------------ the wing blades
UP = [(0.0, 0.0), (177.0, 0.0), (199.0, 17.0), (250.0, 77.0), (210.0, 56.0), (119.0, 96.0), (60.0, 87.0), (24.0, 24.0)]
UP_LIP = [(0.0, -5.0), (177.0, -5.0), (199.0, 17.0), (250.0, 77.0), (210.0, 56.0), (119.0, 96.0), (60.0, 87.0), (24.0, 24.0), (0.0, 0.0)]
LO = [(-14.0, 58.0), (0.0, 0.0), (165.0, 0.0), (187.0, 18.0), (145.0, 30.0), (111.0, 42.0), (36.0, 51.0), (-4.0, 64.0)]
LO_LIP = [(-14.0, 58.0), (0.0, -5.0), (165.0, -5.0), (187.0, 18.0), (145.0, 30.0), (111.0, 42.0), (36.0, 51.0), (-4.0, 64.0)]
MID = [(0.0, 6.0), (20.0, 0.0), (150.0, 0.0), (188.0, 19.0), (150.0, 26.0), (60.0, 35.0), (0.0, 30.0)]
KNUCKLES = {"up": (((18.0, 32.0), (96.0, 110.0), (158.0, 170.0)), ((34.0, 48.0), (112.0, 126.0), (142.0, 156.0))),
            "lo": (((12.0, 24.0), (76.0, 88.0), (140.0, 150.0)), ((26.0, 38.0), (90.0, 102.0), (126.0, 138.0)))}


def upper_side():
    """Trailer side, and the FRONT of the upper wing."""
    p = Plate(UP_LIP, "B", name="up_side")
    p.inlay("lamp_top", [(40.0, -3.4), (150.0, -3.4), (146.0, 2.4), (44.0, 2.4)], "L", 1.6, 0.4)
    p.inlay("red", [(2.0, 7.0), (181.0, 7.0), (201.0, 25.0), (226.0, 54.0), (214.0, 56.0), (190.0, 31.0), (175.0, 24.0), (12.0, 24.0)], "A", 1.5, 0.3)
    p.inlay("redline", [(14.0, 13.6), (178.0, 13.6), (196.0, 29.0), (214.0, 50.0), (209.0, 50.5), (192.0, 31.6), (176.0, 17.6), (18.0, 17.6)], "W", 2.2, 0.7)
    p.inlay("white", [(88.0, 29.0), (180.0, 29.0), (196.0, 45.0), (204.0, 53.0), (130.0, 82.0), (104.0, 74.0), (88.0, 46.0)], "W", 1.5, 0.5)
    p.inlay("white_slot", [(112.0, 50.0), (158.0, 46.0), (156.0, 52.0), (113.0, 56.0)], "K", 2.4)
    p.inlay("tip_cap", [(184.0, -4.0), (200.0, 14.0), (250.0, 77.0), (224.0, 63.0), (196.0, 34.0)], "W", 1.5, 0.8)
    p.inlay("tip_point", [(219.0, 48.0), (250.0, 77.0), (213.0, 58.0)], "L", 2.0, 1.2)
    outline, holes = old.emblem(0.0, 0.0, 16.0)
    badge_at = lambda pts: [(66.0 + y, 50.0 - z) for y, z in pts]  # noqa: E731
    p.inlay("badge", badge_at(outline), "W", 1.6, 0.8)
    for k, h in enumerate(holes):
        p.inlay(f"badge_cut{k}", badge_at(h), "B", 1.0)
    p.raised("root_block", [(6.0, 3.0), (30.0, 5.0), (40.0, 26.0), (46.0, 44.0), (34.0, 40.0), (24.0, 24.0), (8.0, 8.0)], "A", 2.4)
    p.raised("trail_rail", [(66.0, 80.0), (118.0, 88.0), (200.0, 56.0), (196.0, 51.0), (119.0, 80.0), (68.0, 72.0)], "G", 1.8)
    p.groove((44.0, 28.0), (84.0, 28.0)); p.groove((84.0, 28.0), (102.0, 78.0)); p.groove((60.0, 70.0), (94.0, 76.0))
    p.groove((132.0, 70.0), (186.0, 46.0))
    p.slots(92.0, 80.0, 4, 6.5, 7.0)
    p.bolts([(40.0, 33.0), (80.0, 33.0), (60.0, 80.0), (176.0, 40.0), (120.0, 90.0)])
    return p.parts()


def upper_roof():
    """Half roof, and the BACK of the upper wing."""
    p = Plate(UP, "B", name="up_roof")
    p.inlay("lamp", [(56.0, 4.0), (162.0, 4.0), (159.0, 9.6), (59.0, 9.6)], "L", 1.4, 0.3)
    p.inlay("red", [(14.0, 13.0), (183.0, 13.0), (206.0, 40.0), (198.0, 43.0), (178.0, 22.0), (22.0, 22.0)], "A", 1.4, 0.3)
    p.inlay("white", [(30.0, 26.0), (176.0, 26.0), (196.0, 47.0), (160.0, 62.0), (106.0, 68.0), (56.0, 52.0)], "W", 1.4, 0.5)
    p.inlay("slot_a", [(80.0, 38.0), (130.0, 38.0), (128.0, 44.0), (82.0, 44.0)], "K", 2.4)
    p.inlay("tip_point", [(222.0, 52.0), (250.0, 77.0), (214.0, 59.0)], "L", 2.0, 1.2)
    p.inlay("root_dark", [(30.0, 30.0), (52.0, 54.0), (58.0, 80.0), (48.0, 62.0), (30.0, 34.0)], "K", 1.2)
    p.raised("pod", [(84.0, 74.0), (128.0, 72.0), (122.0, 88.0), (92.0, 90.0)], "W", 2.4)
    p.raised("pod_lamp", [(92.0, 78.0), (118.0, 77.0), (115.0, 83.0), (95.0, 84.0)], "L", 2.5, 0.3)
    p.raised("spar", [(136.0, 66.0), (196.0, 48.0), (200.0, 53.0), (136.0, 80.0)], "G", 1.6)
    p.groove((64.0, 60.0), (112.0, 70.0)); p.groove((140.0, 62.0), (188.0, 30.0))
    p.slots(62.0, 66.0, 3, 6.5, 12.0)
    p.bolts([(34.0, 24.0), (178.0, 24.0), (66.0, 84.0), (150.0, 58.0)])
    return p.parts()


def lower_side():
    """Trailer side (rear upper), and the BACK of the lower wing."""
    p = Plate(LO_LIP, "B", name="lo_side")
    p.inlay("red", [(-6.0, 7.0), (170.0, 7.0), (183.0, 18.0), (170.0, 22.0), (-10.0, 24.0)], "A", 1.5, 0.3)
    p.inlay("redline", [(-6.0, 13.6), (168.0, 13.4), (174.0, 17.4), (-7.0, 17.8)], "W", 2.2, 0.7)
    p.inlay("white", [(-6.0, 38.0), (40.0, 36.0), (56.0, 29.0), (128.0, 29.0), (112.0, 40.0), (40.0, 48.0), (-9.0, 52.0)], "W", 1.5, 0.6)
    p.inlay("tip_point", [(158.0, 3.0), (187.0, 18.0), (150.0, 25.0)], "L", 2.0, 1.0)
    p.inlay("lamp", [(20.0, -3.2), (66.0, -3.2), (63.0, 2.2), (23.0, 2.2)], "L", 1.6, 0.4)
    p.raised("vent_frame", [(78.0, 32.0), (112.0, 31.0), (108.0, 40.0), (80.0, 43.0)], "G", 1.8)
    p.slots(84.0, 33.0, 4, 6.0, 7.0, 2.0, 2.0)
    p.groove((10.0, 28.0), (50.0, 27.0)); p.groove((130.0, 28.0), (150.0, 24.0))
    p.bolts([(2.0, 30.0), (134.0, 26.0), (30.0, 48.0)])
    return p.parts()


def lower_roof():
    """Roof (rear), and the FRONT of the lower wing."""
    p = Plate(LO, "W", name="lo_roof")
    p.inlay("edge", [(-2.0, 0.0), (166.0, 0.0), (180.0, 12.0), (-4.0, 12.0)], "B", 1.4, 0.6)
    p.inlay("lamp", [(46.0, 18.0), (112.0, 17.0), (106.0, 26.0), (50.0, 28.0)], "L", 1.4, 0.5)
    p.inlay("lamp_bed", [(40.0, 15.5), (119.0, 14.5), (110.0, 29.0), (46.0, 31.0)], "G", 1.2)
    p.inlay("lamp2", [(48.0, 19.0), (110.0, 18.0), (105.0, 25.4), (52.0, 27.0)], "L", 1.4, 0.5)
    p.inlay("slot", [(24.0, 36.0), (92.0, 32.0), (89.0, 38.0), (24.0, 42.0)], "K", 2.4)
    p.inlay("trail", [(-4.0, 56.0), (36.0, 44.0), (111.0, 36.0), (145.0, 25.0), (111.0, 42.0), (36.0, 51.0), (-4.0, 64.0)], "A", 1.4, 0.4)
    p.inlay("tip_point", [(156.0, 4.0), (187.0, 18.0), (146.0, 28.0)], "L", 2.0, 1.2)
    p.groove((8.0, 22.0), (34.0, 21.0)); p.groove((122.0, 22.0), (150.0, 15.0))
    p.bolts([(6.0, 18.0), (16.0, 46.0), (130.0, 20.0)])
    return p.parts()


def mid_side():
    """Trailer's lower white step, and the BACK of the middle blade."""
    p = Plate(MID, "W", name="mid_side")
    p.inlay("blue", [(30.0, 14.0), (152.0, 7.0), (176.0, 18.0), (146.0, 23.0), (58.0, 31.0), (30.0, 28.0)], "B", 1.3, 0.3)
    p.inlay("lamp", [(66.0, 19.0), (108.0, 17.0), (106.0, 23.0), (68.0, 25.0)], "L", 1.5, 0.8)
    p.inlay("tip_point", [(160.0, 6.0), (188.0, 19.0), (154.0, 23.0)], "L", 2.0, 1.0)
    p.slots(8.0, 10.0, 3, 6.0, 12.0)
    p.groove((28.0, 5.0), (146.0, 3.0))
    p.bolts([(122.0, 19.0), (22.0, 26.0)])
    return p.parts()


def mid_roof():
    """Inner roof strip, and the FRONT of the middle blade."""
    p = Plate(MID, "B", name="mid_roof")
    p.inlay("white", [(18.0, 3.0), (148.0, 3.0), (170.0, 13.0), (60.0, 15.0), (18.0, 11.0)], "W", 1.4, 0.6)
    p.inlay("tip_point", [(160.0, 6.0), (188.0, 19.0), (154.0, 23.0)], "L", 2.0, 1.2)
    p.raised("rib", [(36.0, 20.0), (120.0, 18.0), (96.0, 26.0), (44.0, 28.0)], "G", 1.8)
    p.slots(126.0, 16.0, 3, 6.0, 7.0, 2.0, 2.0)
    p.bolts([(10.0, 18.0), (140.0, 22.0)])
    return p.parts()


def hinge_barrels(tag, frame_side, side_items, roof_items):
    """Alternating knuckles on the hinge line, bored for a pin of 1.75 mm filament.  Drawn in the side skin's frame,
    where the hinge is the line v = 0, n = -T."""
    mine, theirs = KNUCKLES[tag]
    out = {"side": [], "roof": []}
    bore = lambda a, b: cyl(((a + b) / 2, 0.0, -T), (1, 0, 0), 1.0, b - a + 2.0, 0)  # noqa: E731
    for owner, spans in (("side", mine), ("roof", theirs)):
        for k, (a, b) in enumerate(spans):
            kn = cyl(((a + b) / 2, 0.0, -T), (1, 0, 0), 2.5, b - a, 0.3) - bore(a, b)
            out[owner].append((f"{tag}_knuckle_{owner}{k}", "G", to_world(kn, frame_side)))
    lanes = lambda spans: [to_world(cyl(((a + b) / 2, 0.0, -T), (1, 0, 0), 2.75, b - a + 0.5, 0), frame_side) for a, b in spans]  # noqa: E731
    pin = to_world(cyl((90.0, 0.0, -T), (1, 0, 0), 1.0, 190.0, 0), frame_side)

    def clear(items, cuts):
        res = []
        for n, c, p in items:
            for q in cuts:
                bb, qb = p.bounding_box(), q.bounding_box()
                if bb.max.Y < qb.min.Y or bb.min.Y > qb.max.Y or bb.max.Z < qb.min.Z or bb.min.Z > qb.max.Z or bb.max.X < qb.min.X or bb.min.X > qb.max.X:
                    continue
                p = solidify(p - q)
                if p is None:
                    break
            if p is not None:
                res.append((n, c, p))
        return res

    side_items = clear(side_items, lanes(theirs) + [pin]) + out["side"]
    roof_items = clear(roof_items, lanes(mine) + [pin]) + out["roof"]
    return side_items, roof_items


# ------------------------------------------------------------------------------------------------ where the blades go
TRAILER_FRAMES = {
    "up_side": frame((XO, UP_ROOT_Y, ZH), (0, -1, 0), (0, 0, -1), (1, 0, 0)),
    "up_roof": frame((XI, UP_ROOT_Y, ZT), (0, -1, 0), (-1, 0, 0), (0, 0, 1)),
    "lo_side": frame((XO, LO_ROOT_Y, ZH), (0, 1, 0), (0, 0, -1), (1, 0, 0)),
    "lo_roof": frame((XI, LO_ROOT_Y, ZT), (0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    "mid_side": frame((XO, MID_Y, 148.0), (0, 1, 0), (0, 0, -1), (1, 0, 0)),
    "mid_roof": frame((36.0, MID_Y, ZT), (0, 1, 0), (-1, 0, 0), (0, 0, 1)),
}
# the +X side of the trailer becomes the robot's -X wing.  (root x, root z, angle of the blade below/above level, y of
# the outer face, outer face direction)
WING = {"up": dict(x=58.0, z=268.0, ang=12.0, y=62.0, n=-1.0), "lo": dict(x=160.0, z=232.0, ang=-58.0, y=115.0, n=1.0),
        "mid_side": dict(x=118.0, z=238.0, ang=-27.0, y=101.0, n=1.0), "mid_roof": dict(x=118.0, z=238.0, ang=-27.0, y=91.0, n=-1.0)}


def wing_frame(key):
    w = WING[key]
    a = np.radians(w["ang"])
    u = np.array((-np.cos(a), 0.0, np.sin(a)))
    down = np.array((-np.sin(a), 0.0, -np.cos(a)))
    if key.startswith("lo") or key.startswith("mid"):
        down = np.array((np.sin(a), 0.0, np.cos(a))) * -1.0 if False else np.array((-np.sin(a), 0.0, -np.cos(a)))
        if down[0] < 0:                          # these blades hang down and out: "below the leading edge" is inboard
            down = -down
    return frame((-w["x"], w["y"], w["z"]), u, down, (0.0, w["n"], 0.0))


def fold_matrix(t=1.0):
    """The roof skin of a clamshell turning down about the hinge until it lies against the side skin."""
    return rig.R((0, 1, 0), -90.0 * t, (XI, 0.0, ZH))


def blade_parts():
    """{name: (items in the trailer, matrix to the robot)} for the +X side."""
    out = {}
    for tag, make_side, make_roof in (("up", upper_side, upper_roof), ("lo", lower_side, lower_roof)):
        fs, fr = TRAILER_FRAMES[f"{tag}_side"], TRAILER_FRAMES[f"{tag}_roof"]
        side = [(n, c, to_world(p, fs)) for n, c, p in make_side()]
        roof = [(n, c, to_world(p, fr)) for n, c, p in make_roof()]
        side, roof = hinge_barrels(tag, fs, side, roof)
        m = between(fs, wing_frame(tag))
        out[f"{tag}_side"] = (side, m)
        out[f"{tag}_roof"] = (roof, m @ fold_matrix())
    for key, make in (("mid_side", mid_side), ("mid_roof", mid_roof)):
        f = TRAILER_FRAMES[key]
        out[key] = ([(n, c, to_world(p, f)) for n, c, p in make()], between(f, wing_frame(key)))
    return out


# ================================================================================================ trailer-only helpers
def side_frame(y=0.0, z=0.0):
    """Local (u, v, n) = (Y, z0 - Z, outward) on the +X side wall."""
    return frame((XO, y, z), (0, 1, 0), (0, 0, -1), (1, 0, 0))


def roof_frame(x=XI, y=0.0):
    """Local (u, v, n) = (Y, x0 - X, up) on the +X half roof."""
    return frame((x, y, ZT), (0, 1, 0), (-1, 0, 0), (0, 0, 1))


def side_plate(name, pts_yz, colour, dress):
    """A flat piece of the +X side wall drawn from its (Y, Z) outline; dress(plate, uv) adds its armour."""
    uv = lambda q: [(y, ZH - z) for y, z in q]                      # noqa: E731
    p = Plate(uv(pts_yz), colour, name=name)
    dress(p, uv)
    return [(n, c, to_world(q, side_frame(0.0, ZH))) for n, c, q in p.parts()]


def roof_plate(name, pts_yx, colour, dress):
    uv = lambda q: [(y, XI - x) for y, x in q]                      # noqa: E731
    p = Plate(uv(pts_yx), colour, name=name)
    dress(p, uv)
    return [(n, c, to_world(q, roof_frame())) for n, c, q in p.parts()]


# ------------------------------------------------------------------------------------------------ fillers of the jigsaw
def fill_front(P):
    pts = [(236.0, 123.0), (424.0, 123.0), (444.0, 113.6), (449.0, 114.2), (361.0, 155.0), (318.0, 135.4), (368.4, 197.8),
           (389.4, 214.6), (389.4, 219.0), (236.0, 219.0)]

    def dress(p, uv):
        p.inlay("red", uv([(238.0, 174.0), (270.0, 174.0), (322.0, 212.0), (384.0, 212.0), (376.0, 197.0), (330.0, 197.0), (280.0, 160.0), (238.0, 160.0)]), "A", 1.4, 0.4)
        p.inlay("white", uv([(238.0, 152.0), (282.0, 152.0), (314.0, 131.0), (326.0, 138.0), (290.0, 163.0), (282.0, 157.0), (238.0, 157.0)]), "W", 1.4, 0.8)
        p.inlay("step", uv([(238.0, 136.0), (300.0, 136.0), (318.0, 126.0), (436.0, 126.0), (430.0, 133.0), (321.0, 133.0), (303.0, 143.0), (238.0, 143.0)]), "W", 1.4, 0.8)
        p.inlay("lamp_bed", uv([(330.0, 124.0), (384.0, 124.0), (380.0, 133.0), (333.0, 133.0)]), "G", 1.6)
        p.inlay("lamp", uv([(336.0, 125.6), (378.0, 125.6), (375.0, 131.2), (338.0, 131.2)]), "L", 1.6, 0.9)
        p.raised("vent", uv([(240.0, 182.0), (268.0, 182.0), (268.0, 208.0), (240.0, 208.0)]), "K", 2.2)
        for k in range(4):
            p.raised(f"vent_slat{k}", uv([(242.0, 185.0 + 6 * k), (266.0, 185.0 + 6 * k), (266.0, 188.0 + 6 * k), (242.0, 188.0 + 6 * k)]), "G", 3.2, 0.4)
        p.bolts(uv([(280.0, 206.0), (300.0, 126.0), (380.0, 206.0), (244.0, 168.0)]))

    P["fill_front"] = side_plate("fill_front", pts, "B", dress)


def fill_rear(P):
    pts = [(456.0, 113.2), (608.0, 113.2), (608.0, 147.4), (586.0, 148.6), (574.6, 154.2), (574.6, 187.0), (572.0, 208.0), (549.0, 188.2),
           (512.0, 126.0), (456.0, 114.2)]

    def dress(p, uv):
        p.inlay("step", uv([(480.0, 117.0), (606.0, 117.0), (606.0, 127.0), (522.0, 127.0), (516.0, 121.0), (480.0, 121.0)]), "W", 1.4, 0.8)
        p.inlay("grey", uv([(528.0, 131.0), (566.0, 131.0), (566.0, 168.0), (546.0, 176.0)]), "G", 1.4, 0.5)
        p.inlay("lamp", uv([(580.0, 131.0), (601.0, 131.0), (601.0, 141.0), (580.0, 141.0)]), "L", 1.6, 0.9)
        p.inlay("red", uv([(522.0, 132.0), (528.0, 131.0), (556.0, 183.0), (550.0, 186.0)]), "A", 1.4, 0.6)
        p.bolts(uv([(600.0, 122.0), (570.0, 146.0), (552.0, 160.0)]))

    P["fill_rear"] = side_plate("fill_rear", pts, "B", dress)


def roof_fill_front(P):
    pts = [(236.0, 36.5), (297.0, 36.5), (297.0, 5.0), (440.0, 5.0), (361.0, 43.0), (318.0, 22.4),
           (368.6, 85.4), (388.4, 100.5), (236.0, 100.5)]

    def dress(p, uv):
        p.inlay("white", uv([(240.0, 62.0), (322.0, 62.0), (348.0, 76.0), (372.0, 97.0), (240.0, 97.0)]), "W", 1.4, 0.8)
        p.inlay("red", uv([(240.0, 50.0), (318.0, 50.0), (344.0, 66.0), (338.0, 70.0), (314.0, 57.0), (240.0, 57.0)]), "A", 1.4, 0.8)
        p.inlay("lamp", uv([(252.0, 80.0), (290.0, 80.0), (290.0, 88.0), (252.0, 88.0)]), "L", 1.6, 1.6)
        p.raised("blockA", uv([(298.0, 74.0), (332.0, 74.0), (340.0, 92.0), (298.0, 94.0)]), "G", 4.0, 2.0)
        p.slots(372.0, 10.0, 5, 7.0, 14.0, 2.6, 0.0)
        p.bolts(uv([(300.0, 44.0), (420.0, 8.0), (240.0, 42.0), (300.0, 96.0)]))

    P["roof_front"] = roof_plate("roof_front", pts, "B", dress)


def roof_fill_rear(P):
    pts = [(455.0, 1.5), (607.0, 1.5), (607.0, 35.0), (586.0, 35.6), (574.4, 41.8), (574.5, 95.0), (571.5, 98.5), (548.0, 76.0),
           (511.0, 13.5), (455.0, 4.5)]

    def dress(p, uv):
        p.inlay("white", uv([(520.0, 5.0), (602.0, 5.0), (602.0, 28.0), (534.0, 28.0)]), "W", 1.4, 0.8)
        p.inlay("lamp_bed", uv([(548.0, 40.0), (570.0, 44.0), (570.0, 72.0), (552.0, 58.0)]), "G", 1.6)
        p.inlay("lamp", uv([(553.0, 45.0), (567.0, 48.0), (567.0, 65.0), (556.0, 56.0)]), "L", 1.6, 1.4)
        p.raised("rail", uv([(540.0, 14.0), (590.0, 14.0), (586.0, 21.0), (546.0, 21.0)]), "G", 3.0, 1.0)
        p.groove((470.0, XI - 3.0), (520.0, XI - 3.0))
        p.bolts(uv([(600.0, 32.0), (480.0, 3.0), (566.0, 86.0)]))

    P["roof_rear"] = roof_plate("roof_rear", pts, "B", dress)


# the wedge left under the lower blade is itself a blade: same shape on the side and on the roof, snapped back to back
FIN = [(5.0, 64.6), (36.0, 52.4), (111.0, 43.4), (145.0, 31.4), (188.6, 18.8), (188.6, 64.6)]


def fin_plates(P):
    def dress(white):
        def d(p):
            p.inlay("band", [(40.0, 58.0), (186.0, 30.0), (186.0, 46.0), (60.0, 62.0)], "W" if white else "A", 1.4, 0.6)
            p.inlay("lamp", [(130.0, 50.0), (168.0, 42.0), (168.0, 49.0), (132.0, 56.0)], "L", 1.5, 0.9)
            p.inlay("tip_point", [(5.0, 64.6), (30.0, 55.0), (28.0, 62.6)], "L", 2.0, 1.0)
            p.groove((70.0, 54.0), (118.0, 48.0))
            p.bolts([(176.0, 58.0), (182.0, 28.0), (96.0, 55.0)])
        return d

    side = Plate(FIN, "B", name="fin_side")
    dress(True)(side)
    roof = Plate(FIN, "B", name="fin_roof")
    dress(False)(roof)
    P["fin_side"] = [(n, c, to_world(q, TRAILER_FRAMES["lo_side"])) for n, c, q in side.parts(False)]
    P["fin_roof"] = [(n, c, to_world(q, TRAILER_FRAMES["lo_roof"])) for n, c, q in roof.parts(False)]


# ------------------------------------------------------------------------------------------------ lower skirt -> armour
BOOT_A = [(452.0, 112.4), (606.5, 112.4), (606.5, 58.0), (500.0, 58.0), (488.0, 64.0)]
BOOT_B = [(609.5, 112.4), (730.5, 112.4), (730.5, 58.0), (712.0, 58.0), (707.0, 63.0), (707.0, 20.0), (693.0, 20.0), (693.0, 65.0),
          (647.0, 65.0), (647.0, 20.0), (633.0, 20.0), (633.0, 63.0), (628.0, 58.0), (609.5, 58.0)]
HEEL = [(733.0, 58.0), (753.0, 58.0), (753.0, 20.0), (767.0, 20.0), (767.0, 58.0), (786.0, 58.0), (799.5, 73.0), (799.5, 128.6), (759.0, 121.4), (735.0, 117.4), (733.0, 112.4)]
PYLON = [(779.8, 150.0), (799.5, 142.0), (799.5, 219.0), (779.8, 219.0)]


def lamp_pod(p, uv, tag, pts, inner):
    p.raised(f"{tag}_pod", uv(pts), "G", 3.0, 1.4)
    p.raised(f"{tag}_glass", uv(inner), "L", 3.8, 0.6)


def skirt(P):
    def boot_a(p, uv):
        p.inlay("white", uv([(488.0, 66.0), (504.0, 61.0), (604.0, 61.0), (604.0, 71.0), (510.0, 71.0), (500.0, 75.0)]), "W", 1.4, 0.8)
        p.raised("wedge", uv([(470.0, 108.0), (512.0, 79.0), (588.0, 79.0), (600.0, 108.0)]), "B", 4.0, 3.0)
        lamp_pod(p, uv, "big", [(516.0, 86.0), (568.0, 86.0), (574.0, 102.0), (520.0, 102.0)], [(522.0, 90.0), (563.0, 90.0), (567.0, 98.0), (525.0, 98.0)])
        p.inlay("grey", uv([(530.0, 73.0), (590.0, 73.0), (590.0, 77.0), (530.0, 77.0)]), "K", 1.8)
        p.bolts(uv([(460.0, 108.0), (600.0, 66.0), (504.0, 68.0)]))

    def boot_b(p, uv):
        p.inlay("white", uv([(612.0, 62.0), (626.0, 62.0), (636.0, 70.0), (704.0, 70.0), (714.0, 62.0), (728.0, 62.0), (728.0, 74.0), (612.0, 74.0)]), "W", 1.4, 0.8)
        p.raised("wedge", uv([(612.0, 80.0), (726.0, 80.0), (720.0, 109.0), (618.0, 109.0)]), "B", 4.0, 3.0)
        lamp_pod(p, uv, "big", [(626.0, 86.0), (668.0, 86.0), (664.0, 102.0), (630.0, 102.0)], [(631.0, 90.0), (662.0, 90.0), (659.0, 98.0), (634.0, 98.0)])
        lamp_pod(p, uv, "small", [(684.0, 88.0), (712.0, 88.0), (708.0, 100.0), (688.0, 100.0)], [(689.0, 91.0), (707.0, 91.0), (704.0, 97.0), (692.0, 97.0)])
        p.bolts(uv([(616.0, 108.0), (722.0, 66.0), (676.0, 94.0)]))

    def heel(p, uv):
        p.inlay("white", uv([(736.0, 62.0), (782.0, 62.0), (794.0, 75.0), (794.0, 86.0), (736.0, 86.0)]), "W", 1.4, 0.8)
        p.raised("wedge", uv([(742.0, 90.0), (794.0, 90.0), (790.0, 112.0), (746.0, 108.0)]), "B", 3.2, 2.0)
        lamp_pod(p, uv, "tail", [(752.0, 94.0), (784.0, 94.0), (782.0, 106.0), (754.0, 105.0)], [(756.0, 97.0), (780.0, 97.0), (779.0, 102.0), (757.0, 101.6)])
        p.bolts(uv([(738.0, 106.0), (790.0, 66.0), (796.0, 118.0)]))

    def pylon(p, uv):
        lamp_pod(p, uv, "lamp", [(783.0, 158.0), (796.0, 158.0), (796.0, 206.0), (783.0, 206.0)], [(786.0, 162.0), (793.0, 162.0), (793.0, 202.0), (786.0, 202.0)])
        p.bolts(uv([(789.0, 214.0), (789.0, 152.0)]))

    P["pylon"] = side_plate("pylon", PYLON, "B", pylon)
    def hubs(*ys):
        out = []
        for y in ys:
            out.append((f"hub_boss{int(y)}", "G", cyl(((91.2 + XI + 0.2) / 2, y, WHEEL_R), (1, 0, 0), 5.2, XI + 0.2 - 91.2, 0.8)))
            out.append((f"hub_peg{int(y)}", "G", cyl((89.0, y, WHEEL_R), (1, 0, 0), 2.45, 4.6, 0.3)))
        return out

    P["boot_a"] = side_plate("boot_a", BOOT_A, "B", boot_a)
    P["boot_b"] = side_plate("boot_b", BOOT_B, "B", boot_b) + hubs(AXLES[0], AXLES[1])
    P["heel"] = side_plate("heel", HEEL, "B", heel) + hubs(AXLES[2])


def wheel(y):
    x, z, r = WHEEL_X, WHEEL_R, WHEEL_R
    tyre = cyl((x, y, z), (1, 0, 0), r, WHEEL_W, 2.4) - cyl((x, y, z), (1, 0, 0), r - 9.0, WHEEL_W + 2, 0)
    for k in range(18):
        g = box(x - 8, x + 8, y - 1.4, y + 1.4, z + r - 2.0, z + r + 3.0, 0)
        tyre = tyre - g.moved(rig.location(rig.R((1, 0, 0), 20.0 * k, (x, y, z))))
    rim = cyl((x, y, z), (1, 0, 0), r - 8.9, WHEEL_W - 1.4, 0.8)
    for s_ in (1.0, -1.0):
        rim = rim - (cyl((x + s_ * WHEEL_W / 2, y, z), (1, 0, 0), r - 11.0, 5.0, 0) - cyl((x, y, z), (1, 0, 0), 6.4, 40.0, 0))
    rim = rim - cyl((x + WHEEL_W / 2 - 1.4, y, z), (1, 0, 0), 2.6, 5.6, 0)           # socket for the hub peg
    out = [("tyre", "K", tyre), ("rim", "G", rim)]
    for k in range(6):
        a = np.radians(60 * k + 15)
        out.append((f"lug{k}", "K", cyl((x + 4.4, y + 10.6 * np.cos(a), z + 10.6 * np.sin(a)), (1, 0, 0), 1.5, 2.2, 0.3)))
    return out


def wheels(P):
    for i, y in enumerate(AXLES):
        P[f"wheel{i + 1}"] = [(f"w{i + 1}_{n}", c, p) for n, c, p in wheel(y)]


# ------------------------------------------------------------------------------------------------ middle of the trailer
def thruster(P):
    """Front vent block of one side: trailer front corner -> lamp block on the backpack."""
    x0, x1, y0, y1, z0, z1 = 40.0, 100.4, 235.8, 272.0, 150.0, 210.8
    shell = box(x0, x1, y0, y1, z0, z1, 6.0)
    shell = shell - box(52.0, 92.0, y0 - 1, y0 + 2.2, 158.0, 206.0, 0)
    shell = shell - box(x1 - 1.4, x1 + 1, y0 + 8, y1 - 8, 168.0, 200.0, 0)
    shell = shell - box(x0 + 8, x1 - 8, y0 + 6, y1 - 6, z1 - 1.4, z1 + 1, 0)
    out = [("lamp_bed", "G", box(52.0, 92.0, y0 + 1.4, y0 + 2.2, 158.0, 206.0, 0))]
    for i in range(3):
        for j in range(5):
            out.append((f"cell{i}{j}", "L", box(55.0 + 12.4 * i, 65.0 + 12.4 * i, y0 + 0.2, y0 + 1.5, 161.0 + 9.0 * j, 168.0 + 9.0 * j, 0.4)))
    out.append(("lamp_frame", "W", box(48.0, 96.0, y0 - 0.8, y0 + 1.2, 153.0, 211.0, 1.0) - box(52.0, 92.0, y0 - 2, y0 + 3, 158.0, 206.0, 0)))
    shell = shell - box(48.0, 96.0, y0 - 1, y0 + 1.2, 153.0, 211.0, 0)
    for k in range(5):
        out.append((f"side_slat{k}", "K", box(x1 - 1.5, x1 - 0.4, y0 + 9, y1 - 9, 170.0 + 6 * k, 173.4 + 6 * k, 0.2)))
    out.append(("top_pad", "W", box(x0 + 8.3, x1 - 8.3, y0 + 6.3, y1 - 6.3, z1 - 1.4, z1 + 2.6, 1.6)))
    bumper = box(44.0, 100.4, y0, y0 + 24.0, 123.6, z0 - 0.2, 3.0) - box(56.0, 88.0, y0 - 1, y0 + 1.4, 128.0, 143.0, 0)
    out += [("bumper", "W", bumper), ("bumper_bed", "G", box(56.0, 88.0, y0 + 0.8, y0 + 1.4, 128.0, 143.0, 0)),
            ("bumper_lamp", "L", box(59.0, 85.0, y0 - 0.2, y0 + 0.9, 131.0, 140.0, 0.4))]
    shell, rivets = greeble.detail(solidify(shell), min_area=900.0, max_faces=3, inset=2.4)
    out.append(("shell", "B", shell))
    out += [(f"rivet{i}", "G", r) for i, r in enumerate(rivets)]
    P["thruster_R"] = [(f"thr_{n}", c, p) for n, c, p in out]


def hatch(P):
    shell = kit.prism_x([(236.4, 186.0), (298.0, 186.0), (298.0, 213.6), (246.0, 213.6), (236.4, 206.0)], -37.0, 37.0)
    out = []
    crest = kit.prism_x([(240.0, 213.6), (292.0, 213.6), (286.0, 224.0), (252.0, 224.0), (240.0, 216.0)], -22.0, 22.0)
    crest = crest - box(-12.0, 12.0, 262.0, 280.0, 221.0, 226.0, 0)
    out += [("hatch_crest", "W", crest), ("hatch_lamp_bed", "G", box(-12.0, 12.0, 262.0, 280.0, 221.0, 221.8, 0)),
            ("hatch_lamp", "L", box(-9.0, 9.0, 265.0, 277.0, 221.6, 222.8, 0.4))]
    shell = shell - box(-30.0, 30.0, 235.0, 238.4, 190.0, 203.0, 0)
    out.append(("hatch_grille_bed", "K", box(-30.0, 30.0, 237.6, 238.4, 190.0, 203.0, 0)))
    for k in range(5):
        out.append((f"hatch_grille{k}", "G", box(-28.0 + 12.0 * k, -20.0 + 12.0 * k, 236.4, 237.7, 191.0, 202.0, 0.3)))
    for s_ in (1, -1):
        shell = shell - box(min(s_ * 24, s_ * 33), max(s_ * 24, s_ * 33), 250.0, 292.0, 212.4, 216, 0)
        out.append((f"hatch_stripe{s_ > 0}", "A", box(min(s_ * 24.3, s_ * 32.7), max(s_ * 24.3, s_ * 32.7), 250.3, 291.7, 212.4, 214.6, 0.5)))
    out.append(("hatch_shell", "W", shell))
    P["hatch"] = out


def coupler(P):
    """Red coupling box under the front, kingpin underneath -> lower backpack.  The pipe to the cab is its own piece."""
    red = solidify(box(-20.0, 20.0, 240.0, 336.0, 128.0, 149.6, 4.0) + box(-20.0, 20.0, 240.0, 262.0, 149.4, 166.0, 3.0))
    red = red - cyl((0.0, 247.0, PIPE_Z), (0, 1, 0), 9.4, 14.4, 0)
    out = []
    red = red - box(-12.0, 12.0, 239.0, 242.0, 131.0, 138.0, 0)
    out += [("cp_lamp_bed", "G", box(-12.0, 12.0, 241.2, 242.0, 131.0, 138.0, 0)),
            ("cp_lamp", "L", box(-9.0, 9.0, 240.4, 241.3, 132.6, 136.4, 0.3))]
    for k in range(6):
        red = red - box(-21.0, -18.4, 268.0 + 11 * k, 273.0 + 11 * k, 132.0, 146.0, 0)
        red = red - box(18.4, 21.0, 268.0 + 11 * k, 273.0 + 11 * k, 132.0, 146.0, 0)
    red = red - cyl((0.0, FIFTH_Y, 130.0), (0, 0, 1), 4.1, 5.0, 0)
    out += [("cp_body", "A", red),
            ("cp_king", "G", cyl((0.0, FIFTH_Y, 124.0), (0, 0, 1), 3.9, 12.0, 0.4)),
            ("cp_kingflange", "G", cyl((0.0, FIFTH_Y, 126.4), (0, 0, 1), 6.4, 3.0, 0.6) - cyl((0.0, FIFTH_Y, 126.4), (0, 0, 1), 3.8, 5, 0))]
    P["coupler"] = out
    P["pipe"] = [("cp_ball", "G", Sphere(6.0).moved(Location((0.0, CUP_Y, PIPE_Z)))),
                 ("cp_neck", "K", cyl((0.0, CUP_Y + 6.5, PIPE_Z), (0, 1, 0), 4.2, 5.0, 0.0)),
                 ("cp_pipe", "G", cyl((0.0, (CUP_Y + 8.6 + 254.0) / 2, PIPE_Z), (0, 1, 0), 9.2, 254.0 - CUP_Y - 8.6, 1.0)),
                 ("cp_collar", "G", cyl((0.0, 229.0, PIPE_Z), (0, 1, 0), 11.4, 4.0, 0.8) - cyl((0.0, 229.0, PIPE_Z), (0, 1, 0), 9.1, 6, 0))]


SPINE_Y, SPINE_Z = (300.0, 470.0), (160.0, 196.0)


def spine(P):
    """Front chassis spine -> the backpack's spine (its top face is what shows from behind)."""
    y0, y1 = SPINE_Y
    z0, z1 = SPINE_Z
    shell = kit.prism_y([(-21.0, z0 + 8), (-13.0, z0), (13.0, z0), (21.0, z0 + 8), (21.0, z1 - 6), (15.0, z1), (-15.0, z1), (-21.0, z1 - 6)], y0, y1)
    out = []
    shell = shell - box(-10.0, 10.0, y0 + 40, y1 + 1, z1 - 4.0, z1 + 2, 0)
    out.append(("sp_bed", "K", box(-10.0, 10.0, y0 + 40, y1, z1 - 4.0, z1 - 3.0, 0)))
    for k in range(9):
        out.append((f"sp_rib{k}", "G" if k % 3 else "B", box(-9.4, 9.4, y0 + 44 + 14 * k, y0 + 52 + 14 * k, z1 - 3.1, z1 + 1.6, 1.2)))
    cap = kit.prism_y([(-17.0, z1 - 0.2), (17.0, z1 - 0.2), (13.0, z1 + 7.0), (-13.0, z1 + 7.0)], y0 + 2, y0 + 38)
    cap = cap - box(-8.0, 8.0, y0 + 9, y0 + 31, z1 + 5.6, z1 + 9, 0)
    out += [("sp_cap", "B", cap), ("sp_cap_pad", "W", box(-8.0, 8.0, y0 + 9, y0 + 31, z1 + 5.4, z1 + 6.4, 0.4))]
    for s_ in (1, -1):
        bx = lambda a, b, *r: box(min(s_ * a, s_ * b), max(s_ * a, s_ * b), *r)  # noqa: E731
        for k in range(7):
            shell = shell - bx(19.6, 24, y0 + 14 + 22 * k, y0 + 24 + 22 * k, z0 + 14, z1 - 12, 0)
        out.append((f"sp_pipe{s_ > 0}", "G", cyl((s_ * 17.0, (y0 + y1) / 2, z0 + 3.4), (0, 1, 0), 2.6, y1 - y0 - 10, 0.6)))
    out.append(("sp_body", "K", shell))
    P["spine"] = out


def side_rails(P):
    """Two dark side rails of the chassis spine -> the rails either side of the backpack spine."""
    x0, x1 = 22.4, 38.0
    bar = box(x0, x1, 300.0, 440.0, 160.0, 192.0, 4.0)
    out = []
    for k in range(4):
        bar = bar - box(x0 + 3.5, x1 - 3.5, 322.0 + 28 * k, 338.0 + 28 * k, 189.4, 196.0, 0)
        out.append((f"rail_slot{k}", "K", box(x0 + 3.6, x1 - 3.6, 322.1 + 28 * k, 337.9 + 28 * k, 189.4, 190.4, 0)))
    bar = bar - box(x0 + 3.0, x1 - 3.0, 304.0, 314.0, 190.0, 196.0, 0)
    out += [("rail_lamp", "L", box(x0 + 3.4, x1 - 3.4, 304.4, 313.6, 190.0, 192.4, 0.5)), ("rail_bar", "B", bar)]
    P["rail_R"] = out


def arms(P):
    """Rear chassis rails -> the two arms that carry the middle and lower blades from the backpack."""
    bar = box(8.0, 21.6, 470.5, 599.5, 154.0, 166.0, 3.0)
    for k in range(6):
        bar = bar - box(11.0, 18.6, 482.0 + 19 * k, 494.0 + 19 * k, 163.6, 170.0, 0)
    out = [("arm_bar", "K", bar)]
    for k, y in enumerate((477.4, 593.0)):
        out.append((f"arm_boss{k}", "G", cyl((14.8, y, 160.0), (0, 0, 1), 6.2, 14.4, 1.0)))
    P["arm_R"] = out


def tail(P):
    body = box(-32.0, 32.0, 772.0, 799.4, 128.0, 206.0, 4.0)
    out = []
    for k, z in enumerate((140.0, 156.0, 172.0)):
        body = body - box(-22.0, 22.0, 797.8, 801.0, z, z + 9.0, 0)
        out.append((f"tail_bed{k}", "G", box(-22.0, 22.0, 797.8, 798.6, z, z + 9.0, 0)))
        out.append((f"tail_bar{k}", "L" if k == 1 else "A", box(-19.0, 19.0, 798.4, 799.4, z + 2.0, z + 7.0, 0.3)))
    out.append(("tail_body", "K", body))
    P["tail"] = out
    beam = box(-7.0, 7.0, 600.5, 771.8, 168.0, 182.0, 3.0)
    for k in range(6):
        beam = beam - box(-3.0, 3.0, 622.0 + 22 * k, 636.0 + 22 * k, 179.4, 186.0, 0)
    P["stand"] = [("stand_bar", "G", beam), ("stand_foot", "K", box(-16.0, 16.0, 600.5, 610.0, 163.0, 168.2, 1.6))]


# ------------------------------------------------------------------------------------------------ cannons
CAN_PIN = (336.0, 246.0)          # (y, z) of each cannon's pivot on the saddle, trailer
CAN_X = 24.0


def cannon_parts(P):
    py, pz = CAN_PIN
    x = CAN_X
    out = []
    breech = box(12.0, 37.0, py - 20.0, py + 30.0, pz - 13.0, pz + 14.0, 6.0)
    breech = breech - box(35.6, 39.0, py - 10.0, py + 24.0, pz - 5.0, pz + 5.0, 0)
    for k in range(4):
        breech = breech - box(11.0, 38.0, py + 6.0 + 6 * k, py + 8.6 + 6 * k, pz + 10.6, pz + 17.0, 0)
    out += [("breech_lamp_bed", "G", box(35.4, 36.2, py - 10.0, py + 24.0, pz - 5.0, pz + 5.0, 0)),
            ("breech_lamp", "L", box(36.0, 37.6, py - 6.0, py + 20.0, pz - 3.4, pz + 3.4, 0.5)),
            ("breech_cap", "G", box(16.0, 33.0, py - 14.0, py + 6.0, pz + 13.6, pz + 18.0, 1.6)),
            ("breech_back", "K", cyl((x, py + 33.0, pz), (0, 1, 0), 9.5, 8.0, 2.0)),
            ("breech", "K", breech),
            ("collar", "G", cyl((x, py - 28.0, pz), (0, 1, 0), 12.4, 18.0, 2.4) - cyl((x, py - 28.0, pz), (0, 1, 0), 8.4, 30.0, 0)),
            ("collar_band", "B", cyl((x, py - 39.0, pz), (0, 1, 0), 11.6, 4.6, 0.8) - cyl((x, py - 39.0, pz), (0, 1, 0), 8.4, 8.0, 0))]
    barrel = cyl((x, py - 70.0, pz), (0, 1, 0), 8.8, 104.0, 0.6)
    barrel = barrel - cyl((x, py - 122.0, pz), (0, 1, 0), 5.6, 36.0, 0)
    out.append(("barrel", "G", barrel))
    for k, (d, r, w, c) in enumerate(((56.0, 10.8, 8.0, "G"), (88.0, 10.0, 4.0, "K"), (116.0, 11.8, 14.0, "G"))):
        ring = cyl((x, py - d, pz), (0, 1, 0), r, w, 1.4) - cyl((x, py - d, pz), (0, 1, 0), 5.6 if d > 110 else 8.7, w + 4, 0)
        out.append((f"ring{k}", c, ring))
    P["cannon_R"] = [(f"can_{n}", c, p) for n, c, p in out]


def saddle(P):
    py, pz = CAN_PIN
    base = kit.prism_y([(-26.0, ZT + 2.8), (26.0, ZT + 2.8), (18.0, ZT + 10.0), (-18.0, ZT + 10.0)], 312.0, 368.0)
    base = base - box(-8.0, 8.0, 352.0, 366.0, ZT + 7.0, ZT + 12, 0)
    for s_ in (1, -1):
        for k in range(3):
            base = base - box(min(s_ * 20.0, s_ * 30.0), max(s_ * 20.0, s_ * 30.0), 320.0 + 14 * k, 326.0 + 14 * k, ZT + 5.0, ZT + 12, 0)
    out = [("saddle", "B", base), ("saddle_lamp", "L", box(-6.4, 6.4, 354.0, 364.0, ZT + 7.0, ZT + 8.6, 0.5)),
           ("saddle_post", "G", box(-9.0, 9.0, py - 12.0, py + 12.0, ZT + 9.8, pz + 4.0, 2.6)),
           ("saddle_axle", "K", cyl((0.0, py, pz), (1, 0, 0), 3.4, 23.9, 0.3))]
    P["saddle"] = out


# ================================================================================================ the whole kit
def mirrored_items(items):
    return [(n, c, mirror(p, about=Plane.YZ)) for n, c, p in items]


def trailer_pieces():
    """{piece name: [(part name, colour, solid in the trailer)]}, both sides."""
    P = {}
    for k, (items, _) in blade_parts().items():
        P[k] = items
    for f in (fill_front, fill_rear, roof_fill_front, roof_fill_rear, fin_plates, skirt, wheels, thruster, side_rails, arms, cannon_parts):
        f(P)
    paired = {}
    for k in list(P):
        base = k[:-2] if k.endswith("_R") else k
        paired[f"{base}_R"] = P.pop(k)
        paired[f"{base}_L"] = [(f"{n}_L", c, p) for n, c, p in mirrored_items(paired[f"{base}_R"])]
    C = {}
    for f in (hatch, coupler, spine, tail, saddle):
        f(C)
    paired.update(C)
    return paired


# ================================================================================================ winged placement
def corners(items):
    lo, hi = wear.bounds(items)
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])


def at(items, rot, where):
    return wear.place_at(items, rot, where)


def shift(x=0.0, y=0.0, z=0.0):
    return rig.T(x, y, z)


STAND_UP = rig.R((1, 0, 0), -90.0, (0, 0, 0))        # trailer front -> up, trailer top -> the back of the robot
# back-to-back pairs behind the upper wing: (root x, root z, angle, y of the side half's outer face, of the roof half's)
UNDER = dict(x=52.0, z=262.0, ang=-4.0, y_side=87.0, y_roof=77.0)
FIN_AT = dict(x=140.0, z=150.0, ang=-28.0, y_side=77.0, y_roof=87.0)
ARM_FROM, ARM_TO = np.array((-38.0, 123.0, 238.0)), np.array((-166.0, 123.0, 224.0))
CAN_AT = np.array((54.0, 112.0, 300.6))      # seated on top of the two lamp blocks
CAN_DIR = np.array((0.20, -0.62, 0.76))


BOOT_AT, BOOT_YAW = (-104.0, -62.0, 82.0), 45.0


def blade_robot_frame(a, y, n, point_out=True):
    ang = np.radians(a["ang"])
    u = np.array((-np.cos(ang), 0.0, np.sin(ang)))
    v = np.array((-np.sin(ang), 0.0, -np.cos(ang)))
    return frame((-a["x"], y, a["z"]), u, v, (0.0, n, 0.0))


def winged_matrices(P):
    """{piece: trailer -> standing robot}.  _R pieces go where the table says; _L pieces get the mirrored move."""
    M = {}
    for k, (_, m) in blade_parts().items():
        M[f"{k}_R"] = m
    # the two pairs of wedge pieces, each snapped back to back
    side_f = frame((XO, 236.0, ZH), (0, 1, 0), (0, 0, -1), (1, 0, 0))
    roof_f = frame((XI, 236.0, ZT), (0, 1, 0), (-1, 0, 0), (0, 0, 1))
    M["fill_front_R"] = between(side_f, blade_robot_frame(UNDER, UNDER["y_side"], 1.0))
    M["roof_front_R"] = between(roof_f, blade_robot_frame(UNDER, UNDER["y_roof"], -1.0))
    # fin: wide end at the root, the point outwards
    fs = frame((XO, LO_ROOT_Y + 188.6, ZH - 19.0), (0, -1, 0), (0, 0, -1), (1, 0, 0))
    fr = frame((XI - 19.0, LO_ROOT_Y + 188.6, ZT), (0, -1, 0), (-1, 0, 0), (0, 0, 1))
    M["fin_side_R"] = between(fs, blade_robot_frame(FIN_AT, FIN_AT["y_side"], -1.0))
    M["fin_roof_R"] = between(fr, blade_robot_frame(FIN_AT, FIN_AT["y_roof"], 1.0))
    # wing-root armour behind the upper blade
    M["fill_rear_R"] = at(P["fill_rear_R"], wear.turn("+y", "-x", "+z"), (("c", -104.0), ("min", 136.0), ("c", 240.0)))
    # leg armour (the +X skirt goes to the robot's -X leg).  Plate B keeps its two wheels, tucked inside it against the
    # calf; plate A sits over it, point up towards the knee
    M["boot_b_R"] = at(P["boot_b_R"], wear.turn("-x", "-z", "-y"), (("max", -86.5), ("min", 8.0), ("min", 14.0)))
    c_, s_ = np.cos(np.radians(BOOT_YAW)), np.sin(np.radians(BOOT_YAW))
    t_boot = frame((XO, 529.25, 85.2), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    M["boot_a_R"] = between(t_boot, frame(BOOT_AT, (0, 0, -1), (c_, -s_, 0.0), (-s_, -c_, 0.0)))
    for i, x in ((1, 49.8), (2, 37.6)):                          # pushed onto the heel axle beside the third wheel
        c = np.array((WHEEL_X, AXLES[i - 1], WHEEL_R))
        M[f"wheel{i}_R"] = rig.T(*(np.array((x, 108.0, WHEEL_R)) - c))
    # heel plate keeps its wheel: slid in behind the foot, the wheel on the floor
    heel = shift(-23.0, 108.0 - AXLES[2], 0.0)
    M["heel_R"] = heel
    M["wheel3_R"] = heel
    M["roof_rear_R"] = at(P["roof_rear_R"], wear.turn("+x", "-z", "+y"), (("c", -50.0), ("min", 66.0), ("max", 172.0)))
    M["pylon_R"] = at(P["pylon_R"], wear.turn("+y", "-x", "+z"), (("c", -50.0), ("min", 76.8), ("min", 66.0)))
    # front vent block -> lamp block on the backpack, lamp grid facing back
    M["thruster_R"] = at(P["thruster_R"], rig.R((0, 0, 1), 180.0, (0, 0, 0)), (("c", -69.5), ("min", 97.5), ("c", 224.0)))
    M["rail_R"] = at(P["rail_R"], STAND_UP, (("c", 30.2), ("min", 52.0), ("max", 286.0)))
    # arms: a rail from the backpack out to the lower blades
    t_arm = frame((14.8, 470.5, 160.0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    u = ARM_TO - ARM_FROM
    u = u / np.linalg.norm(u)
    v = np.array((0.0, 0.0, 1.0)) - u * u[2]
    v = v / np.linalg.norm(v)
    M["arm_R"] = between(t_arm, frame(ARM_FROM, u, v, np.cross(u, v)))
    # cannons: ball pivot on the saddle, splayed in a V, tipped forward
    py, pz = CAN_PIN
    d = CAN_DIR / np.linalg.norm(CAN_DIR)
    dr = np.array((-d[0], d[1], d[2]))               # the +X cannon leans to -x on the robot
    up = np.array((0.0, 0.0, 1.0)) - dr * dr[2]
    up = up / np.linalg.norm(up)
    t_can = frame((CAN_X, py, pz), (0, -1, 0), (0, 0, 1), np.cross((0, -1, 0), (0, 0, 1)))
    M["cannon_R"] = between(t_can, frame((-CAN_AT[0], CAN_AT[1], CAN_AT[2]), dr, up, np.cross(dr, up)))
    for k in list(M):
        if k.endswith("_R"):
            M[k[:-2] + "_L"] = MIRROR @ M[k] @ MIRROR
    # the middle pieces
    M["spine"] = at(P["spine"], STAND_UP, (("c", 0.0), ("min", 46.0), ("max", 287.5)))
    M["hatch"] = at(P["hatch"], STAND_UP, (("c", 0.0), ("min", 97.5), ("max", 286.0)))
    M["coupler"] = at(P["coupler"], STAND_UP, (("c", 0.0), ("min", 97.5), ("max", 222.0)))
    M["tail"] = at(P["tail"], np.eye(4), (("c", 0.0), ("min", 97.5), ("max", 125.0)))
    # the cannon saddle turns over onto the top of the backpack, its post plugged down into it
    M["saddle"] = at(P["saddle"], rig.R((0, 1, 0), 180.0, (0, 0, 0)), (("c", 0.0), ("c", 80.0), ("max", 295.5)))
    # the pipe goes up inside the backpack spine
    M["pipe"] = rig.T(0.0, 66.0, 205.0) @ rig.R((1, 0, 0), -90.0, (0, 0, 0)) @ rig.T(0.0, -236.0, -PIPE_Z)
    M["stand"] = stand_matrix()
    return M


STAND_PIVOT = np.array((0.0, 143.0, 150.0))          # on the back of the coupling box
STAND_PAD = [(x, y, z) for x in (-16.0, 16.0) for y in (600.5, 610.0) for z in (163.0, 168.2)]   # corners, trailer


def stand_matrix():
    """The chassis keel hung from its upper end on the back of the coupling box and swung back until its foot meets
    the floor."""
    length = 764.0 - 605.0
    t = frame((0.0, 764.0, 175.0), (0, -1, 0), (0, 0, 1), np.cross((0, -1, 0), (0, 0, 1)))

    def at_angle(back):
        u = np.array((0.0, np.sin(back), -np.cos(back)))
        v = np.array((0.0, np.cos(back), np.sin(back)))
        return between(t, frame(STAND_PIVOT, u, v, np.cross(u, v)))

    low, high = 0.0, np.radians(80.0)                  # hanging straight down it is too long, swung far back too short
    for _ in range(40):
        mid = (low + high) / 2
        if rig.apply(at_angle(mid), np.array(STAND_PAD))[:, 2].min() < 0.0:
            low = mid
        else:
            high = mid
    return at_angle(high)


def drill_mounts(P, M):
    """Let one piece pass into another where they are joined on the robot: the arm runs through the lamp block, the
    pipe slides into the spine.  Returns the pieces with those channels cut."""
    cuts = (("thruster_R", "arm_R"), ("thruster_L", "arm_L"), ("spine", "pipe"), ("spine", "saddle"), ("hatch", "saddle"),
            ("rail_R", "saddle"), ("rail_L", "saddle"))
    for host, guest in cuts:
        back = np.linalg.inv(M[host]) @ M[guest]
        tools = []
        for n, c, p in P[guest]:
            q = p.moved(rig.location(back))
            b = q.bounding_box()
            if guest == "pipe":
                mid, ax = None, None
            tools.append(q)
        new = []
        for n, c, p in P[host]:
            for q in tools:
                bp, bq = p.bounding_box(), q.bounding_box()
                if bp.max.X < bq.min.X or bp.min.X > bq.max.X or bp.max.Y < bq.min.Y or bp.min.Y > bq.max.Y or bp.max.Z < bq.min.Z or bp.min.Z > bq.max.Z:
                    continue
                p = solidify(p - q)
                if p is None:
                    break
            if p is not None:
                new.append((n, c, p))
        P[host] = new
    return P


def kit_pieces():
    """(pieces in the trailer, {piece: matrix onto the standing robot})"""
    P = trailer_pieces()
    M = winged_matrices(P)
    return drill_mounts(P, M), M


# pieces that exist only to hold the wheels while towing (they stay on the chassis: stored on the backpack arms)
def trailer_items(P=None):
    P = P or kit_pieces()[0]
    return [(n, c, p, k) for k, v in P.items() for n, c, p in v]


def winged_items(P=None, M=None):
    if P is None:
        P, M = kit_pieces()
    return [(n, c, p.moved(rig.location(M[k])), k) for k, v in P.items() if k in M for n, c, p in v]


def unplaced(P, M):
    return sorted(k for k in P if k not in M)
