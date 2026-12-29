"""Dryer that matches the washer, Halvorn. Origin: middle of the footprint on the floor, front -Y, top at 0.985. Door 0..114 degrees, hinged on the right as it is sold; hand="left": changed over, for a dryer that stands left of its washer (else both doors swing into each other).
Parts for the behaviour: door, drum (rotary, driven), knob_cycle, btn_power, btn_start, display, lint (slides up out of the lower lip of the opening). gap = distance from the back sheet to the wall (exhaust pipe)."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm
META = {"id": "dryer", "size": [0.686, 0.80, 0.985], "room": "f1_laundry"}

def build(ctx, seed=0, gap=0.10, hand="right"): return lm.front_loader(ctx, "dryer", gap, hand)
