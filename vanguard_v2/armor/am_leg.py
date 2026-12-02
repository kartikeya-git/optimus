"""
LEG ARMOUR = the exoskeleton's right leg.  Frame: COMBINED form (floor Z 0, the robot's soles at Z 100).

The robot stands on a footplate (the cradle) inside the boot.  Below the cradle the boot is the exoskeleton's own shin
and ankle: hollow, and that is where the three trailer wheels live.  A strut rises behind the robot's thigh to the
backpack, so the weight of the pack goes down to the floor and not through the robot's joints.

groups (each moving one has exactly ONE joint, listed in JOINTS)
  front, rear   the two clamshell halves; four snap pegs join them round the robot's leg
  flap          slanted lower side of the trailer over the truck: vertical hinge on the wall's top front edge
  bogie         three trailer wheels on a slider with end stops
  strut         thigh strut to the backpack: hinge at the boot, cross pin that snaps into a fork on the pack
  foot          the exoskeleton's foot, on a screwed ankle roll hinge with an arc-slot stop
  toe           toe cap, hinged along the front of the sole

The shin is drawn in the LEG frame (the leg stood upright, its 15 degree stance taken out) and then leaned out.
"""
import numpy as np

import am_base as ab
from am_base import LIFT, Joint, chamfered_rect, cyl, cyl_between, envelope, hollow, kit, knuckles, mass, rig, solid, ybox

HIP = (float(rig.HIP[0]), float(rig.HIP[1]), float(rig.HIP[2]) + LIFT)
LEAN = float(rig.LEAN_LEG)
UNLEAN = rig.R((0, 1, 0), LEAN, HIP)                    # combined form -> leg frame
LEANED = np.linalg.inv(UNLEAN)


def to_comb(p):
    return rig.apply(LEANED, np.array([p], float))[0]


def comb_dir(v):
    return LEANED[:3, :3] @ np.array(v, float)


# leg frame -> truck frame: shin up, sole to the tail; the right boot goes to the -X side of the trailer
LEG_MAP = np.array([[-1.0, 0, 0, -15.5], [0, 0, -1, 712.0], [0, -1, 0, 140.0], [0, 0, 0, 1]])
LEG_BASE = LEG_MAP @ UNLEAN

ANKLE_L = np.array((22.34, 0.0, 19.0))                  # exo ankle, leg frame
ANKLE_C = to_comb(ANKLE_L)
WHEEL_Z = (56.0, 106.0, 156.0)                          # along the leg
WHEEL_R, WHEEL_X = 22.0, (80.4, 92.0)
Y_UP, Y_DOWN = 40.0, 116.0                              # wheel centres: stowed in the boot / on the road
STRUT_LOW = np.array((45.0, 70.0, 205.0))               # leg frame
STRUT_HIGH = np.array((45.0, 66.0, 311.0))
FLAP_HINGE = (99.8, 231.8)                              # leg frame (x, z); the axis runs along y
FLAP_OUTLINE = [(330.0, 121.5), (480.2, 121.5), (480.2, 41.0), (420.0, 41.0)]       # (Y, Z) closed, in the trailer

JOINTS = {
    "flap": Joint("lower side panel hinge", "hinge", (0, 1, 0), to_comb((FLAP_HINGE[0], 0.0, FLAP_HINGE[1])), -180.0),
    "bogie": Joint("wheel slider", "slide", comb_dir((0, 1, 0)), (0, 0, 0), Y_DOWN - Y_UP),
    "strut": Joint("thigh strut hinge", "hinge", comb_dir((1, 0, 0)), to_comb(STRUT_LOW), -182.16),
    "foot": Joint("exo ankle roll", "hinge", (0, 1, 0), ANKLE_C, -LEAN),
    "toe": Joint("toe hinge", "hinge", (1, 0, 0), (0.0, -62.15, 2.6), 180.0, parent="foot"),
}

# outlines of the boot (leg frame): front (x,z), side (y,z); and the same 6 mm inside
FRONT = [(-15, 30), (86, 30), (94, 60), (88, 112), (72, 160), (62, 200), (54, 232), (6, 232), (-4, 205), (-15, 165)]
SIDE = [(-68, 30), (68, 30), (80, 62), (74, 120), (68, 172), (66, 215), (52, 232), (-40, 232), (-62, 205), (-72, 120)]
FRONT_IN = [(-24, 20), (80, 20), (88, 60), (82, 112), (66, 160), (56, 200), (48, 242), (11, 242), (-24, 200)]
SIDE_IN = [(-62, 20), (62, 20), (74, 62), (68, 120), (62, 172), (60, 215), (46, 242), (-35, 242), (-56, 205), (-66, 120)]
POD_F = [(50, 228), (66, 226), (84, 196), (96, 160), (99, 110), (99, 30), (74, 30), (56, 44), (54, 110)]
POD_S = [(-50, 48), (-34, 30), (80, 30), (92, 50), (88, 130), (66, 190), (40, 216), (-24, 206), (-50, 170)]
LEG_BODIES = ("shin", "thigh", "wheel_front", "wheel_rear", "axle_carrier", "knee", "foot", "ankle_flap", "ankle_block",
              "skirt", "forearm", "hand", "hip_carriage", "pelvis")
PEG_AT = ((64.0, 48.0), (64.0, 156.0), (86.0, 58.0), (84.0, 176.0))                  # clamshell pegs (x, z)


def front_grown(d):
    return [(y - d if y < 0 else y, z) for y, z in SIDE]


def rear_grown(d):
    return [(y + d if y > 0 else y, z) for y, z in SIDE]


def core_mass(side=SIDE):
    return mass(FRONT, side, chamfered_rect(-15.0, 96.0, -82.0, 90.0, 12.0))


def along_y(x, z, y0, y1, r):
    return cyl_between((x, y0, z), (x, y1, z), r)


def along_x(y, z, x0, x1, r):
    return cyl_between((x0, y, z), (x1, y, z), r)


def wheel(m, k, yc, zc):
    ax = (1, 0, 0)
    x0, x1 = WHEEL_X
    mid, w = (x0 + x1) / 2, x1 - x0
    tyre = cyl((mid, yc, zc), ax, WHEEL_R, w, 2.0) - cyl((mid, yc, zc), ax, 14.0, w + 2, 0)
    for r in (-2.6, 2.6):
        tyre = tyre - (cyl((mid + r, yc, zc), ax, WHEEL_R + 1, 1.2, 0) - cyl((mid + r, yc, zc), ax, WHEEL_R - 1.1, 1.6, 0))
    m.add("bogie", f"tyre{k}", "K", tyre)
    rim = cyl((mid - 0.4, yc, zc), ax, 14.1, w - 1.6, 0.6) - cyl((x1, yc, zc), ax, 11.0, 4.4, 0)
    for i in range(6):
        a = np.pi * i / 3
        rim = rim - cyl((mid, yc + 7.4 * np.cos(a), zc + 7.4 * np.sin(a)), ax, 2.1, w + 4, 0)
    m.add("bogie", f"rim{k}", "G", rim)
    m.add("bogie", f"hub{k}", "W", cyl((x1 - 1.4, yc, zc), ax, 4.4, 4.4, 0.8))


def shin(m, robot):
    """The boot round the leg.  Built in the leg frame, then leaned."""
    core = core_mass()
    inner = mass(FRONT_IN, SIDE_IN)
    legs = [rig.place(p, UNLEAN) for n, b, s, p in robot if b in LEG_BODIES and s in (1, 0)]
    cave = envelope(legs, axis=2, step=7.0, gap=1.0, grow=1.0, window=ybox(-18, 110, -90, 90, 40, 250))

    # ---- structure: shell, outer pod, bottom floor, inner web and the robot's footplate
    structure = solid((core - inner) + mass(POD_F, POD_S))
    floor_ = ybox(-15.0, 80.0, -66.0, 70.0, 39.0, 45.0) & core
    web = ybox(-15.0, -11.4, -60.0, 60.0, 40.0, 88.0)
    plate_comb = ybox(0.8, 150.0, -80.0, 80.0, 91.0, 99.6)                  # flat in the combined form: soles at 100
    cradle = plate_comb.moved(rig.location(UNLEAN)) & core
    rim_comb = ybox(0.8, 150.0, -66.0, 56.0, 99.4, 106.0)
    soles = [p for n, b, s, p in robot if b in ("foot", "ankle_flap") and s == 1]
    for tool in envelope(soles, axis=2, step=3.2, gap=0.3, grow=0.6, window=ybox(0, 160, -90, 90, 99.0, 108.0)):
        rim_comb = rim_comb - tool
    rim = rim_comb.moved(rig.location(UNLEAN)) & core
    structure = solid(structure + floor_ + web + cradle + rim, 8.0)

    # ---- the slider's guide with its two end-stop pockets, the wheel well and the strut's groove
    well = ybox(76.5, 93.0, 16.0, 125.0, 33.0, 179.0)
    guide = ybox(73.2, 76.6, -22.0, 130.0, 65.6, 146.4) + ybox(73.2, 76.6, -20.4, 60.4, 63.4, 148.6)
    groove = ybox(38.4, 51.6, 65.4, 96.0, 92.0, 198.6)
    ankle = along_y(ANKLE_L[0], ANKLE_L[2], -90.0, 90.0, 19.5)
    midline = ybox(-200, 0.8, -160, 160, -80, 420).moved(rig.location(UNLEAN))
    ground = ybox(-300, 300, -200, 200, -200, 1.2).moved(rig.location(UNLEAN))

    def trim(shape, voids=True):
        for c in cave:
            if shape is None:
                return None
            shape = shape - c
        for v in ([well, guide, groove, ankle, midline, ground] if voids else [ankle, midline, ground]):
            if shape is None:
                return None
            shape = shape - v
        return shape

    structure = trim(structure)
    front = ybox(-200, 200, -200, -0.15, -100, 400)
    rear = ybox(-200, 200, 0.15, 200, -100, 400)
    m.add("front", "structure_front", "G", structure & front, 20.0)
    m.add("rear", "structure_rear", "G", structure & rear, 20.0)

    # ---- armour plates on the front half: the tall lamp panel, its rails, the knee guard
    region = kit.prism_y([(5, 58), (47, 58), (41, 146), (34, 160), (18, 160), (11, 146)], -150, 0)
    plate = (core_mass(front_grown(6.0)) - core) & region
    bed = (core_mass(front_grown(4.6)) - core) & region
    for k in range(5):
        z0, z1 = 78.0 + 12.5 * k, 85.6 + 12.5 * k
        plate = plate - ybox(16.0, 36.0, -130, 130, z0, z1)
        m.add("front", f"shin_lamp{k}", "K", trim(bed & ybox(16.7, 35.3, -130, 130, z0 + 0.5, z1 - 0.5)))
    m.add("front", "shin_plate", "W", trim(plate))
    for k, outline in enumerate(([(-8, 48), (2, 48), (10, 150), (2, 164), (-10, 146)],
                                 [(50, 48), (66, 52), (56, 146), (44, 160), (42, 146)])):
        rail = (core_mass(front_grown(3.8)) - core) & kit.prism_y(outline, -150, 0)
        m.add("front", f"shin_rail{k}", "W", trim(rail))
    knee = kit.prism_y([(7, 170), (45, 170), (51, 200), (40, 226), (14, 226), (3, 200)], -150, 0) \
        & kit.prism_x([(-74, 166), (-62, 166), (-45, 222), (-43, 233), (-55, 233), (-77, 190)], -80, 120)
    knee_base = (core_mass(front_grown(2.6)) - core) & kit.prism_y([(12, 164), (40, 164), (42, 214), (10, 214)], -150, 0)
    for k in range(3):
        knee = knee - ybox(16.0, 36.0, -130, -63.0 + 2.0 * k, 178.0 + 11 * k, 184.0 + 11 * k)
    m.add("front", "knee_guard", "W", trim(knee))
    m.add("front", "knee_base", "G", trim(knee_base))
    # ---- calf plate on the rear half
    region = kit.prism_y([(4, 58), (35, 58), (35, 150), (10, 150)], 0, 150)
    calf = (core_mass(rear_grown(5.0)) - core) & region
    for k in range(6):
        calf = calf - ybox(11.0, 30.0, 68.0, 150.0, 72 + 12.0 * k, 77 + 12.0 * k)
    m.add("rear", "calf_plate", "W", trim(calf))

    # ---- the outer wall: flat, flush with the trailer's side.  Everything on it is sunk in: the flap lies on it.
    wall = kit.prism_x([(-72, 70), (-58, 42), (-34, 30), (60, 30), (99, 48), (99, 214), (86, 231.6), (-60, 231.6), (-72, 214)],
                       96.6, 99.6)
    for z in WHEEL_Z:
        wall = wall - cyl((98.0, Y_DOWN, z), (1, 0, 0), 24.6, 12.0, 0)
    wall = wall - kit.prism_x([(-26, 74), (-16, 74), (4, 168), (-6, 168)], 98.4, 101.0)
    wall = wall - kit.prism_x([(-58, 80), (-50, 80), (-50, 170), (-58, 186)], 98.4, 101.0)
    for k in range(5):
        wall = wall - kit.prism_x([(-44, 80 + 15 * k), (-30, 90 + 15 * k), (-30, 96 + 15 * k), (-44, 86 + 15 * k)], 98.4, 101.0)
    wall = wall - (cyl((99.6, -44.0, 202.0), (1, 0, 0), 13.0, 2.4, 0) - cyl((99.6, -44.0, 202.0), (1, 0, 0), 8.0, 3.0, 0))
    wall = wall - kit.prism_x([(8, 40), (58, 40), (70, 52), (20, 52)], 98.4, 101.0)
    m.add("front", "wall_front", "W", trim(wall & front, False))
    m.add("rear", "wall_rear", "W", trim(wall & rear, False) - guide - groove)
    m.add("front", "wall_lamp", "K", trim(kit.prism_x([(-24.6, 76), (-17.4, 76), (2.6, 166), (-4.6, 166)], 98.2, 99.0)
                                          & front, False))

    # ---- clamshell snap pegs (on the rear half) and their sockets (in the front half)
    for i, (x, z) in enumerate(PEG_AT):
        socket = along_y(x, z, -7.4, 0.3, 2.65) + along_y(x, z, -5.3, -4.1, 2.95)
        m.cut(socket, ["front"])
        boss = along_y(x, z, 0.2, 6.0, 4.0)
        m.add("rear", f"peg_boss{i}", "G", trim(boss))
        peg = along_y(x, z, -6.8, 1.0, 2.45) + along_y(x, z, -5.0, -4.4, 2.78) - ybox(x - 0.55, x + 0.55, -8.0, -1.5, z - 4, z + 4)
        m.add("rear", f"peg{i}", "W", peg)

    # ---- ankle cheeks (one per half) round the foot's tongue
    ax, az = ANKLE_L[0], ANKLE_L[2]
    for half, y0, y1 in (("front", -9.4, -5.5), ("rear", 5.5, 9.4)):
        cheek = ybox(ax - 12.0, ax + 12.0, y0, y1, az, 46.0) + along_y(ax, az, y0, y1, 12.0)
        cheek = cheek - along_y(ax, az, -12.0, 12.0, 2.25 if half == "rear" else 1.2)
        if half == "front":
            cheek = cheek - along_y(ax, az, y0 - 1.0, y0 + 1.8, 3.4)
        m.add(half, f"ankle_cheek_{half}", "G", cheek, 8.0)
    # arc slot in the rear cheek: the foot's lug runs in it, its two ends are the stops at 0 and 15 degrees
    lug_home = ANKLE_C + np.array((0.0, 0.0, 8.0))
    slot = None
    for t in np.linspace(0.0, 1.0, 9):
        q = rig.apply(UNLEAN @ JOINTS["foot"].mat(float(t)), np.array([lug_home]))[0]
        c = along_y(q[0], q[2], 4.6, 7.9, 2.35)
        slot = c if slot is None else slot + c
    m.cut(slot, ["rear"])

    # ---- strut ears and pin on the rear half
    ears = None
    for x0, x1 in ((38.6, 41.7), (48.3, 51.4)):
        e = ybox(x0, x1, 55.0, STRUT_LOW[1], STRUT_LOW[2] - 6.0, STRUT_LOW[2] + 6.0, 0.8) + along_x(STRUT_LOW[1], STRUT_LOW[2], x0, x1, 5.2)
        ears = e if ears is None else ears + e
    ears = ears - along_x(STRUT_LOW[1], STRUT_LOW[2], 30, 60, 1.7)
    m.add("rear", "strut_ears", "G", trim(ears, False), 8.0)
    m.add("rear", "strut_pin", "W", along_x(STRUT_LOW[1], STRUT_LOW[2], 38.6, 51.4, 1.6))
    # the wheel lock pin: pushed through the wall into the slider when the wheels are down
    m.cut(along_x(70.0, 106.0, 72.0, 101.0, 1.65), ["rear"])
    m.cut(along_x(70.0, 106.0, 97.4, 101.0, 3.15), ["rear"])
    m.add("lockpin", "wheel_lock_pin", "W", along_x(70.0, 106.0, 73.4, 98.2, 1.5) + along_x(70.0, 106.0, 97.6, 99.4, 3.0))

    lean = rig.location(LEANED)
    ankle_guards(m)
    for g in ("front", "rear", "lockpin"):
        m.groups[g] = [(n, c, p.moved(lean)) for n, c, p in m.groups[g]]


def ankle_guards(m):
    """Layered guards that hang from the bottom of the boot over the ankle, in front of and behind the foot.  Drawn in
    the combined form (flat to the floor), then taken into the leg frame like the rest of the boot."""
    into = rig.location(UNLEAN)
    midline = ybox(-200, 0.8, -160, 160, -80, 420)
    for half, y0, y1, low, tag in (("front", -75.0, -66.0, 18.6, "front"), ("rear", 68.0, 77.0, 26.0, "rear")):
        outline = [(60, 62), (96, 66), (128, 52), (154, low + 4), (149, low), (112, low), (88, low + 6), (62, 40)]
        plate = kit.prism_y(outline, y0 + 3.0, y1 - 3.0)
        face_y = (y0, y0 + 3.2) if tag == "front" else (y1 - 3.2, y1)
        outer = kit.prism_y([(72, 56), (96, 60), (122, 48), (142, low + 6), (110, low + 4), (90, low + 10), (74, 42)], *face_y)
        for k in range(3):
            outer = outer - ybox(88.0 + 13 * k, 96.0 + 13 * k, face_y[0] - 1, face_y[1] + 1, low + 11.0, 46.0 - 4.0 * k)
        shape = solid((plate + outer) - midline)
        m.add(half, f"ankle_guard_{tag}", "W", shape.moved(into))
        # a web that ties the guard into the boot's bottom edge
        web = ybox(66.0, 96.0, min(y0 + 3.0, y1 - 3.0) if tag == "front" else 56.0,
                   -56.0 if tag == "front" else max(y0 + 3.0, y1 - 3.0), 52.0, 61.0, 1.0)
        m.add(half, f"ankle_web_{tag}", "G", web.moved(into))


def strut(m):
    y0, z0 = STRUT_LOW[1], STRUT_LOW[2]
    y1, z1 = STRUT_HIGH[1], STRUT_HIGH[2]
    bar = kit.prism_x([(y0 - 4.0, z0), (y0 + 4.0, z0), (y1 + 4.0, z1), (y1 - 4.0, z1)], 42.0, 48.0)
    bar = bar + along_x(y0, z0, 42.0, 48.0, 4.6) + along_x(y1, z1, 42.0, 48.0, 4.0)
    bar = bar - along_x(y0, z0, 30.0, 60.0, 1.75)
    for k in range(4):                                                       # lightening slots
        z = z0 + 20.0 + 18.0 * k
        y = y0 + (y1 - y0) * (z + 5.0 - z0) / (z1 - z0)
        bar = bar - ybox(40.0, 50.0, y - 1.6, y + 1.6, z, z + 10.0, 1.2)
    pin = along_x(y1, z1, 39.4, 50.6, 1.95)                                  # the cross pin the pack's forks snap onto
    lean = rig.location(LEANED)
    m.add("strut", "strut_bar", "G", solid(bar).moved(lean))
    m.add("strut", "strut_crosspin", "W", pin.moved(lean))


def bogie(m):
    yc = Y_UP
    beam = ybox(77.0, 80.4, yc - 6.0, yc + 6.0, 46.0, 166.0, 0.8)
    slider = ybox(73.6, 76.3, yc - 60.0, yc + 2.0, 66.0, 146.0, 0.6) + ybox(73.6, 76.3, yc - 60.0, yc - 56.0, 63.8, 148.2)
    neck = ybox(76.0, 77.4, yc - 5.0, yc + 2.0, 70.0, 142.0)
    shape = solid(beam + slider + neck)
    shape = shape - along_x(yc - 46.0, 106.0, 60.0, 90.0, 1.65)             # lock-pin hole (lines up at the road position)
    for k in range(3):
        shape = shape - ybox(73.0, 76.6, yc - 38.0, yc - 12.0, 74.0 + 24.0 * k, 90.0 + 24.0 * k, 0.6)
    m.add("bogie", "slider", "G", shape)
    for k, z in enumerate(WHEEL_Z):
        m.add("bogie", f"axle{k}", "G", cyl((81.4, yc, z), (1, 0, 0), 4.0, 3.0, 0.3))
        wheel(m, k, yc, z)
    lean = rig.location(LEANED)
    m.groups["bogie"] = [(n, c, p.moved(lean)) for n, c, p in m.groups["bogie"]]


def flap(m):
    """Drawn closed, where it sits in the trailer; its joint carries it back onto the boot's wall.  Both faces dressed."""
    x0, x1 = -115.1, -112.1
    plate = kit.prism_x(FLAP_OUTLINE, x0, x1)
    bars = []
    for face, inner in (((x0 - 1, x0 + 1.0), (x0 + 0.3, x0 + 1.1)), ((x1 - 1.0, x1 + 1), (x1 - 1.1, x1 - 0.3))):
        plate = plate - kit.prism_x([(356.0, 112.0), (470.0, 112.0), (470.0, 117.0), (350.0, 117.0)], *face)
        plate = plate - kit.prism_x([(376.0, 98.0), (420.0, 98.0), (420.0, 105.0), (369.0, 105.0)], *face)
        plate = plate - kit.prism_x([(402.0, 66.0), (414.0, 54.0), (470.0, 54.0), (470.0, 59.0), (416.0, 59.0), (406.0, 70.0)], *face)
        for k in range(4):
            y = 430.0 + 10.0 * k
            plate = plate - kit.prism_x([(y, 66.0), (y + 5, 66.0), (y + 13, 94.0), (y + 8, 94.0)], *face)
            bars.append(kit.prism_x([(y + 1, 67.0), (y + 4.2, 67.0), (y + 11.8, 93.0), (y + 8.6, 93.0)], *inner))
    back = rig.location(np.linalg.inv(LEG_BASE @ JOINTS["flap"].mat(1.0)))
    m.add("flap", "flap_plate", "W", plate.moved(back))
    for k, b in enumerate(bars):
        m.add("flap", f"flap_bar{k}", "G", solid(b - plate, 0.5).moved(back), 0.5)
    knuckles(m, "rear", "flap", to_comb((FLAP_HINGE[0], 20.0, FLAP_HINGE[1])), to_comb((FLAP_HINGE[0], 96.0, FLAP_HINGE[1])),
             count=5, tag="flap")


def foot(m):
    """The exoskeleton's foot, flat on the floor."""
    ax, az = float(ANKLE_C[0]), float(ANKLE_C[2])
    body = mass([(68, 2.4), (146, 2.4), (146, 8), (139, 15), (114, 18), (96, 23), (72, 24), (68, 12)],
                [(-62, 2.4), (80, 2.4), (88, 9), (84, 18), (62, 24), (-40, 24), (-62, 15)],
                chamfered_rect(68.0, 146.0, -62.0, 89.0, 10.0))
    for k in range(3):
        body = body - ybox(104.0, 132.0, 20.0 + 14 * k, 28.0 + 14 * k, 15.6 - 0.6 * k, 40.0)
    tongue = ybox(ax - 9.0, ax + 9.0, -5.1, 5.1, 12.0, az, 0.8) + along_y(ax, az, -5.1, 5.1, 11.0)
    tongue = tongue - along_y(ax, az, -12.0, 12.0, 1.15)
    shape = solid(body + tongue)
    m.add("foot", "foot_shell", "W", shape, 8.0)
    m.add("foot", "ankle_lug", "W", along_y(ax, az + 8.0, 4.8, 7.6, 2.2))
    # room for the two cheeks over the whole roll
    ay, azl = ANKLE_L[0], ANKLE_L[2]
    for y0, y1 in ((-95.0, -5.35), (5.35, 100.0)):
        cheek = (ybox(ay - 12.4, ay + 12.4, y0, y1, azl, 50.0) + along_y(ay, azl, y0, y1, 12.4)).moved(rig.location(LEANED))
        for t in np.linspace(0.0, 1.0, 7):
            m.cut(cheek.moved(rig.location(np.linalg.inv(JOINTS["foot"].mat(float(t))))), ["foot"])
    m.add("anklescrew", "ankle_screw", "K", along_y(ax, az, -9.4, 9.2, 1.1) + along_y(ax, az, -9.4, -7.8, 3.2))
    for k, y in enumerate((-18.0, 2.0, 26.0, 46.0, 66.0)):
        m.add("foot", f"tread{k}", "K", ybox(80.0, 134.0, y, y + 11.0, 0.0, 2.6, 0.6))
    heel = ybox(84.0, 132.0, 84.0, 94.0, 2.4, 15.0, 2.4) - body
    heel = heel - ybox(96.0, 120.0, 91.6, 99.0, 5.0, 12.0)
    m.add("foot", "heel_block", "G", heel)
    m.add("foot", "heel_lamp", "K", ybox(97.0, 119.0, 91.5, 92.8, 5.6, 11.4, 0.4))
    rail = ybox(145.6, 149.4, -40.0, 56.0, 2.4, 9.0, 1.2)
    for k in range(4):
        rail = rail - ybox(147.6, 151.0, -30.0 + 22 * k, -18.0 + 22 * k, 3.8, 7.6)
    m.add("foot", "side_rail", "G", rail - body)

    cap = mass([(76, 2.9), (140, 2.9), (131, 12), (84, 17)],
               [(-100, 2.9), (-62.4, 2.9), (-62.4, 16), (-82, 13), (-100, 7)],
               chamfered_rect(76.0, 140.0, -100.0, -62.4, 6.0))
    for k in range(3):
        cap = cap - ybox(96.0, 120.0, -94.0 + 9.0 * k, -89.0 + 9.0 * k, 8.0 + 2.2 * k, 40.0)
    for x0, x1 in ((84.0, 100.0), (116.0, 132.0)):                          # toe pads: they carry the front when standing
        cap = cap + ybox(x0, x1, -96.0, -88.0, 0.0, 3.2, 0.5)
        pocket = ybox(x0 - 0.5, x1 + 0.5, -36.8, -27.8, 2.0, 5.8)             # their nest in the sole when folded under
        m.cut(pocket, ["foot"])
    m.add("toe", "toe_cap", "W", cap)
    for k in range(3):
        m.add("toe", f"toe_bar{k}", "K", ybox(97.0, 119.0, -93.4 + 9.0 * k, -89.6 + 9.0 * k, 5.6 + 2.2 * k, 8.2 + 2.2 * k))
    knuckles(m, "foot", "toe", (82.0, -62.15, 2.6), (134.0, -62.15, 2.6), count=5, r=2.0, bore=0.95, tag="toe")


def build(robot):
    """robot: [(name, body, side, solid)] already lifted to the combined form."""
    m = ab.Module("leg")
    shin(m, robot)
    strut(m)
    bogie(m)
    flap(m)
    foot(m)
    # the foot rolls under the ankle guards: trim the guards over its whole roll
    shells = [q for g in ("foot", "toe") for n, c, q in m.groups[g] if n in ("foot_shell", "toe_cap")]
    for t in np.linspace(0.0, 1.0, 11):
        for shell in shells:
            tool = shell.moved(rig.location(JOINTS["foot"].mat(float(t))))
            for half in ("front", "rear"):
                m.groups[half] = [(n, c, solid(q - tool, 1.0) if n.startswith("ankle_guard") else q)
                                  for n, c, q in m.groups[half]]
    ab.sweep_relief(m, ["rear"], [q for q in m.groups["strut"]], JOINTS["strut"], steps=24)
    return m
