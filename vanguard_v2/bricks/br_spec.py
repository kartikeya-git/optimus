"""
THE BLOCK TRAILER (round 5): the trailer is one solid, level box built from blocks; the same blocks make the armour.

BOX frame: x sideways (right half x > 0), y from the nose (0) to the tail (LENGTH), z up from the road.
ARMOURED frames, in which each block is also drawn:
  body   the combined form itself (floor z 0, the robot's soles at z 100)
  leg    the right leg stood upright (its 15 degree stance taken out), then leaned out again
  foot   the combined form shifted sideways so that the numbers match the leg's

Every block is ONE rigid piece with two places: its box in the trailer and its place on the robot.  A block is given
by its size on the robot, which way its three robot axes point in the trailer, and the low corner of its trailer box.
The block therefore has the same size in both, and the box is designed first: the blocks' trailer boxes tile its skin.
"""
HW = 94.0                       # half width of the box (the truck is 184 wide)
LENGTH = 400.0
TOP = 176.0                     # roof
SOLE = 10.0                     # bottom of the deep front half
FENDER = 52.0                   # bottom of the rear half, over the wheels

WHEEL_R, WHEEL_W = 25.0, 20.0
WHEEL_Y = (268.0, 321.0, 374.0)
WHEEL_X = (74.0, 94.0)

# axis words: where the block's own +x, +y, +z point in the trailer
PX, NX = (1, 0, 0), (-1, 0, 0)
PY, NY = (0, 1, 0), (0, -1, 0)
PZ, NZ = (0, 0, 1), (0, 0, -1)
SAME = (PX, PY, PZ)             # no turn
FRONT_UP = (PX, NZ, PY)         # its front (-y) becomes the roof, its length (z) runs toward the tail
BACK_UP = (PX, PZ, NY)          # its back (+y) becomes the roof, its top (z) points to the nose
SIDE_LONG = (PX, NZ, PY)        # outer face stays outward, its height (z) runs toward the tail
FACE_OUT = (PY, NX, PZ)         # its front (-y) becomes the side wall, its width (x) runs toward the tail
WING = (PY, NX, PZ)             # its span (x) runs toward the tail, its front face becomes the side wall
FLAT_OUT = (PX, NZ, PY)


def poly(*pts):
    return [(float(a), float(b)) for a, b in pts]


# name: (frame, (x0,x1, y0,y1, z0,z1) on the robot, axes, trailer low corner, mirrored pair?, comes from)
#   comes from: the side the block is pushed on from, on the robot, in its own frame ((0,0,0) = the core)
#   The order of this list is the order of priority: where two blocks would meet on the robot, the later one gives way.
BLOCKS = {
    # ---------------------------------------------------------------- leg: a clamshell round the robot's lower leg
    "stilt":    ("leg",  (-18, 56, -58, 38, 17, 112),  (PX, NZ, PY), (0, 194, 14),    True,  (0, 0, 0)),
    "shin":     ("leg",  (-16, 62, -72, -34, 104, 228), FRONT_UP,    (16, 242, 138),  True,  (0, -1, 0)),
    "flank":    ("leg",  (62, 80, -48, 38, 122, 226),  (PX, NZ, PY), (76, 262, 52),   True,  (0, -1, 0)),
    "heel":     ("leg",  (-22, 72, 38, 72, 54, 176),   SAME,         (0, 366, 54),    True,  (0, 1, 0)),
    "beam":     ("leg",  (14, 40, 72, 90, 92, 236),    (PZ, PX, PY), (56, 244, 14),   True,  (0, 1, 0)),
    "shinlow":  ("leg",  (-2, 50, -50, -30, 40, 100),  FACE_OUT,     (74, 210, 52),   True,  (0, -1, 0)),
    "flare":    ("leg",  (56, 74, -39, 39, 36, 96),    SAME,         (76, 0, 52),     True,  (1, 0, 0)),
    "ankle":    ("foot", (62, 78, -40, 44, 0, 42),     SAME,         (78, 136, 10),   True,  (1, 0, 0)),
    "foot":     ("foot", (-18, 62, -80, 56, 0, 42),    SAME,         (14, 0, 10),     True,  (0, 0, -1)),
    "knee":     ("leg",  (-4, 56, -62, -44, 228, 288), FACE_OUT,     (76, 78, 52),    True,  (0, 0, 1)),
    # ---------------------------------------------------------------- shoulder, wing, arm
    "pauldron": ("body", (62, 110, -39, 39, 332, 396), SAME,         (46, 0, 112),    True,  (1, 0, 0)),
    "wing":     ("body", (110, 230, 0, 18, 320, 384),  WING,         (76, 78, 112),   True,  (1, 0, 0)),
    "winglet":  ("body", (112, 176, 0, 16, 256, 320),  WING,         (78, 198, 112),  True,  (0, 0, -1)),
    "forearm":  ("body", (92, 108, -30, 30, 260, 332), (PX, NZ, PY), (78, 138, 52),   True,  (1, 0, 0)),
    # ---------------------------------------------------------------- chest, back
    "vent":     ("body", (2, 48, -64, -44, 296, 366),  SAME,         (0, 0, 106),     True,  (0, -1, 0)),
    "abdomen":  ("body", (-62, 62, -72, -44, 242, 296), SAME,        (-62, 0, 52),    False, (0, -1, 0)),
    "pack":     ("body", (-46, 46, 30, 74, 284, 394),  BACK_UP,      (-46, 20, 132),  False, (0, 1, 0)),
    "pylon":    ("body", (46, 76, 39, 57, 232, 390),   BACK_UP,      (46, 78, 158),   True,  (1, 0, 0)),
    "blade":    ("body", (-46, 46, 74, 90, 196, 308),  BACK_UP,      (-46, 130, 160), False, (0, 1, 0)),
}

# faceted outlines in the block's own robot frame: front (x,z), side (y,z), plan (x,y).  Missing = plain box.
SHAPES = {
    # the foot plate stops flush with the column's front: the front shin block below it keeps its full height
    "stilt": dict(side=poly((-29.9, 17), (30, 17), (38, 28), (38, 112), (-29.9, 112)),
                  front=poly((-6, 17), (46, 17), (56, 30), (56, 112), (-6, 112))),
    "foot": dict(side=poly((-80, 0), (56, 0), (56, 38), (52, 42), (-68, 42), (-80, 31)),
                 plan=poly((-18, -75), (-13, -80), (57, -80), (62, -75), (62, 56), (-18, 56))),
    "ankle": dict(side=poly((-40, 0), (44, 0), (44, 38), (40, 42), (-36, 42), (-40, 38))),
    "shin": dict(front=poly((-16, 104), (62, 104), (62, 228), (4, 228), (-16, 206)),
                 side=poly((-72, 110), (-66, 104), (-34, 104), (-34, 228), (-68, 228), (-72, 224)),
                 plan=poly((-16, -68), (-12, -72), (58, -72), (62, -68), (62, -34), (-16, -34))),
    "flank": dict(side=poly((-48, 125), (-45, 122), (35, 122), (38, 125), (38, 223), (35, 226), (-45, 226), (-48, 223))),
    "heel": dict(front=poly((-22, 64), (-12, 54), (62, 54), (72, 64), (72, 173), (69, 176), (-19, 176), (-22, 173))),
    "beam": dict(side=poly((72, 100), (80, 92), (90, 92), (90, 228), (82, 236), (72, 236))),
    "shinlow": dict(front=poly((1, 40), (47, 40), (50, 43), (50, 100), (-2, 100), (-2, 43))),
    "flare": dict(front=poly((56, 36), (74, 36), (74, 92), (70, 96), (56, 96))),
    "knee": dict(front=poly((-4, 231), (-1, 228), (53, 228), (56, 231), (56, 285), (53, 288), (-1, 288), (-4, 285))),
    "pauldron": dict(front=poly((62, 332), (106, 332), (110, 336), (110, 392), (106, 396), (62, 396)),
                     side=poly((-39, 336), (-35, 332), (35, 332), (39, 336), (39, 392), (35, 396), (-35, 396), (-39, 392))),
    "wing": dict(front=poly((110, 320), (216, 320), (230, 334), (230, 372), (214, 384), (110, 384))),
    # the winglet keeps a tab at its tip: it fills the corner of the box under the shin block
    "winglet": dict(front=poly((112, 256), (168, 256), (176, 266), (176, 282), (154, 282), (154, 320), (112, 320))),
    "forearm": dict(side=poly((-30, 263), (-27, 260), (27, 260), (30, 263), (30, 329), (27, 332), (-27, 332), (-30, 329))),
    "vent": dict(front=poly((2, 299), (5, 296), (45, 296), (48, 299), (48, 366), (2, 366))),
    # a hip plate that is thin in front of the knees, with a lip at the top that carries its pin
    "abdomen": dict(front=poly((-34, 242), (34, 242), (62, 262), (62, 296), (-62, 296), (-62, 262)),
                    side=poly((-72, 242), (-62.4, 242), (-62.4, 288.4), (-44, 288.4), (-44, 296), (-72, 296))),
    "pack": dict(front=poly((-46, 288), (-42, 284), (42, 284), (46, 288), (46, 394), (-46, 394))),
    "blade": dict(front=poly((-26, 196), (26, 196), (46, 220), (46, 308), (-46, 308), (-46, 220))),
    "pylon": dict(side=poly((39, 235), (39, 390), (53, 390), (57, 386), (57, 236), (53, 232), (42, 232))),
}

# detail on faces that are hidden inside the box but show on the robot: grooves only, so the box stays tight.
# (face axis, face position, outline in the two other axes, depth)
def _slots(a0, b0, n, w, h, step):
    return [poly((a0, b0 + step * i), (a0 + w, b0 + step * i), (a0 + w, b0 + step * i + h), (a0, b0 + step * i + h))
            for i in range(n)]


def _frame(a0, a1, b0, b1, c=4.0, w=0.8):
    ring = [(a0 + c, b0), (a1 - c, b0), (a1, b0 + c), (a1, b1 - c), (a1 - c, b1), (a0 + c, b1), (a0, b1 - c), (a0, b0 + c)]
    out = []
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        dx, dy = x1 - x0, y1 - y0
        n = (dx * dx + dy * dy) ** 0.5
        ox, oy = -dy / n * w / 2, dx / n * w / 2
        ex, ey = dx / n * w / 2, dy / n * w / 2
        out.append(poly((x0 - ex + ox, y0 - ey + oy), (x1 + ex + ox, y1 + ey + oy), (x1 + ex - ox, y1 + ey - oy),
                        (x0 - ex - ox, y0 - ey - oy)))
    return out


HIDDEN = {
    # foot top: a toe split, vents and a panel frame (frame axes x, y)
    "foot": [(2, 42.0, o, 1.4) for o in _frame(-8, 52, -66, -30) + _slots(6, -60, 4, 32, 3.0, 7.0)
             + [poly((20.8, -80), (23.2, -80), (23.2, -68), (20.8, -68))]],
    # wing and winglet backs (axes x, z)
    "wing": [(1, 18.0, o, 1.4) for o in _frame(118, 196, 328, 376, 8.0) + _slots(126, 336, 5, 40, 3.2, 8.0)],
    "winglet": [(1, 16.0, o, 1.4) for o in _frame(118, 150, 264, 312, 6.0) + _slots(123, 272, 4, 22, 3.0, 9.0)],
}

# robot bodies each block must clear (None = whatever lies in its window)
CLEAR_GAP = 0.8
