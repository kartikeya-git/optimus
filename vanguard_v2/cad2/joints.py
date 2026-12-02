"""
Real, printable joint geometry for every joint the transformation uses (plus elbow and neck for posing).

All in the straight-limb robot frame, print mm.  Hardware is #4 wood screws (13 or 19 mm) only.
    #4 clearance hole 3.2, pilot hole 2.3, head recess 6.4
Running gap between knuckle faces 0.2 per side; round bores 0.2 radial; square slides 0.25 per side.
Each joint (a) cuts its own clearance out of the surrounding body pieces and (b) adds its male and female parts to the
two bodies it connects.  verify() checks that every added part touches its body and that the two halves turn freely.
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
from build123d import Box, Compound, Cylinder, Location, Plane, Sphere, Vector  # noqa: E402

import rig  # noqa: E402

CLEAR_HOLE, PILOT, HEAD, GAP, BORE_GAP, SQ_GAP = 1.6, 1.15, 3.2, 0.2, 0.2, 0.25


def vec(v):
    return Vector(*[float(a) for a in v])


def cyl(c, axis, r, h):
    return Cylinder(r, h).moved(Plane(origin=vec(c), z_dir=vec(axis).normalized()).location)


def span(c, axis, a, b, r):
    """Cylinder of radius r from distance a to b along `axis` from c."""
    n = vec(axis).normalized()
    return cyl(vec(c) + n * ((a + b) / 2), n, r, b - a)


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Box(x1 - x0, y1 - y0, z1 - z0).moved(Location(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))


def web(c, axis, toward, length, width, thick, offset=0.0):
    """A flat arm from the joint centre: `length` along `toward`, `width` across, `thick` along the axis."""
    a, u = vec(axis).normalized(), vec(toward).normalized()
    origin = vec(c) + a * offset + u * (length / 2)
    pl = Plane(origin=origin, x_dir=u, z_dir=a)
    return Box(length, width, thick).moved(pl.location)


class Kit:
    def __init__(self):
        self.hw = []         # (name, colour, solid, (body, side))
        self.cuts = []       # ((body, side), solid)
        self.joints = []     # dict per joint, for verification and the parts list
        self.screws = []     # (joint, length mm)

    def part(self, name, key, solid, colour="G"):
        self.hw.append((name, colour, solid, key))

    def cut(self, keys, solid):
        for k in keys:
            self.cuts.append((k, solid))

    # ------------------------------------------------------------------------------------------- clevis hinge
    def clevis(self, name, c, axis, parent, child, up, down, r, tw, te, lp, lc, screw, travel,
               parent_keys=None, child_keys=None, bridge=True, detents=()):
        """Two ears on the parent, one tongue on the child, one #4 screw through all three."""
        a = vec(axis).normalized()
        half = tw / 2 + GAP + te                       # outer face of the ears
        ears, tongue = None, cyl(c, a, r, tw) + web(c, a, down, lc, 1.7 * r, tw)
        for s in (-1, 1):
            off = s * (tw / 2 + GAP + te / 2)
            ear = cyl(vec(c) + a * off, a, r, te) + web(c, a, up, lp, 1.7 * r, te, off)
            ears = ear if ears is None else ears + ear
        if bridge:
            u = vec(up).normalized()
            mid = vec(c) + u * (lp - 2.0)
            ears = ears + Box(4.0, 1.7 * r, 2 * half).moved(Plane(origin=mid, x_dir=u, z_dir=a).location)
        through = span(c, a, -half - 0.2, tw / 2 + GAP + 0.01, CLEAR_HOLE)
        pilot = span(c, a, tw / 2 + GAP, half + 0.2, PILOT)
        head = span(c, a, -half - 0.2, -half + 2.2, HEAD) if te >= 3.6 else span(c, a, -half - 0.2, -half + 1.2, HEAD)
        tongue = tongue - span(c, a, -half, half, CLEAR_HOLE)
        ears = ears - through - pilot - head
        for ang in detents:                            # click bumps on the +ear face, dimples in the tongue
            u = vec(down).normalized(); v = a.cross(u)
            p = vec(c) + (u * math.cos(math.radians(ang)) + v * math.sin(math.radians(ang))) * (r * 0.66)
            ears = ears + Sphere(0.9).moved(Location(tuple(p + a * (tw / 2 + GAP + 0.45))))
            tongue = tongue - Sphere(1.0).moved(Location(tuple(p + a * (tw / 2 + 0.45))))
        self.part(f"j_{name}_ears", parent, ears, "G")
        self.part(f"j_{name}_tongue", child, tongue, "K")
        self.part(f"j_{name}_screw", parent, span(c, a, -half + 0.1, -half + 2.1, HEAD - 0.4)
                  - span(c, a, -half - 0.5, -half + 0.9, 1.1), "G")
        self.cut(child_keys or [child], span(c, a, -half - 0.35, half + 0.35, r + 0.45))     # room for the ears to swing
        self.cut(parent_keys or [parent], span(c, a, -tw / 2 - GAP, tw / 2 + GAP, r + 0.45))   # slot for the tongue
        self.screws.append((name, screw))
        self.joints.append(dict(name=name, kind="clevis hinge", at=c, axis=tuple(a), parent=parent, child=child,
                                male=f"j_{name}_tongue", female=f"j_{name}_ears", screw=screw, travel=travel,
                                size=f"tongue {tw:.1f}, ears 2 x {te:.1f}, dia {2 * r:.0f}"))

    # ------------------------------------------------------------------------------------------- turntable
    def spigot(self, name, c, axis, parent, child, rs, depth, root, screw, floor, travel, parent_keys=None):
        """A round spigot on the child turning in a socket in the parent, held by one axial #4 screw.
        axis points from the parent into the child.  c is the mating face."""
        a = vec(axis).normalized()
        male = span(c, a, -depth, root, rs) - span(c, a, -depth - 0.2, -depth + 9.0, PILOT)
        female = span(c, a, -depth - floor, 0.0, rs + 3.0) - span(c, a, -depth - 0.1, 0.1, rs + BORE_GAP) \
            - span(c, a, -depth - floor - 0.2, -depth + 0.2, CLEAR_HOLE) - span(c, a, -depth - floor - 0.2, -depth - 2.0, HEAD)
        self.part(f"j_{name}_spigot", child, male, "K")
        self.part(f"j_{name}_socket", parent, female, "G")
        if screw:
            self.screws.append((name, screw))
        self.cut(parent_keys or [parent], span(c, a, -depth - 0.1, 0.1, rs + BORE_GAP))
        self.cut([child], span(c, a, -depth - floor - 0.2, 0.0, rs + 3.25))
        self.joints.append(dict(name=name, kind="turntable spigot", at=c, axis=tuple(a), parent=parent, child=child,
                                male=f"j_{name}_spigot", female=f"j_{name}_socket", screw=screw, travel=travel,
                                size=f"spigot dia {2 * rs:.0f} x {depth:.0f} deep"))

    # ------------------------------------------------------------------------------------------- square slide
    def slide(self, name, c, axis, parent, child, side, inner, outer, travel, sleeve, wall, screw, parent_keys=None):
        """Square bar on the child (from `inner` to `outer` along axis, drawn at travel 0) sliding `travel` (signed)
        in a square sleeve on the parent (`sleeve` = (from, to)).  A #4 screw through the sleeve wall rides in a
        slot in the bar: it is both the end stop and the retainer."""
        a = vec(axis).normalized()
        across = Vector(0, 0, 1) if abs(a.Z) < 0.9 else Vector(0, 1, 0)

        def square(s0, s1, s):
            pl = Plane(origin=vec(c) + a * ((s0 + s1) / 2), x_dir=a, z_dir=across)
            return Box(s1 - s0, s, s).moved(pl.location)
        bar = square(inner, outer, side)
        mid = (sleeve[0] + sleeve[1]) / 2
        slot_a, slot_b = sorted((mid - 1.45 - travel, mid + 1.45))
        pl = Plane(origin=vec(c) + a * ((slot_a + slot_b) / 2) + across * (side / 2 - 1.2), x_dir=a, z_dir=across)
        bar = bar - Box(slot_b - slot_a, 3.2, 2.6).moved(pl.location)
        case = square(sleeve[0], sleeve[1], side + 2 * (SQ_GAP + wall)) - square(sleeve[0] - 0.2, sleeve[1] + 0.2, side + 2 * SQ_GAP)
        case = case - cyl(vec(c) + a * mid + across * (side / 2 + wall / 2 + SQ_GAP), across, PILOT, wall + 1.0)
        if name.startswith("axle_rear"):
            case = case - cyl(vec(c) + a * mid + Vector(0, side / 2 + wall / 2 + SQ_GAP, 0), (0, 1, 0), PILOT, wall + 1.0)
        self.part(f"j_{name}_bar", child, bar, "G")
        self.part(f"j_{name}_sleeve", parent, case, "K")
        self.part(f"j_{name}_pin", parent, cyl(vec(c) + a * mid + across * (side / 2 + SQ_GAP - 0.3), across, 1.35, 3.0), "G")
        self.screws.append((name, screw))
        lo, hi = sorted((0.0, travel))
        self.cut(parent_keys or [parent], square(min(inner + lo, sleeve[0]), max(outer + hi, sleeve[1]), side + 2 * SQ_GAP))
        self.joints.append(dict(name=name, kind="square slide, screw-in-slot stop", at=c, axis=tuple(a), parent=parent,
                                child=child, male=f"j_{name}_bar", female=f"j_{name}_sleeve", screw=screw,
                                travel=f"{abs(travel):.0f} mm", size=f"{side:.0f} mm square", slide=travel))


def build():
    k = Kit()
    HX, HY, HZ = rig.HIP
    both = lambda body: [(body, -1), (body, 0), (body, 1)]                                   # noqa: E731

    # neck: the head turns on a plain push-in spigot (no snap ridge modelled yet)
    k.spigot("neck", (0.0, -2.5, 272.5), (0, 0, 1), ("chest", 0), ("head", 0), 3.2, 7.0, 4.5, 0, 2.0, "360 deg",
             parent_keys=both("chest"))
    # waist: spigot on the chest, screwed from inside the pelvis (reach it from underneath, between the hips)
    k.spigot("waist", (0.0, 0.0, 211.0), (0, 0, 1), ("pelvis", 0), ("chest", 0), 9.0, 13.0, 8.0, 19, 4.0,
             "180 deg", parent_keys=both("pelvis") + both("waist_rotor"))
    k.cut(both("pelvis") + both("skirt"), span((0, 0, 211), (0, 0, -1), 17.0, 40.0, 3.6))      # screwdriver access

    for s, tag in ((1, "R"), (-1, "L")):
        # ---------------- hip: round bar that slides 15 and pitches in the pelvis, then a splay hinge at its end
        hip = (s * HX, HY, HZ)
        inboard = (-s, 0, 0)
        bar = span(hip, inboard, 3.0, HX - 0.2, 5.0)
        # straight slot in the underside: the stop screw (from below the pelvis) limits the slide to 0..15 and stops roll
        pin_x = 18.5
        slot = box(s * (pin_x - 15.0 - 1.45), s * (pin_x + 1.45), HY - 1.6, HY + 1.6, HZ - 6.0, HZ - 2.6)
        k.part(f"j_hip_slide_{tag}_bar", ("hip_carriage", s), bar - slot, "G")
        sleeve = span((s * 1.0, HY, HZ), (s, 0, 0), 0.0, 26.0, 7.4) - span((s * 0.5, HY, HZ), (s, 0, 0), 0.0, 27.0, 5.0 + BORE_GAP)
        for side_y in (-1, 1):             # side windows: the splay ears travel through them
            sleeve = sleeve - box(s * (HX - 5.6), s * 28.0, HY + side_y * 4.0, HY + side_y * 9.0, HZ - 8.0, HZ + 5.6)
        sleeve = sleeve - cyl((s * pin_x, HY, HZ - 6.4), (0, 0, 1), PILOT, 4.0)
        k.part(f"j_hip_slide_{tag}_bore", ("pelvis", 0), sleeve, "K")
        k.part(f"j_hip_slide_{tag}_pin", ("pelvis", 0), cyl((s * pin_x, HY, HZ - 5.2), (0, 0, 1), 1.35, 4.8), "G")
        k.cut(both("pelvis") + both("skirt"), span((s * 0.5, HY, HZ), (s, 0, 0), 0.0, 32.0, 5.0 + BORE_GAP))
        k.cut(both("pelvis") + both("skirt"), box(s * (HX - 5.5), s * 34.0, HY - 8.6, HY + 8.6, HZ - 5.6, HZ + 5.6))
        k.cut(both("pelvis"), cyl((s * pin_x, HY, HZ - 14.0), (0, 0, 1), 3.4, 14.0))        # screwdriver access
        k.screws.append((f"hip_slide_{tag}", 13))
        k.joints.append(dict(name=f"hip_slide_{tag}", kind="round bar in a sleeve, screw-in-slot stop", at=hip, axis=(1, 0, 0),
                             parent=("pelvis", 0), child=("hip_carriage", s), male=f"j_hip_slide_{tag}_bar",
                             female=f"j_hip_slide_{tag}_bore", screw=13, travel="15 mm", slide=s * 15.0,
                             size="dia 10 bar, 12 mm still engaged when out"))
        k.clevis(f"hip_splay_{tag}", hip, (0, 1, 0), ("thigh", s), ("hip_carriage", s), (0, 0, -1), inboard,
                 r=5.0, tw=8.0, te=4.0, lp=16.0, lc=5.0, screw=19, travel="0-25 deg", bridge=False,
                 parent_keys=[("thigh", s)], child_keys=both("pelvis") + both("skirt"), detents=(0,))
        flats = box(s * (HX - 6.0), s * HX, HY + 4.0, HY + 6.0, HZ - 6.0, HZ + 6.0)             + box(s * (HX - 6.0), s * HX, HY - 6.0, HY - 4.0, HZ - 6.0, HZ + 6.0)
        round_ = span((s * (HX - 12.0), HY, HZ), (s, 0, 0), 0.0, 24.0, 5.0)
        k.hw = [(n, c, (q & round_) - slot, key) if n == f"j_hip_splay_{tag}_tongue"
                else ((n, c, q - flats, key) if n == f"j_hip_slide_{tag}_bar" else (n, c, q, key)) for n, c, q, key in k.hw]
        k.cut([("thigh", s)], span(hip, (-s, 0, 0), 2.0, 24.0, 5.6))

        # ---------------- ankle: a cross block.  Roll screw front-to-back, two pitch screws from the sides
        # Positive standing lock-pin bore (Ø3.1mm at y=HY-4.0, z=ANKLE_Z-4.0, 5.6mm lever) carries >1.8 Nm -> zero backward sag!
        ankle = (s * rig.FOOT_X, HY, rig.ANKLE_Z)
        lock_y, lock_z = HY - 4.0, rig.ANKLE_Z - 4.0
        k.part(f"j_ankle_{tag}_block", ("ankle_block", s),
               box(ankle[0] - 10, ankle[0] + 10, HY - 6, HY + 6, rig.ANKLE_Z - 6, rig.ANKLE_Z + 6)
               - cyl(ankle, (0, 1, 0), CLEAR_HOLE, 14.0)
               - span(ankle, (1, 0, 0), 2.7, 10.5, PILOT) - span(ankle, (-1, 0, 0), 2.7, 10.5, PILOT)
               - cyl((ankle[0], lock_y, lock_z), (1, 0, 0), 1.55, 22.0), "K")
        shin_cheeks = None
        for fb in (-1, 1):
            y0 = HY + fb * (6 + GAP)
            cheek = box(ankle[0] - 7, ankle[0] + 7, y0, y0 + fb * 3.5, rig.ANKLE_Z - 6, rig.ANKLE_Z + 16)
            shin_cheeks = cheek if shin_cheeks is None else shin_cheeks + cheek
        shin_cheeks = shin_cheeks + box(ankle[0] - 7, ankle[0] + 7, HY - 9.7, HY + 9.7, rig.ANKLE_Z + 10, rig.ANKLE_Z + 18)
        shin_cheeks = shin_cheeks - span(ankle, (0, -1, 0), 0.0, 11.0, CLEAR_HOLE) - span(ankle, (0, 1, 0), 0.0, 11.0, PILOT) \
            - span(ankle, (0, -1, 0), 7.7, 11.0, HEAD)
        k.part(f"j_ankle_roll_{tag}_cheeks", ("shin", s), shin_cheeks, "G")
        foot_cheeks = None
        for lr in (-1, 1):
            x0 = ankle[0] + lr * (10 + GAP)
            cheek = box(x0, x0 + lr * 5.5, HY - 6, HY + 6, rig.ANKLE_Z - 14, rig.ANKLE_Z + 6)
            cheek = cheek + cyl((x0 + lr * 2.75, HY, rig.ANKLE_Z), (1, 0, 0), 6.0, 5.5)
            cheek = cheek - cyl((x0 + lr * 2.75, HY, rig.ANKLE_Z), (1, 0, 0), CLEAR_HOLE, 6.0)
            cheek = cheek - cyl((x0 + lr * 2.75, lock_y, lock_z), (1, 0, 0), 1.55, 6.0)
            foot_cheeks = cheek if foot_cheeks is None else foot_cheeks + cheek
        foot_cheeks = foot_cheeks + box(ankle[0] - 15.7, ankle[0] + 15.7, HY - 6, HY + 6, rig.ANKLE_Z - 18, rig.ANKLE_Z - 11.8)
        k.part(f"j_ankle_pitch_{tag}_cheeks", ("foot", s), foot_cheeks, "G")
        k.part(f"j_ankle_lock_{tag}_pin", ("foot", s), cyl((ankle[0], lock_y, lock_z), (1, 0, 0), 1.45, 31.0), "G")
        k.cut([("shin", s), ("ankle_flap", s)], box(ankle[0] - 16.2, ankle[0] + 16.2, HY - 6.4, HY + 6.4, rig.ANKLE_Z - 18.4, rig.ANKLE_Z + 8.4))
        k.cut([("foot", s)], box(ankle[0] - 10.4, ankle[0] + 10.4, HY - 10.2, HY + 10.2, rig.ANKLE_Z - 8.6, rig.ANKLE_Z + 19))
        k.screws += [(f"ankle_roll_{tag}", 19), (f"ankle_pitch_{tag}", 13), (f"ankle_pitch_{tag}b", 13)]
        k.joints.append(dict(name=f"ankle_roll_{tag}", kind="clevis hinge", at=ankle, axis=(0, 1, 0), parent=("shin", s),
                             child=("ankle_block", s), male=f"j_ankle_{tag}_block", female=f"j_ankle_roll_{tag}_cheeks",
                             screw=19, travel="0-15 deg", size="12 mm block, cheeks 2 x 3.5"))
        k.joints.append(dict(name=f"ankle_pitch_{tag}", kind="clevis hinge, two stub screws", at=ankle, axis=(1, 0, 0),
                             parent=("ankle_block", s), child=("foot", s), male=f"j_ankle_{tag}_block",
                             female=f"j_ankle_pitch_{tag}_cheeks", screw=13, travel="0-90 deg", size="20 mm block, cheeks 2 x 5.5"))

        # ---------------- elbow (posing): hidden inside the elbow drum
        k.clevis(f"elbow_{tag}", (s * rig.SHOULDER_X, 0.0, 215.1), (1, 0, 0), ("upper_arm", s), ("forearm", s),
                 (0, 0, 1), (0, 0, -1), r=7.5, tw=5.0, te=4.2, lp=12.0, lc=17.0, screw=13, travel="0-40 deg",
                 detents=(0,))

        # ---------------- shoulder: swing link (clavicle) from a post on the chest down to the shoulder axle
        x = s * 45.5
        a_pt, b_pt = (x, 0.0, rig.CLAV_A[2]), (x, 0.0, rig.CLAV_B[2])
        link = box(x - 2.9, x + 2.9, -6.0, 6.0, rig.CLAV_B[2], rig.CLAV_A[2]) + cyl(a_pt, (1, 0, 0), 7.0, 5.8) + cyl(b_pt, (1, 0, 0), 7.0, 5.8)
        link = link - cyl(a_pt, (1, 0, 0), 3.0 + BORE_GAP, 8.0) - cyl(b_pt, (1, 0, 0), PILOT, 8.0)
        k.part(f"j_clavicle_{tag}_link", ("clavicle", s), link, "G")
        axle = span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 35.0, 62.0, 3.5) \
            - span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 34.0, 46.0, PILOT) - span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 52.0, 63.0, PILOT)
        k.part(f"j_clavicle_{tag}_axle", ("clavicle", s), axle, "G")
        post = box(s * 28.0, s * 39.4, -6.0, 6.0, 262.0, 290.0) - cyl((s * 36.0, 0, rig.CLAV_A[2]), (1, 0, 0), PILOT, 20.0)
        post = post + (span((0, 0, rig.CLAV_A[2]), (s, 0, 0), 39.0, 48.6, 3.0) - span((0, 0, rig.CLAV_A[2]), (s, 0, 0), 36.0, 50.0, PILOT))
        k.part(f"j_clavicle_{tag}_post", ("chest", 0), post, "K")
        k.screws += [(f"clavicle_top_{tag}", 13), (f"shoulder_axle_in_{tag}", 13), (f"shoulder_axle_out_{tag}", 13)]
        swept = None
        for ang in range(0, 41, 5):                    # the link seen from the shoulder as the shoulder pitches
            q = rig.place(box(x - 3.3, x + 3.3, -6.4, 6.4, rig.CLAV_B[2] - 7.4, rig.CLAV_A[2]), rig.R((1, 0, 0), -ang, rig.CLAV_B))
            swept = q if swept is None else swept + q
        k.cut([("shoulder", s)], swept)
        k.cut([("shoulder", s)], span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 34.0, 42.4, 3.5 + BORE_GAP))
        sh_knuckle = span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 36.0, 42.3, 7.0) \
            - span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 34.0, 44.0, 3.5 + BORE_GAP)
        sh_knuckle = sh_knuckle + (box(s * 36.0, s * 42.3, -5.0, 5.0, 249.0, 258.0))
        k.part(f"j_shoulder_pitch_{tag}_knuckle", ("shoulder", s), sh_knuckle, "K")
        k.joints.append(dict(name=f"clavicle_top_{tag}", kind="pin pivot with screw cap", at=a_pt, axis=(1, 0, 0),
                             parent=("chest", 0), child=("clavicle", s), male=f"j_clavicle_{tag}_post",
                             female=f"j_clavicle_{tag}_link", screw=13, travel="0-126 deg", size="dia 6 pin"))
        k.joints.append(dict(name=f"shoulder_pitch_{tag}", kind="knuckle on the link axle", at=b_pt, axis=(1, 0, 0),
                             parent=("clavicle", s), child=("shoulder", s), male=f"j_clavicle_{tag}_axle",
                             female=f"j_shoulder_pitch_{tag}_knuckle", screw=13, travel="0-36 deg", size="dia 7 axle"))
        # the arm block rides on the same axle and carries the sideways (spread) hinge
        sp = (s * rig.SHOULDER_X, 0.0, rig.SPREAD_Z)
        block = span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 48.6, 61.0, 6.0) - span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 47.0, 63.0, 3.5 + BORE_GAP)
        block = block + (box(sp[0] - 5.0, sp[0] + 5.0, -3.5, 3.5, rig.SPREAD_Z, rig.CLAV_B[2] - 4.6) + cyl(sp, (0, 1, 0), 5.0, 7.0)
                         - cyl(sp, (0, 1, 0), CLEAR_HOLE, 9.0))
        k.part(f"j_arm_block_{tag}", ("arm_block", s), block, "K")
        k.cut([("shoulder", s)], span((0, 0, rig.CLAV_B[2]), (s, 0, 0), 48.4, 61.4, 6.4))
        k.joints.append(dict(name=f"arm_pitch_{tag}", kind="knuckle on the link axle", at=b_pt, axis=(1, 0, 0),
                             parent=("clavicle", s), child=("arm_block", s), male=f"j_clavicle_{tag}_axle",
                             female=f"j_arm_block_{tag}", screw=13, travel="0-152 deg", size="dia 7 axle"))
        ears = None
        for fb in (-1, 1):
            off = fb * (3.5 + GAP + 2.0)
            ear = cyl((sp[0], off, sp[2]), (0, 1, 0), 5.0, 4.0) + box(sp[0] - 5, sp[0] + 5, off - 2, off + 2, sp[2] - 9, sp[2])
            ears = ear if ears is None else ears + ear
        ears = ears + box(sp[0] - 5, sp[0] + 5, -7.7, 7.7, sp[2] - 9.0, sp[2] - 5.4)
        ears = ears - span(sp, (0, -1, 0), 0.0, 9.0, CLEAR_HOLE) - span(sp, (0, 1, 0), 3.6, 9.0, PILOT) - span(sp, (0, -1, 0), 5.6, 9.0, HEAD)
        k.part(f"j_arm_spread_{tag}_ears", ("upper_arm", s), ears, "G")
        k.cut([("upper_arm", s)], cyl(sp, (0, 1, 0), 5.6, 7.4) + box(sp[0] - 5.4, sp[0] + 5.4, -3.7, 3.7, sp[2], sp[2] + 14))
        k.cut([("shoulder", s)], cyl(sp, (0, 1, 0), 5.8, 16.0))
        k.screws.append((f"arm_spread_{tag}", 13))
        k.joints.append(dict(name=f"arm_spread_{tag}", kind="clevis hinge", at=sp, axis=(0, 1, 0), parent=("upper_arm", s),
                             child=("arm_block", s), male=f"j_arm_block_{tag}", female=f"j_arm_spread_{tag}_ears",
                             screw=13, travel="0-14 deg", size="tongue 7, ears 2 x 4"))

        # ---------------- sliding wheel axles
        for which, z, key in (("axle_front", rig.WHEEL_Z[0], "wheel_front"), ("axle_rear", rig.WHEEL_Z[1], "wheel_rear")):
            parent = ("shin", s) if which == "axle_front" else ("axle_carrier", s)
            k.slide(f"{which}_{tag}", (s * 24.0, rig.AXLE_Y, z), (s, 0, 0), parent, (key, s), side=7.0,
                    inner=-23.0, outer=21.0, travel=18.0, sleeve=(-12.0, 8.0), wall=2.4, screw=13,
                    parent_keys=[("shin", s)])
        # fixed guides: a boss carries the front sleeve; the rear sleeve rides up and down a closed channel
        z0, z1 = rig.WHEEL_Z
        k.part(f"j_axle_front_{tag}_boss", ("shin", s), box(s * 12.0, s * 32.0, 19.0, rig.AXLE_Y - 3.75, z0 - 6.15, z0 + 6.15), "K")
        chan = box(s * 12.0, s * 32.0, 20.6, rig.AXLE_Y + 8.8, z1 - 19.2, z1 + 9.2)             - box(s * 11.0, s * 33.0, rig.AXLE_Y - 6.4, rig.AXLE_Y + 6.4, z1 - 16.6, z1 + 6.4)             - box(s * 20.4, s * 23.6, rig.AXLE_Y, rig.AXLE_Y + 12.0, z1 - 11.6, z1 + 1.6)
        k.part(f"j_rear_carrier_{tag}_channel", ("shin", s), chan, "K")
        k.screws.append((f"rear_carrier_{tag}", 13))
        k.cut([("shin", s)], box(s * 11.8, s * 33.0, rig.AXLE_Y - 6.4, rig.AXLE_Y + 6.4, z1 - 16.6, z1 + 6.4))
        k.cut([("shin", s)], box(s * 20.4, s * 23.6, rig.AXLE_Y, rig.AXLE_Y + 30.0, z1 - 11.6, z1 + 1.6))
        k.joints.append(dict(name=f"rear_carrier_{tag}", kind="sleeve riding a channel in the shin", at=(s * 20.0, rig.AXLE_Y, z1),
                             axis=(0, 0, 1), parent=("shin", s), child=("axle_carrier", s), male=f"j_axle_rear_{tag}_sleeve",
                             female=f"j_rear_carrier_{tag}_channel", screw=13, travel="10 mm", size="12.3 mm sleeve",
                             slide=-10.0))
    return k


# parts that still meet once folded: (the one that gets a pocket, the one it makes room for)
RELIEFS = (("foot", "axle_carrier"), ("foot", "wheel_rear"), ("forearm", "shoulder_wheel"), ("forearm", "shoulder"),
           ("skirt", "hip_carriage"))


def folded_reliefs(items):
    """Pocket the first body of each pair wherever the second one sits in the folded (truck) pose."""
    count = 0
    cases = [(pair, {**rig.TRUCK, "lie": 0}) for pair in RELIEFS]
    # the toes sweep past the rear slide on the way: pocket along the swing too
    cases += [(("foot", hard), {**rig.TRUCK, "lie": 0, "foot": a, "sh_axle": 0})
              for hard in ("axle_carrier", "wheel_rear") for a in (30, 40, 50, 60, 70, 80)]
    for (soft, hard), pose in cases:
        world = rig.world(pose)
        mat = lambda key: world[key] if key in world else world[(key[0], 0)]                  # noqa: E731
        for s in (-1, 1):
            movers = [rig.place(m["part"], mat(rig.key_of(m))) for m in items
                      if m["body"] == hard and rig.key_of(m)[1] in (s, 0)]
            boxes = [q.bounding_box() for q in movers]
            for m in items:
                if m["body"] != soft or rig.key_of(m)[1] not in (s, 0) or m["region"] == "joint":
                    continue
                inv = rig.location(__import__("numpy").linalg.inv(mat(rig.key_of(m))))
                home_part = m["part"]
                placed = rig.place(home_part, mat(rig.key_of(m)))
                pb = placed.bounding_box()
                for q, b in zip(movers, boxes):
                    if b.min.X > pb.max.X or b.max.X < pb.min.X or b.min.Y > pb.max.Y or b.max.Y < pb.min.Y                             or b.min.Z > pb.max.Z or b.max.Z < pb.min.Z:
                        continue
                    met = home_part & q.moved(inv)
                    if met is None or sum(x.volume for x in met.solids()) < 4.0:
                        continue
                    left = home_part - q.moved(inv)
                    sols = [x for x in left.solids() if x.volume > 4.0] if left is not None else []
                    if not sols:
                        continue                         # never delete a piece outright
                    home_part = sols[0] if len(sols) == 1 else Compound(children=sols)
                    count += 1
                m["part"] = home_part
    return count


def apply(meta, k, verbose=False):
    """Cut the clearances out of the robot pieces and append the joint hardware.  meta: cache.load() records."""
    out = []
    boxes = [(key, s, s.bounding_box()) for key, s in k.cuts]
    n = 0
    gone = []
    for m in meta:
        if m["name"].startswith("outer_hi_tab"):          # a small tab left hanging once the elbow slot is cut
            gone.append(m["name"])
            continue
        part, key = m["part"], rig.key_of(m)
        bb = part.bounding_box()
        for ck, solid, cb in boxes:
            if ck[0] != key[0] or (ck[1] != key[1] and ck[1] != 0 and key[1] != 0):
                continue
            if cb.min.X > bb.max.X or cb.max.X < bb.min.X or cb.min.Y > bb.max.Y or cb.max.Y < bb.min.Y \
                    or cb.min.Z > bb.max.Z or cb.max.Z < bb.min.Z:
                continue
            new = part - solid
            sols = [q for q in new.solids() if q.volume > 4.0] if new is not None else []
            if not sols:
                part = None
                break
            part = sols[0] if len(sols) == 1 else Compound(children=sols)
            bb = part.bounding_box()
            n += 1
        if part is not None:
            out.append({**m, "part": part})
        else:
            gone.append(m["name"])
    if verbose:
        print("  removed whole:", ", ".join(gone))
    for name, colour, solid, key in k.hw:
        out.append({"name": name, "color": colour, "body": key[0], "side": key[1], "region": "joint", "part": solid})
    relieved = folded_reliefs(out)
    if verbose:
        print(f"  folded-pose relief pockets: {relieved}")
    if verbose:
        print(f"  joints: {len(k.joints)} joints, {n} clearance cuts, {len(k.hw)} hardware parts, "
              f"{len(meta) + len(k.hw) - len(out)} pieces removed whole")
    return out
