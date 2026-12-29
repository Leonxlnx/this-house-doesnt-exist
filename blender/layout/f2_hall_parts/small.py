"""Small things of the upstairs hall (lane D, dress_rest). World metres. Everything here waits for somebody to carry it on; the middle stays free (runner, console, clock, mirror and the other pictures: blender/layout/f2_hall.py)."""
from dress_rest import Room, F2

def place(ctx):
    s = Room(ctx, "f2_hall", seed=23, known=("decor/rug",)); s.rug(11.680, 5.500, 3.660, 0.660, 0.008); s.way((4.75, 5.20), (15.80, 5.76)); s.way((4.70, 4.86), (9.40, 5.20))
    # clean clothes for four rooms, in the way of everybody beside the guest room door; the folded ones lie on the press already (closets.py)
    s.at("laundry_basket", 13.330, 6.110, -4, look=1, id="basket"); s.at("sock_ball", 13.080, 5.860, look=1, id="socks_1", r=0.12)
    # library books, due on the 29th, the slip looks out
    s.stack(["book_big", "book", "novel"], 13.950, 6.150, 8, loose=0.014, turn=9, ids=["library_1", "library_2", "library_3"]); s.at("receipt_flat", 13.700, 6.130, 20, look=1, id="slip")
    # the picture that fell on Tuesday leans under its two holes, the hook of it lies there
    s.lean("photo_off", "S", 13.220, look=0, id="fallen"); s.at("picture_hooks", 13.480, 4.960, 160, id="picture_hooks", r=0.10)
    # the smoke detector beeped at night: ladder below it, the old battery beside a foot
    s.at("step_stool", 10.140, 6.070, 88, id="ladder", r=0.10, way=False); s.at("battery_nine", 10.560, 6.040, 30, id="old_battery", r=0.15)
    # vacuum with the cord out: somebody started
    s.plug("N", 10.968, [(10.990, 6.230), (11.120, 6.060), (11.420, 6.000), (11.500, 6.180)], kind="plug", id="vacuum_plug"); s.at("vacuum", 11.760, 6.120, 168, id="vacuum", r=0.2)
    # Biscuit: a ball, his bowl from the storm night. One ear bud of Nora, she has been looking for it since Thursday
    s.at("dog_bowl", 5.980, 6.190, look=1, id="bowl"); s.at("tennis_ball", 12.450, 6.240, id="tennis"); s.at("lost_earbud", 15.120, 4.930, id="earbud", r=0.08)
    s.at("brick", 8.060, 6.160, 20, look=2, id="brick"); s.at("paper_plane", 14.560, 4.990, 200, id="plane"); s.at("toy_car", 9.560, 4.925, 88, look=0, id="car", r=0.06)
    # window at the end of the hall, over the landing
    e = s.plane("sill", 15.858, 15.962, 5.22, 5.98, 4.245, "E"); s.at("claw_clip", 15.908, 5.760, 80, look=1, b=e, r=0.03, id="clip_sill")
    # walls: a row of family photos with one gap (nail holes: traces.py), one hangs off; two signs beside the doors of the children
    s.wall("small/photo_frame", "S", 12.720, 1.560, {"kind": "wall", "art": 0, "size": 1, "frame": 1}, id="photo_1", seed=9); s.wall("small/photo_frame", "S", 13.720, 1.575, {"kind": "wall", "art": 2, "size": 1, "frame": 0}, id="photo_2", seed=14)
    s.wall("small/pinned", "N", 10.100, 1.300, {"n": "nogrownups", "tape": "bluetape"}, roll=-3.1, id="nogrownups", seed=2); s.wall("small/pinned", "N", 13.850, 1.580, {"n": "studio"}, roll=0.8, id="studio", seed=4)
    s.wall("small/household_bits", "S", 12.843, 0.4178, {"kind": "plug_freshener"}, out=0.0058, id="freshener")
    s.done()
