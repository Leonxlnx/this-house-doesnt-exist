"""Rotary wall dimmer in a screwless plate, 74 x 118 mm like the switches of the shell. Origin: wall plane, middle of the plate; front faces -Y.
Param group = light group it dims. Behaviour `dimmer`: turning dims, a click switches off and brings the level back."""
import math
import hl
from living_common import join_at
import lean
META = {"id": "dimmer", "size": [0.074, 0.030, 0.118], "room": "f1_dining"}

@lean.on
def build(ctx, seed=0, group="f1_dining_accent", name="light dimmer"):
    root = ctx.root("dimmer"); white, dark = ctx.mat("liv_plastic_white"), ctx.mat("liv_plastic_grey"); face = lambda w, h, r: hl.rounded_rect(w, h, r, 5)
    P = [hl.extrude("plate", face(0.0745, 0.1175, 0.0045), 0.0056, (0, -0.0001, 0), white, None, 0.0018, 3, (90, 0, 0)), hl.extrude("insert", face(0.0336, 0.0672, 0.0020), 0.0012, (0, -0.0054, 0), white, None, 0.0005, 2, (90, 0, 0)),
         hl.lathe("collar", [(0.0125, 0.0), (0.0165, 0.0), (0.0165, 0.0010), (0.0150, 0.0016), (0.0125, 0.0016)], (0, -0.0066, 0), dark, None, 40, axis="y")]
    join_at(P, "dimmer_plate", root)
    prof = [(0, 0.0162), (0.0118, 0.0162), (0.0136, 0.0150), (0.0142, 0.0132), (0.0152, 0.0016), (0.0140, 0.0004), (0, 0.0004)][::-1]; knob = [hl.lathe("knob_body", prof, (0, 0, 0), white, None, 48, axis="y")]
    for i in range(24): a = 2 * math.pi * i / 24; knob.append(hl.box("rib", (0.0011, 0.0125, 0.0011), (0.01485 * math.cos(a), -0.0078, 0.01485 * math.sin(a)), white, None, 0.0004, 1, (0, -math.degrees(a), 0)))
    knob.append(hl.box("mark", (0.0012, 0.0004, 0.0052), (0, -0.0163, 0.0084), dark, None, 0.0001, 1)); k = join_at(knob, "dimmer_knob", root, (0, -0.0068, 0), rot=(0, -135, 0))
    ctx.hs(k, {"joint": "rotary", "axis": "y", "min": 0, "max": 270, "name": name, "feel": "knob"}); ctx.col(k, (0.030, 0.016, 0.030), (0, -0.008, 0)); ctx.col(root, (0.0745, 0.006, 0.1175), (0, -0.003, 0))
    ctx.hs(root, {"behavior": "dimmer", "group": group, "name": name}); return root
