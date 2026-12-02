"""
Hand strength calculation of the joints that carry weight, with the masses and lever arms taken from the model.
This is not a finite-element analysis and nothing is test printed.   python barnstrength.py <jointed_robot_cache>

Assumed: PETG, printed solid where it matters (pins, forks, tabs).  Working limits already allow for layer direction:
bending 20 MPa, shear 14 MPa, bearing 30 MPa.  Every load is the weight times 3 for handling.
Masses: 40 % of solid volume at 1.25 g/cm3.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import barn  # noqa: E402
import barn_locks  # noqa: E402
import cache  # noqa: E402
import rig  # noqa: E402

G, HANDLING = 9.81, 3.0
BEND, SHEAR, BEARING = 20.0, 14.0, 30.0
FRICTION = 0.22                       # Nm, one snug #4 screw through a printed hinge (an assumption, not measured)
RHO, FILL = 1.25e-3, 0.40


def mass_com(items):
    m, c = 0.0, np.zeros(3)
    for p in items:
        for s in p.solids():
            q = s.center()
            d = s.volume * RHO * FILL
            m += d
            c += d * np.array((q.X, q.Y, q.Z))
    return m, c / m


def line(what, stress, limit, note=""):
    sf = limit / max(stress, 1e-6)
    flag = "ok" if sf >= 2 else ("MARGINAL" if sf >= 1 else "TOO WEAK")
    print(f"  {what:58s} {stress:6.1f} MPa of {limit:4.0f}   safety {min(sf, 99):4.1f}   {flag} {note}")


def main(jc):
    parts = barn.all_parts()
    onrobot = barn.winged_mats()
    mats = barn.all_poses(barn.DONE, barn.LOWER_ANGLE)
    D = barn.to_robot()

    def group(names):
        return mass_com([p.moved(rig.location(onrobot[f"{n}_R"])) for n in names for _, _, p in parts[f"{n}_R"]])

    def torque_about(names, link, point, direction):
        """Torque (N mm) of the weight of `names` about an axis fixed in `link` coordinates."""
        m, c = group(names)
        a = rig.apply(D @ mats[f"{link}_R"], np.array([point, np.add(point, direction)]))
        p0, u = a[0], a[1] - a[0]
        u = u / np.linalg.norm(u)
        return abs(float(np.dot(np.cross(c - p0, (0.0, 0.0, -m * G / 1000.0)), u))), m

    lower = ["carriage", "lower", "floor", "fair", "tipL"]
    wing = ["upA", "roofA", "tipA", "upB", "roofB"] + lower
    print("1  upper wing: held at its angle by lock U (10 mm from the side pin)")
    t, m = torque_about(wing, "yoke", (barn.H[0], *barn.PITCH_AT), (1.0, 0.0, 0.0))
    force = HANDLING * t / 10.0
    print(f"  wing pair {m:.0f} g, {t / 1000:.2f} Nm about the side pin -> {force:.0f} N on the lock (x{HANDLING:.0f} handling)")
    line("printed 3 mm peg in shear", force / (np.pi * 1.5 ** 2), SHEAR)
    line("steel #4 screw in shear (core diameter 2.1 mm)", force / (np.pi * 1.05 ** 2), 200.0)
    line("lock tab on the yoke, bearing (3.3 mm thick x 3 mm)", force / (3.3 * 3.0), BEARING)
    weight = HANDLING * m * G / 1000.0
    line("side pin (6 mm) in shear, lock reaction + weight", (force + weight) / (np.pi * 9.0), SHEAR)
    line("side pin bearing in the wall (3.2 mm deep)", (force + weight) / (3.2 * 6.0), BEARING)

    print("2  lower wing: held by lock L (6.6 mm from the carriage pin)")
    t, m = torque_about(lower[1:], "carriage", (0.0, *barn.CARRY_PIN), (1.0, 0.0, 0.0))
    force = HANDLING * t / 6.6
    print(f"  lower wing {m:.0f} g, {t / 1000:.2f} Nm about the carriage pin -> {force:.0f} N on the lock")
    line("printed 3 mm peg in shear", force / (np.pi * 1.5 ** 2), SHEAR)
    line("steel #4 screw in shear", force / (np.pi * 1.05 ** 2), 200.0)
    line("bearing in the skirt ear (3.9 mm thick x 3 mm)", force / (3.9 * 3.0), BEARING)
    line("carriage pin (5 mm) in shear", force / (np.pi * 6.25), SHEAR)
    line("T tongue of the carriage, stem in tension (1.2 x 18 mm)", (force * 0.5 + HANDLING * m * G / 1000) / (1.2 * 18.0), BEND)

    print("3  wall on its swing links and upright door pin (the whole side)")
    m, c = group(wing + ["yoke"])
    pin = rig.apply(D @ mats["yoke_R"], np.array([[barn.H[0], barn.H[1], 168.0]]))[0]
    lever = float(np.hypot(c[0] - pin[0], c[1] - pin[1]))
    moment = HANDLING * m * G / 1000.0 * lever
    couple = moment / 49.0
    print(f"  side {m:.0f} g, {lever:.0f} mm out from the door pin -> {moment / 1000:.2f} Nm, {couple:.0f} N on each end of the pin")
    line("door pin (5 mm) in shear", couple / (np.pi * 6.25), SHEAR)
    line("corner post forks, bending (9.2 x 6.6 mm, 20 mm long)", couple * 20.0 / (9.2 * 6.6 ** 2 / 6.0), BEND)
    link_force = moment / 36.0
    line("swing link pins (4 mm) in shear", link_force / (np.pi * 4.0), SHEAR)
    line("swing link, bending under half the side's weight (7.2 x 4.8)",
         HANDLING * m * G / 2000.0 * 12.0 / (7.2 * 4.8 ** 2 / 6.0), BEND)
    line("swing link eye, tension round the pin (2 x 3.4 x 4.8 mm)", link_force / (2 * 3.4 * 4.8), BEND)

    print("4  folded rear half on the book hinge (1.75 mm filament pins)")
    m, c = group(["upB", "roofB"])
    hinge = rig.apply(D @ mats["upA_R"], np.array([[barn.XH, barn.YM, 172.0]]))[0]
    lever = float(np.hypot(c[0] - hinge[0], c[1] - hinge[1]))
    couple = HANDLING * m * G / 1000.0 * lever / 85.0
    line(f"hinge pin shear ({m:.0f} g, {lever:.0f} mm out)", couple / (np.pi * 0.875 ** 2), SHEAR)

    print("5  heel bar in the leg armour (cantilever 7 x 9.8 mm, 60 mm to the wheel it catches)")
    line("a 10 N lean-back push", HANDLING / 3.0 * 10.0 * 60.0 / (9.8 * 7.0 ** 2 / 6.0), BEND)

    print("6  parked trailer on its landing leg (coupling arm)")
    items = [p for k, v in parts.items() for _, _, p in v]
    m, c = mass_com(items)
    leg = HANDLING * m * G / 1000.0 * (753.0 - c[1]) / (753.0 - 252.0)
    print(f"  trailer {m / 1000:.2f} kg, {leg:.0f} N on the leg")
    line("coupling axle (4.8 mm) in double shear", leg / (2 * np.pi * 2.4 ** 2), SHEAR)
    line("leg in compression (19.6 x 17 mm)", leg / (19.6 * 17.0), BEND)

    print("7  the robot carrying the backpack (the mount itself is NOT designed yet)")
    meta = cache.load(jc)
    pack = [p.moved(rig.location(onrobot[k])) for k, v in parts.items() for _, _, p in v
            if k.split("_")[0] not in barn.barn_tail.TAIL_LINKS]
    m, c = mass_com(pack)
    back = HANDLING * m * G / 1000.0 * (c[1] - 36.0)
    print(f"  backpack + wings {m / 1000:.2f} kg, centre {c[1] - 36:.0f} mm behind the chest -> {back / 1000:.2f} Nm with handling")
    line("if two #4 screws 40 mm apart held it: pull on the top screw, N", back / 40.0, 150.0, "(screw in plastic, N not MPa)")
    waist = HANDLING * m * G / 1000.0 * c[1]
    line("waist spigot (dia 18, 13 deep), bearing from the backpack", waist / 13.0 / (18.0 * 6.0), BEARING)

    print("8  the robot's own pitch joints (weight only, no handling factor): do they still hold with the backpack on?")
    w = rig.world(rig.ROBOT)
    bare = [(m_["body"], rig.place(m_["part"], rig.matrix_of(w, m_))) for m_ in meta]
    legs = ("thigh", "shin", "wheel_front", "wheel_rear", "axle_carrier", "hip_carriage", "ankle_block", "foot", "ankle_flap")
    hip_y, hip_z, ankle_z = float(rig.HIP[1]), float(rig.HIP[2]), float(rig.ANKLE_Z)
    for title, axis_y, below in (("hips (2 joints)", hip_y, legs), ("ankles (2 joints)", hip_y, ("ankle_block", "foot", "ankle_flap"))):
        mr, cr = mass_com([q for b, q in bare if b not in below])
        without = mr * G / 1000.0 * (cr[1] - axis_y) / 1000.0
        added = m * G / 1000.0 * (c[1] - axis_y) / 1000.0
        print(f"  {title:18s} robot alone {without:+.2f} Nm, with backpack {without + added:+.2f} Nm  (+ leans back); "
              f"assumed friction of the screws holding them {2 * FRICTION:.2f} Nm -> "
              + ("holds on friction" if abs(without + added) <= 2 * FRICTION else "WILL SAG: needs a lock pin or click detent"))


if __name__ == "__main__":
    main(sys.argv[1])
