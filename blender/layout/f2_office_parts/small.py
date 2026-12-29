"""Small things of Mark's office that the room itself (blender/layout/f2_office.py) does not bring (lane D, dress_rest). World metres. Desk, shelves, printer, gym and the dog blanket stand there already: here are the corner with the picture that should hang since May, window sills, hooks, the dog, what fell down."""
from dress_rest import Room, F2

def place(ctx):
    s = Room(ctx, "f2_office", seed=31); s.swing(10.00, 4.74, 0.80, 0, -92); s.swing(11.60, 4.74, 0.80, 180, 272); s.way((10.35, 1.50), (11.25, 4.00)); s.way((11.25, 1.75), (13.20, 2.30)); s.way((12.00, 2.30), (12.60, 3.60)); s.way((13.70, 2.20), (14.20, 3.80))
    # against the north wall beside the door: frame, hammer, hooks; level and tape measure are at the porch step today. The pencil marks are on the wall since May
    s.lean("photo_off", "N", 11.960, look=1, id="to_hang"); s.at("hammer", 11.830, 4.180, 78, look=0, id="hammer"); s.at("picture_hooks", 11.840, 3.900, 12, id="picture_hooks"); s.at("pencil", 12.000, 3.560, 20, look=1, id="carpenter")
    # cables that belong to nothing any more, in the corner behind the filing cabinet
    s.at("cable_coil", 15.150, 4.560, look=1, id="coil_1"); s.at("cable_ties", 15.300, 4.300, 60, id="cable_ties"); s.at("bubble_wrap", 14.280, 3.930, 20, id="bubble_wrap", r=0.2)
    # Biscuit's side
    s.at("dog_bone", 10.020, 1.180, 40, id="bone")
    # under the window: phone cable of the reader, coffee that went cold, a book with a bookmark
    s.plug("S", 11.141, [(11.160, 0.260), (11.260, 0.420), (11.420, 0.330)], id="phone_cable"); s.at("mug", 11.780, 0.330, look=2, id="mug"); s.stack(["novel", "notebook"], 10.260, 0.420, 6, loose=0.014, ids=["read_1", "read_2"])
    s.at("brick", 13.580, 0.640, 8, look=5, id="brick"); s.at("receipt_ball", 13.180, 2.480, id="receipt")
    # sills; the blinds hang behind them
    a = s.plane("sill_1", 10.62, 11.78, 0.038, 0.142, 4.195, "S"); s.at("pencil", 11.080, 0.090, 88, look=2, b=a, r=0.03, id="pencil_sill")
    b = s.plane("sill_2", 13.62, 14.78, 0.038, 0.142, 4.195, "S"); s.at("battery_nine", 14.180, 0.092, 30, b=b, r=0.03, id="nine"); s.at("bulb", 13.840, 0.092, 0, look=0, b=b, r=0.02, id="old_bulb")
    # walls: a small picture that hangs off, two notes beside the switch, a hook behind the door
    s.wall("small/photo_frame", "E", 4.250, 1.580, {"kind": "wall", "art": 1, "size": 1, "frame": 2}, id="photo_1", seed=3); s.wall("small/note", "N", 11.985, 1.420, {"kind": "sticky", "n": 1, "stuck": True}, roll=-4, id="note_1"); s.wall("small/note", "N", 12.075, 1.385, {"kind": "sticky", "n": 3, "stuck": True}, roll=5, id="note_2")
    s.wall("small/wall_things", "N", 9.720, 1.560, {"kind": "hook", "n": 1}, roll=-0.8, id="hook"); s.raw("small/wall_things", (9.930, 3.985, F2), 0, {"kind": "door_stop_floor"}, id="stop_1"); s.raw("small/wall_things", (11.670, 3.985, F2), 0, {"kind": "door_stop_floor"}, id="stop_2")
    s.done()
