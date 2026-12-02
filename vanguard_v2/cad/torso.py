"""
Vanguard V2 chest, traced from TORSO (CORE) ORTHOGRAPHIC VIEWS in
reference_v16/08_torso_shoulder_waist_mechanical.webp (FRONT, SIDE, BACK, TOP, BOTTOM).

Sheet-pixel mappings (design mm, placed on the approved robot silhouette):
  front view:  x = (px - 501.5) * 0.41           z = 206.5 - (py - 152) * 0.41
  side view:   y = -34 + (px - 602) * 0.544      z as front                    (face looks left = -Y)
  back view:   |x| = |px - 818| * 0.41           z as front
Depth is 62 mm design (grille face to back pods): deeper than the sheet (about 47) so it stays solid from the side.
"""
from kit import (M, add, armour, carve, disc, groove, inlay, line, octagon, plate, prism_x, prism_z, rect, rod)


def tx(px):
    return (px - 501.5) * 0.41


def tz(py):
    return 206.5 - (py - 152) * 0.41


def sy(px):
    return -34 + (px - 602) * 0.544


def F(pts):
    return [(tx(x), tz(y)) for x, y in pts]


def G(pts):
    return [(sy(x), tz(y)) for x, y in pts]


def both(right):
    """Symmetric outline from its right half (first and last points may sit on x = 0)."""
    return right + [(-x, c) for x, c in reversed(right) if x > 1e-6]


def Fs(half):
    return both([(max(tx(x), 0.0), tz(y)) for x, y in half])


def R(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def slab(x0, x1, y0, y1, z0, z1, c=0.8):
    return armour(R(x0, z0, x1, z1), y0, y1, c, c)


def studs(points, size=0.85):
    """Small square screw recesses (front/back outlines in x,z)."""
    return [rect(a, b, size, size, 45) for a, b in points]


def minus(part, *names):
    for n in names:
        part = part - M[n][1]
    return part


def build():
    core()
    grille()
    windows()
    upper_chest()
    flanks()
    shoulder_sockets()
    abdomen()
    back()


# ---------------------------------------------------------------- dark inner frame everything hangs from
def core():
    front = Fs([(501.5, 130), (536, 130), (558, 148), (564, 194), (542, 212), (528, 222), (501.5, 222)])
    side = [(-22, 176), (-22, 212.6), (-9, 213.0), (-6, 215.4), (14, 215.4), (18, 208), (18, 184), (12, 176)]
    plan = both([(0, -22), (20, -22), (26, -14), (26, 12), (20, 18), (0, 18)])
    add("torso_core", "K", carve(front, side, plan), False)
    groove("torso_core", [rect(0, z, 20, .9) for z in (180.0, 184.5)], 1.0)


# ---------------------------------------------------------------- centre keel: white frame, six thick slats, chin
def grille():
    keel = Fs([(501.5, 136), (520, 136), (527, 142), (531.5, 148), (531.5, 198), (526, 208), (501.5, 208)])
    side = [(-34, 170), (-34, 206.5), (-31.2, 211.8), (-26, 213.2), (-20, 213.2), (-20, 170)]
    add("chest_keel", "W", armour(keel, -34, -19.5, 2.0, 0.8) & prism_x(side, -20, 20), False)
    bay = F([(480, 147.5), (523, 147.5), (523, 198.5), (480, 198.5)])
    inlay("grille_liner", "chest_keel", "K", bay, bay, 3.6, 2.8, "front", False)
    for i in range(6):
        a = 149.6 + i * 8.15
        add(f"grille_bar{i}", "W", armour(R(-8.5, tz(a + 5.2), 8.5, tz(a)), -34.3, -30.9, 1.1, 0.2), False)
    plate("keel_badge", "chest_keel", "L", F([(496.5, 139), (506.5, 139), (505, 143.6), (498, 143.6)]), 0.8, "front", False)
    cuts = []
    for k in (1, -1):
        cuts += [line((k * tx(526.5), tz(151)), (k * tx(526.5), tz(195)), .55),
                 line((k * tx(515), tz(137.5)), (k * tx(524), tz(145)), .5)]
    groove("chest_keel", cuts + studs([(k * tx(528), tz(y)) for k in (1, -1) for y in (153, 193)]), 0.6)

    chin = Fs([(501.5, 206.5), (522, 205), (526, 211), (523, 227), (515.5, 235), (501.5, 235.5)])
    add("chin_bumper", "W", minus(armour(chin, -35.2, -18, 3.2, 1.5), "chest_keel"), False)
    plate("chin_lip", "chin_bumper", "W", F([(481, 207), (522, 207), (519, 214.5), (484, 214.5)]), 1.1, "front", False)
    groove("chin_bumper", [line((k * tx(521), tz(216)), (k * tx(512), tz(234)), .6) for k in (1, -1)] +
           studs([(k * tx(518), tz(218)) for k in (1, -1)]), 0.8)
    bed = F([(486.5, 219), (516.5, 219), (514.5, 229.5), (488.5, 229.5)])
    inlay("chin_lamp_bed", "chin_bumper", "K", bed, bed, 1.6, 0.7, "front", False)
    lamp = F([(489.5, 221), (513.5, 221), (512, 227.5), (491, 227.5)])
    plate("chin_lamp", "chin_lamp_bed", "L", lamp, 0.65, "front", False)


# ---------------------------------------------------------------- red window blocks: four recessed lamps each
def windows():
    front = F([(529.5, 153.4), (572, 149.4), (576.8, 156), (575.4, 192.5), (569.5, 198.5), (537, 208.5), (529.5, 199)])
    plan = [(tx(527), -34.5), (tx(558), -34.5), (tx(578), -28.0), (tx(578), -13), (tx(527), -13)]
    add("window_block", "A", minus(armour(front, -33.2, -13, 2.0, 2.0) & prism_z(plan, 150, 240), "chest_keel"), True)
    # upper bay: dark mesh with upright bars
    mesh = F([(532.5, 156.5), (569.5, 153), (571, 167.5), (533, 175)])
    inlay("pod_mesh", "window_block", "K", mesh, mesh, 2.4, 1.6, "front")
    for i in range(5):
        a = 536.0 + i * 7.2
        plate(f"pod_mesh_bar{i}", "pod_mesh", "G", F([(a, 156.6 - i * .6), (a + 2.4, 156.4 - i * .6), (a + 2.8, 173.6 - i * 1.5),
                                                      (a + .4, 174.0 - i * 1.5)]), 0.8)
    # lower bay: the long slanted light strip, cut into slats
    bed = F([(532.5, 179.5), (572, 170.5), (573.5, 186.5), (534.5, 198)])
    inlay("pod_strip_bed", "window_block", "K", bed, bed, 2.2, 1.5, "front")
    plate("pod_strip", "pod_strip_bed", "L", F([(535, 182.2), (570.4, 174), (571.4, 184.4), (536.4, 194.4)]), 1.1)
    groove("pod_strip", [line((tx(x), tz(180 - (x - 535) * .24)), (tx(x + 1.2), tz(197 - (x - 535) * .30)), .75)
                         for x in (539.5, 544, 548.5, 553, 557.5, 562, 566.5)], 1.3)
    for nm, poly in (("top", [(530.5, 154.5), (572.5, 150.8), (573.6, 155.2), (531, 158)]),
                     ("mid", [(530.5, 175.4), (573.8, 166.4), (574, 170), (530.8, 179.2)]),
                     ("low", [(531, 200.2), (569, 190), (567.5, 196.5), (537, 207)]),
                     ("out", [(570.6, 156), (575.4, 156.4), (574.6, 190), (570.8, 192)])):
        plate(f"window_rim_{nm}", "window_block", "A", F(poly), 1.5, "front")
    groove("window_block", studs([(tx(a), tz(b)) for a, b in ((533, 158), (570, 155), (533, 201), (567, 196.5))]), 1.9)
    groove("window_block", [rect(-21.0, z, 11.5, 1.0) for z in (190.0, 187.2, 184.4)], 1.2, "outer")
    side_lamp = [(-29.2, 194.0), (-26.2, 194.0), (-26.2, 205.0), (-29.2, 205.0)]
    inlay("window_side_lamp", "window_block", "L", side_lamp, side_lamp, 1.0, 0.25, "outer")
    groove("window_block", [line((-24.0, 207.5), (-24.0, 192.0), .55), line((-24.0, 192.0), (-14.0, 192.0), .55)], 0.7, "outer")


# ---------------------------------------------------------------- white upper chest, blue corners, collar sockets
def upper_chest():
    front = F([(529, 141.5), (558, 140.5), (573.5, 149), (572.5, 152), (530, 156)])
    plan = [(tx(527), -32), (tx(560), -32), (tx(575), -26), (tx(575), 5), (tx(527), 5)]
    add("upper_chest", "W", minus(armour(front, -32, 5, 1.8, 1.5) & prism_z(plan, 150, 240), "chest_keel", "window_block"), True)
    slot = F([(541, 144.5), (559, 144), (561, 148.8), (541, 149.4)])
    inlay("upper_chest_slot", "upper_chest", "K", slot, slot, 1.3, 0.6, "front")
    groove("upper_chest", [line((tx(531), -22), (tx(574), -22), .55), line((tx(547), -22), (tx(547), 4), .55),
                           rect(tx(556), -12, .85, .85, 45), rect(tx(537), -6, .85, .85, 45)], 0.7, "top")

    corner = F([(547, 133.5), (565, 139.5), (573, 149.5), (548, 152)])
    add("chest_corner", "B", minus(armour(corner, 3.5, 19.5, 1.2, 2.2), "upper_chest", "torso_core"), True)
    groove("chest_corner", [line((tx(548), 9.0), (tx(571), 9.0), .55), rect(tx(560), 14, .85, .85, 45)], 0.7, "top")

    box = F([(539, 119), (559.5, 117.5), (564, 142), (538, 142.5)])
    side = [(-17, 200), (-17, 217.5), (-13.5, 222.5), (2, 222.5), (5, 217), (5, 200)]
    add("collar_box", "K", minus(armour(box, -17, 5, 1.8, 2.0) & prism_x(side, 0, 60), "upper_chest", "chest_corner",
                                 "torso_core"), True)
    frame = F([(542, 122), (557.8, 121.3), (560.5, 138.5), (541, 138.8)])
    inlay("collar_frame", "collar_box", "G", frame, frame, 1.7, 0.15, "front")
    eye = F([(545.8, 125.8), (554.8, 125.5), (556, 134.8), (545.4, 135)])
    inlay("collar_eye", "collar_frame", "K", eye, eye, 1.2, 0.85, "front")
    plate("collar_lid", "collar_box", "G", [(tx(541), -11), (tx(558), -11), (tx(558), 0), (tx(541), 0)], 1.2, "top")
    groove("collar_box", [rect(-6.0, z, 9, .9) for z in (214.0, 218.0)], 0.8, "outer")

    plate_f = [(6.9, -18.5), (13.5, -18.5), (15.6, -15.0), (15.6, -5.2), (6.9, -5.2)]
    add("top_seg_front", "W", minus(prism_z(plate_f, 210.8, 214.4), "upper_chest", "collar_box", "chest_keel"), True)
    groove("top_seg_front", [line((7.0, -11.5), (15.4, -11.5), .55), rect(11.2, -15.0, .85, .85, 45)], 0.7, "top")
    seg_b = [(7.6, -4.4), (14.8, -4.4), (14.8, 6.0), (12.6, 8.4), (7.6, 8.4)]
    add("top_seg_rear", "G", minus(prism_z(seg_b, 211.6, 216.2), "upper_chest", "collar_box", "chest_corner",
                                   "top_seg_front"), True)
    groove("top_seg_rear", [[(9.2, -2.0), (13.0, -2.0), (13.0, 3.6), (9.2, 3.6)]], 0.9, "top")

    # square neck socket: two posts, a bridge and a white collar standing behind the head
    add("neck_post", "K", slab(2.8, 7.4, 9.2, 17.0, 211.5, 222.0, 1.0), True)
    add("neck_bridge", "G", slab(-3.2, 3.2, 10.0, 16.2, 219.4, 222.8, 0.8), False)
    collar = both([(0, 215.8), (8.2, 215.8), (9.8, 211.2), (0, 211.2)])
    add("neck_collar_rear", "W", minus(armour(collar, 8.8, 20.5, 0.9, 1.4), "torso_core", "neck_post", "chest_corner"), False)
    groove("neck_collar_rear", [rect(0, 213.6, 8.0, .9)], 0.8, "back")


# ---------------------------------------------------------------- lower sides: angled flank lamps, wrap-round bands
def flanks():
    front = F([(528, 208.5), (554, 208), (550.5, 221.5), (540.5, 232), (528, 229)])
    add("flank", "W", minus(armour(front, -30, -9, 3.0, 1.5), "chin_bumper", "window_block", "chest_keel"), True)
    bed = F([(530, 211.5), (547, 211.5), (545.5, 220.5), (537, 221.5), (530.5, 218.5)])
    inlay("flank_lamp_bed", "flank", "K", bed, bed, 1.7, 0.8, "front")
    plate("flank_lamp", "flank_lamp_bed", "L", F([(532, 213), (545, 213.2), (544, 218.8), (537.5, 219.6), (532.4, 217.2)]), 0.75)
    groove("flank", [line((tx(529), tz(225)), (tx(545), tz(224)), .55)], 0.7)

    band = carve(F([(552, 196), (574.5, 188), (575.5, 201), (564.5, 211), (544, 215), (539.5, 206)]),
                 G([(614, 186), (640, 194), (668, 198), (690, 192), (702.5, 198), (690, 213.5), (660, 215.5), (630, 207.5),
                    (616, 197.5)]), None)
    add("side_band", "B", minus(band, "window_block", "flank", "chin_bumper"), True)
    groove("side_band", [line((sy(642), tz(199)), (sy(658), tz(212)), .6), line((sy(676), tz(197)), (sy(672), tz(213)), .6),
                         rect(sy(690), tz(203), .9, .9, 45), rect(sy(628), tz(199), .9, .9, 45)], 0.7, "outer")

    trim = carve(F([(540, 208), (565, 207), (555, 224), (539, 231)]),
                 G([(618, 202), (634, 206), (663, 216), (668, 224.5), (640, 222.5), (620, 212)]), None)
    add("side_trim", "W", minus(trim, "side_band", "flank", "window_block", "chin_bumper"), True)

    rear = carve(F([(552, 152), (575, 158), (576, 196), (563, 209), (549, 200), (549, 157)]),
                 G([(690, 133), (703, 136), (716.5, 152), (714.5, 194), (702, 206), (691.5, 191), (697, 152)]), None)
    add("rear_flank", "B", minus(rear, "torso_core", "chest_corner", "side_band", "upper_chest"), True)
    groove("rear_flank", [rect(tx(570), tz(y), 4.6, .9, -8) for y in (164, 170, 176, 182)], 0.9, "back")
    plate("rear_flank_strip", "rear_flank", "W", [(sy(699), tz(150)), (sy(716), tz(158)), (sy(714), tz(188)), (sy(702), tz(196))],
          0.9, "outer")


# ---------------------------------------------------------------- side: octagon shoulder socket with a light ring
def shoulder_sockets():
    cy, cz = 2.5, tz(169)
    add("socket_frame", "K", minus(prism_x(octagon(cy, cz, 17.0, 15.6), 22.0, 31.0), "window_block", "upper_chest",
                                   "side_band", "rear_flank", "collar_box", "chest_corner"), True)
    outer_ring = [(cy + a, cz + b) for a, b in octagon(0, 0, 14.6, 13.4)]
    inner_ring = [(cy + a, cz + b) for a, b in octagon(0, 0, 13.0, 11.9)]
    ring_cut = prism_x(outer_ring, 30.2, 32.0) - prism_x(inner_ring, 30.0, 32.2)
    M["socket_frame"][1] = M["socket_frame"][1] - ring_cut

    def annulus(x, width, r_out, r_in):
        return disc((x, cy, cz), (1, 0, 0), r_out, width, ring=False) - disc((x, cy, cz), (1, 0, 0), r_in, width + 1, ring=False)

    add("socket_drum", "K", disc((32.0, cy, cz), (1, 0, 0), 10.6, 2.0, ring=False), True)
    add("socket_lip", "G", annulus(33.5, 1.0, 9.4, 6.9), True)
    add("socket_glow", "L", annulus(33.35, 0.7, 6.9, 5.9), True)
    add("socket_hub", "G", annulus(33.7, 1.4, 5.0, 2.7), True)
    add("socket_floor", "K", disc((33.2, cy, cz), (1, 0, 0), 5.9, 0.4, ring=False)
        - disc((33.2, cy, cz), (1, 0, 0), 5.0, 1.4, ring=False), True)
    for i, (a, b) in enumerate(((-10.4, 9.4), (10.4, 9.4), (-10.4, -9.4), (10.4, -9.4))):
        add(f"socket_bolt{i}", "G", prism_x(octagon(cy + a, cz + b, 1.35), 30.7, 31.8), True)


# ---------------------------------------------------------------- abdomen: dark column, hinged ab plates, rams
def abdomen():
    stub = Fs([(501.5, 225), (538, 225), (536, 246), (524, 249.5), (501.5, 249.5)])
    add("waist_stub", "K", minus(armour(stub, -15, 13, 2.0, 2.0), "torso_core", "chin_bumper", "flank"), False)
    groove("waist_stub", [rect(k * 8.0, 170.0, .9, 6.0) for k in (1, -1)], 1.2)
    add("abdomen", "K", prism_z(octagon(0, 0.5, 13.2, 13.0), 164.0, 178.0) - M["torso_core"][1], False)
    for i, (z0, z1, hw, y0) in enumerate(((173.2, 176.8, 10.6, -19.4), (169.4, 172.8, 8.8, -17.8))):
        add(f"ab_plate{i}", "G", minus(armour(both([(0, z0), (hw - 1.6, z0), (hw, z1), (0, z1)]), y0, -11.0, 1.2, 0.3),
                                       "waist_stub", "chin_bumper", "torso_core"), False)
        groove(f"ab_plate{i}", [rect(k * 4.2, (z0 + z1) / 2, .7, 2.4) for k in (1, -1)], 0.8)


# ---------------------------------------------------------------- back: ribbed spine channel between two armour pods
def back():
    spine = both([(0, 183.5), (5.6, 183.5), (7.0, 186.5), (7.0, 219.0), (4.8, 222.6), (0, 222.6)])
    add("back_spine", "K", minus(armour(spine, 17.0, 26.5, 0.9, 2.0), "torso_core", "neck_collar_rear", "neck_bridge"), False)
    channel = R(-4.6, 187.0, 4.6, 219.0)
    inlay("back_channel", "back_spine", "K", channel, channel, 3.0, 2.2, "back", False)
    for i, z in enumerate((189.2, 196.6, 204.0, 211.4)):
        add(f"back_rib{i}", "G", slab(-3.7, 3.7, 23.9, 26.9, z, z + 5.4, 0.8), False)
        groove(f"back_rib{i}", [rect(0, z + 2.7, 5.0, 2.2)], 0.7, "back")

    bumper = both([(0, tz(235)), (6.8, tz(235)), (9.4, tz(222)), (9.4, tz(206)), (7.4, tz(203)), (0, tz(203))])
    add("back_bumper", "W", minus(armour(bumper, 14.0, 28.0, 1.2, 3.0), "torso_core", "back_spine", "waist_stub"), False)
    lamp = [(-4.8, 173.6), (4.8, 173.6), (5.4, 176.8), (-5.4, 176.8)]
    inlay("back_bumper_lamp", "back_bumper", "L", lamp, lamp, 1.1, 0.3, "back", False)

    pod = [(12.4, 183.0), (23.0, 181.8), (25.6, 185.8), (25.6, 217.0), (23.0, 220.8), (12.4, 219.8)]
    body = armour(pod, 12.0, 27.6, 1.4, 2.6)
    M["rear_flank"][1] = M["rear_flank"][1] - armour(pod, 12.0, 40.0, 0.1, 0.1)   # keep the blue panels outboard of the pods
    add("back_pod", "K", minus(body, "torso_core", "chest_corner", "socket_frame", "neck_collar_rear", "collar_box",
                               "back_bumper"), True)
    plate("back_pod_top", "back_pod", "G", R(14.2, 208.4, 23.6, 218.2), 1.5, "back")
    well = R(15.6, 209.8, 22.2, 216.8)
    inlay("back_pod_top_well", "back_pod_top", "K", well, well, 1.2, 0.7, "back")
    bed = R(14.4, 193.4, 21.6, 206.0)
    inlay("back_pod_bed", "back_pod", "G", bed, bed, 1.7, 0.2, "back")
    blamp = R(16.6, 195.0, 19.4, 204.4)
    inlay("back_pod_lamp", "back_pod_bed", "L", blamp, blamp, 0.9, 0.2, "back")
    plate("back_pod_low", "back_pod", "G", R(14.2, 184.2, 23.4, 191.4), 1.4, "back")
    well = R(15.6, 185.4, 22.0, 190.2)
    inlay("back_pod_low_well", "back_pod_low", "K", well, well, 1.1, 0.65, "back")
    groove("back_pod", [line((12.8, 207.2), (25.4, 207.2), .8), line((12.8, 192.4), (25.4, 192.4), .8)], 1.1, "back")
