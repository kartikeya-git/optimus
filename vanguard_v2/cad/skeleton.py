"""
Vanguard V2 skeleton: one set of joint centres and axes that every joint feature is built from.

All coordinates are design mm (240 mm scale), +X side. The model is authored in the DISPLAY pose (the A-stance of
the reference).  Each leg is one straight line leaning LEG_LEAN outward, each arm one straight line leaning
ARM_LEAN, so that rotating the limb back by that angle gives a NEUTRAL pose in which every hinge axis is exactly a
world axis: knees, ankles and wheel axles level (truck mode), elbows square to the arm.
"""
import math

from build123d import Axis, Location, Vector

LEG_LEAN = 15.0          # degrees, front view, bottom of the limb moves away from the centre plane
ARM_LEAN = 14.0
_T_LEG = math.tan(math.radians(LEG_LEAN))
_T_ARM = math.tan(math.radians(ARM_LEAN))

LEG_Y = 1.0              # hip, knee and ankle pitch axes share one plane so a straight leg is vertical from the side
KNEE_AUTHOR = (26.5, LEG_Y, 117.0)          # where legs.py traces the knee (old proportions)
HIP = (KNEE_AUTHOR[0] - (149.4 - KNEE_AUTHOR[2]) * _T_LEG, LEG_Y, 149.4)
ANKLE = (KNEE_AUTHOR[0] + (KNEE_AUTHOR[2] - 27.2) * _T_LEG, LEG_Y, 27.2)

# Updated design (reference_v17): shorter lower legs and longer thighs. Everything legs.py traces is moved along the
# leg's own straight axis, so the leg stays straight and the hip and ankle stay where they are.
SHIN_SCALE = 0.84                            # lower leg length, ankle up to the top of the knee armour
_COS, _SIN = math.cos(math.radians(LEG_LEAN)), math.sin(math.radians(LEG_LEAN))
_V_ANKLE = (HIP[2] - ANKLE[2]) / _COS        # distances measured down the leg from the hip
_V_TOP = (HIP[2] - 131.0) / _COS


def _along(v):
    if v >= _V_ANKLE or v <= 0:
        return v
    if v >= _V_TOP:
        return _V_ANKLE - (_V_ANKLE - v) * SHIN_SCALE
    return v * (_V_ANKLE - (_V_ANKLE - _V_TOP) * SHIN_SCALE) / _V_TOP


def leg_warp(x, z):
    """Front-view point of the +X leg, old proportions -> new proportions."""
    dx, dz = x - HIP[0], z - HIP[2]
    v, u = dx * _SIN - dz * _COS, dx * _COS + dz * _SIN
    v = _along(v)
    return HIP[0] + v * _SIN + u * _COS, HIP[2] - v * _COS + u * _SIN


def leg_warp_z(z):
    """Height-only version for side-view outlines."""
    return HIP[2] - _along((HIP[2] - z) / _COS) * _COS


_KX, _KZ = leg_warp(KNEE_AUTHOR[0], KNEE_AUTHOR[2])
KNEE = (_KX, LEG_Y, _KZ)

SHOULDER = (44.6, 0.0, 194.8)
ELBOW = (SHOULDER[0] + (SHOULDER[2] - 172.1) * _T_ARM, 0.0, 172.1)
SHOULDER_SPREAD = (32.0, 0.0, 216.0)     # outward hinge: high on the inner shoulder, found by cad/hinge_search.py
WRIST = (SHOULDER[0] + (SHOULDER[2] - 136.0) * _T_ARM, 0.0, 136.0)


def hinge_axis(lean):
    """Unit vector square to a limb with the given lean (it becomes +X in the neutral pose)."""
    a = math.radians(lean)
    return (math.cos(a), 0.0, math.sin(a))


def limb_axis(lean):
    """Unit vector pointing down the limb."""
    a = math.radians(lean)
    return (math.sin(a), 0.0, -math.cos(a))


LEG_HINGE = hinge_axis(LEG_LEAN)
ARM_HINGE = hinge_axis(ARM_LEAN)


def on_leg(z):
    return (KNEE[0] + (KNEE[2] - z) * _T_LEG, LEG_Y, z)


def on_arm(z):
    return (SHOULDER[0] + (SHOULDER[2] - z) * _T_ARM, 0.0, z)


def offset(point, axis, distance):
    return tuple(p + a * distance for p, a in zip(point, axis))


def add_lean(part, pivot, delta):
    """Rotate a part about a front-view pivot so that its limb leans `delta` degrees further outward."""
    return part.rotate(Axis(pivot, (0, 1, 0)), -delta)


# ------------------------------------------------------------------------------------------------ rigid bodies
def body_of(name, region):
    """Which rigid body a mass (name without _R/_L) belongs to.  Pieces of one body never move against each other."""
    n = name
    if region == "head":
        return "chest" if n.startswith(("neck", "throat")) else "head"
    if region == "torso":
        return "chest"
    if region == "shoulder":
        return "shoulder_wheel" if n.startswith("sh") and n.startswith(("shtyre", "shhub")) else "shoulder"
    if region == "arms":
        if n.startswith("stack"):
            return "stack"             # bolted to the backpack; it moves out to the cab in truck mode
        if n.startswith("rifle"):
            return "rifle"
        if n.startswith(("arm_swivel", "upper_arm", "elbow")):
            return "upper_arm"
        if n.startswith(("forearm", "outer_", "blaster")):
            return "forearm"
        return "hand"
    if region == "waist":
        if n.startswith(("hip_side", "hip_front", "hip_plate", "hip_bay", "hip_lamp", "hip_screw", "skirt_blade", "rear_skirt")):
            return "skirt"             # hinged flaps that swing clear of the thighs
        return "waist_rotor" if n.startswith(("waist_cap", "waist_drum")) else "pelvis"
    if n.startswith(("tyre0", "hub0")):
        return "wheel_front"
    if n.startswith(("tyre1", "hub1")):
        return "wheel_rear"
    if n.startswith(("thigh", "knee_back", "knee_disc")):
        return "thigh"
    if n.startswith("ankle_guard"):
        return "ankle_flap"            # the white cover over the ankle: it has to lift as the foot tilts
    if n.startswith(("foot", "toe_", "heel")):
        return "foot"
    return "shin"


LEG_BODIES = ("thigh", "shin", "wheel_front", "wheel_rear")
ARM_BODIES = ("upper_arm", "forearm", "hand", "rifle")


def to_neutral(part, body, side):
    """Move one piece from the display pose to the neutral pose.  side is +1 (R, +X) or -1 (L, -X); the rifle is
    held by the -X hand."""
    if body == "rifle":
        side = -1
    if body in LEG_BODIES:
        return add_lean(part, (side * HIP[0], 0, HIP[2]), -side * LEG_LEAN)
    if body in ARM_BODIES:
        return add_lean(part, (side * SHOULDER[0], 0, SHOULDER[2]), -side * ARM_LEAN)
    if body in ("foot", "ankle_flap"):      # the sole stays flat: the foot only rides along with the ankle
        length = math.hypot(ANKLE[0] - HIP[0], ANKLE[2] - HIP[2])
        return part.moved(Location(Vector(side * (HIP[0] - ANKLE[0]), 0, (HIP[2] - length) - ANKLE[2])))
    return part
