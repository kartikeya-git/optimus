"""
Vanguard V2 TRAILER - shape stage - and its use as armour (wings + backpack cannons).

Trailer frame (print mm): x right, y 0 at the front of the side walls (+y rearward), z = 0 on the road.
Split, following reference_v16/04_trailer_to_wings_steps.webp:
  core    the backpack block and twin cannons from wings.py, laid down inside the front of the trailer
  wing    the front 176 mm of each side wall
  bogie   everything else: tail body, frame, six wheels, kingpin plate and landing legs (stays behind in armoured mode)
The winged-mode wings (wings.py) do NOT yet fold into these side walls: their two main panels alone measure about
98 mm across, against a 56 mm wall.  That stowage is unsolved.
Layout follows the TRAILER - STANDALONE views in .user_uploaded/media_1795869372253_8e25bb90.jpg and
reference_v16/01_truck_and_convoy.webp.  The reference's faction badge is left as a plain shield plate.
"""
import contextlib
import io
import math

from build123d import Axis, Location, Matrix, Plane, Vector, mirror

import kit
import legs
import model
import truck
import wings
from kit import M, add, armour, groove, inlay, line, plate, prism_x, rect, rod

CONVOY_Y = 136.0                     # trailer front position behind the tractor's bumper
BOGIE_AXLES = (222.0, 266.0, 310.0)
WHEEL_DIA, WHEEL_WID = truck.WHEEL_R * 2, 19.5
WHEEL_X = truck.TRACK_OUTER - WHEEL_WID / 2
PANEL_END = 176.0
TAIL_END = 340.0


def R(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def block(name, col, x0, x1, y0, y1, z0, z1, c=1.6, pair_=False, min_vol=0.25):
    add(name, col, armour(R(x0, z0, x1, z1), y0, y1, c, c), pair_, min_vol)


def yz(y0, y1, z0, z1):
    return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]


def side_wall(prefix, y0, y1, outline):
    """One styled stretch of trailer side wall on +x (mirrored): blue shell, raised red rail with light strips,
    white zig-zag band, louvred bays."""
    shell = armour([(46, 114), (60, 114), (66, 120), (66, 163), (59, 170), (46, 170)], y0, y1, 0.8, 0.8) & prism_x(outline, 0, 80)
    add(f"{prefix}_shell", "B", shell, True)
    length = y1 - y0
    plate(f"{prefix}_rail", f"{prefix}_shell", "A", [(y0 + 3, 154), (y0 + length * .62, 154), (y0 + length * .68, 160),
                                                      (y1 - 3, 160), (y1 - 3, 168.5), (y0 + 3, 168.5)], 2.6, "outer")
    for i, (a, b, z) in enumerate(((.06, .30, 159.0), (.34, .58, 159.0), (.72, .95, 162.5))):
        lamp = yz(y0 + length * a, y0 + length * b, z, z + 4.0)
        bed = yz(y0 + length * a - 1.5, y0 + length * b + 1.5, z - 1.2, z + 5.2)
        plate(f"{prefix}_raillamp_bed{i}", f"{prefix}_rail", "K", bed, 0.9, "outer")
        plate(f"{prefix}_raillamp{i}", f"{prefix}_raillamp_bed{i}", "L", lamp, 0.8, "outer")
    u = lambda f: y0 + length * f                                                      # noqa: E731
    band = [(u(.04), 150), (u(.12), 150), (u(.24), 127), (u(.62), 127), (u(.76), 150), (u(.96), 150), (u(.96), 143),
            (u(.80), 143), (u(.66), 119), (u(.20), 119), (u(.08), 143), (u(.04), 143)]
    plate(f"{prefix}_band", f"{prefix}_shell", "W", band, 2.2, "outer")
    bay = [(u(.19), 148.5), (u(.67), 148.5), (u(.60), 132), (u(.27), 132)]
    inlay(f"{prefix}_bay", f"{prefix}_shell", "K", bay, bay, 2.6, 1.5, "outer")
    for i in range(3):
        z = 134.0 + i * 5.0
        plate(f"{prefix}_slat{i}", f"{prefix}_bay", "G", yz(u(.27) - i * 2.6, u(.60) + i * 2.6, z, z + 2.6), 1.0, "outer")
    groove(f"{prefix}_band", [line((u(.14), 147), (u(.25), 124), .9), line((u(.64), 124), (u(.75), 147), .9)], 1.0, "outer")
    groove(f"{prefix}_shell", [line((u(.84), 118), (u(.84), 138), 1.0), line((u(.84), 138), (u(.98), 138), 1.0),
                               line((u(.02), 133), (u(.10), 133), 1.0)] +
           [rect(u(f), z, 1.8, 1.8, 45) for f, z in ((.02, 148), (.98, 150), (.90, 122), (.45, 116.5))], 1.4, "outer")


def wing():
    outline = [(0, 130), (16, 114), (PANEL_END, 114), (PANEL_END, 165), (170, 170), (8, 170), (0, 161)]
    side_wall("wing", 0.0, PANEL_END, outline)
    # boss where the reference carries its badge (plain shield)
    shield = [(80, 141), (88, 150), (96, 141), (94, 128), (88, 123), (82, 128)]
    plate("wing_shield", "wing_bay", "W", [(y, z + 1.0) for y, z in shield], 3.4, "outer")
    for nm, y_a, y_b in (("lo_a", 40.0, 62.0), ("lo_b", 112.0, 134.0)):
        plate(f"wing_{nm}", "wing_shell", "L", yz(y_a, y_b, 115.4, 118.2), 0.9, "outer")
    block("wing_hinge", "K", 38.4, 46.2, 8.0, 34.0, 142.0, 164.0, 1.6, True)
    groove("wing_hinge", [[(12.0, z), (30.0, z), (30.0, z + 2.0), (12.0, z + 2.0)] for z in (147.0, 156.0)], 2.0, "inner")


def stowed_core():
    """The winged-mode backpack lying on its back in the trailer, cannons parallel and pointing forward on top."""
    masses = wings.masses()
    pack = [(n, c, p.rotate(Axis.X, 90), pr) for n, c, p, g, pr in masses
            if g == "core" and not n.startswith(("pack_arm", "pack_pylon"))]
    lo_y = min(p.bounding_box().min.Y for _, _, p, _ in pack)
    lo_z = min(p.bounding_box().min.Z for _, _, p, _ in pack)
    move = Location((0.0, 46.0 - lo_y, 117.6 - lo_z))
    out = [(n, c, p.moved(move), "core", pr) for n, c, p, pr in pack]
    top = max(p.bounding_box().max.Z for _, _, p, _, _ in out)

    origin, axis, _ = wings.cannon_axis()
    forward = Vector(0, -1, 0)
    turn_axis = axis.cross(forward).normalized()
    turn = math.degrees(math.acos(max(-1.0, min(1.0, axis.dot(forward)))))
    breech = Location((17.0, 98.0, 186.0))
    for n, c, p, g, pr in masses:
        if g == "cannon":
            q = p.moved(Location((-origin.X, -origin.Y, -origin.Z)))
            q = q.rotate(Axis((0, 0, 0), (turn_axis.X, turn_axis.Y, turn_axis.Z)), turn)
            out.append((n, c, q.moved(breech), "cannon", pr))
    out.append(("cannon_post", "K", armour(R(9.0, top - 1.5, 23.0, 177.0), 80.0, 112.0, 1.6, 1.6), "core", True))
    return wings.mirrored(out)


def bogie(legs_down):
    # closed nose for driving: part of the frame, so it stays behind in armoured mode
    nose = [(-45.6, 126), (-34, 118), (34, 118), (45.6, 126), (45.6, 160), (38, 168), (-38, 168), (-45.6, 160)]
    add("core_nose", "B", armour(nose, 14.0, 22.6, 3.0, 0.8), False)
    plate("core_nose_panel", "core_nose", "B", R(-20, 128, 20, 158), 1.2, "front", False)
    for nm, x0, x1 in (("r", 27.0, 38.0), ("l", -38.0, -27.0)):
        bed = R(x0, 146.0, x1, 153.0)
        inlay(f"core_nose_bed_{nm}", "core_nose", "K", bed, bed, 2.4, 1.0, "front", False)
        plate(f"core_nose_lamp_{nm}", f"core_nose_bed_{nm}", "L", R(x0 + 1.6, 147.6, x1 - 1.6, 151.4), 0.8, "front", False)
    groove("core_nose_panel", [R(-14, z, 14, z + 2.0) for z in (133.0, 140.0, 147.0)], 1.4)
    block("nose_post", "K", 20.0, 32.0, 20.0, 48.0, 108.0, 121.0, 1.0, True)
    side_wall("tail", PANEL_END, TAIL_END, [(PANEL_END, 114), (TAIL_END - 12, 114), (TAIL_END, 126), (TAIL_END, 162),
                                            (TAIL_END - 8, 170), (PANEL_END, 170)])
    block("tail_deck", "B", -46.4, 46.4, PANEL_END, TAIL_END - 6, 158.0, 168.0, 2.0)
    groove("tail_deck", [rect(0, y, 70, 2.0) for y in (200.0, 232.0, 264.0, 296.0)], 1.6, "top")
    block("tail_wall", "B", -46.4, 46.4, TAIL_END - 12, TAIL_END - 4, 114.0, 160.0, 2.0)
    for nm, x0, x1 in (("r", 18.0, 40.0), ("l", -40.0, -18.0)):
        bed = R(x0, 124.0, x1, 138.0)
        inlay(f"tail_lamp_bed_{nm}", "tail_wall", "K", bed, bed, 3.0, 1.2, "back", False)
        plate(f"tail_lamp_{nm}", f"tail_lamp_bed_{nm}", "A", R(x0 + 2.5, 127.0, x1 - 2.5, 135.0), 0.9, "back", False)
    groove("tail_wall", [rect(0, z, 24, 2.0) for z in (144.0, 152.0)], 1.8, "back")
    # the floor rails stop short of the tractor's upturned feet and carry on behind them
    block("floor_rail", "K", 20.0, 46.4, 46.0, 150.0, 108.0, 114.2, 1.2, True)
    block("floor_rail_rear", "K", 20.0, 46.4, 192.0, TAIL_END - 8, 108.0, 114.2, 1.2, True)
    block("floor_cross_front", "K", -46.4, 46.4, 46.0, 56.0, 108.0, 114.2, 1.2)
    block("floor_cross_mid", "K", -46.4, 46.4, 168.0, 180.0, 117.0, 123.0, 1.2)
    block("kingpin_plate", "G", -22.0, 22.0, 64.0, 98.0, 106.8, 109.0, 0.8)
    block("kingpin_neck", "K", -12.0, 12.0, 52.0, 100.0, 108.5, 118.2, 1.0)
    block("frame_spine", "K", -24.0, 24.0, 190.0, TAIL_END - 10, 30.0, 108.6, 3.0)
    groove("frame_spine", [rect(y, 70, 3.0, 56) for y in (205.0, 238.0, 287.0)], 3.0, "outer")
    block("tank_box", "B", 22.0, 52.0, 188.0, 196.0, 60.0, 108.6, 0.8, True)          # carries the lamp boxes from the spine
    block("lamp_box", "K", 34.0, 64.0, 178.0, 192.0, 66.0, 108.6, 2.0, True)
    for i, z in enumerate((72.0, 84.0, 96.0)):
        plate(f"lamp_box_light{i}", "lamp_box", "L", yz(180.5, 189.5, z, z + 7.0), 1.0, "outer")
    for i, y in enumerate(BOGIE_AXLES):
        add(f"bogie_axle{i}", "K", rod((-WHEEL_X + 2, y, WHEEL_DIA / 2), (WHEEL_X - 2, y, WHEEL_DIA / 2), 3.6), False)
        legs.wheel(i, (WHEEL_X, y, WHEEL_DIA / 2), WHEEL_DIA, WHEEL_WID, lean=0.0, names=("bogietyre", "bogiehub"))
        block(f"bogie_hanger{i}", "K", 18.0, 30.0, y - 7, y + 7, WHEEL_DIA / 2 - 4, 32.0, 1.2, True)
    # lower skirt: behind the tractor the body drops to just above the wheels
    skirt = [(194, 114.2), (TAIL_END, 114.2), (TAIL_END, 74), (TAIL_END - 16, 57), (214, 57), (194, 84)]
    add("skirt", "B", armour([(46, 62), (51, 57), (62, 57), (66, 62), (66, 114.2), (46, 114.2)], 194, TAIL_END, 0.8, 0.8)
        & prism_x(skirt, 0, 80), True)
    plate("skirt_band", "skirt", "W", [(202, 108), (211, 108), (227, 70), (312, 70), (326, 90), (336, 90), (336, 83), (330, 83),
                                       (316, 62.5), (222, 62.5), (206, 100), (202, 100)], 2.0, "outer")
    for nm, y0 in (("a", 232.0), ("b", 276.0)):
        bay = [(y0, 106), (y0 + 34, 106), (y0 + 30, 78), (y0 + 4, 78)]
        inlay(f"skirt_bay_{nm}", "skirt", "K", bay, bay, 2.4, 1.4, "outer")
        for i in range(4):
            plate(f"skirt_slat_{nm}{i}", f"skirt_bay_{nm}", "G", yz(y0 + 5, y0 + 29, 82 + i * 6.0, 85 + i * 6.0), 0.9, "outer")
    for i, y in enumerate((246.0, 292.0)):
        plate(f"skirt_marker{i}", "skirt_band", "L", yz(y, y + 14, 64.0, 68.0), 0.8, "outer")
    groove("skirt", [line((196, 112), (338, 112), 1.0), line((268, 76), (268, 112), 1.0)] +
           [rect(y, z, 1.8, 1.8, 45) for y, z in ((200, 90), (332, 106), (332, 74), (220, 60))], 1.4, "outer")
    block("skirt_cross", "K", -46.4, 46.4, 322.0, 330.0, 58.0, 70.0, 1.0)
    block("rear_guard", "G", -50.0, 50.0, TAIL_END - 8, TAIL_END - 1, 46.0, 58.0, 1.4)
    block("rear_guard_stay", "K", 24.0, 32.0, TAIL_END - 12, TAIL_END - 6, 54.0, 62.0, 0.8, True)
    if legs_down:
        block("landing_leg", "K", 24.0, 34.0, 112.0, 124.0, 4.0, 108.6, 2.0, True)
        block("landing_foot", "G", 20.0, 40.0, 108.0, 128.0, 0.0, 5.0, 1.6, True)
        block("floor_cross_leg", "K", -34.0, 34.0, 113.0, 123.0, 104.0, 114.2, 1.0)
    else:
        block("landing_leg_stowed", "K", 22.0, 32.0, 108.0, 150.0, 108.4, 114.2, 1.0, True)


def parts(legs_down=True):
    """-> [(name, colour, part, group)] in the trailer frame, pair masses mirrored."""
    stowed = stowed_core()
    M.clear()
    kit.THICK.clear()
    out, done = [], set()
    for group, fn in (("wing", wing), ("bogie", lambda: bogie(legs_down))):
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
    return out + stowed


# ------------------------------------------------------------------------------------------------ modes
def standing_robot():
    with contextlib.redirect_stdout(io.StringIO()):
        display = model.build()
    return [(n, c, p, "robot") for n, c, p in model.export_scale(display)]


def build(mode):
    if mode == "trailer":
        return parts(legs_down=True)
    if mode == "convoy":
        tractor = truck.build()
        return tractor + [(n, c, p.moved(Location((0, CONVOY_Y, 0))), g) for n, c, p, g in parts(legs_down=False)]
    if mode in ("armored", "wings"):
        robot = standing_robot() if mode == "armored" else []
        return robot + wings.build()
    raise SystemExit(f"unknown mode {mode}")
