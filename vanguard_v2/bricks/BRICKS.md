# Round 5 - the trailer as a box of solid, snap-together blocks (the same blocks are the armour)

Answers: "make it a solid box which snaps into each other like lego/technic joints ... these smaller pieces can then get
attached to the robot to make the armor ... the trailer is not angled, and the back wheels are not properly designed."

Code: `bricks/` (br_spec = block table and shapes, br_skin = the box design, br_base = pins/wheels/carving, br_model = build,
br_export = scenes, br_check = checks). Renders: `renders/110_block_trailer_vs_your_picture.png`,
`111_block_armour.png`, `112_block_map_convoy_exploded.png`. Nothing committed; colours are a stand-in (grey).

## Design rules
* The trailer is ONE level box: 188 wide, 400 long, roof 176, wheel track on the ground. It is built only from solid blocks;
  every block is one rigid piece with two places: its spot in the box, and its spot on the robot. The same size in both.
* One standard pin (shank r2.45, 13.4 long) and one socket form hold every block. Exceptions: a long ankle axle per foot
  (a hinge cannot be made from collar pins) and the wheels, which spin on the standard pin.
* Seams are 0.24 mm; blocks have 0.8 mm chamfers. The box design (bands, stripe, lamps, grooves) is drawn once and cut across blocks.
* Wheels: new tyres (R25, 20 wide, tread grooves) on rims with 8 windows, hub, 6 lug nuts; three per side on a beam block.
  In the armoured form two stay on the beam on the back of each leg, one becomes the knee disc.

## Blocks (19 shapes; most come as left/right pairs)
Leg: stilt (core under the foot), shin, flank, heel, beam (+2 wheels), shinlow, flare, ankle, foot, knee (+wheel).
Body: pauldron, wing, winglet, forearm, vent, abdomen, pack, pylon, blade. Plus 2 cannons, drawbar, kingpin, 2 ankle axles.
Pins: 107 in the trailer, 68 on the robot (8 small sockets in the robot: soles, chest, back, forearms).

## Checks (exact solids, all run on the final model)
* Overlaps: trailer 0, armoured 0, armour vs robot 0, trailer vs truck 0. Loose pieces 0.
* Put-together test (each step backed off along its own direction, 60 mm out to 0): every trailer step and every armour step goes on.
  Two real faults were found and fixed by this: the wheel bar hitting the tail blade (sweep sign), and the blade trim touching wheels.
* Turning: trailer swings 60 degrees each way about the kingpin without touching the truck.
* Weight (40 % fill / solid): trailer 2.7 / 6.8 kg; armoured whole 3.9 / 8.0 kg. Tips back at 14 deg, forward 23, sideways 33.
* Printing: every block fits the 250 mm bed (largest: foot 138, pylon 131, shin 124).
* Size armoured: 460 wide x 193 deep x 494 tall (with cannons). Round 4 was 219 deep: about 12 % slimmer.

## Known gaps
* Armour still reads boxy: flat slabs with chamfers; wing tip taper is small because the box skin must stay solid.
* Unused pin holes show on outside faces in each form.
* No parking stand for the trailer nose (front sits at 10 mm). Drawbar, kingpin and the two ankle axles have no armoured home.
* The vent/chest socket is only 78 % surrounded by robot. Cannons stand more upright than the reference.
* No test print; strength and snap-grip forces not calculated; colours not done.


# Round 6 - colours, and the roof slot closed

Previews are now made with Crucible (`crucible_render/`); see `renders/round6_block_trailer.png`.  The model was rebuilt and
all checks re-run on `build123d` 0.13 (build about 6 min, checks about 12 min).

* **Colours.** The box design now carries real colours instead of grey stand-ins: blue field (every block), white bands and
  cap rail, red stripe / emblem / nose column / tail lights, yellow lamps, grey armour patches, dark recesses.  The same
  colours show on the robot, so the convoy now reads as one rig with the truck.
* **A hole in the roof, found from the renders and now closed.** The two shin blocks hug the robot's legs, so they stop 16 mm
  either side of the middle.  Nothing covered the 32 mm strip between them (y 242 to 366), and it was open from the roof to
  the ground.  New middle block `lid` (32 x 124 x 38) closes the roof part of it.  It carries its half of the box design,
  is pinned sideways into both shins with the standard pin (2 pin places each side) and goes on with the side walls like the
  backpack does.  Below the lid the slot is still open under the roof.  **The lid has no place on the armoured robot** (it is
  a loose piece, like the drawbar and kingpin).
* **Checks (all on the final model):** overlaps 0 in the trailer, the armoured form, armour against robot and trailer against
  truck; loose pieces 0; every trailer and armour step goes on; the trailer swings 60 degrees each way (as far as tried);
  largest block foot 138 mm.  Trailer 2.8 kg at 40 % fill (7.0 kg solid), 27 % on the drawbar; armoured 3.9 kg, tips back at 14 degrees.
  Pins: 111 in the trailer, 68 on the robot.

## Still open
* The slot below the lid (floor to under-roof) and the open underside; no home for the lid.
* Parking stand for the trailer nose; homes for drawbar, kingpin, ankle axles and lid when armoured.
* Armoured form still boxy: straight wing slabs, the chest hidden behind the vent and hip blocks, head small.
* Unused pin holes show on outside faces.  No test print; snap-grip forces not calculated.
