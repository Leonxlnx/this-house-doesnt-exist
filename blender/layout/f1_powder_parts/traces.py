"""Traces of life in the powder room (lane D, traces). World metres. Method names: blender/assets/small/traces.py, class Sheet."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f1_powder", (10.55, 1.75, 0.0))
    s.wall("crack", "N", 11.100, 2.274)                                                                   # out of the upper corner of the door casing (11.004, 2.205)
    s.on_wall("anchor", "W", 1.612, 1.262, roll=15); s.wall("hole_chip", "W", 1.690, 1.257, roll=8); s.wall("fill_a", "W", 1.652, 1.366, roll=70)        # the towel ring was here until it came off, for the second time
    s.caulk("W", 1.92); s.base("shoe_b", "W", 1.55, 0.058, roll=-8)
    s.wall("tape_c", "N", 9.71, 1.548, roll=-7); s.case("run", "N", 10.049, 1.02, s=0.8)            # door 10.10, casing 10.006 to 10.095
    s.ceil("pop", 10.96, 1.93, roll=80)
    s.place(ctx)
