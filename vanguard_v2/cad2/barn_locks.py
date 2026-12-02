"""
Locks and hard stops of the barn-door trailer.

Lock pegs (printed 3 mm push pegs with a head), each through two parts that must not move against each other:
  pegU   upper wing at its raised angle: wall A -> tab on the yoke
  pegL   lower wing at its dropped angle: carriage -> strap on the skirt
  pegB   rear half folded behind: wall A -> both half roofs -> wall B
  pegK   swing links in (trailer closed, and compacted): corner post fork -> boss on the middle block
  pegC   coupling arm stowed, or down as the landing leg: lugs on the middle block -> arm

Hard stops (shaped into the parts): wall open at 90 degrees (a tab on the yoke meets the corner post), both ends of the
carriage groove, both ends of the wheel beam's posts (barn_tail), the tail ears of the sliding tips.

verify() proves each one: with the peg in (or at the stop), pushing the joint a little further must make solid parts
overlap.  python barn_locks.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402
import rig  # noqa: E402

PEG_R, HOLE_R, HEAD_R = 1.5, 1.65, 3.0
U_Q = (253.0, 170.0)                       # hole on the yoke tab (y, z)
L_C = (471.0, 105.4)                       # hole in the carriage (y, z)
B_AT = (300.0, 130.0)                      # closed-book position of the book peg on wall A (y, z)
K_AT = (69.0, 250.0)                       # link peg (x, y)
C_Q = (246.6, 128.4)                       # coupling peg on the lugs (y, z)


def about_x(angle, pivot, point):
    """Turn a (y, z) point about an X axis through pivot."""
    q = rig.apply(rig.R((1, 0, 0), angle, (0.0, pivot[0], pivot[1])), np.array([[0.0, point[0], point[1]]]))[0]
    return float(q[1]), float(q[2])


def holes(B):
    """Where each hole sits in the coordinates of each part it goes through."""
    drop = -(B.LOWER_ANGLE + B.UP_LIFT)
    return {"u_wall": about_x(-B.UP_LIFT, B.PITCH_AT, U_Q), "u_yoke": U_Q,
            "l_carriage": L_C, "l_skirt": about_x(-drop, B.CARRY_PIN, L_C),
            "b_a": B_AT, "b_b": (2 * B.YM - B_AT[0], B_AT[1]),
            "c_lug": C_Q, "c_arm": about_x(90.0, B.COUPLER_PIN, C_Q)}


def prepare_side(B, P):
    """Add the tabs, drill the holes and shape the yaw stop on the right side."""
    h = holes(B)
    hx, hy = B.H
    # ---- upper wing lock: a tab on the yoke behind the lift pin
    tab = B.ybox(hx + 2.6, B.XI - 0.1, B.PITCH_AT[0], h["u_yoke"][0] + 4.0, B.PITCH_AT[1] - 5.0, B.PITCH_AT[1] + 5.0, 0.8)
    tab = tab - B.pin_z(hx, hy, 100.0, 250.0, 2.65)
    P.links["yoke"].append(("lock_tab", "G", B.solid(tab - B.pin_x(h["u_yoke"][0], h["u_yoke"][1], 80.0, 120.0, HOLE_R))))
    P.links["upA"] = B.sift(P.links["upA"], B.pin_x(h["u_wall"][0], h["u_wall"][1], B.XI - 3.0, B.XO + 6.0, HOLE_R))
    # ---- lower wing lock: an ear on the skirt's pivot strap, a hole in the carriage
    ys = h["l_skirt"]
    ear = B.ybox(97.0, B.XI - 0.1, B.CARRY_PIN[0], ys[0] + 3.4, ys[1] - 3.4, B.CARRY_PIN[1], 0.6) \
        - B.pin_x(B.CARRY_PIN[0], B.CARRY_PIN[1], 90.0, 104.0, 2.65)
    P.links["lower"].append(("lock_ear", "K", B.solid(ear)))
    P.links["lower"] = B.sift(P.links["lower"], B.pin_x(ys[0], ys[1], 90.0, B.XI - 0.02, HOLE_R))
    P.links["carriage"] = [(n, c, p) for n, c, p in P.links["carriage"] if n != "carriage_cap"]
    P.links["carriage"] = B.sift(P.links["carriage"], B.pin_x(L_C[0], L_C[1], B.XI - 4.0, B.XO + 4.0, HOLE_R))
    P.links["carriage"].append(("carriage_cap", "W", B.ybox(B.XO - 0.1, B.XO + 1.4, B.YM + 6.0, B.YM + 16.0, 109.4, 117.0, 0.5)))
    # ---- book lock: through wall A, both folded half roofs and wall B
    flat_x = B.ROOF_X - (B.ZR - B_AT[1])
    for link, at in (("upA", h["b_a"]), ("upB", h["b_b"])):
        P.links[link] = B.sift(P.links[link], B.pin_x(at[0], at[1], 80.0, B.XO + 6.0, HOLE_R))
    for link, at in (("roofA", h["b_a"]), ("roofB", h["b_b"])):
        P.links[link] = B.sift(P.links[link], B.pin_z(flat_x, at[0], B.ZR - 4.0, B.Z_TOP + 4.0, HOLE_R))
    # counterbores so the peg heads and the barb sit flat against bare skin, and a pass-through in the folded roof
    P.links["roofA"] = B.sift(P.links["roofA"], B.pin_z(B.ROOF_X - (B.ZR - h["u_wall"][1]), h["u_wall"][0], B.ZR - 4.0, B.Z_TOP + 4.0, HOLE_R))
    P.links["lower"] = B.sift(P.links["lower"], B.pin_x(ys[0], ys[1], B.XO - 0.05, B.XO + 4.0, HEAD_R + 0.3))
    P.links["upB"] = B.sift(P.links["upB"], B.pin_x(h["b_b"][0], h["b_b"][1], B.XO - 0.05, B.XO + 4.0, 2.5))
    P.links["upA"] = B.sift(P.links["upA"], B.pin_x(h["u_wall"][0], h["u_wall"][1], B.XO - 0.05, B.XO + 4.0, HEAD_R + 0.3))
    P.links["upA"] = B.sift(P.links["upA"], B.pin_x(B_AT[0], B_AT[1], B.XO - 0.05, B.XO + 4.0, HEAD_R + 0.3))
    # ---- link lock: through the lower fork of the corner post
    P.links["block"] = B.sift(P.links["block"], B.pin_z(K_AT[0], K_AT[1], 100.0, 147.0, HOLE_R))
    # ---- yaw stop: a tab on the yoke knuckle that meets the corner post's web when the wall is square to the trailer
    stop = B.ybox(hx - 1.3, hx + 1.3, hy - 11.6, hy - 3.6, 150.0, 154.0) - B.pin_z(hx, hy, 100.0, 250.0, 2.65)
    P.links["yoke"].append(("yaw_stop", "A", B.solid(stop)))
    face = B.ybox(81.0, hx - 8.6, hy + 1.4, hy + 5.2, 149.0, 155.0)
    post = B.ybox(74.0, 81.4, hy - 2.0, hy + 5.2, 149.0, 155.0)
    P.links["block"].append(("yaw_stop_face", "A", B.solid(face + post)))


def prepare_core(B, items):
    """The link-lock bosses and the coupling-lock holes on the middle block."""
    h = holes(B)
    out = []
    for n, c, p in items:
        if n.startswith("cp_lug"):
            p = B.solid(p - B.pin_x(h["c_lug"][0], h["c_lug"][1], -40.0, 40.0, HOLE_R))
        out.append((n, c, p))
    for s, t in ((1, "R"), (-1, "L")):
        boss = B.ybox(s * 61.6, s * 73.4, K_AT[1] - 4.0, K_AT[1] + 4.0, 133.0, 140.0, 0.8) \
            - B.pin_z(s * K_AT[0], K_AT[1], 100.0, 147.0, HOLE_R)
        root = B.ybox(s * 55.0, s * 63.0, K_AT[1] - 4.0, K_AT[1] + 4.0, 133.0, 151.0, 0.8)
        out.append((f"lock_boss_{t}", "G", B.solid(boss + root - B.pin_z(s * K_AT[0], K_AT[1], 100.0, 147.0, HOLE_R))))
    return out


def prepare_coupler(B, items):
    """The coupling arm reaches a little ahead of its pin and has two lock holes: stowed, and down."""
    cy, cz = B.COUPLER_PIN
    h = holes(B)
    nose = B.ybox(-9.8, 9.8, cy - 10.0, cy - 2.6, cz + 0.2, 133.6, 1.2)
    items = list(items) + [("cp_nose", "G", nose)]
    out = []
    for n, c, p in items:
        if n in ("cp_body", "cp_nose", "cp_pipe"):
            for at in (h["c_lug"], h["c_arm"]):
                p = B.solid(p - B.pin_x(at[0], at[1], -40.0, 40.0, HOLE_R), 0.05)
        out.append((n, c, p))
    return out


def _peg_x(B, y, z, x0, x1, s=1):
    shaft = B.pin_x(y, z, min(s * x0, s * x1), max(s * x0, s * x1), PEG_R)
    head = B.pin_x(y, z, min(s * x1, s * (x1 + 1.8)), max(s * x1, s * (x1 + 1.8)), HEAD_R)
    return B.solid(shaft + head, 0.05)


def pegs(B):
    """{peg: (part, host link, the movement after which it can go in)} - right side and middle."""
    h = holes(B)
    out = {}
    out["pegU_R"] = (_peg_x(B, h["u_wall"][0], h["u_wall"][1], B.H[0] + 2.8, B.XO + 2.4), "upA_R", "pitch")
    out["pegL_R"] = (_peg_x(B, L_C[0], L_C[1], 97.2, B.XO + 0.2), "carriage_R", "pitch")
    barb = B.pin_x(B_AT[0], B_AT[1], 81.0, 82.2, 2.15)
    split = B.ybox(80.0, 88.0, B_AT[0] - 0.4, B_AT[0] + 0.4, B_AT[1] - 3.0, B_AT[1] + 3.0)
    out["pegB_R"] = (B.solid(_peg_x(B, B_AT[0], B_AT[1], 81.6, B.XO + 2.4) + barb - split, 0.05), "upA_R", "book")
    shaft = B.pin_z(K_AT[0], K_AT[1], 133.0, 146.6, PEG_R) + B.pin_z(K_AT[0], K_AT[1], 131.2, 133.0, HEAD_R)
    out["pegK_R"] = (B.solid(shaft, 0.05), "core", "compact")
    out["pegC"] = (_peg_x(B, C_Q[0], C_Q[1], -16.0, 16.2), "core", "coupler")
    return out


# ------------------------------------------------------------------------------------------------ proof
def verify():
    import barn
    import wingsim
    parts = barn.all_parts()
    clouds = {k: wingsim.Cloud([(n, p) for n, c, p in v]) for k, v in parts.items()}
    pg = pegs(barn)
    mats = barn.all_poses(barn.DONE, barn.LOWER_ANGLE)
    peg_clouds = {k: wingsim.Cloud([(k, v[0])]).moved(mats[v[1]]) for k, v in pg.items()}
    print("pegs in their holes, finished pose (should touch nothing):")
    ok = True
    for name, pc in peg_clouds.items():
        hits = [(wingsim.overlap(pc, c.moved(mats[k])), k) for k, c in clouds.items() if not k.split("_")[0] in barn.barn_tail.TAIL_LINKS]
        v = sum(h[0][0] for h in hits)
        print(f"  {name:8s} overlap {v:7.2f} mm3" + "".join(f"   [{k} {h[1][2]} {h[0]:.1f}]" for h, k in hits if h[0] > 0.3))
        ok &= v < 1.0

    def hit(group, move, against):
        """Overlap when `group` links (and anything listed) are pushed by `move` (a world-space 4x4)."""
        return sum(wingsim.overlap(clouds[g].moved(move @ mats[g]), other)[0] for g in group for other in against)

    def at(link, point):
        return rig.apply(mats[link], np.array([point]))[0]

    def axis(link, direction):
        a, b = at(link, (0.0, 0.0, 0.0)), at(link, direction)
        return tuple(b - a)

    print("push each locked joint 5 degrees (or 1.5 mm) past where it is held; the peg or stop must be in the way:")
    tests = []
    upper = ["upA_R", "roofA_R"]
    for sign in (1, -1):
        m = rig.R(axis("yoke_R", (1, 0, 0)), sign * 5.0, tuple(at("yoke_R", (barn.H[0], *barn.PITCH_AT))))
        tests.append((f"upper wing lift {sign * 5:+d} deg", hit(upper, np.eye(4), []) + sum(
            wingsim.overlap(wingsim.Cloud([("pegU", pg['pegU_R'][0])]).moved(m @ mats["upA_R"]), clouds["yoke_R"].moved(mats["yoke_R"]))[0]
            for _ in [0])))
        m = rig.R(axis("carriage_R", (1, 0, 0)), sign * 5.0, tuple(at("carriage_R", (0.0, *barn.CARRY_PIN))))
        tests.append((f"lower wing drop {sign * 5:+d} deg",
                      wingsim.overlap(clouds["lower_R"].moved(m @ mats["lower_R"]), peg_clouds["pegL_R"])[0]))
        # pushed gradually, as a hand would: the barb is thin, so a single 5 degree jump would step over it
        worst = max(wingsim.overlap(clouds["upB_R"].moved(
            rig.R(axis("upA_R", (0, 0, 1)), sign * a, tuple(at("upA_R", (barn.XH, barn.YM, 170.0)))) @ mats["upB_R"]),
            peg_clouds["pegB_R"])[0] for a in np.linspace(0.2, 2.0, 10))
        tests.append((f"folded rear half {sign * 5:+d} deg", worst))
        m = rig.R((0, 0, 1), sign * 5.0, (barn.LINK_FROM[0], barn.LINK_FROM[1], 0.0))
        tests.append((f"swing link {sign * 5:+d} deg",
                      wingsim.overlap(clouds["block_R"].moved(rig.T(*(rig.apply(m, np.array([[*barn.link_end(0.0), 0.0]]))[0]
                                                                  - np.array((*barn.link_end(0.0), 0.0))))), peg_clouds["pegK_R"])[0]))
        m = rig.R((1, 0, 0), sign * 5.0, (0.0, *barn.COUPLER_PIN))
        tests.append((f"coupling arm down {sign * 5:+d} deg",
                      wingsim.overlap(clouds["coupler"].moved(m @ mats["coupler"]), peg_clouds["pegC"])[0]))
    # hard stops, each pushed past its end
    opened = barn.all_poses(barn.stage_state("yaw", 1.0), barn.LOWER_ANGLE)
    m = rig.R((0, 0, 1), -5.0, tuple(rig.apply(opened["yoke_R"], np.array([[barn.H[0], barn.H[1], 170.0]]))[0]))
    tests.append(("wall open 5 deg past square (stop)",
                  wingsim.overlap(clouds["yoke_R"].moved(m @ opened["yoke_R"]), clouds["block_R"].moved(opened["block_R"]))[0]))
    closed = barn.all_poses({}, barn.LOWER_ANGLE)
    tests.append(("carriage 1.5 mm past the rear end (stop)",
                  wingsim.overlap(clouds["carriage_R"].moved(rig.T(0, 1.5, 0) @ closed["carriage_R"]), clouds["upB_R"].moved(closed["upB_R"]))[0]))
    slid = barn.all_poses(barn.stage_state("slide", 1.0), barn.LOWER_ANGLE)
    tests.append(("carriage 1.5 mm past the front end (stop)",
                  wingsim.overlap(clouds["carriage_R"].moved(rig.T(0, -1.5, 0) @ slid["carriage_R"]), clouds["upA_R"].moved(slid["upA_R"]))[0]))
    for dz, state, tag in ((-1.5, {}, "bottom"), (1.5, {"twheel": 1.0}, "top")):
        m_ = barn.all_poses(state, barn.LOWER_ANGLE)
        tests.append((f"wheel beam 1.5 mm past its {tag} end (stop)",
                      wingsim.overlap(clouds["twheels_R"].moved(rig.T(0, 0, dz) @ m_["twheels_R"]), clouds["tail_R"].moved(m_["tail_R"]))[0]))
    done = mats
    for link, tip, host in (("upper", "tipA_R", "roofA_R"), ("lower", "tipL_R", "floor_R")):
        along = rig.apply(done[host], np.array([[0.0, 1.5, 0.0]]))[0] - rig.apply(done[host], np.array([[0.0, 0.0, 0.0]]))[0]
        tests.append((f"{link} tip 1.5 mm past full travel (stop)",
                      wingsim.overlap(clouds[tip].moved(rig.T(*along) @ done[tip]), clouds[host].moved(done[host]))[0]))
    for title, v in tests:
        print(f"  {title:44s} {'BLOCKED' if v > 0.3 else 'NOT BLOCKED'}  ({v:.1f} mm3)")
        ok &= v > 0.3
    print("all locks and stops hold" if ok else "SOME LOCKS OR STOPS DO NOT HOLD")
    return ok


if __name__ == "__main__":
    verify()
