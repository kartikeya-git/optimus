"""
One kinematic rig for every form.  All numbers are print mm in the straight-limb ("neutral") robot frame:
+X viewer's right, -Y robot front, +Z up.  A pose is a dict of joint values; every piece only ever moves through
these joints (rotation about a fixed line, or a straight slide), so no piece can teleport between forms.
"""
import math

import numpy as np

import spec

# ------------------------------------------------------------------------------------------------ joint centres
HIP = np.array((22.34, 1.25, 186.75))
ANKLE_Z = 34.0
FOOT_X = 22.34
SHOULDER_X, SHOULDER_Z = 55.75, 243.5
CLAV_A = np.array((0.0, 0.0, 284.0))        # new clavicle hinge, X axis, on top of the chest
CLAV_B = np.array((0.0, 0.0, 243.0))        # shoulder pitch axis (X) in the robot pose, carried by the clavicle
SPREAD_Z = 233.0                            # height of the arm spread hinge (Y axis), just under the shoulder axle
AXLE_Y, WHEEL_Z = 31.0, (102.0, 44.0)       # the leg's sliding wheel axles: depth and the two heights
WAIST_Z = 209.0
LEAN_LEG, LEAN_ARM = 15.0, 14.0


# ------------------------------------------------------------------------------------------------ 4x4 helpers
def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def R(axis, deg, about=(0.0, 0.0, 0.0)):
    """Rotation of `deg` about the line through `about` along `axis` (right-hand rule, Rodrigues)."""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(deg)
    k = np.array(((0, -a[2], a[1]), (a[2], 0, -a[0]), (-a[1], a[0], 0)))
    r = np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * (k @ k)
    m = np.eye(4)
    m[:3, :3] = r
    m[:3, 3] = np.asarray(about, float) - r @ np.asarray(about, float)
    return m


def apply(m, pts):
    return pts @ m[:3, :3].T + m[:3, 3]


def lying():
    """Chest frame -> truck frame: the robot lies face down, head toward the bumper."""
    m = np.eye(4)
    m[:3, :3] = ((1, 0, 0), (0, 0, -1), (0, 1, 0))
    m[:3, 3] = (0.0, spec.YH + 205.0, spec.ZH)
    return m


# ------------------------------------------------------------------------------------------------ poses
JOINTS = ("waist", "hip_slide", "hip_splay", "hip_pitch", "foot", "ankle_roll", "wheel_f_d", "wheel_r_d", "leg_axle",
          "clav", "sh_pitch", "arm_pitch", "arm_spread", "sh_axle", "elbow", "lie")

# robot standing in the display A-stance of the reference
ROBOT = dict(waist=0, hip_slide=0, hip_splay=LEAN_LEG, hip_pitch=0, foot=0, ankle_roll=0, wheel_f_d=0, wheel_r_d=0,
             leg_axle=0, clav=0, sh_pitch=0, arm_pitch=0, arm_spread=LEAN_ARM, sh_axle=0, elbow=0, lie=0)

TRUCK = dict(waist=180, hip_slide=15, hip_splay=0, hip_pitch=0, foot=90, ankle_roll=0, wheel_f_d=0, wheel_r_d=-10,
             leg_axle=18, clav=-126, sh_pitch=36, arm_pitch=152, arm_spread=0, sh_axle=8, elbow=0, lie=1)


def pose(**kw):
    p = dict(ROBOT)
    p.update(kw)
    return p


def mix(a, b, t, keys=None):
    out = dict(a)
    for k in (keys or JOINTS):
        out[k] = a[k] + (b[k] - a[k]) * t
    return out


# ------------------------------------------------------------------------------------------------ body matrices
def chains(p):
    """{(body, side): 4x4} in the chest frame (side is -1, 0 or +1)."""
    out = {}
    eye = np.eye(4)
    for b in ("head", "chest", "stack"):
        for s in (-1, 0, 1):
            out[(b, s)] = eye
    waist = R((0, 0, 1), p["waist"], (0, 0, WAIST_Z))
    for b in ("pelvis", "waist_rotor", "skirt"):
        for s in (-1, 0, 1):
            out[(b, s)] = waist
    for s in (-1, 1):
        hip = (s * HIP[0], HIP[1], HIP[2])
        # a round bar in the pelvis both slides (hip_slide) and pitches (hip_pitch); the splay screw is at its end
        carriage = waist @ T(s * p["hip_slide"], 0, 0) @ R((1, 0, 0), p["hip_pitch"], hip)
        thigh = carriage @ R((0, 1, 0), -s * p["hip_splay"], hip)
        out[("hip_carriage", s)] = carriage
        out[("thigh", s)] = out[("shin", s)] = thigh
        axle = T(s * p["leg_axle"], 0, 0)
        out[("wheel_front", s)] = thigh @ axle @ T(0, 0, p["wheel_f_d"])
        out[("axle_carrier", s)] = thigh @ T(0, 0, p["wheel_r_d"])
        out[("wheel_rear", s)] = thigh @ axle @ T(0, 0, p["wheel_r_d"])
        # the foot hangs on a cross block: roll (keeps the sole flat when the leg splays), then pitch for the toe
        ankle = (s * FOOT_X, HIP[1], ANKLE_Z)
        flat = R((0, 1, 0), s * p["hip_splay"], ankle) if p["ankle_roll"] == 0 else R((0, 1, 0), s * p["ankle_roll"], ankle)
        out[("ankle_block", s)] = thigh @ flat
        out[("foot", s)] = thigh @ flat @ R((1, 0, 0), p["foot"], ankle)
        out[("ankle_flap", s)] = thigh @ flat @ R((1, 0, 0), min(p["foot"], 30.0), ankle)
        clav = R((1, 0, 0), p["clav"], CLAV_A)
        shoulder = clav @ R((1, 0, 0), p["sh_pitch"], CLAV_B)
        out[("clavicle", s)] = clav
        out[("shoulder", s)] = shoulder
        out[("shoulder_wheel", s)] = shoulder @ T(-s * p["sh_axle"], 0, 0)
        arm_block = clav @ R((1, 0, 0), p["arm_pitch"], CLAV_B)
        arm = arm_block @ R((0, 1, 0), -s * p["arm_spread"], (s * SHOULDER_X, 0.0, SPREAD_Z))
        out[("arm_block", s)] = arm_block
        out[("upper_arm", s)] = arm
        elbow = (s * SHOULDER_X, 0.0, 215.1)
        fore = arm @ R((1, 0, 0), -p["elbow"], elbow)
        for b in ("forearm", "hand"):
            out[(b, s)] = fore
        out[("rifle", s)] = fore
    return out


def world(p):
    """{(body, side): 4x4} in world coordinates (robot frame standing, or the truck frame lying down)."""
    base = lying() if p["lie"] >= 0.5 else np.eye(4)
    return {k: base @ m for k, m in chains(p).items()}


def key_of(meta):
    body, side = meta["body"], meta["side"]
    if body == "rifle":
        side = -1
    return (body, side)


def matrix_of(w, meta):
    k = key_of(meta)
    return w[k] if k in w else w[(k[0], 0)]


# ------------------------------------------------------------------------------------------------ apply to B-rep
def location(m):
    from build123d import Location
    from OCP.gp import gp_Trsf
    t = gp_Trsf()
    t.SetValues(*[float(m[i, j]) for i in range(3) for j in range(4)])
    return Location(t)


def place(part, m):
    return part.moved(location(m))
