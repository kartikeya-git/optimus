"""
Write any complete form as a render scene.   python forms.py <cache> <out_dir> <robot|truck|trailer|convoy|winged>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assembly  # noqa: E402
import rig  # noqa: E402
import scene  # noqa: E402


def items(cache_dir, form):
    """[(name, colour, part, group)]"""
    if form in ("trailer", "convoy"):
        import trailer2
        out = list(trailer2.load_trailer(cache_dir)[0])
        if form == "trailer":
            out = trailer2.lower_legs(out)
        if form == "trailer":
            return out
        core, armour = assembly.load(cache_dir)
        return assembly.pose_all(core, armour, assembly.truck_pose(armour)) + out
    core, armour = assembly.load(cache_dir)
    if form == "truck":
        return assembly.pose_all(core, armour, assembly.truck_pose(armour))
    robot = assembly.pose_all(core, armour, assembly.robot_pose(armour))
    if form == "winged":
        import trailer2
        robot = robot + trailer2.winged_items(*trailer2.load_trailer(cache_dir))
    return robot


if __name__ == "__main__":
    scene.write(sys.argv[2], items(sys.argv[1], sys.argv[3]), tolerance=0.06)
