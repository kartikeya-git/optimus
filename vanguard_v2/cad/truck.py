"""
Vanguard V2 TRUCK MODE - shape stage (appearance only, no truck hinges yet).

Truck frame (print mm): x right, -y forward, y = 0 at the front bumper face, z = 0 on the road.

Two kinds of geometry:
  robot parts  - the real robot bodies moved to their truck positions (nothing is reshaped), so what fits and what
                 clashes is visible and measurable;
  new parts    - cab, hood, bumper, front axle beam, fifth wheel and stack risers, shaped from your truck sheet.
                 They do not exist on the robot yet; where they stow in robot mode is NOT designed.
Layout follows the TRUCK (CAB) STANDALONE views in .user_uploaded/media_1795869372253_8e25bb90.jpg and
reference_v16/01_truck_and_convoy.webp.
"""
import contextlib
import io
import math

from build123d import Axis, Box, Location, Vector

import kit
import legs  # noqa: F401  (legs.WHEEL_BACK sets the axle height)
import model
import skeleton as sk
from kit import M, add, armour, groove, inlay, line, plate, prism_x, rect, rod

FOOT_TILT = 6.0                                    # ankle pitch in truck mode, to lift the tail off the road
HIP_SLIDE = 15.2                                  # each hip moves this far outward for truck mode (your choice)
WHEEL_R = 31.5 * kit.K / 2                        # all six robot wheels are the same size in the updated design
LEG_AXIS_Z = WHEEL_R + (legs.WHEEL_BACK - sk.LEG_Y) * kit.K      # height of the horizontal leg axis
Y_HIP = 124.0                                     # hip position behind the bumper
HIP_Z = sk.HIP[2] * kit.K
ANKLE_Z = (sk.HIP[2] - math.hypot(sk.ANKLE[0] - sk.HIP[0], sk.ANKLE[2] - sk.HIP[2])) * kit.K

FRONT_AXLE_Y = 40.0
SHOULDER_WHEEL_ROBOT = (68.0 * kit.K, 4.0 * kit.K, 196.0 * kit.K)    # wheel centre while standing (shoulder.WHEEL_C)
FRONT_X = 61.2                        # in truck mode the wheel slides inward so its track matches the rear wheels
BUMPER_BACK = 8.0
TRACK_OUTER = 43.15 + HIP_SLIDE + 19.5 / 2        # outer face of the rear tyres

CHEST_MOVE = (0.0, 55.4, -181.0)                  # chest stands upright as the nose: grille and lit blocks face forward
HEAD_EXTRA = (0.0, 20.0, -10.0)                   # head slides back and down out of sight inside the cab
SHOULDER_MOVE = (0.0, 40.0, -214.0)               # shoulder canopies drop over the front wheels as fenders
WHEEL_SLIDE_IN = SHOULDER_WHEEL_ROBOT[0] - FRONT_X                  # and each wheel moves this far inward under them
ARM_MOVE = (-5.5, 310.5, 45.0)                    # arms turn to point back and lie along the chassis as side boxes
STACK_MOVE = (19.5, 81.5, -120.5)                  # stacks stand behind the cab


def _lower(part, side):
    """Pelvis and legs: waist turned 180 and hips swung 90, so the legs lie flat pointing back, wheels down."""
    q = part.rotate(Axis.Z, 180).rotate(Axis.X, 90)
    return q.moved(Location((-side * HIP_SLIDE, Y_HIP + HIP_Z, LEG_AXIS_Z + sk.LEG_Y * kit.K - 0.0)))


def robot_parts():
    """The robot's own pieces in truck position -> [(name, colour, part, body)].  The rifle is left out (no stowage
    designed yet)."""
    with contextlib.redirect_stdout(io.StringIO()):
        display = model.build()
    neutral = model.export_scale(model.neutral(display))
    body_of = dict(model.BODY)
    out = []
    for name, colour, part in neutral:
        body = body_of[name]
        side = -1 if name.endswith("_L") else 1 if name.endswith("_R") else 0
        mirror_x = side or 1
        if body == "rifle":
            continue
        if name.startswith("stack"):
            body = "stack"
            dx, dy, dz = STACK_MOVE
            part = part.moved(Location((side * dx, dy, dz)))
        elif body in ("thigh", "shin", "wheel_front", "wheel_rear"):
            part = _lower(part, side)
        elif body in ("foot", "ankle_flap"):
            ankle = (0, Y_HIP + HIP_Z - ANKLE_Z, LEG_AXIS_Z)
            part = _lower(part, side).rotate(Axis(ankle, (1, 0, 0)), FOOT_TILT)
        elif body in ("pelvis", "waist_rotor", "skirt"):
            part = _lower(part, 0)
        elif body == "chest":
            part = part.moved(Location(CHEST_MOVE))
        elif body == "head":
            part = part.moved(Location(tuple(a + b for a, b in zip(CHEST_MOVE, HEAD_EXTRA))))
        elif body == "shoulder":
            part = part.moved(Location(SHOULDER_MOVE))
        elif body == "shoulder_wheel":                 # the shoulder's own wheel becomes the front wheel
            part = part.moved(Location((-side * WHEEL_SLIDE_IN, FRONT_AXLE_Y - SHOULDER_WHEEL_ROBOT[1],
                                        WHEEL_R - SHOULDER_WHEEL_ROBOT[2])))
        else:                                      # upper_arm, forearm, hand
            dx, dy, dz = ARM_MOVE
            part = part.rotate(Axis.X, 90).moved(Location((mirror_x * dx, dy, dz)))
        out.append((name, colour, part, body))
    return out


# ------------------------------------------------------------------------------------------------ new vehicle parts
def R(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def block(name, col, x0, x1, y0, y1, z0, z1, c=1.6, pair_=False, min_vol=0.25):
    add(name, col, armour(R(x0, z0, x1, z1), y0, y1, c, c), pair_, min_vol)


def cab():
    # upper cab: faceted shell with a raked windshield
    front = [(-50, 98), (50, 98), (50, 133), (43, 142), (-43, 142), (-50, 133)]
    side = [(52, 98), (50, 104), (61, 137), (68, 142), (94, 142), (100, 135), (100, 98)]
    add("cab_roof", "A", armour(front, 49, 100, 2.4, 2.4) & prism_x(side, -60, 60), False)
    for sx in (1, -1):
        pane = [(sx * 3.0, 112), (sx * 40.0, 112), (sx * 37.0, 134), (sx * 3.0, 134)]
        inlay(f"windshield_{'r' if sx > 0 else 'l'}", "cab_roof", "K", pane, pane, 3.0, 1.3, "front", False)
    groove("cab_roof", [rect(0, 123, 1.2, 30), rect(0, 106, 78, 1.0)], 1.6)
    for face, nm in (("outer", "r"), ("inner", "l")):
        win = [(68, 113), (87, 113), (87, 133), (73, 133)]
        inlay(f"cab_sidewindow_{nm}", "cab_roof", "K", win, win, 2.4, 1.0, face, False)
        groove("cab_roof", [line((90.5, 99), (90.5, 138), 1.0), line((64, 108), (90.5, 108), 1.0)], 1.4, face)
    back_win = [(-20, 114), (20, 114), (20, 132), (-20, 132)]
    inlay("cab_rearwindow", "cab_roof", "K", back_win, back_win, 2.4, 1.0, "back", False)
    block("cab_visor", "A", -44, 44, 59.5, 68, 137.0, 140.6, 1.0)
    block("cab_roofrack", "G", -26, 26, 74, 93, 141.6, 146.0, 1.4)
    groove("cab_roofrack", [rect(x, 143.8, 3.0, 5.0) for x in (-15, 0, 15)], 14.0)
    for i, x in enumerate((9.0, 25.0, 37.0)):
        block(f"cab_beacon_base{i}", "G", x - 3.6, x + 3.6, 63.0, 70.0, 140.0, 143.6, 0.8, True)
        block(f"cab_beacon{i}", "L", x - 2.4, x + 2.4, 61.4, 63.4, 140.6, 143.0, 0.4, True)

    # cab sides below the roof: doors outboard of the chest, with a step
    door_side = [(62, 46), (76, 36), (99, 36), (99, 99), (62, 99)]
    add("cab_door", "A", armour(R(43.2, 36, 50.0, 99), 62, 99, 1.4, 1.4) & prism_x(door_side, 0, 70), True)
    plate("cab_door_stripe", "cab_door", "W", [(65, 52), (80, 52), (88, 64), (98, 64), (98, 73), (84, 73), (76, 62), (65, 62)],
          1.2, "outer")
    groove("cab_door", [line((70, 74), (70, 96), 1.0), line((94, 76), (94, 96), 1.0), rect(89, 83, 6, 2.2)], 1.2, "outer")
    block("cab_step", "G", 43.0, 52.0, 78, 98, 30.0, 36.5, 1.2, True)
    block("cab_mirror_arm", "K", 48.0, 57.0, 59.0, 62.0, 116.0, 119.0, 0.4, True)
    block("cab_mirror", "G", 55.0, 60.0, 56.0, 63.0, 108.0, 130.0, 1.2, True)
    block("cab_backwall", "B", -43.4, 43.4, 93.0, 99.0, 40.0, 99.0, 1.2)
    groove("cab_backwall", [rect(x, 70, 1.6, 44) for x in (-24, -8, 8, 24)], 2.0, "back")


def nose():
    # hood over the chest: silver centre spine with red side pressings
    centre = [(5, 97.4), (7, 102), (14, 105.5), (52, 111), (53, 97.4)]
    add("hood_centre", "W", armour(R(-22, 90, 22, 113), 4.0, 53, 1.8, 0.8) & prism_x(centre, -30, 30), False)
    groove("hood_centre", [rect(x, 108, 1.2, 14) for x in (-12, 0, 12)], 3.0, "top")
    side = [(8, 97.4), (14, 101), (52, 108.5), (53, 97.4)]
    add("hood_side", "A", armour(R(21.6, 90, 46, 112), 6.0, 53, 1.6, 0.8) & prism_x(side, 0, 60), True)
    groove("hood_side", [[(26, 20), (28, 20), (30, 48), (28, 48)], [(37, 22), (39, 22), (41, 48), (39, 48)]], 2.0, "top")
    cheek = [(10, 95), (22, 89), (53, 78), (53, 98), (10, 98)]
    add("hood_cheek", "A", armour(R(42.0, 74, 47.5, 99), 10, 53, 1.2, 0.8) & prism_x(cheek, 0, 70), True)
    groove("hood_cheek", [line((24, 93), (50, 85), 1.0)], 1.0, "outer")
    block("hood_emblem", "G", -5.0, 5.0, 2.6, 5.2, 94.0, 100.0, 1.0)
    # radiator shroud and engine sides close the gap between the hood and the chest below it
    shroud = [(-24, 85.5), (24, 85.5), (22, 98), (-22, 98)]
    add("hood_shroud", "W", armour(shroud, 10.5, 30.0, 1.6, 1.0), False)
    groove("hood_shroud", [rect(x, 91.5, 2.0, 7.5) for x in (-16, -8, 0, 8, 16)], 1.6)
    add("hood_filler", "A", armour(R(23.4, 86.0, 43.4, 98.2), 13.0, 34.0, 1.4, 1.0), True)
    groove("hood_filler", [rect(33.4, z, 15.0, 1.1) for z in (89.5, 93.5)], 1.2)
    engine = [(36, 90), (52, 79), (63, 79), (63, 58), (46, 52), (36, 66)]
    add("hood_engine_side", "A", armour(R(43.4, 52, 46.6, 90), 36, 63, 1.0, 1.0) & prism_x(engine, 0, 70), True)
    groove("hood_engine_side", [[(43, z), (58, z), (58, z + 2.2), (43, z + 2.2)] for z in (62.0, 67.0, 72.0)], 1.2, "outer")


def bumper():
    before = set(M)
    outline = [(-74, 12), (-68, 8), (68, 8), (74, 12), (74, 24), (68, 27), (-68, 27), (-74, 24)]
    plan_cut = [(-74, 4), (-62, -5), (62, -5), (74, 4), (74, 14), (-74, 14)]
    from kit import prism_z
    add("front_bumper", "W", armour(outline, -5.0, 11.0, 2.2, 1.0) & prism_z(plan_cut, 0, 60), False)
    for nm, x0, x1 in (("outer", 54.0, 68.0), ("inner", 24.0, 36.0)):
        bed = R(x0, 12.5, x1, 22.5)
        inlay(f"bumper_bed_{nm}", "front_bumper", "K", bed, bed, 4.0, 1.6, "front", False)
        block(f"bumper_lamp_{nm}", "L", x0 + 2.2, x1 - 2.2, -3.6, -2.2, 14.4, 20.6, 0.4, True, 0.05)
    mirrored = [(-x, z) for x, z in R(54.0, 12.5, 68.0, 22.5)]
    inlay("bumper_bed_outer_l", "front_bumper", "K", mirrored, mirrored, 4.0, 1.6, "front", False)
    mirrored = [(-x, z) for x, z in R(24.0, 12.5, 36.0, 22.5)]
    inlay("bumper_bed_inner_l", "front_bumper", "K", mirrored, mirrored, 4.0, 1.6, "front", False)
    block("bumper_valance", "K", -48, 48, -2.0, 8.0, 3.6, 9.0, 1.2)
    block("bumper_step", "G", -20, 20, -7.0, -3.4, 11.0, 18.0, 1.0)
    groove("bumper_step", [rect(x, 14.5, 5.0, 1.4) for x in (-12, 0, 12)], 1.2)
    for name in set(M) - before:
        M[name][1] = M[name][1].moved(Location((0, BUMPER_BACK, 0)))
    block("bumper_bracket", "K", 30.0, 40.0, 14.0, 41.0, 17.0, 23.0, 1.0, True)


def chassis():
    # an axle beam between the shoulder wheels (new), the fifth wheel on the knee guards, and risers under the stacks
    add("front_axle", "K", rod((-FRONT_X + 1, FRONT_AXLE_Y, WHEEL_R), (FRONT_X - 1, FRONT_AXLE_Y, WHEEL_R), 3.4), False)
    add("fifth_wheel", "K", armour(R(-30, 99.0, 30, 106.5), 192, 236, 2.4, 2.4) - Box(11, 30, 20).moved(Location((0, 232, 104))),
        False)
    block("fifth_wheel_saddle", "G", -34, -20, 196, 230, 94.0, 99.6, 1.2, True)
    groove("fifth_wheel", [rect(x, 214, 2.4, 22) for x in (-18, 18)], 2.0, "top")
    x, y = 52.0, 112.0
    add("stack_riser", "W", rod((x, y, 52.0), (x, y, 127.0), 5.0), True)
    for i, z in enumerate((60.0, 82.0, 104.0, 122.0)):
        add(f"stack_riser_band{i}", "G", rod((x, y, z - 1.6), (x, y, z + 1.6), 6.2), True)
    block("stack_mount", "K", 43.0, 52.0, 97.0, 116.0, 62.0, 74.0, 1.2, True)


def new_parts():
    """-> [(name, colour, part, 'new_cab'|...)] with pair masses mirrored."""
    from build123d import Plane, mirror
    M.clear()
    kit.THICK.clear()
    out = []
    done = set()
    for group, fn in (("new_cab", cab), ("new_nose", nose), ("new_bumper", bumper), ("new_chassis", chassis)):
        fn()
        for name, (colour, part, is_pair) in M.items():
            if name in done:
                continue
            done.add(name)
            if is_pair:
                out.append((f"{name}_R", colour, part, group))
                out.append((f"{name}_L", colour, mirror(part, about=Plane.YZ), group))
            else:
                out.append((name, colour, part, group))
    return out


def build():
    robot = robot_parts()
    return robot + new_parts()
