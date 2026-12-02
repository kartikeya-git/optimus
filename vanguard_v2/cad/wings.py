"""
Winged-mode equipment, traced from the winged robot in reference_v17/01_robot_standard_and_winged_updated.webp and
the WING DETAILS (SPREAD) panel of reference_v17/02_winged_360_and_closeups.webp.

Robot print frame (mm, standing pose): +X viewer's right, -Y front, +Z up.  Trace mapping for the right wing:
    x = (u - 600) * 0.31      z = (1015 - v) * 0.31      (u, v = pixels of the 1.9x crop of the winged view)
Depth layers run from y = 46 (front face) to y = 66, all behind the shoulders.  The reference's faction badge is left
as a plain shield.

The drawings measure about 1.4-1.6 times the robot's height from tip to tip; the sheet's caption says 2.4.  This
follows the drawings.
"""
import math

from build123d import Compound, Location, Axis, Box, BuildPart, Locations, Mode, Plane, Vector, chamfer, mirror

import kit
from kit import M, add, armour, disc, groove, inlay, line, plate, rod

K_SCALE = 0.31


def U(u):
    return (u - 600) * K_SCALE


def V(v):
    return (1015 - v) * K_SCALE


SWEEP = 30.0                          # the wings angle back from the shoulders, as the sheet's side views show
PIVOT_X, PIVOT_Y = (910 - 600) * K_SCALE, 52.0                  # sweep about the wing-root hub, which stays put


def stretched(u):
    """Width along the swept wing, chosen so that the FRONT view still matches the traced outline exactly."""
    return PIVOT_X + (U(u) - PIVOT_X) / math.cos(math.radians(SWEEP))


def P(pts):
    return [(stretched(u), V(v)) for u, v in pts]


def seam(pts, w=1.1):
    q = P(pts)
    return [line(a, b, w) for a, b in zip(q, q[1:])]


def studs(pts, size=2.0):
    return [kit.rect(x, z, size, size, 45) for x, z in P(pts)]


def slab(name, col, pts, y0, y1, cf=1.8, cb=1.2):
    add(name, col, armour(P(pts), y0, y1, cf, cb), True)


def prism(pts, y0, y1):
    return kit.prism_y(P(pts), y0, y1)


# blades: (name, colour, outline, y0, y1, root pivot (u, v), drawn angle below level in degrees)
BLADES = [
    ("blade_white_a", "W", [(955, 362), (1004, 378), (1210, 502), (1357, 646), (1228, 592), (1076, 502), (962, 422)],
     50.0, 55.0, (975, 392), 33.0),
    ("blade_white_b", "W", [(960, 416), (1014, 430), (1134, 560), (1208, 698), (1106, 612), (996, 500)],
     53.5, 58.5, (990, 442), 49.0),
    ("blade_white_c", "W", [(958, 440), (1010, 468), (1120, 650), (1172, 757), (1086, 682), (968, 548)],
     57.0, 62.0, (988, 478), 57.0),
    ("blade_red", "A", [(952, 424), (1002, 450), (1056, 590), (1093, 686), (1026, 632), (958, 506)],
     51.5, 56.5, (978, 452), 62.0),
    ("blade_white_d", "W", [(952, 468), (988, 492), (1042, 602), (1054, 668), (1004, 596), (956, 522)],
     55.0, 60.0, (968, 486), 66.0),
    ("blade_white_e", "W", [(1168, 458), (1238, 492), (1320, 566), (1366, 630), (1268, 580), (1178, 505)],
     55.5, 60.5, (1190, 478), 40.0),
    ("blade_dark_a", "K", [(935, 300), (1092, 420), (1336, 562), (1252, 576), (1048, 472), (938, 382)],
     58.0, 64.0, (962, 346), 31.0),
    ("blade_dark_b", "K", [(938, 382), (1062, 520), (1142, 702), (1056, 642), (950, 474)],
     61.0, 66.0, (962, 424), 57.0),
]
BLADE_LAYER = 8.6                     # blades sit wholly behind the panels so they can fold shut past them
MAIN_ANGLE = 28.0                     # drawn droop of the wing's long axis; folding turns everything onto it


def wing():
    # top armour panel with the bent light stripe, front and back
    main = [(922, 142), (956, 103), (1072, 108), (1110, 150), (1206, 232), (1300, 303), (1346, 402), (1294, 399),
            (1180, 342), (1050, 292), (968, 242), (922, 196)]
    slab("wing_main", "B", main, 46.0, 58.0, 2.4, 2.4)
    groove("wing_main", seam([(928, 170), (962, 128), (1062, 132)]) + seam([(1118, 175), (1150, 230)]) +
           seam([(972, 240), (1010, 262), (1060, 268)]) + seam([(1190, 318), (1238, 372)]) +
           studs([(940, 150), (1060, 118), (1195, 240), (1318, 380), (975, 232)]), 1.2)
    groove("wing_main", seam([(928, 170), (962, 128), (1062, 132)]) + studs([(1060, 118), (1195, 240), (1318, 380)]), 1.2, "back")
    # dark channels break the top panel into three armour shells, as drawn
    for i, cutline in enumerate(([(1004, 112), (1020, 140), (1046, 192)], [(1160, 188), (1138, 224), (1122, 262)],
                                 [(1280, 298), (1252, 338), (1230, 356)])):
        left = [(u - 4.5, v) for u, v in cutline]
        channel = P(left + [(u + 4.5, v) for u, v in reversed(cutline)])
        inlay(f"wing_channel{i}", "wing_main", "K", channel, channel, 3.4, 2.4, "front")
    stripe = [(927, 192), (1022, 204), (1236, 362), (1210, 381), (1010, 236), (931, 228)]
    glow = [(934, 201), (1018, 212), (1222, 363), (1210, 372), (1012, 226), (937, 217)]
    for face, tag, y0, y1 in (("front", "f", 44.4, 46.2), ("back", "b", 57.8, 59.6)):
        add(f"wing_stripe_{tag}", "A", prism(stripe, y0, y1) - prism(glow, y0 - 1, y1 + 1), True)
        add(f"wing_glow_{tag}", "L", prism(glow, y0 + (0.4 if tag == "f" else 0.0), y1 - (0.0 if tag == "f" else 0.4)), True)
    ridge = [(960, 108), (1070, 113), (1106, 156), (1204, 238), (1294, 309), (1338, 388), (1284, 322), (1190, 258),
             (1092, 176), (1060, 134), (952, 130)]
    plate("wing_ridge", "wing_main", "B", P(ridge), 1.6, "front")
    for i, block in enumerate(([(1046, 112), (1078, 114), (1104, 148), (1072, 150)],
                               [(1146, 196), (1176, 198), (1232, 247), (1202, 252)])):
        slab(f"wing_toplamp_box{i}", "G", block, 42.6, 47.0, 1.2, 0.4)
        inner = [(block[0][0] + 7, block[0][1] + 7), (block[1][0] - 3, block[1][1] + 8), (block[2][0] - 7, block[2][1] - 6),
                 (block[3][0] + 3, block[3][1] - 8)]
        add(f"wing_toplamp{i}", "L", prism(inner, 41.8, 42.8), True, min_vol=0.05)
    shield = [(1036, 318), (1060, 306), (1086, 322), (1082, 352), (1062, 378), (1042, 350)]

    # second panel below the stripe, with the plain shield
    second = [(930, 214), (1062, 292), (1192, 356), (1304, 404), (1262, 434), (1256, 524), (1134, 500), (1000, 374),
              (946, 330)]
    add("wing_second", "B", armour(P(second), 49.0, 57.6, 2.0, 1.4) - M["wing_main"][1], True)
    add("wing_shield", "W", armour(P(shield), 46.2, 49.6, 1.4, 0.2) - M["wing_main"][1], True)
    groove("wing_shield", seam([(1048, 328), (1062, 366), (1076, 328)], .9), 0.9)
    groove("wing_second", seam([(1010, 340), (1120, 418), (1236, 466)]) + seam([(1112, 420), (1130, 492)]) +
           studs([(960, 315), (1150, 480), (1240, 505)]), 1.4)
    for i, tri in enumerate(([(1108, 432), (1222, 478), (1240, 508), (1140, 488)], [(966, 300), (1036, 354), (1010, 372), (962, 324)])):
        plate(f"wing_inset{i}", "wing_second", "B", P(tri), 1.2, "front")

    # overlapping feather plates stepping down the second panel, each with a pale leading edge
    for i, (col, outline) in enumerate((("B", [(990, 296), (1098, 366), (1200, 430), (1182, 452), (1084, 392), (980, 318)]),
                                        ("G", [(978, 334), (1070, 400), (1152, 472), (1132, 490), (1056, 424), (966, 356)]),
                                        ("B", [(1140, 372), (1244, 422), (1270, 474), (1244, 480), (1222, 444), (1130, 394)]))):
        plate(f"wing_feather{i}", "wing_second", col, P(outline), 2.4 - 0.3 * (i == 1), "front")
        edge = [outline[0], outline[1], outline[2], (outline[2][0] - 4, outline[2][1] + 6),
                (outline[1][0] - 3, outline[1][1] + 7), (outline[0][0] - 2, outline[0][1] + 7)]
        plate(f"wing_feather{i}_edge", f"wing_feather{i}", "W" if col == "B" else "K", P(edge), 0.9, "front")

    # slatted light block at the tip
    tip = [(1246, 418), (1304, 434), (1347, 528), (1290, 523), (1250, 470)]
    add("wing_tip", "G", armour(P(tip), 45.5, 56.0, 2.0, 1.6) - M["wing_second"][1] - M["wing_main"][1], True)
    bed = [(1258, 432), (1298, 444), (1334, 514), (1294, 511), (1260, 468)]
    add("wing_tip_bed", "K", prism(bed, 44.7, 45.7), True)
    for i in range(4):
        v = 440 + i * 18
        add(f"wing_tip_slat{i}", "L", prism([(1262 + i * 9, v), (1296 + i * 9, v + 10), (1299 + i * 9, v + 18), (1265 + i * 9, v + 8)],
                                            44.1, 44.8), True, min_vol=0.05)

    for name, col, outline, y0, y1, _, _ in BLADES:
        body = armour(P(outline), y0 + BLADE_LAYER, y1 + BLADE_LAYER, 1.2, 1.2)
        for other in ("wing_main", "wing_second", "wing_tip"):
            body = body - M[other][1]
        add(name, col, body, True)
        if col == "W":
            tip_pt = max(outline, key=lambda p: p[1])
            root = outline[0]
            mid = ((root[0] + tip_pt[0]) / 2 + 6, (root[1] + tip_pt[1]) / 2)
            groove(name, seam([(root[0] + 22, root[1] + 26), mid, (tip_pt[0] - 12, tip_pt[1] - 22)], 1.0), 1.0)
    # a raised grey rib down each white blade, so the blades read as layered rather than flat
    for name, col, outline, y0, y1, _, _ in BLADES:
        if col != "W" or name not in M:
            continue
        tip_pt = max(outline, key=lambda p: p[1])
        a, b = outline[0], outline[1]
        mid_u, mid_v = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        du, dv = tip_pt[0] - mid_u, tip_pt[1] - mid_v
        norm = math.hypot(du, dv)
        nx, ny = -dv / norm, du / norm

        def along(t, off, mid_u=mid_u, mid_v=mid_v, du=du, dv=dv, nx=nx, ny=ny):
            return (mid_u + du * t + nx * off, mid_v + dv * t + ny * off)

        rib = [along(.16, -9), along(.40, -11), along(.86, -3), along(.86, 1), along(.42, 4), along(.18, 6)]
        plate(f"{name}_rib", name, "G", P(rib), 1.1, "front")

    slit = [(1113, 556), (1129, 556), (1166, 636), (1150, 641)]
    add("wing_blade_slit", "L", prism(slit, 52.6 + BLADE_LAYER, 53.7 + BLADE_LAYER), True, min_vol=0.05)
    M["blade_white_b"][1] = M["blade_white_b"][1] - M["wing_blade_slit"][1]

    # wing root: black mechanical block with a ringed hub on both faces
    root = [(866, 184), (958, 166), (972, 332), (906, 350), (872, 300)]
    body = armour(P(root), 42.0, 58.0, 2.6, 2.6)
    for other in ("wing_main", "wing_second", "blade_dark_a", "blade_dark_b", "blade_white_a"):
        body = body - M[other][1]
    add("wing_root", "K", body, True)
    groove("wing_root", seam([(880, 214), (948, 200)]) + seam([(882, 306), (958, 292)]), 1.8)
    hx, hz = U(910), V(258)
    for tag, y, out in (("f", 42.0, -1.0), ("b", 58.0, 1.0)):
        add(f"wing_hub_{tag}", "G", rod((hx, y - 1.6 * out, hz), (hx, y + 2.0 * out, hz), 9.6), True)
        ring = rod((hx, y + 2.0 * out, hz), (hx, y + 2.9 * out, hz), 7.2) - rod((hx, y, hz), (hx, y + 4.0 * out, hz), 5.4)
        add(f"wing_hub_ring_{tag}", "L", ring, True)
        add(f"wing_hub_cap_{tag}", "K", rod((hx, y + 2.0 * out, hz), (hx, y + 3.6 * out, hz), 3.6), True)


def core():
    """Backpack block: three lamp boxes, mounting arms to the wing roots and the two cannon pylons."""
    def box(name, col, x0, x1, y0, y1, z0, z1, c=2.0, pair_=False):
        add(name, col, armour([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, c, c), pair_)

    box("pack_centre", "K", -12.0, 12.0, 35.2, 60.0, 218.0, 266.0, 3.0)
    box("pack_side", "K", 12.4, 30.0, 36.0, 57.0, 224.0, 260.0, 2.4, True)
    box("pack_keel", "K", -7.0, 7.0, 38.0, 52.0, 194.0, 219.0, 2.0)
    box("pack_cap", "G", -9.0, 9.0, 40.0, 58.0, 265.0, 272.0, 2.0)
    for name, parent, x, z0, z1, pair_ in (("pack_lamp_c", "pack_centre", 0.0, 230.0, 254.0, False),
                                            ("pack_lamp_s", "pack_side", 21.2, 232.0, 252.0, True)):
        bed = [(x - 4.4, z0 - 3), (x + 4.4, z0 - 3), (x + 4.4, z1 + 3), (x - 4.4, z1 + 3)]
        inlay(f"{name}_bed", parent, "G", bed, bed, 2.6, 0.6, "back", pair_)
        add(f"{name}", "L", armour([(x - 2.0, z0), (x + 2.0, z0), (x + 2.0, z1), (x - 2.0, z1)],
                                   59.2 if not pair_ else 56.2, 60.6 if not pair_ else 57.6, .5, .5), pair_)
    groove("pack_centre", [kit.rect(0, z, 18, 1.6) for z in (224.0, 260.0)], 1.8, "back")
    groove("pack_keel", [kit.rect(0, z, 10, 1.6) for z in (200.0, 207.0, 214.0)], 1.6, "back")
    hx, hz = U(910), V(258)
    # two-link wing arm: hinge at the core (ARM_ROOT), elbow (ARM_ELBOW), hub at the wing root.  All three hinge
    # axes are vertical, so the same two links reach both the deployed wing and the folded trailer side wall.
    add("pack_arm_in", "K", rod(ARM_ROOT, ARM_ELBOW, 5.0), True)
    add("pack_arm_root", "G", rod((ARM_ROOT[0], ARM_ROOT[1], ARM_ROOT[2] - 7.0), (ARM_ROOT[0], ARM_ROOT[1], ARM_ROOT[2] + 7.0), 5.0), True)
    add("pack_arm_out", "K", rod(ARM_ELBOW, (hx, 50.0, hz), 4.6), True)
    add("pack_arm_joint", "G", rod((ARM_ELBOW[0], ARM_ELBOW[1], ARM_ELBOW[2] - 6.5), (ARM_ELBOW[0], ARM_ELBOW[1], ARM_ELBOW[2] + 6.5), 6.4), True)
    for i, (r, col) in enumerate(((6.0, "G"), (4.6, "K"), (3.4, "G"))):        # three-stage telescopic cannon post
        stage_a, stage_b = pylon_stage(i, PYLON_BASE, CANNON_BREECH)
        add(f"pack_pylon{i}", col, rod(stage_a, stage_b, r), True)


ARM_ROOT, ARM_ELBOW = (30.0, 50.0, 238.2), (52.0, 50.0, 237.2)
PYLON_BASE = (20.0, 50.0, 258.0)
PYLON_STAGE = 28.0                   # length of each of the three post stages
BARREL_TRAVEL = 45.0                 # the inner barrel and muzzle slide out this far in trailer mode
CANNON_BREECH = (38.0, 56.0, 281.0)
CANNON_MUZZLE = (104.0, -6.0, 311.0)


def pylon_stage(i, base, top):
    """End points of post stage i when the post runs from base to top: the stages share the length evenly."""
    a, b = Vector(*base), Vector(*top)
    length = (b - a).length
    d = (b - a).normalized()
    start = max(0.0, length - PYLON_STAGE) * i / 2.0
    return tuple(a + d * start), tuple(a + d * min(length, start + PYLON_STAGE))


def cannon_axis():
    d = Vector(*CANNON_MUZZLE) - Vector(*CANNON_BREECH)
    return Vector(*CANNON_BREECH), d.normalized(), d.length


def cannon():
    origin, d, length = cannon_axis()
    side = d.cross(Vector(0, 0, 1)).normalized()
    frame = Plane(origin=origin, x_dir=side, z_dir=d)

    def at(s):
        return origin + d * s

    def beam(w, h, s0, s1, c=2.0, lift=0.0):
        mid = at((s0 + s1) / 2) + frame.y_dir * lift
        with BuildPart() as bp:
            with Locations(Plane(origin=mid, x_dir=side, z_dir=d)):
                Box(w, h, s1 - s0)
            chamfer(bp.edges(), c)
        return bp.part

    def tube(s0, s1, r):
        return rod(tuple(at(s0)), tuple(at(s1)), r)

    add("cannon_breech", "G", beam(21.0, 23.0, -16.0, 24.0, 3.4), True)
    add("cannon_hump", "K", beam(13.0, 7.0, -10.0, 14.0, 2.0, 13.8), True)
    for tag, lift in (("a", 12.0), ("b", -12.0)):
        add(f"cannon_breech_lamp_{tag}", "L", beam(11.0, 1.8, -4.0, 16.0, 0.5, lift), True)
    add("cannon_cheek", "A", beam(24.0, 9.0, 2.0, 18.0, 1.8), True)
    shroud = beam(27.0, 19.0, -13.0, 21.0, 4.2) - beam(21.0, 23.0, -16.0, 24.0, 3.4) - beam(24.0, 9.0, 2.0, 18.0, 1.8)
    add("cannon_shroud", "B", shroud, True)                              # blue housing of reference_v18
    for tag, lift in (("hi", 5.2), ("lo", -5.2)):
        glow = beam(1.4, 3.0, -8.0, 14.0, 0.4, lift).moved(Location(side * 13.8))
        glow2 = beam(1.4, 3.0, -8.0, 14.0, 0.4, lift).moved(Location(side * -13.8))
        add(f"cannon_shroud_lamp_{tag}", "L", Compound(children=[glow, glow2]), True)
    bore = tube(30.0, length + 2.0, 5.9)
    add("cannon_barrel", "G", tube(22.0, length - 12.0, 7.4) - bore, True)
    add("cannon_inner", "G", tube(31.0, length - 9.0, 5.6), True)             # slides forward in trailer mode
    for i, (s0, s1, r, col) in enumerate(((24.0, 36.0, 9.4, "K"), (47.0, 54.0, 8.8, "W"), (62.0, 68.0, 8.8, "K"))):
        add(f"cannon_ring{i}", col, tube(s0, s1, r), True)
    muzzle = tube(length - 14.0, length + 4.0, 10.4) - tube(length - 6.0, length + 8.0, 6.0)
    muzzle = muzzle - (tube(length - 6.8, length - 5.0, 12.0) - tube(length - 9.0, length - 3.0, 8.9))
    add("cannon_muzzle", "K", muzzle, True)
    add("cannon_rail", "K", beam(5.0, 4.0, 20.0, 58.0, 1.0, 9.8), True)


def _collect(functions):
    """Build into the shared registry and return [(name, colour, part, group, is_pair)]."""
    M.clear()
    kit.THICK.clear()
    out, done = [], set()
    for group, fn in functions:
        fn()
        for name, (colour, part, is_pair) in M.items():
            if name not in done:
                done.add(name)
                g = "blade" if name.startswith("blade") else group
                out.append((name, colour, part, g, is_pair))
    return out


def masses(swept=True):
    out = _collect((("wing", wing), ("core", core), ("cannon", cannon)))
    if not swept:
        return out
    hinge = Axis((PIVOT_X, PIVOT_Y, 0), (0, 0, 1))
    return [(n, c, p.rotate(hinge, SWEEP) if g in ("wing", "blade") else p, g, pr) for n, c, p, g, pr in out]


def mirrored(items):
    """[(name, colour, part, group, is_pair)] -> [(name, colour, part, group)] with the left side added."""
    out = []
    for name, colour, part, group, is_pair in items:
        if is_pair:
            out.append((f"{name}_R", colour, part, group))
            out.append((f"{name}_L", colour, mirror(part, about=Plane.YZ), group))
        else:
            out.append((name, colour, part, group))
    return out


def build():
    """Winged equipment in its deployed pose on the standing robot."""
    return mirrored(masses())


def fold_wing(name, part):
    """Close the fan of one right-wing piece onto the wing's long axis (still in the wing's own x-z plane)."""
    base = name[:-4] if name.endswith("_rib") else name                  # a blade's raised rib folds with it
    for blade, _, _, _, _, pivot, angle in BLADES:
        if base == blade or (name == "wing_blade_slit" and blade == "blade_white_b"):
            axis = Axis((stretched(pivot[0]), 0, V(pivot[1])), (0, 1, 0))
            return part.rotate(axis, -(angle - MAIN_ANGLE))          # +y rotation lowers +x: negative raises the tip
    return part
