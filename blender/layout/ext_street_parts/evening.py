"""Street lamps at night (lane D, evening). A post top LED lamp of a residential street gives 4000 to 5500 lm; watts here are counted with 100 lm each, so 50 and not the 34 W on its label.
On the road 5 m beside the post that is 5000 / 4 pi * 3.86 / (5.0^2 + 3.86^2)^1.5 = 6 lux, under it 27 lux: what is measured in such streets. Four of the six far ones carry no light, only a bright plate (site.py)."""
import fit as fitting

PLAN = {"set": [{"id": f"s_lamp{i}", "params": {"watts": 50}, "why": "5000 lm"} for i in range(3)] + [{"id": f"s_lamp_far{i}", "params": {"watts": 50}, "why": "5000 lm"} for i in range(6)]}

def place(ctx):
    F = fitting.Fit(ctx, PLAN, "ext_street, evening")
    for id in F.set: F.treat(id)                       # those that stand already
    ctx.place = F.place                                # site.py comes after this file
