"""
The truck as armour that the robot carries.  The robot's own bodies are the chassis (see rig.TRUCK); this module
adds the body shell as moving units, traced from reference_v18 through cad/truckform.py and scaled by 1.3.

Truck frame: bumper face at Y=0, road Z=0, +Y to the tail.  Every unit is defined where the drawing puts it and
folds to its robot position only through the hinges and slides listed with it (units.Unit).
"""
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Compound, scale  # noqa: E402

import greeble  # noqa: E402
import kit  # noqa: E402
import rig  # noqa: E402
import spec  # noqa: E402
import truckform  # noqa: E402
import units  # noqa: E402
import voxel  # noqa: E402
from truckform import box, cyl  # noqa: E402

FACE_NAMES = re.compile(r"^(chest_keel|grille_|keel_badge|chin_|window_|pod_)")
FACE_POLE = (0.0, 114.5, 120.5)                  # chest-face swing axis (along X), truck frame
CAB_SQUASH, CAB_BASE = 0.78, 95.0                # cab height above the chest back is lowered to keep the backpack slim
VOX = 1.5


def big(shape, min_vol=1.0):
    """The solid pieces of a shape worth keeping (None if nothing is left)."""
    if shape is None:
        return None
    solids = [s for s in shape.solids() if s.volume >= min_vol]
    if not solids:
        return None
    return solids[0] if len(solids) == 1 else Compound(children=solids)


def clip(part, x=(-400, 400), y=(-100, 900), z=(-100, 500)):
    return big(part & box(x[0], x[1], y[0], y[1], z[0], z[1], 0))


class Shell:
    """truckform's pieces scaled to the new truck: {name: (colour, part)}."""

    def __init__(self):
        self.p = {n: (c, scale(p, by=spec.TRUCK_SCALE, about=(0, 0, 0))) for n, c, p, g in truckform.build()}

    def take(self, pattern):
        return [(n, c, p) for n, (c, p) in self.p.items() if re.match(pattern, n)]


def add(unit, name, colour, part, min_vol=0.3):
    part = big(part, min_vol)
    if part is not None:
        unit.pieces.append((name, colour, part))


def detail(unit, name, colour, part, **kw):
    if part is None:
        return
    part, rivets = greeble.detail(part, **kw)
    add(unit, name, colour, part)
    for i, r in enumerate(rivets):
        add(unit, f"{name}_rivet{i}", "G", r, 0.05)


def build(verbose=False):
    shell = Shell()
    out = []

    def unit(name, carrier, ops, mechanism):
        u = units.Unit(name, carrier, ops, mechanism)
        out.append(u)
        return u

    # ---------------------------------------------------------------- cab: the robot's backpack, fixed to the chest
    cab = unit("cab", ("chest", 0), [], "rigid: the cab is the backpack")
    squash = lambda p: scale(p, by=(1.0, 1.0, CAB_SQUASH), about=(0, 0, CAB_BASE))
    hollow = box(-44.0, 44.0, 96.0, 199.0, 94.0, 131.0, 2.0)
    relief = box(-80.0, 80.0, 186.0, 260.0, 40.0, 129.0, 0)             # room for the waist to turn underneath
    for n, c, p in shell.take(r"(cab|roof)_"):
        q = clip(squash(p), z=(96.0, 400))
        if q is None:
            continue
        q = big(q - relief, 0.3)
        if q is None:
            continue
        if n == "cab_shell":
            q = q - hollow - box(-44.0, 44.0, 60.0, 120.0, 94.0, 111.0, 0)      # the hood drawer enters here
            detail(cab, n, c, big(q), min_area=300.0)
        elif n in ("roof_deck", "roof_hump", "cab_backwall"):
            if n != "roof_deck":
                q = q - hollow
            detail(cab, n, c, big(q), min_area=180.0, max_faces=8)
        else:
            add(cab, n, c, q)
    for s, tag in ((1, "R"), (-1, "L")):          # pivot pins of the chest swing arms, spanning in to the cab walls
        add(cab, f"face_pivot_{tag}", "G", cyl((s * 34.0, FACE_POLE[1], FACE_POLE[2]), (1, 0, 0), 3.0, 24.0, 0.4))
    # drawbar socket on the cab back wall: the trailer's coupling pipe clicks its ball into this cup
    cup = cyl((0.0, 204.0, 133.0), (0, 1, 0), 9.0, 12.0, 1.2) - cyl((0.0, 209.0, 133.0), (0, 1, 0), 6.2, 9.0, 0.0)
    add(cab, "drawbar_socket", "G", cup)
    add(cab, "drawbar_boss", "K", box(-13.0, 13.0, 190.0, 200.0, 126.0, 141.0, 1.6))
    for k, x in enumerate((-9.5, 9.5)):
        add(cab, f"drawbar_bolt{k}", "G", cyl((x, 201.0, 138.0), (0, 1, 0), 1.6, 2.0, 0.4), 0.1)

    for s, tag in ((1, "R"), (-1, "L")):
        add(cab, f"hood_rail_{tag}", "G", box(min(s * 40.4, s * 45.4), max(s * 40.4, s * 45.4), 96.0, 197.0, 96.4, 100.4, 0.8))
        add(cab, f"hood_rail_foot_{tag}", "K", box(min(s * 41.0, s * 49.0), max(s * 41.0, s * 49.0), 150.0, 168.0, 96.4, 103.0, 1.0))
        add(cab, f"stack_pin_{tag}", "G", cyl((s * 50.0, 196.0, 101.0), (1, 0, 0), 3.6, 20.0, 0.6))
        add(cab, f"stack_lug_{tag}", "K", box(min(s * 40.0, s * 47.0), max(s * 40.0, s * 47.0), 184.0, 200.0, 97.0, 133.0, 1.6))

    # ---------------------------------------------------------------- hood: top skin slides into the cab, sides fold under it
    slide = ("slide", (0.0, 96.0, 0.0))
    hood = unit("hood", ("chest", 0), [slide], "drawer: two rails slide it 96 mm back into the cab")
    full = shell.p["hood_shell"][1]
    skin = big(full - full.moved(rig.location(rig.T(0, 0, -4.5))))
    skin = clip(skin, z=(96.5, 300))
    detail(hood, "hood_skin", "A", skin, min_area=160.0)
    for s, tag in ((1, "R"), (-1, "L")):
        add(hood, f"hood_runner_{tag}", "G", box(min(s * 35.8, s * 40.2), max(s * 35.8, s * 40.2), 70.0, 118.0, 96.6, 101.4, 0.8))
    for n, c, p in shell.take(r"hood_(stripe|flash)"):
        add(hood, n, c, clip(p, z=(96.5, 300)))
    for s, tag in ((1, "R"), (-1, "L")):
        side = unit(f"hoodside{tag}", ("chest", 0),
                    [("hinge", (0, 1, 0), (s * 41.0, 0.0, 95.5), s * 90.0), slide],
                    "piano hinge under the hood skin folds the side flat, then it rides in with the hood")
        piece = clip(full, x=(38.0, 90.0) if s > 0 else (-90.0, -38.0), z=(52.0, 96.2))
        if piece is not None:
            thin = big(piece - piece.moved(rig.location(rig.T(-s * 3.6, 0, 0))))
            detail(side, f"hood_side_{tag}", "A", thin, min_area=140.0, max_faces=3)

    # ---------------------------------------------------------------- stacks: hinge up from lying to standing
    for s, tag in ((1, "R"), (-1, "L")):
        st = unit(f"stack{tag}", ("chest", 0), [("hinge", (1, 0, 0), (0.0, 196.0, 100.0), 90.0)],
                  "one hinge at the cab's rear corner, with a detent at each end")
        for n, c, p in shell.take(rf"stk_.*_{tag}$"):
            add(st, n, c, clip(p, z=(97.0, 300.0)), 0.2)

    # ---------------------------------------------------------------- rear fenders ride on the wheel carriages
    for s, tag in ((1, "R"), (-1, "L")):
        rob = -s                                   # the legs are turned about at the waist: robot -X is truck +X
        for k, car in enumerate(("wheel_front", "wheel_rear")):
            u = unit(f"fender{k}{tag}", (car, rob), [], f"fixed to the {car.replace('_', ' ')} carriage, so it follows its wheel")
            pat = rf"rfen_(arch{k}|lampbed{k}|lamp{k}|toplampbed{k}|toplamp{k}" + ("|cornerlamp" if k else "") + rf")_{tag}$"
            for n, c, p in shell.take(pat):
                q = clip(p, y=(200.0, 398.0), z=(30.0, 200.0))
                if q is None:
                    continue
                if n.startswith("rfen_arch"):
                    detail(u, n, c, q, min_area=150.0, max_faces=5)
                else:
                    add(u, n, c, q)

    # ---------------------------------------------------------------- fifth wheel: one half on each shin
    lift = rig.location(rig.T(0, 0, 33.0))
    for s, tag in ((1, "R"), (-1, "L")):
        u = unit(f"fifth{tag}", ("shin", -s), [("hinge", (0, 1, 0), (s * 0.8, 0.0, 113.0), s * 90.0)],
                 "each half hinges along the inner edge of its shin: flat on top in truck form, hidden between the legs as a robot")
        half = (0.8, 40.0) if s > 0 else (-40.0, -0.8)
        for n, c, p in shell.take(r"fifth_(plate|ring_cut)"):
            add(u, f"{n}_{tag}", c, clip(p.moved(lift), x=half))
        add(u, f"fifth_web_{tag}", "K", box(min(s * 0.8, s * 9.0), max(s * 0.8, s * 9.0), 306.0, 342.0, 92.0, 118.0, 1.2))

    # ---------------------------------------------------------------- white side tanks: armour on the backs of the thighs
    for s, tag in ((1, "R"), (-1, "L")):
        u = unit(f"tank{tag}", ("thigh", -s), [], "screwed to the thigh's rear face")
        for n, c, p in shell.take(rf"tank_.*_{tag}$"):
            q = p.moved(rig.location(rig.T(-s * 8.0, 6.0, 0)))
            if n.startswith("tank_box"):
                detail(u, n, c, q, min_area=200.0, max_faces=6)
            else:
                add(u, n, c, q)
        add(u, f"tank_stem_{tag}", "K", box(min(s * 22.0, s * 40.0), max(s * 22.0, s * 40.0), 216.0, 236.0, 38.0, 50.0, 2.0))

    # ---------------------------------------------------------------- headlight corners: lamp plates on swing arms
    for s, tag in ((1, "R"), (-1, "L")):
        u = unit(f"corner{tag}", ("shoulder", s), [("slide", (0.0, 46.0, 0.0)), ("hinge", (1, 0, 0), (0.0, 91.0, 41.0), -90.0)],
                 "two rails draw the lamp plate back to the shoulder front, then a 38 mm swing arm lays it flat on top")
        xs = (39.5, 70.0) if s > 0 else (-70.0, -39.5)
        for n, c, p in shell.take(rf"hdl_.*_{tag}$"):
            q = clip(p, x=xs, y=(0.0, 40.0))
            if q is None:
                continue
            q = big(q.moved(rig.location(rig.T(0, -11.0, 0))) & box(-90, 90, 3.0, 15.5, 0, 140, 0), 0.15)
            if n.startswith("hdl_lamp"):
                q = q.moved(rig.location(rig.T(0, -0.9, 0))) if q is not None else None
            add(u, n, c, q, 0.15)
        xb = (38.5, 82.0) if s > 0 else (-82.0, -38.5)
        for n, c, p in shell.take(rf"bmp_.*_{tag}$"):
            q = clip(p, x=xb, y=(0.0, 15.5))
            if q is None:
                continue
            if n.startswith(("bmp_wing", "bmp_pod_R", "bmp_pod_L")):
                detail(u, n, c, q, min_area=150.0, max_faces=4)
            else:
                add(u, n, c, q, 0.15)
        add(u, f"corner_back_{tag}", "K", box(min(s * 41.0, s * 76.0), max(s * 41.0, s * 76.0), 11.0, 15.4, 30.0, 82.0, 1.2))
        for k, z in enumerate((40.0, 66.0)):
            add(u, f"corner_rail{k}_{tag}", "G", box(min(s * 40.0, s * 45.0), max(s * 40.0, s * 45.0), 14.0, 86.0, z - 2.4, z + 2.4, 0.6))

    # ---------------------------------------------------------------- front wheel arches, fixed to the shoulders
    for s, tag in ((1, "R"), (-1, "L")):
        u = unit(f"arch{tag}", ("shoulder", s), [], "screwed to the outer end of the shoulder: it arches over the front wheel")
        xr = (86.6, 93.8) if s > 0 else (-93.8, -86.6)       # just outside the path the arm sweeps past the shoulder
        for n, c, p in shell.take(rf"ffen_(arch|top|liner)_{tag}$"):
            q = clip(p.moved(rig.location(rig.T(s * 13.0, 0, 0))), x=xr)
            if q is None:
                continue
            if n.startswith("ffen_arch"):
                detail(u, n, c, q, min_area=200.0, max_faces=3)
            else:
                add(u, n, c, q)
        for k, y in enumerate((76.0, 116.0)):                 # two stays carry the arch back to the shoulder shell
            add(u, f"arch_stay{k}_{tag}", "K", box(min(s * 70.0, s * 88.0), max(s * 70.0, s * 88.0), y - 3.0, y + 3.0, 62.0, 68.0, 1.0))
    linkage(unit, add, out)
    return out


def linkage(unit, add_, out):
    """The real parts behind the rig's joints: without these the moved bodies would not be attached to anything."""
    truck_world = rig.world(rig.TRUCK)

    def on(u, part):
        """A part authored in the robot's own frame, stored in the truck frame of the unit's carrier."""
        return rig.place(part, truck_world[u.carrier])

    for s, tag in ((1, "R"), (-1, "L")):
        # clavicle swing link: hinge A on a chest post, hinge B is the shoulder pitch pin
        u = unit(f"clav{tag}", ("clavicle", s), [], "41 mm swing link: one pin in a chest post, one pin through the shoulder")
        bar = box(min(s * 42.6, s * 48.4), max(s * 42.6, s * 48.4), -6.0, 6.0, 243.0, 284.0, 2.4)
        add(u, f"clav_bar_{tag}", "G", on(u, bar))
        for nm, z in (("a", 284.0), ("b", 243.0)):
            add(u, f"clav_eye_{nm}_{tag}", "K", on(u, cyl((s * 45.5, 0.0, z), (1, 0, 0), 7.2, 7.0, 1.0)))
        add(u, f"clav_pin_a_{tag}", "G", on(u, cyl((s * 38.0, 0.0, 284.0), (1, 0, 0), 3.0, 18.0, 0.4)))
        add(u, f"clav_pin_b_{tag}", "G", on(u, cyl((s * 53.0, 0.0, 243.0), (1, 0, 0), 3.6, 14.0, 0.4)))
        post = unit(f"clavpost{tag}", ("chest", 0), [], "part of the chest shell: carries the swing link's upper pin")
        add(post, f"clav_post_{tag}", "K", on(post, box(min(s * 28.0, s * 38.0), max(s * 28.0, s * 38.0), -5.0, 6.0, 262.0, 289.0, 2.0)))
        # telescoping leg axles
        for k, (car, z) in enumerate((("wheel_front", 102.0), ("wheel_rear", 44.0))):
            ax = unit(f"axle{k}{tag}", (car, s), [], "square axle sliding 18 mm in a sleeve inside the shin")
            add(ax, f"axle_shaft{k}_{tag}", "G", on(ax, box(min(s * 11.0, s * 36.0), max(s * 11.0, s * 36.0), 27.6, 34.4, z - 3.4, z + 3.4, 1.2)))


def chest_face(meta):
    """The robot's own chest front (grille, lamp blocks, chin) plus the centre bumper: it swings up to be the nose."""
    face = units.Unit("face", ("chest", 0), [("hinge", (1, 0, 0), FACE_POLE, 90.0)],
                      "two 103 mm arms swing the whole chest front up and over, from the nose back down onto the chest")
    to_truck = rig.R((1, 0, 0), -90.0, FACE_POLE) @ rig.lying()
    kept = []
    for m in meta:
        if m["body"] == "chest" and FACE_NAMES.match(m["name"]):
            face.pieces.append((m["name"], m["color"], rig.place(m["part"], to_truck)))
        elif m["body"] not in ("stack", "rifle"):
            kept.append(m)
    # the two swing arms run UNDER the hood in truck form (truck y, z) from the pivot down to the back of the chest face;
    # in robot form they lie in two narrow slots inside the upper chest, so they never show
    path = [(FACE_POLE[1], FACE_POLE[2]), (103.0, 90.0), (64.0, 85.0), (34.0, 85.0)]
    for s, tag in ((1, "R"), (-1, "L")):
        xs = (min(s * 18.6, s * 23.0), max(s * 18.6, s * 23.0))
        for k, ((y0, z0), (y1, z1)) in enumerate(zip(path, path[1:])):
            length = float(np.hypot(y1 - y0, z1 - z0))
            nx, nz = -(z1 - z0) / length * 2.8, (y1 - y0) / length * 2.8
            bar = kit.prism_x([(y0 + nx, z0 + nz), (y1 + nx, z1 + nz), (y1 - nx, z1 - nz), (y0 - nx, z0 - nz)], *xs)
            face.pieces.append((f"face_arm{k}_{tag}", "G", bar))
        for k, (y, z) in enumerate(path):
            face.pieces.append((f"face_arm_eye{k}_{tag}", "K", cyl((s * 20.8, y, z), (1, 0, 0), 3.6, 4.6, 0.6)))
    shell = Shell()
    for n, c, p in shell.take(r"bmp_(mid|chin)$"):
        detail(face, n, c, clip(p, x=(-38.0, 38.0), y=(0.0, 12.0)), min_area=150.0, max_faces=2)
    add(face, "bmp_bar", "G", box(-37.5, 37.5, 2.0, 9.0, 13.0, 21.0, 2.0))
    add(face, "bmp_screen", "K", box(-34.0, 34.0, 8.0, 13.0, 42.0, 52.0, 1.0))
    for k in range(7):
        add(face, f"bmp_screen_slat{k}", "G", box(-30.0 + 9.4 * k, -26.0 + 9.4 * k, 6.8, 8.4, 43.0, 50.5, 0.4), 0.05)
    for s, tag in ((1, "R"), (-1, "L")):
        add(face, f"bmp_lamp_bed_{tag}", "A", box(min(s * 20.0, s * 35.0), max(s * 20.0, s * 35.0), 0.4, 3.0, 25.0, 36.0, 0.6))
        add(face, f"bmp_lamp_c_{tag}", "L", box(min(s * 22.0, s * 33.0), max(s * 22.0, s * 33.0), -0.5, 1.0, 27.5, 33.5, 0.4), 0.05)
        add(face, f"bmp_rib_{tag}", "K", box(min(s * 18.0, s * 28.0), max(s * 18.0, s * 28.0), 7.0, 14.0, 40.0, 53.0, 1.0))
    return face, kept
