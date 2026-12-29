"""Traces of life in the foyer and on the stairs (lane D, traces). World metres. Method names: blender/assets/small/traces.py, class Sheet."""
import hl

def place(ctx):
    s = hl.load_asset("small/traces").Sheet("f1_foyer", (6.80, 1.70, 0.0))
    # water ring of the vase, console at (4.839, 1.33) turned by 90 degrees, its top at 0.78
    s.face("ring", (4.936, 1.537, 0.7800), (0, 0, 1), 34)
    # rubber of shoes on the risers. Lower flight: riser k stands at y 4.40 - k * 0.26667; upper flight: at y 2.00 + k * 0.267, it looks the other way (stairs.py, Flight). Both start at z k * 0.178947, 0.134 of a riser is free
    H = 0.178947; A = lambda cell, k, x, up, **q: s.face(cell, (x, 4.40 - k * 0.266667, k * H + up), (0, 1, 0), **q); B = lambda cell, k, x, up, **q: s.face(cell, (x, 2.00 + k * 0.267, 1.78947 + k * H + up), (0, -1, 0), **q)
    A("shoe_a", 1, 7.74, 0.071, roll=5); A("shoe_c", 2, 7.43, 0.058, roll=-3, flip=True, s=0.9); A("shoe_b", 4, 7.58, 0.066, roll=-22, flip=True, s=1.15); A("shoe_a", 5, 7.86, 0.050, roll=13, flip=True, s=0.75); A("shoe_c", 7, 7.60, 0.077, roll=2)
    B("shoe_c", 1, 8.86, 0.060, roll=-4); B("shoe_a", 3, 8.62, 0.074, roll=8, s=0.85); B("shoe_b", 6, 8.98, 0.055, roll=-11, flip=True)
    A("star_gold", 6, 7.93, 0.049, roll=-12, s=0.8)                                                        # Nora, long ago, from the sticker sheet for the pupils
    # the sixth step creaked: Mark drove three screws through the tread into the riser below it (its board is 18 mm, middle at y 3.0577) and set oak plugs on them
    for x, y, r in ((7.431, 3.0577, 20), (7.598, 3.0590, 74), (7.772, 3.0570, -38)): s.face("wplug", (x, y, 6 * H), (0, 0, 1), r)
    # hand rail of the lower flight, worn where everybody takes hold of it; the second place is where one lets go before the landing
    K = 0.67105; R = lambda y: (7.0225, y, H + (4.40 - y + 0.028) * K + 0.89)
    s.rail("worn", R(3.86), (0, -1, K)); s.rail("worn", R(2.47), (0, -1, K), half=0.17, flip=True)
    # a suitcase went along the wall of the upper flight: 0.86 over the steps, as steep as they are. Hair crack in the same wall beside the landing, heels below the bench
    s.face("scuff_wall", (9.34, 2.92, 1.78947 + 0.92 * K + 0.86), (-1, 0, 0), -32.0); s.face("scuff_chair", (9.34, 3.31, 1.78947 + 1.31 * K + 0.43), (-1, 0, 0), -30.0, 0.7, flip=True)
    s.face("seam", (9.34, 1.72, 2.94), (-1, 0, 0), 88.5); s.face("base_b", (8.62, 0.915, 1.78947 + 0.058), (0, 1, 0), 2)
    # west wall: forgotten nail of an older picture, hair crack out of the corner of the study door, a nail head that works itself out over that door, bags under the hooks
    s.on_wall("nail", "W", 0.47, 1.71); s.wall("crack", "W", 3.800, 2.274); s.wall("pop", "W", 2.91, 2.71, roll=30); s.wall("scuff_chair", "W", 4.02, 1.33, roll=64, s=0.5)
    # boots against the panelling below the stairs (panel at x 7.022, its baseboard 15 mm in front of it)
    s.face("shoe_c", (7.007, 3.31, 0.058), (-1, 0, 0), 4)
    # a pebble under the front door: hinge pin at (5.3015, 0.1043), the bow has a radius of 0.80 around it, its middle at 72 degrees, so that only its last 3 cm go under the door mat; the bow lies 25 mm over the middle of the picture
    s.floor("arc", 5.5410, 0.8414, roll=-18)
    # where the dog waits for the leash
    s.floor("claw_floor", 5.93, 1.09, roll=16); s.floor("claw_floor", 6.43, 0.91, roll=-37, s=0.7, flip=True)
    # inside the cupboard below the upper flight: which paint it was, on the bare wall left of the door
    s.face("pc_sage", (8.27, 3.42, 1.46), (1, 0, 0), -1)
    s.place(ctx)
