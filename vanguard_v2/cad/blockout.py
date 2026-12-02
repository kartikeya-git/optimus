"""
Vanguard V2 - robot BLOCKOUT (overall shape only; no joints, no transformation, no fine detail).

Every mass is an outline traced on reference_v16/02_robot_normal_and_armored.webp (source-image pixels,
viewer's-right half, which is not covered by the rifle) and mirrored. Depth (Y) comes from the side view.
Frame: +X viewer's right, -Y front, +Z up, millimetres, ground at Z = 0.

Usage: python blockout.py <out_dir>     -> one STL per mass + scene.json (user colours + reference colours)
"""
import json
import math
import sys
from pathlib import Path

from build123d import (Box, BuildLine, BuildPart, BuildSketch, Cylinder, Locations, Mode, Plane, Polyline, chamfer,
                       export_stl, loft, make_face, mirror)

HEIGHT_MM = 240.0
GROUND_PY, TOP_PY = 807.0, 118.0
S = HEIGHT_MM / (GROUND_PY - TOP_PY)          # mm per reference pixel
# the reference is a slightly turned perspective render, so each height band has its own centre line
CX = {"head": 315, "chest": 305, "pelvis": 308, "arm": 316, "leg": 320}


def Z(py):
    return (GROUND_PY - py) * S


def section(pts_xz, y):
    with BuildSketch(Plane.XZ.offset(-y)) as sk:
        with BuildLine():
            Polyline(*pts_xz, close=True)
        make_face()
    return sk.sketch


def loft_y(stations):
    """stations: [(y, [(x, z), ...])] with equal vertex counts."""
    with BuildPart() as bp:
        loft([section(p, y) for y, p in stations], ruled=True)
    return bp.part


def inset(pts, c):
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    mx, mz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    kx = max(0.35, 1 - 2 * c / max(max(xs) - min(xs), 1e-3))
    kz = max(0.35, 1 - 2 * c / max(max(zs) - min(zs), 1e-3))
    return [(mx + (x - mx) * kx, mz + (z - mz) * kz) for x, z in pts]


def armour(pts, y0, y1, cf=3.0, cb=2.0):
    """Faceted armour volume: traced outline, chamfered toward the front (y0) and back (y1)."""
    cf, cb = min(cf, (y1 - y0) * 0.4), min(cb, (y1 - y0) * 0.4)
    return loft_y([(y0, inset(pts, cf)), (y0 + cf, pts), (y1 - cb, pts), (y1, inset(pts, cb))])


def px(poly, band):
    return [((x - CX[band]) * S, Z(y)) for x, y in poly]


def sym(half_uy):
    """Centre-line mass: half outline as (u_px, py) with u >= 0, listed top to bottom."""
    right = [(u * S, Z(y)) for u, y in half_uy]
    left = [(-x, z) for x, z in reversed(right) if x > 1e-6]
    return right + left


# name: (colour, kind, data...)  ; colours are keys: A(red/orange) B(blue/green) W white G grey K black L light
PAIRS, SINGLES = [], []


def pair(name, col, band, poly, y0, y1, cf=3.0, cb=2.0):
    PAIRS.append((name, col, armour(px(poly, band), y0, y1, cf, cb)))


def single(name, col, half, y0, y1, cf=3.0, cb=2.0):
    SINGLES.append((name, col, armour(sym(half), y0, y1, cf, cb)))


# ---------------------------------------------------------------- head
single("helmet", "B", [(0, 133), (13, 136), (21, 148), (23, 164), (20, 177), (12, 186), (0, 188)], -11, 13, 5, 6)
single("face", "W", [(0, 158), (15, 156), (16, 170), (10, 184), (0, 192)], -15.5, -8, 2.5, 1)
single("visor", "K", [(0, 157), (17, 152), (16, 163), (0, 166)], -16.0, -12, 1, 0.5)
pair("eye", "L", "head", [(318, 160), (329, 156), (328, 161), (318, 164)], -16.6, -14, 0.4, 0.2)
pair("brow", "B", "head", [(315, 150), (336, 143), (338, 153), (315, 160)], -17.2, -10, 1.5, 1)
single("crest", "A", [(0, 120), (8, 121), (10, 138), (7, 149), (0, 156)], -18.0, -6, 2.5, 3)
single("crest_gem", "L", [(0, 126), (4.5, 128), (5, 139), (0, 150)], -18.9, -16, 1, 0.5)
pair("horn", "B", "head", [(327, 150), (336, 142), (351, 116), (349, 139), (342, 156), (333, 158)], -13.5, -9, 1.2, 1)
pair("ear", "A", "head", [(335, 153), (343, 156), (344, 173), (336, 181)], -9, 6, 2, 2)
pair("cheek", "A", "head", [(331, 164), (337, 162), (336, 180), (328, 184)], -14.5, -8, 1.5, 1)
single("chin_tip", "L", [(0, 185), (4, 185), (3, 191), (0, 192)], -16.6, -14, 0.6, 0.3)
single("neck", "K", [(0, 180), (11, 180), (11, 196), (0, 196)], -8, 8, 2, 2)

# ---------------------------------------------------------------- chest / torso
single("torso_core", "K", [(0, 192), (56, 194), (74, 215), (62, 270), (44, 296), (0, 300)], -17, 21, 4, 6)
single("back_rail", "G", [(0, 204), (11, 204), (13, 288), (0, 292)], 18, 27, 1, 3)
pair("back_panel", "W", "chest", [(321, 202), (356, 200), (366, 218), (362, 272), (344, 286), (322, 282)], 17, 28, 1.5, 4)
pair("back_vent", "K", "chest", [(329, 222), (352, 220), (352, 252), (329, 254)], 26, 29.5, 0.5, 1)
for i, y in enumerate((225, 235, 245)):
    pair(f"back_lamp{i}", "A", "chest", [(332, y), (349, y - 1), (349, y + 6), (332, y + 7)], 28, 31, 0.5, 0.8)
pair("back_flank", "B", "chest", [(362, 204), (381, 208), (378, 262), (364, 272)], 8, 25, 1.5, 4)
pair("collar_box", "K", "chest", [(350, 172), (374, 170), (378, 196), (348, 198)], -17, 6, 3, 3)
pair("collar_lens", "G", "chest", [(355, 178), (369, 177), (370, 190), (355, 191)], -18.5, -15, 1, 0.5)
pair("upper_chest", "W", "chest", [(326, 194), (368, 192), (382, 200), (383, 217), (328, 217)], -25, 4, 5, 3)
pair("window_block", "A", "chest", [(329, 215), (374, 211), (387, 221), (384, 262), (371, 275), (331, 280)],
     -31, -12, 4, 2)
for i, (wx, wy) in enumerate([(340, 224), (358, 222), (340, 249), (358, 246)]):
    pair(f"pane{i}", "L", "chest", [(wx, wy + 1), (wx + 14, wy), (wx + 14, wy + 17), (wx, wy + 18)], -32.3, -29, 0.8, 0.3)
single("grille_hood", "W", [(0, 191), (23, 192), (30, 204), (29, 212), (0, 212)], -31, -10, 4, 3)
pair("grille_post", "W", "chest", [(325, 208), (332, 208), (333, 284), (324, 290)], -32, -16, 2, 2)
single("grille_back", "K", [(0, 210), (24, 210), (22, 286), (0, 286)], -26, -14, 1, 1)
for i in range(7):
    y = 214 + i * 10
    single(f"grille_bar{i}", "G", [(0, y), (22.5 - i * 0.3, y), (22.2 - i * 0.3, y + 5), (0, y + 5)], -32.5, -24, 1.4, 0.4)
single("chin_bumper", "W", [(0, 285), (23, 283), (29, 292), (24, 310), (0, 312)], -32, -15, 4, 3)
single("chin_lamp", "L", [(0, 297), (15, 297), (14, 304), (0, 304)], -33, -30.5, 0.8, 0.3)
pair("flank", "W", "chest", [(334, 283), (362, 280), (366, 297), (350, 310), (336, 308)], -25, -5, 4, 3)
single("abdomen", "K", [(0, 298), (42, 298), (30, 316), (26, 336), (0, 338)], -14, 15, 4, 4)
pair("ab_piston", "G", "chest", [(338, 306), (346, 305), (343, 330), (336, 331)], -17, -11, 1.5, 1)

# ---------------------------------------------------------------- pelvis / hips
single("pelvis_core", "K", [(0, 322), (50, 324), (66, 346), (52, 378), (20, 392), (0, 394)], -13, 16, 4, 5)
single("pelvis_rear", "B", [(0, 326), (34, 328), (46, 352), (24, 382), (0, 386)], 11, 23, 2, 5)
single("codpiece", "W", [(0, 329), (17, 329), (23, 340), (19, 386), (10, 400), (0, 401)], -27, -11, 5, 2)
single("codpiece_lamp_hi", "L", [(0, 335), (12, 335), (11, 346), (0, 346)], -28, -25, 0.8, 0.3)
single("codpiece_lamp_lo", "L", [(0, 372), (10, 372), (8, 382), (0, 382)], -27.5, -24.5, 0.8, 0.3)
pair("hip_front", "B", "pelvis", [(332, 336), (371, 332), (381, 353), (371, 360), (336, 375), (331, 362)], -25, -9, 5, 2)
pair("hip_lamp", "L", "pelvis", [(343, 341), (362, 339), (363, 346), (344, 349)], -26, -23, 0.8, 0.3)
pair("hip_side", "B", "pelvis", [(372, 334), (397, 331), (411, 362), (421, 410), (413, 422), (394, 390), (372, 358)],
     -15, 18, 4, 4)

# ---------------------------------------------------------------- shoulders / arms
pair("shoulder_shell", "A", "arm", [(391, 190), (405, 171), (462, 154), (488, 156), (501, 182), (492, 197),
                                    (476, 195), (449, 211), (442, 240), (409, 243), (399, 229)], -25, 22, 8, 7)
pair("shoulder_face", "A", "arm", [(397, 195), (412, 181), (445, 172), (449, 190), (437, 224), (411, 232), (403, 222)],
     -28, -20, 3, 1)
pair("shoulder_slit", "L", "arm", [(450, 177), (474, 169), (476, 176), (452, 185)], -27.5, -23, 1, 0.5)
pair("shoulder_under", "W", "arm", [(406, 241), (437, 229), (450, 209), (477, 193), (475, 211), (461, 221),
                                    (455, 241), (435, 252), (414, 257)], -23, 18, 6, 5)
pair("shoulder_outer", "W", "arm", [(458, 214), (487, 207), (505, 240), (495, 251), (466, 246), (452, 232)],
     -17, 15, 2, 2)
pair("shoulder_vent", "G", "arm", [(488, 164), (499, 170), (500, 182), (490, 186)], -26.5, -20, 1, 0.5)
pair("shoulder_cap", "A", "arm", [(402, 168), (430, 160), (434, 170), (406, 180)], -12, 20, 3, 3)
pair("shoulder_joint", "K", "arm", [(385, 205), (410, 215), (425, 262), (397, 258)], -11, 12, 3, 3)
pair("upper_arm", "W", "arm", [(429, 252), (458, 245), (483, 298), (453, 307)], -12, 11, 4, 4)
pair("upper_arm_plate", "W", "arm", [(438, 262), (456, 256), (472, 290), (454, 297)], -14.5, -9, 2, 0.5)
pair("elbow", "K", "arm", [(450, 296), (478, 290), (488, 318), (460, 326)], -9, 9, 3, 3)
pair("forearm", "A", "arm", [(444, 321), (482, 300), (501, 300), (503, 336), (521, 395), (531, 428), (519, 429),
                             (490, 416), (470, 421), (464, 399), (443, 350)], -17, 15, 5, 5)
pair("forearm_plate", "A", "arm", [(456, 330), (488, 318), (508, 390), (478, 402)], -20, -13, 2.5, 0.5)
pair("forearm_window", "W", "arm", [(466, 366), (491, 358), (498, 386), (474, 394)], -21.5, -17, 1.2, 0.5)
pair("forearm_lamp", "L", "arm", [(472, 372), (488, 367), (492, 381), (477, 386)], -22.3, -20, 0.6, 0.3)
pair("forearm_outer_hi", "W", "arm", [(490, 297), (515, 301), (531, 346), (509, 354), (494, 330)], -12, 12, 1.6, 1.6)
pair("forearm_outer_lo", "W", "arm", [(506, 360), (531, 355), (538, 405), (522, 414), (509, 387)], -12, 12, 1.6, 1.6)
pair("forearm_gap", "G", "arm", [(500, 346), (527, 344), (529, 362), (505, 366)], -10, 10, 1, 1)
pair("fist", "K", "arm", [(460, 436), (486, 413), (516, 420), (521, 456), (496, 477), (465, 461), (458, 446)],
     -13, 9, 4, 4)
pair("fist_knuckle", "G", "arm", [(490, 424), (513, 428), (516, 452), (496, 462)], -15, -9, 2, 1)

# ---------------------------------------------------------------- legs
pair("thigh", "W", "leg", [(343, 371), (378, 361), (406, 452), (393, 472), (362, 466), (341, 397)], -15, 13, 5, 5)
pair("thigh_plate", "W", "leg", [(352, 377), (374, 371), (396, 440), (372, 447)], -19, -12, 3, 0.5)
pair("knee_back", "K", "leg", [(362, 445), (420, 440), (425, 500), (368, 505)], -10, 14, 3, 3)
pair("knee_cap", "W", "leg", [(372, 437), (409, 431), (427, 470), (424, 501), (405, 527), (384, 529), (373, 505),
                              (365, 469)], -29, -8, 7, 2)
for i, y in enumerate((446, 464, 482)):
    pair(f"knee_rib{i}", "B", "leg", [(383 + i * 3, y), (406 + i * 3, y - 3), (409 + i * 3, y + 9), (386 + i * 3, y + 12)],
         -30.5, -27, 1, 0.3)
pair("knee_tab", "B", "leg", [(419, 458), (436, 456), (446, 494), (428, 500)], -20, 6, 3, 3)
pair("knee_tab_lamp", "L", "leg", [(428, 463), (436, 463), (442, 488), (434, 490)], -21.2, -18, 0.8, 0.3)
pair("shin_core", "B", "leg", [(339, 494), (443, 490), (467, 567), (451, 579), (489, 690), (479, 709), (412, 715),
                               (396, 650), (361, 560), (344, 526)], -24, 15, 7, 6)
pair("shin_front_hi", "B", "leg", [(356, 505), (440, 500), (458, 560), (432, 572), (386, 574), (366, 548)],
     -30, -19, 5, 0.5)
pair("shin_status", "L", "leg", [(398, 535), (420, 531), (422, 541), (400, 545)], -31.3, -28, 0.8, 0.3)
pair("shin_spine", "B", "leg", [(390, 574), (452, 566), (486, 688), (466, 704), (424, 706)], -29, -19, 4, 0.5)
pair("shin_channel", "K", "leg", [(399, 573), (430, 567), (447, 636), (418, 643)], -30, -26, 1, 0.3)
for i, y in enumerate((579, 593, 607)):
    pair(f"shin_bar{i}", "L", "leg", [(404 + i * 3, y), (426 + i * 3, y - 4), (429 + i * 3, y + 6), (407 + i * 3, y + 10)],
         -31.2, -28, 0.8, 0.3)
pair("shin_inner", "W", "leg", [(345, 530), (360, 531), (388, 633), (411, 693), (413, 714), (386, 721), (361, 627),
                                (346, 548)], -22, 17, 4, 4)
pair("shin_inner_block", "W", "leg", [(386, 668), (407, 664), (416, 705), (394, 712)], -29, -6, 4, 3)
pair("shin_outer", "A", "leg", [(459, 583), (481, 578), (511, 690), (498, 714), (484, 708), (462, 626)], -17, 17, 4, 4)
pair("calf", "B", "leg", [(372, 510), (428, 508), (462, 640), (452, 690), (418, 695), (386, 600)], 8, 29, 2, 8)
pair("ankle", "K", "leg", [(428, 700), (478, 696), (482, 748), (432, 752)], -10, 12, 3, 3)
pair("ankle_guard", "W", "leg", [(417, 720), (448, 712), (451, 741), (414, 751)], -29, -6, 5, 3)
pair("ankle_guard_outer", "W", "leg", [(470, 711), (497, 715), (514, 745), (473, 744)], -29, -6, 5, 3)

# ---------------------------------------------------------------- feet (lofted front-to-back sections)
FOOT_SECTIONS = [(-40, 417, 506, 789), (-25, 401, 528, 766), (-6, 405, 521, 744), (12, 414, 508, 743),
                 (27, 424, 494, 770)]


def foot_part(sections, lift=0.0, narrow=0.0):
    st = []
    for y, x0, x1, top in sections:
        a, b = (x0 + narrow - CX["leg"]) * S, (x1 - narrow - CX["leg"]) * S
        h = Z(top) + lift
        st.append((y, [(a, 0.0), (b, 0.0), (b, h * 0.45), (b - (b - a) * 0.2, h), (a + (b - a) * 0.2, h),
                       (a, h * 0.45)]))
    return loft_y(st)


PAIRS.append(("foot", "B", foot_part(FOOT_SECTIONS)))
PAIRS.append(("toe_ridge", "W", foot_part([(-30, 446, 482, 765), (-6, 444, 486, 740), (6, 444, 486, 741)], lift=1.2)))
pair("toe_lamp", "L", "leg", [(452, 778), (480, 777), (484, 806), (456, 807)], -41.5, -37, 0.8, 0.3)


# ---------------------------------------------------------------- wheels + smokestacks (round masses)
def wheel(cx_px, cy_px, y, dia=34.0, wid=14.0):
    x, z = (cx_px - CX["leg"]) * S, Z(cy_px)
    r = dia / 2
    with BuildPart() as t:
        with Locations((x, y, z)):
            Cylinder(r, wid, rotation=(0, 90, 0))
        chamfer(t.edges(), 2.2)
        with Locations((x + wid / 2, y, z)):
            Cylinder(r * 0.64, 4.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
        for k in range(18):                                   # tread grooves around the circumference
            a = math.radians(k * 20)
            with Locations((x, y + r * math.cos(a), z + r * math.sin(a))):
                Box(wid + 2, 1.9, 2.6, rotation=(k * 20, 0, 0), mode=Mode.SUBTRACT)
        with Locations((x, y, z)):                            # centre rib groove
            Cylinder(r + 1, 1.2, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
            Cylinder(r - 1.0, 1.4, rotation=(0, 90, 0))
    with BuildPart() as h:
        with Locations((x + wid / 2 - 1.4, y, z)):
            Cylinder(r * 0.60, 1.8, rotation=(0, 90, 0))
        for k in range(6):                                    # open spoke windows
            a = math.radians(k * 60 + 30)
            with Locations((x + wid / 2 - 1.4, y + r * 0.37 * math.cos(a), z + r * 0.37 * math.sin(a))):
                Cylinder(r * 0.14, 6.0, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
        with Locations((x + wid / 2 - 0.2, y, z)):
            Cylinder(r * 0.17, 2.4, rotation=(0, 90, 0))
    return t.part, h.part


for i, (wx, wy) in enumerate(((462, 520), (490, 628))):
    tyre, hub = wheel(wx, wy, 6.0)
    PAIRS.append((f"tyre{i}", "K", tyre))
    PAIRS.append((f"hub{i}", "G", hub))


def stack():
    x = (416 - CX["arm"]) * S
    with BuildPart() as s:
        for py, r, h in ((168, 5.2, 12.0), (142, 3.6, 17.0), (126, 4.2, 2.2), (116, 3.0, 9.0)):
            with Locations((x, 14.0, Z(py))):
                Cylinder(r, h)
    return s.part


PAIRS.append(("smokestack", "G", stack()))
pair("stack_head", "W", "arm", [(406, 112), (405, 99), (419, 95), (427, 99), (427, 114), (416, 116)], 9, 19, 1.2, 1.2)
pair("stack_slot", "K", "arm", [(411, 101), (419, 99), (421, 109), (413, 111)], 7.8, 10, 0.4, 0.2)

USER_COLOURS = {"A": (0.80, 0.23, 0.020), "B": (0.055, 0.180, 0.110), "W": (0.75, 0.74, 0.71),
                "G": (0.20, 0.22, 0.25), "K": (0.025, 0.028, 0.032), "L": (0.88, 0.86, 0.78)}
REF_COLOURS = {**USER_COLOURS, "A": (0.50, 0.012, 0.012), "B": (0.012, 0.045, 0.28), "L": (1.0, 0.58, 0.08)}


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    parts, invalid = [], []
    items = list(SINGLES)
    for name, col, part in PAIRS:
        items.append((f"{name}_R", col, part))
        items.append((f"{name}_L", col, mirror(part, about=Plane.YZ)))
    lo, hi = [1e9] * 3, [-1e9] * 3
    for name, col, part in items:
        if not part.is_valid or part.volume <= 0:
            invalid.append(name)
        bb = part.bounding_box()
        lo = [min(a, b) for a, b in zip(lo, (bb.min.X, bb.min.Y, bb.min.Z))]
        hi = [max(a, b) for a, b in zip(hi, (bb.max.X, bb.max.Y, bb.max.Z))]
        stl = out / f"{name}.stl"
        export_stl(part, str(stl), tolerance=0.03, angular_tolerance=0.1)
        parts.append({"name": name, "color": col, "stl": str(stl)})
    scene = {"user_colours": USER_COLOURS, "ref_colours": REF_COLOURS, "parts": parts,
             "map": {"scale_mm_per_px": S, "ground_py": GROUND_PY, "centre_px": 313}}
    (out / "scene.json").write_text(json.dumps(scene), encoding="utf-8")
    print(f"masses: {len(items)}  invalid: {invalid}")
    print("size mm  W x D x H = " + " x ".join(f"{hi[i] - lo[i]:.1f}" for i in range(3)) + f"   zmin={lo[2]:.2f}")


if __name__ == "__main__":
    main()
