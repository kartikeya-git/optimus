"""
Vanguard V2 head, traced from reference_v16/03_head_and_shoulder_final.webp (orthographic FRONT, SIDE, BACK, TOP).

Source-pixel mappings (design mm, 240 mm design scale):
  front view:  x = (px - 382.2) * 0.24            z = 213.2 + (165 - py) * 0.24
  side view:   y = -15.5 + (px - 591) * 0.245      z = 213.2 + (165 - py) * 0.228   (face looks left = -Y)
Most parts are carved to match the front AND side traces (plus a top plan where the part wraps round the skull).
"""
from build123d import Location, scale

from kit import (M, add, armour, carve, disc, groove, inlay, line, loft_y, octagon, plate, prism_x, prism_z, rect, rod)

CXH = 382.2
SEAT = (0.0, -1.5, 1.6)      # where the finished head sits on the torso: forward and up so the chin clears the chest
HEAD_GROW = 1.10             # the updated design draws a larger head; grown about the chin


def hx(px):
    return (px - CXH) * 0.24


def hz(py):
    return 213.2 + (165 - py) * 0.24


def sy(px):
    return -15.5 + (px - 591) * 0.245


def sz(py):
    return 213.2 + (165 - py) * 0.228


def F(pts):
    return [(hx(x), hz(y)) for x, y in pts]


def G(pts):
    return [(sy(x), sz(y)) for x, y in pts]


def both(right):
    """Symmetric outline from its right half (first and last points may sit on x = 0), in mm."""
    return right + [(-x, c) for x, c in reversed(right) if x > 1e-6]


def Fs(half):
    return both([(max(hx(x), 0.0), hz(y)) for x, y in half])


def box(x0, x1, y0, y1, z0, z1, c=0.6):
    """Chamfered block."""
    return armour([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, c, c)


def build():
    before = set(M)
    skull()
    crest()
    brow_and_horns()
    face()
    cheeks_and_ears()
    rear()
    neck()
    for name in set(M) - before:
        M[name][1] = M[name][1].moved(Location(SEAT))
        if not name.startswith(("neck", "throat")):
            M[name][1] = scale(M[name][1], by=HEAD_GROW, about=(0.0, -12.0, 214.8))


# ---------------------------------------------------------------- skull: faceted dome lofted front-to-back
def skull():
    #      y      top    w_top  w_shoulder w_mid w_low  bottom
    st = [(-12.4, 229.0, 2.6, 4.9, 6.0, 5.6, 224.2),
          (-8.0, 232.4, 3.6, 6.4, 7.9, 7.2, 223.4),
          (-2.0, 233.7, 4.2, 7.2, 8.6, 7.9, 222.4),
          (3.0, 232.7, 3.7, 6.4, 7.8, 7.1, 220.8),
          (6.6, 228.9, 2.4, 4.3, 5.4, 4.8, 221.4)]
    add("helmet", "B", loft_y([(y, both([(0, top), (w1, top - .15), (w2, top - 1.9), (w3, top - 4.9), (w4, bot), (0, bot)]))
                               for y, top, w1, w2, w3, w4, bot in st]), False)
    # side seams: the dome reads as separate armour shells
    groove("helmet", [line((sy(612), sz(84)), (sy(650), sz(73)), .5), line((sy(650), sz(73)), (sy(668), sz(92)), .5),
                      line((sy(640), sz(98)), (sy(660), sz(84)), .45)], 0.55, "outer")
    # top: raised centre spine, flanking shells, seams and rivets (TOP view)
    plate("top_spine", "helmet", "B", both([(0, -9.5), (1.9, -9.5), (2.5, -3), (2.5, 2), (3.0, 6.0), (0, 6.4)]), 0.9, "top", False)
    groove("top_spine", [line((-2.6, 1.6), (2.6, 1.6), .45), line((0, -8), (0, -2), .35)], 0.45, "top")
    plate("top_shell", "helmet", "B", [(3.2, -9.0), (5.4, -7.6), (6.6, -2.0), (6.4, 4.4), (3.7, 5.0), (3.3, -3.0)], 0.55, "top", True)
    groove("top_shell", [line((3.2, -1.2), (6.8, -2.6), .4), rect(4.6, -5.4, .55, .55, 45), rect(5.1, 2.6, .55, .55, 45)], 0.4, "top")

    add("skull_core", "K", box(-4.6, 4.6, -8.8, 3.4, 215.6, 224.6, 1.4), False)


# ---------------------------------------------------------------- crest: tall front fin with a framed light
def crest():
    front = Fs([(382.2, 67), (388.4, 67), (390.0, 71), (392.2, 85), (394.0, 95.5), (391.0, 106), (386.6, 115.5), (382.2, 116.5)])
    side = G([(591, 66), (595.5, 60.5), (605, 59), (611.5, 66), (615, 74), (622, 88), (621, 97), (610, 104), (599, 112),
              (592.5, 115), (591, 90)])
    plan = both([(0, -15.7), (1.4, -15.7), (3.1, -14.2), (3.1, -10.5), (1.9, -7.4), (0, -7.4)])
    add("crest", "A", carve(front, side, plan), False)
    # side facets and the seam half way down
    groove("crest", [line((sy(593), sz(86)), (sy(617), sz(80)), .45), line((sy(603), sz(63)), (sy(616), sz(94)), .45)],
           0.5, "outer")
    groove("crest", [line((sy(593), sz(86)), (sy(617), sz(80)), .45), line((sy(603), sz(63)), (sy(616), sz(94)), .45)],
           0.5, "inner")
    groove("crest", [line((-hx(394.5), hz(88)), (-hx(388.5), hz(86)), .45), line((hx(388.5), hz(86)), (hx(394.5), hz(88)), .45)], 0.5)
    socket = Fs([(382.2, 72.5), (386.8, 72.8), (388.8, 85), (391.0, 95.5), (386.2, 112), (382.2, 112.8)])
    gem = Fs([(382.2, 76), (385.2, 76.5), (386.8, 87), (388.2, 95.5), (384.6, 109.5), (382.2, 110)])
    inlay("crest_gem", "crest", "L", socket, gem, 1.2, 0.35, "front", False)
    # the updated sheet's crest light is a stack of bars ending in a point
    groove("crest_gem", [line((-3.2, hz(v)), (0, hz(v + 2.6)), .42) for v in (81, 86.5, 92, 97.5, 103)]
           + [line((0, hz(v + 2.6)), (3.2, hz(v)), .42) for v in (81, 86.5, 92, 97.5, 103)], 0.45)


# ---------------------------------------------------------------- brow chevron and the long swept horns
def brow_and_horns():
    add("brow_center", "B", carve(Fs([(382.2, 115.5), (388.6, 116), (386.8, 128), (382.2, 134.5)]), None,
                                  both([(0, -15.9), (1.7, -14.9), (1.7, -11.0), (0, -11.0)])), False)
    groove("brow_center", [line((0, hz(118)), (0, hz(130)), .35)], 0.4)

    brow_front = F([(386.2, 118.5), (399, 106), (413, 96.5), (421.5, 101.5), (416.5, 111), (408, 117), (403, 123.5),
                    (389, 128.5), (386, 126)])
    brow_side = G([(591, 118), (598, 104), (606, 96), (622, 87), (641, 80), (656, 86), (651, 101), (638, 107),
                   (620, 111), (608, 118), (598, 129), (591, 127)])
    brow_plan = [(0.9, -15.6), (3.8, -14.7), (7.3, -12.1), (9.9, -7.0), (10.3, -0.6), (7.0, -0.4), (6.2, -6.6),
                 (3.6, -10.8), (0.9, -11.2)]
    add("brow", "B", carve(brow_front, brow_side, brow_plan), True)
    groove("brow", [line((hx(391), hz(122.5)), (hx(403), hz(112)), .4), line((hx(403), hz(112)), (hx(413), hz(105)), .4),
                    line((hx(399), hz(121)), (hx(401), hz(114)), .35), rect(hx(394), hz(120.5), .5, .5, 45),
                    rect(hx(410), hz(104), .5, .5, 45)], 0.45)
    plate("brow_lip", "brow", "B", F([(386.5, 124.5), (401, 119.5), (408, 113), (418, 107.5), (417, 111), (408, 117),
                                      (403, 123.5), (389, 128.5)]), 0.7)
    groove("brow", [line((sy(606), sz(108)), (sy(634), sz(94)), .45), line((sy(634), sz(94)), (sy(652), sz(92)), .45)],
           0.45, "outer")

    # horns: one long thin blade each, sweeping up, out and BACK
    horn_front = F([(427.8, 53.3), (431.2, 54.6), (426.6, 76), (422.4, 93), (421.2, 103), (415.0, 110), (405.5, 104.5),
                    (411.5, 96), (418.5, 76)])
    horn_side = G([(662.5, 47), (668.5, 50), (662.5, 68), (654, 90), (648, 104), (636, 110), (621, 108), (624, 99),
                   (636, 84), (650, 65)])
    add("horn", "B", carve(horn_front, horn_side), True)
    plate("horn_spine", "horn", "B", G([(664.0, 50.5), (666.0, 51.5), (650, 90), (640, 106), (630, 104), (641, 88)]), 0.7, "outer")
    inlay("horn_stripe", "horn", "A", F([(424.2, 82), (427.4, 73), (423.6, 93), (421.6, 103), (416.4, 108), (418.8, 99)]),
          F([(424.4, 83), (427.2, 74.5), (423.4, 93), (421.4, 102.5), (416.8, 107), (419.1, 99)]), 0.8, 0.15, "front")
    groove("horn", [line((hx(428.6), hz(58)), (hx(417.5), hz(94)), .35)], 0.4)

    add("temple_red", "A", carve(F([(409, 111), (421.5, 101), (420, 114), (411, 119)]),
                                 G([(620, 110), (642, 97), (648, 106), (626, 116)])), True)


# ---------------------------------------------------------------- face: eyes in a dark visor, pointed battle mask
def face():
    add("visor", "K", carve(Fs([(382.2, 118), (401, 119), (405.6, 121), (404.6, 131), (394, 135.5), (382.2, 139.5)]), None,
                            both([(0, -13.3), (3.2, -13.0), (5.7, -10.9), (5.5, -8.4), (0, -8.4)])), False)
    add("eye", "L", carve(F([(388.8, 130.2), (397.5, 124.4), (402.6, 123.3), (401.6, 127.8), (395.6, 131.4), (389.8, 132.4)]),
                          None, [(1.2, -14.5), (3.4, -14.2), (5.7, -12.4), (5.3, -11.2), (3.0, -12.6), (1.2, -12.7)]), True,
        min_vol=0.05)

    front = Fs([(382.2, 137.5), (388.6, 133.6), (403.4, 130.8), (404.4, 135), (402.2, 145), (397.6, 156), (392.0, 164),
                (388.6, 166), (382.2, 166.2)])
    side = G([(594, 131), (600, 127.5), (612, 127), (631, 130), (630, 146), (621, 160), (612, 166), (603.5, 165),
              (601.5, 156), (603.5, 151), (596.5, 138)])
    plan = both([(0, -15.8), (1.5, -15.3), (3.6, -14.1), (5.8, -11.2), (5.8, -6.5), (0, -6.5)])
    add("face", "W", carve(front, side, plan), False)

    # mouth guard: dark outline cut round a raised trapezoid, side panel seams, small chin vent
    seam = [(375.0, 162.5), (378.9, 151.0), (385.5, 151.0), (389.4, 162.5)]
    groove("face", [line((hx(a[0]), hz(a[1])), (hx(b[0]), hz(b[1])), .55) for a, b in zip(seam, seam[1:])], 0.85)
    plate("chin_block", "face", "B", F([(379.8, 152.4), (384.6, 152.4), (388.0, 162.6), (385.6, 165.6), (378.8, 165.6),
                                        (376.4, 162.6)]), 0.75, "front", False)
    groove("chin_block", [rect(0, hz(162.6), 1.5, .9)], 0.55)
    cuts = []
    for k in (1, -1):
        cuts += [line((k * hx(402.5), hz(135.5)), (k * hx(397.2), hz(148)), .4),
                 line((k * hx(397.2), hz(148)), (k * hx(390.8), hz(155)), .4),
                 line((k * hx(388.8), hz(135.2)), (k * hx(402.8), hz(132.6)), .35),
                 rect(k * hx(387.6), hz(141.5), .45, .45, 45)]
    groove("face", cuts, 0.45)
    plate("nose_ridge", "face", "W", Fs([(382.2, 137.8), (383.9, 138.6), (383.2, 147.5), (382.2, 149.0)]), 0.55, "front", False)


# ---------------------------------------------------------------- cheek guards (framed vents) and ear drums
def cheeks_and_ears():
    plan = [(4.6, -11.6), (6.5, -11.5), (9.1, -7.8), (9.2, -3.0), (4.9, -3.0), (4.4, -8.8)]
    add("cheek", "A", carve(F([(406.0, 140), (411.5, 134.5), (419.0, 130.6), (418.2, 150), (413, 157), (406.4, 162),
                               (405.0, 150)]),
                            G([(612, 139), (625, 132), (640, 124), (640, 151), (630, 156), (619, 165), (612, 158)]), plan), True)
    liner = F([(407.2, 141.2), (416.0, 135.6), (415.4, 150.4), (408.0, 156.8)])
    inlay("cheek_liner", "cheek", "K", liner, liner, 1.5, 0.75, "front")
    for i, dy in enumerate((0.0, 5.3, 10.6)):
        slat = F([(407.9, 143.0 + dy - 1.0), (414.9, 138.6 + dy - 1.0), (414.9, 141.4 + dy - 1.0), (407.9, 145.8 + dy - 1.0)])
        plate(f"cheek_slat{i}", "cheek_liner", "L", slat, 0.5, "front")
    add("cheek_strip", "B", carve(F([(401.4, 139), (406.4, 137.6), (407.4, 158), (404.6, 165), (400.8, 159.5), (399.4, 148)]),
                                  G([(610, 141), (623, 135), (627, 152), (617, 165.5), (610, 159)]),
                                  [(3.9, -11.7), (5.4, -11.5), (6.4, -9.0), (6.2, -5.5), (3.9, -5.5)]), True)

    add("ear_front", "B", carve(F([(408.5, 114.5), (417.6, 111.6), (419.6, 134), (412.5, 137)]),
                                G([(623, 115), (634, 108), (647, 111), (642, 129), (628, 136)])), True)

    ey, ez = sy(655.5), 220.7
    add("ear_mount", "K", box(5.0, 8.6, ey - 3.4, ey + 3.4, ez - 3.8, ez + 3.8, 1.0), True)
    add("ear_drum", "A", prism_x(octagon(ey, ez, 5.0, n=16), 8.2, 9.9), True)
    groove("ear_drum", [rect(ey - 3.6, ez + 2.6, .5, 2.4, 55), rect(ey - 3.6, ez - 2.6, .5, 2.4, -55),
                        rect(ey + 4.2, ez, 1.4, .5)], 0.55, "outer")
    add("ear_bezel", "K", disc((10.35, ey, ez), (1, 0, 0), 4.0, 1.1, ring=False), True)
    glow = disc((11.2, ey, ez), (1, 0, 0), 3.15, 0.7, ring=False) - disc((11.2, ey, ez), (1, 0, 0), 2.2, 1.2, ring=False)
    add("ear_glow", "L", glow, True)
    add("ear_lip", "K", disc((11.3, ey, ez), (1, 0, 0), 3.7, 0.9, ring=False)
        - disc((11.3, ey, ez), (1, 0, 0), 3.15, 1.4, ring=False), True)
    add("ear_cap", "K", disc((11.25, ey, ez), (1, 0, 0), 2.2, 0.8, ring=False)
        - disc((11.75, ey, ez), (1, 0, 0), 1.25, 0.8, ring=False), True)
    add("ear_pin", "G", disc((11.5, ey, ez), (1, 0, 0), 0.85, 0.7, ring=False), True)

    # dark mechanical arch wrapping behind the ear, between the upper and lower rear armour
    add("ear_arch", "K", carve(None, G([(649, 98.5), (661, 100), (672, 108), (678.5, 120), (676, 133), (668, 143), (660, 147),
                                        (657, 141), (667, 132), (670, 121), (665, 111), (657, 106), (649, 105)]),
                               [(6.8, -1.6), (9.4, -1.2), (9.2, 4.0), (6.8, 5.2)]), True)
    groove("ear_arch", [line((sy(662), sz(100)), (sy(659), sz(108)), .5), line((sy(677), sz(115)), (sy(668), sz(117)), .5),
                        line((sy(676), sz(133)), (sy(667), sz(129)), .5)], 0.6, "outer")

    add("ear_tab", "G", carve(F([(408, 96), (421.5, 100), (421.5, 118), (408, 118)]),
                              G([(649, 97), (657.5, 95.5), (661, 114), (651.5, 115)]),
                              [(7.0, -2.2), (9.6, -2.2), (9.6, 2.6), (7.0, 2.6)]), True)
    for i, y in enumerate((103, 109)):
        lamp = G([(652.2, y - 2.2), (656.2, y - 2.6), (657.0, y + 2.0), (653.0, y + 2.4)])
        inlay(f"ear_tab_lamp{i}", "ear_tab", "L", lamp, lamp, 0.6, 0.15, "outer")


# ---------------------------------------------------------------- back of head: three stepped tiers + side shells
def rear():
    round_side = prism_x(G([(560, 55), (640, 60), (655, 69), (668, 81), (678, 91), (683.5, 104), (682, 120), (684, 134),
                            (672, 142), (560, 146)]), -16, 16)
    round_plan = prism_z(both([(0, 8.8), (2.4, 8.5), (4.8, 7.2), (6.7, 4.7), (8.1, 1.4), (8.8, -2.5), (8.8, -10), (0, -10)]), 200, 250)

    def tier(name, half, y0, y1):
        add(name, "B", armour(both(half), y0, y1, 0.5, 0.9) & round_side & round_plan, False)

    tier("rear_top", [(0, 235.6), (2.4, 235.4), (2.9, 231.4), (0, 231.4)], -1.0, 8.2)
    groove("rear_top", [rect(0, 233.5, 3.0, 2.2)], 0.5, "back")
    tier("rear_mid", [(0, 232.0), (5.8, 231.6), (8.2, 229.4), (8.4, 226.2), (0, 226.2)], 1.5, 8.0)
    groove("rear_mid", [rect(k * 3.5, 228.9, .55, 5.6) for k in (1, -1)] + [rect(k * 5.8, 229.6, 2.6, .4) for k in (1, -1)],
           0.7, "back")
    plate("rear_mid_panel", "rear_mid", "B", [(-2.8, 226.5), (2.8, 226.5), (2.8, 230.4), (1.9, 231.4), (-1.9, 231.4), (-2.8, 230.4)],
          0.9, "back", False)
    tier("rear_low", [(0, 225.7), (8.6, 225.7), (8.2, 221.6), (6.6, 220.6), (0, 220.6)], 1.0, 8.4)
    groove("rear_low", [rect(k * 3.6, 223.2, .55, 5.4) for k in (1, -1)] + [rect(0, 224.4, 6.6, .45)], 0.7, "back")
    groove("rear_low", [rect(k * 6.6, 223.0, .5, .5, 45) for k in (1, -1)], 0.5, "back")
    add("rear_lamp", "A", box(-2.4, 2.4, 3.0, 7.8, 219.0, 220.9, 0.4), False)

    add("rear_shell", "B", carve(None, G([(651, 83), (665, 80.5), (677, 91), (683.5, 104), (674, 111), (667, 101), (654, 96)]),
                                 [(5.2, -1.0), (9.2, 0.2), (8.0, 4.4), (5.8, 7.9), (4.8, 7.9)]), True)
    groove("rear_shell", [line((sy(656), sz(90)), (sy(676), sz(101)), .45)], 0.45, "outer")
    add("rear_cheek", "B", carve(None, G([(666, 121), (678, 117.5), (684, 134), (671, 139), (664, 130)]),
                                 [(4.2, 2.0), (8.7, 2.4), (7.4, 5.8), (4.6, 7.9)]), True)


# ---------------------------------------------------------------- neck: octagonal collar, throat blocks, rams
def neck():
    add("neck", "K", box(-4.2, 4.2, -5.4, 4.6, 209.6, 216.2, 1.0), False)
    add("throat", "K", carve(Fs([(382.2, 160), (399, 160), (396, 176), (382.2, 178)]), G([(614, 158), (668, 150), (670, 164), (628, 176), (616, 172)])), False)
    for i, z in enumerate((211.2, 214.2)):
        add(f"neck_ring{i}", "G", loft_y([(-6.0, both([(0, z - .5), (3.4, z - .5), (3.4, z + .5), (0, z + .5)])),
                                          (5.6, both([(0, z - .5), (3.4, z - .5), (3.4, z + .5), (0, z + .5)]))]), False)
    add("neck_collar", "K", prism_x(octagon(0.2, 216.0, 5.6, 2.2), -6.4, 6.4), False)
