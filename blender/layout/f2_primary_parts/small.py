"""Small things of the primary bedroom (lane D, dress_rest). World metres. Bed, nightstands, bench, dresser, chair corner and curtains stand here (blender/layout/f2_primary.py); the tops of the furniture belong to that file."""
from dress_rest import Room, F2

def place(ctx):
    s = Room(ctx, "f2_primary", seed=9, known=("bedroom/bed_king", "bedroom/bedding_king", "bedroom/nightstand", "bedroom/bench_end", "bedroom/dresser", "bedroom/curtain_panel", "bedroom/mirror", "closet/shoe", "living/floor_lamp", "living/furniture_small", "living/lounge_chair", "living/rug", "green/house_plant"))
    s.solid("bed", 4.415, 9.450, 2.22, 2.12, 0.75); s.solid("nightstand_n", 5.283, 10.870, 0.46, 0.62, 0.62); s.solid("nightstand_s", 5.283, 8.030, 0.46, 0.62, 0.62); s.solid("bench", 2.945, 9.420, 0.46, 1.44, 0.48); s.solid("dresser", 1.020, 6.730, 1.54, 0.52, 0.84)
    s.solid("chair", 0.840, 10.860, 0.74, 0.84, 0.80, rot=41); s.round("side", 1.470, 11.130, 0.21, 0.5); s.round("lamp", 0.460, 11.330, 0.16, 1.5); s.round("plant", 0.500, 7.420, 0.20, 0.5); s.solid("slippers", 4.41, 8.08, 0.36, 0.34, 0.1); s.solid("runner_shoe", 1.455, 10.245, 0.36, 0.34, 0.1)
    s.rug(3.220, 9.450, 2.74, 3.66, 0.0078); s.swing(5.52, 6.46, 0.79, 85, 180); s.way((4.36, 6.60), (4.78, 8.30)); s.way((2.05, 7.35), (4.60, 7.95)); s.way((1.75, 8.10), (2.40, 10.60))
    # wash day: the basket for this room, what is sorted already stands beside it
    s.at("laundry_basket", 3.280, 6.800, 5, look=1, id="basket"); s.stack(["knits", "folded", "folded_tee"], 3.800, 6.690, 4, loose=0.010, ids=["wash_1", "wash_2", "wash_3"]); s.stack(["jeans", "jeans"], 4.110, 6.735, -8, loose=0.014, ids=["jeans_1", "jeans_2"]); s.at("sock_ball", 3.880, 6.990, look=0, id="socks_1"); s.at("sock", 2.200, 8.020, 70, look=2, id="sock", way=False)
    # Mark's corner under the north window: one dumbbell, dusty since March, his good shoes from the interview
    s.at("dumbbell", 2.560, 11.540, 12, id="dumbbell"); s.at("one_shoe", 3.420, 11.470, 84, look=2, id="loafer_1"); s.at("one_shoe", 3.610, 11.330, 112, look=3, id="loafer_2")
    # bedside: books that fell off the nightstand, the cable without a phone
    s.plug("N", 4.266, [(4.290, 11.600), (4.480, 11.480), (4.640, 11.300)], id="charger"); s.stack(["novel", "novel", "book"], 4.930, 11.420, 28, loose=0.012, ids=["night_1", "night_2", "night_3"])
    s.at("bin_steel", 5.310, 7.480, id="bin")
    # in front of the dresser
    s.at("shoe_box", 0.470, 7.930, 84, look=1, id="shoe_box"); s.at("claw_clip", 1.560, 7.160, look=1, id="clip")
    # reading chair
    s.stack(["book_big", "magazine"], 0.330, 10.240, 86, loose=0.012, ids=["mag_1", "mag_2"]); s.at("newspaper", 0.420, 9.780, 74, seed=2, id="sunday_paper"); s.at("cushion", 1.150, 9.650, 20, look=2, id="cushion"); s.at("mug", 1.190, 11.480, look=1, id="mug")
    s.plug("W", 10.426, [(0.170, 10.560), (0.150, 11.050), (0.330, 11.270)], kind="plug", id="lamp_plug")
    # Biscuit is not allowed in here; a brick at the edge of the rug, found daily by a foot
    s.at("dog_bone", 3.420, 8.180, 130, id="bone"); s.at("brick", 1.810, 7.840, 33, look=7, id="brick", way=False, r=0.06)
    # window sills (curtains hang left and right)
    n = s.plane("sill_n", 1.98, 3.62, 11.658, 11.762, 4.045, "N"); s.lean("postcard", "N", 2.840, look=0, b=n, id="card")
    w = s.plane("sill_w", 0.038, 0.142, 8.30, 9.90, 4.045, "W"); s.at("glass", 0.092, 8.720, look=1, b=w, r=0.02, id="glass"); s.lean("photo", "W", 9.620, look=0, b=w, id="photo")
    # walls: a picture that hangs one degree off, a hook, the door stop
    s.wall("small/photo_frame", "N", 4.560, 1.590, {"kind": "wall", "art": 3, "size": 1, "frame": 0}, id="photo_1", seed=2); s.wall("small/photo_frame", "W", 7.080, 1.560, {"kind": "wall", "art": 0, "size": 0, "frame": 2}, id="photo_2", seed=11); s.wall("small/photo_frame", "W", 7.400, 1.660, {"kind": "wall", "art": 1, "size": 0, "frame": 1}, id="photo_3", seed=4)
    s.wall("small/wall_things", "N", 1.180, 1.620, {"kind": "hook", "n": 0}, id="hook"); s.hang("scarf_hang", "N", 1.180, 1.620 + 0.0275, 0.0525, look=0, id="scarf")
    s.done()
