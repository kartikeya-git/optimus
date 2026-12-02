"""
Moving armour units.  Every unit is modelled once, in the TRUCK frame, where the reference drawing defines it.
It is bolted to one carrier (a robot body) and reaches its folded robot position only through its own list of
hinge / slide operations.  pose["u_<name>"] runs from 0 (deployed, truck) to 1 (folded, robot).
"""
import numpy as np

import rig


class Unit:
    def __init__(self, name, carrier, ops, mechanism):
        self.name, self.carrier, self.ops, self.mechanism = name, carrier, ops, mechanism
        self.pieces = []                       # (piece name, colour, build123d part in the truck frame)

    def stow(self, f):
        """Matrix that folds the unit by fraction f; the operations run one after another."""
        m = np.eye(4)
        n = len(self.ops)
        for i, op in enumerate(self.ops):
            t = min(max(f * n - i, 0.0), 1.0)
            if op[0] == "hinge":               # ("hinge", axis, point, degrees)
                step = rig.R(op[1], op[3] * t, op[2])
            else:                              # ("slide", vector)
                step = rig.T(*(np.asarray(op[1], float) * t))
            m = step @ m
        return m


_TRUCK_WORLD = None


def matrix(unit, world, pose):
    global _TRUCK_WORLD
    if _TRUCK_WORLD is None:
        _TRUCK_WORLD = rig.world(rig.TRUCK)
    ref = _TRUCK_WORLD[unit.carrier]
    return world[unit.carrier] @ np.linalg.inv(ref) @ unit.stow(pose.get("u_" + unit.name, 1.0))
