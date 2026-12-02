"""
Vanguard V2 shoulder, traced from SHOULDER DESIGN in reference_v16/03_head_and_shoulder_final.webp
(FRONT, OUTER, INNER, TOP, BOTTOM, BACK). Authored for the +X side and mirrored.

Sheet-pixel mappings (design mm, placed on the approved robot silhouette):
  front view:  x = 26.1 + (px - 347) * 0.34         z = 228.8 - (py - 429) * 0.33
  top view:    x as front                           y = (640 - py) * 0.452     (image bottom = front)
Depth is 38 mm design: a little deeper than the sheet (about 31) so the part stays solid from the side.
"""
import math

from build123d import Compound

import kit
import legs
import truckform
import spec
from kit import M, add, armour, carve, disc, groove, inlay, line, octagon, plate, prism_x, prism_y, prism_z, rect, rod


def sx(px):
    return 26.1 + (px - 347) * 0.34


def sz(py):
    return 228.8 - (py - 429) * 0.33


def ty(py):
    return (640 - py) * 0.452


def F(pts):
    return [(sx(x), sz(y)) for x, y in pts]


def T(pts):
    return [(sx(x), ty(y)) for x, y in pts]


def seam(pts, w=0.45):
    p = F(pts)
    return [line(a, b, w) for a, b in zip(p, p[1:])]


def tseam(pts, w=0.45):
    p = T(pts)
    return [line(a, b, w) for a, b in zip(p, p[1:])]


def block(x0, x1, y0, y1, z0, z1, c=0.7):
    return armour([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, c, c)


def minus(part, *names):
    """Trim a part against pieces that already exist, so two colours never occupy the same skin."""
    for n in names:
        part = part - M[n][1]
    return part


WHEEL_C = (68.0, 4.0, 196.0)          # design mm: centre of the wheel carried in each shoulder
WHEEL_DIA, WHEEL_WID = 2 * spec.WHEEL_R / kit.K, spec.WHEEL_W / kit.K     # the one wheel every form uses
WELL_CLEAR = 1.2
CHEST_LIMIT = 32.0                    # the chest reaches x = 31.4 beside the shoulder


def build():
    before = set(M)
    canopy()
    top_deck()
    inner_cap()
    outer_end()
    arm_guard()
    mechanics()
    wheel_and_fender(set(M) - before)
    clear_of_chest(set(M) - before)


def clear_of_chest(built):
    """Trim the shoulder so nothing reaches inboard of the chest's widest point: rotating about the socket's X axis
    never changes x, so anything further in would run into the chest as soon as the shoulder swings."""
    slab_ = prism_x([(-60.0, 150.0), (60.0, 150.0), (60.0, 260.0), (-60.0, 260.0)], 0.0, CHEST_LIMIT)
    for name in list(built):
        if name.startswith("shoulder_pivot") or name not in M:
            continue
        rest = M[name][1] - slab_
        solids = [s for s in rest.solids() if s.volume > 0.8] if rest is not None else []
        if not solids:
            del M[name]
            continue
        M[name][1] = solids[0] if len(solids) == 1 else Compound(children=solids)

def _cyl(radius, x0, x1):
    return rod((x0, WHEEL_C[1], WHEEL_C[2]), (x1, WHEEL_C[1], WHEEL_C[2]), radius)


def wheel_and_fender(built):
    """Cut the wheel well out of every shoulder part, then mount the wheel and its fender arch."""
    cx, cy, cz = WHEEL_C
    well = _cyl(WHEEL_DIA / 2 + WELL_CLEAR, cx - WHEEL_WID / 2 - WELL_CLEAR, cx + 14)
    for name in list(built):
        if name.startswith("shoulder_pivot"):
            continue
        rest = M[name][1] - well
        solids = [s for s in rest.solids() if s.volume > 0.8] if rest is not None else []
        if not solids:
            del M[name]
            continue
        M[name][1] = solids[0] if len(solids) == 1 else Compound(children=solids)
    x_in = cx - WHEEL_WID / 2 - WELL_CLEAR
    add("sh_wheel_hanger", "K", rod((x_in - 14.0, cy, cz), (cx - WHEEL_WID / 2 + 0.6, cy, cz), 4.2), True)
    legs.wheel(0, WHEEL_C, lean=0.0, names=("shtyre", "shhub"))
    # fender arch over the top front of the tyre
    r0, r1 = WHEEL_DIA / 2 + WELL_CLEAR, WHEEL_DIA / 2 + 5.0
    arc = [(cy + r1 * math.cos(math.radians(a)), cz + r1 * math.sin(math.radians(a))) for a in range(48, 137, 11)]
    arc += [(cy + r0 * math.cos(math.radians(a)), cz + r0 * math.sin(math.radians(a))) for a in range(136, 47, -11)]
    add("sh_fender", "A", prism_x(arc, cx - 11.0, cx + 1.5) - _cyl(r0 - 0.05, cx - 20.0, cx + 14.0), True)
    groove("sh_fender", [[(cy - 2.0, cz + r0 + 1.4), (cy + 6.0, cz + r0 + 1.0), (cy + 6.0, cz + r0 + 2.0), (cy - 2.0, cz + r0 + 2.4)]],
           1.2, "outer")
    out = (WHEEL_DIA - 31.5) / 2                                   # the lamp rides out with the bigger wheel well
    plate("sh_fender_lamp", "sh_fender", "L", [(cy - 8.5, cz + 15.4 + out), (cy - 2.5, cz + 17.8 + out),
                                               (cy - 1.8, cz + 16.3 + out), (cy - 7.6, cz + 14.0 + out)], 0.8, "outer")
    # swept red blade rising past the outer end, with a white edge
    fin = [(56.0, 214.0), (66.0, 216.0), (73.5, 233.5), (66.5, 229.0), (57.0, 224.0)]
    add("sh_fin", "A", armour(fin, -13.0, -8.4, 1.0, 1.0) - well, True)
    plate("sh_fin_edge", "sh_fin", "W", [(64.6, 217.0), (67.4, 218.0), (73.0, 232.0), (69.6, 229.4)], 0.9, "front")
    # top vent bank from the updated sheet
    add("sh_top_vent", "K", armour([(37.0, 222.4), (50.0, 224.6), (50.0, 229.8), (38.0, 228.2)], -8.0, 8.0, 1.0, 1.0)
        - M["sh_canopy"][1] - M["sh_deck"][1], True)
    for i, y in enumerate((-5.6, -1.9, 1.8, 5.5)):
        plate(f"sh_top_vent_rib{i}", "sh_top_vent", "G", [(38.6, y - 1.0), (49.0, y - 1.0), (49.0, y + 1.0), (38.6, y + 1.0)],
              0.9, "top")


# ---------------------------------------------------------------- red canopy: full front wall + roof + back lip
def canopy():
    front_wall = F([(356.5, 456), (366, 449.5), (398, 441.5), (430, 438), (438, 442.5), (453, 447.5), (458, 461),
                    (464, 471), (453, 478.5), (431, 477), (419.5, 490), (408, 498.5), (397, 497.5), (390, 509),
                    (371, 515.5), (366, 501), (356.5, 481)])
    roof = F([(356.5, 456), (366, 449.5), (398, 441.5), (430, 438), (438, 442.5), (453, 447.5), (458, 461), (462, 469),
              (448, 473), (425, 468), (400, 473), (372, 479), (356.5, 479)])
    plan = [(sx(356), -16.0), (sx(372), -19.0), (sx(438), -19.0), (sx(458), -11.5), (sx(465), -8), (sx(465), 8),
            (sx(458), 11.5), (sx(438), 19.0), (sx(372), 19.0), (sx(356), 16.0)]
    # side profile: the top rolls over from the front face to the back lip
    side = [(-17.5, 188), (-19.3, 200), (-19.3, 217.5), (-15.5, 225.5), (-9, 229.4), (10, 229.4), (16, 226), (19.3, 218),
            (19.3, 188)]
    skin = prism_x(side, 20, 75) & prism_z(plan, 180, 240)
    wall = armour(front_wall, -19.3, -10.0, 1.7, 0.6) & skin
    lid = armour(roof, -10.4, 19.3, 0.6, 1.7) & skin
    hollow = carve(F([(368, 466), (400, 460), (446, 463), (446, 560), (368, 560)]), None, None) & prism_z(
        [(20, -11), (75, -11), (75, 15.5), (20, 15.5)], 150, 260)
    add("sh_canopy", "A", wall + (lid - hollow), True)

    # front face: raised cheek panel, vent slot with two slats, the bent light strip, panel seams
    plate("sh_front_panel", "sh_canopy", "A", F([(362, 461), (399, 451), (417, 459), (421, 466), (404, 478), (400, 488),
                                                 (391, 493), (372, 497), (366, 483), (362, 470)]), 1.2)
    groove("sh_front_panel", seam([(364, 487), (383, 482), (386, 475), (399, 471)]) + [rect(sx(368), sz(465), .8, .8, 45),
                                                                                       rect(sx(372), sz(492), .8, .8, 45)], 0.6)
    vent = F([(409, 458.5), (430, 453.5), (434.5, 457.5), (414.5, 466)])
    inlay("sh_vent_liner", "sh_canopy", "K", vent, vent, 1.8, 0.9, "front")
    for i, d in enumerate((0.0, 3.6)):
        plate(f"sh_vent_slat{i}", "sh_vent_liner", "G",
              F([(409.5 + d * .5, 459.6 + d), (431 + d * .3, 453.9 + d), (432 + d * .3, 455.4 + d), (410.5 + d * .5, 461.2 + d)]),
              0.6)
    strip_bed = F([(402.5, 485.5), (402, 481), (411.5, 470), (441, 461), (444.5, 465.5), (416, 475.5), (408, 486)])
    strip = F([(404, 483.8), (404, 481.6), (412.5, 471.6), (440, 463), (441.8, 465), (415, 474), (406.8, 484.2)])
    inlay("sh_strip", "sh_canopy", "L", strip_bed, strip, 1.3, 0.35, "front")
    for i, px_ in enumerate((419, 430)):
        groove("sh_strip", [line((sx(px_), sz(465.5)), (sx(px_ + 2.2), sz(476)), .35)], 1.0)
    groove("sh_canopy", seam([(360, 487), (367, 498), (389, 492.5)]) + seam([(391, 499), (399, 490), (418, 487.5), (428, 474)])
           + seam([(436, 441), (443, 452), (456, 459.5)]) + seam([(446, 466), (461, 468.5)]) +
           seam([(373, 503), (391, 500)]) +
           [rect(sx(a), sz(b), .8, .8, 45) for a, b in ((375, 508), (448, 452), (455, 473), (362, 453), (425, 483))], 0.65)
    plate("sh_nose", "sh_canopy", "A", F([(441, 448.5), (452, 449.5), (457, 461), (449, 462.5), (444, 456)]), 1.0)

    # raised rails along the front and back of the roof
    rail = F([(396.5, 446), (402.5, 431), (407, 429), (429, 429), (436.5, 432), (443, 441.5), (442, 447), (434, 444),
              (429.5, 436.5), (408, 437), (403, 446)])
    for nm, y0, y1 in (("front", -14.5, -9.6), ("back", 9.6, 14.5)):
        add(f"sh_rail_{nm}", "A", minus(armour(rail, y0, y1, 0.8, 0.8), "sh_canopy"), True)
    groove("sh_rail_front", seam([(404, 434.5), (415, 432.5)], .4) + [rect(sx(432), sz(436), .8, .8, 45)], 0.5)


# ---------------------------------------------------------------- top deck: blue inset panel + framed twin lamp
def top_deck():
    bay = T([(376, 619), (419.5, 619), (419.5, 660), (376, 660)])
    inlay("sh_deck", "sh_canopy", "B", bay, T([(377, 620), (418.5, 620), (418.5, 659), (377, 659)]), 1.8, 0.45, "top")
    groove("sh_deck", tseam([(389, 618), (389, 661)]) + tseam([(397.5, 624), (397.5, 655)]) + tseam([(398, 639.5), (421, 639.5)])
           + [rect(sx(a), ty(b), .8, .8, 45) for a, b in ((383, 625), (383, 654), (412, 629))], 0.6, "top")
    frame = T([(421.5, 617), (446, 619.5), (446, 657.5), (421.5, 660)])
    inlay("sh_lamp_frame", "sh_canopy", "G", frame, frame, 1.8, 0.1, "top")
    for nm, a, b in (("back", 622, 638), ("front", 640.5, 655)):
        lamp = T([(427, a), (440, a), (440, b), (427, b)])
        inlay(f"sh_top_lamp_{nm}", "sh_lamp_frame", "L", lamp, lamp, 0.9, 0.2, "top")
    groove("sh_canopy", tseam([(374, 611), (436, 609), (456, 628)]) + tseam([(374, 668), (436, 670), (456, 652)]) +
           tseam([(448, 640), (466, 640)]), 0.55, "top")


# ---------------------------------------------------------------- white cap on the inner (collar) end
def inner_cap():
    cap = F([(347, 457.5), (355.5, 449), (376.5, 441.5), (377, 468), (367, 478), (367, 489), (356, 486), (347.5, 480)])
    plan = [(sx(347), -14), (sx(356), -19.6), (sx(377), -19.6), (sx(377), 19.6), (sx(356), 19.6), (sx(347), 14)]
    side = [(-18, 190), (-19.8, 210), (-19.8, 218), (-16, 225), (-10, 228.4), (11, 228.4), (17, 224), (19.8, 217), (19.8, 190)]
    body = armour(cap, -19.8, 19.8, 1.5, 1.5) & prism_x(side, 20, 75) & prism_z(plan, 180, 240)
    # open underneath like the sheet's INNER view: only a roof and two short side cheeks
    open_under = prism_x([(-13.6, 180), (13.6, 180), (13.6, sz(462)), (10.5, sz(459)), (-10.5, sz(459)), (-13.6, sz(462))], 20, 75)
    add("sh_inner_cap", "W", minus(body - open_under, "sh_canopy", "sh_deck"), True)
    groove("sh_inner_cap", tseam([(346, 640), (377, 640)]) + tseam([(362, 603), (362, 677)]), 0.7, "top")
    groove("sh_inner_cap", seam([(350, 470), (357, 459), (368, 453)]) + [rect(sx(353), sz(478), .8, 2.6, 25)], 0.65)


# ---------------------------------------------------------------- outer end: louvred intake over a white lip
def outer_end():
    box_f = F([(447.5, 447.5), (455.5, 448.5), (466.5, 470), (449, 471.5)])
    add("sh_grille", "K", minus(armour(box_f, -10.4, 10.4, 1.0, 1.0), "sh_canopy"), True)
    for i, py in enumerate((452.4, 456.8, 461.2, 465.6)):
        plate(f"sh_louvre{i}", "sh_grille", "G", [(-7.4, sz(py + 1.8)), (7.4, sz(py + 1.8)), (7.4, sz(py)), (-7.4, sz(py))],
              0.8, "outer")
    lip = F([(447, 471), (466.8, 470.3), (465.5, 478.5), (449, 479.5)])
    add("sh_outer_lip", "W", minus(armour(lip, -12.4, 12.4, 1.2, 1.2), "sh_canopy", "sh_grille"), True)
    groove("sh_outer_lip", [rect(y, sz(475), .6, 3.2) for y in (-4.5, 4.5)], 0.7, "outer")


# ---------------------------------------------------------------- white arm guard sweeping up to the outer end
def arm_guard():
    front = F([(368, 520.5), (385, 517.5), (411, 510.5), (427, 489), (437, 479.5), (456, 475.5), (459.8, 492),
               (444, 497.5), (432.5, 513), (420.5, 526.5), (399, 536.5), (374, 544.8), (369, 536)])
    plan_f = [(sx(366), -15), (sx(374), -18.4), (sx(444), -18.4), (sx(461), -11), (sx(461), -8.5), (sx(366), -8.5)]
    add("sh_guard_front", "W", minus(armour(front, -18.4, -8.5, 1.8, 0.8) & prism_z(plan_f, 150, 250), "sh_canopy",
                                     "sh_outer_lip"), True)
    slot = F([(419.5, 505), (431.5, 490.5), (436.8, 492.8), (424.5, 509.5)])
    inlay("sh_guard_slot", "sh_guard_front", "G", slot, slot, 1.6, 0.9, "front")
    plate("sh_guard_panel", "sh_guard_front", "W", F([(372, 524), (390, 521), (413, 514), (420, 517), (410, 527),
                                                      (396, 533), (376, 540), (372, 534)]), 0.8)
    groove("sh_guard_panel", seam([(376, 533), (398, 525.5)], .6) + [rect(sx(a), sz(b), .8, .8, 45) for a, b in ((380, 527), (409, 519))],
           0.55)
    groove("sh_guard_front", seam([(413, 511), (423, 524)]) + seam([(439, 482), (443, 496)]) + seam([(444, 481), (456, 479)]),
           0.65)
    # shorter rear guard and the white strip that ties both guards together round the outer end
    rear = F([(384, 519), (411, 510.5), (427, 489), (437, 479.5), (456, 475.5), (459.8, 492), (444, 497.5), (432.5, 513),
              (420.5, 524), (392, 533)])
    plan_b = [(sx(366), 9.5), (sx(461), 9.5), (sx(461), 11), (sx(444), 17.4), (sx(366), 17.4)]
    add("sh_guard_rear", "W", minus(armour(rear, 9.5, 17.4, 0.8, 1.6) & prism_z(plan_b, 150, 250), "sh_canopy",
                                    "sh_outer_lip"), True)
    rslot = F([(419.5, 505), (431.5, 490.5), (436.8, 492.8), (424.5, 509.5)])
    inlay("sh_guard_rslot", "sh_guard_rear", "G", rslot, rslot, 1.4, 0.8, "back")
    add("sh_guard_yoke", "W", minus(armour(F([(437, 479.5), (456, 475.5), (459.8, 492), (446, 497)]), -9, 10, 1.2, 1.2),
                                    "sh_canopy", "sh_outer_lip", "sh_guard_front", "sh_guard_rear"), True)
    groove("sh_guard_yoke", [rect(y, sz(486), .7, 4.2) for y in (-4.5, 4.5)], 0.8, "outer")


# ---------------------------------------------------------------- dark mechanics under the canopy
def mechanics():
    core = carve(F([(362, 470), (400, 462), (442, 466), (440, 492), (424, 508), (392, 522), (368, 515), (362, 495)]), None,
                 [(30, -9), (34, -11), (56, -11), (59, -8), (59, 9), (56, 12), (34, 12), (30, 9)])
    add("sh_core", "K", minus(core, "sh_canopy", "sh_inner_cap", "sh_guard_front", "sh_guard_rear"), True)

    # outer face: forward box with the tall lamp, narrower box behind it
    post = F([(427.5, 499.5), (443.5, 496), (454, 528), (441.5, 534.5), (430.5, 521)])
    add("sh_post", "G", minus(armour(post, -9.4, 4.6, 1.1, 1.1), "sh_core"), True)
    inlay("sh_post_lamp_bed", "sh_post", "K", [(-6.8, 193), (2.0, 193), (2.0, 202.6), (-6.8, 202.6)],
          [(-6.8, 193), (2.0, 193), (2.0, 202.6), (-6.8, 202.6)], 1.8, 0.7, "outer")
    plate("sh_post_lamp", "sh_post_lamp_bed", "L", [(-5.4, 193.8), (0.6, 193.8), (0.6, 201.6), (-5.4, 201.6)], 0.8, "outer")
    groove("sh_post", [rect(sx(437), sz(519), 5.0, .6, -18)], 0.7)
    add("sh_post_rear", "G", minus(armour(F([(425, 483), (446, 489), (448, 512), (431, 514)]), 5.4, 15.0, 1.0, 1.0),
                                   "sh_core", "sh_guard_rear", "sh_guard_yoke", "sh_post"), True)
    groove("sh_post_rear", [[(7.6, sz(508)), (12.8, sz(508)), (12.8, sz(492)), (7.6, sz(492))]], 1.1, "outer")

    # back face: stacked boxes with a second tall lamp
    add("sh_back_box", "G", minus(block(37.0, 47.5, 9.0, 19.0, 196.0, 209.0, 1.0), "sh_core", "sh_guard_rear"), True)
    lamp = [(40.4, 197.4), (44.4, 197.4), (44.4, 207.2), (40.4, 207.2)]
    inlay("sh_back_lamp", "sh_back_box", "L", [(39.4, 196.8), (45.4, 196.8), (45.4, 207.8), (39.4, 207.8)], lamp, 1.2, 0.35,
          "back")
    add("sh_back_head", "K", minus(block(35.0, 49.5, 10.0, 18.2, 208.6, 216.4, 0.9), "sh_canopy", "sh_core", "sh_back_box",
                                   "sh_guard_rear", "sh_inner_cap"), True)
    groove("sh_back_head", [rect(42.2, z, 8.4, .9) for z in (210.8, 213.6)], 1.0, "back")

    # inner face (towards the torso): white shield, lamp box, rear box with a square recess
    add("sh_in_shield", "W", minus(block(29.6, 36.0, -14.6, -1.4, 207.6, 217.0, 1.0), "sh_canopy", "sh_core", "sh_inner_cap"),
        True)
    groove("sh_in_shield", [[(-12.4, 209.8), (-4.0, 209.8), (-4.0, 213.8), (-12.4, 213.8)]], 0.7, "inner")
    add("sh_in_lampbox", "G", minus(block(29.0, 35.0, -10.6, -1.8, 197.4, 207.8, 0.9), "sh_canopy", "sh_core",
                                    "sh_guard_front"), True)
    ilamp = [(-8.2, 198.8), (-4.6, 198.8), (-4.6, 206.4), (-8.2, 206.4)]
    inlay("sh_in_lamp", "sh_in_lampbox", "L", ilamp, ilamp, 1.0, 0.3, "inner")
    add("sh_in_rear", "G", minus(block(29.4, 35.4, 0.0, 12.6, 198.6, 212.0, 1.0), "sh_canopy", "sh_core", "sh_guard_rear",
                                 "sh_inner_cap"), True)
    groove("sh_in_rear", [[(2.6, 201.4), (10.0, 201.4), (10.0, 209.2), (2.6, 209.2)]], 1.3, "inner")

    # underside: round arm socket between two angled lamp pods
    add("sh_socket_base", "K", prism_z(octagon(44.6, 0.0, 9.4), 196.6, 205.0), True)
    add("sh_socket", "G", disc((44.6, 0.0, 195.6), (0, 0, -1), 6.6, 2.6, ring=True), True)
    for nm, y0, y1 in (("front", -14.8, -8.2), ("back", 8.2, 14.8)):
        pod = prism_z([(47.0, y0), (55.4, y0), (57.4, (y0 + y1) / 2), (55.4, y1), (47.0, y1)], 198.2, 206.5)
        add(f"sh_pod_{nm}", "G", minus(pod, "sh_core", "sh_guard_front", "sh_guard_rear", "sh_post", "sh_post_rear",
                                       "sh_socket_base", "sh_back_box"), True)

    # approved joint to the torso: axle and pivot disc (the socket itself is part of the chest)
    add("shoulder_pivot", "G", disc((41.0, 0.5, 193.4), (1, 0, 0), 7.2, 4.0, ring=True), True)
    add("shoulder_pivot_axle", "K", rod((sx(358), 0.5, 197.0), (40.0, 0.5, 193.6), 5.6), True)
