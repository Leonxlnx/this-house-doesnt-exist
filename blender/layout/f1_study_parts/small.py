"""Small things of the study, Jess's room (lane D, dress_rest). World metres. Piano, reading corner, book wall and rug stand here already (blender/layout/f1_study.py); tops of furniture belong to that file."""
import math
from dress_rest import Room

def place(ctx):
    s = Room(ctx, "f1_study", seed=5, known=("study/bookcase_wall", "study/piano", "study/piano_bench", "study/armchair", "study/footstool", "study/lamp_reading", "study/bookcase_oak", "study/rug_study", "study/side_table", "green/house_plant", "living/furniture_small"))
    s.solid("bookcase", 2.32, 4.505, 4.44, 0.47, 2.6); s.solid("piano", 0.452, 0.905, 0.62, 1.52, 1.25); s.solid("bench", 1.165, 0.930, 0.38, 0.77, 0.50); s.solid("armchair", 0.985, 3.345, 0.86, 0.90, 0.85, rot=52); s.solid("footstool", 1.750, 2.750, 0.60, 0.46, 0.42, rot=47)
    s.round("lamp", 0.405, 3.845, 0.16, 1.5); s.round("side_table", 0.455, 2.765, 0.22, 0.55); s.solid("oak_shelf", 3.945, 0.268, 1.12, 0.32, 1.2); s.round("plant", 2.860, 0.520, 0.20, 0.5); s.solid("reg_1", 2.30, 0.36, 0.352, 0.140, 0.005); s.solid("reg_2", 0.36, 2.40, 0.140, 0.352, 0.005)
    s.rug(2.24, 2.55, 2.84, 2.30, 0.006)                 # turned 90: long along x
    s.swing(4.54, 2.00, 0.82, 90, 185); s.swing(4.54, 3.60, 0.82, 175, 270); s.way((1.75, 2.05), (3.75, 2.60)); s.way((3.05, 2.60), (3.70, 4.20))
    # school: the bag nobody has unpacked since June, song books, sheets that slid off the pile
    s.at("tote", 4.300, 1.330, 100, look=0, id="school_bag"); s.stack(["book_big", "notebook", "notebook", "magazine"], 4.290, 0.885, 84, loose=0.012, turn=7, ids=["songs_1", "songs_2", "songs_3", "songs_4"]); s.at("band_ball", 4.020, 1.010, id="bands"); s.many("sheet", 3, 3.900, 1.420, 0.12, over=True); s.at("pencil", 3.760, 1.250, 20, look=2, r=0.15)
    # beside the piano: scores on the floor, a pencil, the softball behind the pedal
    s.many("sheet", 4, 1.640, 1.330, 0.13, over=True); s.at("binder_clip", 1.790, 1.130, -30, look=0, r=0.12); s.stack(["book_big", "magazine"], 0.930, 1.690, 96, ids=["score_1", "score_2"]); s.at("softball", 0.870, 0.300, id="softball", r=0.1)
    # tablet of the pupils on its charger, under the south window
    s.plug("S", 1.374, [(1.40, 0.185), (1.560, 0.260), (1.680, 0.405)], id="charger"); s.at("tablet", 1.812, 0.470, -46, look=0, r=0.06, id="tablet"); s.at("headphones", 2.150, 0.640, 160, look=1, id="headphones")
    # the reading corner grows over the floor
    s.stack(["novel", "novel", "book"], 1.500, 3.850, 24, loose=0.010, ids=["read_1", "read_2", "read_3"]); s.at("tea_mug", 1.300, 4.020, look=1, r=0.12, id="tea"); s.at("magazine_open", 2.120, 3.560, 200, look=2, id="supper")
    # basket for what is read once: rolled magazines, a Sunday paper folded small. It stands where the pupils wait
    s.at("basket", 0.410, 1.945, 10, id="papers"); s.drop("magazine_rolled", 0.400, 1.930, 0.16, (0, -58, 25), look=0, id="paper_1"); s.drop("magazine_rolled", 0.430, 1.960, 0.24, (0, -62, 200), look=1, seed=1, id="paper_2"); s.drop("newspaper_quarter", 0.405, 1.950, 0.36, (68, 0, 100), seed=1, id="paper_3")
    # what the boy leaves
    s.at("brick", 3.130, 1.690, 10, look=2, id="brick_1", way=False); s.at("brick", 2.470, 1.560, 75, look=5, id="brick_2")
    # records that did not fit into the row
    s.lean("record", "E", 0.560, look=3, id="record_1")
    # window sills
    b = s.plane("sill_s", 1.30, 3.30, 0.038, 0.142, 0.695, "S"); s.at("bud_vase", 1.560, 0.092, b=b, r=0.03, id="vase"); s.at("seed_packet", 1.960, 0.094, 84, look=0, b=b, r=0.03, id="seeds_1"); s.at("seed_packet", 2.115, 0.090, 97, look=2, b=b, r=0.04, id="seeds_2"); s.at("brick_house", 2.980, 0.091, 4, b=b, r=0.03, id="brick_house")
    w = s.plane("sill_w", 0.038, 0.142, 1.60, 3.20, 0.695, "W"); s.lean("photo", "W", 2.660, look=2, b=w, id="photo")
    # walls
    s.wall("small/photo_frame", "E", 4.010, 1.560, {"kind": "wall", "art": 0, "size": 0, "frame": 0}, id="photo_wall", seed=3)
    s.raw("small/wall_things", (3.860, 1.915, 0), 0, {"kind": "door_stop_floor"}, id="stop_1"); s.raw("small/wall_things", (3.850, 3.755, 0), 0, {"kind": "door_stop_floor"}, id="stop_2")
    s.done()
