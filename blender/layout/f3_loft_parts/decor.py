"""Loft: the large picture on the east gable, in the middle above the games table (topic decor, moved by detail_loft). World metres; origin of a picture = wall plane, middle."""
A = "decor/frame_art"

def place(ctx):
    ctx.place(A, at=(12.94, 3.22, 6.49 + 1.47), rot=-90, id="art_loft_field", params={"art": "field", "w": 0.62, "kind": "canvas", "tilt": 0}, seed=18)
