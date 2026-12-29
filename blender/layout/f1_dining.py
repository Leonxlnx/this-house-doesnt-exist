"""Dining area: solid oak table for eight along the Y axis between island and living room, linear chandelier above, linen runner. On it one big olive branch in the middle, a walnut bowl
of lemons and a pair of ivory candles, otherwise nothing (STYLE.md). Eight equal chairs, straight and at equal distance. Picture and dog stand on the wall beside the slider belong to the kitchen (x below 5.8): f1_kitchen_parts/fit.json."""
import math
import hl
TABLE = (7.70, 8.60); H = 0.75

def layout(ctx):
    x, y = TABLE; T = "dining_table"; ctx.place("living/dining_table", at=(x, y, 0), rot=90, id=T); ctx.place("living/linear_pendant", at=(x, y, 3.05), rot=90, id="dining_pendant", params={"drop": 1.40})
    # rot 90 faces +X, so the west side gets 90 and the east side -90
    for i, (s, along) in enumerate([(-1, -0.72), (-1, 0.0), (-1, 0.72), (1, -0.72), (1, 0.0), (1, 0.72)]): ctx.place("living/dining_chair", at=(x + s * 0.645, y + along, 0), rot=-s * 90, id=f"dining_chair_{i + 1}", seed=0)
    for i, s in enumerate((1, -1)): ctx.place("living/dining_chair", at=(x, y + s * 1.330, 0), rot=0 if s > 0 else 180, id=f"dining_chair_{i + 7}", seed=0)
    ctx.place("living/runner", on=T, at=(0, 0, H + 0.0004), id="table_runner"); z = H + 0.0033
    ctx.place("fine/g_branch_large", on=T, at=(0.0, 0.0, z), rot=20, id="vase_dining", seed=0, params={"size": 0.82})          # leans along the table, the view across it stays free; its top stays 5 cm under the lamp (1.647)
    ctx.place("living/vessel", on=T, at=(-0.52, 0.015, z), rot=70, id="bowl_dining", params={"kind": "bowl_wood"})
    for i, (a, b) in enumerate(((0.50, 0.062), (0.50, -0.062))): ctx.place("living/small", on=T, at=(a, b, z), id=f"taper_{i + 1}", params={"kind": "taper", "n": 1}, seed=0)          # a pair: ivory, one height
    ctx.place("fine/g_panel_mould", at=(x, y, 3.05), rot=(90, 0, 0), id="moulding_ceiling", params={"boxes": [[-1.35, 1.35, -1.75, 1.75]], "scale": 2.1, "mat": "paint_ceiling_white"})          # a frame on the ceiling round table and lamp, inside the four recessed lights
    # sideboard on the free wall between the opening to the foyer and the pilaster, under the switches: drinks tray and one jar, the linen and the candles of the table inside (f1_dining_parts/inside.py)
    S = "sideboard"; h = hl.load_asset("fine/g_sideboard").H + 0.0005; ctx.place("fine/g_sideboard", at=(8.885, 4.86 + 0.019 + 0.183, 0), rot=180, id=S); R = "drinks_tray"; ctx.place("fine/g_decanter", on=S, at=(-0.235, -0.004, h), rot=0, id=R, params={"kind": "tray"}); D = hl.load_asset("fine/g_decanter"); t = D.TRAY
    ctx.place("fine/g_decanter", on=R, at=(0.0, 0.070, t), id="decanter", params={"kind": "decanter"}); ctx.place("fine/g_decanter", on=R, at=(0.0, 0.070, t + D.NECK + 0.0008), rot=11, id="decanter_stopper", params={"kind": "stopper"})
    for i, a in enumerate((-22, -67, -113, -158)): ctx.place("kitchenware/glass", on=R, at=(round(0.113 * math.cos(math.radians(a)), 4), round(0.113 * math.sin(math.radians(a)), 4), t), rot=30 * i, id=f"whisky_glass_{i + 1}", params={"kind": "tumbler"})
    ctx.place("living/vessel", on=S, at=(0.300, 0.012, h), rot=15, id="sideboard_jar", params={"kind": "jar"})
    ctx.place("living/dimmer", at=(9.31, 4.8598, 1.20), rot=180, id="dimmer_dining", params={"group": "f1_dining_accent", "name": "dining light dimmer"})
