"""Front-load washer, 27 inch, 4.5 cu ft, Halvorn. Origin: middle of the footprint on the floor, front -Y, top at 0.985. Door hinged on the left (0..114 degrees).
Parts for the behaviour: door, drum (rotary, driven), drawer, knob_cycle, btn_power, btn_start, display. Opens by hand too: pump filter door. gap = distance from the back sheet to the wall (hoses)."""
import sys, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm
META = {"id": "washer", "size": [0.686, 0.80, 0.985], "room": "f1_laundry"}

def build(ctx, seed=0, gap=0.10): return lm.front_loader(ctx, "washer", gap)
