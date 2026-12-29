"""Traces of life in the primary bedroom (lane D, traces). World metres. Method names: blender/assets/small/traces.py, class Sheet."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f2_primary", (4.75, 7.05, 3.40)); RUG = dict(at=(3.22, 9.45), thick=0.009)
    # the bedroom door hangs 24 mm beside the east wall: before it got its stop the end of the lever (0.587 from the hinge pin at y 6.465, 0.94 high) hit the plaster; what the broom never finds behind it
    s.wall("dent_lever", "E", 7.053, 0.940, roll=-6); s.floor("lint", 5.478, 6.560, roll=15, lift=0.0010)
    # mirror over the dresser (x 1.02, 0.85 wide): the first try was too far left
    s.wall("fill_a", "S", 1.592, 1.695, roll=30); s.wall("fill_b", "S", 1.634, 1.702)
    # feet of the bench before the bed was moved, a chair by the window side
    s.rug("dent_round", 2.622, 8.894, s=0.9, **RUG); s.rug("dent_round", 2.640, 9.982, s=0.8, roll=50, **RUG); s.rug("dent_round", 2.246, 9.021, s=0.7, roll=130, **RUG)
    s.wall("sunframe", "W", 7.15, 1.52, roll=-0.6, s=0.8); s.on_wall("nail", "W", 7.147, 1.688, L=0.009, tip=11, cell="sw_brass"); s.wall("scuff_wall", "S", 3.72, 0.44, roll=-1.5, s=0.85, flip=True)
    # brackets of the first curtain rod over the west window (8.10 to 10.10): one anchor, one filled hole. Nobody looks up there
    s.on_wall("anchor", "W", 7.948, 2.471); s.on_wall("anchor", "W", 7.951, 2.418, cell="sw_blue"); s.wall("fill_b", "W", 10.247, 2.463, roll=50); s.wall("fill_b", "W", 10.243, 2.411, roll=-20, s=0.8)
    # half past two at night, over his side of the bed; a lady beetle on the west sill (top 4.045)
    s.wall("mosq", "E", 8.66, 1.79, roll=18); s.bit("lady", (0.082, 9.713, 4.0450), roll=-150)
    s.caulk("S", 3.92, s=0.95); s.case("run", "S", 4.701, 1.37)                                              # casing of the door 4.656 to 4.745
    s.ceil("seam", 2.46, 8.57, roll=90.4); s.ceil("pop", 4.93, 7.16, roll=-30); s.ceil("pop", 1.92, 11.02, roll=110, s=0.85)
    s.place(ctx)
