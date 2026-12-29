"""Small things of the mudroom (lane D, dress_rest). World metres. The four hooks sit where the family hangs its things today (holes of the old ones: traces.py). The bench below, cubbies, coats and the key ledge come from blender/layout/f1_mudhall.py: here is what did not fit in there."""
import hl
from dress_rest import Room
BENCH, RAIL = 14.430, 0.900                                          # middle of the hook wall (f1_mudhall.py), height of its rail over the seat
HOOKS = (BENCH - 0.525, BENCH - 0.175, BENCH + 0.175, BENCH + 0.525)

def place(ctx):
    s = Room(ctx, "f1_mudhall", seed=11, known=("mud/bench",)); s.solid("bench", 14.430, 2.870, 1.300, 0.420, 0.460); seat = s.plane("seat", 13.82, 15.04, 2.72, 3.04, 0.460, "S")
    s.swing(15.90, 4.20, 0.92, 180, 275); s.way((9.95, 3.42), (15.00, 3.92)); s.way((10.05, 2.70), (10.95, 4.70)); s.way((12.60, 2.70), (13.45, 3.60))
    # hooks: a bag from the last week of school, the leash, a scarf in July, the bag of the team
    _, y, z = hl.load_asset("mud/hook_wall").hook(0.0, RAIL); y = -y; z += 0.4610; s.hang("tote_hook", "S", HOOKS[0], z, y, look=0, id="tote"); s.hang("leash_hook", "S", HOOKS[1], z, y, id="leash"); s.hang("scarf_hang", "S", HOOKS[2], z, y, look=1, id="scarf"); s.hang("tote_hook", "S", HOOKS[3], z, y, look=1, id="bat_bag")
    # the shed key on the first hook of the key ledge (free there: first and fourth)
    s.hang("shed_key_hang", "N", 14.600, 1.4317, 0.0410, id="shed_key")
    # beside the bench: one cleat stopped where it was kicked off. On the seat: a parcel that has to go back. The camp bag under the coats comes with life.py
    s.at("parcel_mailer", 14.360, 2.880, 12, look=0, b=seat, id="mailer"); s.at("sock_ball", 14.640, 2.940, look=2, b=seat, id="socks"); s.at("kid_sneakers", 14.310, 3.180, 208, look=2, id="shoes_theo"); s.at("one_shoe", 14.440, 3.345, 140, look=0, id="cleat_1", way=False); s.at("one_shoe", 13.560, 3.420, 62, look=1, id="cleat_2", way=False)
    s.at("rag", 12.300, 2.960, 50, look=0, id="dog_towel"); s.at("drawing", 11.560, 4.420, 14, look=1, id="paper", r=0.2)
    s.raw("small/doormat", (14.720, 3.740, 0.0005), 90, id="mat")          # straight and fixed (STYLE.md, mudhall 4): at() turned it by 9 degrees, out of the way of a shoe that is not built any more. Clear of the door (0.92 round x 15.90, y 4.20) by 2 cm
    # along the north wall: basket with single gloves, a shirt that goes back to the store, the ball
    s.at("basket", 13.420, 4.440, 40, id="basket")
    s.at("shopper", 12.880, 4.560, -6, look=1, id="returns"); s.at("receipt_flat", 12.620, 4.480, 60, look=0, id="receipt"); s.at("soccer_ball", 12.130, 4.560, id="ball"); s.lean("umbrella", "N", 14.930, look=1, id="umbrella"); s.lean("parcel_flat", "N", 14.420, id="parcel")
    # Biscuit
    s.at("tennis_ball", 11.420, 2.790, id="tennis")
    # walls: Mark's phone charges at the kitchen, here only the lead is left; the family board over it: f1_mudhall.py
    s.plug("N", 12.187, [(12.200, 4.640), (12.330, 4.600), (12.470, 4.640)], n=1, up=False)
    s.wall("small/wall_things", "N", 15.060, 0.078, {"kind": "door_stop_spring"}, out=0.0150, id="stop"); s.wall("small/note", "E", 2.930, 1.560, {"kind": "sticky", "n": 5, "stuck": True}, roll=3, id="note")
    s.done()
