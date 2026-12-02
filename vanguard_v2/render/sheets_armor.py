"""Comparison sheets renders/100..103 against reference_v22.   python sheets_armor.py <out_dir_of_am_forms>"""
import sys
from pathlib import Path

W = Path(sys.argv[1])
HERE = Path(__file__).resolve().parent
src = (HERE / "sheets21.py").read_text(encoding="utf-8")
exec(compile(src[:src.index("def half(")], "sheet_helpers", "exec"))
A, B, C = ("reference_v22/0%s.webp" % n for n in ("1_combination_sequence", "2_combined_orthographic", "3_trailer_to_armor_steps"))
v = lambda scene_, name: subject(W / scene_ / f"v_ref_{name}.png")  # noqa: E731
was = lambda n, box: Image.open(ROOT / "vanguard_v2/archive_walls_v1" / n).convert("RGB").crop(box)  # noqa: E731
old1 = was("100_armoured_vs_your_picture.png", (1089, 714, 1671, 1353))
old2 = was("101_trailer_vs_your_picture.png", (875, 38, 1858, 655))
mine = Image.open(ROOT / "reference_v23/trailer_box.png").convert("RGB")
grid([[("YOUR combined form: front and side", ref(B, (0, 70, 940, 800)))],
      [("NOW, front", v("armoured", "front")), ("NOW, side", v("armoured", "side")), ("NOW, back", v("armoured", "back"))],
      [("LAST round, back", old1), ("NOW, panels on backpack", v("armoured", "bq")),
       ("NOW, three-quarter", v("armoured", "q"))]], "100_armoured_vs_your_picture.png")
grid([[("YOUR newest trailer picture", mine.resize((mine.width * 3, mine.height * 3))), ("NOW, trailer", v("trailer", "q"))],
      [("LAST round", old2), ("NOW, convoy", v("convoy", "q"))],
      [("NOW, side", v("trailer", "left")), ("NOW, from behind", v("trailer", "rear"))],
      [("NOW, convoy from the side", v("convoy", "left")), ("NOW, from above", v("trailer", "top"))],
      [("NOW, from the front", v("trailer", "front")),
       ("by module (nine panels white)",
        v("trailer_map", "q"))]],
     "101_trailer_vs_your_picture.png")
grid([[("YOUR modules", ref(C, (12, 354, 234, 828))), ("YOUR step 4", ref(C, (1134, 92, 1532, 332)))],
      [("NOW: leg armour (right)", v("mod_leg_R", "q")), ("shoulder / wing (right)", v("mod_wing_R", "q")),
       ("arm armour (right)", v("mod_arm_R", "q"))],
      [("torso armour", v("mod_torso", "q")), ("backpack and twin cannons", v("mod_pack", "q"))]],
     "102_modules_vs_your_list.png")
grid([[("Inside: front", v("cutaway", "front")), ("side", v("cutaway", "side")),
       ("three-quarter", v("cutaway", "q"))],
      [("Fitting on: each part backed off along the line it goes on (tested directions)", v("exploded", "q"))]],
     "103_inside_and_fitting_on.png")
