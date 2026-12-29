"""Traces of life in the game room under the roof (lane D, traces). World metres, floor at 6.49. Method names: blender/assets/small/traces.py, class Sheet (z counts from the floor)."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f3_loft", (3.40, 4.70, 6.49))
    # blue chalk of the cues, a cue that went too far back, and who has won how often. Mom leads
    s.wall("chalk", "W", 3.62, 1.03, roll=12); s.wall("chalk", "W", 3.84, 1.31, roll=-40, s=0.7, flip=True); s.wall("chalk", "N", 6.22, 0.88, roll=70, s=0.9); s.wall("dent_lever", "W", 3.71, 0.945, roll=80, s=0.55); s.wall("dent_lever", "N", 5.94, 0.905, roll=15, s=0.6)
    s.wall("tally", "W", 8.020, 1.300, roll=1.5)          # under the page with the high scores; the doors of the dart board cover y 3.08 to 4.30
    s.wall("scuff_chair", "N", 8.42, 0.72, roll=3); s.wall("scuff_wall", "S", 4.32, 0.55, roll=-2, flip=True); s.base("shoe_c", "N", 9.62, 0.064, roll=-3, s=0.9)
    # hair crack where the knee wall (1.277 high) meets the slope, tape rests of a birthday, a nail for the high score
    s.wall("caulk", "N", 4.62, 1.2690); s.wall("caulk", "N", 9.88, 1.2690, flip=True); s.wall("tape_a", "S", 5.72, 1.118, roll=17, s=0.8); s.wall("tape_c", "S", 6.44, 1.126, roll=-24); s.on_wall("nail", "W", 8.02, 1.62, tip=7); s.wall("hole", "W", 8.074, 1.588)
    s.web((0.103, 9.737, 6.49 + 1.262), (1, -0.02, -0.12), (0.02, -1, 0.42), 0.24); s.strand((0.102, 9.42, 7.72), (0.62, 9.738, 7.61), 0.02)
    # a dart board hung on the east wall for one winter: a nail, holes around it
    s.on_wall("nail", "E", 8.420, 1.872, L=0.020, tip=9); s.wall("pricks", "E", 8.370, 1.584, roll=10, s=1.6); s.wall("pricks", "E", 8.530, 1.411, roll=140, s=1.1, flip=True)          # between the two pictures, right of the film screen
    # the satellite dish of the people before: plate, black line along the baseboard (top 0.140, 4.2 mm deep), cut off, the end sticks out
    y = 9.7364; s.on_wall("plate", "N", 11.62, 0.420, coax=True, roll=1.2); s.cable([(11.6204, 9.7262, 6.9098), (11.6204, 9.7060, 6.9050), (11.618, 9.7080, 6.8450), (11.600, y, 6.7100), (11.585, y, 6.6338), (10.52, y, 6.6338), (10.40, 9.7290, 6.6330), (10.352, 9.7100, 6.6020)], 0.0034, "sw_black", (11.31, 10.74), "N", "sw_yellowed")
    # what comes in under the roof in October and dies at the window (sill top 7.245, x 0.035 to 0.145)
    for x, y, r in ((0.091, 6.713, 30), (0.073, 6.781, -80), (0.108, 6.744, 160), (0.084, 4.862, 200)): s.bit("lady", (x, y, 7.2450), roll=r)
    s.bit("fly", (0.099, 5.223, 7.2450), roll=64)
    s.floor("lint", 0.19, 2.15, roll=35, lift=0.0010); s.floor("spatter", 11.92, 8.92, roll=12, s=0.5)
    s.floor("dent_oak", 8.93, 5.32, roll=40, s=1.1); s.floor("dent_oak", 8.72, 5.11, roll=-20); s.floor("dent_oak", 4.63, 6.92, roll=100, s=0.8, flip=True)          # billiard balls
    s.ceil("pop", 3.31, 5.13, roll=50); s.ceil("pop", 9.88, 6.42, roll=170); s.ceil("seam", 5.32, 5.92, roll=0.3)
    s.place(ctx)
