"""Traces of life in the walk-in closet (lane D, traces). World metres. Method names: blender/assets/small/traces.py, class Sheet."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f2_closet", (2.45, 2.55, 3.40))
    # the rod of the people before: level line, stud marks, holes that nobody has filled because clothes hang in front of them
    s.wall("pc_level", "N", 2.62, 1.905, roll=-0.4); s.wall("pc_stud", "N", 2.455, 1.932, s=0.9); s.wall("hole", "N", 2.498, 1.878); s.wall("hole", "N", 2.671, 1.879, s=1.1); s.wall("hole_chip", "N", 2.742, 1.873, roll=-12)
    s.on_wall("screw", "N", 2.262, 1.886, L=0.005, roll=22, cell="sw_zinc"); s.on_wall("anchor", "N", 2.021, 1.881)
    s.wall("scuff_wall", "N", 2.30, 0.46, roll=2); s.base("base_a", "N", 2.88, 0.060); s.base("shoe_a", "E", 1.95, 0.063, roll=5, s=0.8)
    # behind the door, and in the corner beside the fitted case (its kick stands at x 0.60)
    s.floor("lint", 4.47, 3.065, roll=20, s=0.8, lift=0.0010); s.floor("lint", 0.675, 3.095, roll=140, s=0.6, lift=0.0010, flip=True)
    s.wall("patch_white", "N", 2.93, 1.33, roll=1.5, s=0.9); s.wall("star_ghost", "E", 2.63, 1.18, roll=14, s=0.7)
    s.ceil("pop", 3.43, 2.43, roll=-50); s.ceil("seam", 1.62, 1.92, roll=0.4, s=0.8)
    s.place(ctx)
