"""Comparison sheets renders/90 and 93 against your pictures.   python sheets23.py <work_dir>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
HERE = Path(__file__).resolve().parent
src = (HERE / "sheets21.py").read_text(encoding="utf-8")
exec(compile(src[:src.index("def half(")], "sheet_helpers", "exec"))
R = "reference_v20/01_seven_step_transformation.webp"
T = "reference_v21/01_trailer_must_look_like_this.png"
grid([[("YOUR step 7", ref(R, (1190, 485, 1740, 870))), ("NOW: backpack and wings alone", subject(W / "b_pack" / "v_ref_back7.png"))],
      [("NOW, on the robot with leg armour, from behind", subject(W / "b_winged" / "v_ref_back.png")), ("NOW, front", subject(W / "b_winged" / "v_ref_front.png"))],
      [("NOW, three-quarter", subject(W / "b_winged" / "v_ref_three_quarter.png")), ("NOW, side", subject(W / "b_winged" / "v_ref_side.png"))]],
     "90_wings_vs_your_step7.png")
prev = Image.open(ROOT / "vanguard_v2" / "archive_barn_v1" / "93_box_trailer.png").convert("RGB")
old_side = prev.crop((int(prev.width * 0.047), int(prev.height * 0.512), int(prev.width * 0.953), int(prev.height * 0.746)))
grid([[("YOUR picture", ref(T, (0, 0, 1109, 186)))],
      [("NOW, convoy", subject(W / "b_convoy" / "v_ref_hero.png")), ("NOW, trailer only", subject(W / "b_trailer" / "v_ref_front34.png"))],
      [("BEFORE (last round): the L shaped box", old_side)],
      [("NOW, side view", subject(W / "b_convoy" / "v_ref_left.png"))]],
     "93_box_trailer.png")
