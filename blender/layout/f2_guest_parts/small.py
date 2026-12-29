"""Small things of the guest room, since March Nora's "Studio" (lane D, dress_rest). World metres. Bed, nightstand, luggage rack, desk, chest and curtains stand there (blender/layout/f2_guest.py): here is the circle on the floor where she knots, what was thrown off after camp, window sills, outlet and the barn of the guest room."""
from dress_rest import Room, F2

def place(ctx):
    s = Room(ctx, "f2_guest", seed=29, known=("bedroom/curtain_panel", "bedroom/bed_queen", "bedroom/bedding_queen", "decor/rug")); s.solid("bed", 13.420, 10.150, 2.32, 1.66, 0.7); s.rug(13.420, 8.210, 0.85, 1.28, 0.008, 4); s.swing(12.80, 6.46, 0.81, 0, 95); s.way((12.95, 7.20), (13.70, 8.90)); s.way((13.50, 9.95), (15.10, 10.55))
    # the Studio: she sits here and knots, everything within reach of a hand
    s.at("cushion", 14.820, 8.250, 24, look=2, id="seat"); s.at("set_craft", 14.300, 8.700, 15, look=0, id="craft"); s.at("yarn", 14.900, 8.900, look=1, id="yarn_1"); s.at("yarn", 15.110, 8.720, look=2, id="yarn_2"); s.at("scissors", 14.620, 9.050, 70, look=1, id="scissors"); s.many("marker", 2, 14.050, 9.060, 0.14); s.many("sheet", 2, 14.880, 9.620, 0.12, over=True, look=3); s.at("washi", 14.520, 9.260, look=0, id="washi_1"); s.at("washi", 14.760, 9.250, look=2, id="washi_2"); s.at("drawing", 14.180, 8.200, 200, look=2, id="sketch"); s.at("journal", 13.980, 8.540, 60, look=0, id="journal"); s.at("kid_cup", 15.340, 8.480, id="cup")
    # charger under the east window, headphones at the other end
    s.plug("E", 10.579, [(15.800, 10.520), (15.560, 10.350), (15.420, 10.080)], id="charger"); s.at("headphones", 15.330, 9.920, 130, look=0, id="headphones"); s.at("tablet", 15.040, 9.880, 80, look=0, id="tablet")
    # thrown off after camp: jersey, shoes, hair clips. Her bat bag hangs in the mudroom
    s.at("sneakers", 13.780, 7.190, 150, look=2, id="shoes", r=0.25, way=False); s.at("tee_floor", 14.180, 7.700, 40, look=2, id="shirt", r=0.35); s.at("sock", 14.440, 7.300, 65, look=1, seed=2, id="sock_2"); s.at("jeans", 15.620, 7.200, 84, look=0, id="jeans"); s.at("softball", 15.720, 6.640, id="softball"); s.at("cap", 14.620, 7.980, 200, look=1, id="cap")
    # library bag with what did not fit in, box for moving out by the 25th
    s.at("tote", 12.480, 7.420, 92, look=1, id="library_bag"); s.stack(["novel", "novel"], 12.480, 7.080, 86, loose=0.016, turn=9, ids=["novel_1", "novel_2"]); s.at("parcel_m", 15.600, 11.200, 86, look=1, id="move_box"); s.at("shoe_box", 15.560, 10.800, 80, look=2, id="shoe_box"); s.at("packing_tape", 15.300, 11.380, id="packing_tape")
    s.at("hairbrush", 14.860, 11.360, 100, look=0, id="brush"); s.at("hair_tie", 14.780, 11.200, look=0, id="tie_1"); s.at("claw_clip", 15.080, 11.380, look=0, id="clip")
    s.at("bin_steel", 14.310, 6.640, id="bin"); s.many("paper_ball", 1, 14.260, 6.960, 0.12)
    # sills
    n = s.plane("sill_n", 13.42, 14.78, 11.658, 11.762, 4.045, "N"); s.at("hand_cream_up", 13.760, 11.708, 20, look=0, b=n, r=0.02, id="cream"); s.lean("postcard", "N", 14.220, look=1, b=n, id="card_1"); s.lean("postcard", "N", 14.420, look=2, b=n, id="card_2")
    e = s.plane("sill_e", 15.858, 15.962, 8.92, 9.88, 4.045, "E"); s.lean("photo", "E", 9.100, look=0, b=e, id="photo_sill")
    # walls: the barn of the guest room hangs one degree off, Nora has given it a cow; a hook that waits for a bag
    s.wall("small/pinned", "W", 8.600, 1.550, {"kind": "framed", "n": "barn", "frame": 1, "tilt": 0}, id="barn"); s.wall("small/pinned", "W", 8.655, 1.545, {"n": "cow", "tape": "none"}, roll=4, out=0.0215, id="cow", seed=1); s.wall("small/photo_frame", "W", 9.150, 1.480, {"kind": "wall", "art": 3, "size": 0, "frame": 1}, id="photo", seed=12)
    s.wall("small/wall_things", "S", 14.200, 1.500, {"kind": "hook", "n": 1}, roll=-1, id="hook"); s.raw("small/wall_things", (12.730, 7.215, F2), 0, {"kind": "door_stop_floor"}, id="stop")
    s.done()
