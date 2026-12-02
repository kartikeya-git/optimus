"""V2 waist: rotation ring, pelvis, codpiece, hip armour and hip joints
(WAIST / HIP JOINT panel of reference_v16/08_torso_shoulder_waist_mechanical.webp)."""
import skeleton as sk
from kit import (M, Z, X, S, add, armour, disc, groove, inlay, line, octagon, pair, plate, prism_z, profile, px, rect, rod,
                 single, side_px)


def P_(poly):
    return px(poly, "pelvis")


def pl(pts):
    return [(u * S, Z(y)) for u, y in pts]


def pelvis():
    single("pelvis_core", "K", [(0, 322), (50, 324), (66, 346), (52, 378), (20, 392), (0, 394)], -18, 20, 4, 5)
    single("pelvis_rear", "B", [(0, 326), (34, 328), (46, 352), (24, 382), (0, 386)], 14, 29, 2, 5)
    plate("pelvis_rear_plate", "pelvis_rear", "B", pl([(-24, 333), (24, 333), (30, 352), (14, 370), (-14, 370), (-30, 352)]), 1.8, "back", False)
    plate("pelvis_rear_lamp", "pelvis_rear_plate", "L", pl([(-12, 342), (12, 342), (10, 349), (-10, 349)]), 1.0, "back", False)

    pair("rear_skirt", "B", "pelvis", [(312, 336), (345, 332), (364, 356), (357, 380), (338, 392), (314, 372)], 23.0, 33.0,
         1.2, 2.8)
    profile("rear_skirt", [(0, .08), (.5, 0), (1, .22), (1, .86), (.72, 1), (0, 1)])
    plate("rear_skirt_panel", "rear_skirt", "B", P_([(317, 341), (341, 338), (356, 357), (350, 374), (336, 382), (319, 368)]),
          1.4, "back")
    plate("rear_skirt_vent", "rear_skirt_panel", "K", P_([(322, 362), (343, 359), (342, 372), (327, 374)]), 0.8, "back")
    for i, y in enumerate((363.5, 368)):
        plate(f"rear_skirt_slat{i}", "rear_skirt_vent", "G", P_([(324, y), (341, y - 2), (341, y), (324.5, y + 2)]), 0.7, "back")
    plate("rear_skirt_lamp_bed", "rear_skirt_panel", "K", P_([(323, 345), (340, 343), (344, 350), (325, 352)]), 0.8, "back")
    plate("rear_skirt_lamp", "rear_skirt_lamp_bed", "L", P_([(326, 346.5), (338.5, 345), (341, 348.8), (327, 350.3)]), 0.7,
          "back")
    groove("rear_skirt", [line((X(344, "pelvis"), Z(333)), (X(362, "pelvis"), Z(357)), .8),
                          rect(X(316, "pelvis"), Z(338), .9, .9, 45), rect(X(358, "pelvis"), Z(375), .9, .9, 45)], 1.3, "back")

    single("rear_spine_block", "G", [(0, 328), (7, 328), (8.5, 372), (5, 384), (0, 385)], 25.0, 35.0, 1.0, 2.0)
    groove("rear_spine_block", [rect(0, Z(y), 4.4, 1.2) for y in (337, 345, 353, 361, 369)], 1.4, "back")
    single("rear_tail", "W", [(0, 381), (10, 379), (8, 395), (3, 399), (0, 399)], 18.0, 28.5, 1.0, 2.2)
    plate("rear_tail_lamp_bed", "rear_tail", "K", pl([(-5, 385), (5, 385), (4, 392), (-4, 392)]), 0.8, "back", False)
    plate("rear_tail_lamp", "rear_tail_lamp_bed", "L", pl([(-3.2, 386.8), (3.2, 386.8), (2.6, 390.2), (-2.6, 390.2)]), 0.7,
          "back", False)

    single("codpiece", "W", [(0, 328), (18, 328), (25, 340), (21, 386), (11, 401), (0, 402)], -34, -12, 5, 2)
    profile("codpiece", [(.18, 0), (1, .08), (1, 1), (.26, 1), (0, .74), (0, .36)])
    plate("cod_plate_hi", "codpiece", "W", pl([(-15, 331), (15, 331), (19, 342), (13, 358), (-13, 358), (-19, 342)]), 1.9, "front", False)
    plate("cod_bay_hi", "cod_plate_hi", "K", pl([(-12, 335), (12, 335), (11, 348), (-11, 348)]), 0.7, "front", False)
    plate("cod_lamp_hi", "cod_bay_hi", "L", pl([(-9, 338), (9, 338), (8.4, 345), (-8.4, 345)]), 0.9, "front", False)
    plate("cod_plate_lo", "codpiece", "W", pl([(-13, 363), (13, 363), (10, 390), (4, 397), (-4, 397), (-10, 390)]), 1.9, "front", False)
    plate("cod_lamp_lo", "cod_plate_lo", "L", pl([(-8, 373), (8, 373), (7, 381), (-7, 381)]), 1.0, "front", False)
    groove("codpiece", [rect(0, Z(361), 20, .9)], 1.0)
    groove("codpiece", [rect(u * S, Z(y), .9, .9, 45) for u, y in ((-19, 343), (19, 343), (-16, 368), (16, 368))], 1.6)
    keel_plan = [(-9.6, -12), (-9.6, -30.4), (-3.4, -35.8), (3.4, -35.8), (9.6, -30.4), (9.6, -12)]
    for nm in ("codpiece", "cod_plate_hi", "cod_bay_hi", "cod_lamp_hi", "cod_plate_lo", "cod_lamp_lo"):
        M[nm][1] = M[nm][1] & prism_z(keel_plan, 100, 200)

    pair("hip_front", "B", "pelvis", [(332, 336), (371, 332), (382, 353), (371, 361), (336, 376), (331, 362)], -31, -9, 4.5, 2)
    plate("hip_front_plate", "hip_front", "B", P_([(335, 339), (368, 336), (376, 351), (340, 366)]), 1.9)
    plate("hip_bay", "hip_front_plate", "K", P_([(342, 341), (364, 339), (366, 348), (344, 351)]), 0.7)
    plate("hip_lamp", "hip_bay", "L", P_([(345, 343), (361, 341), (362, 346), (346, 348)]), 0.9)
    groove("hip_front", [line((X(333, "pelvis"), Z(366)), (X(374, "pelvis"), Z(354)), .8)], 1.0)

    pair("hip_side", "B", "pelvis", [(372, 334), (398, 331), (412, 362), (422, 410), (414, 423), (394, 391), (372, 358)], -21, 22, 4, 4)
    profile("hip_side", [(.1, .1), (.4, 0), (.8, .12), (1, .6), (.84, 1), (.14, 1), (0, .55)])
    plate("hip_side_plate", "hip_side", "B", side_px([(-13, 341), (12, 339), (14, 376), (0, 396), (-12, 372)]), 2.2, "outer")
    plate("hip_side_vent", "hip_side_plate", "K", side_px([(-7, 354), (7, 353), (7, 374), (-7, 375)]), 0.8, "outer")
    for i, y in enumerate((357, 363, 369)):
        plate(f"hip_side_slat{i}", "hip_side_vent", "G", side_px([(-6, y), (6, y - .5), (6, y + 2.4), (-6, y + 2.9)]), 0.9, "outer")
    plate("hip_side_front", "hip_side", "B", P_([(384, 340), (397, 338), (408, 366), (415, 404), (406, 396), (390, 362)]), 1.8)
    plate("hip_side_lamp", "hip_side_front", "L", P_([(398, 355), (403, 354), (411, 386), (406, 388)]), 0.9)

    for nm, (u, y) in enumerate(((339, 342.5), (366, 338.5), (371, 351), (342, 362))):
        plate(f"hip_screw{nm}", "hip_front_plate", "G", [(X(u, "pelvis") + a, Z(y) + b) for a, b in octagon(0, 0, 0.8)], 0.7)

    # long pointed skirt blades of the updated design, hung off the side skirts in front of the thighs
    pair("skirt_blade", "B", "pelvis", [(383, 372), (402, 368), (420, 406), (424, 452), (408, 428), (390, 400)], -27.0, -19.5,
         2.4, 1.4)
    plate("skirt_blade_edge", "skirt_blade", "W", P_([(398, 372), (403, 372), (419, 406), (422, 441), (416, 424), (413, 406)]), 1.3)
    lamp = P_([(393, 382), (397.5, 381), (410, 408), (406, 410)])
    plate("skirt_blade_bed", "skirt_blade", "K", lamp, 0.8)
    plate("skirt_blade_lamp", "skirt_blade_bed", "L", P_([(394.8, 384.5), (396.6, 384), (408.4, 406.6), (406.8, 407.4)]), 0.7)
    block_ = armour(P_([(376, 366), (392, 364), (396, 378), (381, 381)]), -26.0, -12.0, 1.2, 1.2)
    add("skirt_blade_mount", "K", block_, True)

    # hip joint: ball-and-hinge drum with a light ring, tucked under a dark cover so no bare joint shows
    hx_, hz_ = sk.HIP[0], sk.HIP[2]
    add("hip_ball", "G", disc((hx_, -3, hz_), (0, -1, 0), 11.0, 22.0, ring=False), True)

    def face_ring(y, depth, r_out, r_in):
        return disc((hx_, y, hz_), (0, -1, 0), r_out, depth, ring=False) - disc((hx_, y, hz_), (0, -1, 0), r_in, depth + 1, ring=False)

    add("hip_collar", "G", face_ring(-14.5, 1.0, 9.6, 7.6), True)
    add("hip_glow", "L", face_ring(-14.3, 0.6, 7.6, 6.7), True)
    add("hip_cap", "K", disc((hx_, -14.6, hz_), (0, -1, 0), 4.4, 1.2, ring=True), True)
    add("hip_cover", "K", armour([(11.5, hz_ + 5.0), (28.5, hz_ + 7.0), (28.0, 165.5), (13.0, 166.0)], -17.0, 10.0, 2.6, 2.0)
        - M["pelvis_core"][1], True)
    groove("hip_cover", [rect(20.5, 161.5, 12.0, .9, 8), rect(20.5, 158.6, 12.0, .9, 8)], 1.1)
    add("hip_axle", "K", rod((X(325, "pelvis"), 2, Z(368)), (X(384, "pelvis"), 2, Z(372)), 8.0), True)


def waist_ring():
    """Stacked 360-degree rotation ring between abdomen and pelvis."""
    def tier(name, col, rx, ry, z0, z1):
        add(name, col, prism_z(octagon(0, 0.5, rx, ry, n=16), z0, z1), False)

    tier("waist_cap", "K", 13.2, 13.6, 175.4, 177.4)
    tier("waist_drum", "G", 15.8, 16.4, 170.2, 175.6)
    groove("waist_drum", [rect(x, 172.9, .8, 4.2) for x in (-9.4, -3.2, 3.2, 9.4)] + [rect(0, 174.4, 23.0, .7)], 1.0)
    tier("waist_flange", "K", 19.4, 20.8, 168.2, 170.4)
    tier("waist_flange_lip", "G", 18.6, 20.0, 170.2, 171.2)
    tier("waist_base", "G", 16.8, 20.4, 165.2, 168.6)
    for i, (x0, x1) in enumerate(((-9.4, -4.6), (-2.8, 2.8), (4.6, 9.4))):
        lamp = [(x0, 166.2), (x1, 166.2), (x1, 167.6), (x0, 167.6)]
        inlay(f"waist_lamp{i}", "waist_base", "L", lamp, lamp, 1.0, 0.25, "front", False)


def build():
    waist_ring()
    pelvis()
