> SUPERSEDED by round 5: see ../bricks/BRICKS.md (solid snap-together blocks). Kept for reference.

# Exoskeleton armour trailer, round 4: flat panel skin that hangs on the backpack

The trailer breaks into armour that builds a bigger robot **around** the original one.  Grey only: part shapes and
joints.  **Nothing is test printed or committed.**  Earlier rounds: `../archive_armor_r1/`, `../archive_leg2_v1/`,
`../archive_walls_v1/` (round 3).

Pictures (`../renders/`): 100 combined form - 101 trailer and convoy, next to `reference_v23/trailer_box.png` -
102 modules - 103 robot inside, and fitting on.  (104 is the old leg-only stage.)

## What changed in this round
The user chose "hang the walls on the backpack" and said the trailer looked weird.

- **Nine flat panels** (`am_panels.py`) replace the two big side walls and the 128 mm deep spine: a nose, upper-tail and
  skirt panel on each side, a roof half over each boot, and a tail door between the soles.
- **One side design from nose to tail** (cap rail, dark stripe, one stepped broad band, emblem, vents), cut into three,
  so the lines run across the seams.
- **The front panels now reach down outside the truck** (behind its nose it is never wider than 184 mm), so the front is
  152 mm deep against 192 at the rear.  Round 3 had about half that depth in front.
- **Armoured:** all nine panels lie in one pile on the back of the backpack, about 25 mm thick, held by two long pins.
  Robot depth and width do not change.
- The spine is gone.  Two plain square pins now tie the boots to each other.  Side panels join front to rear.
- The outer corner of each exo sole is trimmed (the sole reaches 7 mm less far to the side on the trailer) so that the
  sides can be flat.

## Panel joint
Each panel is flat inside and uses two holes 64 mm apart.
| Form | Held by |
|---|---|
| Trailer | 2 snap push pins per panel (18 in all).  The pin's shank spaces the panel off the part below. |
| Armoured | the same two holes line up through the pile: 2 long pins into the backpack |

The tail door has two extra holes for the pile (they stay open on the trailer).  Nose and upper-tail panels also hook
together with two flat dovetails per side.  **The 18 trailer pins have different lengths: each has its own place.**

## Other joints (unchanged)
| Part | Joint | Held / stopped by |
|---|---|---|
| Leg, front and rear halves | 4 split snap pegs round the leg | peg ridges |
| Exo foot | ankle hinge on a #4 screw, 15 degrees | arc slot and 4.4 mm lug |
| Calf wheels | filament-pin hinge along the calf, 90 degrees | down: stop post and load; stowed: spring hook |
| Thigh strut | pin at the leg, cross pin snaps into a fork on the pack | snap fork |
| Wing tip / lower panel / shoulder cap | slide 30 mm / hinge 180 / hinge 270 | ridge and dimples / friction |
| Forearm shield | hinge, 270 degrees | friction |
| Cannons | trunnion pin with washer head | bump and dimples |
| Arm casing | two clip ribs on the forearm (0.3-0.4 mm bite) | ribs only |
| Chest and back | split pegs into four holes in the robot (the only holes in the robot) | peg ridges |
| Wing to backpack | loose strap: 2 snap pegs + 2 #4 x 13 screws | screws |

## Order
**Armoured to trailer:** pull the two long pins and take the pile off **first** (with it on, the thigh struts cannot
fold).  Take the armour off the robot.  Bring the boots together on their two tie pins, wheels down.  Then roof halves,
nose panels, upper panels (slide the dovetails in from the side), skirts, tail door, and the 18 pins.
**Each leg:** raise the thigh strut **before** swinging the wheels up, or a wheel arm jams into it.

Small loose pieces still have no home on the armoured robot: the 18 trailer pins, 2 leg tie pins, 2 side links, the
front seam dowels, and the coupler with kingpin.

## Checks (exact solids)
- `am_forms.py`: armoured against robot 0 overlaps (the arm ribs' intended bite listed apart); armour against armour 0,
  the pile included; trailer against itself 0; trailer against truck 0.  "Unattached" lists only a second strap screw
  and the second long pin, which are separate pieces.
- `am_motion.py`: no joint blocked at 25 positions (largest 2.4 mm3, click ridge).  All fitting steps go on, including
  the pile of panels and then the two long pins (largest 2.0 mm3, snap pegs).  The pile is left out of the joint sweeps:
  it goes on last and comes off first.
- `am_trailerfit.py` (new): from boots to tail door, all 11 steps go on and all 18 pins go in.  **Its first run found a
  real fault:** each long pin had a spacer collar wider than the panel hole, so it could not be inserted.  The
  still-position checks had shown nothing.  Pins are now straight-shanked and pass.  The coupler, side links, leg ties
  and front seam dowels are not path tested.
- **Limits:** positions are sampled.  Straight-line fitting says nothing about fingers or tool access.  Snap, hook, clip
  and pin grip forces are not calculated.

## Weight, balance, strength (estimates and hand calculation, PETG, loads x 3)
The standard estimate counts 40 % of solid volume.  Thin panels will print nearly solid, so both are given.

| | 40 % estimate | panels printed solid |
|---|---|---|
| Nine panels and long pins | 220 g | 550 g |
| Combined form | 3.04 kg | 3.37 kg |
| Tips backward at | 17 degrees | 15 degrees |

- Without the pile it was 19 degrees backward.  Forward about 25, sideways about 33.
- With solid panels the weight carried by the thigh struts sits only about 6 mm in front of the strut tops: nearly
  balanced, so little holds the backpack against the robot besides its pegs.  If it rocks in a test print, lighten the
  panels first.
- Long pins: 4.9 of 20 MPa in bending with solid panels.  The snap grip that stops the pile sliding off is not
  calculated.
- Trailer about 1.85 kg (about 2.2 with solid panels), 36 % on the truck in the 40 % estimate.
- Lowest safety factors: ankle roll-stop lug 2.7, wing strap 4.1.  Hinge knuckles, snaps, hook, panels, roof halves and
  footplate are not calculated.  The dovetail load is a very rough beam estimate.
- Every moving group and panel fits a 250 mm plate (largest: nose panel, 236 mm).  Orientation and supports are not done.

## Not done / weak
- **On its own the trailer has no front support:** its weight is ahead of the wheels, so it tips about 13 degrees onto
  its nose.  The pictures show it level, as when coupled.  A parking stand is not designed.
- **Turning:** the deep front panels sit about 25 mm outside the truck on each side, so by plain geometry the truck can
  swing about 15 degrees each way before its rear corner meets a panel.  Not simulated; the cab was not checked.
- Most hinges have no latch.  The arm casing's grip is very light.  Printing gaps are 0.15-0.25 mm.  No test print.
- Colours.

## Where it still differs from your pictures
- Trailer: the front bottom is 40 mm higher than the rear skirt.  It could go lower, but would then hide the truck's
  rear wheels.
- The front face and underside are open between the side panels (the truck sits there).  No red centre column or lower
  corner blocks at the nose.  The front roof is more broken up than yours.
- At the tail the sole pads show on both sides of the tail door, with small gaps under the roof.
- Armoured: the back plate is plainer and squarer than yours, wider, and reaches lower (to about shin height).  A grey
  part of it shows between the legs from the front.  The calf wheels still show.
- Armoured legs smoother with fewer stacked plates, boxier feet; wings wider-set and blunter.

## Rebuild
    python armor/am_forms.py <jointed_robot_cache> <truck_panel_dir> <out>
    python armor/am_motion.py <jointed_robot_cache> 24
    python armor/am_trailerfit.py <jointed_robot_cache>
    python armor/am_strength.py <jointed_robot_cache>
    python render/sheets_armor.py <out>        (after rendering the views)
`am_walls.py`, `am_spine.py`, `legcheck.py` and `render/sheet_legs.py` are superseded and not used by the model.
