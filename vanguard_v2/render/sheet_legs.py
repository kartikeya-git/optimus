"""renders/104: the longer leg against reference_v22 and last round.   python sheet_legs.py <legcheck_out> <round2_out>"""
import sys
from pathlib import Path

W, OLD = Path(sys.argv[1]), Path(sys.argv[2])
HERE = Path(__file__).resolve().parent
src = (HERE / "sheets21.py").read_text(encoding="utf-8")
exec(compile(src[:src.index("def half(")], "sheet_helpers", "exec"))
B = "reference_v22/02_combined_orthographic.webp"
v = lambda root, scene_, name: subject(root / scene_ / f"v_ref_{name}.png")  # noqa: E731
grid([[("YOUR picture", ref(B, (20, 70, 655, 765))), ("NOW", v(W, "new_armoured", "front")),
       ("LAST round", v(OLD, "armoured", "front"))],
      [("YOUR legs, front", ref(B, (95, 335, 580, 770))), ("NOW, legs only", v(W, "new_legs", "front")),
       ("LAST round, legs only", v(W, "old_legs", "front"))],
      [("YOUR leg, side", ref(B, (632, 335, 898, 765))), ("NOW, side", v(W, "new_legs", "side")),
       ("LAST round, side", v(W, "old_legs", "side"))],
      [("NOW, legs", v(W, "new_legs", "q")), ("NOW, whole", v(W, "new_armoured", "q")),
       ("one leg: front half white, back red, foot blue", v(W, "new_leg_alone", "q"))]],
     "104_longer_leg.png")
