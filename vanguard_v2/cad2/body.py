"""
The truck body as a few large, unbroken swap pieces over the folded robot.

Truck frame (print mm): bumper face Y=0, road Z=0, +Y to the tail.  The look is the cleaner reference_v18 truck
(cad/truckform.py).  Nothing here is ever trimmed on the outside: the pieces are only hollowed where the folded robot
sits inside them.
    nose     grille, headlights, hood, bumper and front fenders      (one piece)
    cab      cab, roof and stacks                                    (rides on the robot's back)
    side_R/L step box and fuel tank, covering the forearms
    pod_R/L  rear fender pods over the legs
    deck     black machinery deck with the fifth wheel
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build123d import Compound, Location, scale  # noqa: E402

import greeble  # noqa: E402
import kit  # noqa: E402
import spec  # noqa: E402
import truckform  # noqa: E402
from truckform import box, cyl  # noqa: E402

S = spec.TRUCK_SCALE                         # 1.30
SX = S * 1.14                                # a little wider, so shoulders, forearms and wheels sit inside the body
DECK_TOP = 111.0                             # top skin of the rear pods: the folded legs reach 108 under it
AXLES_Y = (297.7, 366.0)                     # the robot's own rear wheel centres when folded


def big(shape, min_vol=0.3):
    if shape is None:
        return None
    sols = [s for s in shape.solids() if s.volume >= min_vol]
    if not sols:
        return None
    return sols[0] if len(sols) == 1 else Compound(children=sols)


def shell_pieces():
    out = []
    for n, c, p, g in truckform.build():
        if g in ("whl", "frame"):
            continue
        out.append((n, c, scale(p, by=(SX, S, S), about=(0, 0, 0)), g))
    return out


def stretch(part, sx=1.0, sy=1.0, sz=1.0, about=(0.0, 0.0, 0.0)):
    return scale(part, by=(sx, sy, sz), about=about)


class Piece:
    def __init__(self, name):
        self.name, self.items = name, []

    def add(self, name, colour, part, min_vol=0.3):
        part = big(part, min_vol)
        if part is not None:
            self.items.append((name, colour, part))

    def detail(self, name, colour, part, **kw):
        part = big(part)
        if part is None:
            return
        part, rivets = greeble.detail(part, **kw)
        self.add(name, colour, part)
        for i, r in enumerate(rivets):
            self.add(f"{name}_rivet{i}", "G", r, 0.05)


DETAILED = {"hood_shell": 160.0, "cab_shell": 300.0, "cab_backwall": 200.0, "bmp_mid": 220.0, "bmp_pod": 200.0,
            "bmp_wing": 200.0, "ffen_arch": 260.0, "ffen_top": 200.0, "roof_hump": 180.0, "hdl_brow": 160.0,
            "stk_muffler": 220.0, "step_box": 200.0, "tank_box": 200.0}


def from_shell(piece, n, c, p):
    base = n[:-2] if n.endswith(("_R", "_L")) else n
    if base in DETAILED:
        piece.detail(n, c, p, min_area=DETAILED[base], max_faces=8)
    else:
        piece.add(n, c, p, 0.05)


# ------------------------------------------------------------------------------------------------ side boxes
def side_box(piece, items, s):
    """The drawing's step box and tank, stretched taller and a little longer so the folded forearm is inside."""
    for n, c, p, g in items:
        if g not in ("step", "tank") or not n.endswith("_R" if s > 0 else "_L"):
            continue
        q = stretch(stretch(p, sy=1.17, about=(0, 251.0, 0)), sz=1.52, about=(0, 0, 10.5))
        from_shell(piece, n, c, q)


def side_extras(piece, s):
    tag = "R" if s > 0 else "L"
    bb = Compound(children=[p for n, c, p in piece.items]).bounding_box()
    xo = bb.max.X if s > 0 else bb.min.X
    for i, y in enumerate((203.0, 244.0)):
        piece.add(f"tank_strap_{tag}{i}", "G", box(min(xo - s * 0.6, xo + s * 0.9), max(xo - s * 0.6, xo + s * 0.9), y, y + 3.2, 32.0, bb.max.Z - 3, 0.3))
    piece.add(f"tank_cap_rim_{tag}", "G", cyl((xo + s * 0.4, 224.0, 66.0), (1, 0, 0), 5.2, 1.8, 0.5), 0.05)
    piece.add(f"tank_cap_{tag}", "K", cyl((xo + s * 1.2, 224.0, 66.0), (1, 0, 0), 3.2, 1.8, 0.5), 0.05)
    piece.add(f"step_handle_{tag}", "G", cyl((xo + s * 1.6, 142.0, 74.5), (0, 1, 0), 1.2, 18.0, 0.3), 0.05)
    for i, y in enumerate((134.0, 150.0)):
        piece.add(f"step_handle_post_{tag}{i}", "G", cyl((xo + s * 0.4, y, 74.5), (1, 0, 0), 1.3, 3.0, 0.3), 0.05)


# ------------------------------------------------------------------------------------------------ rear fender pods
def pod_solid(s, inset=0.0):
    x0, x1 = 15.0 + inset, 91.0 - inset
    top = DECK_TOP - inset
    front = [(x0, 66.0), (x0, top - 5), (x0 + 5, top), (x1 - 16, top), (x1, top - 15), (x1, 66.0)]
    side = [(246.0 + inset, 66.0), (246.0 + inset, 84.0), (258.0 + inset, top - 7), (268.0 + inset, top),
            (392.0 - inset, top), (408.0 - inset, top - 12), (418.0 - inset, top - 20), (418.0 - inset, 66.0)]
    if s < 0:
        front = [(-x, z) for x, z in reversed(front)]
    return kit.prism_y(front, 240.0, 424.0) & kit.prism_x(side, -100.0, 100.0)


def pod(piece, items, s):
    tag = "R" if s > 0 else "L"
    bx = lambda a, b, *rest, **kw: box(min(s * a, s * b), max(s * a, s * b), *rest, **kw)  # noqa: E731
    shell = pod_solid(s)
    # a stepped shoulder along the outer edge and a raised lamp pad on top, like the drawing's fender caps
    pad = bx(52.0, 78.0, 288.0, 346.0, DECK_TOP - 0.5, DECK_TOP + 3.2, 1.6)
    shell = shell + pad
    dip = [(318.0, DECK_TOP + 6), (326.0, DECK_TOP - 9), (338.0, DECK_TOP - 9), (346.0, DECK_TOP + 6)]
    shell = shell - (kit.prism_x(dip, -100.0, 100.0) & bx(74.0, 96.0, 300.0, 370.0, 80.0, 130.0, 0))
    grooves = [bx(15.0, 95.0, y, y + 1.2, DECK_TOP - 0.8, DECK_TOP + 1.0, 0) for y in (276.0, 358.0, 386.0)]
    grooves += [bx(90.2, 95.0, y, y + 1.2, 72.0, 96.0, 0) for y in (270.0, 332.0, 396.0)]
    grooves += [bx(90.2, 95.0, 262.0, 404.0, 77.0, 78.2, 0)]
    for g in grooves:
        shell = shell - g
    # service hatches on the top skin and a ribbed panel on the back face
    for a, b, c, d in ((20.0, 48.0, 280.0, 292.0), (20.0, 48.0, 362.0, 382.0)):
        frame = bx(a, b, c, d, DECK_TOP - 0.7, DECK_TOP + 1.0, 0) - bx(a + 0.9, b - 0.9, c + 0.9, d - 0.9, DECK_TOP - 1.0, DECK_TOP + 2.0, 0)
        shell = shell - frame
    for i in range(4):
        shell = shell - bx(28.0, 74.0, 416.2, 424.0, 73.0 + 4.6 * i, 75.0 + 4.6 * i, 0)
    # recesses for the lamps and the vents
    lamp_top = bx(54.0, 72.0, 292.0, 316.0, DECK_TOP + 2.0, DECK_TOP + 6.0, 0.6)
    lamp_side = bx(89.4, 95.0, 292.0, 346.0, 85.0, 93.0, 0.6)
    shell = shell - lamp_top - lamp_side
    vents = [bx(89.6, 95.0, 362.0 + 7.0 * i, 365.6 + 7.0 * i, 82.0, 94.0, 0.3) for i in range(4)]
    for v in vents:
        shell = shell - v
    hollow = pod_solid(s, 3.0) - bx(0.0, 100.0, 240.0, 424.0, 108.6, 130.0, 0)
    piece.detail(f"pod_shell_{tag}", "B", shell - hollow, min_area=420.0, max_faces=5)
    piece.add(f"pod_lamp_top_bed_{tag}", "A", lamp_top & bx(54.0, 72.0, 292.0, 316.0, DECK_TOP + 2.0, DECK_TOP + 2.9, 0))
    piece.add(f"pod_lamp_top_{tag}", "L", bx(56.5, 69.5, 295.0, 313.0, DECK_TOP + 2.8, DECK_TOP + 4.0, 0.5))
    piece.add(f"pod_lamp_side_bed_{tag}", "K", bx(89.2, 90.0, 292.0, 346.0, 85.0, 93.0, 0.2))
    piece.add(f"pod_lamp_side_{tag}", "L", bx(89.8, 91.2, 296.0, 342.0, 86.8, 91.2, 0.4))
    for i in range(4):
        piece.add(f"pod_vent_{tag}{i}", "K", bx(88.6, 89.8, 362.0 + 7.0 * i, 365.6 + 7.0 * i, 82.0, 94.0, 0.2))
    for i, (y, z) in enumerate(((264.0, 88.0), (326.0, 102.0), (356.0, 74.0), (402.0, 88.0))):
        piece.add(f"pod_bolt_{tag}{i}", "G", cyl((s * 91.0, y, z), (1, 0, 0), 1.5, 1.6, 0.4), 0.05)
    rail_y = (352.0, 390.0)
    piece.add(f"pod_rail_{tag}", "G", cyl((s * 22.0, sum(rail_y) / 2, DECK_TOP + 3.4), (0, 1, 0), 1.2, 40.0, 0.3))
    for i, y in enumerate(rail_y):
        piece.add(f"pod_rail_post_{tag}{i}", "G", cyl((s * 22.0, y, DECK_TOP + 1.2), (0, 0, 1), 1.3, 4.6, 0.3))
    for i, (x, y) in enumerate(((22.0, 272.0), (44.0, 272.0), (46.0, 347.0), (22.0, 347.0), (76.0, 392.0))):
        z = DECK_TOP + (0.2 if x < 74 else -13.0)
        piece.add(f"pod_cap_{tag}{i}", "G", cyl((s * x, y, z), (0, 0, 1), 2.0, 1.6, 0.5), 0.05)
    # the drawing's wheel arches, lamps and tail lamps
    for n, c, p, g in items:
        if g == "rfen" and n.endswith(f"_{tag}") and not n.startswith("rfen_toplamp"):
            piece.add(n, c, p, 0.05)


# ------------------------------------------------------------------------------------------------ deck + fifth wheel
def deck(piece, items):
    body = box(-44.0, 44.0, 204.0, 250.0, 62.0, 104.0, 4.0) - box(-41.0, 41.0, 207.0, 247.0, 50.0, 100.0, 0)
    for k, x in enumerate((-28.0, -17.0, -6.0, 5.0, 16.0, 27.0)):
        body = body - box(x - 2.0, x + 2.0, 210.0, 244.0, 102.6, 106.0, 0.4)
    piece.detail("deck_box", "K", body, min_area=500.0, max_faces=4)
    for s, tag in ((1, "R"), (-1, "L")):
        piece.add(f"deck_airtank_{tag}", "G", cyl((s * 37.0, 227.0, 103.0), (0, 1, 0), 6.0, 38.0, 1.6))
        for i, y in enumerate((214.0, 240.0)):
            piece.add(f"deck_strap_{tag}{i}", "K",
                      cyl((s * 37.0, y, 103.0), (0, 1, 0), 6.9, 2.6, 0.4) - cyl((s * 37.0, y, 103.0), (0, 1, 0), 5.9, 5.0, 0))
        piece.add(f"deck_pipe_{tag}", "G", cyl((s * 20.0, 227.0, 106.0), (0, 1, 0), 2.2, 44.0, 0.6))
        piece.add(f"deck_valve_{tag}", "G", box(min(s * 17.0, s * 23.0), max(s * 17.0, s * 23.0), 221.0, 233.0, 103.0, 110.0, 1.2))
    # centre channel between the pods, with the spine and the cross ribs
    spine = box(-15.0, 15.0, 250.0, 406.0, 84.0, 100.0, 2.0)
    for i in range(12):
        spine = spine - box(-11.0, 11.0, 256.0 + 12.0 * i, 261.0 + 12.0 * i, 98.4, 104.0, 0)
    piece.add("deck_spine", "K", spine)
    for i, y in enumerate((262.0, 392.0)):
        piece.add(f"deck_rib{i}", "G", box(-15.2, 15.2, y, y + 6.0, 98.0, 104.0, 1.0))
    saddle = box(-30.0, 30.0, 298.0, 346.0, 99.0, DECK_TOP + 1.5, 2.6)
    piece.add("fifth_saddle", "K", saddle)
    lift = DECK_TOP + 1.2 - min(p.bounding_box().min.Z for n, c, p, g in items if n == "fifth_plate")
    for n, c, p, g in items:
        if n in ("fifth_plate", "fifth_ring_cut"):
            piece.add(n, c, p.moved(Location((0, 0, lift))), 0.05)
    hitch = box(-14.0, 14.0, 400.0, 420.0, 62.0, 92.0, 3.0) - box(-7.0, 7.0, 414.0, 424.0, 69.0, 83.0, 1.0)
    piece.add("tail_hitch", "G", hitch)


# ------------------------------------------------------------------------------------------------ build
NOSE_GROUPS = ("grl", "hdl", "hood", "bmp", "ffen")
CAB_GROUPS = ("cab", "roof")
CAB_LIFT = 6.0


def build(verbose=False):
    items = shell_pieces()
    pieces = {n: Piece(n) for n in ("nose", "cab", "stack_R", "stack_L", "side_R", "side_L", "pod_R", "pod_L", "deck")}
    for n, c, p, g in items:
        if g in NOSE_GROUPS:
            from_shell(pieces["nose"], n, c, p)
        elif g == "stk":
            from_shell(pieces["stack_R" if n.endswith("_R") else "stack_L"], n, c, p.moved(Location((0, 0, CAB_LIFT))))
        elif g in CAB_GROUPS:
            from_shell(pieces["cab"], n, c, p.moved(Location((0, 0, CAB_LIFT))))
    for s, tag in ((1, "R"), (-1, "L")):
        side_box(pieces[f"side_{tag}"], items, s)
        side_extras(pieces[f"side_{tag}"], s)
        pod(pieces[f"pod_{tag}"], items, s)
    deck(pieces["deck"], items)
    import tow
    for n, c, p in tow.cab_socket():                  # the trailer's coupling clicks into this on the cab
        pieces["cab"].add(n, c, p, 0.05)
    if verbose:
        for k, v in pieces.items():
            print(f"  {k:8s} {len(v.items)} parts")
    return pieces


def static_cut(pieces, core, verbose=False):
    """Hollow every piece where the folded robot sits.  One pose only: the pieces come off before the robot moves."""
    import rig
    import trim
    import units
    bodies = {m["body"] for m in core}
    for name, pc in pieces.items():
        u = units.Unit(name, ("chest", 0), [], "swap piece")
        u.pieces = list(pc.items)
        trim.trim(u, core, [rig.TRUCK], bodies, min_cm3=0.04, verbose=verbose)
        pc.items = u.pieces
    return pieces


PIECES_FILE = "pieces.json"


def save(pieces, dst):
    import json
    from build123d import export_brep
    dst = Path(dst); dst.mkdir(parents=True, exist_ok=True)
    meta = []
    for key, pc in pieces.items():
        for i, (n, c, p) in enumerate(pc.items):
            f = f"{key}__{i:03d}_{n}.brep"
            export_brep(p, str(dst / f))
            meta.append({"piece": key, "name": n, "color": c, "file": f})
    (dst / PIECES_FILE).write_text(json.dumps(meta), encoding="utf-8")


def load(src):
    import json
    from build123d import import_brep
    src = Path(src)
    pieces = {}
    for m in json.loads((src / PIECES_FILE).read_text(encoding="utf-8")):
        pc = pieces.setdefault(m["piece"], Piece(m["piece"]))
        pc.items.append((m["name"], m["color"], import_brep(str(src / m["file"]))))
    return pieces
