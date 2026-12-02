"""Single source of truth for the dimensions shared by every form (print mm unless noted)."""

# ---- the one wheel used by the robot, the truck and the trailer
WHEEL_R, WHEEL_W = 28.0, 20.0

# ---- how the lying robot maps into the truck frame (bumper face at Y=0, road at Z=0, +Y to the tail)
YH, ZH = 195.0, 59.0                 # robot height 205 lands at truck Y = YH ; robot y=0 lands at truck Z = ZH
TRUCK_SCALE = 1.30                   # reference_v18 drawing coordinates (old 320 mm truck) x this
HALF_TRACK = 87.0                    # outer face of every tyre
