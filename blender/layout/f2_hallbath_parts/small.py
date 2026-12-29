"""Small things of the children's bath (lane D, dress_rest). World metres. Tub, toilet and the vanity with two basins stand here (bath_fixtures.py); what lies on the vanity belongs to that topic."""
from dress_rest import Room, F2

def place(ctx):
    s = Room(ctx, "f2_hallbath", seed=17, known=("bath/tub_alcove", "bath/tub_surround", "bath/toilet", "bath/vanity_double", "bath/shower_curtain"))
    s.solid("tub", 6.045, 10.938, 0.77, 1.524, 0.52); s.solid("pipe_wall", 6.095, 10.116, 0.87, 0.12, 2.45); s.solid("curtain", 6.480, 10.938, 0.10, 1.52, 1.9, z=0.06); s.solid("toilet", 7.957, 10.350, 0.78, 0.46, 0.77); s.solid("vanity", 8.050, 8.400, 0.60, 1.86, 0.892)
    s.swing(6.60, 6.46, 0.82, 0, 95); s.way((6.70, 7.20), (7.35, 9.70)); s.way((6.62, 9.60), (7.15, 11.10))
    # Theo's step in front of his basin, pushed aside with a foot
    s.at("kid_stool", 7.560, 8.020, -84, look=0, id="stool", r=0.10); s.at("claw_clip", 7.480, 9.420, look=1, id="clip")
    # laundry lies beside the hamper, not in it
    s.at("hamper", 5.930, 8.660, 100, id="hamper"); s.at("tee_floor", 6.030, 9.350, 20, look=2, id="shirt"); s.at("sock", 6.220, 8.250, 10, look=3, seed=3, id="sock_2")
    # what came out of the tub with the children: bucket, car, ball, a washcloth
    s.at("bucket_blue", 6.760, 11.440, 40, id="bucket"); s.drop("toy_car", 6.745, 11.455, 0.12, (30, 15, 70), look=5, id="car"); s.drop("play_ball", 6.775, 11.425, 0.40, (0, 20, 30), look=1, id="ball"); s.at("washcloth", 6.740, 10.060, 31, look=2, id="washcloth", way=False)
    # behind and beside the toilet
    s.at("tube", 7.700, 10.720, 60, id="tube"); s.at("bin_bag", 8.170, 9.660, 12, id="bin")
    # window sill (tiled wall below, 1.2 m up)
    n = s.plane("sill", 6.66, 7.34, 11.658, 11.762, 4.645, "N"); s.at("brick", 6.990, 11.704, 14, look=3, b=n, r=0.03, id="brick"); s.at("bouncy", 7.190, 11.712, look=2, b=n, r=0.02, id="bouncy")
    # walls: two hooks, a picture that hangs one degree off, the door stop
    for i, y in enumerate((9.86, 9.60)): s.wall("small/wall_things", "W", y, 1.42, {"kind": "hook", "n": 1}, roll=(0.0, 1.4)[i], id=f"hook_{i + 1}")
    s.wall("small/photo_frame", "W", 7.700, 1.560, {"kind": "wall", "art": 2, "size": 1, "frame": 1}, id="photo", seed=6); s.raw("small/wall_things", (6.530, 7.215, F2), 0, {"kind": "door_stop_floor"}, id="stop")
    s.done()
