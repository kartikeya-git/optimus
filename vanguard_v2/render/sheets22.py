"""Comparison sheets renders/80..81 against reference_v19.   python sheets22.py <work_dir>"""
import sys
from pathlib import Path

from PIL import Image

sys.argv, W = sys.argv, Path(sys.argv[1])
HERE = Path(__file__).resolve().parent
src = (HERE / "sheets21.py").read_text(encoding="utf-8")
exec(compile(src[:src.index("def half(")], "sheet_helpers", "exec"))
R = "reference_v19/01_trailer_to_wings_and_armor.webp"
grid([[("YOUR winged robot, front", ref(R, (10, 625, 575, 1022))), ("NOW, front", subject(W / "s_winged" / "v_ref_front.png"))],
      [("YOUR winged robot, back", ref(R, (595, 625, 1160, 1022))), ("NOW, back", subject(W / "s_winged" / "v_ref_back.png"))],
      [("NOW, three-quarter", subject(W / "s_winged" / "v_ref_three_quarter.png")), ("NOW, rear three-quarter", subject(W / "s_winged" / "v_ref_rear34.png"))]],
     "80_winged_vs_your_picture.png")
grid([[("YOUR convoy", ref(R, (130, 5, 640, 238))), ("NOW", subject(W / "s_convoy" / "v_ref_hero.png"))],
      [("YOUR trailer", ref(R, (975, 8, 1300, 236))), ("NOW, trailer", subject(W / "s_trailer" / "v_ref_hero.png"))],
      [("NOW, side", subject(W / "s_convoy" / "v_ref_left.png"))],
      [("NOW, trailer from behind", subject(W / "s_trailer" / "v_ref_rear34.png")), ("NOW, trailer from the front", subject(W / "s_trailer" / "v_ref_front.png"))]],
     "81_trailer_vs_your_picture.png")
