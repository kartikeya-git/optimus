"""
SHOULDER / WING ARMOUR, ARM ARMOUR, TORSO ARMOUR, BACKPACK and TWIN CANNONS (right side or middle).

Drawn in the ROBOT frame (soles at Z 0) in the place they take in the armoured form; am_forms lifts them by the 100 mm
the robot stands higher inside the exoskeleton.  Every moving group has exactly one joint in JOINTS.
"""
import numpy as np

import am_base as ab
from am_base import (Joint, chamfered_rect, cyl, cyl_between, envelope, hollow, kit, knuckles, mass, relieve_moving, rig, solid,
                     sweep_relief, ybox)


def layer(poly_xz, y0, y1):
    return kit.prism_y(poly_xz, y0, y1)


# ------------------------------------------------------------------------------------------------ shoulder and wing
TIP_SLIDE = 30.0
STRAP_PEGS = ((30.0, 292.5), (40.0, 292.5))          # (x, z): strap -> backpack
STRAP_SCREWS = ((104.0, 292.5), (115.0, 292.5))      # (x, z): strap -> shoulder, two #4 x 13 screws
CAP_PIVOT = (57.0, 0.0, 322.0)
SKIRT_Y = -21.9                                      # the skirt's hinge line lies along the blade's slanted lower edge
SKIRT_A, SKIRT_B = np.array((150.0, SKIRT_Y, 224.0)), np.array((196.0, SKIRT_Y, 285.0))

WING_JOINTS = {
    "cap": Joint("shoulder cap hinge (270 deg)", "hinge", (0, 1, 0), CAP_PIVOT, -270.0),
    "tip": Joint("wing tip slide", "slide", (-1, 0, 0), (0, 0, 0), TIP_SLIDE),
    "skirt": Joint("wing skirt hinge", "hinge", SKIRT_B - SKIRT_A, SKIRT_A, -180.0),
}


def wing(robot):
    m = ab.Module("wing")
    pod = mass([(58, 295), (99.5, 295), (99.5, 252), (106, 238), (116, 236), (122, 246), (122, 306), (110, 318), (70, 318), (58, 308)],
               [(-30, 246), (-18, 234), (30, 234), (36, 246), (36, 308), (26, 318), (-20, 318), (-30, 308)],
               chamfered_rect(58.0, 122.0, -30.0, 36.0, 8.0))
    near = [p for n, b, s, p in robot if b in ("shoulder", "shoulder_wheel", "upper_arm", "clavicle", "chest", "stack", "forearm")
            and s in (1, 0)]
    cave = envelope(near, axis=2, step=6.0, gap=1.0, grow=1.1, window=ybox(48, 150, -60, 70, 214, 330))
    pod = pod - ybox(120.4, 126.0, -16.0, 22.0, 270.0, 292.0)
    pod = hollow(pod, cave)
    m.shell("main", "pod", "W", pod, rivets=False)
    m.add("main", "pod_side_lamp", "K", ybox(120.3, 121.4, -15.4, 21.4, 270.6, 291.4))

    # ---- the wing's front plates.  In the trailer they ARE its upper front side wall, flush at one plane.
    guard = layer([(58, 224.6), (101.4, 224.6), (101.4, 297.6), (58, 297.6)], -33.0, -29.4)
    guard = guard - layer([(68, 236), (92, 236), (92, 276), (68, 276)], -34.0, -31.6)
    guard = guard - layer([(64, 284), (95, 284), (95, 288), (64, 288)], -34.0, -31.6)
    guard = hollow(guard, cave)
    m.add("main", "shoulder_guard", "W", guard)
    m.add("main", "shoulder_guard_panel", "G", hollow(layer([(69, 237), (91, 237), (91, 275), (69, 275)], -32.2, -31.4), cave))
    for k in range(3):
        m.add("main", f"shoulder_louvre{k}", "K", hollow(layer([(72, 243 + 11 * k), (88, 243 + 11 * k), (88, 248 + 11 * k),
                                                                (72, 248 + 11 * k)], -33.0, -32.0), cave))
    face = layer([(101, 242), (108, 236), (121.8, 236), (121.8, 304), (112, 312), (101, 312)], -33.0, -29.4)
    face = face - ybox(106.0, 116.0, -34.0, -31.4, 252.0, 292.0)
    m.add("main", "pod_face", "G", face - pod)
    m.add("main", "pod_face_lamp", "K", ybox(106.6, 115.4, -32.2, -30.6, 252.6, 291.4, 0.6))
    brow = layer([(62, 297), (101.4, 297), (101.4, 316), (72, 318), (62, 310)], -33.0, -29.4)
    brow = brow - layer([(70, 302), (94, 302), (94, 309), (74, 309)], -34.0, -31.2)
    m.add("main", "pod_brow", "W", brow - pod)
    m.add("main", "pod_brow_lamp", "K", layer([(70.7, 302.6), (93.4, 302.6), (93.4, 308.4), (74.4, 308.4)], -31.9, -30.2))

    # ---- the blade, its flat top, and the pocket the tip slides in
    blade_xz = [(121.6, 307), (180, 302), (196, 285), (150, 224), (121.6, 224)]
    tip_xz = [(180.6, 302), (214, 285), (190, 277), (196, 285)]
    tang_xz = [(168, 285), (196, 285), (196, 296), (168, 296)]
    pocket = None
    for back_ in np.linspace(0.0, TIP_SLIDE, 41):
        for poly, y0, y1 in ((tip_xz, -28.4, -16.6), (tang_xz, -26.4, -18.6)):
            t = layer([(x - back_, z) for x, z in poly], y0, y1)
            pocket = t if pocket is None else pocket + t
    for x in (172.0, 142.0):                                            # detent dimples: tip out, tip in
        pocket = pocket + cyl((x, -26.3, 290.0), (0, 0, 1), 1.0, 5.0, 0)
    blade = layer(blade_xz, -29.6, -14.0)
    blade = blade - layer([(128, 258), (160, 260), (170, 270), (128, 270)], -30.0, -28.6)
    m.add("main", "blade", "W", blade - pod - pocket)
    for name, poly, t in (("top_stripe", [(121.8, 299), (178, 295), (186, 287), (193, 288), (180, 301.6), (121.8, 306.6)], 3.4),
                          ("mid_stripe", [(121.8, 274), (176, 276), (182, 283), (170, 283), (121.8, 281)], 2.6),
                          ("root_panel", [(122.2, 230), (131, 232), (131, 268), (122.2, 268)], 2.6)):
        m.add("main", name, "G", layer(poly, -29.6 - t, -29.4) - pocket)
    roof = ybox(121.6, 172.0, -14.2, 36.0, 312.0, 318.2, 1.2) + layer([(121.6, 302), (150, 302), (150, 314), (121.6, 314)], -18.0, -13.0)
    for k in range(4):
        roof = roof - ybox(130.0 + 10 * k, 135.0 + 10 * k, -4.0, 28.0, 316.4, 322.0)
    m.add("main", "roof_plate", "G", roof - pod - pocket)

    for x, z in STRAP_SCREWS:                                            # pilot holes for the backpack strap's screws
        m.cut(cyl_between((x, 24.0, z), (x, 36.6, z), 1.15), ["main"])

    tip = layer(tip_xz, -28.0, -17.0) + layer(tang_xz, -26.0, -19.0) + cyl((172.0, -25.9, 290.0), (0, 0, 1), 0.7, 4.0, 0)
    tip = tip - ybox(183.0, 184.2, -29.0, -16.0, 286.0, 300.0)
    m.add("tip", "tip", "G", tip)

    # ---- the cap: the trailer's nose beside the torso; swung over the top it is the shoulder's top armour
    j = WING_JOINTS["cap"]
    cap = ybox(53.4, 56.4, -33.0, 36.0, 224.0, 318.0)
    for k in range(5):
        cap = cap - ybox(52.0, 54.6, -24.0, 24.0, 234.0 + 10 * k, 239.0 + 10 * k)
    cap = cap - ybox(52.0, 54.6, -24.0, 28.0, 290.0, 304.0) - ybox(55.3, 58.0, -22.0, 22.0, 236.0, 300.0)
    bars = [ybox(54.0, 55.0, -23.4, 23.4, 234.5 + 10 * k, 238.5 + 10 * k) for k in range(5)]
    for y0, y1 in ((-12.0, -2.0), (8.0, 18.0)):                         # leaves up to the cap's own knuckles
        cap = cap + ybox(54.0, 56.4, y0 + 0.3, y1 - 0.3, 316.0, 321.6)
    home = rig.location(np.linalg.inv(j.mat(1.0)))
    m.add("cap", "cap_plate", "W", cap.moved(home))
    for k, b in enumerate(bars):
        m.add("cap", f"cap_bar{k}", "K", b.moved(home))
    knuckles(m, "main", "cap", (57.0, -22.0, 322.0), (57.0, 28.0, 322.0), count=5, r=2.4, tag="cap")
    leaves = [ybox(57.6, 60.6, y0 + 0.2, y1 - 0.2, 306.0, 321.0) + ybox(57.6, 68.0, y0 + 0.2, y1 - 0.2, 306.0, 317.8) for y0, y1 in ((-22.0, -12.0), (-2.0, 8.0), (18.0, 28.0))]
    for k, leaf_ in enumerate(leaves):
        m.add("main", f"cap_leaf{k}", "G", leaf_)
    relieve_moving(m, "cap", leaves, j, steps=18)

    # ---- the skirt: fills the trailer side under the blade; folds behind the blade so the wing tapers
    j = WING_JOINTS["skirt"]
    tri = [(150.6, 224.0), (196.0, 224.0), (196.0, 283.8)]
    skirt = layer(tri, -33.0, -30.0)
    for face in ((-34.0, -32.0), (-31.0, -29.0)):
        skirt = skirt - layer([(176, 232), (190, 232), (190, 240), (182, 240)], *face)
        skirt = skirt - layer([(186, 248), (193, 248), (193, 266), (190, 262)], *face)
    home = rig.location(np.linalg.inv(j.mat(1.0)))
    m.add("skirt", "skirt_plate", "W", skirt.moved(home))
    unit = (SKIRT_B - SKIRT_A) / np.linalg.norm(SKIRT_B - SKIRT_A)
    knuckles(m, "main", "skirt", SKIRT_A + unit * 8.0, SKIRT_A + unit * 60.0, count=5, r=2.4, tag="skirt")
    leaf = None
    inward = np.array((-unit[2], 0.0, unit[0]))                        # across the edge, towards the blade
    for a in (8.0 + 10.4 * 1, 8.0 + 10.4 * 3):                          # leaves that tie the skirt to its knuckles
        p = SKIRT_A + unit * (a + 2.0)
        q = SKIRT_A + unit * (a + 8.4)
        poly = [(v[0], v[2]) for v in (p, q, q - inward * 3.6, p - inward * 3.6)]
        piece = layer(poly, -23.6, -30.4)
        leaf = piece if leaf is None else leaf + piece
    m.add("skirt", "skirt_leaves", "G", leaf.moved(home))
    sweep_relief(m, ["main"], [q for q in m.groups["skirt"] if q[0] == "skirt_leaves"], j, steps=24)   # two small slots only
    # the skirt folds after the tip is out: notch the skirt where the extended tip would catch it
    relieve_moving(m, "skirt", [q for n, c, q in m.groups["tip"]], j, steps=40)
    m.groups["skirt"] = [(n, c, ab.largest(q) if n == "skirt_plate" else q) for n, c, q in m.groups["skirt"]]
    # the sweep leaves paper-thin slivers behind: keep only the blade itself
    m.groups["main"] = [(n, c, ab.largest(q) if n == "blade" else q) for n, c, q in m.groups["main"]]
    return m


def wing_strap():
    """Loose part, armoured form only: a flat strap behind the shoulder that hangs the wing on the backpack."""
    bar = ybox(26.0, 119.0, 36.15, 39.85, 287.6, 298.0, 0.8)
    for k in range(4):
        bar = bar - ybox(52.0 + 11 * k, 59.0 + 11 * k, 30.0, 50.0, 290.4, 295.2, 0.4)
    for x, z in STRAP_SCREWS:
        bar = bar - cyl_between((x, 30.0, z), (x, 50.0, z), 1.65) - cyl_between((x, 38.2, z), (x, 50.0, z), 3.25)
    for x, z in STRAP_PEGS:
        peg = cyl_between((x, 39.5, z), (x, 46.3, z), 2.0) + cyl_between((x, 43.8, z), (x, 44.5, z), 2.3)
        bar = bar + (peg - ybox(x - 0.45, x + 0.45, 41.0, 48.0, z - 3, z + 3))
    out = [("wing_strap", "G", solid(bar))]
    for k, (x, z) in enumerate(STRAP_SCREWS):
        screw = cyl_between((x, 25.4, z), (x, 38.3, z), 1.1) + cyl_between((x, 38.25, z), (x, 39.8, z), 3.1)
        out.append((f"strap_screw{k}", "K", solid(screw)))
    return out


# ------------------------------------------------------------------------------------------------ forearm
SH = (float(rig.SHOULDER_X), 0.0, float(rig.SPREAD_Z))
UNSPREAD = rig.R((0, 1, 0), float(rig.LEAN_ARM), SH)
SPREAD = np.linalg.inv(UNSPREAD)
LID_HINGE = (104.8, 43.5)                            # arm frame (x, y); the axis runs along the forearm
ARM_JOINTS = {"lid": Joint("forearm shield / roof hinge", "hinge", SPREAD[:3, :3] @ np.array((0.0, 0.0, 1.0)),
                           rig.apply(SPREAD, np.array([[LID_HINGE[0], LID_HINGE[1], 182.0]]))[0], 270.0)}


def face_at(parts, x, z, side, reach=1.5):
    """Front (side -1) or back (+1) surface of the arm at (x, z), in the arm frame."""
    knife = ybox(x - reach, x + reach, -80, 80, z - reach, z + reach)
    best = None
    for p in parts:
        q = p & knife
        if q is None or not q.solids():
            continue
        for s in q.solids():
            b = s.bounding_box()
            v = b.max.Y if side > 0 else b.min.Y
            best = v if best is None else (max(best, v) if side > 0 else min(best, v))
    return best


def arm(robot):
    """Drawn with the arm hanging straight, then spread to the robot's stance."""
    m = ab.Module("arm")
    shell = mass([(64, 152), (88, 147), (101, 159), (101, 210), (93, 222), (64, 216)],
                 [(-35, 163), (-23, 147), (23, 147), (35, 163), (35, 208), (23, 222), (-23, 222), (-35, 208)],
                 chamfered_rect(64.0, 101.0, -35.0, 35.0, 8.0))
    near = [rig.place(p, UNSPREAD) for n, b, s, p in robot
            if b in ("forearm", "hand", "upper_arm", "shoulder", "shoulder_wheel", "arm_block", "skirt", "thigh") and s in (1, 0)]
    cave = envelope(near, axis=2, step=6.0, gap=1.0, grow=1.0, window=ybox(30, 130, -60, 60, 138, 232))
    shell = hollow(shell, cave)
    m.shell("main", "shell", "G", shell, rivets=False)
    # the outer wall: flush side of the trailer
    wall = kit.prism_x([(-53, 166), (-40, 147), (30, 147), (39.2, 158), (39.2, 214), (30, 224), (-40, 224), (-53, 212)], 101.6, 104.4)
    wall = wall - kit.prism_x([(-45, 170), (-38, 160), (-28, 160), (-28, 212), (-38, 212), (-45, 204)], 103.0, 108.0)
    for k in range(3):
        wall = wall - ybox(103.0, 108.0, -16.0, 24.0, 168.0 + 15 * k, 176.0 + 15 * k)
    wall = hollow(wall, cave)
    m.add("main", "wall", "W", wall)
    for k in range(3):
        m.add("main", f"wall_lamp{k}", "K", ybox(102.9, 103.6, -15.4, 23.4, 168.6 + 15 * k, 175.4 + 15 * k, 0.3))
    m.add("main", "wall_tie", "G", ybox(98.0, 102.0, -20.0, 20.0, 196.0, 214.0) - shell)
    arm_only = [rig.place(p, UNSPREAD) for n, b, s, p in robot if b == "forearm" and s == 1]
    for s_, tag in ((-1, "front"), (1, "back")):
        lip = kit.prism_y([(68, 166), (92, 160), (101.8, 168), (101.8, 202), (88, 210), (68, 206)],
                          min(s_ * 34.4, s_ * 38.0), max(s_ * 34.4, s_ * 38.0))
        lip = lip - ybox(76.0, 88.0, min(s_ * 36.4, s_ * 40), max(s_ * 36.4, s_ * 40), 174.0, 196.0)
        m.add("main", f"{tag}_plate", "W", hollow(lip, cave))
        m.add("main", f"{tag}_slot", "K", ybox(76.6, 87.4, min(s_ * 35.8, s_ * 36.8), max(s_ * 35.8, s_ * 36.8), 174.6, 195.4, 0.4))
        # snap rib: bites 0.3 mm into the forearm from the front and from the back, so the casing clips on
        y_face = face_at(arm_only, 74.0, 188.0, s_)
        if y_face is not None:
            rib = ybox(72.6, 75.4, y_face - s_ * 0.4, s_ * 37.6, 183.0, 193.0, 0.2)
            m.add("main", f"{tag}_grip", "K", rib)
    # long shield: hangs outside the wall on the robot; swung over the top it is the trailer's roof here
    lid = kit.prism_x([(-55.5, 158), (-44, 146), (28, 146), (39.5, 156), (39.5, 210), (30, 218), (-44, 218), (-55.5, 208)],
                      104.8, 108.8)
    for k in range(4):
        lid = lid - ybox(107.4, 112.0, -42.0, 26.0, 156.0 + 15 * k, 163.0 + 15 * k)
    lid = lid + ybox(104.8, 108.8, 39.0, 43.5, 160.0, 206.0)
    m.add("lid", "lid", "W", lid)
    for k in range(4):
        m.add("lid", f"lid_bar{k}", "G", ybox(106.8, 107.8, -41.4, 25.4, 156.8 + 15 * k, 162.2 + 15 * k, 0.4))
    knuckles(m, "main", "lid", (LID_HINGE[0], LID_HINGE[1], 160.0), (LID_HINGE[0], LID_HINGE[1], 206.0), count=5, tag="lid")
    leaves = [ybox(101.8, 104.2, 36.0, 43.2, z0 + 0.3, z0 + 8.9) for z0 in (160.0, 178.4, 196.8)]
    for k, leaf_ in enumerate(leaves):
        m.add("main", f"lid_hinge_leaf{k}", "G", leaf_)
    relieve_moving(m, "lid", leaves, Joint("lid, arm frame", "hinge", (0, 0, 1), (LID_HINGE[0], LID_HINGE[1], 182.0), 270.0), steps=18)
    spread = rig.location(SPREAD)
    for g in ("main", "lid"):
        m.groups[g] = [(n, c, p.moved(spread)) for n, c, p in m.groups[g]]
    return m


# ------------------------------------------------------------------------------------------------ torso
TORSO_PEGS = ((24.0, 244.0), (-24.0, 244.0))          # (x, z) into holes in the robot's chest
TORSO_PEG_Y = (-55.0, -38.0)


def torso(robot):
    m = ab.Module("torso")
    near = [p for n, b, s, p in robot if b in ("chest", "pelvis", "skirt", "head", "shoulder", "clavicle", "upper_arm", "waist_rotor")]
    cave = envelope(near, axis=2, step=5.0, gap=0.9, grow=1.1, window=ybox(-52, 52, -90, -20, 182, 296))
    back = ybox(-90, 90, -42.0, 90, 150, 330)

    def trim(shape):
        shape = hollow(shape, cave)
        return None if shape is None else shape - back

    for s in (1, -1):
        t = "R" if s > 0 else "L"
        block = [(13, 253), (19, 249), (43, 251), (45.8, 258), (45.8, 283), (38, 287.8), (15, 286), (13, 280)]
        block = [(s * x, z) for x, z in block]
        breast = layer(block, -61.0, -40.0)
        for k in range(4):
            breast = breast - ybox(s * 19.0, s * 41.0, -70.0, -58.4, 257.0 + 7.4 * k, 261.2 + 7.4 * k)
        m.add("main", f"breast_{t}", "W", trim(breast))
        for k in range(4):
            m.add("main", f"breast_lamp_{t}{k}", "K", trim(ybox(s * 19.6, s * 40.4, -60.2, -58.2, 257.5 + 7.4 * k, 260.7 + 7.4 * k)))
        frame = [(15.5, 254), (20, 251.4), (42, 253), (45.8, 261), (44.6, 282), (37.4, 286.4), (17, 285), (15.5, 280)]
        rim = layer([(s * x, z) for x, z in frame], -66.0, -60.8) - ybox(s * 19.0, s * 41.0, -80.0, -50.0, 255.4, 283.6)
        m.add("main", f"breast_rim_{t}", "G", rim)
        cheek = layer([(s * x, z) for x, z in [(30, 226), (42, 230), (45.8, 254), (36, 254), (28, 236)]], -62.0, -42.0)
        m.add("main", f"cheek_{t}", "G", trim(cheek))
        hip = layer([(s * x, z) for x, z in [(18, 196), (36, 200), (44, 216), (30, 226), (18, 222)]], -66.0, -42.0)
        hip = hip - ybox(s * 22.0, s * 34.0, -80.0, -63.6, 206.0, 213.0)
        m.add("main", f"hip_plate_{t}", "W", trim(hip))
        m.add("main", f"hip_lamp_{t}", "K", trim(ybox(s * 22.6, s * 33.4, -65.0, -63.4, 206.6, 212.4, 0.4)))
        # the web behind: closes the trailer's nose between the raised blocks
        web = layer([(s * x, z) for x, z in [(12.6, 190), (40, 188), (45.8, 200), (45.8, 254), (12.6, 254)]], -57.0, -53.6)
        for k in range(4):
            web = web - ybox(s * 15.0, s * 27.0, -60.0, -55.8, 229.0 + 5.6 * k, 232.0 + 5.6 * k)
        m.add("main", f"web_{t}", "G", trim(web))
    column = layer([(-13.4, 224), (13.4, 224), (13.4, 266), (8, 272), (-8, 272), (-13.4, 266)], -64.0, -40.0)
    for k in range(5):
        column = column - ybox(-8.0, 8.0, -70.0, -61.6, 229.0 + 6.4 * k, 232.4 + 6.4 * k)
    m.add("main", "column", "G", trim(column))
    m.add("main", "column_plate", "W", layer([(-10, 261.5), (10, 261.5), (6, 270), (-6, 270)], -66.0, -63.8))
    belt = layer([(-19, 192), (-10, 188), (10, 188), (19, 192), (18.4, 224.4), (-18.4, 224.4)], -66.0, -40.0)
    belt = belt - ybox(-9.0, 9.0, -80.0, -63.6, 209.0, 216.0)
    m.add("main", "belt", "W", trim(belt))
    m.add("main", "belt_lamp", "K", trim(ybox(-8.4, 8.4, -65.0, -63.4, 209.6, 215.4, 0.4)))
    for x, z in TORSO_PEGS:
        peg = cyl_between((x, TORSO_PEG_Y[0], z), (x, TORSO_PEG_Y[1], z), 2.0)
        peg = peg + cyl_between((x, -40.4, z), (x, -39.6, z), 2.28) - ybox(x - 0.45, x + 0.45, -43.5, -37.0, z - 3, z + 3)
        m.add("main", f"chest_peg_{'R' if x > 0 else 'L'}", "K", peg)
    return m


# ------------------------------------------------------------------------------------------------ backpack and cannons
PIVOT = (34.0, 95.0, 306.0)
CANNON_UP = 60.0                       # tipped forward from straight up, in the armoured form
PACK_PEGS = ((14.0, 262.0), (-14.0, 262.0))           # (x, z) into holes in the robot's back
PACK_PEG_Y = (40.0, 28.4)
PACK_JOINTS = {f"cannon_{t}": Joint(f"cannon pivot {t}", "hinge", (1, 0, 0), (s * PIVOT[0], PIVOT[1], PIVOT[2]), -CANNON_UP)
               for t, s in (("R", 1.0), ("L", -1.0))}


def backpack(robot):
    m = ab.Module("pack")
    near = [p for n, b, s, p in robot if b in ("chest", "pelvis", "skirt", "stack", "shoulder", "clavicle", "head", "waist_rotor")]
    cave = envelope(near, axis=2, step=6.0, gap=1.0, grow=1.1, window=ybox(-56, 56, 12, 70, 140, 330))

    def trim(shape):
        return hollow(shape, cave)

    spine = mass([(-22, 198), (22, 198), (24, 300), (14, 316), (-14, 316), (-24, 300)],
                 [(37, 198), (60, 198), (70, 212), (70, 302), (60, 316), (37, 316)],
                 chamfered_rect(-24.0, 24.0, 37.0, 70.0, 5.0))
    m.shell("main", "spine", "G", trim(spine), rivets=False)
    cover = ybox(-22.0, 22.0, 69.4, 81.0, 214.0, 292.0, 3.0) - ybox(-18.0, 18.0, 66.0, 77.6, 218.0, 288.0)
    for k in range(6):
        cover = cover - ybox(-13.0, 13.0, 79.4, 90.0, 222.0 + 11.0 * k, 228.0 + 11.0 * k)
    m.add("main", "spine_cover", "W", cover - spine)
    hatch = ybox(-15.0, 15.0, 69.6, 77.0, 294.0, 306.0, 2.0)
    m.add("main", "spine_hatch", "G", hatch - spine)
    for s in (1, -1):
        t = "R" if s > 0 else "L"
        block = mass([(s * x, z) for x, z in [(23.6, 224), (38, 221), (45, 233), (45, 288), (38, 297), (23.6, 295)]],
                     [(40, 224), (73, 218), (81, 232), (81, 284), (71, 297), (40, 297)],
                     [(s * x, y) for x, y in chamfered_rect(23.6, 45.0, 40.0, 81.0, 5.0)])
        block = block - ybox(s * 30.0, s * 39.0, 78.0, 90.0, 238.0, 280.0)
        m.shell("main", f"power_{t}", "W", trim(block), rivets=False)
        m.add("main", f"power_lamp_{t}", "K", ybox(s * 30.6, s * 38.4, 77.9, 79.6, 238.6, 279.4, 0.5))
        rail = ybox(s * 24.6, s * 28.0, 73.0, 81.0, 232.0, 286.0, 1.0)
        m.add("main", f"power_rail_{t}", "G", rail - block)
        post = kit.prism_x([(66, 288), (82, 288), (101, 301), (101, 311), (90, 316), (66, 312)], min(s * 14.0, s * 23.6), max(s * 14.0, s * 23.6))
        post = trim(post - spine)
        # trunnion pin with a washer head: the head is what holds the cannon on
        pin = cyl_between((s * 20.0, PIVOT[1], PIVOT[2]), (s * 27.4, PIVOT[1], PIVOT[2]), 2.2)
        head = cyl_between((s * 26.5, PIVOT[1], PIVOT[2]), (s * 28.2, PIVOT[1], PIVOT[2]), 5.0)
        bump = cyl_between((s * 23.0, PIVOT[1], PIVOT[2] - 6.4), (s * 24.2, PIVOT[1], PIVOT[2] - 6.4), 0.9)
        m.add("main", f"post_{t}", "G", solid(post + bump))
        m.add("main", f"trunnion_{t}", "W", pin + head)
        link = ybox(s * 21.4, s * 25.0, 46.0, 68.0, 290.0, 312.0, 1.0)
        m.add("main", f"post_web_{t}", "K", link - spine - block)
    tail = mass([(-15.5, 136), (-9, 129), (9, 129), (15.5, 136), (15.5, 200), (-15.5, 200)],
                [(54, 136), (60, 129), (81, 140), (81, 199), (50, 199), (50, 190)])
    for k in range(5):
        tail = tail - ybox(-9.0, 9.0, 78.6, 90.0, 146.0 + 10 * k, 152.0 + 10 * k)
    m.add("main", "tail", "G", trim(tail - spine))
    for x, z in PACK_PEGS:
        peg = cyl_between((x, PACK_PEG_Y[0], z), (x, PACK_PEG_Y[1], z), 2.0)
        peg = peg + cyl_between((x, 30.4, z), (x, 31.2, z), 2.28) - ybox(x - 0.45, x + 0.45, 27.0, 33.5, z - 3, z + 3)
        m.add("main", f"back_peg_{'R' if x > 0 else 'L'}", "K", peg)

    for x, z in STRAP_PEGS:
        for s in (1, -1):
            m.cut(cyl_between((s * x, 39.0, z), (s * x, 46.8, z), 2.15) + cyl_between((s * x, 43.6, z), (s * x, 44.8, z), 2.45), ["main"])

    # ---- cannons, drawn standing straight up from their pivot (that is how they lie on the trailer roof)
    px, py, pz = PIVOT
    for s, t in ((1, "R"), (-1, "L")):
        x = s * px
        j = PACK_JOINTS[f"cannon_{t}"]
        eye = cyl_between((s * 23.9, py, pz), (s * 26.3, py, pz), 8.4) - cyl_between((s * 22.0, py, pz), (s * 29.0, py, pz), 2.4)
        # dimples for the detent bump: one for each of the two positions
        for pose in (np.eye(4), j.mat(1.0)):
            q = rig.apply(pose, np.array([[s * 23.9, py, pz - 6.4]]))[0]
            eye = eye - cyl_between((s * 22.8, q[1], q[2]), (s * 24.45, q[1], q[2]), 1.1)
        breech = ybox(x - 7.6, x + 10.6, py - 11.0, py + 12.0, pz - 24.0, pz + 28.0, 4.0) if s > 0 else \
            ybox(x - 10.6, x + 7.6, py - 11.0, py + 12.0, pz - 24.0, pz + 28.0, 4.0)
        for k in range(4):
            breech = breech - ybox(x - 5.0, x + 5.0, py + 10.0, py + 20.0, pz - 16.0 + 9 * k, pz - 11.6 + 9 * k)
        breech = breech - cyl_between((s * 20.0, py, pz), (s * 28.8, py, pz), 5.6)
        eye_link = ybox(s * 25.2, s * 28.0, py - 7.0, py + 7.0, pz - 8.0, pz + 8.0) - cyl_between((s * 20.0, py, pz), (s * 28.6, py, pz), 5.4)
        group = f"cannon_{t}"
        stowed = [(f"breech_{t}", "G", breech + eye_link), (f"eye_{t}", "W", eye),
                  (f"breech_cap_{t}", "W", ybox(x - 6.0, x + 6.0, py - 12.4, py - 10.6, pz - 14.0, pz + 18.0, 0.6))]
        barrel = cyl((x, py, pz + 66.0), (0, 0, 1), 8.6, 78.0, 0.5) - cyl((x, py, pz + 96.0), (0, 0, 1), 5.8, 24.0, 0)
        stowed.append((f"barrel_{t}", "G", barrel - breech))
        for k, (a, b, r, c) in enumerate(((27.6, 46.0, 10.6, "K"), (56.0, 60.0, 10.0, "W"), (92.0, 108.0, 11.2, "G"))):
            ring = cyl((x, py, pz + (a + b) / 2), (0, 0, 1), r, b - a, 1.2) \
                - cyl((x, py, pz + (a + b) / 2), (0, 0, 1), 5.8 if a > 80 else 8.5, b - a + 4, 0)
            stowed.append((f"ring{k}_{t}", c, ring))
        # authored standing up (trailer); the armoured form is the joint's t = 0
        tilt = rig.location(np.linalg.inv(j.mat(1.0)))
        for n, c, p in stowed:
            m.add(group, n, c, p.moved(tilt))
    return m
