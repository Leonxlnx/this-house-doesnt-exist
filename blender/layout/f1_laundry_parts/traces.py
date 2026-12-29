"""Traces of life in the laundry (lane D, traces). World metres. Method names: blender/assets/small/traces.py, class Sheet."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f1_laundry", (13.05, 1.75, 0.0))
    s.floor("lint", 12.47, 2.475, roll=-20, s=0.95, lift=0.0010); s.floor("lint", 13.63, 2.49, roll=65, s=0.6, lift=0.0010, flip=True)        # behind the door that always stands open
    s.caulk("N", 14.02, flip=True); s.caulk("E", 1.32, s=0.9)
    s.on_wall("nail", "N", 14.93, 1.655, tip=14); s.wall("hole", "N", 14.985, 1.612)                         # the calendar of last year
    s.base("shoe_b", "W", 1.98, 0.061, roll=12); s.wall("scuff_wall", "W", 1.62, 0.83, roll=1.5, s=0.9)      # laundry baskets
    s.wall("tape_a", "N", 13.71, 1.392, roll=9, s=0.8); s.wall("patch_white", "W", 0.62, 1.31, s=0.7, roll=88)
    # a shelf that carried too much: stud mark, two anchors that are not level, the third one took the plaster with it
    s.wall("pc_stud", "W", 1.318, 1.702, roll=2, s=0.9); s.on_wall("anchor", "W", 1.121, 1.621); s.on_wall("anchor", "W", 1.534, 1.613, cell="sw_blue"); s.wall("hole_chip", "W", 1.326, 1.619, roll=-20, s=1.15)
    s.ceil("pop", 14.32, 0.92, roll=10); s.ceil("seam", 13.12, 1.52, roll=90.6)
    s.place(ctx)
