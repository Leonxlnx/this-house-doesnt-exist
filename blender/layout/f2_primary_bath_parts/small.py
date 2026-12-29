"""Small things of the primary bath (lane D, dress_rest). World metres. Free standing tub, toilet, shower and the vanity stand here (bath_fixtures.py)."""
from dress_rest import Room, F2

def place(ctx):
    s = Room(ctx, "f2_primary_bath", seed=21, known=("bath/tub_freestanding", "bath/tub_filler", "bath/toilet", "bath/shower_walkin", "bath/vanity_double"))
    s.solid("tub", 0.775, 4.800, 0.80, 1.72, 0.60); s.solid("filler", 0.290, 4.800, 0.10, 0.20, 1.1); s.solid("toilet", 1.560, 5.950, 0.470, 0.780, 0.77); s.solid("shower", 2.370, 3.820, 1.76, 1.14, 2.1); s.solid("vanity", 4.250, 5.150, 0.60, 1.88, 0.892)
    s.swing(2.00, 6.34, 0.86, 0, -95); s.way((1.90, 4.55), (3.85, 5.70)); s.way((3.36, 3.40), (3.92, 4.70))
    # the tub is Jess's place: a stool as a table with the wavy novel, hand cream, a candle on the floor. Little else: life.py has the vanity, the towels and what fell down
    st = s.at("kid_stool", 1.420, 4.520, 93, look=1, id="stool", r=0.10); s.at("novel", 1.420, 4.560, 12, look=4, on=st, r=0.05, id="novel"); s.at("hand_cream", 1.620, 4.840, 60, look=0, r=0.12, id="cream"); s.at("candle", 1.380, 4.140, id="candle", r=0.12); s.at("matches", 1.330, 4.020, 34, id="matches", r=0.12)
    s.at("slippers", 1.480, 5.170, 260, look=1, id="slippers"); s.at("submarine", 0.330, 5.790, 80, id="submarine")
    # corner behind the tub: hamper
    s.at("hamper", 0.400, 3.560, 20, id="hamper")
    # toilet corner
    s.at("bin_pedal", 1.140, 6.180, 6, id="bin")
    # window sill over the tub
    w = s.plane("sill", 0.038, 0.142, 4.26, 5.34, 4.395, "W"); s.at("bud_vase", 0.092, 5.110, b=w, r=0.02, id="vase")
    # walls: hooks between door and vanity, a small picture that is one degree off
    for i, x in enumerate((3.420, 3.640)): s.wall("small/wall_things", "N", x, 1.66, {"kind": "hook", "n": 0}, roll=(-1.1, 0.0)[i], id=f"hook_{i + 1}")
    s.wall("small/pinned", "N", 0.560, 1.560, {"kind": "framed", "n": "heron", "frame": 1, "tilt": 0}, id="heron"); s.raw("small/wall_things", (1.930, 5.585, F2), 0, {"kind": "door_stop_floor"}, id="stop")
    s.done()
