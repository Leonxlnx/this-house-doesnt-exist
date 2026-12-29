"""Small things of the powder room (lane D, dress_rest). World metres; the toilet and the vanity of the bath topic stand here already. Why things lie here: cook/FAMILY.md, part 12."""
from dress_rest import Room

def place(ctx):
    s = Room(ctx, "f1_powder", seed=4, known=("bath/toilet", "bath/vanity_powder"))
    s.solid("toilet", 9.843, 0.860, 0.780, 0.470, 0.77); s.solid("vanity", 11.255, 1.120, 0.572, 0.960, 0.892); s.solid("register", 10.50, 0.36, 0.352, 0.140, 0.005)
    s.swing(10.10, 2.54, 0.80, 0, -100); s.way((10.32, 0.80), (10.90, 2.40))
    # beside the toilet: the bin and an empty roll that nobody picked up
    s.at("bin_bag", 9.615, 1.250, 35, id="bin"); s.at("tube", 9.800, 1.352, 24, id="tube")
    # Theo does not need the step any more, it stayed
    s.at("kid_stool", 9.605, 1.850, 86, look=1, id="stool")
    # the other side: spare rolls, a magazine that has been wet once
    s.stack(["loo_roll", "loo_roll"], 9.560, 0.205, 40, ids=["roll_1", "roll_2"]); s.at("magazine", 9.985, 0.372, 112, look=1, id="magazine")
    # window sill, 10 cm deep
    b = s.plane("sill", 10.10, 10.90, 0.040, 0.142, 1.345, "S"); s.raw("small/household_bits", (10.290, 0.097, 1.3455), 1, {"kind": "reed_diffuser"}, id="diffuser")          # fixed: at() found no place so far back from the shade and left it out without a word;
    s.at("matches", 10.420, 0.092, 21, b=b, r=0.04, id="matches"); s.at("toy_car", 10.660, 0.086, 72, look=2, b=b, r=0.06, id="car")
    # walls: nothing here. ONE print in this room (decor.py, STYLE.md powder 1); the small heron of before: cook/snapshots/dress_ground
    s.done()
