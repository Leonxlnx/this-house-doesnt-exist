"""Traces of life in the primary bath (lane D, traces). World metres. Method names: blender/assets/small/traces.py, class Sheet."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f2_primary_bath", (2.95, 5.45, 3.40))
    s.wall("crack", "N", 1.806, 2.267, flip=True, s=0.9)                                                   # upper left corner of the door casing (1.894, 2.205)
    s.on_wall("anchor", "N", 3.262, 1.552, cell="sw_white", roll=20); s.wall("fill_b", "N", 3.334, 1.549, roll=25)          # ring for a towel, now it hangs somewhere else
    s.caulk("N", 3.62, s=0.9, flip=True); s.wall("tape_c", "W", 5.62, 1.41, roll=12)
    s.on_wall("hook", "N", 3.872, 1.722, roll=-5); s.case("run", "N", 1.951, 0.74, s=0.9)                 # casing 1.906 to 1.995
    s.bit("lady", (0.079, 5.218, 4.3950), roll=95)                                                          # west sill, top at 4.35 + 0.045
    s.ceil("pop", 3.18, 5.93, roll=60); s.ceil("seam", 1.43, 4.72, roll=0.5, flip=True)
    s.place(ctx)
