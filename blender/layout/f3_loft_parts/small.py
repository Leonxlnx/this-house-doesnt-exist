"""Small things of the game room under the roof (lane D, dress_rest; places adapted by the topic loft when f3_loft.py came: detail_loft, 28 Dec: only what the standard level shows and a few things of level 3). World metres, floor 6.49, knee walls 1.28 m high. Furniture of f3_loft.py becomes solid by itself."""
from dress_rest import Room, F3
RUG = 0.0085                                            # like f3_loft.py

def place(ctx):
    s = Room(ctx, "f3_loft", seed=37); s.solid("reg_1", 3.05, 2.13, 0.36, 0.06, 0.5); s.solid("reg_2", 5.40, 9.70, 0.36, 0.06, 0.5); s.solid("reg_3", 10.60, 9.70, 0.36, 0.06, 0.5)
    s.solid("stair hole", 8.200, 2.960, 2.40, 1.92, 1.0); s.way((6.95, 3.95), (9.45, 4.75)); s.way((4.10, 4.60), (9.30, 5.20)); s.way((9.30, 4.60), (12.00, 5.20)); s.way((6.90, 5.20), (7.60, 8.70))
    s.way((0.20, 3.30), (2.90, 4.08))                      # throw line of the darts
    s.way((6.95, 5.20), (8.60, 8.80)); s.way((2.45, 5.20), (4.20, 7.60))          # a cue length round the pool table
    s.rug(11.040, 5.950, 2.800, 3.300, RUG)
    low = s.plane("low_table", 10.520, 11.240, 5.180, 5.900, F3 + RUG + 0.3800); bench = s.plane("bench", 12.520, 12.880, 4.980, 6.720, F3 + 0.4200, "E"); top = s.plane("bar_top", 6.660, 8.540, 9.100, 9.690, F3 + 0.9300, "N")
    # film night: the bowl (level 3), coasters, one pad beside the remote; two books of films on the bench
    s.at("bowl", 11.040, 5.640, b=low, id="popcorn_bowl"); s.at("glass", 11.160, 5.300, look=1, b=low, id="glass"); s.at("coaster_pile", 10.840, 5.800, b=low, id="coasters"); s.at("gamepad", 10.940, 5.290, 180, look=1, b=low, id="pad_2"); s.stack(["book", "novel"], 12.700, 6.480, 90, b=bench, loose=0.004, ids=["films_1", "films_2"])
    s.at("basket", 6.380, 2.380, 14, id="ball_basket"); s.drop("basketball", 6.380, 2.380, 0.150, (10, 0, 40), id="basketball"); s.at("bin_steel", 8.830, 9.560, id="bin")
    # west sill; two equal pictures at the gable beside the screen
    w = s.plane("sill_w", 0.038, 0.142, 4.48, 7.32, 7.245, "W"); s.at("candle", 0.092, 5.620, look=0, b=w, r=0.02, id="candle"); s.at("matches", 0.092, 5.480, 80, b=w, r=0.03, id="matches")
    for i, (y, art) in enumerate(((8.760, 2), (8.140, 0))): s.wall("small/photo_frame", "E", y, 1.470, {"kind": "wall", "art": art, "size": 2, "frame": 0, "tilt": 0}, id=f"photo_{i + 1}", seed=8 + i)
    s.done()
