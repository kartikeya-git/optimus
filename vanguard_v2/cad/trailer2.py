"""
The trailer, rebuilt longer, in which EVERY piece ends up on the winged robot.

It splits into these rigid modules (each is modelled once and only moved):
  pod_R / pod_L   one whole side: wing, 7 blades, front vent box, side wall, roof half, tail corner  -> that wing
  bogie_R / L     the three wheels, fender and lower skirt of that side, on a hinge along the pod's lower rail
  core            backpack core + front centre hatch box                                            -> docks on the cab
  tail            floor beam + coupler, folded once                                    -> third support leg behind
  cannon          twin cannons on their telescopic posts                                            -> shoulder cannons

Source geometry is the old equipment (wings.py) and old trailer frame (trailerform.py) scaled by SCALE = 1.5, with
the old side-wall segment repeated to lengthen the body.  Trailer coordinates = truck frame.
"""
import contextlib
import io
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Compound, mirror, Plane, scale  # noqa: E402

import greeble  # noqa: E402
import kit  # noqa: E402
import rig  # noqa: E402
import spec  # noqa: E402
import trailerform as old  # noqa: E402
import truckform  # noqa: E402
import wings  # noqa: E402
from truck2 import big, clip  # noqa: E402
from truckform import box, cyl  # noqa: E402

SCALE = 1.5
FIFTH_Y, FIFTH_TOP = 321.5, 124.0                    # the tractor's coupling plate (truck2 fifth halves)
SHIFT_T = np.array((0.0, FIFTH_Y - old.KINGPIN_Y * SCALE, 19.0))
CUT_Y = 438.0 * SCALE + SHIFT_T[1]                   # the body is cut here and a segment repeated to lengthen it
STRETCH = 66.0
AXLE_Y = (638.0, 699.0, 760.0)
# winged pose: the equipment grows about the old backpack face and moves back to dock on the cab
OLD_DOCK, NEW_DOCK = np.array((0.0, 40.0, 245.0)), np.array((0.0, 84.0, 250.0))
SHIFT_A = NEW_DOCK - SCALE * OLD_DOCK
DETAIL = {"tframe_liner": 600.0, "tframe_sidelow": 260.0, "tframe_sidehigh": 260.0, "tframe_tail": 220.0, "tframe_box": 200.0,
          "tframe_rearwall": 300.0, "tframe_fender": 300.0}


def S(m_scale=SCALE):
    m = np.eye(4)
    m[:3, :3] *= m_scale
    return m


def conj(m_old, shift_to, shift_from):
    """An old-coordinates rigid motion, re-expressed for the scaled and shifted parts: still a rigid motion."""
    return rig.T(*shift_to) @ S() @ m_old @ S(1 / SCALE) @ rig.T(*(-np.asarray(shift_from)))


def pod_motion():
    """Right pod, trailer pose -> winged pose: the wing's own two-link arm and hub, as one rigid motion."""
    flat = old.HUB_FLAT
    to_trailer = (rig.T(*(np.array(old.HUB_T) - np.array(flat))) @ rig.R((0, 0, 1), 90.0, flat)
                  @ rig.R((0, 1, 0), -old.LEVEL, flat))
    to_winged = rig.R((0, 0, 1), wings.SWEEP, (wings.PIVOT_X, wings.PIVOT_Y, 0.0))
    return conj(to_winged @ np.linalg.inv(to_trailer), SHIFT_A, SHIFT_T)


def core_motion():
    return conj(rig.T(*(-np.array(old.CORE_SHIFT))), SHIFT_A, SHIFT_T)


def sized(part):
    return scale(part, by=SCALE, about=(0, 0, 0))


def moved(part, v):
    return part.moved(rig.location(rig.T(*v)))


def lengthen(name, part):
    """Pieces behind the cut move back by STRETCH; pieces crossing it get the segment in front of the cut repeated."""
    bb = part.bounding_box()
    if bb.min.Y >= CUT_Y - 2.0:
        return [(name, moved(part, (0, STRETCH, 0)))]
    if bb.max.Y <= CUT_Y + 2.0:
        return [(name, part)]
    out = []
    front = clip(part, y=(-100.0, CUT_Y))
    rear = clip(part, y=(CUT_Y, 900.0))
    patch = clip(part, y=(CUT_Y - STRETCH, CUT_Y))
    for tag, p, dy in (("", front, 0.0), ("_ext", patch, STRETCH), ("_aft", rear, STRETCH)):
        if p is not None:
            out.append((name + tag, moved(p, (0, dy, 0))))
    return out


GEAR = ("tframe_fender", "tframe_skirt", "tframe_rail", "tframe_hanger", "tframe_rail_lo")
TAIL = ("tframe_floor", "tframe_belly", "tframe_post", "tframe_corepost", "tframe_coupler", "tframe_king", "tframe_beam",
        "tframe_cross", "tframe_ram")
CORE = ("tframe_neck", "tframe_centre")                 # front centre box and its neck: one "hatch" module
SPLIT = ("tframe_deck", "tframe_rearcap", "tframe_rearwall", "tframe_rear_panel")


def side_plate(side_outline, x0=99.0, x1=103.0):
    """A flat piece of the right side wall from its side-view outline [(y, z), ...]."""
    return kit.prism_x(side_outline, x0, x1)


def strip(path, width):
    """A band of constant height following a side-view polyline."""
    return [(y, z) for y, z in path] + [(y, z - width) for y, z in reversed(path)]


def emblem(y, z, r):
    """Plain faceted shield badge built from side-view outlines: (outline, cut-outs)."""
    shield = [(y - r, z + r * 0.92), (y - r * 0.45, z + r), (y + r * 0.45, z + r), (y + r, z + r * 0.92),
              (y + r * 0.86, z - r * 0.35), (y + r * 0.35, z - r), (y - r * 0.35, z - r), (y - r * 0.86, z - r * 0.35)]
    cuts = [[(y - 0.09 * r, z + 1.1 * r), (y + 0.09 * r, z + 1.1 * r), (y + 0.07 * r, z + 0.35 * r), (y - 0.07 * r, z + 0.35 * r)]]
    for s in (1, -1):
        cuts += [[(y + s * 0.2 * r, z + 0.62 * r), (y + s * 0.8 * r, z + 0.62 * r), (y + s * 0.62 * r, z + 0.36 * r), (y + s * 0.2 * r, z + 0.22 * r)],
                 [(y + s * 0.18 * r, z - 0.02 * r), (y + s * 0.74 * r, z + 0.16 * r), (y + s * 0.7 * r, z - 0.02 * r), (y + s * 0.18 * r, z - 0.2 * r)],
                 [(y + s * 0.14 * r, z - 0.42 * r), (y + s * 0.34 * r, z - 0.32 * r), (y + s * 0.3 * r, z - 1.1 * r), (y + s * 0.14 * r, z - 1.1 * r)]]
    cuts.append([(y - 0.09 * r, z - 0.05 * r), (y + 0.09 * r, z - 0.05 * r), (y + 0.06 * r, z - 0.8 * r), (y - 0.06 * r, z - 0.8 * r)])
    return shield, cuts


def line_cut(a, b, w=1.0):
    return kit.line(a, b, w)


def side_covers(put):
    """The armoured trailer side of reference_v18 (red light stripe, white sweeps, badge panel, vents).  It hinges on
    a swing link so it can lie against the back of the wing in winged mode."""
    top, front, rear = 232.0, 346.0, 826.0
    base = [(front, 108.0), (front + 26.0, 100.0), (rear - 40.0, 100.0), (rear, 128.0), (rear, 226.0), (rear - 16.0, top),
            (front + 54.0, top), (front, 196.0)]
    body = side_plate(base, 99.0, 102.0)
    grooves = [((470.0, 150.0), (560.0, 150.0)), ((560.0, 150.0), (578.0, 168.0)), ((578.0, 168.0), (700.0, 168.0)),
               ((700.0, 168.0), (700.0, 200.0)), ((470.0, 150.0), (470.0, 198.0)), ((470.0, 198.0), (500.0, 208.0)),
               ((500.0, 208.0), (790.0, 208.0)), ((730.0, 112.0), (730.0, 150.0)), ((560.0, 108.0), (560.0, 140.0)),
               ((790.0, 168.0), (rear - 4.0, 168.0)), ((420.0, 205.0), (452.0, 224.0))]
    for a, b in grooves:
        body = body - kit.prism_x(line_cut(a, b, 1.0), 101.2, 104.0)
    for k in range(5):                                                # engraved slot banks
        body = body - kit.prism_x([(486.0 + 12 * k, 180.0), (492.0 + 12 * k, 180.0), (500.0 + 12 * k, 192.0), (494.0 + 12 * k, 192.0)], 100.8, 104.0)
        body = body - kit.prism_x([(718.0 + 9 * k, 182.0), (722.0 + 9 * k, 182.0), (722.0 + 9 * k, 200.0), (718.0 + 9 * k, 200.0)], 100.8, 104.0)
    layers = [("cover_body", "B", body)]
    red = [(front + 4.0, 188.0), (404.0, 220.0), (762.0, 220.0), (792.0, 230.0), (rear - 18.0, 230.0)]
    layers.append(("cover_red", "A", side_plate(strip(red, 15.0), 101.8, 104.2)))
    layers.append(("cover_redlight", "L", side_plate(strip([(358.0, 188.5), (407.0, 214.0), (758.0, 214.0), (788.0, 224.0), (800.0, 224.0)], 3.6), 104.0, 105.0)))
    layers.append(("cover_white_hi", "W", side_plate(strip([(front, 176.0), (410.0, 202.0), (520.0, 202.0), (530.0, 197.0)], 8.0), 101.8, 103.8)))
    sweep_path = [(front, 122.0), (392.0, 120.0), (438.0, 150.0), (520.0, 150.0), (548.0, 134.0), (690.0, 134.0), (736.0, 160.0), (rear, 164.0)]
    layers.append(("cover_white_sweep", "W", side_plate(strip(sweep_path, 15.0), 101.8, 105.0)))
    layers.append(("cover_sweep_line", "G", side_plate(strip([(y, z - 17.0) for y, z in sweep_path], 3.0), 101.8, 103.0)))
    vent = [(352.0, 136.0), (392.0, 136.0), (428.0, 160.0), (428.0, 178.0), (352.0, 168.0)]
    layers.append(("cover_vent_bed", "K", side_plate(vent, 101.8, 103.2)))
    for k in range(5):
        z = 141.0 + 6.2 * k
        layers.append((f"cover_vent_slat{k}", "G", side_plate([(356.0, z), (396.0 + 5 * k, z), (399.0 + 5 * k, z + 2.6), (356.0, z + 2.6)], 103.0, 104.4)))
    outline, cuts = emblem(640.0, 175.0, 23.0)
    badge = side_plate(outline, 101.8, 104.2)
    for c in cuts:
        badge = badge - kit.prism_x(c, 102.6, 106.0)
    layers.append(("cover_badge", "W", badge))
    layers.append(("cover_rear_red", "A", side_plate([(794.0, 168.0), (rear, 172.0), (rear, 212.0), (806.0, 212.0)], 101.8, 103.6)))
    layers.append(("cover_rear_lamp", "L", side_plate([(814.0, 178.0), (820.0, 178.0), (820.0, 204.0), (814.0, 204.0)], 103.4, 104.6)))
    for k, (y, z) in enumerate(((452.0, 104.0), (748.0, 104.0))):
        layers.append((f"cover_lampbed{k}", "A", side_plate([(y, z), (y + 44.0, z), (y + 40.0, z + 11.0), (y + 4.0, z + 11.0)], 101.8, 103.6)))
        layers.append((f"cover_lamp{k}", "L", side_plate([(y + 5.0, z + 2.6), (y + 39.0, z + 2.6), (y + 37.0, z + 8.4), (y + 7.0, z + 8.4)], 103.4, 104.8)))
    for k, (y, z) in enumerate([(366.0, 182.0), (430.0, 226.0), (610.0, 226.0), (756.0, 226.0), (812.0, 136.0), (600.0, 106.0),
                                (690.0, 106.0), (462.0, 142.0), (708.0, 150.0)]):
        layers.append((f"cover_bolt{k}", "G", cyl((102.6, y, z), (1, 0, 0), 2.0, 2.0, 0.4)))
    for s, tag in ((1, "R"), (-1, "L")):
        for n, colour, part in layers:
            put(f"{n}_{tag}", colour, part if s > 0 else mirror(part, about=Plane.YZ), f"cover_{tag}")


def lower_skirts(put):
    """Grey lower hull with amber lamps and the white three-arch fender: part of each bogie."""
    hull = [(470.0, 104.0), (500.0, 46.0), (522.0, 30.0), (586.0, 30.0), (604.0, 56.0), (604.0, 104.0)]
    fender = side_plate([(592.0, 98.0), (612.0, 108.0), (790.0, 108.0), (812.0, 92.0), (812.0, 44.0), (794.0, 30.0), (794.0, 66.0),
                         (780.0, 76.0), (606.0, 76.0), (592.0, 62.0)], 82.0, 104.0)
    for ay in AXLE_Y:
        fender = fender - cyl((93.0, ay, spec.WHEEL_R), (1, 0, 0), spec.WHEEL_R + 3.5, 30.0, 0.0)
    layers = [("tr_hull", "G", side_plate(hull, 84.0, 99.0)),
              ("tr_hull_white", "W", side_plate(strip([(466.0, 104.0), (486.0, 100.0), (512.0, 60.0), (524.0, 52.0), (590.0, 52.0)], 11.0), 98.6, 102.0)),
              ("tr_hull_lampbed", "A", side_plate([(526.0, 33.0), (580.0, 33.0), (576.0, 47.0), (530.0, 47.0)], 98.6, 101.0)),
              ("tr_hull_lamp", "L", side_plate([(531.0, 36.0), (575.0, 36.0), (572.0, 44.0), (534.0, 44.0)], 100.8, 102.4)),
              ("tr_fender", "W", fender),
              ("tr_fender_cap", "G", side_plate([(614.0, 108.0), (788.0, 108.0), (780.0, 112.0), (622.0, 112.0)], 86.0, 103.0))]
    for k, y in enumerate((640.0, 701.0)):
        layers.append((f"tr_fender_lamp{k}", "L", side_plate([(y - 12.0, 94.0), (y + 16.0, 94.0), (y + 13.0, 101.0), (y - 9.0, 101.0)], 103.6, 105.0)))
    for k in range(4):
        layers.append((f"tr_hull_slat{k}", "K", side_plate([(540.0, 62.0 + 7.5 * k), (594.0, 62.0 + 7.5 * k), (594.0, 66.0 + 7.5 * k), (540.0, 66.0 + 7.5 * k)], 98.8, 100.4)))
    tie = box(46.0, 86.0, 556.0, 580.0, 74.0, 96.0, 3.0)
    layers.append(("tr_hull_tie", "K", tie))
    layers.append(("tr_fender_tie", "K", box(46.0, 84.0, 596.0, 612.0, 78.0, 98.0, 3.0)))
    for s, tag in ((1, "R"), (-1, "L")):
        for n, colour, part in layers:
            put(f"{n}_{tag}", colour, part if s > 0 else mirror(part, about=Plane.YZ), f"bogie_{tag}")


def roof_armour(put):
    """Chunky roof blocks of reference_v18: stepped white and red armour along both roof edges, lamps and hatches."""
    layers = []
    for k, (y0, y1, colour) in enumerate(((356.0, 440.0, "W"), (446.0, 540.0, "W"), (546.0, 640.0, "B"), (646.0, 742.0, "W"))):
        side = [(y0, 252.0), (y0 + 12.0, 262.0), (y1 - 14.0, 262.0), (y1, 252.0), (y1, 249.0), (y0, 249.0)]
        block = kit.prism_x(side, 62.0, 90.0)
        block = block - kit.prism_z([(70.0, y0 + 18.0), (82.0, y0 + 18.0), (82.0, y1 - 22.0), (70.0, y1 - 22.0)], 260.4, 266.0)
        for j in range(3):
            block = block - kit.prism_z([(62.0, y0 + 24.0 + 9.0 * j), (68.0, y0 + 24.0 + 9.0 * j), (68.0, y0 + 28.0 + 9.0 * j),
                                         (62.0, y0 + 28.0 + 9.0 * j)], 259.6, 266.0)
        layers.append((f"roofarm{k}", colour, block))
        layers.append((f"roofarm_inset{k}", "A" if colour == "W" else "G",
                       box(70.4, 81.6, y0 + 18.4, y1 - 22.4, 259.4, 262.6, 1.0)))
        layers.append((f"roofarm_lamp{k}", "L", box(90.0 - 0.6, 91.6, y0 + 24.0, y0 + 52.0, 252.5, 257.0, 0.5)))
        layers.append((f"roofarm_foot{k}", "K", box(64.0, 88.0, y0 + 6.0, y1 - 6.0, 238.0, 249.4, 1.5)))
        for j, y in enumerate((y0 + 8.0, y1 - 10.0)):
            layers.append((f"roofarm_bolt{k}{j}", "G", cyl((76.0, y, 261.4), (0, 0, 1), 2.1, 3.0, 0.4)))
    layers.append(("rooftail", "A", kit.prism_x([(752.0, 249.0), (766.0, 266.0), (806.0, 266.0), (826.0, 250.0), (826.0, 244.0), (752.0, 244.0)], 58.0, 94.0)))
    layers.append(("rooftail_cap", "W", box(64.0, 88.0, 774.0, 804.0, 265.4, 269.0, 1.4)))
    for s, tag in ((1, "R"), (-1, "L")):
        for n, colour, part in layers:
            put(f"{n}_{tag}", colour, part if s > 0 else mirror(part, about=Plane.YZ), f"pod_{tag}")


LEG_HINGE_AT = (430.0, 92.0)                          # (y, z) of the landing-leg pivot under the floor beam


def landing_legs(put):
    """Two landing legs, modelled folded up (towing); lower_legs() swings them down for parking."""
    y, z = LEG_HINGE_AT
    for s, tag in ((1, "R"), (-1, "L")):
        x0, x1 = min(s * 22.0, s * 32.0), max(s * 22.0, s * 32.0)
        put(f"tr_leg_{tag}", "G", box(x0, x1, y - 5.0, y + 86.0, z - 9.0, z - 1.0, 2.0), "tail")
        put(f"tr_legfoot_{tag}", "K", box(x0 - 5.0, x1 + 5.0, y + 82.0, y + 90.0, z - 12.0, z + 2.0, 2.0), "tail")
        put(f"tr_legpin_{tag}", "G", cyl((s * 27.0, y, z - 2.0), (1, 0, 0), 4.2, 16.0, 0.6), "tail")
        put(f"tr_leglug_{tag}", "K", box(x0 + 1.0, x1 - 1.0, y - 8.0, y + 8.0, z - 2.0, z + 8.0, 1.6), "tail")


def lower_legs(mods):
    """The same pieces with each landing leg turned a quarter turn down about its pivot (trailer parked alone)."""
    y, z = LEG_HINGE_AT
    turn = rig.R((1, 0, 0), -90.0, (0.0, y, z - 2.0))
    return [(n, c, rig.place(p, turn) if n.startswith(("tr_leg_", "tr_legfoot_")) else p, m) for n, c, p, m in mods]


def modules():
    """[(piece name, colour, part in trailer coordinates, module)]."""
    with contextlib.redirect_stdout(io.StringIO()):
        stowed = old.stowed_equipment()
        frame = old.frame_pieces(stowed, legs_down=False)
    out = []

    def put(name, colour, part, module):
        part = big(part, 0.4)
        if part is None:
            return
        base = name[:-2] if name.endswith(("_R", "_L")) else name
        base = base.replace("_ext", "").replace("_aft", "")
        rivets = []
        if base in DETAIL:
            part, rivets = greeble.detail(part, min_area=DETAIL[base], inset=2.6, width=0.7, depth=0.6, rivet_r=1.0,
                                          max_faces=4)
        out.append((name, colour, part, module))
        out.extend((f"{name}_rivet{i}", "G", r, module) for i, r in enumerate(rivets))

    for name, colour, part, group in stowed:
        side = "L" if name.endswith("_L") else "R"
        module = {"wing": f"pod_{side}", "blade": f"pod_{side}", "cannon": f"cannon_{side}"}.get(group, "core")
        put(name, colour, moved(sized(part), SHIFT_T), module)

    for name, colour, part, _ in frame:
        side = "L" if name.endswith("_L") else "R"
        if name.startswith(("tframe_tyre", "tframe_rim", "tframe_cap", "tframe_axle", "tframe_leg", "tframe_ram",
                            "tframe_king")):
            continue                                              # rebuilt below at the new size
        q = moved(sized(part), SHIFT_T)
        base = name[:-2] if name.endswith(("_R", "_L")) else name
        if any(base.startswith(g) for g in GEAR) and not base.startswith("tframe_rear"):
            continue                                              # the running gear is rebuilt below
        for n2, q2 in lengthen(name, q):
            if base.startswith(CORE):
                put(n2, colour, q2, "hatch")
            elif base.startswith(TAIL):
                put(n2, colour, q2, "tail")
            elif base.startswith(SPLIT) and not name.endswith(("_R", "_L")):
                for tag, xr in (("R", (0.15, 300.0)), ("L", (-300.0, -0.15))):
                    put(f"{n2}_half{tag}", colour, clip(q2, x=xr), f"pod_{tag}")
            else:
                put(n2, colour, q2, f"pod_{side}")

    side_covers(put)
    landing_legs(put)
    roof_armour(put)
    lower_skirts(put)

    # ---------------------------------------------------------------- running gear: the same 56 mm wheel as the robot
    tyre, rim, cap = truckform.wheel_parts(spec.WHEEL_R, spec.WHEEL_W)
    x = spec.HALF_TRACK + 5.0 - spec.WHEEL_W / 2
    for i, ay in enumerate(AXLE_Y):
        for s, tag in ((1, "R"), (-1, "L")):
            for nm, col, solid in (("tyre", "K", tyre), ("rim", "G", rim), ("cap", "G", cap)):
                part = moved(solid, (x, ay, spec.WHEEL_R))
                put(f"tr_{nm}{i}_{tag}", col, part if s > 0 else mirror(part, about=Plane.YZ), f"bogie_{tag}")
            axle = cyl((s * (x - 24.0), ay, spec.WHEEL_R), (1, 0, 0), 4.6, 30.0, 0.8)
            put(f"tr_axle{i}_{tag}", "K", axle, f"bogie_{tag}")
            put(f"tr_arm{i}_{tag}", "K", box(min(s * 40.0, s * 50.0), max(s * 40.0, s * 50.0), ay - 7.0, ay + 7.0,
                                             spec.WHEEL_R - 6.0, 92.0, 2.0), f"bogie_{tag}")
    for s, tag in ((1, "R"), (-1, "L")):
        put(f"tr_chassis_{tag}", "K", box(min(s * 36.0, s * 52.0), max(s * 36.0, s * 52.0), AXLE_Y[0] - 40.0,
                                          AXLE_Y[-1] + 6.0, 58.0, 100.0, 2.0), f"bogie_{tag}")
        put(f"tr_hinge_{tag}", "G", cyl((s * 66.0, 640.0, 98.0), (0, 1, 0), 5.0, 150.0, 0.8), f"bogie_{tag}")

    # ---------------------------------------------------------------- coupling: kingpin and the drawbar pipe
    pin_top = old.FIFTH_TOP * SCALE + SHIFT_T[2] + 2.0
    put("tr_kingpin", "G", cyl((0.0, FIFTH_Y, (110.0 + pin_top) / 2), (0, 0, 1), 3.9, pin_top - 110.0, 0.0), "tail")
    put("tr_kingflange", "G", cyl((0.0, FIFTH_Y, 112.6), (0, 0, 1), 5.8, 3.2, 0.6), "tail")
    # ball end that clicks into the cup on the cab's back wall, then the big silver pipe into the red coupler
    from build123d import Sphere
    put("tr_pipe_ball", "G", Sphere(6.0).moved(rig.location(rig.T(0, 209.0, 133.0))), "tail")
    put("tr_pipe_neck", "K", cyl((0.0, 216.5, 133.0), (0, 1, 0), 4.2, 13.0, 0.0), "tail")
    put("tr_pipe", "G", cyl((0.0, 250.0, 133.0), (0, 1, 0), 11.0, 56.0, 1.6), "tail")
    for i, (y, r, w) in enumerate(((224.5, 13.4, 5.0), (238.0, 12.4, 3.0), (268.0, 14.0, 8.0))):
        put(f"tr_pipe_collar{i}", "G", cyl((0.0, y, 133.0), (0, 1, 0), r, w, 1.2), "tail")
    put("tr_pipe_root", "K", box(-9.0, 9.0, 270.0, 286.0, 124.0, 142.0, 2.0), "tail")
    return out


SPLIT_Y = 590.0                                      # each side wall folds here: front stays with the wing, rear -> pylon
ROOF_HINGE = ((0, 1, 0), (92.0, 0.0, 236.0))         # along the top edge of the right wall: roof half folds down inside
BOGIE_HINGE = ((0, 1, 0), (81.0, 0.0, 98.0))         # along the lower rail: wheels fold up inside the rear wall
ROOF_LAYER, GEAR_LAYER = 50.0, 92.0
WALL_SHIFT = 70.0                                    # winged: the front wall slides outward along the wing
TAIL_TOP = np.array((0.0, 150.0, 236.0))             # winged: upper end of the tail brace
TAIL_ANGLE = 58.0                                     # degrees back from straight down
PYLON_X, PYLON_FACE_Y, PYLON_Z = 50.0, 118.0, 236.0  # winged: inner edge, front face and height of the pylons
ROOF_PARTS = ("tframe_deck", "tframe_roof", "tframe_rearcap", "roofarm", "rooftail", "tframe_cradle")


def halves(mods):
    """Cut every wall piece at SPLIT_Y and label it: shellF/shellR (wall), roofF/roofR (roof half), bogie, spine."""
    out = []
    for name, colour, part, module in mods:
        kind = module.split("_")[0]
        if kind not in ("pod", "cover", "tail", "bogie") or name.startswith(("wing", "blade")):
            out.append((name, colour, part, module))
            continue
        if kind == "bogie":
            out.append((name, colour, part, module))
            continue
        roof = name.startswith(ROOF_PARTS)
        pieces = [("F", clip(part, y=(-100.0, SPLIT_Y))), ("R", clip(part, y=(SPLIT_Y, 900.0)))]
        for end, q in pieces:
            if q is None:
                continue
            if kind == "tail":
                if end == "F":
                    out.append((f"{name}__{end}", colour, q, "spine"))
                else:
                    for side, xr in (("R", (0.15, 300.0)), ("L", (-300.0, -0.15))):
                        h = clip(q, x=xr)
                        if h is not None:
                            out.append((f"{name}__{end}{side}", colour, h, f"shellR_{side}"))
            else:
                label = ("roof" if roof else "shell") + end
                out.append((f"{name}__{end}", colour, q, f"{label}_{module[-1]}"))
    return out


def wing_back_x(mods):
    """How far the front wall has to move inboard to sit wholly behind the wing."""
    wing = [p.bounding_box().min.X for n, c, p, m in mods if m == "pod_R" and n.startswith(("wing", "blade"))]
    wall = [p.bounding_box().max.X for n, c, p, m in mods if m == "shellF_R"]
    return max(wall) - float(np.percentile(wing, 40)) + 1.0


def pylon_motion():
    """Right rear wall: its length hangs straight down, its outer face looks forward, its height runs outward."""
    m = np.eye(4)
    m[:3, :3] = ((0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (0.0, -1.0, 0.0))   # X->-y (front), Y->-z (down), Z->+x (out)
    anchor_t, anchor_w = np.array((105.0, SPLIT_Y, 96.0)), np.array((PYLON_X, PYLON_FACE_Y, PYLON_Z))
    m[:3, 3] = anchor_w - m[:3, :3] @ anchor_t
    return m


def spine_motion():
    """Front floor beam and coupler: a tail brace that leans from the low back down to the floor behind."""
    upright = np.eye(4)
    upright[:3, :3] = ((1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))   # trailer +Y -> up, trailer top -> forward
    top_trailer = np.array((0.0, SPLIT_Y, 100.0))
    return (rig.T(*TAIL_TOP) @ rig.R((1, 0, 0), TAIL_ANGLE) @ upright @ rig.T(*(-top_trailer)))


HATCH_AT = np.array((0.0, 262.0, 196.0))              # winged: middle of the front hatch box, on the back of the spine


def hatch_motion(mods):
    """The trailer's front centre box turns half a turn and becomes the backpack's rear hatch."""
    boxes = [p.bounding_box() for n, c, p, m in mods if m == "hatch"]
    mid = np.array([(min(getattr(b.min, a) for b in boxes) + max(getattr(b.max, a) for b in boxes)) / 2 for a in "XYZ"])
    return rig.T(*(HATCH_AT - mid)) @ rig.R((0, 0, 1), 180.0, mid)


def winged_matrices(mods):
    """{module: matrix from trailer coordinates to the winged robot}."""
    pod = pod_motion()
    flip = np.diag((-1.0, 1.0, 1.0, 1.0))
    mirrored_ = lambda m: flip @ m @ flip
    wall = pod @ rig.T(-wing_back_x(mods), WALL_SHIFT, 0.0)
    pylon = pylon_motion()
    # the folded roof and wheel layers ride on swing links, each in its own depth behind the wall
    roof = rig.T(-ROOF_LAYER, 0.0, 0.0) @ rig.R(ROOF_HINGE[0], -90.0, ROOF_HINGE[1])
    gear = rig.T(-GEAR_LAYER, 0.0, 0.0) @ rig.R(BOGIE_HINGE[0], -180.0, BOGIE_HINGE[1])
    out = {"core": core_motion(), "spine": spine_motion(), "hatch": hatch_motion(mods)}
    for side in "RL":
        put = (lambda m: m) if side == "R" else mirrored_
        out[f"shellF_{side}"] = put(wall)
        out[f"roofF_{side}"] = put(wall @ roof)
        out[f"shellR_{side}"] = put(pylon)
        out[f"roofR_{side}"] = put(pylon @ roof)
        out[f"bogie_{side}"] = put(pylon @ gear)
    return out


def winged_items(mods, mats=None):
    """Move every trailer module to its place on the standing robot (chest frame = robot display frame)."""
    mods = halves(mods)
    mats = mats or winged_matrices(mods)
    with contextlib.redirect_stdout(io.StringIO()):
        deployed = {n: (c, p) for n, c, p, g in wings.build()}
    out = []
    for name, colour, part, module in mods:
        base = name.split("_rivet")[0]
        if base in deployed:                              # equipment: its own winged geometry, scaled the same way
            if "_rivet" in name:
                continue
            c, p = deployed[name]
            out.append((name, c, moved(sized(p), SHIFT_A), module.replace("pod", "wing")))
        elif module in mats:
            out.append((name, colour, rig.place(part, mats[module]), module))
        else:
            raise KeyError(f"trailer piece {name} ({module}) has no winged position")
    return out


# ------------------------------------------------------------------------------------------------ nesting reliefs
# who gives way: the module later in this list is pocketed where it would meet one earlier in the list
PRIORITY = ("pod", "core", "cannon", "shellF", "shellR", "hatch", "roofF", "roofR", "bogie", "spine")


def relieve(mods, mats, verbose=False):
    """Cut nesting pockets so that no two modules share space in the trailer pose or in the winged pose."""
    import voxel
    res = 1.5
    winged = {n: p for n, c, p, m in winged_items(mods, mats)}
    rank = lambda m: PRIORITY.index(m.split("_")[0])
    records = [[n, c, p, m] for n, c, p, m in mods]
    keys = lambda p: np.sort(voxel.fill(p, res))
    cuts = 0
    for pose in ("trailer", "winged"):
        placed = []                                     # (module, world solid, voxel keys) of everything already final
        for r in sorted(range(len(records)), key=lambda i: rank(records[i][3])):
            name, colour, part, module = records[r]
            if part is None:
                continue
            motion = np.eye(4) if pose == "trailer" else mats.get(module)
            if pose == "winged" and motion is None:     # wing, core and cannon keep their own shape: never cut
                if name in winged:
                    placed.append((module, winged[name], keys(winged[name])))
                continue
            world = rig.place(part, motion) if pose == "winged" else part
            mine = keys(world)
            # the outer side panels (cover_*) are what you see on the trailer: they are never pocketed
            if rank(module) >= PRIORITY.index("shellF") and len(mine) and not name.startswith("cover"):
                bb = world.bounding_box()
                changed = False
                for other, solid, theirs in placed:
                    if other == module or not len(theirs) or rank(other) > rank(module):
                        continue
                    if voxel.member(mine, theirs).sum() * res ** 3 / 1000 < 0.12:
                        continue
                    try:
                        home = rig.place(solid, np.linalg.inv(motion)) if pose == "winged" else solid
                        left = [x for x in (part - home).solids() if x.volume > 12.0]
                    except Exception:                   # noqa: BLE001
                        continue
                    cuts += 1
                    changed = True
                    part = None if not left else big(left[0] if len(left) == 1 else Compound(children=left), 12.0)
                    if part is None:
                        break
                    world = rig.place(part, motion) if pose == "winged" else part
                    mine = keys(world)
                records[r][2] = part
                if changed and verbose and cuts % 25 == 0:
                    print(f"    {pose}: {cuts} pockets cut", flush=True)
            if part is not None:
                placed.append((module, world, mine))
    if verbose:
        print(f"  {cuts} nesting pockets cut")
    return [tuple(r) for r in records if r[2] is not None]


def build_trailer(cache_dir):
    """Build the trailer once, cut its nesting pockets, and save it with the winged-pose matrices."""
    from build123d import export_brep
    import json
    mods = halves(modules())
    mats = winged_matrices(mods)
    mods = relieve(mods, mats, verbose=True)
    dst = Path(cache_dir) / "trailer"
    dst.mkdir(exist_ok=True)
    meta = []
    for i, (name, colour, part, module) in enumerate(mods):
        export_brep(part, str(dst / f"{i}.brep"))
        meta.append((name, colour, module))
    (dst / "trailer.json").write_text(json.dumps({"pieces": meta, "mats": {k: v.tolist() for k, v in mats.items()}}),
                                      encoding="utf-8")
    print(f"trailer saved: {len(mods)} pieces")


def load_trailer(cache_dir):
    """(modules in trailer coordinates, winged matrices)."""
    from build123d import import_brep
    import json
    dst = Path(cache_dir) / "trailer"
    data = json.loads((dst / "trailer.json").read_text(encoding="utf-8"))
    mods = [(n, c, import_brep(str(dst / f"{i}.brep")), m) for i, (n, c, m) in enumerate(data["pieces"])]
    return mods, {k: np.array(v) for k, v in data["mats"].items()}


if __name__ == "__main__":
    build_trailer(sys.argv[1])
