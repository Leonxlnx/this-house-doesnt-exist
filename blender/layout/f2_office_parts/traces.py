"""Traces of life in the office (lane D, traces). World metres, floor at 3.40. Method names: blender/assets/small/traces.py, class Sheet (z counts from the floor)."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f2_office", (11.05, 3.55, 3.40))
    # network cable to the game room: wall box beside the outlet (y 3.466), clips on the baseboard, cable cover in the north-west corner up to the ceiling (2.74 over the floor, this room has no crown moulding)
    x, z = 9.4629, 3.40 + 0.1429; s.on_wall("raceway", "W", 4.712, 0.200, L=2.5395)
    s.cable([(x, 4.712, 3.625), (x, 4.712, z), (x, 4.22, z), (x + 0.0075, 4.02, z - 0.0035), (x, 3.84, z), (x, 3.602, z), (x, 3.602, 3.690)], 0.0026, "sw_blue", (4.47, 4.27, 3.70), "W"); s.on_wall("box", "W", 3.602, 0.300, size=[0.048, 0.048, 0.021], cell="sw_white", roll=-1)
    # the whiteboard hung 40 cm lower before Mark noticed how tall he is
    s.wall("pc_level", "S", 12.62, 1.215, roll=0.3); s.on_wall("anchor", "S", 12.744, 1.212, cell="sw_blue"); s.wall("fill_b", "S", 12.503, 1.216, roll=15); s.wall("pc_stud", "S", 12.72, 1.243, s=0.8)
    # chair wheels, bag; dumbbells that were put down too fast in the gym corner
    s.floor("drag", 12.32, 2.28, roll=31); s.wall("scuff_wall", "E", 3.05, 0.38, roll=-6); s.wall("scuff_chair", "N", 12.38, 0.81, roll=2, s=0.7)
    for x, y, r, k in ((14.93, 1.22, 20, 1.2), (15.12, 1.41, -48, 1.0), (14.71, 1.05, 110, 0.8), (15.17, 1.12, 5, 1.25)): s.floor("dent_oak", x, y, roll=r, s=k, flip=k > 1.1)
    # the plan of the bridge hung here for two years, pinned again and again
    s.wall("pricks", "N", 13.17, 1.782, roll=70, s=0.9); s.wall("pricks", "N", 13.83, 1.774, roll=200, s=0.75, flip=True); s.on_wall("tack", "N", 13.181, 1.093, roll=-15, scrap=True); s.wall("patch_white", "N", 13.42, 1.42, roll=1, s=0.8); s.wall("masking", "N", 14.02, 1.36, roll=-17, s=0.8)
    s.on_wall("plate", "E", 3.566, 0.398, roll=0.7)                                                          # blind plate of a telephone that nobody ordered, beside the outlet (y 3.813)
    s.bit("lady", (11.423, 0.086, 4.1950), roll=80); s.bit("fly", (14.262, 0.079, 4.1950), roll=-35, k=0.95)   # south sills, top at 4.15 + 0.045
    s.wall("crack", "N", 11.802, 2.274); s.ceil("pop", 13.43, 2.49, roll=140); s.ceil("seam", 11.63, 2.47, roll=89.4); s.ceil("pop", 10.02, 1.93, roll=0, s=0.9)
    s.place(ctx)
