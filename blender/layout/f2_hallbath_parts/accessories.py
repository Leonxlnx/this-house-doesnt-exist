"""Topic bath_accessories in the children's bath (status cook/lanes/B/bath_accessories.md). World metres. Runs before life.py and small.py (alphabet)."""
F = 3.40

def place(ctx):
    # on the north end of the vanity (its panel is at y 9.315): three sheets left, the new roll stands on the tray (FAMILY part 12, no. 13)
    y, z = 9.315, F + 0.640
    ctx.place("bath/acc_paper", at=(8.02, y, z), rot=180, id="paper_hall", params={"kind": "shelf", "mat": "@bath_fixtures_chrome", "left": 0.012, "free": 0.085, "skew": 0.012}, seed=2)
    ctx.place("small/inside_bath", at=(8.027, y + 0.0600, z + 0.0635 + 0.0005), rot=203, id="paper_hall_next", params={"kind": "toilet_roll"}, seed=5)
