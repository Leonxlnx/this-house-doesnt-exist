"""Small things of Theo's room that the room itself (blender/layout/f2_kid.py) does not bring (lane D, dress_rest). World metres. Bed, desk, shelves, train, rug and the bricks on it stand there already: here are the way in, walls, window sill, outlet, bin, and what a foot has kicked aside."""
from dress_rest import Room, F2

def place(ctx):
    s = Room(ctx, "f2_kid", seed=13, known=("kids/rug_kid",)); s.rug(10.620, 9.520, 1.94, 1.54, 0.0075, 1.4); s.swing(9.00, 6.46, 0.81, 0, 95); s.way((9.05, 7.10), (9.75, 9.70)); s.solid("train", 10.760, 7.860, 1.50, 1.00, 0.10, rot=12)
    # beside the door: what is dropped first on a Friday
    s.at("kid_sneakers", 10.140, 6.700, 168, look=1, id="sneakers"); s.at("backpack", 10.620, 6.690, 176, look=1, id="backpack")
    # bin with three misses, a hand of cards against himself
    s.at("bin_bag", 11.950, 6.660, id="bin"); s.many("paper_ball", 2, 11.700, 6.870, 0.16); s.many("playing_card", 5, 11.300, 7.020, 0.13, over=True); s.at("dice", 11.560, 7.140, id="dice")
    # tablet on its lead beside the shelf, the way from the door swept by a foot: one brick came back
    s.plug("E", 10.579, [(12.060, 10.500), (11.980, 10.360), (11.940, 10.240)], id="charger"); s.at("tablet", 11.850, 10.100, 98, look=1, id="tablet", r=0.12)
    s.at("brick", 9.420, 9.120, 12, look=0, id="brick_foot", way=False); s.at("brick", 9.920, 8.280, 70, look=5, id="brick_2"); s.at("brick", 10.120, 6.990, 130, look=3, id="brick_3"); s.at("sock", 9.900, 8.980, 40, look=3, seed=2, id="sock"); s.at("dart", 11.420, 8.560, look=0, id="dart_1", r=0.2); s.at("dart", 10.480, 7.120, look=1, id="dart_2", r=0.2); s.at("toy_car", 9.960, 7.420, 130, look=4, id="car")
    # window sill over the desk
    n = s.plane("sill", 9.62, 10.98, 11.658, 11.762, 4.045, "N"); s.at("bouncy", 11.560, 10.760, look=2, id="bouncy"); s.at("brick", 10.150, 11.706, 30, look=9, b=n, r=0.03); s.at("brick", 10.215, 11.700, 80, look=12, b=n, r=0.03); s.at("toy_car", 10.620, 11.708, 82, look=1, b=n, r=0.03, id="car_sill")
    # walls: the poster has let go at one corner, the list of bugs, a key on a hook that opens nothing
    s.wall("small/pinned", "N", 9.000, 2.020, {"n": "dinosaurs", "loose": 1}, roll=-0.9, id="poster", seed=3); s.wall("small/pinned", "S", 10.900, 1.480, {"n": "buglist", "tape": "bluetape"}, roll=2.2, id="buglist", seed=1); s.wall("small/note", "E", 7.900, 1.180, {"kind": "sticky", "n": 4, "stuck": True}, roll=-3, id="note")
    s.raw("small/wall_things", (8.930, 7.215, F2), 0, {"kind": "door_stop_floor"}, id="stop"); s.wall("small/wall_things", "S", 11.250, 1.060, {"kind": "hook", "n": 2}, id="hook"); s.hang("kid_key_hang", "S", 11.250, 1.060 - 0.018, 0.020, id="key")
    s.done()
