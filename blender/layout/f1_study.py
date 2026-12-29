"""Study, music and reading room (interior x 0.10-4.54, y 0.10-4.74, ceiling 3.05): the piano stands on the west wall in the south-west corner and faces the room, the whole
north wall is a built-in library with the record player in its middle niche, an oak bookcase fills the wall right of the south window, the leather chair with its reading lamp
stands under the west window and looks across the rug.
World metres; rot about +Z, assets face -Y at rot 0 (90 = faces +X, -90 = faces -X, 180 = faces +Y). Loose things stand 0.5 mm above their support."""
import math, os
import hl
W_WALL, E_WALL, S_WALL, N_WALL = 0.10, 4.54, 0.10, 4.74
K, V, F, B, LB = "living/small", "living/vessel", "living/furniture_small", "study/book", "living/book"
E = 0.0005
_m = {}

def _mod(n):
    if n not in _m: _m[n] = hl.load_asset(n)
    return _m[n]

def _size(n): return _mod(B).size(n) if n < 100 else _mod(LB).size(n - 100)            # 0..39 the books of the study, 100..131 those of the living room
def _put(ctx, n, **kw):
    kw["params"] = {"n": n if n < 100 else n - 100, **kw.get("params", {})}; ctx.place(B if n < 100 else LB, **kw)

def row(ctx, on, x, y, z, ns, tag, lean=0.0):
    """Loose books side by side from x to the right, spines near the line y, not perfectly in line. lean: the last one leans on the others (degrees)."""
    ns = tidy(ns)
    for i, n in enumerate(ns):
        w, h, t = _size(n); j = hl.stable(tag, i) / 999 - 0.5; a = math.radians(lean) if i == len(ns) - 1 else 0.0; reach = min(h, _size(ns[i - 1])[1]) * math.tan(a) if a else 0.0
        _put(ctx, n, on=on, at=(x + t / 2 * math.cos(a) + reach + (0.001 if a else 0), y + w / 2 + 0.007 * j, z + E + t / 2 * math.sin(a)), rot=(0, -math.degrees(a), 1.2 * j), id=f"{tag}_{i}"); x += t + 0.0014
    return x

def pile(ctx, on, x, y, z, ns, tag, rot=0.0):
    """Books lying on each other; returns the height of the upper face."""
    for i, n in enumerate(ns):
        j = hl.stable(tag, i, 5) / 999 - 0.5; _put(ctx, n, on=on, at=(x + 0.010 * j, y + 0.008 * j, z + E), rot=rot + 9 * j, id=f"{tag}_{i}", params={"pose": "flat"}); z += _size(n)[2] + 0.0006
    return z

def solid(ctx, on, x, x1, y, z, ns, tag, seed=0, lean=0.0, room=0.30, deep=0.232):
    """Merged row from x to at most x1. Titles that are too high for the shelf (room, metres) or too deep are left out; returns the right end."""
    m = _mod("study/book_row"); ok = lambda n: _size(n)[1] < room - 0.012 and _size(n)[0] < deep; stack = lambda q: [n for n in q if _size(n)[1] < x1 - x and _size(n)[0] < deep]
    ns = [q for q in ((stack(n) or None) if isinstance(n, list) else n if n is None or ok(n) else False for n in ns) if q is not False]; ns = m.fit(tidy(m.fit(ns, x1 - x, lean)), x1 - x, lean)
    ctx.place("study/book_row", on=on, at=(x, y, z + 0.0002), id=tag, params={"ns": ns, **({"lean": lean} if lean else {})}, seed=seed); return x + m.width(ns, lean)

def tidy(ns):
    """Every group of standing books by height, the tallest on the left (STYLE.md, books); piles stay where they are."""
    out, run = [], []
    for n in [*ns, None]:
        if isinstance(n, int): run.append(n); continue
        out += sorted(run, key=lambda b: -_size(b)[1]); run = []; out.append(n)
    return out[:-1]

def shuffled(k, step=29, first=7): """All 72 titles in another order."""; ns = [(i * step + first) % 72 for i in range(72)]; ns = [n if n < 40 else n + 60 for n in ns]; return ns[k:] + ns[:k]
def mixed(k, *piles, **kw):
    """Shuffled titles from place k on; piles = (after how many books, how many lie flat)."""
    ns = shuffled(k, **kw); out = []; i = 0
    for at, n in piles: out += ns[i:at]; q = ns[at:at + n]; out.append(sorted(q, key=lambda b: -_size(b)[0] * _size(b)[1])); i = at + n
    return out + ns[i:]

def library(ctx):
    L = "library"; ctx.place("study/bookcase_wall", at=((W_WALL + E_WALL) / 2, N_WALL, 0), id=L, params={"to": 3.05}); m = _mod("study/bookcase_wall"); c, s1, s2, s3, s4 = m.SHELVES; f = -0.262; A = (-2.148, -1.291, -0.411, 0.469, 1.352); Z = (-1.352, -0.469, 0.411, 1.291, 2.148)      # left and right ends of the shelves
    # hi-fi: player in the niche, loudspeakers either side, amplifier to the right
    ctx.place("study/record_player", on=L, at=(0.0, -0.264, c + E), id="record_player", params={"n": 2}, open={"cover": 0.98}); H = "study/hifi"
    ctx.place(H, on=L, at=(-0.605, -0.262, c + E), rot=7, id="speaker_left", params={"kind": "speaker", "side": 1}); ctx.place(H, on=L, at=(0.605, -0.262, c + E), rot=-7, id="speaker_right", params={"kind": "speaker", "side": -1}); ctx.place(H, on=L, at=(1.030, -0.266, c + E), rot=-2, id="amplifier", params={"kind": "amp"})
    # a brass library light over every bay, on with the reading lamp; the ladder rolls on its rail from the right bay to the left as far as the armchair lets it
    for i, x in enumerate(m.BAYS): ctx.place("fine/g_library_light", on=L, at=(x, -0.3012, m.LIGHT), id=f"library_light_{i}", params={"w": 0.40, "group": "f1_study_accent", "watts": 2.4})
    ctx.place("fine/g_ladder", at=((W_WALL + E_WALL) / 2, N_WALL, 0), id="library_ladder", params={"y": m.RAIL[0], "z": m.RAIL[1]})
    # records: rows in the open base, sleeves leaning against the back of the shelf, two lying in the last bay
    R = "study/record"; r0, r1 = m.REC; ctx.place("study/record_row", on=L, at=(-0.418, -0.400, r0 + 0.0002), id="records_a", params={"fill": 0.380, "first": 0}, seed=1); ctx.place("study/record_row", on=L, at=(0.016, -0.400, r0 + 0.0002), id="records_b", params={"fill": 0.372, "first": 97}, seed=2); ctx.place("study/record_row", on=L, at=(-0.418, -0.400, r1 + 0.0002), id="records_c", params={"fill": 0.392, "first": 38}, seed=3)
    ctx.place("study/record_row", on=L, at=(0.016, -0.400, r1 + 0.0002), id="records_d", params={"fill": 0.273, "first": 132}, seed=4); a = 9.0; sa, ca = math.sin(math.radians(a)), math.cos(math.radians(a)); y = -0.0145 - 0.315 * sa - 0.0042
    for i, n in enumerate((7, 5, 1, 0, 2)): ctx.place(R, on=L, at=(-1.055 + (-0.012, 0.010, -0.005, 0.014, -0.002)[i], y - i * 0.0044 / ca, c + 0.0008), rot=(-a, 0, 0), id=f"record_{n}", params={"n": n})
    for i, n in enumerate((3, 6, 4)): ctx.place(R, on=L, at=(1.77 + 0.006 * i, -0.225 - 0.004 * i, c + E + i * 0.0042), rot=(3, -5, 2)[i], id=f"record_{n}", params={"n": n, "pose": "flat"})
    # counter: big books and things
    t = pile(ctx, L, -1.90, -0.235, c, [16, 111, 123], "bk_c0", 5); ctx.place(K, on=L, at=(-1.90, -0.235, t + E), rot=-24, id="study_knot", params={"kind": "knot"}); ctx.place("study/globe", on=L, at=(-1.565, -0.240, c + E), rot=-18, id="globe")
    ctx.place(K, on=L, at=(2.055, -0.165, c + E), rot=-14, id="study_photo_1", params={"kind": "frame", "n": 1}); ctx.place(K, on=L, at=(1.482, -0.238, c + E), rot=9, id="study_box", params={"kind": "box", "n": 0})
    # first shelf: the books one reaches for, all of them loose in the three bays on the right
    solid(ctx, L, A[0], Z[0], f, s1, mixed(3, (9, 4), (21, 3)), "row_a1", 1, 9)
    row(ctx, L, A[1], f, s1, [0, 6, 112, 20, 23, 30, 101, 32, 8, 12, 104, 31, 3, 126, 25, 38], "bk_b1", 9); ctx.place(K, on=L, at=(-0.572, -0.165, s1 + E), rot=9, id="study_arch", params={"kind": "arch"})
    row(ctx, L, A[3], f, s1, [18, 34, 100, 7, 21, 33, 119, 36, 22, 14, 130, 28, 24], "bk_d1", 10); ctx.place(V, on=L, at=(1.165, -0.155, s1 + E), rot=20, id="study_jar", params={"kind": "jar", "scale": 0.92})
    row(ctx, L, A[4], f, s1, [1, 11, 118, 4, 10, 17, 108, 35, 19, 2, 115, 5, 27, 116, 39, 9, 125], "bk_e1", 8); ctx.place("study/shelf_plant", on=L, at=(1.982, -0.202, s1 + E), id="study_plant", params={"edge": 0.095, "drop": 0.33, "back": 0.180}, seed=3)
    # second shelf (also above the niche)
    ctx.place(K, on=L, at=(-2.02, -0.160, s2 + E), rot=7, id="study_photo_2", params={"kind": "frame", "n": 2}); solid(ctx, L, -1.875, Z[0], f, s2, mixed(17, (8, 3)), "row_a2", 2, 7)
    solid(ctx, L, A[1], -0.700, f, s2, mixed(40, (13, 4)), "row_b2", 3); t = pile(ctx, L, -0.580, -0.170, s2, [128, 37], "bk_b2", 3); ctx.place(K, on=L, at=(-0.580, -0.165, t + E), rot=33, id="study_stones", params={"kind": "stones"})
    solid(ctx, L, A[2], 0.130, f, s2, mixed(55), "row_c2", 4, 11); ctx.place(V, on=L, at=(0.275, -0.155, s2 + E), rot=0, id="study_bottle", params={"kind": "bottle", "glaze": "liv_ceramic_black", "scale": 0.94})
    solid(ctx, L, A[3], Z[3], f, s2, mixed(8, (14, 3), (22, 4)), "row_d2", 5)
    ctx.place(K, on=L, at=(1.485, -0.165, s2 + E), rot=-11, id="study_photo_3", params={"kind": "frame", "n": 1}); solid(ctx, L, 1.640, Z[4], f, s2, mixed(30, (5, 4)), "row_e2", 6, 8)
    # third and fourth shelf: smaller books, boxes, a few things
    o = dict(room=0.258); solid(ctx, L, A[0], Z[0], f, s3, mixed(23, (12, 3)), "row_a3", 7, 8, **o); solid(ctx, L, -1.030, Z[1], f, s3, mixed(48), "row_b3", 8, **o); ctx.place(K, on=L, at=(-1.168, -0.165, s3 + E), rot=-8, id="study_box_2", params={"kind": "box", "n": 1})
    solid(ctx, L, A[2], Z[2], f, s3, mixed(62, (7, 4)), "row_c3", 9, 0, **o); solid(ctx, L, A[3], 1.000, f, s3, mixed(12), "row_d3", 10, 9, **o); ctx.place(V, on=L, at=(1.145, -0.155, s3 + E), rot=10, id="study_moon", params={"kind": "moon", "scale": 0.78}); solid(ctx, L, A[4], Z[4], f, s3, mixed(36, (17, 3)), "row_e3", 11, 6, **o)
    o = dict(room=0.226)
    for i, (x, x1, k, p, w) in enumerate(((A[0], -1.690, 5, (), 7), (A[1], Z[1], 27, ((9, 3),), 0), (-0.110, Z[2], 44, (), 0), (A[3], Z[3], 58, ((16, 4),), 8), (A[4] + 0.02, Z[4], 69, (), 9))): solid(ctx, L, x, x1, f, s4, mixed(k, *p, step=31), f"row_{'abcde'[i]}4", 12 + i, w, **o)
    ctx.place(V, on=L, at=(-1.520, -0.158, s4 + E), rot=0, id="study_bowl", params={"kind": "bowl_wood", "scale": 0.74}); ctx.place(V, on=L, at=(-0.265, -0.160, s4 + E), rot=0, id="study_urn", params={"kind": "urn", "scale": 0.66, "glaze": "liv_ceramic_clay"})

def piano(ctx):
    P = "piano"; ctx.place("study/piano", at=(0.452, 0.905, 0), rot=90, id=P, params={"fall": 0.98}); ctx.place("study/piano_bench", at=(1.165, 0.93, 0), rot=-88, id="piano_bench")
    # the open score leans on the edge of the fallboard, its foot against the lip of the desk
    t = math.radians(73.2); d = (-0.98497, 0.17271); u = (0.17271, 0.98497); by, bz = -0.0982 + d[0] * 0.0582 + u[0] * 0.0009, 0.8631 + d[1] * 0.0582 + u[1] * 0.0009; ctx.place("study/sheet_music", on=P, at=(0.004, by + math.cos(t) * 0.1525, bz + math.sin(t) * 0.1525), rot=(73.2, 0, 0), id="score")
    z = 1.2070; ctx.place(K, on=P, at=(-0.52, 0.212, z + E), rot=14, id="piano_photo", params={"kind": "frame", "n": 3}); ctx.place("study/metronome", on=P, at=(0.265, 0.205, z + E), rot=-14, id="metronome")
    ctx.place(F, at=(W_WALL + 0.001, 0.905, 1.735), rot=90, id="print_lake", params={"kind": "art", "w": 0.90, "h": 0.60, "image": "study_print_lake", "mat": 0.055, "frame": "liv_walnut"}); ctx.place("fine/g_library_light", at=(W_WALL, 0.905, 2.195), rot=90, id="picture_light_piano", params={"w": 0.44, "reach": 0.17, "group": "f1_study_accent", "watts": 2.4})

def _plugged():
    """The small things of lane D laid a fixed plug and cord for the lamp ("lamp_plug") while this file had none. As long as that line stands, a second cord would be one too many."""
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "f1_study_parts", "small.py"); return os.path.exists(f) and "lamp_plug" in open(f, encoding="utf8").read()

def lamp_cord(ctx, at, rot, wall_y, upper):
    """The lamp's cord on the floor, along the wall to the receptacle in the west wall that the shell makes there (interior.auto_outlets: 0.40 m high). Same asset and behaviour as the cords of the kitchen machines."""
    import sys; sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen"); import appliances_common as ac
    C, X = _mod("kitchen/appliance_cord"), _mod("study/lamp_reading").EXIT; T = lambda r, x, y: (x * math.cos(math.radians(r)) - y * math.sin(math.radians(r)), x * math.sin(math.radians(r)) + y * math.cos(math.radians(r)))
    o = (W_WALL + 0.0058, wall_y, 0.40 + (0.0178 if upper else -0.0178) + 0.0040); tx, ty = T(90, C.TAIL[0], C.TAIL[1]); ex, ey = T(rot, X[0], X[1]); dx, dy = T(rot, 0, 1); a, b = (at[0] + ex, at[1] + ey, X[2], dx, dy), (o[0] + tx, o[1] + ty, o[2] + C.TAIL[2]); q = []
    for x, y, z in reversed(ac.drape(a, b, 0.0034, bow=0.030, seed=4, side=-1)): lx, ly = T(-90, x - o[0], y - o[1]); q.append([round(lx, 4), round(ly, 4), round(max(z, 0.0034) - o[2], 4)])
    ctx.place("kitchen/appliance_cord", at=tuple(round(v, 5) for v in o), rot=90, id="cord_lamp_reading", params={"path": q, "of": "lamp_reading", "exit": [round(v, 4) for v in X], "earth": False, "mat": "study_cord", "floor": round(0.0034 - o[2], 4)})

def reading(ctx):
    ctx.place("living/rug", at=(2.24, 2.55, 0), rot=90, id="rug_study", params={"kind": "foyer", "size": [2.30, 2.84]}); a = math.radians(52); fx, fy = math.sin(a), -math.cos(a); cx, cy = 0.985, 3.345
    ctx.place("study/armchair", at=(cx, cy - 0.035, 0.0018), rot=(-0.36, 0, 52), id="armchair_study");          # front feet on the rug (3.5 mm higher), rear feet on the boards
    ctx.place("study/armchair", at=(cx + fx * 0.97, cy + fy * 0.97, 0.004), rot=47, id="footstool", params={"ottoman": True}); ctx.place("study/lamp_reading", at=(0.405, 3.845, 0), rot=52, id="lamp_reading", params={"group": "f1_study_accent", "grommet": not _plugged()}, open={"head": 0.52})
    if not _plugged(): lamp_cord(ctx, (0.405, 3.845), 52, 3.4658, False)
    # the evening book lies beside the chair
    S = "side_table_study"; ctx.place(F, at=(0.455, 2.765, 0), rot=18, id=S, params={"kind": "side_table"}); z = 0.520; pile(ctx, S, 0.070, 0.045, z, [13], "bk_table_study", -24); ctx.place(K, on=S, at=(-0.108, -0.066, z + E), rot=20, id="study_coaster", params={"kind": "coaster"}); ctx.place(K, on=S, at=(-0.075, 0.110, z + E), rot=70, id="study_candle", params={"kind": "candle", "n": 1}); ctx.place("study/glasses", on=S, at=(0.066, 0.040, z + E + _size(13)[2] + E), rot=-52, id="reading_glasses")

def corner(ctx):
    C = "bookcase_oak"; ctx.place("study/bookcase", at=(3.945, S_WALL + 0.018 + 0.150, 0), rot=180, id=C); s = _mod("study/bookcase").SHELVES; f = -0.118; x0, x1 = -0.524, 0.524; o = dict(deep=0.226)
    solid(ctx, C, x0, 0.10, f, s[0], mixed(66, (0, 5), step=35), "row_o0", 20, 0, 0.33, **o); ctx.place(K, on=C, at=(0.345, -0.012, s[0] + E), rot=-4, id="oak_box_1", params={"kind": "box", "n": 0})
    solid(ctx, C, x0, x1, f, s[1], mixed(11, (15, 4), step=31), "row_o1", 21, 7, 0.318, **o); row(ctx, C, x0, f, s[2], [126, 100, 104, 112, 107, 115, 101, 119, 108, 103], "bk_o2", 9); ctx.place(V, on=C, at=(0.345, -0.010, s[2] + E), rot=30, id="oak_vase", params={"kind": "urn", "scale": 0.86, "glaze": "liv_ceramic_clay"})
    ctx.place(K, on=C, at=(-0.37, -0.010, s[3] + E), rot=10, id="oak_photo", params={"kind": "frame", "n": 2}); solid(ctx, C, -0.21, x1, f, s[3], mixed(33, (10, 3), step=31), "row_o3", 22, 9, 0.298, **o); solid(ctx, C, x0, 0.30, f, s[4], mixed(50, (12, 4), step=31), "row_o4", 23, 6, 0.253, **o)
    solid(ctx, C, x0 + 0.05, -0.18, f, s[5], [[100, 112, 104]], "row_o5", 24, 0, 0.139, **o); ctx.place(V, on=C, at=(0.24, -0.015, s[5] + E), rot=0, id="oak_dish", params={"kind": "dish"}); ctx.place(V, on=C, at=(-0.30, -0.005, 1.9200 + E), rot=0, id="oak_bowl", params={"kind": "bowl", "glaze": "liv_ceramic_black", "scale": 0.92}); ctx.place("study/shelf_plant", on=C, at=(0.30, -0.048, 1.9200 + E), id="oak_plant", params={"edge": 0.110, "drop": 0.42, "back": 0.190, "color": "raw"}, seed=8)
    ctx.place("green/house_plant", at=(2.86, 0.52, 0), rot=60, id="study_fig", params={"kind": "rubber"}, seed=4); ctx.place(F, at=(E_WALL - 0.001, 1.22, 1.62), rot=-90, id="print_poster", params={"kind": "art", "w": 0.50, "h": 0.75, "image": "study_print_poster", "mat": 0.045, "frame": "liv_oak"})

def shades(ctx):
    """Two equal relaxed Roman shades on the head casings (22 mm thick, up to z 2.555): same linen, same drop, so both windows end in one line."""
    for id, at, rot, w in (("roman_study_s", (2.30, S_WALL + 0.0222, 2.545), 180, 2.08), ("roman_study_w", (W_WALL + 0.0222, 2.40, 2.545), 90, 1.68)): ctx.place("fine/g_roman_shade", at=at, rot=rot, id=id, params={"w": w, "drop": 0.45})

def layout(ctx):
    library(ctx); piano(ctx); reading(ctx); corner(ctx); shades(ctx)
