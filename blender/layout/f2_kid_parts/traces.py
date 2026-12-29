"""Traces of life in Theo's room, which was Nora's until March (lane D, traces). World metres, floor at 3.40. Method names: blender/assets/small/traces.py, class Sheet (z counts from the floor)."""
import hl
STARS = ("E", 9.05)          # wall and middle of the second bed place: Nora's stars are still there

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f2_kid", (9.55, 7.35, 3.40)); I = 0.0254
    # growth marks of the plush animals on the casing beside the door (9.805 to 9.894), written by Theo; the line is 2 mm over the lower border of the picture (24 mm high)
    s.case("pl_bear", "S", 9.850, 12 * I + 0.010); s.case("pl_rex", "S", 9.848, 9 * I + 0.010); s.case("pl_mop", "S", 9.852, 7 * I + 0.010)
    # stars that shine in the dark: a loose group, two of them came off
    w, u = STARS
    for c, a, z, r, k in (("star_l", -0.42, 1.93, 8, 1.0), ("star_m", -0.27, 2.06, -21, 1.0), ("star_m", -0.11, 1.84, 33, 0.95), ("star_l", 0.06, 2.12, -5, 0.96), ("star_ghost", 0.21, 1.91, 12, 0.95), ("star_m", 0.30, 2.17, 17, 1.05), ("star_l", 0.49, 1.99, 40, 1.0), ("star_m", 0.63, 1.79, -12, 0.9), ("star_ghost", -0.58, 2.09, 0, 0.62), ("star_gold", 0.13, 1.68, 24, 1.0)): s.wall(c, w, u + a, z, roll=r, s=k)
    # and on the ceiling, where one lies and looks up; the hook of her mobile
    for c, x, y, r, k in (("star_l", 11.02, 9.36, 25, 1.0), ("star_m", 11.31, 9.08, -14, 1.0), ("star_m", 11.44, 9.61, 50, 0.9), ("star_l", 11.62, 9.29, -33, 0.95), ("star_ghost", 11.20, 9.71, 9, 0.9)): s.ceil(c, x, y, roll=r, s=k)
    s.bit("hook", (11.24, 9.42, 6.14), (0, 0, -1), roll=35, j=1)
    # blue paint, put on by two people who were in a hurry: white beside the casings of door (outer edge x 9.894) and window (9.406), a rim around the switch (x 10.02)
    s.wall("cutin", "S", 9.9027, 1.62, roll=-90); s.wall("cutin", "N", 9.3988, 1.43, roll=-90, s=0.85, flip=True); s.wall("halo", "S", 10.02, 1.20, flip=True); s.wall("star_gold", "S", 10.0476, 1.236, roll=-20, s=0.66, out=0.0053)
    # rests of posters and drawings, one corner is still there
    s.wall("tape_a", "W", 8.905, 1.612, roll=41, s=0.9); s.wall("tape_b", "W", 9.392, 1.604, roll=-38); s.wall("rip", "W", 9.418, 1.137, roll=20, s=0.8); s.wall("masking", "W", 8.921, 1.121, roll=-33); s.wall("foam", "S", 11.42, 1.44, roll=7); s.wall("tape_c", "S", 11.80, 1.215, roll=-15)
    s.on_wall("tack", "S", 11.108, 1.572, roll=-24, scrap=True); s.wall("hole", "S", 11.337, 1.566, s=0.5); s.wall("beetle", "S", 11.61, 0.531, roll=7)
    # clips of the string of lights on the head casing of the window (2.355 to 2.455), one came off
    for x, r in ((9.66, 0), (10.21, 4), (10.98, -7)): s.on_wall("lclip", "N", x, 2.404, 0.022, r)
    s.wall("foam", "N", 10.59, 2.403, out=0.022, roll=3, s=0.55)
    # cars drive along the baseboard, shoes against the wall
    s.base("base_a", "S", 11.36, 0.052); s.wall("shoe_b", "S", 10.64, 0.31, roll=15); s.wall("shoe_a", "W", 6.95, 0.28, roll=-9, s=0.7); s.wall("mosq", "E", 8.02, 1.93, roll=33)
    s.case("st_fruit", "S", 9.841, 0.742, roll=-19); s.case("st_rest", "S", 9.862, 1.183, roll=22, s=0.8); s.case("st_tooth", "S", 9.852, 1.306, roll=13, s=0.92)
    s.plug("S", 10.953, roll=3); s.plug("W", 7.581, low=True, roll=-4); s.floor("lint", 8.55, 6.545, roll=10, s=0.8, lift=0.0010); s.floor("dent_oak", 10.41, 7.61, roll=33); s.floor("dent_oak", 9.36, 8.27, roll=-60, s=0.8)
    s.bit("bead", (11.713, 7.1302, 3.40), cell="sw_teal"); s.ceil("pop", 9.02, 10.92, roll=75)                 # joints of the floor at y 0.10 + 0.19 k
    s.place(ctx)
