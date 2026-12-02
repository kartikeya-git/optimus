"""The robot -> truck transformation as ordered stages.  Each stage moves only the listed joints."""
import rig


def units_like(armour, *prefixes):
    return ["u_" + u.name for u in armour if u.name.startswith(prefixes)]


def stages(armour):
    """[(title, {joint: target value})] applied one after another, starting from the standing robot."""
    def to(prefix, value):
        return {k: value for k in units_like(armour, prefix)}

    return [
        ("Fifth-wheel halves flip up", to("fifth", 0.0)),
        ("Hips slide out and the legs straighten", dict(hip_slide=15, hip_splay=0)),
        ("Chest swings up and over to become the grille", to("face", 0.0)),
        ("Smoke stacks stand up", to("stack", 0.0)),
        ("Shoulders swing up and over into front fenders", dict(clav=-126, sh_pitch=36, arm_pitch=138, arm_spread=0)),
        ("Lamp corners swing down and push forward", to("corner", 0.0)),
        ("Hood slides out of the cab, sides drop", to("hood", 0.0)),
        ("Waist turns half a turn", dict(waist=180)),
        ("Axles widen and the rear wheels spread", dict(wheel_r_d=-10, leg_axle=18)),
        ("Toes point back", dict(foot=90)),
        ("Front wheels draw in", dict(sh_axle=8)),
    ]


def frames(armour, per_stage=12):
    """Yield (stage index, title, t, pose) from the standing robot to the truck (still upright; lying down is rigid)."""
    pose = rig.pose(**{"u_" + u.name: 1.0 for u in armour})
    yield 0, "Standing robot", 0.0, dict(pose)
    for i, (title, change) in enumerate(stages(armour)):
        start = {k: pose.get(k, 0.0) for k in change}
        for n in range(1, per_stage + 1):
            t = n / per_stage
            now = dict(pose)
            now.update({k: start[k] + (v - start[k]) * t for k, v in change.items()})
            yield i + 1, title, t, now
        pose.update(change)
