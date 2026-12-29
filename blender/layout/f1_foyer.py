"""Foyer: oak console with a round mirror beside the front door, entry bench with hooks on the wall next to the opening, vintage rug under the chandelier,
umbrella stand at the door. The chandelier, stairs and doors belong to the shell."""
import hl
W_WALL = 4.66; BASE = 0.019                      # wall face, thickness of the baseboard

def layout(ctx):
    C = "console_foyer"; d, h, y = 0.32, 0.78, 1.33; ctx.place("living/console_table", at=(W_WALL + d / 2 + BASE, y, 0), rot=90, id=C, params={"w": 1.02, "d": d, "h": h}, seed=9); F, K, V = "living/furniture_small", "living/small", "living/vessel"
    ctx.place(F, at=(W_WALL + 0.001, y, 1.55), rot=90, id="mirror_foyer", params={"kind": "mirror", "w": 0.80})
    ctx.place("living/table_lamp", on=C, at=(-0.345, 0.010, h + 0.0005), rot=-25, id="lamp_foyer", params={"kind": "column", "group": "f1_foyer_lamp"}); ctx.place(V, on=C, at=(0.325, -0.010, h + 0.0005), rot=-88, id="vase_foyer", params={"kind": "bottle", "stems": "olive", "count": 4, "stem_scale": 1.20, "spread": 0.8, "glaze": "liv_ceramic_white"}, seed=32)          # its twigs reach 0.17 towards the wall, which is 0.19 away
    ctx.place(V, on=C, at=(0.060, -0.040, h + 0.0005), rot=15, id="key_dish", params={"kind": "dish", "scale": 1.12}); ctx.place(K, on="key_dish", at=(-0.0087, 0.0063, 0.0100), rot=70, id="keys_family", params={"kind": "keys"})
    size = hl.load_asset("living/book").size; z = 0.1815                                 # lower shelf of the console
    for i, n in enumerate((23, 10)): ctx.place("living/book", on=C, at=(-0.24 + 0.006 * i, 0.0, z), rot=3 - 7 * i, id=f"bk_foyer_{i}", params={"n": n, "pose": "flat"}); z += size(n)[2] + 0.0006
    ctx.place(K, on=C, at=(0.22, 0.0, 0.1815), rot=0, id="foyer_box", params={"kind": "box", "n": 0})
    ctx.place(F, at=(W_WALL + 0.18 + BASE, 4.205, 0), rot=90, id="bench_foyer", params={"kind": "bench", "w": 0.90}); ctx.place(F, at=(W_WALL + 0.001, 4.205, 1.72), rot=90, id="hook_rail", params={"kind": "hook_rail", "w": 0.84}); bar = 1.72 + 0.0215          # upper side of the hooks, 45 mm from the wall
    ctx.place(K, at=(W_WALL + 0.0400, 4.0342, 1.6920), rot=(81, 0, 89.9), id="hat_foyer", params={"kind": "hat"}); ctx.place(K, at=(W_WALL + 0.0560, 4.3776, bar - 0.6052), rot=(-2, 0, 90), id="tote_foyer", params={"kind": "tote"})
    ctx.place("fine/g_door_chime", at=(W_WALL, 4.21, 2.56), rot=90, id="door_chime"); ctx.place("fine/g_alarm_panel", at=(W_WALL, 0.508, 1.50), rot=90, id="alarm_panel")
    # the tall white wall in fields of picture frame moulding, two storeys high: one over the mirror, one over the study door, one over the hooks with the chime in it, three tall ones above; and one under the window over the front door
    q = 2.35; ctx.place("fine/g_panel_mould", at=(W_WALL, q, 0), rot=90, id="moulding_west", params={"boxes": [[a - q, b - q, c, d_] for a, b, c, d_ in ((0.24, 1.76, 2.03, 2.92), (1.90, 3.70, 2.34, 2.92), (3.84, 4.58, 2.03, 2.92), (0.24, 1.76, 3.15, 5.88), (1.90, 3.70, 3.15, 5.88), (3.84, 4.46, 3.15, 5.88))]})
    ctx.place("fine/g_panel_mould", at=(5.80, 0.10, 0), rot=180, id="moulding_door", params={"boxes": [[-0.90, 0.90, 3.00, 3.90]]})
    ctx.place("fine/g_ceiling_rose", at=(5.83, 2.35, 6.14), id="ceiling_rose")          # round the canopy of the chandelier (shell/interior.py), at eye level from the upper hall
    # wool runner with brass rods on both flights: 0.70 wide, in the middle of the treads (flights A1 and A2 in blender/shell/stairs.py)
    R1 = 3.40 / 19; ctx.place("fine/g_stair_runner", at=(7.5875, 4.40, 0), rot=180, id="stair_runner_low", params={"n": 10, "run": 2.40 / 9, "rise": R1}); ctx.place("fine/g_stair_runner", at=(8.796, 2.00, 10 * R1), rot=0, id="stair_runner_up", params={"n": 9, "run": 2.136 / 8, "rise": R1})
    ctx.place("living/pillow", at=(4.7547, 4.4375, 0.6125), rot=(66.3, 0, 95.6), id="pillow_bench", params={"kind": "herringbone", "size": [0.45, 0.30]}, seed=1)
    ctx.place("living/rug", at=(5.88, 2.46, 0), id="rug_foyer", params={"kind": "foyer", "size": [1.65, 2.60]}); S = "umbrella_stand"; ctx.place(K, at=(6.84, 0.285, 0.0005), id=S, params={"kind": "umbrella_stand"}); ctx.place(K, on=S, at=(0.030, -0.020, 0.0205), rot=(3.5, 4.0, 40), id="umbrella", params={"kind": "umbrella", "n": 0})
