"""Living area: fireplace wall with TV and built-ins on the east wall, sofa facing it between two equal lamps, round oak table on a wool rug that carries the whole
seating group, two leather lounge chairs in front of the big north window, a console with a pair of lamps under the large painting on the south wall, an olive tree in
the bright corner. Style: cook/lanes/E/STYLE.md (fewer, bigger, in pairs; aligned; air), changed by dress_ground 26 Dec, copies: cook/snapshots/dress_ground.
World metres; rot about +Z, assets face -Y at rot 0 (90 = faces +X, -90 = faces -X, 180 = faces +Y)."""
import math
import hl
E_WALL, N_WALL, S_WALL = 15.90, 11.70, 4.86
RUG_T = 0.0105                                  # what stands on the rug stands this high: its feet sink 2 to 3 mm into the pile

def _books(): return hl.load_asset("living/book")

def row(ctx, on, x, z, ns, front, tag, lean_last=0.0, to=None):
    """Books standing side by side, sorted by height with the tallest at the side of the case: from x to the right, or (to=) up to there from the left. Spines `front` metres from the wall,
    not perfectly in line. lean_last: the last one leans on the others (degrees)."""
    size = _books().size; ns = sorted(ns, key=lambda n: size(n)[1], reverse=to is None); x = x if to is None else to - sum(size(n)[2] + 0.0012 for n in ns)
    for i, n in enumerate(ns):
        w, h, t = size(n); j = hl.stable(tag, i) / 999 - 0.5; a = math.radians(lean_last) if i == len(ns) - 1 else 0.0; reach = min(h, size(ns[i - 1])[1]) * math.tan(a)
        ctx.place("living/book", on=on, at=(x + t / 2 * math.cos(a) + reach + (0.001 if a else 0), -front + w / 2 + 0.008 * j, z + 0.0005 + t / 2 * math.sin(a)), rot=(0, -math.degrees(a), 1.4 * j), id=f"{tag}_{i}", params={"n": n}); x += t + 0.0012
    return x

def pile(ctx, on, x, y, z, ns, tag, rot=0.0):
    """Books lying on each other; returns the height of the upper face."""
    size = _books().size
    for i, n in enumerate(ns):
        j = hl.stable(tag, i, 5) / 999 - 0.5; ctx.place("living/book", on=on, at=(x + 0.012 * j, y + 0.010 * j, z + 0.0005), rot=rot + 9 * j, id=f"{tag}_{i}", params={"n": n, "pose": "flat"}); z += size(n)[2] + 0.0006
    return z

def fire_wall(ctx):
    y = 7.60; ctx.place("living/fireplace", at=(E_WALL, y, 0), rot=-90, id="fireplace"); ctx.place("living/tv", at=(E_WALL - 0.42, y, 1.835), rot=-90, id="tv")
    S, N, z = "built_in_s", "built_in_n", (0.800, 1.262, 1.702, 2.142)
    ctx.place("living/built_in", at=(E_WALL, 6.125, 0), rot=-90, id=S, params={"flush": "left", "to": 3.05}, seed=1); ctx.place("living/built_in", at=(E_WALL, 9.075, 0), rot=-90, id=N, params={"flush": "right", "to": 3.05}, seed=2)
    for c in (S, N): ctx.place("fine/g_library_light", on=c, at=(0, -0.3006, 2.785), id=f"library_light_{c[-1]}", params={"w": 0.42, "group": "f1_living_console"})          # a brass light on each frieze, on with the pair on the console
    ctx.place("fine/g_soundbar", at=(E_WALL - 0.42 - 0.0755, y, 1.2653), rot=-90, id="soundbar"); T = "fire_tools"; H = hl.load_asset("fine/g_fire_tools"); ctx.place("fine/g_fire_tools", at=(15.285, 8.345, 0.0246), rot=-90, id=T, params={"kind": "stand"})
    for k, (hx, hy, a) in zip(("poker", "shovel", "tongs", "brush"), H.HOOKS): ctx.place("fine/g_fire_tools", on=T, at=(hx, hy, H.HZ), rot=a, id=f"fire_{k}", params={"kind": k})
    V, K = "living/vessel", "living/small"; f = 0.245                                     # spines stand 55 mm behind the front edge
    # south case (local +x runs to the south)
    ctx.place(V, on=S, at=(-0.31, -0.290, z[0]), rot=340, id="shelf_vase_olive", params={"kind": "moon", "stems": "olive", "count": 4, "stem_scale": 0.55, "spread": 0.75, "scale": 0.86}, seed=3)          # low enough for the shelf above (0.46 m) and turned so that no twig touches it (tested by clash_ground on the asset of 27 Dec)
    t = pile(ctx, S, 0.20, -0.205, z[0], [23, 9], "bk_s0", 4); ctx.place(K, on=S, at=(0.17, -0.20, t + 0.0005), rot=-22, id="shelf_knot", params={"kind": "knot"})
    row(ctx, S, -0.498, z[1], [0, 12, 6, 1, 3, 16, 14, 4, 28, 19], f, "bk_s1", 10.0); ctx.place(K, on=S, at=(0.33, -0.165, z[1] + 0.0005), rot=-9, id="shelf_photo_1", params={"kind": "frame", "n": 1})
    ctx.place(K, on=S, at=(-0.30, -0.155, z[2] + 0.0005), rot=8, id="shelf_arch", params={"kind": "arch"}); row(ctx, S, 0, z[2], [18, 20, 22, 27, 7, 30, 13, 25, 15], f, "bk_s2", to=0.498)
    t = pile(ctx, S, -0.25, -0.155, z[3], [11, 5], "bk_s3", 88); ctx.place(K, on=S, at=(-0.25, -0.15, t + 0.0005), rot=30, id="shelf_stones", params={"kind": "stones"}); ctx.place(V, on=S, at=(0.27, -0.150, z[3] + 0.0005), rot=50, id="shelf_urn", params={"kind": "urn", "scale": 0.84})
    # north case (local +x runs to the south as well)
    t = pile(ctx, N, -0.22, -0.205, z[0], [24, 10, 21], "bk_n0", 6); ctx.place(K, on=N, at=(-0.17, -0.205, t - 0.0010), rot=-12, id="shelf_beads", params={"kind": "beads"}); ctx.place(V, on=N, at=(0.33, -0.21, z[0] + 0.0005), id="shelf_bottle", params={"kind": "bottle"})
    ctx.place(K, on=N, at=(-0.36, -0.165, z[1] + 0.0005), rot=10, id="shelf_photo_2", params={"kind": "frame", "n": 2}); row(ctx, N, 0, z[1], [13, 25, 28, 2, 15, 19, 8, 26, 4, 20], f, "bk_n1", to=0.498)
    row(ctx, N, -0.498, z[2], [17, 31, 29, 24, 1, 22, 7, 12], f, "bk_n2", 10.0); ctx.place(V, on=N, at=(0.24, -0.150, z[2] + 0.0005), rot=15, id="shelf_jar", params={"kind": "jar"})
    ctx.place(K, on=N, at=(-0.27, -0.155, z[3] + 0.0005), rot=-6, id="shelf_box", params={"kind": "box", "n": 1}); ctx.place(V, on=N, at=(0.20, -0.150, z[3] + 0.0005), id="shelf_moon_dark", params={"kind": "moon", "glaze": "liv_ceramic_black", "scale": 0.92})

def seating(ctx):
    # pillows, books and lamps lie where the physics left them (tools_living/rest.mjs --pose), so nothing slides while the page loads; the sofa pillows and pillow_chair: at rest in the physics of the app on the new colliders (build/t/sofa_whole/read/lab5.mjs), they move by less than 2 mm
    ctx.place("living/rug", at=(13.36, 8.05, 0), id="rug_living", params={"kind": "living", "size": [2.90, 4.57]}); ctx.place("living/sofa_linen", at=(11.75, 7.60, 0), rot=90, id="sofa"); P = "living/pillow"; s = 0.462
    for i, (x, y, z, r, kind, size, sd) in enumerate([(-0.7989, 0.0841, 0.2247, (65.4, -0.2, 5.8), "green", (0.50, 0.50), 0), (-0.5621, -0.0381, 0.1935, (60.7, -0.3, 16.6), "herringbone", (0.45, 0.45), 1), (0.7714, 0.0850, 0.2276, (66.8, -0.1, -4.9), "green", (0.50, 0.50), 2), (0.5792, -0.0900, 0.1570, (56.7, -0.4, -14.0), "oat", (0.60, 0.38), 1)]):
        ctx.place(P, on="sofa", at=(x, y, s + z), rot=r, id=f"pillow_{i}", params={"kind": kind, "size": list(size), "chop": 0.022 if kind == "green" else 0.0}, seed=sd)
    ctx.place("living/throw", on="sofa", at=(0, 0, 0), id="throw_sofa", params={"pose": "arm", "color": "waffle"})
    ctx.place("living/lounge_chair", at=(12.60, 9.78, RUG_T), rot=14, id="lounge_chair_w", seed=1); ctx.place("living/lounge_chair", at=(14.24, 9.78, RUG_T), rot=-14, id="lounge_chair_e", seed=2); ctx.place(P, at=(14.2833, 9.9117, 0.6159), rot=(58.9, -0.6, -17.6), id="pillow_chair", params={"kind": "teddy", "size": [0.45, 0.45]}, seed=2)
    F = "living/furniture_small"; ctx.place(F, at=(13.42, 9.96, RUG_T), rot=20, id="side_table_chairs", params={"kind": "side_table_metal"}); ctx.place("living/book", on="side_table_chairs", at=(-0.045, -0.050, 0.5512), rot=-38, id="book_side", params={"n": 22, "pose": "flat"}, seed=1)
    ctx.place(F, at=(11.62, 6.10, 0), rot=35, id="side_table_sofa", params={"kind": "side_table"}); ctx.place("living/table_lamp", on="side_table_sofa", at=(-0.03, 0.035, 0.5205), rot=20, id="lamp_side", params={"kind": "gourd", "group": "f1_living_accent"})
    # the same table and lamp at the other end of the sofa (7.60 is its middle); it took over the light group of the floor_lamp that stood there, so the switch plan of the house stays
    ctx.place(F, at=(11.62, 9.10, 0), rot=-35, id="side_table_sofa_n", params={"kind": "side_table"}); ctx.place("living/table_lamp", on="side_table_sofa_n", at=(-0.03, -0.035, 0.5205), rot=20, id="lamp_side_n", params={"kind": "gourd", "group": "f1_living_lamp"})

def coffee_table(ctx):
    T = "coffee_table"; ctx.place("living/coffee_table", at=(13.27, 7.60, RUG_T), rot=8, id=T); z = 0.3806; K = "living/small"
    ctx.place(K, on=T, at=(0.13, 0.19, z), rot=24, id="tray", params={"kind": "tray"}); zt = 0.0092
    ctx.place("living/vessel", on="tray", at=(-0.115, 0.030, zt), id="vase_table", params={"kind": "moon", "stems": "blossom", "scale": 0.66, "stem_scale": 0.80, "count": 6, "spread": 0.9, "glaze": "liv_ceramic_plain"}, seed=11)
    ctx.place(K, on="tray", at=(0.085, -0.055, zt), rot=14, id="candle_table", params={"kind": "candle", "n": 0})
    pile(ctx, T, -0.10, -0.245, z, [9, 24], "bk_table", -98)          # the covers are read from the sofa (they lay with their heads to the north: sideways for whoever sits there)
    ctx.place("living/remote", on=T, at=(-0.330, 0.120, z), rot=68, id="tv_remote")

def south_wall(ctx):
    x = 13.75; C = "console_living"; d, h = 0.36, 0.80; ctx.place("living/console_table", at=(x, S_WALL + d / 2 + 0.019, 0), rot=180, id=C, params={"w": 1.50, "d": d, "h": h}, seed=4)
    ctx.place("living/furniture_small", at=(x, S_WALL + 0.001, 1.50), rot=180, id="art_field", params={"kind": "art", "w": 1.35, "h": 0.90, "image": "liv_art_field"})
    for s, k in ((1, "lamp_console"), (-1, "lamp_console_2")): ctx.place("living/table_lamp", on=C, at=(0.57 * s, -0.030, h + 0.0005), rot=-30, id=k, params={"kind": "column", "group": "f1_living_console"})
    ctx.place("living/vessel", on=C, at=(0.0, -0.010, h + 0.0005), rot=60, id="bowl_console", params={"kind": "bowl", "glaze": "liv_ceramic_black"})
    # three quiet fields of picture frame moulding: the painting with its console stands in the middle one, the switches at the opening stay outside; one more in the corner beside the built-in
    M = "fine/g_panel_mould"; ctx.place(M, at=(x, S_WALL, 0), rot=180, id="moulding_south", params={"boxes": [[x - b, x - a, 0.30, 2.80] for a, b in ((11.50, 12.72), (12.86, 14.64), (14.78, 15.78))]}); ctx.place(M, at=(E_WALL, 5.205, 0), rot=-90, id="moulding_corner", params={"boxes": [[-0.225, 0.225, 0.30, 2.80]]})
    ctx.place("fine/g_library_light", at=(x, S_WALL, 2.070), rot=180, id="picture_light_living", params={"w": 0.56, "reach": 0.19, "group": "f1_living_console"})
    B = "basket_throw"; ctx.place("living/small", at=(12.52, 5.18, 0.0005), rot=20, id=B, params={"kind": "basket"}); ctx.place("living/throw", on=B, at=(0.0, 0.0, 0.0), rot=40, id="throw_basket", params={"pose": "basket", "color": "blue"})

def layout(ctx):
    fire_wall(ctx); seating(ctx); coffee_table(ctx); south_wall(ctx)
    ctx.place("living/curtain", at=(12.90, N_WALL, 0), id="curtain_north", params={"span": 5.2, "height": 2.88, "stack": 0.74, "fullness": 2.0, "n": 16})          # rod just below the crown (2.94); 16 pleats: twice the cloth in folds that still clear the wall
    ctx.place("living/olive_tree", at=(15.26, 10.88, 0), rot=40, id="olive_tree")
