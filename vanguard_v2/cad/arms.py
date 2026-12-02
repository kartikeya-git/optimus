"""
Vanguard V2 arms, fists, rifle and smokestacks (shoulders live in shoulder.py).

Arms and rifle are traced from the front-3/4 robot in reference_v16/02_robot_normal_and_armored.webp, the only
close view of them, so front outlines follow the picture and all front-to-back depths are estimates.
Arms are authored on the +X side and mirrored; the mirrored (-X) fist holds the single rifle.
"""
from build123d import Location

import skeleton as sk

from kit import (M, Z, X, add, armour, disc, groove, inlay, line, octagon, pair, plate, prism_x, prism_y, profile, px, rect,
                 rod, side_px)


def A(poly):
    return px(poly, "arm")


def ax(v):
    return X(v, "arm")


def seam(pts, w=0.6):
    p = A(pts)
    return [line(a, b, w) for a, b in zip(p, p[1:])]


def studs(pts, size=0.95):
    return [rect(ax(u), Z(v), size, size, 45) for u, v in pts]


def block(name, col, poly, y0, y1, cf=2.0, cb=2.0, pair_=True, trim=()):
    part = armour(A(poly), y0, y1, cf, cb)
    for other in trim:
        part = part - M[other][1]
    add(name, col, part, pair_)


def yz(y0, y1, py0, py1):
    """Rectangle on a side face: depth y0..y1, reference rows py0..py1."""
    return [(y0, Z(py1)), (y1, Z(py1)), (y1, Z(py0)), (y0, Z(py0))]


def build():
    upper_arm()
    elbow()
    forearm()
    outer_armour()
    fist()
    smokestack()
    blaster()


# ---------------------------------------------------------------- swivel under the shoulder socket + white upper arm
def upper_arm():
    block("arm_swivel", "K", [(425, 250), (457, 242.5), (463.5, 263), (433, 271)], -10.5, 10.5, 2.6, 2.6)
    add("arm_swivel_ring", "G", disc(sk.on_arm(Z(253)), tuple(-v for v in sk.limb_axis(sk.ARM_LEAN)), 7.8, 4.6, ring=False), True)

    block("upper_arm", "W", [(430, 268), (459, 256), (466, 268), (470.5, 272), (479.5, 291), (473, 297.5), (459, 299.5),
                             (452, 307), (443.5, 303), (437, 288)], -14, 12, 3.0, 3.0)
    profile("upper_arm", [(0, .1), (.14, 0), (.86, 0), (1, .14), (1, .9), (.82, 1), (.18, 1), (0, .9)])
    plate("upper_arm_panel", "upper_arm", "W", A([(436.5, 271), (457.5, 262), (466.5, 280), (445, 289)]), 1.5)
    groove("upper_arm", seam([(441, 290), (469, 280)]) + seam([(469, 280), (475, 294)]) + studs([(473, 287), (476, 292), (449, 299)]),
           1.1)
    groove("upper_arm_panel", studs([(440, 273), (457, 266)]), 0.7)
    slot = yz(-4.0, 3.0, 272, 292)
    inlay("upper_arm_slot", "upper_arm", "K", slot, slot, 1.2, 0.5, "outer")
    for i, y in enumerate((280.5, 287)):
        plate(f"upper_arm_slat{i}", "upper_arm_slot", "G", yz(-3.2, 2.2, y - 1.6, y + 1.6), 0.5, "outer")
    plate("upper_arm_rear", "upper_arm", "W", A([(438, 266), (458, 258), (474, 292), (456, 300)]), 1.6, "back")
    plate("upper_arm_rear_panel", "upper_arm_rear", "W", A([(443, 270), (456, 264.5), (468, 289), (455, 294.5)]), 1.1, "back")
    plate("upper_arm_rear_vent", "upper_arm_rear_panel", "K", A([(448.5, 273), (454.5, 270.5), (463, 287), (457, 289.5)]), 0.8,
          "back")
    for i, (u, v) in enumerate(((451.5, 276), (455, 281.5), (458.5, 287))):
        plate(f"upper_arm_rear_slat{i}", "upper_arm_rear_vent", "G", A([(u - 3.6, v - .2), (u + 2.2, v - 2.8), (u + 3.2, v - .8),
                                                                        (u - 2.6, v + 1.8)]), 0.7, "back")
    groove("upper_arm_rear", studs([(441, 268), (457, 261.5), (471, 290), (457, 297)]), 1.0, "back")


# ---------------------------------------------------------------- elbow: clevis + ribbed hinge drum left in view
def elbow():
    block("elbow_yoke", "K", [(447, 299), (468, 288), (480, 300), (471, 326), (456, 328)], -7.6, 7.6, 2.4, 2.4,
          trim=("upper_arm",))
    cx, cz = sk.ELBOW[0], sk.ELBOW[2]
    ux, uz = sk.ARM_HINGE[0], sk.ARM_HINGE[2]                # hinge axis, square to the arm

    def drum(t0, t1, r):
        return rod((cx + ux * t0, 0, cz + uz * t0), (cx + ux * t1, 0, cz + uz * t1), r)

    body = drum(-5.4, 5.4, 10.8)
    for t in (-2.7, 0.0, 2.7):
        body = body - (drum(t - 0.55, t + 0.55, 12.0) - drum(t - 0.9, t + 0.9, 9.4))
    add("elbow_drum", "G", body, True)
    add("elbow_end_out", "K", drum(5.2, 6.8, 6.6), True)
    add("elbow_pin_out", "G", drum(6.6, 7.8, 3.0), True)
    add("elbow_end_in", "K", drum(-6.8, -5.2, 6.6), True)
    add("elbow_pin_in", "G", drum(-7.8, -6.6, 3.0), True)


# ---------------------------------------------------------------- red forearm: raised panel, side rail, framed lamp
def forearm():
    block("forearm", "A", [(443, 322), (450, 319), (456, 333), (469, 332), (479.5, 322), (484, 301), (498, 301), (502, 309), (505, 328),
                           (512, 332), (519, 368), (527, 398), (533, 424), (527, 429), (513, 419), (500, 410), (471, 420),
                           (465, 412), (463, 398), (455, 381), (449, 364), (443, 355), (440, 344)], -19, 18, 4.2, 4.2,
          trim=("elbow_drum", "elbow_end_out", "elbow_pin_out", "elbow_end_in", "elbow_pin_in", "elbow_yoke"))
    profile("forearm", [(0, .14), (.1, 0), (.9, 0), (1, .2), (1, .86), (.84, 1), (.16, 1), (0, .86)])

    plate("forearm_panel", "forearm", "A", A([(458.5, 334.5), (484.5, 326.5), (490, 337.5), (497, 387), (493.5, 392),
                                              (471.5, 398), (466, 372), (461, 351)]), 1.8)
    plate("forearm_rail", "forearm", "A", A([(488, 328.5), (496.5, 328), (513, 381), (515.5, 393), (503.5, 397),
                                             (499.5, 387.5), (492.5, 337)]), 2.6)
    groove("forearm_panel", seam([(460, 343), (487, 335)]) + seam([(468, 354), (484, 349.5)], .9) +
           seam([(468, 361), (469, 366), (481, 362.5)], .5) + studs([(463, 339), (483, 331), (466, 369)]), 0.9)
    groove("forearm_rail", seam([(495, 342), (506, 379)], .55) + studs([(492, 331), (508, 390)]), 1.0)
    groove("forearm", seam([(446, 349), (456, 362), (463, 392)]) + seam([(487, 308), (490, 325)]) +
           seam([(505, 398), (522, 414)]) + studs([(447, 327), (488, 307), (499, 306), (457, 372), (468, 413)]), 1.2)

    # framed window: the forearm front is flat here (panel face at y = -20.8), so simple stacked prisms seat cleanly
    bezel = A([(465, 371.5), (489, 363.5), (493.5, 368), (497, 387.5), (493, 392.5), (472, 398)])
    dark = A([(469.5, 374.5), (488.5, 368), (492.5, 386), (474.5, 393)])
    add("forearm_bezel", "W", armour(bezel, -22.7, -20.75, 0.7, 0.1) - prism_y(dark, -25.0, -18.0), True)
    add("forearm_bay", "K", prism_y(dark, -21.4, -20.75), True)
    for i, d in enumerate((0.0, 7.6)):
        add(f"forearm_lamp{i}", "L", prism_y(A([(472 + d * .22, 377.4 + d), (487.6 + d * .22, 372.2 + d),
                                                (488.8 + d * .22, 377.4 + d), (473.2 + d * .22, 382.6 + d)]), -22.0, -21.35),
            True, min_vol=0.05)

    plate("forearm_cuff", "forearm", "A", A([(465, 401), (501.5, 396), (521, 410.5), (526, 424), (513, 417.5), (501, 409),
                                             (472, 418), (466.5, 411)]), 2.2)
    lamp = A([(477, 402.5), (493, 399), (494, 405), (478.5, 408.5)])
    inlay("forearm_cuff_lamp", "forearm_cuff", "L", lamp, lamp, 1.1, 0.3, "front")

    block("forearm_inner_slot", "K", [(451.5, 378), (461, 375), (468.5, 404), (459, 407)], -13, 7, 1.4, 1.4, trim=("forearm",))
    groove("forearm_inner_slot", seam([(456, 383), (464, 402)], .9), 1.0)

    plate("forearm_rear", "forearm", "A", A([(458, 336), (492, 314), (513, 396), (478, 408)]), 2.0, "back")
    groove("forearm_rear", [rect(ax(487), Z(y), 12, 1.1, 18) for y in (348, 356, 364)], 1.2, "back")
    # layered back: service hatch with a lamp strip, slanted vent bank, wrist guard
    plate("forearm_rear_hatch", "forearm_rear", "A", A([(466, 342), (489, 328.5), (497, 359), (474, 372)]), 1.5, "back")
    plate("forearm_rear_lamp_bed", "forearm_rear_hatch", "K", A([(480, 341), (485, 338), (490.5, 357), (485.5, 360)]), 0.9, "back")
    plate("forearm_rear_lamp", "forearm_rear_lamp_bed", "L", A([(481.8, 342.5), (484.4, 341), (489, 356), (486.4, 357.5)]), 0.7,
          "back")
    groove("forearm_rear_hatch", seam([(470, 346), (476.5, 366)], .7) + studs([(469, 344), (487, 333), (494, 357), (475, 368)]),
           1.0, "back")
    plate("forearm_rear_vent", "forearm_rear", "K", A([(477.5, 377), (498, 366), (505.5, 390), (486, 399)]), 0.9, "back")
    for i, d in enumerate((0.0, 6.4, 12.8)):
        plate(f"forearm_rear_slat{i}", "forearm_rear_vent", "G",
              A([(479.5 + d * .35, 379.5 + d), (497.5 + d * .35, 370 + d * .9), (498.6 + d * .35, 373 + d * .9),
                 (480.6 + d * .35, 382.5 + d)]), 0.8, "back")
    plate("forearm_wrist_guard", "forearm", "A", A([(474, 404), (512, 394), (522, 418), (503, 409), (478, 415)]), 2.2, "back")
    groove("forearm_wrist_guard", seam([(480, 409), (509, 401)], .8) + studs([(478, 407), (511, 398)]), 1.1, "back")
    groove("forearm_rear", seam([(461, 340), (466, 362), (475, 388)], .8) + studs([(461, 337), (490, 318), (508, 390), (480, 402)]),
           1.2, "back")


# ---------------------------------------------------------------- white outer-side armour with protruding lamps
def side_bay(name, parent, y0, y1, py0, py1):
    """Dark louvred opening on an outer face."""
    bay = yz(y0, y1, py0, py1)
    inlay(name, parent, "K", bay, bay, 1.5, 0.8, "outer")
    step = (py1 - py0) / 3
    for i in range(3):
        top = py0 + step * i + step * 0.22
        plate(f"{name}_slat{i}", name, "G", yz(y0 + 0.9, y1 - 0.9, top, top + step * 0.52), 0.65, "outer")


def outer_armour():
    block("outer_hi", "W", [(498, 297.5), (507, 293), (521, 314), (525.5, 325), (512, 331.5), (503, 327)], -15, 15, 2.2, 2.2,
          trim=("forearm",))
    block("outer_hi_tab", "A", [(496.5, 292), (505.5, 290), (510, 299), (499.5, 302)], -10, 10, 1.2, 1.2,
          trim=("forearm", "outer_hi"))
    groove("outer_hi", seam([(503, 303), (517, 316)]) + studs([(502, 313), (517, 322)]), 1.0)
    side_bay("outer_hi_bay", "outer_hi", -7.5, 7.5, 308.5, 323)

    block("outer_mid", "G", [(500.5, 329.5), (517, 321.5), (523.5, 327), (531.5, 361), (510.5, 364.5), (503.5, 355)],
          -16.5, 14, 2.0, 2.0, trim=("forearm", "outer_hi"))
    well = A([(509, 334), (516.5, 330.5), (523, 356), (514, 357.5)])
    inlay("outer_mid_well", "outer_mid", "K", well, well, 2.0, 1.2, "front")
    plate("outer_mid_chip", "outer_mid_well", "W", A([(512, 340), (517, 338.5), (520, 351), (515, 352)]), 0.75)
    block("outer_mid_lamp", "L", [(519.5, 325.5), (529.5, 328), (538.5, 357.5), (528, 363)], -11.5, 9.5, 1.8, 1.8,
          trim=("forearm", "outer_mid"))
    groove("outer_mid_lamp", seam([(524, 336), (535, 344)], .7), 1.0)
    side_bay("outer_mid_bay", "outer_mid_lamp", -7.0, 5.0, 339.5, 355)

    block("outer_gap", "K", [(504.5, 361), (529, 357.5), (533.5, 371), (508, 375)], -11.5, 11.5, 1.0, 1.0,
          trim=("forearm", "outer_mid", "outer_mid_lamp"))

    block("outer_lo", "W", [(511, 371.5), (525, 365.5), (531.5, 373), (538.5, 406), (527.5, 412), (516, 402)], -17, 15, 2.2, 2.2,
          trim=("forearm", "outer_gap"))
    bed = A([(522, 375), (531, 376.5), (536, 398), (527.5, 400.5)])
    inlay("outer_lo_bed", "outer_lo", "G", bed, bed, 1.7, 0.5, "front")
    strip = A([(525, 378), (529.5, 379), (533.8, 395.5), (529.5, 397)])
    inlay("outer_lo_lamp", "outer_lo_bed", "L", strip, strip, 0.9, 0.2, "front")
    plate("outer_lo_foot", "outer_lo", "L", A([(522, 403), (530.5, 400), (536.5, 407.5), (528.5, 411)]), 1.1)
    groove("outer_lo", seam([(514, 380), (521, 404)]) + studs([(516, 374), (519, 394)]), 1.0)
    side_bay("outer_lo_bay", "outer_lo", -8.0, 7.0, 379, 399)


# ---------------------------------------------------------------- fist: back plate, four curled fingers, thumb
FINGERS = [[(460.5, 450), (469.5, 445.5), (477.8, 468), (470, 470.5), (463, 462)],
           [(471.2, 446), (481, 449.5), (489.6, 474.2), (481.5, 476), (479, 468)],
           [(482.4, 449.8), (493.4, 449.8), (502.2, 473), (493.5, 477.5), (490.8, 474)],
           [(494.8, 449.6), (505.5, 446.6), (516.5, 464), (508, 473.5), (503.4, 473)]]


def shrink(poly, k):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in poly]


def fist():
    add("wrist", "G", disc((ax(488), -1, Z(416.5)), (0.25, 0, 1), 8.2, 7.4, ring=False), True)
    add("wrist_band", "K", disc((ax(486.8), -1, Z(422.5)), (0.25, 0, 1), 7.2, 2.6, ring=False), True)
    block("palm", "K", [(473, 426), (497, 417), (510.5, 424), (516, 452), (500, 462), (478, 459), (468, 446)], -8.5, 11, 3.2, 3.8)

    block("hand_guard", "G", [(489, 421.5), (506, 415.5), (514, 424), (512.5, 446.5), (498.5, 450.5), (488, 441)],
          -15.6, -5.5, 2.4, 1.0, trim=("palm",))
    plate("hand_guard_plate", "hand_guard", "G", A([(492.5, 426), (504.5, 421), (510, 427.5), (509, 442), (499.5, 445),
                                                    (492.5, 438.5)]), 1.1)
    groove("hand_guard_plate", seam([(495, 432), (508, 428)], .55) + studs([(497, 440), (506, 438)]), 0.8)

    block("hand_side", "G", [(508.5, 424), (518.5, 429), (523.5, 452), (513.5, 459.5), (507, 444)], -12.5, 10, 2.0, 2.0,
          trim=("palm", "hand_guard"))
    slit = A([(513.6, 431.5), (516.6, 432.8), (520.4, 449), (517.4, 450.4)])
    inlay("hand_side_lamp", "hand_side", "L", slit, slit, 0.9, 0.25, "front")

    for i, poly in enumerate(FINGERS):
        front = -16.2 + (0.9, 0.0, 0.2, 1.4)[i]
        cy = sum(v for _, v in poly) / len(poly)
        short = [(u, v if v < cy else cy + (v - cy) * 0.72) for u, v in poly]          # blunter, shorter finger ends
        block(f"finger{i}", "K", short, front, -4.0, 2.6, 1.4, trim=("palm", "hand_guard", "hand_side"))
        plate(f"finger{i}_knuckle", f"finger{i}", "G", A(shrink(short, 0.62)), 0.85)
        groove(f"finger{i}_knuckle", seam([(poly[0][0] + 2, poly[0][1] + 7), (poly[1][0] + 4, poly[1][1] + 5.5)], .7), 1.0)

    # fingertips folded back underneath, so the hand reads as a closed fist and not as claws
    block("finger_curl", "K", [(465.5, 461.5), (477, 457.5), (504, 455.5), (514.5, 462), (507, 471), (494, 475.5),
                               (481, 473.5), (470, 468.5)], -13.4, -2.5, 2.6, 1.8, trim=("palm", "hand_guard", "hand_side"))
    groove("finger_curl", [seg for u in (478.5, 490.5, 502.5) for seg in seam([(u - 3, 458), (u + 3.5, 475)], .7)], 1.3)

    block("thumb_base", "K", [(466, 427), (478.5, 418), (486, 424.5), (474, 437.5), (466.5, 435)], -16.6, -5.0, 2.0, 1.4,
          trim=("palm", "hand_guard"))
    block("thumb_tip", "K", [(458, 439), (468, 431.5), (474.5, 453.5), (465, 459.5), (458, 450)], -15.0, -3.5, 2.0, 1.4,
          trim=("palm", "thumb_base", "finger0", "finger1"))
    plate("thumb_nail", "thumb_tip", "G", A([(461.5, 442), (467, 438), (470.5, 451), (465, 454.5)]), 0.8)
    add("thumb_pin", "G", disc((ax(470.5), -15.6, Z(434.5)), (0, -1, 0), 2.5, 2.2, ring=False), True)


def blaster():
    """Twin-barrel blaster carried on the outer front of each forearm, barrels running past the fist."""
    out, down = sk.ARM_HINGE, sk.limb_axis(sk.ARM_LEAN)

    def at(z, off, y):
        base = sk.on_arm(z)
        return (base[0] + out[0] * off, y, base[2] + out[2] * off)

    def slab(name, col, z0, z1, off0, off1, y0, y1, c=1.4):
        quad = [(p[0], p[2]) for p in (at(z0, off0, 0), at(z0, off1, 0), at(z1, off1, 0), at(z1, off0, 0))]
        add(name, col, armour(quad, y0, y1, c, c), True)

    slab("blaster_cradle", "K", 160.0, 143.0, 10.0, 20.0, -21.0, -13.0, 1.0)
    slab("blaster_housing", "W", 162.0, 142.0, 15.0, 23.6, -27.0, -18.5, 2.4)
    plate("blaster_panel", "blaster_housing", "W", [(p[0], p[2]) for p in (at(159, 16, 0), at(158, 23, 0), at(147, 23, 0),
                                                                          at(146, 16, 0))], 1.2, "front")
    groove("blaster_panel", [rect(at(153, 19.5, 0)[0], at(153, 19.5, 0)[2], 5.6, .8, sk.ARM_LEAN)], 0.9)
    slab("blaster_breech", "G", 142.0, 134.0, 13.5, 25.5, -26.5, -19.0, 1.2)
    for i, off in enumerate((16.6, 22.6)):
        a, b = at(136.0, off, -23.0), at(111.0, off, -23.0)
        add(f"blaster_barrel{i}", "G", rod(a, b, 2.75), True)
        add(f"blaster_ring{i}", "K", rod(at(127.5, off, -23.0), at(125.0, off, -23.0), 3.25), True)
        mouth = rod(at(115.0, off, -23.0), at(108.0, off, -23.0), 3.2) - rod(at(111.5, off, -23.0), at(105.0, off, -23.0), 1.4)
        add(f"blaster_muzzle{i}", "K", mouth, True)


STACK_INBOARD = 9.2           # and moved toward the centre, out of the shoulders' swing
STACK_STOW = 19.0            # stacks are lowered by this much for robot mode and raised again for truck mode


def smokestack():
    """Exhaust stacks as in the references: square base can, slim tube with collars, slanted mouth with a dark opening."""
    before = set(M)
    x, y = ax(416), 23.5
    block("stack_base", "W", [(405.5, 150), (426.5, 150), (428.5, 157), (428.5, 183), (424.5, 189), (408, 189), (404, 183),
                              (404, 157)], 17.5, 30.0, 2.0, 2.0)
    slot = A([(408.5, 156), (413.5, 156), (413.5, 181), (408.5, 181)])
    inlay("stack_base_slot", "stack_base", "K", slot, slot, 1.4, 0.8, "front")
    groove("stack_base", [rect(ax(421.5), Z(v), 4.2, .8) for v in (161, 166, 171, 176)] + seam([(416, 153), (416, 186)], .6) +
           studs([(408, 153), (424, 153), (424, 185)]), 1.0)
    side = [(20.0, Z(181)), (27.5, Z(181)), (27.5, Z(158)), (20.0, Z(158))]
    plate("stack_shroud", "stack_base", "G", side, 1.2, "outer")
    groove("stack_shroud", [[(21.0, Z(v) - .4), (26.5, Z(v) - .4), (26.5, Z(v) + .4), (21.0, Z(v) + .4)] for v in (164, 170, 176)],
           1.0, "outer")
    plate("stack_base_back", "stack_base", "G", A([(409, 158), (424, 158), (424, 180), (409, 180)]), 1.2, "back")
    groove("stack_base_back", [rect(ax(416.5), Z(v), 4.6, .8) for v in (163, 169, 175)], 1.0, "back")

    def tube(name, col, py0, py1, r):
        add(name, col, rod((x, y, Z(py1)), (x, y, Z(py0)), r), True)

    tube("stack_collar_lo", "G", 146.0, 151.0, 4.9)
    tube("stack_tube", "W", 112.0, 147.0, 3.3)
    tube("stack_band", "G", 126.5, 131.0, 3.9)
    tube("stack_band_lo", "G", 140.0, 142.5, 3.7)
    tube("stack_neck", "G", 108.0, 113.0, 3.9)

    head = armour(A([(408.5, 109), (424, 109), (424.5, 96.5), (422, 94.5), (411, 94.5), (408, 97.5)]), 17.6, 29.4, 0.9, 1.2)
    slant = [(17.0, Z(112)), (31.0, Z(112)), (31.0, Z(93)), (27.0, Z(93)), (17.0, Z(104.5))]
    add("stack_head", "W", head & prism_x(slant, ax(400), ax(435)), True)
    mouth = A([(411.5, 97.5), (421, 97.5), (420.5, 105), (412, 105)])
    inlay("stack_mouth", "stack_head", "K", mouth, mouth, 3.0, 1.9, "front")
    groove("stack_head", seam([(409.5, 107), (423, 107)], .6), 0.8)
    for name in set(M) - before:
        M[name][1] = M[name][1].moved(Location((-STACK_INBOARD, 0, -STACK_STOW)))
