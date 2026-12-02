"""
THE TRAILER, from reference_v18 (03 front + top, 04 hero), and its coupling to the tractor.

Two groups of pieces:
  tframe   stays behind in winged mode: front boxes, coupler + kingpin, roof, floor, skirt, tail, 3 axles, 6 wheels
  equipment (wing, blade, core, cannon)  THE SAME PIECES the winged robot wears (wings.masses), only re-posed by the
           joints below.  Nothing is rebuilt for trailer mode:
             wing    two-link arm (two vertical hinges) + hub (yaw + spin) lays each wing flat as a side wall, root
                     forward; each blade closes about its own pin while the pin slides up a slot
             core    the backpack stands upright behind the front boxes
             cannon  three-stage telescopic post + ball seat lays the cannons on the roof, barrels slid out 45 mm

Print mm, tractor coordinates: +X right, y = 0 at the tractor's bumper (+Y rearward), z = 0 on the road.
"""
import contextlib
import io
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Axis, Location, Plane, Vector, mirror

import kit  # noqa: E402
import truckform as tf  # noqa: E402
import voxel  # noqa: E402
import wings  # noqa: E402
from kit import add, carve, groove, inlay, mirror_x, plate, prism_x, prism_y, prism_z, rect, rod  # noqa: E402
from truckform import box, cyl  # noqa: E402

KINGPIN_Y = tf.sy(1258)                     # the tractor's fifth-wheel centre
FIFTH_TOP = 70.0
AXLES = (381.0, 429.0, 477.0)
REAR = 507.0
OUT = 63.5                                  # outer face of the side walls
ROOF = 157.0

# ------------------------------------------------------------------------------------------ equipment joint poses
LEVEL = 32.6                                # spin on the hub that brings the light stripe level
HUB_FLAT = (wings.PIVOT_X, wings.PIVOT_Y, wings.V(258))
HUB_T = (OUT + 0.9 + 44.4 - wings.PIVOT_Y, 268.0, 87.0)     # right hub on the trailer: wing face 0.9 mm proud of the wall line
CORE_SHIFT = (0.0, 233.0, HUB_T[2] - HUB_FLAT[2])            # core stands upright, lamp faces rearward
BLADE_SLIDE = {"blade_white_a": 9.2, "blade_white_b": 18.1, "blade_white_c": 35.5, "blade_red": 27.3, "blade_white_d": 32.6,
               "blade_dark_a": 3.5, "blade_dark_b": 21.0}      # how far each blade pin rides up its slot to stow
BREECH_T = (25.7, 330.0, 167.0)             # cannon seat on the roof


def core_point(p):
    return tuple(a + b for a, b in zip(p, CORE_SHIFT))


def arm_elbow_t():
    """Planar two-link solve: elbow position that joins the core hinge to the stowed wing hub (inward solution)."""
    j0, hub = core_point(wings.ARM_ROOT), HUB_T
    l1 = math.dist(wings.ARM_ROOT[:2], wings.ARM_ELBOW[:2])
    l2 = math.dist(wings.ARM_ELBOW[:2], HUB_FLAT[:2])
    d = math.dist(j0[:2], hub[:2])
    assert abs(l2 - l1) <= d <= l1 + l2, f"wing hub out of reach: {d:.1f}"
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(l1 * l1 - a * a)
    ux, uy = (hub[0] - j0[0]) / d, (hub[1] - j0[1]) / d
    options = [(j0[0] + a * ux - s * h * uy, j0[1] + a * uy + s * h * ux) for s in (1, -1)]
    x, y = min(options)
    return (x, y, wings.ARM_ELBOW[2] + CORE_SHIFT[2])


def swing_z(part, pivot, to, angle_from, angle_to):
    """Turn about a vertical hinge at `pivot` and carry that hinge to `to`."""
    return part.rotate(Axis(pivot, (0, 0, 1)), angle_to - angle_from).moved(Location(Vector(*to) - Vector(*pivot)))


def heading(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def segment_move(part, a0, b0, a1, b1):
    """Rigid motion taking segment a0->b0 onto the line a1->b1 (a0 onto a1)."""
    d0, d1 = (Vector(*b0) - Vector(*a0)).normalized(), (Vector(*b1) - Vector(*a1)).normalized()
    axis = d0.cross(d1)
    out = part
    if axis.length > 1e-9:
        ang = math.degrees(math.acos(max(-1.0, min(1.0, d0.dot(d1)))))
        out = part.rotate(Axis(a0, tuple(axis.normalized())), ang)
    return out.moved(Location(Vector(*a1) - Vector(*a0)))


def cannon_move():
    origin, d, _ = wings.cannon_axis()
    def frame(o, axis):
        return Location(Plane(origin=tuple(o), x_dir=tuple(Vector(*tuple(axis)).cross(Vector(0, 0, 1)).normalized()), z_dir=tuple(axis)))
    return frame(BREECH_T, (0.0, -1.0, 0.0)) * frame(origin, tuple(d)).inverse()


def wing_pose(name, part):
    """Right wing piece: flat wing frame (as authored) -> trailer side wall."""
    q = wings.fold_wing(name, part)
    q = q.rotate(Axis(HUB_FLAT, (0, 1, 0)), -LEVEL)
    base = "blade_white_b" if name == "wing_blade_slit" else name.replace("_rib", "")
    q = q.moved(Location((0.0, 0.0, BLADE_SLIDE.get(base, 0.0))))                 # blade pin rides up its slot
    q = q.rotate(Axis(HUB_FLAT, (0, 0, 1)), 90.0)
    return q.moved(Location(Vector(*HUB_T) - Vector(*HUB_FLAT)))


def equipment_masses():
    with contextlib.redirect_stdout(io.StringIO()):
        return wings.masses(swept=False)


def stowed_equipment():
    elbow = arm_elbow_t()
    base_t = core_point(wings.PYLON_BASE)
    move_cannon = cannon_move()
    out = []
    for name, colour, part, group, is_pair in equipment_masses():
        if group in ("wing", "blade"):
            q = wing_pose(name, part)
        elif group == "cannon":
            q = part.moved(move_cannon)
            if name in ("cannon_inner", "cannon_muzzle"):
                q = q.moved(Location((0.0, -wings.BARREL_TRAVEL, 0.0)))
        elif name in ("pack_arm_in", "pack_arm_root"):
            q = swing_z(part, wings.ARM_ROOT, core_point(wings.ARM_ROOT), heading(wings.ARM_ROOT, wings.ARM_ELBOW),
                        heading(core_point(wings.ARM_ROOT), elbow))
        elif name in ("pack_arm_out", "pack_arm_joint"):
            q = swing_z(part, wings.ARM_ELBOW, elbow, heading(wings.ARM_ELBOW, HUB_FLAT), heading(elbow, HUB_T))
        elif name.startswith("pack_pylon"):
            i = int(name[-1])
            a0, b0 = wings.pylon_stage(i, wings.PYLON_BASE, wings.CANNON_BREECH)
            a1, b1 = wings.pylon_stage(i, base_t, BREECH_T)
            q = segment_move(part, a0, b0, a1, b1)
        else:
            q = part.moved(Location(CORE_SHIFT))
        out.append((name, colour, q, group, is_pair))
    return wings.mirrored(out)


def pivot_report():
    """Every wing-arm hinge must meet its partner exactly in trailer mode (the same links as in winged mode)."""
    elbow = arm_elbow_t()
    rows = []
    for label, a, b, length in (("arm inner link", core_point(wings.ARM_ROOT), elbow, math.dist(wings.ARM_ROOT[:2], wings.ARM_ELBOW[:2])),
                                ("arm outer link", elbow, HUB_T, math.dist(wings.ARM_ELBOW[:2], HUB_FLAT[:2]))):
        rows.append((label, abs(math.dist(a[:2], b[:2]) - length)))
    hub_via_wing = wing_pose("probe", rod((HUB_FLAT[0], HUB_FLAT[1] - 0.5, HUB_FLAT[2]), (HUB_FLAT[0], HUB_FLAT[1] + 0.5, HUB_FLAT[2]), 0.5)).bounding_box().center()
    rows.append(("wing hub (wing side vs arm side)", (hub_via_wing - Vector(*HUB_T)).length))
    reach = (Vector(*BREECH_T) - Vector(*core_point(wings.PYLON_BASE))).length
    rows.append(("cannon post beyond its 3 stages", max(0.0, reach - (3 * wings.PYLON_STAGE - 2 * 5.0))))
    return rows


# ------------------------------------------------------------------------------------------------ frame
def slats_front(name, x0, x1, z0, z1, n):
    step = (z1 - z0) / n
    groove(name, [rect((x0 + x1) / 2, z0 + step * (i + 0.5), x1 - x0, step * 0.42) for i in range(n)], depth=2.0, face="front")


def front_block():
    outline = [(19.0, 76.0), (56.0, 74.0), (63.0, 82.0), (63.5, 138.0), (56.0, 150.0), (19.0, 150.0)]
    shell = kit.armour(outline, 206.0, 241.0, 3.5, 1.0)
    add("tframe_box", "B", shell, True)
    vent = rect(41.5, 104.0, 34.0, 46.0)
    inlay("tframe_box_vent", "tframe_box", "K", vent, vent, depth=4.0, setback=3.0)
    for i in range(6):
        add(f"tframe_box_louvre{i}", "B", box(25.0, 58.0, 206.6, 209.4, 84.0 + i * 7.4, 87.4 + i * 7.4, 0.7), True)
    bed = rect(40.0, 137.0, 33.0, 12.5)
    inlay("tframe_box_lampbed", "tframe_box", "K", bed, bed, depth=2.0, setback=0.9)
    for i, z in enumerate((133.0, 137.4, 141.8)):
        add(f"tframe_box_lamp{i}", "L", box(26.0, 54.0, 206.4, 207.4, z - 1.3, z + 1.3, 0.3), True)
    cap = kit.armour([(38.0, 148.0), (55.0, 148.0), (62.0, 139.0), (63.6, 139.0), (63.6, 150.0), (56.0, ROOF - 2), (38.0, ROOF - 2)], 207.0, 241.0, 1.5, 1.0)
    add("tframe_box_cap", "W", cap - shell, True)
    groove("tframe_box", [[(a, z), (b, z), (b, z + 1.2), (a, z + 1.2)] for a, b, z in ((212.0, 236.0, 96.0), (212.0, 236.0, 128.0))],
           depth=0.8, face="outer")
    side_vent = [(214.0, 100.0), (234.0, 100.0), (230.0, 122.0), (214.0, 122.0)]
    inlay("tframe_box_sidevent", "tframe_box", "K", side_vent, side_vent, depth=2.2, setback=1.2, face="outer")
    for i in range(3):
        add(f"tframe_box_sideslat{i}", "B", box(61.0, 63.0, 215.0, 231.0, 103.0 + 6.4 * i, 106.0 + 6.4 * i, 0.5), True)
    add("tframe_neck", "K", box(-19.2, 19.2, 214.0, 241.0, 96.0, 119.0, 2.0), False)
    nose = kit.armour([(-18.8, 118.0), (18.8, 118.0), (18.8, 146.0), (12.0, 153.0), (-12.0, 153.0), (-18.8, 146.0)], 202.0, 241.0, 3.0, 1.0)
    add("tframe_centre", "G", nose, False)
    hatch = rect(0.0, 132.0, 23.0, 20.0)
    inlay("tframe_centre_hatch", "tframe_centre", "W", hatch, hatch, depth=1.4, setback=0.35)
    groove("tframe_centre_hatch", [rect(0.0, 138.0, 14.0, 1.4), rect(0.0, 126.0, 14.0, 1.4)], depth=0.5)
    add("tframe_beam", "K", box(-42.0, 42.0, 232.0, 241.6, 74.0, 98.0, 1.6), False)


def coupler():
    add("tframe_coupler", "A", C_yz([(214.0, 76.0), (222.0, 71.0), (262.0, 71.0), (262.0, 96.0), (222.0, 96.0), (214.0, 90.0)], 16.0), False)
    for face, tag in (("outer", "R"), ("inner", "L")):
        bed = [(224.0, 77.0), (236.0, 77.0), (236.0, 90.0), (224.0, 90.0)]
        inlay(f"tframe_coupler_bed{tag}", "tframe_coupler", "K", bed, bed, depth=1.8, setback=0.9, face=face, pair_=False)
        glow = [(226.5, 79.0), (233.5, 79.0), (233.5, 88.0), (226.5, 88.0)]
        plate(f"tframe_coupler_lamp{tag}", f"tframe_coupler_bed{tag}", "L", glow, 0.7, face=face, pair_=False)
    add("tframe_ram", "G", cyl((0.0, 198.0, 83.5), (0, 1, 0), 7.2, 34.0, 1.0), False)
    for i, y in enumerate((183.0, 212.0)):
        add(f"tframe_ram_collar{i}", "G", cyl((0.0, y, 83.5), (0, 1, 0), 8.8, 4.6, 1.0), False)
    add("tframe_kingplate", "K", box(-15.0, 15.0, KINGPIN_Y - 14.0, 262.0, FIFTH_TOP + 0.1, 72.0, 0.4), False)
    # kingpin: neck rides in the fifth wheel's slot and clicks past its two nibs; the flange stops it lifting out
    add("tframe_kingpin", "G", cyl((0.0, KINGPIN_Y, (64.0 + FIFTH_TOP + 0.4) / 2), (0, 0, 1), 3.0, FIFTH_TOP + 0.4 - 64.0, 0.0), False)
    add("tframe_kingflange", "G", cyl((0.0, KINGPIN_Y, 63.0), (0, 0, 1), 4.5, 2.0, 0.4), False)


def C_yz(side, half):
    return prism_x(side, -half, half)


def spine():
    deck = box(-41.4, 41.4, 241.0, 449.0, ROOF - 7.0, ROOF - 1.0, 1.5)
    for sgn in (1, -1):                                        # clearance windows for the cannon posts
        deck = deck - box(sgn * 23.0 - 10.5, sgn * 23.0 + 10.5, 284.0, 350.0, ROOF - 20.0, ROOF + 20.0, 0.0)
    deck = deck - box(-12.4, 12.4, 268.0, 296.0, ROOF - 40.0, ROOF - 4.0, 0.0)
    add("tframe_deck", "K", deck, False)
    for i, (y0, y1) in enumerate(((243.0, 281.0), (342.0, 392.0), (396.0, 447.0))):
        add(f"tframe_roof_side{i}", "W", C_roof([(26.0, y0), (36.0, y0), (41.6, y0 + 7), (41.6, y1 - 7), (36.0, y1), (26.0, y1)], ROOF - 1.6, ROOF + 1.4), True)
        add(f"tframe_roof_mid{i}", "G", box(-24.0, 24.0, y0 + 3, y1 - 3, ROOF - 1.6, ROOF - 0.2, 0.6) - box(-1.0, 1.0, y0, y1, ROOF - 3, ROOF + 3, 0), False)
        groove(f"tframe_roof_side{i}", [[(29.0, y0 + 14), (39.0, y0 + 14), (39.0, y0 + 15.4), (29.0, y0 + 15.4)],
                                        [(29.0, y1 - 15), (39.0, y1 - 15), (39.0, y1 - 13.6), (29.0, y1 - 13.6)]], depth=0.8, face="top")
    for y, tag in ((228.0, "front"), (322.0, "rear")):          # cannon cradles: the barrels and breeches rest here
        z0, z1 = (146.0, 149.4) if tag == "rear" else (149.2, 159.5)
        add(f"tframe_cradle_{tag}", "K", box(15.0, 36.0, y - 4.0, y + 4.0, z0, z1, 1.0), True)

    floor = box(-32.6, 32.6, 272.0, 449.0, 62.8, 67.0, 1.0) - box(-31.0, 31.0, 266.0, 296.0, 30.0, 90.0, 0.0)
    add("tframe_floor", "K", floor, False)
    for i, y in enumerate((300.0, 340.0)):
        add(f"tframe_post{i}", "K", box(-6.0, 6.0, y - 4.0, y + 4.0, 60.0, ROOF - 6.0, 1.2), False)
    add("tframe_corepost", "K", box(-6.0, 6.0, 294.8, 299.0, 64.0, ROOF - 6.0, 0.8), False)


def C_roof(plan, z0, z1):
    return prism_z(plan, z0, z1)


def side_styling(prefix, side, col="B"):
    add(prefix, col, prism_x(side, 56.0, OUT), True)


def tail_box():
    side = [(445.0, 66.0), (458.0, 62.0), (499.0, 62.0), (REAR, 76.0), (REAR, 150.0), (497.0, ROOF), (445.0, ROOF)]
    pocket = box(38.0, 51.6, 440.0, 470.5, 66.0, 111.0, 0.0)           # the two longest blade tips stow in here
    add("tframe_tail", "B", prism_x(side, 41.9, OUT) - pocket, True)
    plate("tframe_tail_red", "tframe_tail", "A", [(445.0, 134.0), (REAR, 134.0), (REAR, 147.0), (497.0, 152.0), (445.0, 152.0)], 1.2, face="outer")
    plate("tframe_tail_glow", "tframe_tail_red", "L", [(447.0, 141.0), (501.0, 141.0), (501.0, 144.4), (447.0, 144.4)], 0.7, face="outer")
    plate("tframe_tail_white", "tframe_tail", "W", [(445.0, 70.0), (474.0, 70.0), (492.0, 88.0), (REAR, 88.0), (REAR, 97.0), (488.0, 97.0), (470.0, 79.0), (445.0, 79.0)], 1.2, face="outer")
    groove("tframe_tail", [[(452.0, 108.0), (498.0, 108.0), (498.0, 109.4), (452.0, 109.4)], [(470.0, 108.0), (471.4, 108.0), (471.4, 132.0), (470.0, 132.0)]], depth=0.8, face="outer")
    vlamp = [(498.0, 104.0), (503.0, 104.0), (503.0, 130.0), (498.0, 130.0)]
    inlay("tframe_tail_lampbed", "tframe_tail", "A", vlamp, vlamp, depth=1.4, setback=0.2, face="outer")
    plate("tframe_tail_lamp", "tframe_tail_lampbed", "L", [(499.2, 106.0), (501.8, 106.0), (501.8, 128.0), (499.2, 128.0)], 0.7, face="outer")
    add("tframe_rearwall", "B", box(-42.2, 42.2, 497.0, REAR, 26.0, ROOF - 1.0, 2.0), False)
    panel = rect(0.0, 108.0, 58.0, 70.0)
    inlay("tframe_rear_panel", "tframe_rearwall", "G", panel, panel, depth=2.0, setback=1.0, face="back", pair_=False)
    groove("tframe_rear_panel", [rect(0.0, z, 48.0, 2.2) for z in range(86, 134, 9)] + [rect(0.0, 108.0, 1.6, 66.0)], depth=0.8, face="back")
    for sgn, tag in ((1, "R"), (-1, "L")):
        add(f"tframe_rear_lamp{tag}", "L", box(sgn * 52.0 - 7.0, sgn * 52.0 + 7.0, REAR - 0.6, REAR + 1.2, 68.0, 75.0, 0.5), False)
        add(f"tframe_rear_lampred{tag}", "A", box(sgn * 52.0 - 7.0, sgn * 52.0 + 7.0, REAR - 0.6, REAR + 1.2, 77.0, 84.0, 0.5), False)


def skirt():
    side = [(322.0, 42.0), (336.0, 18.0), (354.0, 18.0), (354.0, 61.6), (322.0, 61.6)]
    add("tframe_skirt", "G", prism_x(side, 40.0, 58.0), True)
    belly = [(322.0, 63.0), (322.0, 40.0), (336.0, 22.0), (354.0, 22.0), (354.0, 63.0)]
    add("tframe_belly", "G", prism_x(belly, -40.2, 40.2), False)
    bed = [(331.0, 27.0), (352.0, 27.0), (352.0, 36.0), (331.0, 36.0)]
    inlay("tframe_skirt_lampbed", "tframe_skirt", "A", bed, bed, depth=1.6, setback=0.2, face="outer")
    plate("tframe_skirt_lamp", "tframe_skirt_lampbed", "L", [(333.0, 29.0), (350.0, 29.0), (350.0, 34.0), (333.0, 34.0)], 0.7, face="outer")
    groove("tframe_skirt", [[(340.0, 42.0), (352.0, 42.0), (352.0, 43.4), (340.0, 43.4)], [(338.0, 48.0), (339.4, 48.0), (339.4, 60.0), (338.0, 60.0)]], depth=0.8, face="outer")
    rail = [(322.0, 57.0), (330.0, 49.0), (355.0, 49.0), (368.0, 62.4), (445.0, 62.4), (445.0, 66.0), (366.0, 66.0), (353.0, 53.5), (332.0, 53.5), (326.0, 61.6), (322.0, 61.6)]
    add("tframe_rail", "W", prism_x(rail, 55.0, OUT + 0.6), True)
    # fender over the three axles, one scalloped piece with an arch cut round each tyre
    fender = prism_x([(354.0, 20.0), (354.0, 56.0), (366.0, 62.0), (REAR - 8.0, 62.0), (REAR, 52.0), (REAR, 26.0)], 44.0, OUT)
    for ay in AXLES:
        fender = fender - cyl((50.0, ay, 23.4), (1, 0, 0), 25.0, 60.0, 0.0) - box(38.0, 70.0, ay - 25.0, ay + 25.0, -5.0, 23.4, 0.0)
    add("tframe_fender", "W", fender, True)
    for i, y in enumerate((405.0, 453.0)):
        plate(f"tframe_fender_lamp{i}", "tframe_fender", "L", [(y - 3.0, 49.0), (y + 3.0, 49.0), (y + 1.6, 56.0), (y - 1.6, 56.0)], 0.8, face="outer")


def running_gear():
    add("tframe_rail_lo", "K", box(12.0, 22.0, 340.0, REAR - 4.0, 28.0, 55.0, 1.4), True)
    groove("tframe_rail_lo", [[(y, 36.0), (y + 16.0, 36.0), (y + 16.0, 46.0), (y, 46.0)] for y in range(352, 480, 24)], depth=1.4, face="outer")
    for i, ay in enumerate(AXLES):
        add(f"tframe_axle{i}", "K", cyl((0.0, ay, 23.4), (1, 0, 0), 3.6, 2 * (tf.TRACK_OUT - tf.WHEEL_W) + 6.0, 0.6), False)
        add(f"tframe_hanger{i}", "K", box(11.0, 23.0, ay - 6.0, ay + 6.0, 20.0, 30.0, 1.6), True)
    add("tframe_cross", "K", box(-12.4, 12.4, 400.0, 409.0, 30.0, 55.0, 1.2), False)
    tyre, rim, cap = tf.wheel_parts()
    x = tf.TRACK_OUT - tf.WHEEL_W / 2
    for i, ay in enumerate(AXLES):
        for nm, col, solid in (("tyre", "K", tyre), ("rim", "G", rim), ("cap", "G", cap)):
            add(f"tframe_{nm}{i}", col, solid.moved(Location((x, ay, 23.4))), True)


def simplify(points, tol):
    """Ramer-Douglas-Peucker: drop the points that lie within tol of the straight line."""
    if len(points) < 3:
        return points
    (x0, y0), (x1, y1) = points[0], points[-1]
    length = math.hypot(x1 - x0, y1 - y0) or 1.0
    dist = [abs((y1 - y0) * x - (x1 - x0) * y + x1 * y0 - y1 * x0) / length for x, y in points[1:-1]]
    i = max(range(len(dist)), key=dist.__getitem__) + 1
    if dist[i - 1] <= tol:
        return [points[0], points[-1]]
    return simplify(points[: i + 1], tol)[:-1] + simplify(points[i:], tol)


def wing_edges(equipment, y0, y1, step=3.0):
    """Lower and upper outline (side view) of the stowed right wing's outer panels, sampled along y."""
    keys = voxel.union([voxel.fill(p) for n, c, p, g, *rest in equipment if g == "wing" and n.endswith("_R")])
    pts = voxel.centres_of(keys, 1.0)
    pts = pts[pts[:, 0] > 50.0]                         # only what shows in the wall plane
    lower, upper = [], []
    y = y0
    while y <= y1 + 1e-6:
        near = pts[(pts[:, 1] >= y - step) & (pts[:, 1] <= y + step)]
        lower.append((y, float(near[:, 2].min()) - 0.5 if len(near) else None))
        upper.append((y, float(near[:, 2].max()) + 0.5 if len(near) else None))
        y += step
    return lower, upper


def side_fill(equipment):
    """Frame panels that close the side wall AROUND the wing: their edges are the wing's own outline, 1 mm clear,
    so each wing still swings straight out."""
    y0, y1 = 241.3, 446.7
    lower, upper = wing_edges(equipment, y0, y1)
    low = [(y, min(max((z - 2.2) if z is not None else 112.0, 64.5), 112.0)) for y, z in lower]
    high = [(y, max(min((z + 3.2) if z is not None else 118.0, ROOF - 4.0), 112.0)) for y, z in upper]
    low, high = simplify(low, 1.3), simplify(high, 1.3)
    add("tframe_sidelow", "B", prism_x([(y0, 61.8)] + low + [(y1, 61.8)], 56.0, OUT - 0.3), True)
    add("tframe_sidehigh", "B", prism_x([(y0, ROOF - 1.7)] + high + [(y1, ROOF - 1.7)], 56.0, OUT - 0.3), True)
    band_top = [(y, z) for y, z in low]
    band = band_top + [(y, max(z - 6.5, 62.2)) for y, z in reversed(band_top)]
    plate("tframe_sidelow_band", "tframe_sidelow", "W", band, 1.3, face="outer")
    eave = [(y, z) for y, z in high] + [(y, min(z + 5.0, ROOF - 2.0)) for y, z in reversed(high)]
    plate("tframe_sidehigh_red", "tframe_sidehigh", "A", [(y0, ROOF - 8.0), (300.0, ROOF - 8.0), (310.0, ROOF - 2.0), (y0, ROOF - 2.0)], 1.2, face="outer")
    plate("tframe_sidehigh_eave", "tframe_sidehigh", "W", [(330.0, ROOF - 7.0), (y1, ROOF - 7.0), (y1, ROOF - 2.0), (338.0, ROOF - 2.0)], 1.2, face="outer")
    for i, y in enumerate((262.0, 410.0)):
        plate(f"tframe_sidelow_lampbed{i}", "tframe_sidelow", "A", [(y, 62.6), (y + 22.0, 62.6), (y + 22.0, 69.4), (y, 69.4)], 0.9, face="outer")
        plate(f"tframe_sidelow_lamp{i}", f"tframe_sidelow_lampbed{i}", "L", [(y + 2.0, 64.2), (y + 20.0, 64.2), (y + 20.0, 67.8), (y + 2.0, 67.8)], 0.7, face="outer")
    # dark inner wall behind the blades, slotted for the wing arms, so nothing shows through
    liner = box(30.4, 32.8, 297.6, 446.8, 63.0, ROOF - 7.2, 0.5)
    add("tframe_liner", "K", liner, True)
    groove("tframe_liner", [[(a, 70.0), (a + 2.0, 70.0), (a + 2.0, 144.0), (a, 144.0)] for a in range(312, 444, 18)], depth=1.0, face="outer")


def rear_roof():
    add("tframe_rearcap", "B", box(-41.7, 41.7, 449.2, 497.0, ROOF - 7.0, ROOF - 1.0, 1.4), False)
    add("tframe_rearcap_white", "W", prism_z([(-30.0, 452.0), (30.0, 452.0), (36.0, 462.0), (36.0, 494.0), (-36.0, 494.0), (-36.0, 462.0)], ROOF - 1.6, ROOF + 2.0), False)
    hatch = [(-14.0, 466.0), (14.0, 466.0), (14.0, 488.0), (-14.0, 488.0)]
    inlay("tframe_rearcap_hatch", "tframe_rearcap_white", "G", hatch, hatch, depth=1.2, setback=0.3, face="top", pair_=False)
    for sgn, tag in ((1, "R"), (-1, "L")):
        add(f"tframe_rearcap_red{tag}", "A", box(sgn * 52.0 - 9.0, sgn * 52.0 + 9.0, 462.0, 500.0, ROOF - 1.4, ROOF + 2.2, 1.2), False)


def landing_legs(down):
    foot_z = 0.0 if down else 18.4
    add("tframe_leg", "K", box(27.0, 33.0, 337.0, 345.0, foot_z + 2.0, foot_z + 40.0, 1.0), True)
    add("tframe_legfoot", "G", box(23.0, 37.0, 334.0, 348.0, foot_z, foot_z + 3.2, 0.8), True)


def frame_pieces(equipment, legs_down=False):
    kit.M.clear()
    kit.THICK.clear()
    kit.WARP = None
    for section in (front_block, coupler, spine, tail_box, skirt, running_gear):
        section()
    side_fill(equipment)
    rear_roof()
    landing_legs(legs_down)
    out = []
    for name, (colour, part, is_pair) in kit.M.items():
        if is_pair:
            out.append((f"{name}_R", colour, part, "tframe"))
            out.append((f"{name}_L", colour, mirror(part, about=Plane.YZ), "tframe"))
        else:
            out.append((name, colour, part, "tframe"))
    return out


def build(mode="trailer", verbose=False):
    """mode: trailer (standing alone) or convoy (coupled to the tractor)."""
    tractor = tf.build(verbose=verbose) if mode == "convoy" else []
    equipment = stowed_equipment()
    frame = frame_pieces(equipment, legs_down=(mode == "trailer"))
    if verbose:
        print(f"  built trailer frame: {len(frame)} pieces", flush=True)
    if verbose:
        for label, error in pivot_report():
            print(f"  hinge check  {label:34s} {error:.4f} mm")
    return tractor + frame + equipment
