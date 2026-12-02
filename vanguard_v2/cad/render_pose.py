"""Write the full model in one pose.  Usage: python render_pose.py <cache> <out_dir> <robot|truck>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assembly  # noqa: E402
import scene  # noqa: E402

core, armour = assembly.load(sys.argv[1])
pose = assembly.truck_pose(armour) if sys.argv[3] == "truck" else assembly.robot_pose(armour)
scene.write(sys.argv[2], assembly.pose_all(core, armour, pose))
for u in armour:
    print(f"  {u.name:10s} {len(u.pieces):3d} pieces on {u.carrier[0]}{u.carrier[1]:+d}")
