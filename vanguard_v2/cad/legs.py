"""
V2 legs, feet and shin wheels (pelvis and hips live in waist.py).

Front outlines are traced from reference_v16/02_robot_normal_and_armored.webp. The side, rear and foot layout
follows the turnaround sheet .user_uploaded/media_1795869620183_7d300f4a.jpg (side wheels, red fender, calf lamps).
"""
import math

from build123d import Box, Location, scale

import kit
import skeleton as sk
import truckform
import spec

from kit import (M, Z, X, S, CX, add, armour, disc, groove, inlay, line, loft_y, octagon, pair, plate, profile, px, rect, rod,
                 single, sym, side_px, prism_y)


def L_(poly):
    return px(poly, "leg")


def lx(v):
    return X(v, "leg")


def P_(poly):
    return px(poly, "pelvis")


def pl(pts):
    return [(u * S, Z(y)) for u, y in pts]


WHEEL_OFFSET = 16.4          # wheel mid-plane, square to the leg axis (the same for both wheels)
WHEEL_BACK = 25.0            # axle position behind the leg: far enough that the calf clears the road in truck mode


def seam(pts, w=0.65):
    q = L_(pts)
    return [line(a, b, w) for a, b in zip(q, q[1:])]


def studs(pts, size=1.0):
    return [rect(lx(u), Z(v), size, size, 45) for u, v in pts]


def yz(y0, y1, py0, py1):
    return [(y0, Z(py1)), (y1, Z(py1)), (y1, Z(py0)), (y0, Z(py0))]


def lamp_inlay(name, parent, poly, face="front", depth=1.6, bed=True):
    """A lamp seated in a dark bed, cut straight into the parent so it follows the surface."""
    q = poly if face in ("outer", "inner") else L_(poly)
    if bed:
        cx = sum(a for a, _ in q) / len(q)
        cz = sum(b for _, b in q) / len(q)
        wide = [(cx + (a - cx) * 1.3, cz + (b - cz) * 1.22) for a, b in q]
        inlay(f"{name}_bed", parent, "K", wide, wide, depth, 0.6, face)
        inlay(name, f"{name}_bed", "L", q, q, max(depth - 0.65, 0.7), 0.2, face)
    else:
        inlay(name, parent, "L", q, q, depth, 0.35, face)


def legs():
    pair("thigh", "W", "leg", [(343, 371), (379, 361), (408, 452), (394, 473), (362, 467), (340, 397)], -19, 18, 5, 5)
    profile("thigh", [(.14, 0), (.88, 0), (1, .45), (.86, 1), (.14, 1), (0, .6)])
    plate("thigh_plate_hi", "thigh", "W", L_([(351, 378), (374, 371), (386, 406), (361, 415)]), 2.2)
    plate("thigh_plate_lo", "thigh", "W", L_([(363, 420), (388, 411), (398, 442), (374, 450)]), 2.2)
    plate("thigh_latch", "thigh_plate_hi", "G", L_([(365, 396), (379, 392), (381, 399), (367, 403)]), 0.9)
    plate("thigh_cap", "thigh_plate_lo", "W", L_([(368, 424), (385, 418), (391, 436), (374, 442)]), 1.1)
    groove("thigh_plate_hi", seam([(357, 385), (373, 380), (381, 402)]) + studs([(356, 380), (372, 376), (364, 410), (382, 403)]), 1.0)
    groove("thigh_cap", seam([(372, 436), (389, 430)], .8) + studs([(371, 426), (383, 421)]), 0.9)
    groove("thigh", seam([(346, 380), (362, 452), (372, 462)]) + seam([(390, 372), (405, 440)]) + studs([(345, 372), (400, 458)]), 1.3)
    plate("thigh_side", "thigh", "W", side_px([(-11, 386), (9, 386), (8, 440), (-10, 442)]), 2.0, "outer")
    plate("thigh_side_bay", "thigh_side", "K", side_px([(-4, 394), (3, 394), (3, 430), (-4, 431)]), 0.8, "outer")
    plate("thigh_rear", "thigh", "W", L_([(354, 384), (377, 376), (399, 444), (374, 452)]), 2.0, "back")
    groove("thigh_rear", [rect(lx(377), Z(y), 13, 1.1, 18) for y in (402, 414, 426)], 1.2, "back")
    plate("thigh_rear_hi", "thigh_rear", "W", L_([(357.5, 386.5), (374, 380), (380, 397), (363.5, 403.5)]), 1.5, "back")
    plate("thigh_rear_vent", "thigh_rear_hi", "K", L_([(362, 389), (372.5, 385), (376, 395), (365.5, 399)]), 0.8, "back")
    for i, d in enumerate((0.0, 4.6)):
        plate(f"thigh_rear_slat{i}", "thigh_rear_vent", "G", L_([(363 + d * .35, 390 + d), (373 + d * .35, 386.2 + d),
                                                               (373.8 + d * .35, 388.4 + d), (363.8 + d * .35, 392.2 + d)]),
              0.7, "back")
    plate("thigh_rear_lo", "thigh_rear", "W", L_([(370, 428), (389, 421), (396, 441), (377, 448)]), 1.6, "back")
    groove("thigh_rear_lo", seam([(374, 433), (391, 427)], .8) + studs([(373, 431), (387, 425), (393, 439), (379, 444)]), 1.0,
           "back")
    groove("thigh", seam([(349, 382), (366, 446)], .9) + seam([(386, 376), (403, 440)], .9) + studs([(347, 378), (398, 448)]),
           1.4, "back")
    # hydraulic: both eyes sit on the thigh, so it never crosses the knee or hip
    back_y = M["thigh_rear"][1].bounding_box().max.Y
    top, bot = (lx(366), back_y + 0.4, Z(404)), (lx(380), back_y + 0.4, Z(432))
    mid = tuple(a + (b - a) * 0.45 for a, b in zip(top, bot))
    add("thigh_ram", "G", rod(top, bot, 1.5), True)
    add("thigh_ram_sleeve", "K", rod(top, mid, 2.3), True)
    for nm, at in (("hi", top), ("lo", bot)):
        add(f"thigh_ram_eye_{nm}", "G", disc((at[0], at[1] - 0.9, at[2]), (0, 1, 0), 2.7, 3.4, ring=False), True)
    plate("thigh_inner", "thigh", "W", side_px([(-12, 392), (10, 394), (9, 436), (-10, 440)]), 1.8, "inner")
    plate("thigh_inner_bay", "thigh_inner", "K", side_px([(-5, 400), (4, 400), (4, 428), (-5, 430)]), 0.8, "inner")
    for i, y in enumerate((405, 412)):
        plate(f"thigh_inner_rib{i}", "thigh_inner_bay", "G", side_px([(-4, y), (3, y), (3, y + 4), (-4, y + 4)]), 1.0, "inner")
    # blue knee section of the updated design, wrapping the lower thigh above the shin
    plate("thigh_knee_blue", "thigh", "B", L_([(362.5, 449), (399, 440), (409, 453), (396, 472), (368, 468)]), 2.4)
    groove("thigh_knee_blue", [line((lx(371), Z(458)), (lx(397), Z(451.5)), .8)], 1.2)

    pair("knee_back", "K", "leg", [(361, 444), (421, 439), (427, 501), (367, 506)], -13, 18, 3, 3)
    # rear knee guard: grey frame, white cap with a ribbed relief slot below it
    plate("thigh_kneeguard", "knee_back", "G", L_([(368, 450), (414, 446), (419, 495), (374, 499)]), 1.6, "back")
    plate("thigh_kneecap_rear", "thigh_kneeguard", "W", L_([(374, 453.5), (409, 450.5), (411, 468), (377, 471)]), 1.4, "back")
    groove("thigh_kneecap_rear", seam([(380, 462), (406, 459.5)], .8) + studs([(378, 456), (406, 454)]), 1.0, "back")
    groove("thigh_kneeguard", [line((lx(380), Z(y)), (lx(410), Z(y - 2.6)), 1.3) for y in (477, 484, 491)] +
           studs([(373, 452), (413, 449), (377, 495), (415, 492)]), 1.2, "back")
    inward = tuple(-v for v in sk.LEG_HINGE)
    add("knee_disc", "G", disc(sk.offset(sk.KNEE_AUTHOR, sk.LEG_HINGE, 9.0), sk.LEG_HINGE, 11.0, 6.0, ring=True), True)
    add("knee_disc_in", "G", disc(sk.offset(sk.KNEE_AUTHOR, sk.LEG_HINGE, -9.4), inward, 10.0, 5.0, ring=True), True)

    pair("knee_cap", "W", "leg", [(371, 437), (410, 430), (429, 470), (425, 502), (405, 529), (383, 531), (372, 505),
                                  (363, 469)], -37, -9, 6.5, 2)
    profile("knee_cap", [(.34, 0), (1, .1), (1, .9), (.62, 1), (.18, .86), (0, .54), (.1, .2)])
    knee_bay = L_([(370, 443), (399, 438), (413, 494), (384, 500)])
    inlay("knee_bay", "knee_cap", "K", knee_bay, knee_bay, 2.0, 1.3, "front")
    plate("knee_rail_in", "knee_cap", "W", L_([(359.5, 449), (369.5, 442), (383.5, 498), (396, 512), (391, 519), (378.5, 509),
                                                 (367, 488), (361, 465)]), 2.4)
    plate("knee_rail_out", "knee_cap", "W", L_([(399.5, 438), (409, 436.5), (421, 461), (422.5, 497), (414.5, 505), (412.5, 494)]), 2.4)
    groove("knee_rail_in", seam([(364, 455), (377, 497)], .55) + studs([(364, 450), (386, 508)]), 1.0)
    groove("knee_rail_out", seam([(406, 443), (418, 462), (419, 492)], .55) + studs([(403, 441), (417, 498)]), 1.0)
    for i, (box, y_front) in enumerate((([(372.5, 443.5), (397, 439.5), (401, 459), (376.5, 463.5)], -39.6),
                                         ([(377.5, 467.5), (403.5, 462.5), (411.5, 491), (385, 496)], -40.0))):
        pair(f"knee_box{i}", "B", "leg", box, y_front, (-32.6, -35.4)[i], 1.5, 0.2)
        (a, b), (c, d), (e, f), (g, h) = box
        groove(f"knee_box{i}", [line((lx(a + 4), Z(b + (h - b) * k)), (lx(c - 3), Z(d + (f - d) * k)), 1.3) for k in (.36, .68)], 1.4)
    plate("knee_jaw", "knee_cap", "W", L_([(380, 501.5), (413.5, 494.5), (421.5, 517), (401, 529.5), (387, 527), (381.5, 514)]), 2.0)
    plate("knee_jaw_lamp", "knee_jaw", "L", L_([(391, 507), (409, 503.5), (410, 511), (393, 515)]), 0.9)
    groove("knee_jaw", seam([(385, 519), (415, 513)], .7) + studs([(384, 505), (412, 500)]), 0.9)

    # inner side: blue lamp pod; outer side: pod carrying two slim lamps
    pair("knee_tab_in", "B", "leg", [(344.5, 478), (362, 470), (372, 500), (354.5, 507)], -31, 4, 2.6, 2.5)
    plate("knee_tab_in_bed", "knee_tab_in", "K", L_([(348, 480.5), (359.5, 475.5), (367.5, 497), (356, 501.5)]), 0.8)
    plate("knee_tab_in_lamp", "knee_tab_in_bed", "L", L_([(351, 481.5), (358, 478.5), (364.5, 495.5), (357.5, 498.5)]), 0.7)
    pair("knee_tab", "B", "leg", [(414, 455.5), (438, 448), (450, 478), (427, 486)], -28, 9, 3, 3)
    for nm, poly in (("a", [(418.5, 458), (424, 456.5), (431, 475), (425.5, 477)]),
                     ("b", [(431.5, 453), (437.5, 451.5), (445.5, 472), (439.5, 474)])):
        plate(f"knee_tab_bed_{nm}", "knee_tab", "K", L_(poly), 1.0)
        cx_ = sum(u for u, _ in poly) / 4
        cy_ = sum(v for _, v in poly) / 4
        plate(f"knee_tab_lamp_{nm}", f"knee_tab_bed_{nm}", "L",
              L_([(cx_ + (u - cx_) * .62, cy_ + (v - cy_) * .82) for u, v in poly]), 0.8)

    # ---------------------------------------------------------- shin: deep sculpted hull + layered front armour
    pair("shin_core", "B", "leg", [(338, 494), (444, 489), (469, 567), (452, 579), (491, 690), (480, 710), (412, 716),
                                   (395, 650), (360, 561), (343, 526)], -32, 20, 6.5, 6)
    profile("shin_core", [(.09, 0), (.9, 0), (.99, .18), (.9, .5), (.82, .86), (.66, 1), (.18, 1), (.02, .83), (0, .46),
                          (.12, .28)])
    groove("shin_core", [line((lx(352), Z(528)), (lx(380), Z(580)), .9), line((lx(380), Z(580)), (lx(404), Z(652)), .9),
                         line((lx(447), Z(582)), (lx(476), Z(688)), .9), line((lx(402), Z(690)), (lx(478), Z(686)), .9)], 1.2)
    plate("shin_chest", "shin_core", "B", L_([(357, 504), (441, 499), (457, 561), (431, 572), (387, 574), (366, 547)]), 3.0)
    plate("shin_chest_brow", "shin_chest", "B", L_([(368, 508), (432, 503), (440, 524), (420, 528), (410, 519), (390, 521), (378, 531)]), 1.6)
    groove("shin_chest", [line((lx(372), Z(556)), (lx(392), Z(563)), .8), line((lx(433), Z(558)), (lx(450), Z(550)), .8)], 1.0)
    plate("shin_collar", "shin_chest", "B", L_([(386.5, 527), (430, 520.5), (436, 553), (394, 560)]), 1.7)
    plate("shin_status_bed", "shin_collar", "K", L_([(392.5, 532), (425, 527), (429, 547), (398, 552)]), 0.9)
    plate("shin_status", "shin_status_bed", "L", L_([(398.5, 536.5), (421, 533), (422.5, 541), (400.5, 544.5)]), 0.9)
    groove("shin_collar", studs([(390, 530), (426, 524), (397, 555), (432, 549)]), 1.0)
    groove("shin_chest", seam([(362, 512), (384, 508), (392, 524)]) + seam([(438, 505), (451, 556), (437, 566)]) +
           studs([(366, 508), (437, 503), (371, 543), (452, 551)]), 1.2)
    plate("shin_spine", "shin_core", "B", L_([(388, 574), (454, 566), (488, 688), (467, 705), (424, 707)]), 2.8)
    plate("shin_spine_lower", "shin_spine", "B", L_([(420, 646), (468, 638), (482, 686), (464, 699), (430, 701)]), 1.8)
    groove("shin_spine_lower", [rect(lx(452), Z(y), 11, 1.1, 12) for y in (668, 679)], 1.2)
    plate("shin_channel", "shin_spine", "K", L_([(397, 573), (431, 567), (448, 640), (418, 647)]), 0.6)
    for i, y in enumerate((579, 594, 609)):
        pair(f"shin_bar{i}", "L", "leg", [(404 + i * 3.2, y), (427 + i * 3.2, y - 4), (430 + i * 3.2, y + 7), (407 + i * 3.2, y + 11)],
             -39.2, -31, 1.5, 0.3)
    pair("shin_channel_rail_in", "B", "leg", [(392, 573), (399, 572), (420, 646), (413, 648)], -39.0, -30, 1.6, 0.4)
    pair("shin_channel_rail_out", "B", "leg", [(431, 566), (439, 565), (457, 637), (449, 640)], -39.0, -30, 1.6, 0.4)
    for i, y in enumerate((624.5, 634)):
        plate(f"shin_lowrib{i}", "shin_channel", "G", L_([(417.5 + i * 3, y), (441 + i * 3, y - 4), (442.5 + i * 3, y + 1),
                                                         (419 + i * 3, y + 5)]), 1.0)
    plate("shin_rail", "shin_spine", "B", L_([(442.5, 569), (453, 567.5), (484.5, 682), (475.5, 686), (459, 641)]), 1.7)
    groove("shin_rail", seam([(450, 580), (474, 668)], .55) + studs([(447, 573), (479, 678)]), 1.1)
    plate("shin_handle0", "shin_spine_lower", "B", L_([(440, 650), (462, 646), (464, 653), (442, 657)]), 1.0)
    plate("shin_handle1", "shin_spine_lower", "B", L_([(446, 683), (471, 679), (473, 687), (448, 691)]), 1.0)
    groove("shin_core", seam([(342, 500), (368, 497)]) + seam([(364, 560), (396, 566), (404, 586)]) +
           studs([(344, 506), (440, 495), (400, 640), (430, 702), (478, 700)]), 1.6)

    # updated design: two lit prongs rising beside each knee and a white V framing the shin
    for nm, poly, lamp in (("out", [(404, 484), (409.5, 441), (417, 437.5), (420, 484)], [(410.5, 450), (414, 448), (415.5, 474), (412, 475)]),
                           ("in", [(352, 498), (356, 457), (363.5, 453), (368, 497)], [(357, 466), (360.5, 464), (362.5, 488), (359, 489)])):
        pair(f"shin_prong_{nm}", "G", "leg", poly, -42.5, -34.5, 1.8, 1.2)
        plate(f"shin_prong_{nm}_bed", f"shin_prong_{nm}", "K", L_(lamp), 0.9)
        plate(f"shin_prong_{nm}_lamp", f"shin_prong_{nm}_bed", "L",
              L_([(lamp[0][0] + .9, lamp[0][1] + 2), (lamp[1][0] - .7, lamp[1][1] + 2.4), (lamp[2][0] - .9, lamp[2][1] - 2),
                  (lamp[3][0] + .8, lamp[3][1] - 1.8)]), 0.7)
        pair(f"shin_prong_{nm}_foot", "K", "leg", [(poly[0][0], poly[0][1] - 4), (poly[3][0], poly[3][1] - 4),
                                                   (poly[3][0], poly[3][1] + 14), (poly[0][0], poly[0][1] + 14)], -36.0, -27.0,
             1.0, 1.0)
    plate("shin_vee_in", "shin_chest", "W", L_([(358.5, 507), (372, 505.5), (390, 541), (385, 562), (371, 546)]), 2.6)
    plate("shin_vee_out", "shin_chest", "W", L_([(437, 500.5), (450, 499), (446, 537), (430, 563), (436, 538)]), 2.6)
    groove("shin_vee_in", seam([(366, 512), (382, 544)], .7), 1.0)
    groove("shin_vee_out", seam([(443, 506), (438, 540)], .7), 1.0)

    # outer side, ahead of the wheels
    plate("shin_side_hi", "shin_core", "B", side_px([(-24, 506), (-9, 502), (-8, 566), (-24, 548)]), 2.4, "outer")
    pair("shin_bumper", "K", "leg", [(335.5, 527), (346.5, 523), (354, 566), (343.5, 571)], -28, -2, 2.0, 2.0)
    groove("shin_bumper", seam([(340, 540), (350, 536)], .8) + seam([(343, 553), (353, 549)], .8), 1.0)

    pair("shin_inner", "W", "leg", [(344, 530), (361, 531), (389, 633), (412, 693), (414, 715), (386, 722), (360, 627),
                                    (345, 548)], -29, 22, 4, 4)
    profile("shin_inner", [(.1, .06), (.4, 0), (.9, .1), (1, .5), (.86, 1), (.15, 1), (0, .78), (0, .34)])
    plate("shin_inner_plate", "shin_inner", "W", L_([(349, 540), (359, 540), (385, 633), (405, 690), (394, 694), (364, 624), (350, 552)]), 2.0)
    groove("shin_inner_plate", [line((lx(356), Z(588)), (lx(375), Z(584)), .8), line((lx(375), Z(650)), (lx(393), Z(645)), .8)], 1.0)
    # inner face: break the broad white surface into layered plates, a dark mechanical trough and pistons
    groove("shin_inner", [line((-25, Z(560)), (14, Z(578)), 1.0), line((-24, Z(612)), (18, Z(606)), 1.0),
                          line((-6, Z(580)), (-6, Z(700)), 1.0), line((-22, Z(660)), (16, Z(676)), 1.0)], 1.4, "inner")
    plate("shin_inner_trough", "shin_inner", "K", side_px([(-2, 586), (14, 592), (15, 668), (0, 678)]), 0.9, "inner")
    for i, y in enumerate((600, 614, 628, 642)):
        plate(f"shin_inner_rib{i}", "shin_inner_trough", "G", side_px([(0, y), (13, y + 2), (13, y + 7), (0, y + 5)]), 1.1, "inner")
    plate("shin_inner_armor_hi", "shin_inner", "B", side_px([(-24, 546), (6, 552), (10, 578), (-8, 586), (-24, 574)]), 2.0, "inner")
    plate("shin_inner_armor_lo", "shin_inner", "W", side_px([(-23, 620), (-9, 622), (-9, 668), (-20, 662)]), 2.0, "inner")
    plate("shin_inner_lamp_side", "shin_inner_armor_lo", "L", side_px([(-18, 630), (-13, 631), (-13, 654), (-18, 652)]), 0.9, "inner")
    pair("shin_inner_block", "W", "leg", [(385, 667), (408, 663), (418, 706), (394, 714)], -37, -6, 4, 3)
    plate("shin_inner_lamp", "shin_inner_block", "L", L_([(391, 674), (397, 673), (402, 694), (396, 695)]), 1.0)

    pair("shin_outer", "A", "leg", [(458, 583), (482, 578), (513, 690), (499, 715), (484, 709), (461, 626)], -26, -4.5, 3.4, 2.4)
    profile("shin_outer", [(.12, .05), (.34, 0), (1, .04), (1, .96), (.5, 1), (.08, .85), (0, .35)])
    plate("shin_outer_plate", "shin_outer", "A", L_([(466, 592), (480, 590), (505, 685), (495, 700), (487, 696), (467, 628)]), 2.0)
    groove("shin_outer_plate", seam([(472, 600), (497, 682)], .7) + studs([(471, 596), (496, 692), (476, 640)]), 1.2)
    plate("fender", "shin_outer", "A", [(-21.5, Z(603)), (-9.5, Z(598)), (-8.5, Z(688)), (-15, Z(700)), (-20.5, Z(676))], 2.4, "outer")
    for i, (a, b) in enumerate(((610, 630), (658, 678))):
        plate(f"fender_lamp{i}", "fender", "L", [(-17.5, Z(b)), (-12.5, Z(b - 2)), (-12.5, Z(a - 2)), (-17.5, Z(a))], 0.9, "outer")
    groove("fender", [line((-21.5, Z(644)), (-8.5, Z(640)), .8)], 1.2, "outer")

    # calf: rear shell with a lamp above and below a ribbed intake panel
    pair("calf", "B", "leg", [(370, 509), (429, 507), (464, 640), (454, 692), (418, 697), (384, 600)], 8, 35, 2, 7)
    profile("calf", [(0, 0), (.7, 0), (1, .14), (1, .86), (.68, 1), (0, 1)])
    lamp_inlay("calf_lamp_hi", "calf", [(399, 537), (421, 534.5), (427, 556), (405, 558.5)], "back", 1.8)
    lamp_inlay("calf_lamp_lo", "calf", [(427, 640), (446, 637.5), (451, 668), (432, 670.5)], "back", 1.8)
    plate("calf_panel", "calf", "B", L_([(398, 566), (431, 563), (447, 626), (416, 630)]), 2.0, "back")
    for i in range(6):
        y = 570 + i * 9.4
        plate(f"calf_rib{i}", "calf_panel", "B", L_([(400 + i * 2.7, y), (430.5 + i * 2.5, y - 3), (431.5 + i * 2.5, y + 1.6),
                                                    (401 + i * 2.7, y + 4.6)]), 1.1, "back")
    groove("calf", [seg for pts in ([(378, 514), (392, 590), (420, 690)], [(424, 512), (440, 566), (460, 640)]) for seg in seam(pts, .8)]
           + seam([(396, 528), (429, 525)], .8) + seam([(420, 682), (452, 678)], .8) + studs([(383, 520), (423, 519), (428, 684), (449, 682)]),
           1.6, "back")

    # ankle
    pair("ankle", "K", "leg", [(427, 699), (479, 695), (484, 749), (431, 753)], -14, 17, 3, 3)
    inward = tuple(-v for v in sk.LEG_HINGE)
    add("ankle_disc", "G", disc(sk.offset(sk.ANKLE, sk.LEG_HINGE, 8.8), sk.LEG_HINGE, 8.8, 5.0, ring=True), True)
    add("ankle_disc_in", "G", disc(sk.offset(sk.ANKLE, sk.LEG_HINGE, -8.8), inward, 8.0, 4.0, ring=True), True)
    for name, poly in (("ankle_guard", [(416, 719), (449, 711), (452, 742), (413, 752)]),
                       ("ankle_guard_outer", [(469, 710), (498, 714), (516, 746), (473, 745)])):
        pair(name, "W", "leg", poly, -38, -7, 5, 3)
        profile(name, [(.3, 0), (1, 0), (1, 1), (.42, 1), (0, .55), (.05, .15)])
    plate("ankle_guard_plate", "ankle_guard", "W", L_([(422, 722), (444, 716), (446, 737), (420, 744)]), 1.7)
    plate("ankle_guard_outer_plate", "ankle_guard_outer", "W", L_([(476, 715), (494, 718), (508, 740), (478, 739)]), 1.7)
    single_slot = L_([(451, 722), (468, 721), (470, 744), (452, 745)])
    add("ankle_strap", "G", armour(single_slot, -34, -12, 2.5, 2), True)


# ---------------------------------------------------------------- feet: stepped toe, black sole, heel block
def _foot_loft(sections, z_lo=None, bevel=0.2):
    """sections [(y, px_left, px_right, py_top)] -> hexagonal cross-sections lofted front to back."""
    st = []
    for y, x0, x1, top in sections:
        a, b = lx(x0), lx(x1)
        h = Z(top)
        lo = 0.0 if z_lo is None else z_lo
        mid = lo + (h - lo) * 0.52
        st.append((y, [(a + (b - a) * 0.03, lo), (b - (b - a) * 0.03, lo), (b, mid), (b - (b - a) * bevel, h),
                       (a + (b - a) * bevel, h), (a, mid)]))
    return loft_y(st)


def feet():
    sole = _foot_loft([(-45, 414, 508, 797), (-30, 398, 531, 792), (-8, 403, 523, 790), (14, 412, 510, 790),
                       (33, 422, 497, 793)], bevel=0.04)
    add("foot_sole", "K", sole, True)
    add("foot_instep", "K", _foot_loft([(-24, 410, 518, 766), (-8, 408, 520, 745), (12, 415, 508, 743), (27, 425, 494, 764)], z_lo=Z(791)), True)
    add("toe_front", "B", _foot_loft([(-47, 419, 503, 786), (-34, 404, 527, 770), (-22, 405, 526, 763)], z_lo=Z(793), bevel=0.14), True)
    add("toe_deck", "B", _foot_loft([(-40, 430, 498, 772), (-26, 424, 506, 752), (-14, 426, 504, 748)], z_lo=Z(775)), True)
    plate("toe_deck_plate", "toe_deck", "B", [(lx(436), -36), (lx(490), -36), (lx(494), -19), (lx(432), -19)], 1.7, "top")
    add("toe_ridge", "W", _foot_loft([(-35, 449, 478, 761), (-24, 447, 482, 743), (6, 448, 480, 738), (14, 449, 478, 746)], z_lo=Z(766), bevel=0.16), True)
    groove("toe_ridge", [rect((lx(447) + lx(482)) / 2, y, 14, 1.2) for y in (-18, -8, 2)], 1.4, "top")
    pair("toe_lamp_bed", "K", "leg", [(449, 774), (483, 773), (488, 797), (453, 798)], -48.6, -42, 0.8, 0.3)
    pair("toe_lamp", "L", "leg", [(453, 778), (479, 777), (482, 794), (456, 795)], -49.8, -46, 0.8, 0.3)
    groove("toe_lamp", [line((lx(451), Z(v)), (lx(485), Z(v - .8)), .85) for v in (782.0, 786.6, 791.0)], 1.4)
    for name, x0, x1 in (("toe_claw_in", 404, 430), ("toe_claw_out", 505, 534)):
        add(name, "B", _foot_loft([(-48, x0 + 5, x1 - 5, 791), (-36, x0, x1, 775), (-20, x0 + 2, x1 - 2, 773)], z_lo=Z(799), bevel=0.18), True)
    plate("foot_side_plate", "foot_instep", "K", [(-14, Z(786)), (14, Z(786)), (10, Z(756)), (-10, Z(756))], 1.8, "outer")
    add("heel", "K", _foot_loft([(18, 430, 490, 758), (30, 427, 492, 762), (39, 436, 484, 781)], z_lo=Z(800), bevel=0.18), True)
    add("foot_pivot_out", "G", disc((lx(511), 6, Z(767)), (1, 0, 0), 8.4, 3.6, ring=True), True)
    add("foot_pivot_in", "G", disc((lx(407), 6, Z(769)), (-1, 0, 0), 7.4, 3.4, ring=True), True)
    add("foot_pivot_rear", "G", disc((lx(500), 27, Z(780)), (1, 0, 0), 4.6, 3.0, ring=True), True)

    # split the toe into prongs with deep dark gaps, then lay the white straps over the outer prongs
    gaps = [[(lx(u) - .75, -52), (lx(u) + .75, -52), (lx(u) + .75, -21), (lx(u) - .75, -21)] for u in (437.5, 492.5)]
    groove("toe_front", gaps, 5.0, "top")
    groove("toe_deck", gaps, 3.2, "top")
    for nm, (u0, u1, v0, v1) in (("in", (424.5, 435, 421.5, 434.5)), ("out", (495.5, 507, 496.5, 509.5))):
        plate(f"toe_strap_{nm}", "toe_front", "W", [(lx(u0 + 5), -42.5), (lx(u1 + 4), -42.5), (lx(v1), -23.5), (lx(v0), -23.5)],
              1.8, "top")
        groove(f"toe_strap_{nm}", [rect(lx((u0 + u1) / 2 + 2.5), y, 6.0, .8) for y in (-36, -29)], 1.0, "top")
    plate("heel_cap", "heel", "G", [(lx(446), 23), (lx(478), 23), (lx(474), 36), (lx(450), 36)], 1.6, "top")
    plate("heel_bumper", "heel", "G", L_([(446, 770), (478, 770), (476, 789), (448, 789)]), 1.5, "back")
    plate("heel_lamp_bed", "heel_bumper", "K", L_([(452, 774), (472, 774), (471, 782), (453, 782)]), 0.8, "back")
    plate("heel_lamp", "heel_lamp_bed", "L", L_([(455, 776), (469, 776), (468.5, 780), (455.5, 780)]), 0.7, "back")
    groove("heel_bumper", studs([(449, 772.5), (475, 772.5), (450.5, 786), (473.5, 786)]), 0.9, "back")
    for i, (u0, u1) in enumerate(((432, 452), (468, 488))):
        well = Box((lx(u1) - lx(u0)), 9.0, 2.8).moved(Location(((lx(u0) + lx(u1)) / 2, 4.0 + 0.0, 0.0)))
        M["foot_sole"][1] = M["foot_sole"][1] - well
        lamp = Box((lx(u1) - lx(u0)) - 1.6, 7.4, 0.9).moved(Location(((lx(u0) + lx(u1)) / 2, 4.0, 0.95)))
        add(f"foot_taillamp{i}", "A" if i else "L", lamp, True)
    for face in ("outer", "inner"):
        groove("foot_sole", [[(y - .7, -1.0), (y + .7, -1.0), (y + .7, 3.6), (y - .7, 3.6)] for y in (-34, -23, -12, -1, 10, 21)],
               1.4, face)



# ---------------------------------------------------------------- wheels
def wheel(i, centre, lean=sk.LEG_LEAN, names=("tyre", "hub")):
    """THE TRUCK'S WHEEL (truckform.wheel_parts, 46 mm at print size): the robot wears the same six wheels the truck
    drives on.  The outward face is +X."""
    for name, colour, solid in zip((f"{names[0]}{i}", f"{names[1]}{i}", f"{names[1]}{i}cap"), ("K", "G", "G"),
                                   truckform.wheel_parts(spec.WHEEL_R, spec.WHEEL_W)):
        solid = scale(solid, by=1.0 / kit.K, about=(0, 0, 0))                    # print size -> design units
        add(name, colour, sk.add_lean(solid, (0, 0, 0), lean).moved(Location(centre)), True)


def build():
    kit.WARP = (sk.leg_warp, sk.leg_warp_z)
    legs()
    kit.WARP = None
    feet()
    wells, centres = [], []
    for i, py in enumerate((522, 676)):                       # axles far enough apart for the 46 mm tyres
        on = sk.on_leg(Z(py))
        cos_ = sk.LEG_HINGE[0]
        x, z = sk.leg_warp(on[0] + WHEEL_OFFSET / cos_, Z(py))
        wheel(i, (x, WHEEL_BACK, z))
        centres.append((x, z))
        radius, half = (spec.WHEEL_R + 0.8) / kit.K, (spec.WHEEL_W / 2 + 0.8) / kit.K
        wells.append(sk.add_lean(rod((-half, 0, 0), (half, 0, 0), radius), (0, 0, 0), sk.LEG_LEAN).moved(Location((x, WHEEL_BACK, z))))
    for well in wells:                                         # clearance pocket round each tyre
        M["shin_core"][1] = kit.keep(M["shin_core"][1] - well)
    for i, (x, z) in enumerate(centres):                        # each wheel runs on a stub axle held by a trailing arm
        inner = -(spec.WHEEL_W / 2) / kit.K
        elbow = (inner - 3.4, 0.0, 0.0)
        axle = rod((inner + 0.4, 0, 0), elbow, 3.6)
        arm = rod(elbow, (inner - 3.4, 6.0 - WHEEL_BACK, 0.0), 3.4)
        for nm, solid in ((f"shin_axle{i}", axle), (f"shin_axlearm{i}", arm)):
            add(nm, "K", sk.add_lean(solid, (0, 0, 0), sk.LEG_LEAN).moved(Location((x, WHEEL_BACK, z))), True)
