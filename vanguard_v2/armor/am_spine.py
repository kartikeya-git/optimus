"""
SUPERSEDED by am_panels.py: the model no longer imports this file (round 3 copy: ../archive_walls_v1/).

TRAILER-ONLY structure round the two boots.  Frame: TRAILER (truck) frame.

spine    fills the gap between the boots: their backbone, the rear half's whole roof and the lit tail column.  Two square
         dowels into each boot, one into the foot of the backpack.  (The outer sides are am_walls.)

Not worn in the armoured form.
"""
import numpy as np

from am_base import kit, solid, ybox

# (name, |x| of the face between spine pad and boot, trailer y, trailer z)
SPINE_SEAMS = (("spine_knee", 16.4, 512.0, 116.0), ("spine_brace", 20.3, 639.0, 116.0))
PACK_SEAM = (0.0, 473.2, 204.0)

HALF = 15.8
TAIL = 27.4                                    # the tail column fills the gap between the two soles


def spine():
    """[(name, colour, solid)]"""
    out = []
    shell = ybox(-HALF, HALF, 481.0, 668.0, 96.0, 212.4, 3.0) - ybox(-HALF + 3.0, HALF - 3.0, 484.0, 665.0, 80.0, 209.2)
    for k in range(5):                                                      # flank windows (the boots cover them)
        y = 524.0 + 21.0 * k
        if y + 14.0 < 628.0:
            shell = shell - ybox(-40.0, 40.0, y, y + 14.0, 144.0, 196.0, 1.5)
    # the neck that reaches under the backpack
    neck = ybox(-9.0, 9.0, PACK_SEAM[1], 482.0, 197.0, 212.4, 1.5)
    pads = None
    for _, face, y, z in SPINE_SEAMS:
        for s in (1.0, -1.0):
            pad = ybox(s * (HALF - 7.0), s * face, y - 6.0, y + 6.0, z - 6.0, z + 6.0, 0.8) \
                + ybox(s * (HALF - 7.0), s * (HALF - 1.0), y - 6.0, y + 6.0, z - 6.0, 212.0, 0.8)    # web up to the deck
            pads = pad if pads is None else pads + pad
    ribs = ybox(-HALF + 1.0, HALF - 1.0, 505.0, 508.0, 196.0, 210.0) + ybox(-HALF + 1.0, HALF - 1.0, 640.0, 643.0, 196.0, 210.0)
    out.append(("spine_body", "G", solid(shell + neck + pads + ribs, 8.0)))

    # ---- the rear roof: full width, out to the lips of the two side walls
    deck = ybox(-14.0, 14.0, 488.0, 662.0, 212.0, 222.0, 2.2)                     # the centre ridge, on the spine
    sheet = ybox(-103.6, 103.6, 482.0, 668.0, 218.2, 220.6, 0.6)
    for s_ in (1.0, -1.0):
        for k in range(5):                                                        # louvres right through, near the front
            sheet = sheet - ybox(s_ * 30.0, s_ * 86.0, 494.0 + 9.0 * k, 498.4 + 9.0 * k, 210.0, 230.0)
        for k in range(3):                                                        # long slots beside the ridge
            sheet = sheet - ybox(s_ * (19.0 + 7.0 * k), s_ * (22.4 + 7.0 * k), 604.0, 656.0, 210.0, 230.0)
    stiff = None
    for y in (484.0, 541.0, 600.0, 664.0):                                        # ribs underneath
        r = ybox(-103.0, 103.0, y - 1.2, y + 1.2, 214.6, 218.6)
        stiff = r if stiff is None else stiff + r
    for x in (-101.6, -60.0, 60.0, 101.6):
        stiff = stiff + ybox(x - 1.2, x + 1.2, 484.0, 664.0, 214.6, 218.6)
    for k in range(4):
        deck = deck - ybox(-9.0, 9.0, 500.0 + 9.0 * k, 505.0 + 9.0 * k, 218.6, 226.0)
    for s_ in (1.0, -1.0):
        deck = deck - ybox(s_ * 9.0, s_ * 11.0, 545.0, 612.0, 219.8, 226.0)
    deck = deck - ybox(-7.4, 7.4, 620.0, 650.0, 220.2, 226.0) - ybox(-7.4, 7.4, 545.0, 612.0, 220.6, 226.0)
    out.append(("spine_deck", "W", solid(deck + sheet + stiff - shell, 8.0)))
    out.append(("spine_hatch", "G", ybox(-6.8, 6.8, 620.6, 649.4, 219.9, 222.4, 0.8)))
    for k in range(3):
        out.append((f"spine_deck_bar{k}", "G", ybox(-6.8, 6.8, 549.0 + 22.0 * k, 563.0 + 22.0 * k, 220.3, 222.2, 0.5)))
    for s_, tag in ((1.0, "R"), (-1.0, "L")):                                     # raised armour panels on the roof
        panel = ybox(s_ * 40.0, s_ * 94.0, 546.0, 596.0, 220.4, 222.2, 0.8)
        for k in range(3):
            panel = panel - ybox(s_ * (48.0 + 15.0 * k), s_ * (54.0 + 15.0 * k), 553.0, 589.0, 221.2, 226.0)
        out.append((f"roof_panel_{tag}", "G", panel))
        rear = kit.prism_z([(s_ * 52.0, 606.0), (s_ * 96.0, 606.0), (s_ * 96.0, 660.0), (s_ * 66.0, 660.0),
                            (s_ * 52.0, 646.0)], 220.4, 222.0)
        rear = rear - ybox(s_ * 66.0, s_ * 86.0, 618.0, 622.0, 221.0, 226.0) - ybox(s_ * 66.0, s_ * 86.0, 628.0, 632.0, 221.0, 226.0)
        out.append((f"roof_plate_{tag}", "W", rear))
        out.append((f"roof_edge_{tag}", "G", ybox(s_ * 97.0, s_ * 101.0, 486.0, 664.0, 220.4, 222.0, 0.4)))
    # ---- the tail column between the two soles: stepped, with a lamp ladder
    tail = ybox(-TAIL, TAIL, 668.5, 700.0, 108.0, 212.0, 3.0) - ybox(-TAIL + 3.0, TAIL - 3.0, 662.0, 695.0, 112.0, 208.0)
    tail = tail + ybox(-HALF, HALF, 664.0, 670.0, 108.0, 212.0)
    nose = ybox(-19.0, 19.0, 698.0, 712.0, 132.0, 196.0, 2.4)
    for k in range(5):
        nose = nose - ybox(-13.0, 13.0, 708.8, 716.0, 138.0 + 11.0 * k, 144.0 + 11.0 * k)
        out.append((f"tail_lamp{k}", "K", ybox(-12.6, 12.6, 708.4, 710.6, 138.4 + 11.0 * k, 143.6 + 11.0 * k, 0.3)))
    out.append(("tail_column", "W", solid(tail + nose, 8.0)))
    bumper = ybox(-TAIL, TAIL, 690.0, 706.0, 94.0, 110.0, 2.4)
    for s in (1.0, -1.0):
        bumper = bumper - ybox(s * 11.0, s * 22.0, 702.0, 710.0, 98.0, 105.0)
    out.append(("tail_bumper", "G", solid(bumper - tail, 8.0)))
    return out
