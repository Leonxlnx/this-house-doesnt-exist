"""Small things of the garage that the garage itself (blender/layout/garage.py) does not bring (lane D, dress_rest). World metres, slab at -0.40. The west bay stays free: the pickup comes back this afternoon. Bench, shelves, bikes, balls, broom and the landing belong to garage.py."""
from dress_rest import Room, G

def place(ctx):
    s = Room(ctx, "garage", seed=41, known=("garage/bench_things", "garage/storage", "garage/pegboard", "garage/peg_tools", "garage/yard_tools", "garage/ski", "garage/bike", "garage/freezer", "garage/ladder", "garage/vise", "outside/car_suv"))
    s.solid("suv", 20.950, 3.980, 2.02, 4.95, 1.75); s.solid("freezer", 20.770, 7.940, 0.86, 0.64, 0.86); s.solid("landing", 16.530, 3.750, 0.86, 1.30, 0.38); s.solid("step", 17.110, 3.750, 0.30, 1.30, 0.19); s.solid("recycling", 16.425, 4.690, 0.62, 0.52, 0.6); s.solid("dog_food", 16.250, 2.835, 0.32, 0.46, 0.7)
    s.solid("bike_nora", 16.545, 2.040, 0.62, 1.70, 1.0); s.solid("bike_jess", 17.075, 5.640, 0.66, 1.86, 1.1, rot=6); s.solid("bike_theo", 18.560, 6.240, 1.44, 0.62, 0.9, rot=-22); s.solid("skis", 22.720, 3.400, 0.36, 0.72, 1.8); s.solid("yard", 22.740, 5.900, 0.32, 1.00, 1.8); s.solid("ladder", 22.680, 6.840, 0.44, 0.62, 1.9); s.solid("shovel", 22.740, 7.330, 0.32, 0.50, 1.5); s.solid("cartons", 22.700, 4.690, 0.40, 0.70, 1.0); s.solid("mower", 22.300, 2.200, 1.20, 1.80, 1.0); s.solid("charcoal", 21.432, 8.150, 0.40, 0.24, 0.6); s.solid("can", 22.715, 8.010, 0.30, 0.46, 0.3); s.solid("heap", 17.720, 7.140, 0.70, 0.50, 0.1); s.solid("lamp", 16.930, 7.130, 0.56, 0.48, 0.8)
    s.way((20.40, 7.12), (21.18, 7.62)); s.swing(22.50, 8.30, 0.92, 180, 272); s.way((21.60, 7.10), (22.50, 8.30)); s.way((17.30, 1.50), (19.70, 5.30)); s.way((17.60, 7.35), (19.20, 7.68)); s.way((21.98, 2.90), (22.52, 7.20))
    # in front of the bench: what fell off it. A screw rolls to where the slab is lowest
    s.many("screws", 1, 17.420, 7.450, 0.10); s.at("stir_stick", 19.330, 7.440, 74, id="stir_stick"); s.at("bucket_blue", 20.080, 6.880, 30, id="wash_bucket"); s.at("sponge", 20.380, 7.060, 12, id="sponge"); s.at("rag", 19.760, 7.180, look=1, id="chamois")
    # the mallet for the step, already taken out
    s.at("mallet", 19.380, 7.180, 28, id="mallet")
    # between the freezer and the way to the back door: soil that never reached the garden, the hose nozzle, pots
    s.at("seed_bag", 21.3505, 7.740, 24, id="soil"); s.at("small_pot", 21.460, 7.440, id="pot_1"); s.at("glove", 21.230, 7.180, 30, look=1, id="glove"); s.at("hose_nozzle", 21.060, 6.960, 160, id="nozzle"); s.at("hand_fork", 21.370, 6.960, 100, id="hand_fork")
    # along the west wall behind the shelves, and in front of them
    s.at("bulb_box", 17.000, 6.560, 12, id="old_bulbs");
    s.at("tennis_ball", 17.180, 3.020, id="tennis"); s.at("brick", 17.360, 4.620, 20, look=6, id="brick"); s.at("receipt_ball", 19.900, 5.900, id="receipt")
    # window: what everybody puts there on the way in. The flies lie at y 4.43, 4.48, 4.91 and 5.08
    e = s.plane("sill", 22.858, 22.962, 4.06, 5.14, 0.845, "E"); s.at("nail_jar", 22.908, 4.180, b=e, r=0.02, id="jar"); s.at("wall_plugs", 22.906, 4.300, 14, b=e, r=0.03, id="wall_plugs"); s.lean("seed_packet", "E", 4.790, look=1, b=e, id="seeds")
    # walls: alarm beside the door, the radio's old plug, the magnet lamp's charger
    s.wall("small/wall_things", "W", 2.980, 1.560, {"kind": "co_detector"}, id="co");
    s.done()
