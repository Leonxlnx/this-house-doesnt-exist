"""Bath of the parents: dried eucalyptus beside the window (topic decor). World metres; origin of a picture = wall plane, middle. Free places taken from the list of what hangs there already and from traces.py."""
A = "decor/frame_art"

def place(ctx):
    ctx.place(A, at=(0.10, 5.98, 3.40 + 1.55), rot=90, id="art_pbath", params={"art": "euca", "w": 0.19, "mat": 0.040, "kind": "box", "tilt": 0}, seed=20)
