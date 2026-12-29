"""Traces of life in the garage (lane D, traces). World metres, floor at -0.40. Method names: blender/assets/small/traces.py, class Sheet (z of its wall methods counts from the floor)."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("garage", (20.10, 3.10, -0.40)); G = -0.40
    # wire of the opener: from the wall button (y 4.379, z 0.95, its right edge 4.414) round the switch above it, up the wall, along the ceiling in front of the lamp, down into the motor (x 19.45 to 19.75, front at y 4.54, z 2.54 to 2.695)
    x, c = 16.1018, 2.7482; s.cable([(x, 4.4080, 0.952), (x, 4.482, 0.957), (x, 4.476, 1.62), (x, 4.483, 2.40), (x, 4.478, c), (x + 0.012, 4.120, c), (17.30, 4.082, c), (18.60, 4.090, c), (19.41, 4.078, c), (19.485, 4.380, 2.7120), (19.505, 4.600, 2.6540)], 0.0015, "sw_white")
    for y, z in ((4.4785, 1.34), (4.4775, 1.93), (4.4822, 2.36)): s.on_wall("clip", "W", y, z - G, roll=90, r=0.0015, cell="sw_yellowed")
    for a, y in ((16.92, 4.0915), (18.37, 4.0890)): s.bit("clip", (a, y, 2.75), (0, 0, -1), up=(0, 1, 0), r=0.0015, cell="sw_yellowed")
    # cobweb in the south-east corner under the ceiling, two single threads, one across the lower corner of the window (opening from y 4.00, sill top 0.845)
    s.web((22.897, 1.303, 2.747), (-1, 0.02, -0.22), (-0.02, 1, -0.42), 0.29); s.web((16.103, 8.297, 2.744), (1, -0.05, -0.35), (0, -1, -0.30), 0.21); s.strand((22.898, 1.74, 2.56), (22.31, 1.302, 2.69), 0.03); s.strand((22.898, 1.95, 2.748), (22.898 - 0.36, 1.302, 2.47), 0.02)
    s.strand((22.915, 4.004, 1.46), (22.925, 4.262, 0.848), 0.012, w=0.004)
    # what every garage window has on its sill
    s.bit("fly", (22.904, 4.431, 0.8450), roll=40); s.bit("fly", (22.933, 4.482, 0.8450), roll=-118, k=0.88); s.bit("fly", (22.889, 5.083, 0.8450), roll=171, k=1.08); s.bit("lady", (22.921, 4.913, 0.8450), roll=70); s.face("wing", (22.912, 4.451, 0.8450), (0, 0, 1), 130, lift=0.0006)
    # Mark writes on the wall what the breaker says, and what the porch step needs; studs and level line just over the pegboard (upper edge 2.186 over the floor), as he hung it
    s.wall("pc_circuit", "E", 2.965, 0.795, roll=2); s.wall("pc_stud", "N", 18.690, 2.236); s.wall("pc_stud", "N", 19.104, 2.229, roll=-3, s=0.9); s.wall("pc_level", "N", 18.90, 2.216, roll=-0.3); s.wall("pc_sum", "N", 19.66, 1.552, roll=1.5)
    s.on_wall("nail", "N", 18.688, 2.318, L=0.024, tip=12); s.on_wall("nail", "N", 19.101, 2.341, L=0.019, tip=4, roll=25); s.on_wall("nail", "W", 6.62, 1.83, L=0.022); s.wall("hole", "N", 19.42, 1.81, s=1.2); s.wall("hole_chip", "W", 6.21, 1.66, s=1.2)
    s.on_wall("screw", "N", 19.404, 1.664, L=0.009); s.on_wall("screw", "N", 19.411, 1.402, L=0.004, roll=30); s.on_wall("screw", "W", 5.011, 1.952, L=0.012, roll=12); s.on_wall("tack", "W", 5.312, 1.633, roll=-9, scrap=True)
    # handlebars, pedals, ladder, car door; paint of the hall and of the study on the slab
    s.wall("scuff_wall", "N", 20.92, 0.86, roll=-3); s.wall("scuff_chair", "E", 5.62, 0.74, roll=5, flip=True); s.wall("scuff_wall", "W", 6.95, 0.42, roll=2, flip=True); s.wall("shoe_c", "E", 3.42, 0.21, roll=-8, s=1.2)
    # bicycles: tyres on the slab on the way in, one front wheel against the wall
    s.floor("tire", 18.63, 2.36, roll=83); s.floor("tire", 18.82, 3.48, roll=96, s=1.1, flip=True); s.floor("tire", 18.17, 6.63, roll=14, s=0.9); s.wall("tire", "N", 17.23, 0.47, roll=77, s=0.7)
    # the slab cracked at the corner of its joints (x 20.65, y 4.80) in the first winter, the drywall over the side door
    s.floor("crack", 20.95, 5.025, s=3); s.wall("crack", "N", 21.494 - 0.096, 2.274, flip=True); s.floor("spatter", 21.82, 7.46, roll=33); s.floor("spatter", 21.47, 7.71, roll=161, s=0.8, flip=True)
    s.ceil("pop", 17.42, 6.52, roll=90); s.ceil("pop", 21.93, 3.61, roll=300, s=1.1); s.ceil("seam", 19.92, 6.72, roll=0.5)
    s.place(ctx)          # the burn mark on the workbench belongs to the bench itself (blender/assets/garage/workbench.py)
