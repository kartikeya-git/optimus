"""
THE TRUCK, traced from reference_v18 (01 five views, 02 front + top).  Units: print mm.
+X viewer's right, -Y front (bumper at y = 0), +Z up from the road.  Pieces with pair=True are authored on +X.

Outlines are typed in the pixel coordinates of the gridded crops made with render/gridcrop.py, so they can be
checked against the drawing:  SIDE = crop (190,565) x2.4 of image 01,  FRONT = crop (60,60) x1.6 of image 02.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import (Axis, Box, BuildLine, BuildPart, BuildSketch, Circle, Cylinder, Line, Location, Locations, Mode,
                       Plane, Polyline, TangentArc, Vector, chamfer, make_face, mirror, revolve, sweep)

import kit  # noqa: E402
from kit import add, carve, disc, groove, inlay, mirror_x, plate, prism_x, prism_y, prism_z, rect, rod  # noqa: E402

REACH = (-10.0, 345.0, 72.0, -2.0, 175.0)
WHEEL_R, WHEEL_W = 23.0, 17.0
FRONT_AXLE = (74.3, 23.0)                    # (y, z)
REAR_AXLES = ((230.5, 23.4), (285.0, 23.4))
TRACK_OUT = 63.4                             # outer face of every tyre


def sy(dx):
    return 0.2 * dx - 4.32


def sz(dy):
    return 145.44 - 0.2 * dy


def fx(dx):
    return 0.13986 * (dx - 512.0)


def fz(dy):
    return 0.1374 * (1120.0 - dy)


def S(pts):
    return [(sy(a), sz(b)) for a, b in pts]


def F(pts):
    return [(fx(a), fz(b)) for a, b in pts]


def FR(pts):
    """Outline traced on the LEFT half of the front view, returned for the +X side."""
    return mirror_x(F(pts))


def C(front=None, side=None, plan=None):
    return carve(front, side, plan, reach=REACH)


def box(x0, x1, y0, y1, z0, z1, c=0.8):
    """Chamfered block."""
    with BuildPart() as bp:
        with Locations(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)):
            Box(x1 - x0, y1 - y0, z1 - z0)
        if c > 0:
            chamfer(bp.edges(), min(c, 0.45 * min(x1 - x0, y1 - y0, z1 - z0)))
    return bp.part


def cyl(c, axis, r, h, c_=0.5):
    with BuildPart() as bp:
        with Locations(Plane(origin=c, z_dir=Vector(*axis).normalized())):
            Cylinder(r, h)
        if c_ > 0:
            chamfer(bp.edges(), min(c_, r * 0.4, h * 0.4))
    return bp.part


def slats(name, parent, outline_fn, zs, h, depth=0.8, face="front"):
    groove(parent, [outline_fn(z, h) for z in zs], depth=depth, face=face)


# ------------------------------------------------------------------------------------------------ nose
def grille():
    outer = F([(336, 612), (392, 572), (632, 572), (690, 612), (668, 852), (640, 893), (384, 893), (356, 852)])
    inner = F([(392, 646), (420, 627), (605, 627), (634, 646), (634, 836), (608, 858), (418, 858), (392, 836)])
    side = S([(52, 372), (84, 352), (135, 348), (135, 570), (60, 570), (52, 540)])
    frame = C(outer, side) - prism_y(inner, -10, 16.5)
    add("grl_frame", "W", frame, False)
    groove("grl_frame", [kit.line(*F([a, b]), 0.7) for a, b in (((512, 574), (512, 624)), ((340, 612), (392, 646)),
                                                                ((690, 612), (634, 646)), ((384, 893), (418, 858)),
                                                                ((640, 893), (608, 858)))], depth=0.6)
    add("grl_back", "K", prism_y(inner, 12.0, 24.0), False)
    groove("grl_back", [F([(394, y), (632, y), (632, y + 5), (394, y + 5)]) for y in range(652, 850, 22)], depth=0.8)
    for i, y in enumerate((668, 724, 782, 836)):              # chrome slats standing proud of the black mesh
        bar = carve(F([(396, y), (410, y - 5), (614, y - 5), (630, y), (630, y + 17), (396, y + 17)]),
                    [(6.4, fz(y + 20)), (8.2, fz(y - 8)), (12.4, fz(y - 8)), (12.4, fz(y + 20))], reach=REACH)
        add(f"grl_slat{i}", "G", bar, False)
        groove(f"grl_slat{i}", [F([(396, y + 6), (630, y + 6), (630, y + 9), (396, y + 9)])], depth=0.5)
    for i, dx in enumerate((372, 652)):
        for j, y in enumerate((655, 760, 840)):
            add(f"grl_bolt{i}{j}", "G", cyl((fx(dx), 5.9, fz(y)), (0, -1, 0), 0.9, 1.0), False)
    badge = F([(442, 545), (470, 530), (556, 530), (584, 545), (562, 592), (464, 592)])
    add("grl_badge", "W", carve(badge, [(3.8, fz(600)), (3.8, fz(548)), (9.0, fz(528)), (17.0, fz(528)), (17.0, fz(600))], reach=REACH), False)
    inlay("grl_badge_bed", "grl_badge", "K", F([(473, 562), (551, 562), (551, 585), (473, 585)]),
          F([(473, 562), (551, 562), (551, 585), (473, 585)]), depth=1.3)
    add("grl_badge_lamp", "L", box(fx(481), fx(543), 3.7, 5.4, fz(581), fz(566), 0.4), False)


def headlights():
    face = FR([(150, 692), (163, 682), (332, 682), (346, 700), (346, 815), (332, 832), (163, 832), (150, 818)])
    side = S([(82, 440), (110, 424), (205, 424), (205, 532), (95, 532), (82, 520)])
    plan = [(fx(512) + 22.0, -5), (51.5, -5), (51.5, 17.0), (46.0, 40), (22.0, 40)]
    add("hdl_box", "A", C(face, side, plan), True)
    groove("hdl_box", [kit.line(*FR([a, b]), 0.6) for a, b in (((150, 706), (188, 706)), ((332, 700), (346, 700)),
                                                               ((150, 808), (188, 808)))], depth=0.5)
    bed = FR([(171, 722), (186, 712), (322, 712), (330, 722), (330, 800), (322, 810), (186, 810), (171, 800)])
    inlay("hdl_bed", "hdl_box", "K", bed, bed, depth=2.2, setback=1.2)
    for k, (a, b) in enumerate(((174, 190), (200, 256), (263, 319))):
        lens = FR([(a, 734), (a + 6, 728), (b - 6, 728), (b, 734), (b, 794), (b - 6, 800), (a + 6, 800), (a, 794)])
        inlay(f"hdl_lamp{k}", "hdl_bed", "L", lens, lens, depth=0.85, setback=0.1)
        if f"hdl_lamp{k}" in kit.M:
            groove(f"hdl_lamp{k}", [FR([(a, 764), (b, 764), (b, 770), (a, 770)])], depth=0.4)
    for k, y in enumerate((703, 823)):                          # proud lips over and under the lamps
        add(f"hdl_lip{k}", "G", box(26.0, 47.0, sy(84) - 1.0, sy(84) + 1.6, fz(y + 4), fz(y - 4), 0.35), True)
    brow = C(FR([(150, 690), (186, 628), (205, 594), (292, 590), (318, 612), (340, 686), (330, 692), (160, 692)]),
             S([(128, 470), (150, 428), (190, 392), (300, 368), (420, 366), (432, 430), (205, 445), (205, 492), (128, 492)]),
             [(20.0, -5), (50.0, -5), (50.0, 40), (44.0, 90), (20.0, 90)])
    add("hdl_brow", "A", brow, True)
    groove("hdl_brow", [FR([(180, 637), (330, 637), (330, 641), (180, 641)])], depth=0.6)
    lamp = FR([(218, 654), (276, 654), (270, 668), (224, 668)])
    inlay("hdl_brow_lamp", "hdl_brow", "L", lamp, lamp, depth=1.2, setback=0.2)
    groove("hdl_brow", [S([(a, 372), (a + 3, 372), (a - 24, 445), (a - 27, 445)]) for a in (330, 392)], depth=0.6, face="outer")


def hood():
    front = F([(236, 660), (254, 560), (300, 528), (430, 515), (594, 515), (724, 528), (770, 560), (788, 660), (700, 690), (324, 690)])
    side = S([(100, 366), (150, 340), (215, 322), (330, 306), (436, 298), (452, 306), (452, 470), (300, 470), (230, 520), (135, 470), (100, 420)])
    plan = [(-25.5, 12), (-18.0, 14), (18.0, 14), (25.5, 12), (30.0, 18), (40.0, 52), (40.0, 100), (-40.0, 100), (-40.0, 52), (-30.0, 18)]
    shell = C(front, side, plan) - prism_y(F([(336, 612), (392, 572), (632, 572), (690, 612), (668, 852), (640, 893), (384, 893), (356, 852)]), -10, 24.2)
    add("hood_shell", "A", shell, False)
    stripe = [(-6.4, sy(150)), (6.4, sy(150)), (6.4, sy(420)), (-6.4, sy(420))]
    inlay("hood_stripe", "hood_shell", "B", stripe, stripe, depth=1.2, setback=0.15, face="top")
    for k, sgn in enumerate((1, -1)):
        flash = [(sgn * 7.4, sy(140)), (sgn * 21.0, sy(150)), (sgn * 19.0, sy(235)), (sgn * 7.4, sy(235))]
        flash = flash if sgn > 0 else list(reversed(flash))
        inlay(f"hood_flash{k}", "hood_shell", "W", flash, flash, depth=1.1, setback=0.15, face="top")
    lines = []
    for sgn in (1, -1):
        lines += [kit.line((sgn * 7.0, sy(150)), (sgn * 7.0, sy(430)), 0.6), kit.line((sgn * 22.5, sy(150)), (sgn * 30.0, sy(432)), 0.7),
                  kit.line((sgn * 22.5, sy(300)), (sgn * 33.0, sy(306)), 0.6)]
    groove("hood_shell", lines, depth=0.6, face="top")
    for face in ("outer", "inner"):
        groove("hood_shell", [S([(150, 392), (415, 352), (416, 356), (151, 396)]), S([(318, 322), (321, 322), (314, 365), (311, 365)])],
               depth=0.6, face=face)
    for k, y in enumerate((300, 330, 360)):                    # hood-side louvres, both sides
        groove("hood_shell", [S([(a, 384 - k * 0), (a + 5, 384), (a - 5, 428), (a - 10, 428)]) for a in (y, )], depth=0.9, face="outer")
        groove("hood_shell", [S([(a, 384), (a + 5, 384), (a - 5, 428), (a - 10, 428)]) for a in (y, )], depth=0.9, face="inner")
    inner_fill = C(F([(300, 640), (724, 640), (724, 870), (300, 870)]), S([(150, 430), (440, 430), (440, 520), (300, 520), (230, 570), (150, 570)]),
                   [(-26, 24.3), (26, 24.3), (30, 100), (-30, 100)])
    add("hood_core", "K", inner_fill, False)


def bumper():
    mid = F([(386, 932), (638, 932), (652, 946), (652, 1040), (634, 1058), (390, 1058), (372, 1040), (372, 946)])
    add("bmp_mid", "W", C(mid, S([(30, 600), (60, 560), (190, 560), (190, 668), (60, 668), (30, 646)])), False)
    groove("bmp_mid", [F([(398, 962), (626, 962), (626, 966), (398, 966)])] + [kit.line(*F([(a, 940), (a, 1030)]), 0.6) for a in (440, 584)], depth=0.6)
    add("bmp_chin", "G", C(F([(392, 1040), (632, 1040), (618, 1072), (406, 1072)]), S([(36, 640), (190, 640), (190, 690), (70, 690)])), False)
    pod = FR([(182, 880), (200, 862), (336, 862), (392, 910), (392, 1040), (356, 1072), (192, 1072), (182, 1060)])
    pod_side = S([(24, 596), (38, 572), (84, 552), (240, 552), (244, 640), (210, 690), (62, 690), (30, 680), (24, 668)])
    pod_plan = [(15.0, 0.0), (40.0, 0.0), (47.0, 4.0), (47.0, 50.0), (15.0, 50.0)]
    add("bmp_pod", "W", C(pod, pod_side, pod_plan), True)
    cave = FR([(196, 916), (318, 916), (344, 944), (344, 975), (196, 975)])
    inlay("bmp_pod_cave", "bmp_pod", "G", cave, cave, depth=3.0, setback=2.0)
    bed = FR([(188, 986), (336, 986), (344, 996), (344, 1060), (332, 1070), (196, 1070), (188, 1060)])
    inlay("bmp_lampbed", "bmp_pod", "A", bed, bed, depth=1.8, setback=0.2)
    for k, y in enumerate((996, 1034)):
        lens = FR([(204, y), (322, y), (322, y + 24), (204, y + 24)])
        inlay(f"bmp_lamp{k}", "bmp_lampbed", "L", lens, lens, depth=1.4, setback=0.15)
    groove("bmp_pod", [kit.line(*FR([a, b]), 0.6) for a, b in (((212, 884), (326, 884)), ((340, 890), (380, 925)), ((380, 945), (380, 1030)))], depth=0.6)
    wing = FR([(72, 884), (98, 866), (186, 862), (186, 1062), (96, 1056), (72, 1030)])
    wing_side = S([(55, 590), (96, 558), (240, 552), (240, 668), (120, 690), (55, 658)])
    wing_plan = [(46.6, 1.0), (52.0, 4.0), (61.5, 14.0), (61.5, 50.0), (46.6, 50.0)]
    add("bmp_wing", "W", C(wing, wing_side, wing_plan), True)
    vent = FR([(104, 902), (152, 898), (152, 988), (104, 984)])
    inlay("bmp_vent", "bmp_wing", "K", vent, vent, depth=2.0, setback=1.0)
    groove("bmp_vent", [FR([(104, y), (152, y), (152, y + 6), (104, y + 6)]) for y in (916, 936, 956)], depth=0.7)
    marker = FR([(104, 1008), (152, 1014), (152, 1032), (104, 1026)])
    inlay("bmp_marker", "bmp_wing", "L", marker, marker, depth=1.2, setback=0.15)
    groove("bmp_wing", [S([(120, 560), (123, 560), (123, 600), (150, 600), (150, 603), (120, 603)]),
                        S([(80, 624), (200, 620), (200, 623), (80, 627)])], depth=0.6, face="outer")
    add("bmp_beam", "K", box(-46, 46, 20, 40, 8.5, 33, 1.2), False)


def front_fenders():
    arch = S([(232, 522), (298, 440), (487, 440), (590, 522), (592, 690), (538, 690), (536, 574), (466, 498), (322, 498),
              (272, 556), (258, 598), (258, 668), (232, 668)])
    plan = [(40.0, 40.0), (57.0, 40.0), (62.6, 52.0), (62.6, 96.0), (55.0, 120.0), (40.0, 120.0)]
    add("ffen_arch", "W", C(None, arch, plan), True)
    groove("ffen_arch", [S(p) for p in ([(250, 520), (307, 452), (310, 455), (254, 523)], [(307, 452), (478, 452), (478, 456), (307, 456)],
                                        [(478, 452), (577, 530), (575, 533), (475, 456)], [(560, 560), (563, 560), (563, 680), (560, 680)],
                                        [(384, 441), (387, 441), (387, 497), (384, 497)])], depth=0.6, face="outer")
    liner = S([(266, 556), (322, 492), (468, 492), (540, 566), (540, 590), (466, 514), (326, 514), (272, 580)])
    add("ffen_liner", "K", C(None, liner, [(36.0, 40), (52.0, 40), (52.0, 120), (36.0, 120)]), True)
    skirt = S([(205, 445), (330, 368), (440, 366), (440, 440), (298, 440), (232, 522), (205, 522)])
    add("ffen_top", "A", C(None, skirt, [(34.0, 38), (50.0, 38), (50.0, 90), (44.0, 100), (34.0, 100)]) - C(None, arch, plan), True)
    groove("ffen_top", [S([(232, 470), (330, 400), (420, 398), (420, 401), (331, 403), (234, 473)])], depth=0.6, face="outer")


# ------------------------------------------------------------------------------------------------ cab
CAB_SIDE = [(398, 316), (446, 240), (402, 232), (412, 212), (470, 196), (640, 190), (668, 212), (672, 500), (540, 500), (520, 476),
            (432, 440), (398, 440)]


def cab():
    front = F([(246, 560), (272, 396), (300, 352), (334, 342), (690, 342), (724, 352), (752, 396), (778, 560), (700, 690), (324, 690)])
    shell = C(front, S(CAB_SIDE), [(-38.5, 60), (38.5, 60), (40.0, 90), (40.0, 150), (-40.0, 150), (-38.5, 90)])
    add("cab_shell", "A", shell, False)
    for k, sgn in enumerate((1, -1)):                           # two black panes with the red centre post between them
        pane = F([(298, 408), (500, 408), (500, 520), (292, 522)])
        pane = pane if sgn < 0 else mirror_x(pane)
        inlay(f"cab_glass{k}", "cab_shell", "K", pane, pane, depth=1.4, setback=0.45)
        wiper = kit.line(*F([(330, 506), (440, 520)]), 0.9)
        wiper = wiper if sgn < 0 else mirror_x(wiper)
        plate(f"cab_wiper{k}", "cab_glass" + str(k), "G", wiper, 0.7)
    for face, tag in (("outer", "R"), ("inner", "L")):
        window = S([(473, 246), (614, 242), (616, 318), (446, 320)])
        inlay(f"cab_window{tag}", "cab_shell", "K", window, window, depth=1.6, setback=0.55, face=face, pair_=False)
        band = S([(432, 374), (668, 370), (668, 438), (566, 440), (542, 428), (432, 436)])
        inlay(f"cab_band{tag}", "cab_shell", "B", band, band, depth=1.0, setback=0.15, face=face, pair_=False)
        groove("cab_shell", [S(p) for p in ([(428, 322), (432, 322), (432, 486), (428, 486)], [(626, 236), (630, 236), (630, 486), (626, 486)],
                                            [(428, 484), (630, 484), (630, 488), (428, 488)], [(438, 226), (626, 220), (626, 224), (438, 230)],
                                            [(650, 214), (654, 214), (654, 496), (650, 496)])], depth=0.7, face=face)
    for sgn, tag in ((1, "R"), (-1, "L")):
        add(f"cab_handle{tag}", "G", box(sgn * 37.4 - 1.6, sgn * 37.4 + 1.6, sy(582), sy(620), sz(362), sz(350), 0.4), False)
    # mirrors on stalks
    add("cab_mirror", "G", C(FR([(190, 420), (240, 418), (246, 432), (246, 515), (232, 526), (190, 522), (184, 500), (184, 436)]),
                             S([(478, 256), (492, 248), (510, 252), (510, 322), (496, 330), (478, 322)])), True)
    groove("cab_mirror", [FR([(196, 440), (236, 440), (236, 444), (196, 444)]), FR([(196, 496), (236, 496), (236, 500), (196, 500)])], depth=0.5)
    for k, y in enumerate((441, 521)):
        add(f"cab_mirror_arm{k}", "K", rod((fx(1024 - 246), sy(494), fz(y)), (37.0, sy(497), fz(y) - 2), 1.0), True)
    add("cab_visor", "A", C(F([(280, 366), (300, 342), (724, 342), (744, 366), (736, 398), (288, 398)]),
                            S([(401, 232), (412, 210), (446, 204), (452, 232)])), False)
    groove("cab_visor", [F([(300, 374), (724, 374), (724, 378), (300, 378)])], depth=0.5)


def roof():
    add("roof_deck", "A", C(F([(316, 346), (334, 330), (690, 330), (708, 346), (700, 356), (324, 356)]),
                            S([(444, 202), (470, 188), (590, 186), (612, 200), (612, 212), (446, 214)])), False)
    for k, (dx, top, bot, half) in enumerate(((343, 331, 354, 26), (437, 313, 350, 28), (511, 311, 350, 27), (586, 313, 350, 28), (683, 331, 354, 26))):
        yfront = sy(446) if k in (0, 4) else sy(466)
        base = F([(dx - half, bot), (dx - half + 6, top + 4), (dx + half - 6, top + 4), (dx + half, bot)])
        add(f"roof_lampbase{k}", "A", carve(base, [(yfront, fz(bot)), (yfront + 1.0, fz(top)), (yfront + 9.0, fz(top)), (yfront + 10.0, fz(bot))], reach=REACH), False)
        lens = F([(dx - half + 8, top + 12), (dx + half - 8, top + 12), (dx + half - 8, bot - 6), (dx - half + 8, bot - 6)])
        inlay(f"roof_lamp{k}", f"roof_lampbase{k}", "L", lens, lens, depth=1.4, setback=0.1)
    hump_front = F([(368, 348), (384, 292), (424, 284), (426, 262), (600, 262), (602, 284), (642, 292), (658, 348)])
    hump_side = S([(560, 192), (590, 168), (604, 146), (640, 130), (780, 132), (800, 170), (806, 300), (806, 470), (668, 470), (668, 212)])
    add("roof_hump", "A", C(hump_front, hump_side, [(-24.0, 105), (24.0, 105), (24.0, 160), (-24.0, 160)]), False)
    groove("roof_hump", [S([(606, 158), (776, 144), (776, 148), (606, 162)])], depth=0.6, face="outer")
    groove("roof_hump", [S([(606, 158), (776, 144), (776, 148), (606, 162)])], depth=0.6, face="inner")
    hatch = [(-11.0, sy(655)), (11.0, sy(655)), (11.0, sy(745)), (-11.0, sy(745))]
    inlay("roof_hatch_bed", "roof_hump", "K", hatch, hatch, depth=1.4, setback=1.0, face="top")
    add("roof_hatch", "W", box(-9.6, 9.6, sy(660), sy(740), sz(150), sz(128) + 1.2, 1.2), False)
    groove("roof_hatch", [[(-8.2, sy(698)), (8.2, sy(698)), (8.2, sy(702)), (-8.2, sy(702))]], depth=0.6, face="top")
    add("roof_vent", "K", box(-17.0, 17.0, sy(803), sy(814), sz(300), sz(214), 0.8), False)
    groove("roof_vent", [rect(0.0, sz(y), 30.0, 1.4) for y in range(228, 292, 14)], depth=0.9, face="back")
    wall_front = F([(262, 400), (300, 372), (724, 372), (762, 400), (762, 640), (262, 640)])
    add("cab_backwall", "A", C(wall_front, S([(668, 214), (790, 230), (803, 260), (803, 500), (668, 500)]), [(-28, 120), (28, 120), (28, 158), (-28, 158)]), False)
    groove("cab_backwall", [rect(s_ * 20.0, sz(360), 1.2, 38.0) for s_ in (1, -1)], depth=0.7, face="back")
    add("cab_backskirt", "B", box(-27.0, 27.0, sy(690), sy(812), sz(500), sz(404), 1.0), False)


def stacks():
    x, y0 = 43.4, sy(731)
    muffler = C(None, S([(690, 212), (700, 204), (796, 206), (800, 232), (800, 418), (786, 438), (704, 440), (690, 420)]),
                [(35.4, 128), (52.0, 128), (52.0, 160), (35.4, 160)])
    add("stk_muffler", "G", muffler, True)
    groove("stk_muffler", [S([(692, y), (798, y), (798, y + 4), (692, y + 4)]) for y in (232, 410)] +
           [S([(722, 236), (725, 236), (725, 408), (722, 408)])], depth=0.7, face="outer")
    slot = S([(748, 258), (758, 250), (776, 250), (785, 258), (785, 396), (776, 405), (758, 405), (748, 396)])
    inlay("stk_lampbed", "stk_muffler", "A", slot, slot, depth=1.6, setback=0.2, face="outer")
    lens = S([(755, 264), (778, 264), (778, 392), (755, 392)])
    inlay("stk_lamp", "stk_lampbed", "L", lens, lens, depth=1.2, setback=0.1, face="outer")
    add("stk_collar", "G", cyl((x, y0, sz(196)), (0, 0, 1), 8.4, 5.4, 0.8), True)
    add("stk_foot", "G", cyl((x - 1.0, y0 + 0.5, sz(456)), (0, 0, 1), 5.8, 9.0, 1.6), True)
    r_arc, bend = 12.0, math.radians(56)
    z1 = 117.0
    heading = Vector(-0.36, 0.933, 0.0).normalized()          # tips lean back and a little inward
    p0, p1 = Vector(x, y0, sz(196)), Vector(x, y0, z1)
    p2 = p1 + heading * (r_arc * (1 - math.cos(bend))) + Vector(0, 0, r_arc * math.sin(bend))
    length = 18.0
    tip_dir = heading * math.sin(bend) + Vector(0, 0, math.cos(bend))
    p3 = p2 + tip_dir * length
    with BuildPart() as pipe:
        with BuildLine() as path:
            a = Line(p0, p1)
            b = TangentArc(p1, p2, tangent=(0, 0, 1))
            Line(p2, p3)
        with BuildSketch(Plane(origin=p0, z_dir=(0, 0, 1))):
            Circle(5.4)
        sweep(path=path.wire())
    bore = cyl(tuple(Vector(*p3) - tip_dir * 3.0), tuple(tip_dir), 3.9, 8.0, 0.0)
    lip = cyl(tuple(Vector(*p3) - tip_dir * 2.2), tuple(tip_dir), 6.0, 4.4, 0.5) - bore
    add("stk_pipe", "G", pipe.part - bore - lip, True)
    add("stk_lip", "G", lip, True)
    add("stk_band", "W", cyl((x, y0, sz(182)), (0, 0, 1), 6.2, 1.8, 0.4) - cyl((x, y0, sz(182)), (0, 0, 1), 5.35, 3.0, 0.0), True)
    add("stk_bore", "K", cyl(tuple(Vector(*p3) - tip_dir * 6.4), tuple(tip_dir), 3.85, 1.2, 0.0), True)
    add("stk_bracket", "K", box(26.5, 38.0, y0 - 4, y0 + 4, sz(330), sz(300), 0.6), True)
    pod = box(51.6, 54.6, y0 - 7.0, y0 + 5.0, sz(404), sz(256), 1.0)
    add("stk_sidepod", "A", pod, True)
    glow = rect(53.3, (sz(404) + sz(256)) / 2, 1.5, sz(256) - sz(404) - 5.0)
    inlay("stk_sideglow", "stk_sidepod", "L", glow, glow, depth=1.2, setback=0.05)


# ------------------------------------------------------------------------------------------------ chassis
def side_boxes():
    step = S([(590, 510), (748, 510), (750, 672), (738, 686), (602, 686), (590, 650)])
    add("step_box", "A", C(None, step, [(36.0, 100), (60.5, 100), (60.5, 150), (36.0, 150)]), True)
    well = S([(604, 565), (734, 565), (734, 668), (604, 668)])
    inlay("step_well", "step_box", "K", well, well, depth=4.0, setback=2.6, face="outer")
    for k, y in enumerate((590, 618, 646)):
        add(f"step_tread{k}", "G", box(57.6, 60.2, sy(610), sy(728), sz(y + 5), sz(y - 3), 0.4), True)
    groove("step_box", [S([(596, 540), (744, 540), (744, 544), (596, 544)])], depth=0.6, face="outer")
    tank = S([(773, 516), (790, 510), (976, 510), (986, 528), (986, 668), (972, 682), (786, 682), (773, 668)])
    add("tank_box", "W", C(None, tank, [(33.0, 140), (56.0, 140), (59.0, 154), (59.0, 186), (56.0, 196), (33.0, 196)]), True)
    groove("tank_box", [S(p) for p in ([(806, 522), (960, 522), (960, 525), (806, 525)], [(806, 522), (809, 522), (809, 572), (806, 572)],
                                       [(806, 570), (960, 570), (960, 573), (806, 573)], [(957, 522), (960, 522), (960, 572), (957, 572)],
                                       [(776, 616), (984, 616), (984, 620), (776, 620)])], depth=0.7, face="outer")
    bed = S([(806, 632), (816, 626), (948, 626), (958, 634), (958, 666), (948, 674), (816, 674), (806, 666)])
    inlay("tank_lampbed", "tank_box", "A", bed, bed, depth=1.6, setback=0.2, face="outer")
    lens = S([(820, 640), (944, 640), (944, 662), (820, 662)])
    inlay("tank_lamp", "tank_lampbed", "L", lens, lens, depth=1.2, setback=0.1, face="outer")
    grate = [(35.0, sy(800)), (52.0, sy(800)), (52.0, sy(960)), (35.0, sy(960))]
    groove("tank_box", [[(35.0, sy(a)), (52.0, sy(a)), (52.0, sy(a + 9)), (35.0, sy(a + 9))] for a in range(806, 952, 20)], depth=0.8, face="top")
    add("tank_foot", "G", box(34.0, 52.0, sy(778), sy(975), sz(690), sz(678), 0.8), True)


def chassis():
    add("frame_rail", "K", box(13.0, 21.0, 40.0, 302.0, 15.0, 31.0, 1.2), True)
    groove("frame_rail", [S([(a, 645), (a + 14, 645), (a + 14, 668), (a, 668)]) for a in range(620, 1560, 62)], depth=1.2, face="outer")
    for k, y in enumerate((44.0, 116.0, 166.0, 205.0, 258.0, 298.0)):
        add(f"frame_cross{k}", "K", box(-13.2, 13.2, y - 3.5, y + 3.5, 17.0, 29.0, 1.0), False)
    add("frame_spine", "K", box(-9.0, 9.0, 100.0, 215.0, 28.0, 46.0, 2.0), False)
    add("frame_engine", "K", C(None, S([(430, 430), (700, 430), (760, 470), (760, 640), (430, 640)]),
                               [(-30.0, 80), (30.0, 80), (30.0, 150), (-30.0, 150)]), False)
    for k, y in enumerate((sy(850), sy(905))):
        add(f"frame_airtank{k}", "G", cyl((0.0, y, 46.0), (1, 0, 0), 4.6, 34.0, 1.2), False)
    add("frame_manifold", "K", C(F([(380, 700), (644, 700), (644, 800), (380, 800)]),
                                 S([(808, 432), (946, 436), (946, 482), (990, 482), (990, 512), (808, 512)]), None), False)
    groove("frame_manifold", [S([(a, 440), (a + 6, 440), (a + 6, 476), (a, 476)]) for a in (850, 878, 906)], depth=1.0, face="outer")
    add("frame_deck", "W", box(-12.0, 12.0, sy(1000), sy(1090), 46.0, 50.5, 1.2), False)
    groove("frame_deck", [[(-10.0, sy(a)), (10.0, sy(a)), (10.0, sy(a + 6)), (-10.0, sy(a + 6))] for a in (1022, 1044, 1066)] +
           [[(-0.5, sy(1004)), (0.5, sy(1004)), (0.5, sy(1086)), (-0.5, sy(1086))]], depth=0.8, face="top")
    add("frame_wingdeck", "W", box(13.0, 33.0, sy(975), sy(1075), 36.0, 44.0, 1.2), True)
    groove("frame_wingdeck", [[(16.0, sy(a)), (31.0, sy(a)), (31.0, sy(a + 7)), (16.0, sy(a + 7))] for a in (990, 1010, 1030, 1050)], depth=0.9, face="top")
    for k, (ay, az) in enumerate((FRONT_AXLE,) + REAR_AXLES):
        add(f"frame_axle{k}", "K", cyl((0.0, ay, az), (1, 0, 0), 3.6, 2 * (TRACK_OUT - WHEEL_W) + 6.0, 0.6), False)
        if k:
            add(f"frame_diff{k}", "K", cyl((0.0, ay, az), (0, 1, 0), 9.0, 13.0, 2.4), False)
    add("frame_hitch", "K", box(-16.0, 16.0, sy(1490), sy(1575), 20.0, 48.0, 2.0), False)
    add("frame_coupler", "W", box(-9.6, 9.6, sy(1560), sy(1590), 18.0, 36.0, 1.4) - box(-5.6, 5.6, sy(1550), sy(1600), 21.5, 32.5, 0.8), False)
    add("frame_coupler_core", "K", cyl((0.0, sy(1566), 27.0), (0, 1, 0), 4.6, 5.0, 0.8), False)
    add("frame_pillar", "K", box(16.1, 23.5, sy(1500), sy(1566), 22.0, 47.0, 1.2), True)
    for k, a in enumerate((1520, 1545)):
        add(f"frame_slotrail{k}", "G", box(-14.0, 14.0, sy(a), sy(a + 9), 47.5, 51.0, 0.8), False)


def rear_fenders():
    one = S([(990, 512), (1052, 432), (1080, 424), (1262, 424), (1298, 452), (1312, 500), (1292, 520), (1262, 494), (1228, 484),
             (1122, 484), (1078, 506), (1040, 566), (1040, 636), (990, 636)])
    two = S([(1314, 500), (1340, 458), (1368, 432), (1502, 432), (1560, 462), (1606, 506), (1612, 642), (1572, 642), (1570, 545),
             (1522, 488), (1380, 486), (1342, 508), (1322, 536)])
    for k, side in enumerate((one, two)):
        front = [(25.0, 20.0), (62.0, 20.0), (62.0, 51.0), (57.0, 62.0), (30.0, 62.0), (25.0, 55.0)]
        plan = [(25.0, sy(986)), (54.0, sy(986)), (62.0, sy(1060)), (62.0, sy(1560)), (56.0, sy(1616)), (25.0, sy(1616))]
        add(f"rfen_arch{k}", "B", C(front, side, plan), True)
    for k, (a, b, c, d) in enumerate(((1106, 1248, 440, 464),)):
        bed = S([(a - 6, c - 4), (b + 6, c - 4), (b + 6, d + 4), (a - 6, d + 4)])
        inlay(f"rfen_lampbed{k}", f"rfen_arch{k}", "K", bed, bed, depth=1.8, setback=0.9, face="outer")
        lens = S([(a, c), (b, c), (b, d), (a, d)])
        plate(f"rfen_lamp{k}", f"rfen_lampbed{k}", "L", lens, 0.7, face="outer")
        top = [(38.0, sy(a)), (50.0, sy(a)), (50.0, sy(b)), (38.0, sy(b))]
        inlay(f"rfen_toplampbed{k}", f"rfen_arch{k}", "A", top, top, depth=1.6, setback=0.25, face="top")
        glow = [(40.5, sy(a + 6)), (47.5, sy(a + 6)), (47.5, sy(b - 6)), (40.5, sy(b - 6))]
        inlay(f"rfen_toplamp{k}", f"rfen_toplampbed{k}", "L", glow, glow, depth=1.2, setback=0.1, face="top")
    slant = S([(1512, 452), (1528, 448), (1578, 486), (1572, 502), (1560, 500), (1510, 466)])
    inlay("rfen_cornerlamp", "rfen_arch1", "L", slant, slant, depth=1.4, setback=0.15, face="outer")
    for k in (0, 1):
        shift = 0 if k == 0 else 300
        groove(f"rfen_arch{k}", [S([(1062 + shift, 446), (1090 + shift, 436), (1240 + shift, 436), (1272 + shift, 458), (1268 + shift, 462),
                                    (1238 + shift, 440), (1092 + shift, 440), (1064 + shift, 450)])], depth=0.7, face="outer")
        groove(f"rfen_arch{k}", [[(27.0, sy(a + shift)), (60.0, sy(a + shift)), (60.0, sy(a + shift + 4)), (27.0, sy(a + shift + 4))]
                                 for a in (1086, 1262)], depth=0.6, face="top")
    for zz, tag in ((sz(640), "lo"),):
        add("rfen_side_step", "B", box(40.0, 61.0, sy(993), sy(1040), 9.0, 22.0, 1.2), True)
    lamp_frame = [(31.0, 36.0), (55.0, 36.0), (55.0, 50.5), (31.0, 50.5)]
    add("rfen_tail_frame", "A", prism_y(lamp_frame, sy(1609), sy(1624)), True)
    inlay("rfen_tail_bed", "rfen_tail_frame", "K", rect(43.0, 43.2, 21.0, 10.4), rect(43.0, 43.2, 21.0, 10.4), depth=1.8, setback=1.2, face="back")
    for k, (cx, col) in enumerate(((36.2, "L"), (43.0, "L"), (49.8, "A"))):
        add(f"rfen_tail{k}", col, box(cx - 2.8, cx + 2.8, sy(1618), sy(1625), 39.4, 47.0, 0.5), True)
    add("rfen_tail_panel", "B", box(29.0, 57.0, sy(1590), sy(1612), 20.0, 36.5, 1.0), True)
    groove("rfen_tail_panel", [rect(43.0, 28.0, 20.0, 9.0)], depth=0.5, face="back")
    add("rfen_flap", "G", box(44.0, 60.0, sy(1578), sy(1604), 6.0, 20.5, 0.8), True)


def fifth_wheel():
    yc, zc = sy(1258), 67.0
    with BuildPart() as bp:
        with Locations((0.0, yc, zc)):
            Cylinder(23.5, 6.0)
        chamfer(bp.edges(), 1.4)
    # kingpin socket: V mouth opening rearward, a 6.3 slot with two nibs (5.5) that the trailer pin clicks past
    mouth = prism_z([(-3.15, yc + 7.0), (-11.0, yc + 30.0), (11.0, yc + 30.0), (3.15, yc + 7.0)], 55, 80)
    slot = prism_z([(-3.15, yc), (-3.15, yc + 3.6), (-2.75, yc + 4.4), (-3.15, yc + 5.2), (-3.15, yc + 7.2), (3.15, yc + 7.2),
                    (3.15, yc + 5.2), (2.75, yc + 4.4), (3.15, yc + 3.6), (3.15, yc)], 55, 80)
    plate_ = bp.part - mouth - slot - cyl((0.0, yc, zc), (0, 0, 1), 3.15, 10.0, 0.0)
    add("fifth_plate", "K", plate_, False)
    ring = [kit.octagon(0.0, yc, 17.5, n=24), kit.octagon(0.0, yc, 16.4, n=24)]
    face = prism_z(ring[0], 60, 80) - prism_z(ring[1], 60, 80)
    shell = plate_ - plate_.moved(Location((0, 0, -0.9)))
    add("fifth_ring_cut", "G", shell & prism_z(kit.octagon(0.0, yc, 9.4, n=24), 60, 80) - prism_z(kit.octagon(0.0, yc, 7.8, n=24), 60, 80), False, min_vol=0.05)
    kit.M["fifth_plate"][1] = kit.keep(plate_ - (shell & face))
    base = box(-15.0, 15.0, yc - 15.0, yc + 15.0, 45.8, 64.0, 2.0)
    base = base - prism_z([(-4.75, yc - 4.9), (4.75, yc - 4.9), (4.75, yc + 20.0), (-4.75, yc + 20.0)], 61.7, 66.0)
    add("fifth_base", "K", base, False)
    add("fifth_foot", "K", box(-13.0, 13.0, yc - 26.0, yc + 22.0, 29.0, 46.0, 1.6), False)


# ------------------------------------------------------------------------------------------------ wheels
def wheel_parts(r=WHEEL_R, w=WHEEL_W):
    """One wheel at the origin, axle along X, outer face toward +X: (tyre, rim, hubcap)."""
    across = (0, 90, 0)
    face = w / 2
    with BuildPart() as t:
        Cylinder(r, w, rotation=across)
        chamfer(t.edges(), 3.0)
        for k in range(22):
            deg = k * 360 / 22
            for dx, turn in ((-w * 0.30, 0.0), (w * 0.30, 8.0)):
                a = math.radians(deg + turn)
                with Locations((dx, r * math.cos(a), r * math.sin(a))):
                    Box(w * 0.46, 2.2, 3.0, rotation=(deg + turn, 0, 0), mode=Mode.SUBTRACT)
        Cylinder(r + 1, 1.1, rotation=across, mode=Mode.SUBTRACT)
        Cylinder(r - 1.2, 1.3, rotation=across)
        with Locations((face, 0, 0)):
            Cylinder(r * 0.86, 1.0, rotation=across, mode=Mode.SUBTRACT)
            Cylinder(r * 0.80, 1.0, rotation=across)
        with Locations((face - 2.0, 0, 0)):
            Cylinder(r * 0.655, 6.4, rotation=across, mode=Mode.SUBTRACT)
    floor_x = face - 5.2
    with BuildPart() as rim:
        with Locations((floor_x + 2.2, 0, 0)):
            Cylinder(r * 0.658, 4.4, rotation=across)
        with Locations((floor_x + 4.4, 0, 0)):
            Cylinder(r * 0.575, 2.4, rotation=across, mode=Mode.SUBTRACT)
        with Locations((floor_x + 3.4, 0, 0)):
            Cylinder(r * 0.575, 0.6, rotation=across)
        with Locations((floor_x + 4.1, 0, 0)):
            Cylinder(r * 0.34, 1.8, rotation=across)
        for k in range(10):                                      # ring of small holes around the dish
            a = math.radians(k * 36)
            with Locations((floor_x + 3.0, r * 0.455 * math.cos(a), r * 0.455 * math.sin(a))):
                Cylinder(r * 0.062, 6.0, rotation=across, mode=Mode.SUBTRACT)
    with BuildPart() as cap:
        with Locations((floor_x + 5.9, 0, 0)):
            Cylinder(r * 0.20, 1.8, rotation=across)
        chamfer(cap.edges(), 0.6)
        with Locations((floor_x + 7.1, 0, 0)):
            Cylinder(r * 0.095, 1.2, rotation=across)
        for k in range(6):
            a = math.radians(k * 60 + 30)
            with Locations((floor_x + 5.6, r * 0.27 * math.cos(a), r * 0.27 * math.sin(a))):
                Cylinder(0.8, 1.2, rotation=across)
    return t.part, rim.part, cap.part


def wheels():
    tyre, rim, cap = wheel_parts()
    x = TRACK_OUT - WHEEL_W / 2
    for k, (ay, az) in enumerate((FRONT_AXLE,) + REAR_AXLES):
        for nm, col, solid in (("tyre", "K", tyre), ("rim", "G", rim), ("cap", "G", cap)):
            add(f"whl_{nm}{k}", col, solid.moved(Location((x, ay, az))), True)


SECTIONS = (grille, headlights, hood, bumper, front_fenders, cab, roof, stacks, side_boxes, chassis, rear_fenders, fifth_wheel, wheels)


def build(verbose=False):
    kit.M.clear()
    kit.THICK.clear()
    kit.WARP = None
    for section in SECTIONS:
        section()
        if verbose:
            print(f"  built {section.__name__}: {len(kit.M)} masses", flush=True)
    out = []
    for name, (colour, part, is_pair) in kit.M.items():
        group = name.split("_")[0]
        if is_pair:
            out.append((f"{name}_R", colour, part, group))
            out.append((f"{name}_L", colour, mirror(part, about=Plane.YZ), group))
        else:
            out.append((name, colour, part, group))
    return out
