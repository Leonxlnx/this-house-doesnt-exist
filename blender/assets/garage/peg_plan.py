"""The pegboard over the workbench: which tool hangs where. Pure Python (no bpy): pegboard.py draws the hooks from this table, blender/layout/garage.py hangs the tools on them.
Check the table without Blender: python blender/assets/garage/peg_plan.py

Board: 88 x 40 holes, one inch apart, 2.235 x 1.016 m. Coordinates: x and z from the middle of the board; every place is snapped to a hole."""
P = 0.0254; NX, NZ = 88, 40; W, H = NX * P, NZ * P
FACE = 0.024                                            # the face stands 24 mm in front of the wall (19 mm battens, 5 mm board)
WIRE = 0.0026                                           # radius of a hook wire

def hole(x, z):
    """Centre of the nearest hole."""
    i = min(max(round((x + W / 2) / P - 0.5), 0), NX - 1); j = min(max(round((z + H / 2) / P - 0.5), 0), NZ - 1); return (i + 0.5) * P - W / 2, (j + 0.5) * P - H / 2

# id, kind of garage/peg_tools, parameters, x, z, hook (one, two = a pair 2 holes apart, ring), reach of the hook, room the thing takes: left, right, up, down
PLAN = [
    ("saw",         "handsaw",      {},           -1.010,  0.325, "one", 0.050, (0.085, 0.085, 0.045, 0.600)),
    ("hacksaw",     "hacksaw",      {},           -0.685,  0.330, "one", 0.050, (0.215, 0.205, 0.022, 0.160)),
    ("coping_saw",  "coping_saw",   {},           -0.830,  0.060, "one", 0.045, (0.070, 0.070, 0.015, 0.300)),
    ("wrench_a",    "combination",  {"n": 0},     -0.700,  0.035, "one", 0.045, (0.013, 0.013, 0.010, 0.135)),
    ("wrench_b",    "combination",  {"n": 1},     -0.655,  0.035, "one", 0.045, (0.014, 0.014, 0.010, 0.150)),
    ("wrench_c",    "combination",  {"n": 2},     -0.604,  0.035, "one", 0.045, (0.015, 0.015, 0.011, 0.165)),
    ("wrench_e",    "combination",  {"n": 4},     -0.502,  0.035, "one", 0.045, (0.017, 0.017, 0.012, 0.200)),
    ("wrench_f",    "combination",  {"n": 5},     -0.451,  0.035, "one", 0.045, (0.019, 0.019, 0.013, 0.230)),
    ("adjustable",  "adjustable",   {},           -0.385,  0.020, "one", 0.045, (0.030, 0.030, 0.012, 0.215)),
    ("pipe_wrench", "pipe_wrench",  {},           -0.410,  0.420, "one", 0.050, (0.045, 0.050, 0.015, 0.365)),
    ("channel",     "channel",      {},           -0.270,  0.330, "one", 0.045, (0.050, 0.050, 0.060, 0.200)),
    ("pliers",      "pliers",       {"n": 0},     -0.165,  0.330, "one", 0.045, (0.045, 0.045, 0.055, 0.130)),
    ("needle",      "pliers",       {"n": 1},     -0.070,  0.330, "one", 0.045, (0.042, 0.042, 0.078, 0.130)),
    ("snips",       "snips",        {},            0.030,  0.330, "one", 0.045, (0.050, 0.050, 0.085, 0.175)),
    ("driver_a",    "screwdriver",  {"n": 0},     -0.270,  0.010, "ring", 0.030, (0.019, 0.019, 0.102, 0.118)),
    ("driver_b",    "screwdriver",  {"n": 1},     -0.219,  0.010, "ring", 0.030, (0.019, 0.019, 0.102, 0.128)),
    ("driver_c",    "screwdriver",  {"n": 2},     -0.168,  0.010, "ring", 0.030, (0.019, 0.019, 0.058, 0.032)),
    ("chisel_a",    "chisel",       {"n": 0},     -0.092,  0.010, "ring", 0.030, (0.018, 0.018, 0.110, 0.136)),
    ("chisel_b",    "chisel",       {"n": 1},     -0.041,  0.010, "ring", 0.030, (0.018, 0.018, 0.110, 0.136)),
    ("file_a",      "file",         {"n": 0},      0.035,  0.010, "ring", 0.030, (0.018, 0.018, 0.114, 0.230)),
    ("file_b",      "file",         {"n": 1},      0.086,  0.010, "ring", 0.030, (0.018, 0.018, 0.114, 0.180)),
    ("clamp_a",     "c_clamp",      {"n": 0},      0.165,  0.330, "one", 0.045, (0.060, 0.060, 0.090, 0.110)),
    ("clamp_b",     "c_clamp",      {"n": 1},      0.310,  0.330, "one", 0.045, (0.075, 0.075, 0.110, 0.140)),
    ("bar_a",       "bar_clamp",    {"n": 0},      0.440,  0.420, "one", 0.045, (0.030, 0.090, 0.025, 0.470)),
    ("bar_b",       "bar_clamp",    {"n": 1},      0.565,  0.420, "one", 0.045, (0.030, 0.090, 0.025, 0.470)),
    ("spring_a",    "spring_clamp", {"n": 0},      0.715,  0.330, "one", 0.050, (0.036, 0.036, 0.012, 0.152)),
    ("spring_b",    "spring_clamp", {"n": 1},      0.795,  0.330, "one", 0.050, (0.036, 0.036, 0.012, 0.152)),
    ("pry_bar",     "pry_bar",      {},            0.180,  0.020, "one", 0.050, (0.028, 0.028, 0.040, 0.360)),
    ("putty",       "putty_knife",  {},            0.260,  0.060, "one", 0.045, (0.042, 0.042, 0.012, 0.200)),
    ("scraper",     "scraper",      {},            0.350,  0.060, "one", 0.045, (0.036, 0.036, 0.012, 0.250)),
    ("wire_brush",  "wire_brush",   {},            0.425, -0.090, "one", 0.050, (0.028, 0.028, 0.014, 0.270)),
    ("chalk",       "chalk_line",   {},            0.510, -0.090, "one", 0.050, (0.040, 0.040, 0.030, 0.150)),
    ("staple_gun",  "staple_gun",   {},            0.760,  0.110, "one", 0.050, (0.090, 0.090, 0.050, 0.140)),
    ("caulk_gun",   "caulk_gun",    {},            0.640, -0.100, "one", 0.060, (0.050, 0.150, 0.012, 0.430)),
    ("square",      "combo_square", {},           -0.560, -0.180, "one", 0.045, (0.060, 0.060, 0.015, 0.300)),
    ("ear_muffs",   "ear_muffs",    {},            0.965,  0.070, "one", 0.090, (0.090, 0.090, 0.012, 0.180)),
    ("cord",        "jumper_cable", {},            0.950, -0.175, "one", 0.090, (0.150, 0.150, 0.040, 0.360)),
    ("peen",        "peen_hammer",  {},            1.056,  0.390, "two", 0.060, (0.060, 0.060, 0.040, 0.310)),
    ("tape_roll",   "tape_roll",    {},           -0.700, -0.200, "one", 0.050, (0.056, 0.056, 0.024, 0.100)),
    ("funnel",      "funnel",       {},           -0.445, -0.240, "one", 0.060, (0.070, 0.070, 0.015, 0.230)),
]
# outlines without a tool: hammer (its hook pair is empty), level (two empty hooks), speed square. cell, x, z of the middle, turn about the normal; room
OUTLINES = [("out_hammer", 0.920, 0.330, 90, (0.075, 0.075, 0.170, 0.170)), ("out_level", -0.780, 0.455, 0, (0.312, 0.312, 0.036, 0.036)), ("out_square", -0.260, -0.330, 0, (0.102, 0.102, 0.102, 0.102))]
EMPTY = [("two", 0.920, 0.385, 0.055), ("one", -0.995, 0.425, 0.040), ("one", -0.565, 0.425, 0.040), ("one", -0.553, 0.035, 0.045), ("one", -0.250, -0.255, 0.040), ("one", 0.080, -0.400, 0.045), ("ring", 0.137, 0.010, 0.030)]          # hooks that carry nothing now

if __name__ == "__main__":
    R = [(n, x - l, x + r, z - d, z + u) for n, _k, _p, x0, z0, _h, _L, (l, r, u, d) in PLAN for x, z in [hole(x0, z0)]] + [(n, x - l, x + r, z - d, z + u) for n, x, z, _t, (l, r, u, d) in OUTLINES]
    for i, a in enumerate(R):
        if a[1] < -W / 2 or a[2] > W / 2 or a[3] < -H / 2 - 0.05 or a[4] > H / 2 + 0.03: print("over the edge:", a)
        for b in R[i + 1:]:
            if min(a[2], b[2]) - max(a[1], b[1]) > 0.004 and min(a[4], b[4]) - max(a[3], b[3]) > 0.004: print("too close:", a[0], b[0], [round(v, 3) for v in a[1:]], [round(v, 3) for v in b[1:]])
    print(len(PLAN), "tools,", len(R), "places")
