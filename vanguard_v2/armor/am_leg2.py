"""
LEG, version 2: the robot's leg made LONGER, not a casing round it.  Traced from reference_v22 image 02 (front and
side views, 0.681 mm per reference pixel with the head top at 405 mm).

Reading from the top: the robot's thigh (left bare) - knee guard and knee discs - greave hugging the robot's shin -
cuff and footplate holding the robot's foot - NEW LOWER SHIN (the added height: narrow, with side rails and pistons)
- narrow ankle - a deep, tall foot.

Frame: combined form (floor Z 0, robot soles at Z 100).  Everything but the foot is drawn in the LEG frame (the leg
stood upright) as stations lofted along it, then leaned out 15 degrees.

groups   front, rear   clamshell halves        strut   thigh strut to the backpack (as before)
         wheels        three trailer wheels lying flat on the calf; one hinge swings them out for the trailer
         foot          on the ankle roll hinge
"""
import numpy as np
from build123d import BuildPart, Plane, loft

import am_base as ab
import am_leg as old
from am_base import Joint, chamfered_rect, cyl, cyl_between, envelope, kit, knuckles, mass, rig, solid, ybox
from am_leg import LEANED, STRUT_HIGH, STRUT_LOW, UNLEAN, along_x, along_y, comb_dir, to_comb

ANKLE_L = np.array((22.34, 0.0, 32.0))
TRENCH_FLOOR = 29.6                          # groove along the instep, combined Z
ANKLE_C = to_comb(ANKLE_L)
WHEEL_Z = (57.1, 100.0, 142.9)                # along the leg
WHEEL_R = 18.0
HINGE_XY = (60.0, 64.0)                       # the swing arms' hinge line: along the leg, on the calf's outer back corner
WHEEL_PLANE = 70.6                            # leg-frame y of the stowed (flat) wheels' mid-plane
HUB_X = 19.0                                  # stowed hubs: arm length 41 -> deployed, the tyres reach the road

# leg frame -> trailer frame: shin up, sole to the tail, calf wheels down; the right boot goes to the -X side.  Two
# tie pins cross the gap between the boots.  They lie low enough that the soles finish level with the trailer's roof.
SIDE_X = 40.0
LEG_MAP = np.array([[-1.0, 0, 0, -SIDE_X], [0, 0, -1, 716.0], [0, -1, 0, 123.0], [0, 0, 0, 1]])
LEG_BASE = LEG_MAP @ UNLEAN

JOINTS = {
    "wheels": Joint("wheel swing-arm hinge", "hinge", comb_dir((0, 0, 1)), to_comb((HINGE_XY[0], HINGE_XY[1], 100.0)), -90.0),
    "foot": Joint("exo ankle roll", "hinge", (0, 1, 0), ANKLE_C, -float(rig.LEAN_LEG)),
    "strut": old.JOINTS["strut"],
}

# stations along the leg: (z, x0, x1, y0, y1, corner chamfer)
GREAVE = [(134, -19, 59, -58, 61, 14), (158, -21, 61, -55, 63, 17), (194, -20, 61, -57, 64, 17),
          (214, -15, 60, -60, 63, 17), (232, -6, 51, -50, 52, 14)]
CUFF = [(90, -15, 57, -62, 55, 13), (112, -18, 63, -70, 59, 17), (134.2, -19, 59, -60, 60, 14)]
SHANK = [(37, 7, 38, -19, 20, 8), (54, 2, 45, -24, 26, 9), (76, -4, 50, -32, 33, 11), (90.2, -10, 54, -42, 40, 14)]


def loft_z(stations, shrink=0.0):
    wires = []
    for z, x0, x1, y0, y1, c in stations:
        pts = chamfered_rect(x0 + shrink, x1 - shrink, y0 + shrink, y1 - shrink, max(c - shrink * 0.6, 1.5))
        wires.append(kit._sketch(Plane.XY.offset(z), pts))
    with BuildPart() as bp:
        loft(wires, ruled=True)
    return bp.part


def grown(stations, d):
    return [(z, x0 - d, x1 + d, y0 - d, y1 + d, c + d * 0.4) for z, x0, x1, y0, y1, c in stations]


def skin(stations, proud, region, sunk=0.4):
    """A layer of armour that follows the body's surface, standing `proud` mm off it, cut to the shape of `region`."""
    return (loft_z(grown(stations, proud)) - loft_z(stations, sunk)) & region


def face_front(outline):
    return kit.prism_y(outline, -140, 0)


def face_back(outline):
    return kit.prism_y(outline, 0, 140)


def face_side(outline, outer=True):
    return kit.prism_x(outline, 22, 140) if outer else kit.prism_x(outline, -90, 22)


def body(m, robot):
    near = [rig.place(p, UNLEAN) for n, b, s, p in robot if b in old.LEG_BODIES and s in (1, 0)]
    cave = envelope(near, axis=2, step=6.0, gap=0.8, grow=0.9, window=ybox(-24, 80, -90, 90, 56, 240))
    ankle_room = along_y(ANKLE_L[0], ANKLE_L[2], -60.0, 60.0, 12.0)
    midline = ybox(-200, 0.8, -160, 160, -80, 420).moved(rig.location(UNLEAN))
    front = ybox(-200, 200, -200, -0.15, -100, 400)
    rear = ybox(-200, 200, 0.15, 200, -100, 400)

    def trim(shape):
        for c in cave:
            if shape is None:
                return None
            shape = shape - c
        return None if shape is None else shape - ankle_room - midline

    def split(name, colour, shape, min_vol=3.0):
        shape = trim(shape)
        if shape is None:
            return
        for half, tool in (("front", front), ("rear", rear)):
            q = solid(shape & tool, min_vol)
            if q is not None:
                m.add(half, f"{name}_{half}", colour, q, min_vol)

    # ---- the three shells
    greave = loft_z(GREAVE) - loft_z(GREAVE, 4.2)
    greave = greave - face_back([(2, 146), (36, 146), (36, 188), (2, 188)])          # calf window: the robot's wheel shows
    cuff = loft_z(CUFF) - loft_z(CUFF, 4.2)
    cradle = ybox(0.8, 150.0, -80.0, 80.0, 91.0, 99.6).moved(rig.location(UNLEAN)) & loft_z(CUFF)
    rim_comb = ybox(0.8, 150.0, -66.0, 56.0, 99.4, 105.0)
    soles = [p for n, b, s, p in robot if b in ("foot", "ankle_flap") and s == 1]
    for tool in envelope(soles, axis=2, step=3.2, gap=0.3, grow=0.6, window=ybox(0, 160, -90, 90, 99.0, 107.0)):
        rim_comb = rim_comb - tool
    rim = rim_comb.moved(rig.location(UNLEAN)) & loft_z(CUFF)
    shank = loft_z(SHANK) - loft_z(SHANK, 5.0)
    cap = loft_z(SHANK) & ybox(-60, 90, -90, 90, 37, 46)                              # solid bottom for the ankle cheeks
    neck = loft_z(SHANK) & ybox(-60, 90, -90, 90, 84, 90.2)                           # solid top that carries the cuff
    structure = solid(greave + cuff + cradle + rim + shank + cap + neck, 8.0)
    split("shell", "G", structure, 20.0)

    # ---- knee guard: the upper lamp block, standing proud of the greave
    knee = face_front([(7, 166), (37, 166), (45, 196), (36, 236), (12, 236), (1, 196)]) \
        & kit.prism_x([(-72, 174), (-64, 164), (-50, 164), (-40, 232), (-43, 239), (-58, 237), (-74, 208)], -80, 120)
    for k in range(4):
        knee = knee - ybox(14.0, 30.0, -140, -66.0 + 1.6 * k, 180.0 + 10 * k, 186.0 + 10 * k)
    split("knee_guard", "W", knee)
    split("knee_back", "G", (face_front([(10, 164), (34, 164), (38, 222), (8, 222)])
                             & kit.prism_x([(-63, 164), (-44, 164), (-40, 222), (-62, 222)], -80, 120)) - loft_z(GREAVE, 1.0))
    # ---- front plates on the greave either side of the knee guard, and a belt under it
    for k, outline in enumerate(([(-18, 150), (-2, 142), (5, 160), (0, 214), (-10, 208)],
                                 [(52, 148), (60, 160), (56, 214), (44, 222), (42, 158)])):
        split(f"shin_rail{k}", "W", skin(GREAVE, 3.0, face_front(outline)))
    split("knee_belt", "W", skin(GREAVE, 2.4, face_front([(2, 138), (40, 138), (36, 156), (8, 156)])))

    # ---- the lower lamp panel on the cuff
    panel = face_front([(6, 84), (46, 84), (41, 136), (13, 136)]) \
        & kit.prism_x([(-82, 100), (-72, 82), (-55, 82), (-50, 136), (-62, 138), (-76, 132), (-82, 118)], -80, 120)
    for k in range(4):
        panel = panel - ybox(18.0, 35.0, -140, -74.0, 93.0 + 10.5 * k, 99.4 + 10.5 * k)
    split("lamp_panel", "W", panel)

    # ---- layered plates on the outer side, and on the calf
    split("side_upper", "W", skin(GREAVE, 3.2, face_side([(-34, 150), (10, 146), (30, 160), (30, 196), (8, 214), (-30, 206)])))
    split("side_cuff", "G", skin(CUFF, 3.0, face_side([(-44, 98), (14, 94), (32, 112), (24, 132), (-40, 132)])))
    for k, outline in enumerate(([(-17, 150), (-3, 150), (-1, 210), (-12, 204)], [(51, 150), (59, 150), (56, 204), (51, 212)])):
        split(f"calf_rail{k}", "W", skin(GREAVE, 3.0, face_back(outline)))
    for k in range(3):
        split(f"cuff_rib{k}", "W", skin(CUFF, 2.2, face_back([(6, 98 + 12 * k), (34, 98 + 12 * k),
                                                              (34, 104 + 12 * k), (6, 104 + 12 * k)])))

    # ---- knee discs, both sides
    for tag, x0, x1, s in (("out", 59.0, 66.0, 1), ("in", -23.5, -18.5, -1)):
        disc = along_x(0.0, 204.0, x0, x1, 15.0)
        face = x1 if s > 0 else x0
        disc = disc - (along_x(0.0, 204.0, face - 1.4, face + 1.4, 11.0) - along_x(0.0, 204.0, face - 3, face + 3, 6.0))
        split(f"knee_disc_{tag}", "G", disc)

    # ---- the side rails that run down past the new shank to the ankle, with a gap behind them
    for tag, x0, x1 in (("out", 57.6, 62.6), ("in", -19.6, -15.4)):
        rail = kit.prism_x([(-24, 150), (-20, 76), (-9, 52), (9, 52), (16, 76), (22, 150), (12, 160), (-14, 160)], x0, x1)
        rail = rail - kit.prism_x([(-7, 92), (5, 92), (8, 126), (-9, 126)], x0 - 1, x1 + 1)
        split(f"rail_{tag}", "W", rail)
        brace = ybox(min(x0, 40.0 if tag == "out" else 0.0), max(x1, 52.0 if tag == "out" else -2.0) if tag == "out" else 2.0,
                     -8.0, 8.0, 72.0, 82.0, 1.0) if tag == "out" else ybox(x0 + 0.5, 2.0, -8.0, 8.0, 72.0, 82.0, 1.0)
        split(f"rail_brace_{tag}", "G", brace)
    blade = kit.prism_x([(-27, 96), (-22, 62), (-9, 50), (-6, 74), (-14, 108)], 61.8, 66.4)
    split("rail_blade", "G", blade)

    # ---- pistons beside the new shank, front side
    for tag, x in (("out", 46.0), ("in", -2.0)):
        a, b = (x, -30.0, 48.0), (x + (4.0 if x > 20 else -4.0), -44.0, 94.0)
        split(f"piston_{tag}", "W", cyl_between(a, b, 3.0) + cyl_between(a, tuple(np.add(a, np.subtract(b, a) * 0.45)), 4.4))
        split(f"piston_foot_{tag}", "G", ybox(x - 4.0, x + 4.0, -31.0, -18.0, 46.0, 54.0, 1.0))

    # ---- ankle cheeks on the shank, one per half, round the foot's tongue
    ax, az = ANKLE_L[0], ANKLE_L[2]
    for half, y0, y1 in (("front", -9.6, -5.5), ("rear", 5.5, 9.6)):
        cheek = ybox(ax - 10.0, ax + 10.0, y0, y1, az, 46.0) + along_y(ax, az, y0, y1, 10.0)
        cheek = cheek - along_y(ax, az, -12.0, 12.0, 2.25 if half == "rear" else 1.2)
        if half == "front":
            cheek = cheek - along_y(ax, az, y0 - 1.0, y0 + 1.8, 3.4)
        m.add(half, f"ankle_cheek_{half}", "G", cheek, 8.0)
    slot = None
    lug_home = ANKLE_C + np.array((0.0, 0.0, 6.0))
    for t in np.linspace(0.0, 1.0, 9):
        q = rig.apply(UNLEAN @ JOINTS["foot"].mat(float(t)), np.array([lug_home]))[0]
        c = along_y(q[0], q[2], 4.6, 7.9, 2.35)
        slot = c if slot is None else slot + c
    m.cut(slot, ["rear"])

    # ---- clamshell pegs in solid corner bosses
    for i, (x, y_, z) in enumerate(((55.0, 0, 142.0), (55.0, 0, 214.0), (-16.4, 0, 142.0), (55.0, 0, 108.0))):
        for half, a, b in (("front", -8.4, -0.15), ("rear", 0.15, 6.4)):
            boss = trim(ybox(x - 3.6, x + 3.6, a, b, z - 4.0, z + 4.0, 0.8) & loft_z(GREAVE if z > 134 else CUFF, 1.0))
            if boss is not None:
                m.add(half, f"peg_boss{i}_{half}", "G", boss, 8.0)
        # peg 0 sits on the FRONT half pointing back: on the rear half it would catch the robot's calf wheel
        way = 1.0 if i == 0 else -1.0
        has, hole = ("front", "rear") if i == 0 else ("rear", "front")
        run = lambda a_, b_, r: along_y(x, z, min(way * a_, way * b_), max(way * a_, way * b_), r)  # noqa: E731
        m.cut(run(-0.3, 7.0, 2.2) + run(4.0, 5.2, 2.5), [hole])
        peg = run(-1.2, 6.5, 2.0) + run(4.3, 4.9, 2.33)             - ybox(x - 0.45, x + 0.45, min(way * 1.5, way * 8.0), max(way * 1.5, way * 8.0), z - 4, z + 4)
        m.add(has, f"peg{i}", "W", peg)

    # ---- strut ears and pin, as before
    ears = None
    for x0, x1 in ((38.6, 41.7), (48.3, 51.4)):
        e = ybox(x0, x1, 54.0, STRUT_LOW[1], STRUT_LOW[2] - 6.0, STRUT_LOW[2] + 6.0, 0.8) \
            + along_x(STRUT_LOW[1], STRUT_LOW[2], x0, x1, 5.2)
        ears = e if ears is None else ears + e
    m.add("rear", "strut_ears", "G", trim(ears - along_x(STRUT_LOW[1], STRUT_LOW[2], 30, 60, 1.7)), 8.0)
    m.add("rear", "strut_pin", "W", along_x(STRUT_LOW[1], STRUT_LOW[2], 38.6, 51.4, 1.6))

    # ---- raised calf detail makes way for the stowed arms and tyres
    room = wheel_room()
    for half in ("front", "rear"):
        keep = []
        for n_, c_, q_ in m.groups.get(half, []):
            if n_.startswith(("calf_rail", "cuff_rib", "shell", "strut_ears")):
                q_ = solid(q_ - room, 3.0)
            if q_ is not None:
                keep.append((n_, c_, q_))
        m.groups[half] = keep
    wheels(m, trim)


def wheel_room(grow=0.5):
    """What the stowed tyres and arms occupy: raised detail on the calf is cut back to clear it."""
    room = None
    for z in WHEEL_Z:
        c = cyl((HUB_X, WHEEL_PLANE, z), (0, 1, 0), WHEEL_R + grow, 10.0 + 2 * grow, 0) \
            + ybox(HUB_X - 4.5, HINGE_XY[0] - 2.2, 61.5, 65.7, z - 4.5, z + 4.5)
        room = c if room is None else room + c
    return room


def wheels(m, trim):
    """Three trailer wheels on swing arms.  One hinge along the leg: stowed they lie flat behind the calf, swung 90
    degrees they stand upright 56 mm further back - in the trailer that is straight down onto the road."""
    hx, hy = HINGE_XY
    z0, z1 = 46.4, 153.6
    lane = (z1 - z0) / 5.0
    # ---- fixed brackets from the leg to the two fixed knuckles (lanes 1 and 3)
    for k, i in enumerate((1, 3)):
        za, zb = z0 + lane * i + 1.0, z0 + lane * (i + 1) - 1.0
        root = 24.0 if i == 1 else 50.0
        web = ybox(hx - 8.0, hx + 0.6, root - 4.0, hy - 2.4, za, zb, 0.8) + ybox(hx - 1.8, hx + 0.6, hy - 3.2, hy - 1.0, za, zb, 0.3)
        m.add("rear", f"wheel_bracket{k}", "G", trim(web), 8.0)
    for k, z in enumerate(WHEEL_Z):
        c = (HUB_X, WHEEL_PLANE, z)
        tyre = cyl(c, (0, 1, 0), WHEEL_R, 10.0, 1.8) - cyl(c, (0, 1, 0), 11.4, 12.0, 0)
        tyre = tyre - (cyl(c, (0, 1, 0), WHEEL_R + 1, 1.4, 0) - cyl(c, (0, 1, 0), WHEEL_R - 1.0, 1.8, 0))
        m.add("wheels", f"tyre{k}", "K", tyre)
        rim = cyl(c, (0, 1, 0), 11.6, 8.8, 0.6) - cyl((c[0], c[1] + 5.0, z), (0, 1, 0), 8.6, 4.4, 0)
        for j in range(6):
            a_ = np.pi * j / 3
            rim = rim - cyl((c[0] + 6.1 * np.cos(a_), c[1], z + 6.1 * np.sin(a_)), (0, 1, 0), 1.6, 14.0, 0)
        rim = rim - cyl(c, (0, 1, 0), 3.2, 16.0, 0)                         # bore: the wheel spins on its axle
        m.add("wheels", f"rim{k}", "G", rim)
        axle = cyl_between((c[0], 64.6, z), (c[0], c[1] + 5.0, z), 2.95) \
            + cyl_between((c[0], c[1] + 4.6, z), (c[0], c[1] + 6.2, z), 4.4)
        m.add("wheels", f"hub{k}", "W", solid(axle))
        arm = ybox(HUB_X, hx - 2.2, 61.9, 65.3, z - 4.0, z + 4.0, 0.4) + cyl_between((c[0], 61.9, z), (c[0], 65.3, z), 4.4)
        arm = arm - ybox(HUB_X + 14.0, hx - 22.0, 60.0, 62.7, z - 1.4, z + 1.4)      # a shallow groove, for looks
        m.add("wheels", f"swing_arm{k}", "G", arm)
    # the bar that ties the three arms into one part: it only ever swings away from the fixed brackets
    bar = ybox(hx - 6.0, hx - 2.2, 61.9, 65.3, WHEEL_Z[0] - 4.0, WHEEL_Z[-1] + 4.0, 0.4)
    m.add("wheels", "wheel_bar", "G", bar)
    # catch: a thin spring hook beside the middle arm.  Stowing, the arm pushes the lip aside; the lip then lies 0.7 mm
    # over the arm and holds it.  (Deployed, no catch is needed: the weight holds the arm on its stop.)
    zc = WHEEL_Z[1]
    hook = ybox(51.4, 53.8, 52.0, 66.6, zc + 4.35, zc + 5.95, 0.2) + ybox(51.4, 53.8, 65.45, 66.6, zc + 3.3, zc + 5.0, 0.2)
    root = ybox(40.0, 53.8, 44.0, 58.4, zc + 4.35, zc + 8.2, 0.4)
    m.add("rear", "wheel_hook", "W", trim(solid(hook + root, 3.0)), 3.0)
    # stop: a post outside the middle arm.  On the road the load presses that arm against it (the tyre contact sits
    # 6.6 mm past the hinge line, so weight pushes the wheels further down, never back up)
    post = ybox(hx + 1.45, hx + 4.4, hy + 4.0, hy + 10.0, z0 + lane + 1.0, z0 + 4 * lane - 1.0, 0.5)
    for i in (1, 3):
        za, zb = z0 + lane * i + 1.0, z0 + lane * (i + 1) - 1.0
        post = post + ybox(hx - 0.2, hx + 4.4, hy - 3.2, hy - 1.1, za, zb, 0.3) + ybox(hx + 1.45, hx + 4.4, hy - 3.2, hy + 10.0, za, zb, 0.3)
    m.add("rear", "wheel_stop", "G", post)
    knuckles(m, "wheels", "rear", (hx, hy, z0), (hx, hy, z1), count=5, r=2.4, tag="wheelhinge")
    for k, i in enumerate((0, 2, 4)):                                       # tie the moving knuckles to the bar
        za, zb = z0 + lane * i + 3.4, z0 + lane * (i + 1) - 3.4
        web = ybox(hx - 4.0, hx - 1.2, 62.0, 64.8, za, zb, 0.3) - cyl_between((hx, hy, z0 - 2), (hx, hy, z1 + 2), 1.0)
        m.add("wheels", f"wheel_web{k}", "G", web)


def foot(m):
    """Deep and tall, like the reference: a long toe wedge, an instep that meets the ankle, a stepped heel."""
    ax, az = float(ANKLE_C[0]), float(ANKLE_C[2])
    toe = mass([(55, 0), (147, 0), (150, 9), (133, 36), (80, 36), (55, 15)],
               [(-99, 0), (-33.4, 0), (-33.4, 33), (-52, 35), (-93, 17), (-99, 8)],
               chamfered_rect(53.0, 150.0, -99.0, -33.4, 17.0))
    toe = toe - ybox(88.0, 116.0, -101.0, -86.0, 4.0, 13.0)
    for k in range(3):
        toe = toe - ybox(90.0, 114.0, -80.0 + 11 * k, -75.0 + 11 * k, 20.0 + 5.0 * k, 60.0)
    for s_, x0 in ((-1, 62.0), (1, 130.0)):                                    # lamp slots at the two toe corners
        toe = toe - ybox(x0, x0 + 10.0, -101.0, -88.0, 4.0, 15.0)
    m.add("foot", "toe_block", "W", toe, 8.0)
    for x0 in (62.6, 130.6):
        m.add("foot", f"toe_lamp{int(x0)}", "K", ybox(x0, x0 + 8.8, -95.0, -87.6, 4.4, 14.4, 0.6))
    m.add("foot", "toe_grill", "K", ybox(88.4, 115.6, -94.0, -85.8, 4.2, 12.8, 0.4))
    for k in range(2):
        m.add("foot", f"toe_bar{k}", "G", ybox(89.0, 115.0, -96.4, -93.6, 5.4 + 4.0 * k, 8.0 + 4.0 * k, 0.4))

    mid = mass([(60, 0), (141, 0), (139, 22), (124, 38), (82, 38), (63, 22)],
               [(-33.8, 0), (34, 0), (34, 37), (-33.8, 34)],
               chamfered_rect(58.0, 143.0, -34.0, 34.0, 5.0))
    m.add("foot", "mid_block", "G", mid, 8.0)
    heel = mass([(62, 0), (140, 0), (136, 24), (120, 40), (84, 40), (64, 24)],
                [(33.6, 0), (76, 0), (76, 12), (58, 36), (33.6, 40)],
                chamfered_rect(61.0, 141.0, 33.6, 76.0, 12.0))
    heel = heel - ybox(92.0, 112.0, 66.0, 90.0, 6.0, 20.0)
    m.add("foot", "heel_block", "W", heel, 8.0)
    m.add("foot", "heel_lamp", "K", ybox(92.4, 111.6, 66.0, 69.0, 6.4, 19.6, 0.6))
    for s_, x0, x1 in ((1, 138.4, 147.4), (-1, 55.6, 64.6)):                   # side skirts of the instep
        side = kit.prism_x([(-40, 2), (30, 2), (22, 20), (-6, 30), (-36, 24)], x0, x1)
        m.add("foot", f"foot_side{'R' if s_ > 0 else 'L'}", "W", side - mid - toe - heel if s_ > 0 else side - mid - toe - heel)

    # the groove the ankle cheeks slide along as each half of the leg closes round the tongue
    for y0, y1 in ((-120.0, -5.35), (5.35, 120.0)):
        m.cut(ybox(ax - 11.8, ax + 11.8, y0, y1, TRENCH_FLOOR, 90.0), ["foot"])
    m.cut(ybox(ax - 11.8, ax + 11.8, -5.4, 5.4, TRENCH_FLOOR, 90.0), ["foot"])
    # ankle: tongue and disc rising from the floor of the groove, narrow like the reference
    tongue = ybox(ax - 7.4, ax + 7.4, -5.1, 5.1, TRENCH_FLOOR - 4.0, az, 0.8) + along_y(ax, az, -5.1, 5.1, 8.6)
    tongue = tongue - along_y(ax, az, -12.0, 12.0, 1.15)
    m.add("foot", "ankle_tongue", "G", solid(tongue), 8.0)
    m.add("foot", "ankle_lug", "W", along_y(ax, az + 6.0, 4.8, 7.6, 2.2))
    m.add("anklescrew", "ankle_screw", "K", along_y(ax, az, -9.6, 9.4, 1.1) + along_y(ax, az, -9.6, -8.0, 3.2))


def build(robot):
    """robot: [(name, body, side, solid)] already lifted to the combined form."""
    m = ab.Module("leg")
    body(m, robot)
    foot(m)
    old.strut(m)
    lean = rig.location(LEANED)
    for g in ("front", "rear", "wheels"):
        m.groups[g] = [(n, c, p.moved(lean)) for n, c, p in m.groups[g]]
    anklescrew = m.groups.pop("anklescrew")
    m.groups["anklescrew"] = anklescrew
    # the foot rolls under the shank and its rails: clear them over the whole roll
    for t in np.linspace(0.0, 1.0, 9):
        loc = rig.location(JOINTS["foot"].mat(float(t)))
        for n, c, p in m.groups["foot"]:
            if n in ("ankle_tongue", "ankle_lug"):
                continue
            tool = p.moved(loc)
            for half in ("front", "rear"):
                m.groups[half] = [(n2, c2, q2) for n2, c2, q2 in
                                  ((n2, c2, solid(q2 - tool, 1.0) if n2.startswith(("rail", "piston", "shell", "ankle_cheek")) else q2)
                                   for n2, c2, q2 in m.groups[half]) if q2 is not None]
    return m
