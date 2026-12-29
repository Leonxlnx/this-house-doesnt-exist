"""Bath of the children: one print over the hamper, big enough for its wall (it was three small unequal ones). World metres; origin of a picture = wall plane, middle."""
A = "decor/frame_art"

def place(ctx):
    ctx.place(A, at=(5.66, 8.63, 3.40 + 1.56), rot=90, id="art_hallbath_shells", params={"art": "shells", "w": 0.34, "mat": 0.055, "kind": "box", "tilt": 0}, seed=12)
