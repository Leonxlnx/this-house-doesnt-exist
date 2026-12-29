"""Back hall: birches opposite the hooks, two equal prints side by side between the doors of powder room and laundry, all straight (STYLE.md: few, equal, tilt 0). World metres; origin of a picture = wall plane, middle.
The three small unequal ones of before: cook/snapshots/dress_ground."""
A = "decor/frame_art"

def place(ctx):
    ctx.place(A, at=(13.40, 4.74, 1.50), rot=0, id="art_mud_birch", params={"art": "birch", "w": 0.25, "mat": 0.045, "kind": "wide", "tilt": 0}, seed=15)
    for i, (x, art) in enumerate(((11.93, "mushroom"), (11.55, "moth"))): ctx.place(A, at=(x, 2.66, 1.50), rot=180, id="art_mud_" + art, params={"art": art, "w": 0.21, "mat": 0.045, "kind": "box", "tilt": 0}, seed=16 + i)
