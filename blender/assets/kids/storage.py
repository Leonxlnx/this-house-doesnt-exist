"""Furniture of the kid's room, bought in three different years. kind:
nightstand (0.38 x 0.36, top at 0.50, one drawer over an open niche, painted white), bookcase (0.80 x 0.28 x 1.10, white, three levels), toy_shelf (1.40 x 0.36 x 0.82, beech, 4 x 2 open boxes, on low feet),
chest (0.85 x 0.46 x 0.48, painted grey blue at home, hinged lid that closes softly, wooden letters T H E O, the E sits crooked), dresser (0.90 x 0.45 x 0.80, old oak, two small drawers over two wide ones, knobs replaced once).
Origin: middle of the footprint, front to -Y. The numbers the layout needs: TOP, NICHE_Z, SHELF_Z, SHELF_TOP, cell(col, row), CHEST_IN, DRAWERS."""
from kid_common import *
META = {"id": "storage", "size": [1.40, 0.36, 0.82], "room": "f2_kid"}
TOP = {"nightstand": 0.500, "bookcase": 1.100, "toy_shelf": 0.820, "chest": 0.480, "dresser": 0.800}
G = 0.0025                                                                     # gap round a drawer front

# ---------------------------------------------------------------- nightstand: sides 16 mm to the floor, niche floor 0.090, drawer above 0.316
N_W, N_D, N_T = 0.38, 0.36, 0.016; NICHE_Z = 0.090; N_DRAWER = (0.318 + 0.482) / 2, 0.482 - 0.318 - 2 * G          # middle and height of the drawer front
def nightstand(ctx, k, root, **_):
    m = ctx.mat("wood_painted_white"); H = TOP["nightstand"]; P = [panel("top", (N_W + 0.012, N_D + 0.008, 0.018), (0, -0.002, H - 0.009), m, "x", 1, 0.004)]
    for s in (-1, 1): P.append(panel("side", (N_T, N_D - 0.004, H - 0.018), (s * (N_W - N_T) / 2, 0.002, (H - 0.018) / 2), m, "z", 2 + s))
    iw = N_W - 2 * N_T; P += [panel("floor", (iw, N_D - 0.012, 0.016), (0, 0.002, NICHE_Z - 0.008), m, "x", 5), panel("mid", (iw, N_D - 0.012, 0.016), (0, 0.002, 0.310), m, "x", 6), panel("back", (iw, 0.006, H - 0.018 - 0.074), (0, N_D / 2 - 0.005, (0.074 + H - 0.018) / 2), m, "x", 7, 0), panel("kick", (iw, 0.014, 0.050), (0, -N_D / 2 + 0.030, 0.049), m, "x", 8)]
    join_at(P, "nightstand_body", root); drawer(k, root, "kid_nightstand_drawer", iw - 2 * G, N_DRAWER[1], N_D - 0.030, (0, -N_D / 2 + 0.004, N_DRAWER[0]), "wood_painted_white", "cabinet_white", 0.22, "nightstand drawer", seed=11)
    ctx.col(root, (N_W + 0.012, N_D + 0.008, 0.018), (0, -0.002, H - 0.009))
    for s in (-1, 1): ctx.col(root, (N_T, N_D - 0.004, H - 0.018), (s * (N_W - N_T) / 2, 0.002, (H - 0.018) / 2))
    for z in (NICHE_Z - 0.008, 0.310): ctx.col(root, (iw, N_D - 0.012, 0.016), (0, 0.002, z))
    ctx.col(root, (iw, 0.006, H - 0.092), (0, N_D / 2 - 0.005, (0.074 + H - 0.018) / 2)); return root

# ---------------------------------------------------------------- bookcase: boards 18 mm
B_W, B_D, B_T = 0.80, 0.28, 0.018; SHELF_Z = (0.078, 0.418, 0.738, 1.100)                                             # upper sides of the boards, the last one is the top
def bookcase(ctx, k, root, **_):
    m = ctx.mat("cabinet_white"); H = TOP["bookcase"]; iw = B_W - 2 * B_T; P = [panel("side", (B_T, B_D, H), (s * (B_W - B_T) / 2, 0, H / 2), m, "z", 2 + s) for s in (-1, 1)]
    P += [panel("board", (iw, B_D - 0.008 - (0.004 if 0 < i < 3 else 0), B_T), (0, -0.002 + (0.002 if 0 < i < 3 else 0), z - B_T / 2 - (0.0 if i < 3 else 0.0006)), m, "x", 6 + i) for i, z in enumerate(SHELF_Z)]
    P += [panel("back", (iw, 0.004, H - 0.066), (0, B_D / 2 - 0.004, 0.066 + (H - 0.066) / 2 - 0.001), m, "z", 12, 0), panel("kick", (iw, 0.012, 0.058), (0, -B_D / 2 + 0.032, 0.030), m, "x", 13)]; P += [k.c(hl.cyl("screw", 0.0040, 0.0006, (s * (B_W / 2 + 0.0004) - (0.0006 if s < 0 else 0), y, z - B_T / 2), None, None, 0, 12, axis="x"), "kgrey") for s in (-1, 1) for z in SHELF_Z[1:3] for y in (-0.10, 0.10)]
    join_at(P, "bookcase_body", root)
    for s in (-1, 1): ctx.col(root, (B_T, B_D, H), (s * (B_W - B_T) / 2, 0, H / 2))
    for z in SHELF_Z: ctx.col(root, (iw, B_D - 0.008, B_T), (0, -0.002, z - B_T / 2))
    ctx.col(root, (iw, 0.006, H - 0.066), (0, B_D / 2 - 0.004, 0.066 + (H - 0.066) / 2)); return root

# ---------------------------------------------------------------- toy shelf: 4 columns of 0.3275, rows from 0.076 and 0.439
T_W, T_D, T_T = 1.40, 0.36, 0.018; CW = (T_W - 5 * T_T) / 4; ROW_Z = (0.076, 0.439); T_IN = 0.334; T_UP = 0.359          # clear height of the lower and the upper row
def cell(col, row): return (-T_W / 2 + T_T + CW / 2 + col * (CW + T_T), ROW_Z[row])
def toy_shelf(ctx, k, root, **_):
    m = ctx.mat("kid_beech"); H = TOP["toy_shelf"]; z0 = ROW_Z[0] - T_T; P = [panel("top", (T_W + 0.010, T_D + 0.006, 0.022), (0, -0.001, H - 0.011), m, "x", 1, 0.0045), panel("floor", (T_W - 2 * T_T, T_D - 0.010, T_T), (0, 0.001, z0 + T_T / 2), m, "x", 2), panel("mid", (T_W - 2 * T_T, T_D - 0.012, T_T), (0, 0.002, ROW_Z[1] - T_T / 2), m, "x", 3)]
    ht = H - 0.022 - z0
    for s in (-1, 1): P.append(panel("side", (T_T, T_D - 0.004, ht), (s * (T_W - T_T) / 2, 0.001, z0 + ht / 2), m, "z", 4 + s))
    for i in range(3):
        x = -T_W / 2 + T_T * 1.5 + CW + i * (CW + T_T)
        for z, h, q in ((ROW_Z[0], ROW_Z[1] - T_T - ROW_Z[0], 0), (ROW_Z[1], H - 0.022 - ROW_Z[1], 1)): P.append(panel("post", (T_T, T_D - 0.014, h), (x, 0.003, z + h / 2), m, "z", 8 + i * 2 + q))
    P.append(panel("back", (T_W - 0.012, 0.005, ht), (0, T_D / 2 - 0.0035, z0 + ht / 2), ctx.mat("cabinet_white"), "x", 20, 0))
    for sx in (-1, 0, 1):
        for sy in (-1, 1): P.append(hl.cyl("foot", 0.019, z0, (sx * (T_W / 2 - 0.055), sy * (T_D / 2 - 0.050), 0), m, None, 0.002, 20, r2=0.023))
    join_at(P, "toy_shelf_body", root); ctx.col(root, (T_W + 0.010, T_D + 0.006, 0.022), (0, -0.001, H - 0.011)); ctx.col(root, (T_W, T_D - 0.010, T_T), (0, 0.001, z0 + T_T / 2)); ctx.col(root, (T_W - 2 * T_T, T_D - 0.012, T_T), (0, 0.002, ROW_Z[1] - T_T / 2)); ctx.col(root, (T_W, 0.007, ht), (0, T_D / 2 - 0.0035, z0 + ht / 2))
    for x in [-T_W / 2 + T_T / 2 + i * (CW + T_T) for i in range(5)]: ctx.col(root, (T_T, T_D - 0.010, ht), (x, 0.002, z0 + ht / 2))
    for sx in (-1, 0, 1): ctx.col(root, (0.040, T_D - 0.06, z0), (sx * (T_W / 2 - 0.055), 0, z0 / 2))
    return root

# ---------------------------------------------------------------- chest: walls 18 mm, floor of the inside at CHEST_IN[2]
C_W, C_D, C_H, C_T = 0.85, 0.46, 0.480, 0.018; CHEST_IN = (C_W - 2 * C_T, C_D - 0.010 - 2 * C_T, 0.066); LID_T = 0.020
def chest(ctx, k, root, **_):
    m = ctx.mat("kid_paint"); hw = C_H - LID_T - 0.004; d = C_D - 0.010; P = [panel("wall", (C_W - 0.012, C_T, hw - 0.030), (0, s * (d - C_T) / 2, 0.030 + (hw - 0.030) / 2), m, "x", 2 + s, 0.002) for s in (-1, 1)]
    P += [panel("side", (C_T, d, hw), (s * (C_W - 0.012 - C_T) / 2 + s * 0.0004, 0, hw / 2), m, "y", 5 + s, 0.002) for s in (-1, 1)]; P.append(panel("floor", (C_W - 0.012 - 2 * C_T, d - 2 * C_T, 0.012), (0, 0, CHEST_IN[2] - 0.006), ctx.mat("cabinet_white"), "x", 9, 0))
    # a base board all round, worn shoes have been kicked against it
    P += [panel("base", (C_W - 0.012, 0.008, 0.055), (0, -d / 2 - 0.0035, 0.0575), m, "x", 10, 0.002)]
    for i, (ch, c, x, z, a) in enumerate((("T", "pred", -0.235, 0.248, -2.0), ("H", "pyellow", -0.082, 0.251, 1.5), ("E", "pgreen", 0.071, 0.240, -11.0), ("O", "porange", 0.224, 0.250, 0.0))): P.append(k.c(hl.text("letter", ch, 0.135, 0.0080, (x, -d / 2 - 0.0036, z), rot=(90, a, 0)), c))
    join_at(P, "chest_body", root)
    L = [panel("lid", (C_W, C_D, LID_T), (0, -C_D / 2 + 0.004, LID_T / 2), m, "x", 21, 0.0045), panel("batten", (C_W - 0.16, 0.030, 0.014), (0, -C_D + 0.075, -0.0068), m, "x", 22)]; L += [k.c(hl.cyl("barrel", 0.0052, 0.060, (s * 0.27, 0.0045, 0.0004), None, None, 0.0006, 14, axis="x", origin="center"), "ksteel") for s in (-1, 1)]
    y = d / 2 + 0.001; lid = join_at(L, "chest_lid", root, (0, y, hw + 0.004)); ctx.hs(lid, {"joint": "hinge", "axis": "-x", "min": 0, "max": 86, "name": "toy chest lid", "feel": "lid", "soft": True, "mass": 3.4, "part": "lid"}); ctx.col(lid, (C_W, C_D, LID_T), (0, -C_D / 2 + 0.004, LID_T / 2))
    for s in (-1, 1): ctx.col(root, (C_W - 0.012, C_T, hw - 0.030), (0, s * (d - C_T) / 2, 0.030 + (hw - 0.030) / 2)); ctx.col(root, (C_T, d, hw), (s * (C_W - 0.012 - C_T) / 2, 0, hw / 2))
    ctx.col(root, (C_W - 0.012, d, 0.020), (0, 0, CHEST_IN[2] - 0.010)); return root

# ---------------------------------------------------------------- dresser: openings from below 0.236, 0.236, 0.180, rails 18 mm
R_W, R_D, R_T = 0.90, 0.45, 0.018; _z0 = 0.090; _o = (0.236, 0.236, 0.180)
DRAWERS = {}                                                                   # name -> (x, z of the inside floor, inner width, inner depth)
def _rows():
    z = _z0; out = []
    for h in _o: out.append((z + h / 2, h - 2 * G)); z += h + R_T
    return out
for _i, (_z, _h) in enumerate(_rows()):
    if _i < 2: DRAWERS[("bottom", "middle")[_i] + " drawer"] = (0.0, drawer_floor(_z, _h), R_W - 2 * R_T - 0.055, R_D - 0.075)
    else:
        for _s, _n in ((-1, "left"), (1, "right")): DRAWERS[f"top {_n} drawer"] = (_s * (R_W - 3 * R_T) / 4 + _s * R_T / 2, drawer_floor(_z, _h), (R_W - 3 * R_T) / 2 - 0.055, R_D - 0.075)

def dresser(ctx, k, root, **_):
    m = ctx.mat("oak_furniture"); H = TOP["dresser"]; d = R_D - 0.012; iw = R_W - 2 * R_T; P = [panel("top", (R_W + 0.012, R_D, 0.022), (0, 0, H - 0.011), m, "x", 1, 0.005)]
    P += [panel("side", (R_T, d, H - 0.022), (s * (R_W - R_T) / 2, 0.004, (H - 0.022) / 2), m, "z", 2 + s) for s in (-1, 1)]; P.append(panel("back", (iw, 0.006, H - 0.022 - _z0 + R_T), (0, R_D / 2 - 0.008, (_z0 - R_T + H - 0.022) / 2), m, "x", 6, 0))
    z = _z0 - R_T
    for i in range(3): P.append(panel("rail", (iw, d - 0.02 if i == 0 else 0.060, R_T), (0, 0 if i == 0 else 0.004 - d / 2 + 0.030, z + R_T / 2), m, "x", 8 + i)); z += R_T + _o[i]
    P.append(panel("post", (R_T, 0.060, _o[2]), (0, 0.004 - d / 2 + 0.030, H - 0.022 - _o[2] / 2), m, "z", 14)); P.append(hl.extrude("apron", [(-iw / 2, 0), (iw / 2, 0), (iw / 2, -0.055), (iw / 2 - 0.05, -0.055), (iw / 2 - 0.09, -0.024), (-iw / 2 + 0.09, -0.024), (-iw / 2 + 0.05, -0.055), (-iw / 2, -0.055)], 0.016, (0, 0.004 - d / 2 + 0.018, _z0 - R_T), m, None, 0.001, 1, plane="xz"))
    join_at(P, "dresser_body", root); y = 0.004 - d / 2 + 0.0015
    for i, (zc, h) in enumerate(_rows()):
        if i < 2: drawer(k, root, f"kid_dresser_{i}", iw - 2 * G, h, d - 0.030, (0, y, zc), "oak_furniture", "cabinet_white", 0.30, ("bottom", "middle")[i] + " drawer", knobs=(-0.262, 0.262), knob="oak_furniture" if i else "kid_beech", seed=30 + i * 9)
        else:
            w = (iw - R_T) / 2 - 2 * G
            for s, n in ((-1, "left"), (1, "right")): drawer(k, root, f"kid_dresser_2{n[0]}", w, h, d - 0.030, (s * (iw + R_T) / 4, y, zc), "oak_furniture", "cabinet_white", 0.30, f"top {n} drawer", knob="oak_furniture", seed=50 + s * 7)
    ctx.col(root, (R_W + 0.012, R_D, 0.022), (0, 0, H - 0.011)); ctx.col(root, (iw, 0.008, H - 0.1), (0, R_D / 2 - 0.008, 0.07 + (H - 0.1) / 2)); ctx.col(root, (iw, d, R_T), (0, 0, _z0 - R_T / 2))
    for s in (-1, 1): ctx.col(root, (R_T, d, H - 0.022), (s * (R_W - R_T) / 2, 0.004, (H - 0.022) / 2))
    return root

build = assembler({f.__name__: f for f in (nightstand, bookcase, toy_shelf, chest, dresser)})
