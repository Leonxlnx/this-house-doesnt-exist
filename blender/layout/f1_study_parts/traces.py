"""Traces of life in the study (lane D, traces). World metres. Method names: blender/assets/small/traces.py, class Sheet."""
import math
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f1_study", (2.75, 3.55, 0.0)); RUG = dict(at=(2.30, 2.28), thick=0.006, turn=90)
    # beside the poster (y 0.97 to 1.47): one shelf less, painted over with the rest of another can, Sage 214 as well
    s.wall("patch_sage", "E", 0.660, 1.560, roll=-1.0); s.wall("fill_b", "E", 1.548, 1.902, roll=20)
    # they painted the room themselves in March 2024. White beside the casings of door (outer edge y 3.694) and south window (x 1.256), green on the casing of the west window (from y 1.556),
    # a rim around the switch (y 3.80), and a strip of tape on the head casing (2.455 to 2.555, 22 mm thick) that nobody has seen since
    s.wall("cutin", "E", 3.7027, 1.34, roll=-90); s.wall("cutin", "S", 1.2492, 1.72, roll=90, s=0.8, flip=True); s.case("cutsage", "W", 1.5605, 1.18, roll=90); s.wall("halo", "E", 3.80, 1.20)
    s.wall("painter", "W", 1.648, 2.503, roll=87, s=0.92, out=0.022)
    # a picture hung over the piano corner for years
    s.wall("sunframe", "S", 0.720, 1.640, roll=0.7, s=0.86); s.wall("hole", "S", 0.716, 1.806)
    # pencil line of the level over the lake print (its upper edge is at 2.035)
    s.wall("pc_level", "W", 0.930, 2.0465, roll=0.25)
    # dead fly on the sill of the west window (top z 0.695, x 0.035 to 0.145), one wing of another one; a lady beetle on the south sill
    s.bit("fly", (0.094, 2.066, 0.6950), roll=117); s.face("wing", (0.118, 2.131, 0.6950), (0, 0, 1), 40, lift=0.0006); s.bit("lady", (2.934, 0.081, 0.6950), roll=-70)
    # the armchair stood more in the room: its four feet in the rug; the bench of the piano on the west edge
    for i, k in enumerate((0.72, 0.62, 0.70, 0.56)): a = 97 + 90 * i; s.rug("dent_round", 1.55 + 0.396 * math.cos(math.radians(a)), 2.72 + 0.396 * math.sin(math.radians(a)), roll=70 * i, s=k, **RUG)
    s.rug("dent_round", 1.392, 1.475, s=0.5, **RUG); s.rug("dent_round", 1.406, 1.768, s=0.55, roll=80, **RUG)
    # a pupil who waited: gold star at the height of a child on the casing of the door (1.906 to 1.995)
    s.case("star_gold", "E", 1.948, 0.782, roll=16); s.base("shoe_c", "W", 1.89, 0.060, s=0.85)
    s.wall("pop", "E", 2.72, 2.52, roll=-20); s.ceil("pop", 2.31, 3.02, roll=160); s.ceil("seam", 2.36, 1.62, roll=0.6)
    s.place(ctx)
    ctx.place("small/traces", at=(1.412, 1.148, 0.0005), rot=75, id="felt_pad_study", params={"kind": "felt"})
