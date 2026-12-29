"""Small things of the laundry (lane D, dress_rest). World metres. Cabinets, machines, wash and what is in the cupboards stand there already (blender/layout/f1_laundry.py): here are the long handles, the second basket, the filter bin, what came out of pockets, walls."""
from dress_rest import Room

def place(ctx):
    s = Room(ctx, "f1_laundry", seed=7, known=("laundry/counter",)); s.solid("counter", 12.965, 0.430, 2.61, 0.66, 0.92)
    s.swing(13.45, 2.54, 0.85, 180, 285); s.way((12.62, 1.20), (13.45, 2.50)); s.way((12.62, 1.05), (15.00, 1.75))
    # the corner of the long handles; the bucket still has a rag in it
    s.lean("broom", "N", 15.29, id="broom"); s.lean("flat_mop", "E", 2.16, id="flat_mop"); s.at("bucket_blue", 15.45, 1.560, 20, id="bucket"); s.drop("scrub_brush", 15.45, 1.560, 0.12, (30, 10, 50), id="brush"); s.drop("rag", 15.46, 1.575, 0.24, (0, 8, 120), look=1, id="rag")
    # the dark wash waits for its turn below the ironing board; a shirt and socks fell off on the way to the dryer
    s.at("laundry_basket", 14.84, 2.26, 3, look=1, id="basket"); s.at("tee_floor", 14.18, 1.18, 30, look=2, id="tee", way=False); s.at("sock", 14.20, 1.80, 200, look=1, way=False, id="sock_1")
    # bin with the grey balls out of the filter, one missed
    s.at("bin_steel", 11.86, 1.120, 0, id="bin"); s.at("lint", 12.055, 1.215, 40, r=0.08, id="lint_1"); s.at("lint", 11.835, 1.345, 150, r=0.08, id="lint_2")
    s.lean("step_stool_flat", "W", 2.060, id="steps"); s.at("shopper_flat", 13.98, 2.27, 8, look=0, id="bag")
    # window sill: what comes out of pockets
    c = s.plane("counter", 13.06, 13.42, 0.42, 0.74, 0.92, "S"); s.at("peg_basket", 13.240, 0.530, 12, b=c, r=0.06, id="pegs"); b = s.plane("sill", 13.12, 14.48, 0.040, 0.142, 1.195, "S")
    s.at("peg", 13.505, 0.092, 24, look=0, b=b, r=0.05); s.at("peg", 13.590, 0.082, -38, look=2, b=b, r=0.05); s.at("pawn", 13.780, 0.096, b=b, r=0.03, id="pawn"); s.at("brick", 14.135, 0.080, 20, b=b, r=0.04, id="brick"); s.at("receipt_ball", 14.225, 0.098, b=b, r=0.04)
    # walls
    s.wall("small/pinned", "W", 1.520, 1.520, {"n": "lint", "tape": "bluetape"}, roll=-1.8, id="lint_note", seed=2)
    s.wall("small/household_bits", "E", 1.781, 0.4178, {"kind": "plug_freshener", "level": 0.35}, out=0.0058, id="freshener"); s.raw("small/wall_things", (13.545, 1.760, 0), 0, {"kind": "door_stop_floor"}, id="stop")
    s.done()
