"""
Second round of the barn-door trailer (reference_v21):

  fair      diagonal side panel that carries the lower skirt forward over the truck's rear deck, so the coupled trailer
            is one continuous box with no gap at the connection.  It hangs on the skirt's front edge, just outside the
            truck's width, and folds 180 degrees back onto the skirt's outer face before the change.
  tail      the rear 170 mm of one side: side wall, middle of the rear face, three wheels.  It unclips from the front
            half and stands round the robot's lower leg as armour, down to the floor.
  troof     that section's half roof, folds down inside it
  tflapU/L  top and bottom strips of the rear face, fold in behind the middle
  twheels   its three wheels on a beam that slides up inside the wall
  locks     push pegs and hard stops that hold each joint where it is meant to be

Used by barn.py; trailer frame as there.
"""
import numpy as np
from build123d import Location, Sphere, scale

import kit
import rig
import wing as W
from truckform import cyl

TAIL_LEN = 170.0


def fairing(B, P):
    """The diagonal panel in front of each lower skirt."""
    xo, xi, ym = B.XO, B.XI, B.YM
    outline = FAIR_OUTLINE
    shell = kit.prism_x(outline, xi, xo)
    f = B.Face(P, "fair", "fair", "B", B.solid(shell))
    # the white sweep of the drawing: along the diagonal, then flat along the bottom into the skirt
    f.paint("sweep", [(262.0, 122.0), (284.0, 122.0), (419.0, 59.0), (ym + 2, 59.0), (ym + 2, 46.0), (404.0, 46.0)], "W", 1.6)
    f.paint("sweep_line", [(290.0, 122.0), (424.0, 60.0), (ym + 2, 60.0), (ym + 2, 64.0), (425.0, 64.0), (299.0, 122.0)], "A", 1.7)
    f.paint("hatch", [(342.0, 112.0), (446.0, 112.0), (446.0, 76.0), (420.0, 76.0)], "G", 0.9)
    f.slats("vent", 424.0, 440.0, 82.0, 4, 6.4, 6.0)
    f.lamp("lamp", [(420.0, 49.0), (450.0, 49.0), (448.0, 55.4), (422.0, 55.4)])
    f.lamp("lamp_hi", [(332.0, 113.0), (368.0, 113.0), (364.0, 118.0), (335.0, 118.0)])
    f.groove((360.0, 108.0), (452.0, 108.0))
    f.groove((449.0, 70.0), (449.0, 104.0))
    f.done(False)
    for tag, pts, c in (("white", [(282.0, 119.0), (300.0, 119.0), (426.0, 60.0), (457.0, 60.0), (457.0, 50.0), (412.0, 50.0)], "W"),
                        ("red", [(310.0, 119.0), (322.0, 119.0), (434.0, 68.0), (457.0, 68.0), (457.0, 64.0), (432.0, 64.0)], "A"),
                        ("lamp", [(398.0, 108.0), (444.0, 108.0), (444.0, 98.0), (420.0, 98.0)], "L"),
                        ("panel", [(346.0, 116.0), (450.0, 116.0), (450.0, 112.0), (352.0, 112.0)], "G"),
                        ("vent", [(430.0, 74.0), (452.0, 74.0), (452.0, 92.0), (440.0, 92.0)], "K")):
        paint_inside(B, P, "fair", tag, pts, c)
    for k, (y, z) in enumerate(((352.0, 100.0), (452.0, 115.0), (452.0, 68.0))):
        P.add("fair", f"fair_bolt{k}", "G", B.pin_x(y, z, xo - 0.4, xo + 1.2, 1.8), 0.05)
    # upright hinge standing just proud of the skirt's face, so the folded panel lies over the skirt's raised detail
    hx = FAIR_HINGE_X
    spans = {"fair": ((60.0, 74.0), (98.0, 112.0)), "lower": ((76.0, 94.0),)}
    cz = lambda a, b, r: B.pin_z(hx, ym, a, b, r)  # noqa: E731
    for link, sgn in (("fair", -1.0), ("lower", 1.0)):
        for k, (a, b) in enumerate(spans[link]):
            ya, yb = sorted((ym + sgn * 0.6, ym + sgn * 5.0))
            leaf = B.ybox(xo - 0.4, hx - 0.4, ya, yb, a, b)
            P.add(link, f"fh_leaf_{link}{k}", "K", leaf - cz(a - 1, b + 1, 1.0), 0.05)
    B.knuckle_hinge(P.links, "fairh", "lower", "fair", cz, spans["lower"], spans["fair"], (59.0, 113.0))


FAIR_HINGE_X = 108.6
FAIR_OUTLINE = [(262.0, 121.6), (459.4, 121.6), (459.4, 46.0), (404.0, 46.0)]


# ------------------------------------------------------------------------------------------------ the boot shape
# The upper corner of the rear section next to the front half (wall and the piece of half roof over it) folds outward on
# a diagonal hinge and lies on the wall, so the leg armour rises to a point at the knee instead of being a crate.
CORNER_A, CORNER_B = np.array((668.4, 120.0)), np.array((790.0, 219.0))      # (y, z) of the diagonal
CORNER_X = 108.8                                                            # hinge line, just proud of the wall


def corner_axis():
    d = CORNER_B - CORNER_A
    length = float(np.linalg.norm(d))
    d = d / length
    return d, np.array((-d[1], d[0])), length                               # along, into the corner, length


def corner_matrix(t):
    d, _, _ = corner_axis()
    axis = (0.0, float(d[0]), float(d[1]))
    through = (CORNER_X, float(CORNER_A[0]), float(CORNER_A[1]))
    probe = rig.apply(rig.R(axis, 90.0, through), np.array([[103.5, 680.0, 200.0]]))[0]
    sign = 1.0 if probe[0] > CORNER_X else -1.0                              # swing out of the trailer, not into it
    return rig.R(axis, sign * 180.0 * t, through)


def split_corner(B, P):
    """Cut the wall and the half roof along the diagonal and hang the cut-off corner on its own hinges."""
    a, b = CORNER_A, CORNER_B
    tri = [(a[0] - 3.0, a[1] - 3.0 * (b[1] - a[1]) / (b[0] - a[0])), (b[0] + 6.0 * (b[0] - a[0]) / (b[1] - a[1]), b[1] + 6.0),
           (a[0] - 3.0, b[1] + 6.0)]
    d, n, length = corner_axis()
    gap = [(y - 0.25 * n[0], z - 0.25 * n[1]) for y, z in tri]               # the wall keeps a hair less than its half
    take = kit.prism_x(tri, B.XI - 0.3, B.XO + 6.0)
    leave = kit.prism_x(gap[:2] + [(a[0] - 3.0, b[1] + 6.0)], B.XI - 0.3, B.XO + 6.0)
    walls, corner = [], []
    for name, colour, part in P.links["tail"]:
        bb = part.bounding_box()
        if bb.max.X <= B.XI - 0.3 or bb.min.Y > b[0] + 6 or bb.max.Z < a[1] - 4:
            walls.append((name, colour, part))
            continue
        c = B.solid(part & take, 0.6)
        w = B.solid(part - leave, 0.6)
        if c is not None:
            corner.append(("c_" + name, colour, c))
        if w is not None:
            walls.append((name, colour, w))
    P.links["tail"], P.links["tcorner"] = walls, corner
    # the half roof: the strip that folds down above the diagonal belongs to the corner
    z_of = lambda y: a[1] + (y - a[0]) * (b[1] - a[1]) / (b[0] - a[0])      # noqa: E731
    flat = lambda z: B.ROOF_X - (B.ZR - z)                                   # noqa: E731
    ys, ye = a[0] - 2.0, a[0] + (214.9 - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
    wedge = kit.prism_z([(flat(z_of(ys)), ys), (110.0, ys), (110.0, ye + 6.0), (flat(z_of(ye + 6.0)), ye + 6.0)],
                        B.ZR - 3.0, B.Z_TOP + 3.0)
    P.links["tcroof"] = [("cr_" + nm, c, q) for nm, c, q in ((nm, c, B.solid(p & wedge, 0.4)) for nm, c, p in P.links["troof"])
                         if q is not None]
    P.links["troof"] = B.sift(P.links["troof"], wedge)
    # roof hinges: two pairs on the corner, one pair on the wall that stays
    cyl_y = lambda p0, p1, r: B.pin_y(B.ROOF_X, B.ZR, p0, p1, r)             # noqa: E731
    B.knuckle_hinge(P.links, "tcroofh", "tcorner", "tcroof", cyl_y, ((684.0, 698.0), (716.0, 730.0)),
                    ((700.0, 714.0), (732.0, 746.0)), (683.0, 747.0))
    B.knuckle_hinge(P.links, "troofh", "tail", "troof", cyl_y, ((812.0, 826.0),), ((796.0, 810.0),), (795.0, 827.0))
    # the diagonal hinge
    def cyl_d(u0, u1, r):
        mid = a + d * (u0 + u1) / 2.0
        return cyl((CORNER_X, float(mid[0]), float(mid[1])), (0.0, float(d[0]), float(d[1])), r, u1 - u0, min(0.3, r / 4))

    spans = {"tcorner": ((18.0, 36.0), (92.0, 110.0)), "tail": ((40.0, 58.0), (114.0, 132.0))}
    for link, sgn in (("tcorner", 1.0), ("tail", -1.0)):
        for k, (u0, u1) in enumerate(spans[link]):
            quad = [a + d * u + n * sgn * v for u, v in ((u0, 0.5), (u1, 0.5), (u1, 5.0), (u0, 5.0))]
            leaf = kit.prism_x([(float(q[0]), float(q[1])) for q in quad], B.XO - 0.5, CORNER_X + 0.1)
            P.links[link].append((f"ch_leaf_{link}{k}", "K", B.solid(leaf - cyl_d(u0 - 1, u1 + 1, 1.0), 0.05)))
    B.knuckle_hinge(P.links, "cornerh", "tail", "tcorner", cyl_d, spans["tail"], spans["tcorner"], (16.0, 134.0))


def paint_inside(B, P, link, tag, pts, colour):
    """An inlay on the inner face of a side panel (it faces outward once the panel has folded over)."""
    pocket = kit.prism_x(pts, B.XI - 3.0, B.XI + 1.2)
    slab = None
    for name, c, part in P.links[link]:
        if name == link:
            slab = part
    pad = B.solid(kit.prism_x(pts, B.XI - 0.6, B.XI + 1.2) & kit.prism_x(FAIR_OUTLINE, B.XI - 0.6, B.XI + 1.2), 0.4)
    if pad is None or slab is None:
        return
    P.links[link] = B.sift(P.links[link], pocket)
    P.links[link].append((f"{link}_in_{tag}", colour, pad))


# ------------------------------------------------------------------------------------------------ the rear section
T0 = None                                   # set by tail_parts: (front y, rear y)
TWHEEL_Y = (695.0, 753.0, 811.0)
TPOST_Y = (724.0, 782.0)
TR = 25.0
TWHEEL_UP, BEAM_Z = 48.0, 50.0
TFLAP_UP_AT, TFLAP_LOW_AT = 182.0, 90.0
TROOF_KNUCKLES = ((690.0, 706.0), (744.0, 760.0), (796.0, 812.0))
UNCLIP = 130.0


def tail_wheels(B, P):
    for i, y in enumerate(TWHEEL_Y):
        for n, c, p in W.wheel(y, B.WHEEL_R):
            if n == "capi" or n.startswith("lugi"):
                continue
            q = scale(p, by=(1.0, TR / B.WHEEL_R, TR / B.WHEEL_R), about=(W.XH, y, B.WHEEL_R))
            P.add("twheels", f"tw{i}_{n}", c, q.moved(Location((B.WHEEL_X - W.XH, 0, TR - B.WHEEL_R))), 0.05)
        P.add("twheels", f"tw{i}_axle", "G", B.pin_x(y, TR, 87.6, B.WHEEL_X, 3.2), 0.05)
        P.add("twheels", f"tw{i}_drop", "K", B.ybox(82.3, 88.0, y - 5.0, y + 5.0, TR - 5.0, BEAM_Z - 4.6, 1.0), 0.05)
    beam = B.ybox(82.3, 88.0, TWHEEL_Y[0] - 8.0, TWHEEL_Y[-1] + 8.0, BEAM_Z - 5.0, BEAM_Z + 5.0, 0.8)
    for y in TPOST_Y:
        beam = beam - B.ybox(86.2, 90.0, y - 1.65, y + 1.65, BEAM_Z - 9, BEAM_Z + 9)
        beam = beam - B.ybox(84.4, 86.4, y - 2.75, y + 2.75, BEAM_Z - 9, BEAM_Z + 9)
    P.add("twheels", "tw_beam", "K", beam)
    for k, y in enumerate(TPOST_Y):
        post = B.ybox(88.05, B.XI + 0.2, y - 3.4, y + 3.4, 44.4, 112.0, 0.6)
        key = B.ybox(86.0, 88.2, y - 1.4, y + 1.4, 44.4, 112.0) + B.ybox(84.65, 86.1, y - 2.5, y + 2.5, 44.4, 112.0)
        P.add("tail", f"tpost{k}", "K", B.solid(post + key))
        # hard stops: the beam rests on the lower collar when down and meets the upper one when stowed
        for tag, z0, z1 in (("low", 44.0, BEAM_Z - 5.1), ("top", BEAM_Z + 5.1 + TWHEEL_UP, BEAM_Z + 8.6 + TWHEEL_UP)):
            stop = B.ybox(84.65, 88.2, y - 4.6, y - 2.4, z0, z1) + B.ybox(84.65, 88.2, y + 2.4, y + 4.6, z0, z1)
            P.add("tail", f"tstop_{tag}{k}", "A", stop, 0.05)


def tail_parts(B, P):
    xo, xi = B.XO, B.XI
    y0, y1 = B.Y1 + 0.4, B.Y1 + TAIL_LEN
    shell = B.ybox(xi, xo, y0, y1, B.Z_BOT, B.Z_TOP)
    f = B.Face(P, "tail", "t_wall", "B", shell)
    f.paint("rail", [(y0 - 2, 208.0), (y1 + 2, 208.0), (y1 + 2, 222.0), (y0 - 2, 222.0)], "W", 1.4)
    f.paint("red", [(y0 - 2, 190.0), (760.0, 190.0), (782.0, 202.0), (y1 + 2, 202.0), (y1 + 2, 189.0), (787.0, 189.0),
                    (766.0, 177.0), (y0 - 2, 177.0)], "A", 1.2)
    f.paint("redline", [(y0 - 2, 182.0), (762.0, 182.0), (784.0, 194.0), (y1 + 2, 194.0), (y1 + 2, 196.8), (783.0, 196.8),
                        (761.0, 184.8), (y0 - 2, 184.8)], "W", 1.9, 2.0)
    f.paint("step", [(y0 - 2, 126.0), (700.0, 126.0), (716.0, 112.0), (y1 + 2, 112.0), (y1 + 2, 125.0), (720.0, 125.0),
                     (704.0, 139.0), (y0 - 2, 139.0)], "W", 1.4)
    f.paint("panel", [(690.0, 146.0), (790.0, 146.0), (806.0, 170.0), (690.0, 170.0)], "G", 0.9)
    f.slats("vent", 700.0, 742.0, 149.0, 3, 6.2, 6.0)
    f.lamp("lamp_tail", [(826.0, 146.0), (832.0, 146.0), (832.0, 172.0), (826.0, 172.0)])
    f.lamp("lamp_big", [(746.0, 94.0), (786.0, 94.0), (782.0, 106.0), (750.0, 106.0)])
    for k, yc in enumerate(TWHEEL_Y):                        # a raised white arch over every wheel
        ring = [(yc + 30.0 * np.cos(a), TR + 30.0 * np.sin(a)) for a in np.radians(np.linspace(26, 154, 12))]
        ring += [(yc + 25.8 * np.cos(a), TR + 25.8 * np.sin(a)) for a in np.radians(np.linspace(154, 26, 12))]
        f.paint(f"arch{k}", ring, "W", 2.2, 1.4)
    for a, b in (((672.0, 142.0), (672.0, 174.0)), ((812.0, 76.0), (832.0, 100.0)), ((674.0, 92.0), (732.0, 92.0)),
                 ((674.0, 205.0), (834.0, 205.0))):
        f.groove(a, b)
    f.done()
    for k, (y, z) in enumerate(((676.0, 106.0), (676.0, 166.0), (830.0, 118.0), (736.0, 118.0))):
        P.add("tail", f"t_bolt{k}", "G", B.pin_x(y, z, xo - 0.4, xo + 1.2, 1.8), 0.05)

    # ---- heel bar: inside the finished leg armour it sits just behind the robot's lower leg wheel, so a robot leaning
    #      back pushes the armour, which stands on the floor.  Without it the armour would give no support at all.
    bar = B.ybox(26.0, xi + 0.2, 684.0, 691.0, 104.2, 114.0, 1.6)
    P.add("tail", "heel_bar", "K", bar)
    P.add("tail", "heel_pad", "A", B.ybox(40.0, 76.0, 690.9, 692.2, 105.6, 112.6, 0.4), 0.05)

    # ---- middle of the rear face (the front of the leg armour)
    ya = y1 - 4.0
    mid = B.ybox(1.0, xi + 0.2, ya, y1, TFLAP_LOW_AT + 0.2, TFLAP_UP_AT - 0.2)
    whole = mid
    ins = []
    box_ = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]  # noqa: E731
    for tag, c, outline_xz in (("shield", "W", [(30.0, 96.0), (84.0, 96.0), (92.0, 150.0), (57.0, 178.0), (22.0, 150.0)]),
                               ("bed", "B", [(38.0, 102.0), (76.0, 102.0), (82.0, 146.0), (57.0, 167.0), (32.0, 146.0)]),
                               ("lamp_bed", "G", box_(47.0, 67.0, 108.0, 152.0)), ("lamp", "L", box_(51.0, 63.0, 112.0, 148.0)),
                               ("bar", "A", box_(51.0, 63.0, 128.0, 132.0)), ("toe", "W", box_(8.0, 94.0, 91.0, 95.0)),
                               ("red_l", "A", [(5.0, 100.0), (20.0, 100.0), (14.0, 168.0), (5.0, 168.0)]),
                               ("red_r", "A", [(98.0, 100.0), (94.0, 100.0), (96.0, 140.0), (98.0, 140.0)])):
        pocket = kit.prism_y(outline_xz, y1 - 1.4, y1 + 2.0)
        pad = B.solid(whole & kit.prism_y(outline_xz, y1 - 1.4, y1), 0.3)
        mid = B.solid(mid - pocket)
        ins = B.sift(ins, pocket)
        ins.append((f"t_{tag}", c, pad))
    P.add("tail", "t_mid", "B", mid)
    for n, c, p in ins:
        P.add("tail", n, c, p, 0.1)

    # ---- the two strips that fold in behind it
    for link, z0, z1, hz, colour in (("tflapU", TFLAP_UP_AT + 0.2, B.Z_TOP, TFLAP_UP_AT, "B"),
                                     ("tflapL", B.Z_BOT, TFLAP_LOW_AT - 0.2, TFLAP_LOW_AT, "W")):
        flap = B.ybox(7.0, 80.0 if link == "tflapL" else 95.0, ya, y1, z0, z1)
        zc = (z0 + z1) / 2
        for tag, c, x0, x1, dz in (("lamp", "L", 54.0, 70.0, 5.0), ("red", "A", 20.0, 42.0, 4.0)):
            pocket = B.ybox(x0, x1, y1 - 1.3, y1 + 2, zc - dz, zc + dz)
            pad = B.solid(flap & pocket & B.ybox(x0, x1, y1 - 1.3, y1, zc - dz, zc + dz), 0.3)
            flap = B.solid(flap - pocket)
            P.add(link, f"{link}_{tag}", c, pad, 0.1)
        P.add(link, f"{link}_plate", colour, flap)
        spans_wall, spans_flap = ((82.0, 90.0),), ((36.0, 60.0),)
        cx = lambda a, b, r, hz_=hz: B.pin_x(ya, hz_, a, b, r)  # noqa: E731
        P.add("tail", f"{link}_lug", "K", B.ybox(80.4, xi + 0.2, ya + 0.1, ya + 3.6, hz - 2.4, hz + 2.4)
              - cx(60, 100, 1.0), 0.05)
        P.links[link] = B.sift(P.links[link], B.ybox(80.2, xi + 1.0, ya - 1.0, y1 + 1.0, hz - 2.7, hz + 2.7))
        B.knuckle_hinge(P.links, f"{link}h", "tail", link, cx, ((82.0, 94.0),), spans_flap, (34.0, 96.0))

    # ---- half roof
    designs = [([(682.0, 46.0), (826.0, 46.0), (826.0, 53.0), (682.0, 53.0)], "A"),
               ([(682.0, 58.0), (748.0, 58.0), (748.0, 94.0), (682.0, 94.0)], "W"),
               ([(760.0, 58.0), (826.0, 58.0), (826.0, 94.0), (772.0, 94.0)], "W"),
               ([(776.0, 66.0), (816.0, 66.0), (816.0, 84.0), (782.0, 84.0)], "G"),
               ([(700.0, 14.0), (730.0, 14.0), (730.0, 30.0), (700.0, 30.0)], "L")]
    B.roof_flap(P, "troof", y0 + 0.2, ya - 2.8, designs)
    tail_wheels(B, P)

    split_corner(B, P)

    # ---- two coupling pins with snap bumps, into sockets in the end of the front half
    for k, z in enumerate((62.0, 100.0)):
        rib = B.ybox(90.0, xi + 0.2, y0, y0 + 1.4, z - 5.0, z + 5.0, 0.3)
        pin = B.pin_y(95.0, z, y0 - 6.0, y0 + 0.4, 2.4) + Sphere(0.75).moved(Location((97.3, y0 - 3.4, z)))
        P.add("tail", f"couple_rib{k}", "K", rib, 0.05)
        P.add("tail", f"couple_pin{k}", "G", B.solid(pin), 0.05)
        sock = B.ybox(90.0, xi + 0.2, y0 - 7.4, B.Y1 - 0.2, z - 5.0, z + 5.0, 0.8) - B.pin_y(95.0, z, y0 - 8.0, y0 + 2, 2.55) \
            - Sphere(0.85).moved(Location((97.3, y0 - 3.4, z)))
        P.add("lower", f"couple_socket{k}", "K", sock, 0.05)


def tail_poses(B, s):
    """Right rear section in trailer coordinates."""
    g = lambda k: s.get(k, 0.0)  # noqa: E731
    base = rig.T(0.0, UNCLIP * g("unclip"), 0.0)
    ya = B.Y1 + TAIL_LEN - 4.0
    return {"tail": base,
            "troof": base @ rig.R((0, 1, 0), -90.0 * g("troof"), (B.ROOF_X, 0.0, B.ZR)),
            "tcorner": base @ corner_matrix(g("tcorner")),
            "tcroof": base @ corner_matrix(g("tcorner")) @ rig.R((0, 1, 0), -90.0 * g("troof"), (B.ROOF_X, 0.0, B.ZR)),
            "tflapU": base @ rig.R((1, 0, 0), 180.0 * g("tflap"), (0.0, ya, TFLAP_UP_AT)),
            "tflapL": base @ rig.R((1, 0, 0), -180.0 * g("tflap"), (0.0, ya, TFLAP_LOW_AT)),
            "twheels": base @ rig.T(0.0, 0.0, TWHEEL_UP * g("twheel"))}


TAIL_LINKS = ("tail", "troof", "tcorner", "tcroof", "tflapU", "tflapL", "twheels")
# the right rear section goes to the robot's left (-X) leg: turned round, so its rear face is the armour's front
BOOT_SHIFT = (-14.0, 752.0, -44.0)


def boot_matrix():
    return rig.T(*BOOT_SHIFT) @ rig.R((0, 0, 1), 180.0, (0, 0, 0))
