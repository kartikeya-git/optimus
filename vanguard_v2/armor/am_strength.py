"""
Weights, balance, printer fit and hand strength calculations.  python am_strength.py <jointed_robot_cache>
Not a finite-element analysis; nothing is test printed.  PETG working limits allowing for layer direction:
bending 20 MPa, shear 14 MPa, bearing 30 MPa.  Loads x 3 for handling.  Mass: 40 % of solid volume at 1.25 g/cm3.
"""
import sys

import numpy as np

import am_base as ab
import am_leg
import am_leg2
import am_model as M
import am_panels
from am_base import LIFT, rig

import snapcheck as sc  # noqa: E402

G, HANDLING, FRICTION = 9.81, 3.0, 0.22
BEND, SHEAR, BEARING = 20.0, 14.0, 30.0


def mass_com(parts):
    m, c = 0.0, np.zeros(3)
    for p in parts:
        for s in p.solids():
            q = s.center()
            d = s.volume * 0.4 * 1.25e-3
            m += d
            c += d * np.array((q.X, q.Y, q.Z))
    return m, c / m


def line(what, stress, limit):
    sf = limit / max(stress, 1e-6)
    print(f"  {what:60s} {stress:6.1f} of {limit:5.0f} MPa   safety {min(sf, 99):4.1f}   "
          f"{'ok' if sf >= 2 else ('MARGINAL' if sf >= 1 else 'TOO WEAK')}")


def main(jc):
    mods, robot, _ = M.build(jc)
    groups = M.groups_of(mods)
    arm = M.armoured_items(groups)
    of = lambda *mods_: [p for k, v in arm.items() if k.split(".")[0] in mods_ for _, _, p in v]  # noqa: E731
    rob = [p for _, _, _, p in robot]
    print("WEIGHT (estimate)")
    rows = (("robot", rob),
            ("leg armour, each", of("leg_R")), ("shoulder/wing, each", of("wing_R")), ("arm armour, each", of("arm_R")),
            ("torso armour", of("torso")), ("backpack + cannons", of("pack")))
    for name, parts in rows:
        print(f"  {name:26s} {mass_com(parts)[0]:6.0f} g")
    every = rob + [p for v in arm.values() for _, _, p in v]
    m_all, com = mass_com(every)
    print(f"  {'whole combined form':26s} {m_all:6.0f} g, of which armour {m_all - mass_com(rob)[0]:.0f} g")

    print("BALANCE, combined form (what touches the floor: the pads under the two exo feet)")
    pts = np.array([(v.X, v.Y) for k, items in arm.items() if k.endswith(".foot") for n, c, p in items
                    for v in p.vertices() if v.Z < 0.7])
    front, back, side = com[1] - pts[:, 1].min(), pts[:, 1].max() - com[1], np.abs(pts[:, 0]).max() - abs(com[0])
    for title, v in (("front", front), ("back", back), ("sideways", side)):
        print(f"  {title:9s} margin {v:5.0f} mm -> tips at {np.degrees(np.arctan2(v, com[2])):4.0f} degrees")
    print(f"  centre of mass y {com[1]:.0f}, z {com[2]:.0f}")

    trailer = M.trailer_items(groups)
    tm, tc = mass_com([p for v in trailer.values() for _, _, p in v])
    wheel_y = [716.0 - z for z in am_leg2.WHEEL_Z]
    leg_share = (np.mean(wheel_y) - tc[1]) / (np.mean(wheel_y) - 321.5)
    print(f"TRAILER {tm:.0f} g, centre of mass y {tc[1]:.0f}: between the kingpin (y 322) and the axles (y {min(wheel_y):.0f}..{max(wheel_y):.0f}); "
          f"{100 * leg_share:.0f} % of the weight on the truck")

    print("LOAD PATH: backpack, cannons, wings -> two thigh struts -> boots -> floor")
    upper = of("pack", "wing_R", "wing_L", "strap_R", "strap_L", "strapscrews_R", "strapscrews_L", "panel", "backpins")
    um, uc = mass_com(upper)
    top = am_leg.to_comb(am_leg.STRUT_HIGH)
    low = am_leg.to_comb(am_leg.STRUT_LOW)
    load = HANDLING * um * G / 1000.0
    print(f"  carried by the struts: {um:.0f} g; its centre sits at y {uc[1]:.0f}, strut tops at y {top[1]:.0f} -> it "
          f"{'leans forward onto the robot back (the pegs are not pulled)' if uc[1] < top[1] else 'leans BACKWARD, pulling on the back pegs'}")
    line("strut bar in compression (6 x 4.8 at the slots)", load / 2 / (6 * 4.8), BEND)
    line("strut cross pin, 3.9 mm, double shear", load / 2 / (2 * np.pi * 1.95 ** 2), SHEAR)
    line("strut foot pin, 3.2 mm, double shear", load / 2 / (2 * np.pi * 1.6 ** 2), SHEAR)
    wm, wc = mass_com(of("wing_R"))
    moment = HANDLING * wm * G / 1000.0 * (wc[0] - 35.0)
    line("wing strap in bending (3.7 x 10.4)", moment / (3.7 * 10.4 ** 2 / 6.0), BEND)
    line("wing strap, two 4 mm pegs into the backpack (couple 10 mm)", moment / 10.0 / (np.pi * 4.0), SHEAR)
    line("two #4 screws, strap into shoulder: plastic bearing", (HANDLING * wm * G / 1000.0 / 2) / (2.2 * 3.7), BEARING)

    print("EXO ANKLES (each carries half of everything)")
    w2 = HANDLING * m_all * G / 1000.0 / 2
    line("ankle screw (#4, core 2.1 mm), double shear, steel", w2 / (2 * np.pi * 1.05 ** 2), 200.0)
    line("foot tongue bearing on the screw (10.2 x 2.1)", w2 / (10.2 * 2.1), BEARING)
    pads = pts[pts[:, 0] > 0]
    offset = abs((pads[:, 0].max() + pads[:, 0].min()) / 2 - am_leg2.ANKLE_C[0])
    stop_force = w2 * offset / 6.0
    print(f"  floor push is {offset:.0f} mm outside the ankle axis -> {stop_force:.0f} N on the roll-stop lug (x{HANDLING:.0f})")
    line("roll-stop lug, printed 4.4 mm, shear", stop_force / (np.pi * 2.2 ** 2), SHEAR)

    print("TRAILER RUNNING GEAR AND SEAMS")
    on_axles = tm * (1.0 - leg_share) * G / 1000.0
    per = HANDLING * on_axles / 6.0
    arm_mm2 = 8.0 * 3.4
    line("wheel swing arm: push along it + 6.6 mm offset bending", per / arm_mm2 + per * 6.6 / (8.0 * 3.4 ** 2 / 6.0), BEND)
    line("wheel axle, 5.9 mm printed peg, bending", per * 5.5 / (np.pi * 5.9 ** 3 / 32.0), BEND)
    stop = per * 3 * 6.6 / 7.0                          # three wheels' offset torque, taken 7 mm from the hinge
    line("wheel stop post, 3 x 20 mm each end, shear", stop / (3.0 * 20.0), SHEAR)
    line("wheel hinge pin, 1.75 mm filament, shear (4 faces)", per * 3 / (4 * np.pi * 0.875 ** 2), SHEAR)
    # the bottom/top pair at the arm-boot joint: the trailer as a beam on kingpin and axles
    trail = M.trailer_items(groups)
    front_parts = [p for k, v in trail.items()
                   if k.split(".")[0].split("_")[0] in ("wing", "arm", "torso", "pack", "coupler", "sidelinks")
                   or k.startswith("panel.nose") for _, _, p in v]
    fm, fc = mass_com(front_parts)
    r_king = tm * leg_share * G / 1000.0
    bending = HANDLING * abs(r_king * (488.0 - 321.5) - fm * G / 1000.0 * (488.0 - fc[1]))
    lever = np.mean(am_panels.TABS[1]) - np.mean(am_panels.TABS[0])
    couple = bending / lever
    shear = HANDLING * abs(r_king - fm * G / 1000.0)
    print(f"  front section to rear, only through the two flat dovetails on each side: bending {bending / 1000:.2f} Nm, "
          f"up-down {shear:.1f} N (both x{HANDLING:.0f})")
    neck = min(z1 - z0 for z0, z1 in am_panels.TABS) - 5.0
    line(f"dovetail neck in tension ({neck:.0f} x {am_panels.T_PLATE} mm), one per side", couple / 2 / (neck * am_panels.T_PLATE), BEND)
    line(f"dovetail flank bearing the up-down load (8 x {am_panels.T_PLATE}), four tabs", shear / 4 / (8.0 * am_panels.T_PLATE), BEARING)

    print("BACK STACK: the nine panels on two long pins in the backpack")
    sm, sc_ = mass_com(of("panel", "backpins"))
    w = HANDLING * sm * G / 1000.0
    reach = sc_[1] - am_panels.BACK_Y
    lo = min(p.bounding_box().min.Z for p in of("panel"))
    print(f"  {sm:.0f} g, its centre {reach:.0f} mm behind the backpack's back face; hangs from z {am_panels.BACK_Z[0]:.0f} down to z {lo:.0f}")
    z_mod = np.pi * (2 * am_panels.SHANK) ** 3 / 32.0
    line(f"each long pin ({2 * am_panels.SHANK:.0f} mm), bending at the backpack face", w / 2 * reach / z_mod, BEND)
    line("each long pin, shear", w / 2 / (np.pi * am_panels.SHANK ** 2), SHEAR)
    pull = w * reach / (am_panels.BACK_Z[0] - 229.0)
    print(f"  pull on the upper pin from the stack trying to tip off: {pull:.1f} N (x{HANDLING:.0f}) - held by the pin's snap "
          f"ridge, whose grip is NOT calculated")

    print("WHAT THE ROBOT'S OWN JOINTS STILL CARRY")
    legs = ("thigh", "shin", "wheel_front", "wheel_rear", "axle_carrier", "hip_carriage", "ankle_block", "foot", "ankle_flap")
    above = [p for _, b, _, p in robot if b not in legs] + of("torso", "arm_R", "arm_L")
    am, ac = mass_com(above)
    hip_y = float(rig.HIP[1])
    t = am * G / 1000.0 * (ac[1] - hip_y) / 1000.0
    print(f"  hips: upper body + torso and arm armour {am:.0f} g, {t:+.2f} Nm about the hip pitch; assumed friction of the two "
          f"screws {2 * FRICTION:.2f} Nm -> {'holds' if abs(t) < 2 * FRICTION else 'SAGS'}")
    print("  ankles and shins: enclosed by the boots; the robot stands on the boot's footplate")
    a_m, a_c = mass_com(of("arm_R"))
    side_t = a_m * G / 1000.0 * abs(a_c[0] - rig.SHOULDER_X) / 1000.0
    fwd_t = a_m * G / 1000.0 * abs(a_c[1]) / 1000.0
    print(f"  each shoulder: arm armour {a_m:.0f} g adds {side_t:.2f} Nm sideways and {fwd_t:.2f} Nm fore-aft "
          f"(one screw assumed {FRICTION} Nm) -> {'within it' if max(side_t, fwd_t) < FRICTION else 'MAY DROOP'}")
    tm_, _ = mass_com(of("torso"))
    print(f"  chest: torso armour {tm_:.0f} g hangs on two 4 mm pegs: {HANDLING * tm_ * G / 1000 / (2 * np.pi * 4):.1f} MPa shear")

    print("PRINTER (each moving group lying flat, turned on the 250 mm plate)")
    sizes = {k: sc.bed_size(v["items"]) for k, v in groups.items() if "_L" not in k and v["mod"] not in ("dowel",)}
    big = [k for k, v in sizes.items() if v[0] > 250.0]
    print(f"  {len(sizes)} groups, too big: {big or 'none'}; largest "
          + ", ".join(f"{k} {v[0]:.0f}" for k, v in sorted(sizes.items(), key=lambda kv: -kv[1][0])[:3]))


if __name__ == "__main__":
    main(sys.argv[1])
