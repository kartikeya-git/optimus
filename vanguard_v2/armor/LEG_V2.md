# Leg, version 2: a longer leg instead of a casing  (am_leg2.py)

**Record of the leg-only stage.  The leg direction was approved and the trailer has since been refitted: see
`ARMOR_MODULES.md`, which replaces the wheel details, the checks and the "Not done" list below.**

Picture: `../renders/104_longer_leg.png`.  Plain grey.  Not test printed.

## What was wrong
Each boot also carried the trailer's wheels, side wall and lower panel: about 123 x 171 mm at shin height, against a
shin about 112 mm deep traced from your side view.  The extra 100 mm of height was lost inside that casing.

## The new leg, top to bottom
Robot thigh (bare) - knee guard and knee discs - close greave with a calf window - cuff and footplate holding the
robot's foot - **new narrow lower shin** with side rails and pistons - visible ankle - deep foot (toe, instep, heel).
Three trailer wheels lie flat on the back of the calf; one hinge swings them out for the trailer.

## Size of one leg's armour (width x depth, mm), last round -> now
| Height | 30 | 60 | 80 | 110 | 140 | 170 | 200 |
|---|---|---|---|---|---|---|---|
| last | 102x152 | 120x164 | 120x168 | 123x177 | 123x171 | 120x170 | 112x176 |
| now | 92x132 | 72x111 | 90x116 | 90x155 | 89x151 | 88x137 | 89x140 |

Weight per leg (estimate): 796 g -> 439 g.  Combined form about 2.8 kg.
Above the ankle it is still deeper than your drawing in places: the robot's own legs are about 114 deep because of
their two calf wheels, and the front panel, flat trailer wheels and thigh strut add to that.

## Checks (`legcheck.py`, exact solids)
- No unattached pieces.  New legs against the robot, each other and the upper armour: 0 overlaps.
- Calf wheel hinge, ankle roll and thigh strut at 25 positions: nothing blocked.
- Both clamshell halves of both legs go on in a straight line (largest 2.0 mm3, a snap peg).
- Balance on the new feet: tips at about 24 degrees forward, 19 back, 34 sideways.  All groups fit a 250 mm plate.
- New, smaller ankle (hand estimate, loads x 3): ankle screw 6 of 200 MPa; roll-stop lug was 1.8 safety at 3.8 mm
  and is now 4.4 mm, safety about 2.4.  After that change the right leg was rechecked alone (groups, robot, ankle and
  wheel sweeps, both halves going on): clear, largest 2.0 mm3 at a snap peg.
- The other strength figures were not redone for this leg.

## Not done
- **The trailer is not refitted to this leg.**  The old leg carried the trailer's rear side walls and the lower panel
  over the truck; this leg has neither.  Pictures 101 and `ARMOR_MODULES.md` still describe the old leg.
- The toe no longer folds; its trailer position comes with the refit.
- No latch on the calf wheel hinge.
