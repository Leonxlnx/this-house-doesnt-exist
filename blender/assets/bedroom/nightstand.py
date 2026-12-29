"""Nightstand in solid walnut (wood="oak" for white oak): solid top with an eased edge, two dovetailed drawers on steel runners with inset fronts, brass knobs, an open shelf below, tapered legs.
seed gives another grain. Things inside the drawers are placed by the layout (inner floor of drawer k at drawer_floor(k))."""
import math, random
import hl
from bed_common import board_top, join_at, leg, np_mesh, recut
META = {"id": "nightstand", "size": [0.60, 0.44, 0.66], "room": "f2_primary"}
W, D, H, T = 0.60, 0.44, 0.660, 0.024; FRONTS = (0.140, 0.165); Z0 = 0.255; GAP = 0.0025          # drawer case from Z0 up to the top
def drawer_floor(k): return Z0 + 0.018 + GAP + 0.028 + (0 if k == 0 else FRONTS[1] + 2 * GAP + 0.007)          # upper side of the drawer bottom

def knob(ctx, name, r=0.0130, seed=0):
    """Turned brass knob: flat rose, slim neck, domed head of 2 r. Every one is screwed in at its own angle, never quite straight."""
    q = random.Random(seed); o = hl.lathe(name, [(0, 0), (0.0084, 0), (0.0088, 0.0005), (0.0086, 0.0013), (0.0066, 0.0021), (0.0056, 0.0044), (0.0054, 0.0082), (0.0060, 0.0112), (0.0082, 0.0138), (r * 0.90, 0.0160), (r * 0.985, 0.0176), (r, 0.0192), (r * 0.965, 0.0210), (r * 0.80, 0.0230), (r * 0.50, 0.0245), (0, 0.0251)], mat=ctx.mat("bed_brass"), n=24, axis="y")
    o.rotation_euler = (q.uniform(-0.010, 0.010), q.uniform(0, 6.28), q.uniform(-0.010, 0.010)); return o

def _dovetails(name, x, out, y0, y1, z0, z1, tp, n, mat, end):
    """The outer face of a drawer side (plane x, looking to `out`) with its through dovetails: the side runs to both ends as n tails, between them the end grain of the front and back board.
    Real joints, cut into the face: no strips laid on top."""
    V, F, UV, MI = [], [], [], []; p = (z1 - z0) / n
    def quad(c, m):
        c = c if out > 0 else c[::-1]; k = len(V); V.extend((x, y, z) for y, z in c); F.append([k, k + 1, k + 2, k + 3]); MI.append(m); UV.extend(((z, y) if m == 0 else (y * out, z)) for y, z in c)
    ya, yb = y0 + tp, y1 - tp; narrow, wide = 0.0024, 0.0042             # half width of a pin at the end of the side and at the shoulder (slope 1 : 7)
    quad([(ya, z0), (yb, z0), (yb, z1), (ya, z1)], 0)
    for ye, ys in ((y0, ya), (y1, yb)):
        c = [z0 + p * i for i in range(n + 1)]; turn = (lambda q: q) if ye < ys else (lambda q: [q[1], q[0], q[3], q[2]])
        for i in range(n): quad(turn([(ye, c[i] + narrow), (ys, c[i] + wide), (ys, c[i + 1] - wide), (ye, c[i + 1] - narrow)]), 0)
        for i in range(n + 1): lo, hi = (0 if i == 0 else 1), (0 if i == n else 1); quad(turn([(ye, c[i] - narrow * lo), (ys, c[i] - wide * lo), (ys, c[i] + wide * hi), (ye, c[i] + narrow * hi)]), 1)
    return np_mesh(name, V, F, UV, [mat, end], mat_index=MI, angle=30)

def drawer(ctx, root, name, w, h, depth, at, front_mat, box_mat, seed, travel, end=None, t=0.020, knobs=(0.0,), knob_r=0.0130, sides=0.0125, label=None, knob_z=0.0, box_h=None, cut=None):
    """Inset drawer: front w x h (outer face at y = 0 of the part), behind it a box with dovetailed corners, a 6 mm floor in a groove and a steel runner on each side.
    cut = (lane, V at the middle, turned) of the walnut picture. No two fronts sit alike: up to 0.3 mm smaller, 0.7 mm in or out."""
    r = random.Random(seed * 31 + 5); dw, dh = r.uniform(0, 0.0006), r.uniform(0, 0.0005); dx, dz, dy = r.uniform(-0.3, 0.3) * dw, r.uniform(-0.3, 0.3) * dh, r.uniform(-0.0007, 0.0007)
    P = [recut(hl.box("front", (w - dw, t, h - dh), (dx, dy + t / 2, dz), front_mat, None, 0.0018, 3, grain="x", seed=seed), seed, **(dict(lanes=(cut[0],), v=cut[1], turn=cut[2]) if cut else {}))]; bw, bh = w - 0.026, (box_h or h - 0.034) + 0.002; zb = -h / 2 + 0.012 + bh / 2; y0, y1 = t, depth; z0, z1 = zb - bh / 2, zb + bh / 2; pine = ctx.mat("cabinetry_oak_end")
    for s in (-1, 1):
        P.append(hl.box("side", (sides - 0.0004, y1 - y0, bh), (s * (bw - sides - 0.0004) / 2, (y0 + y1) / 2, zb), box_mat, None, 0.0012, 2, grain="y", seed=seed + 2 + s)); P.append(_dovetails("dove", s * bw / 2, s, y0 + 0.0004, y1 - 0.0004, z0 + 0.0010, z1 - 0.0010, sides, max(3, min(6, round(bh / 0.030))), box_mat, pine))
        # runner: the steel channel that rides in the case
        zr, k = zb - bh * 0.06, s * bw / 2; C = [(0.0002, -0.0080), (0.0098, -0.0080), (0.0098, -0.0052), (0.0030, -0.0052), (0.0030, 0.0052), (0.0098, 0.0052), (0.0098, 0.0080), (0.0002, 0.0080)]; o = hl.sweep("runner", [(k, y0 + 0.004, zr), (k, y1 - 0.012, zr)], [(q * s, z) for q, z in C][::s], mat=ctx.mat("stainless_brushed"), smooth_angle=30); P.append(o)
        P += [hl.lathe("screw", [(0, 0.0014), (0.0028, 0.0011), (0.0036, 0.0002), (0.0036, 0)], (k + s * 0.0030, y0 + (y1 - y0) * q, zr), ctx.mat("chrome"), None, 10, rot=(0, 0, 0 if s > 0 else 180), axis="x") for q in (0.10, 0.62)]
    P.append(hl.box("back", (bw - 2 * sides + 0.0004, sides, bh - 0.014), (0, y1 - sides / 2, zb + 0.005), box_mat, None, 0.0008, 1, grain="x", seed=seed + 5)); P.append(hl.box("infront", (bw - 2 * sides + 0.0004, sides, bh - 0.0004), (0, y0 + sides / 2, zb), box_mat, None, 0.0008, 1, grain="x", seed=seed + 6))
    P.append(hl.box("bottom", (bw - 2 * sides + 0.006, y1 - y0 - 0.014, 0.006), (0, (y0 + y1) / 2 - 0.001, z0 + 0.013), box_mat, None, 0, grain="y", seed=seed + 7))
    for i, x in enumerate(knobs): k = knob(ctx, "knob", knob_r, seed * 3 + i); k.location = (x + r.uniform(-0.0004, 0.0004), dy, knob_z + r.uniform(-0.0004, 0.0004)); P.append(k)
    o = join_at(P, name, root, at); ctx.hs(o, {"joint": "slide", "axis": "-y", "min": 0, "max": travel, "name": label or "drawer", "feel": "drawer_soft"})
    ctx.col(o, (w, t, h), (0, t / 2, 0)); ctx.col(o, (bw, y1 - y0, 0.012), (0, (y0 + y1) / 2, z0 + 0.010))
    for s in (-1, 1): ctx.col(o, (sides, y1 - y0, bh), (s * (bw - sides) / 2, (y0 + y1) / 2, zb))
    ctx.col(o, (bw, sides, bh), (0, y1 - sides, zb)); return o

WOOD = {"walnut": ("bed_walnut", "bed_walnut_end"), "oak": ("oak_furniture", "cabinetry_oak_end")}

def build(ctx, seed=0, wood="walnut"):
    root = ctx.root("nightstand"); oak, end = (ctx.mat(q) for q in WOOD[wood]); P = []; s0 = seed * 31; L = 0.034; hx, hy = W / 2 - 0.012, D / 2 - 0.010
    P.append(board_top("top", hl.rounded_rect(W, D, 0.006, 3), T, 3, oak, end, None, (0, 0, H), edge=0.0035, seed=s0, grain="x")); zt = H - T
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): P.append(leg("leg", zt, (L, L), (L * 0.66, L * 0.66), oak, None, (sx * (hx - L / 2), sy * (hy - L / 2), 0), (sx * 0.006, sy * 0.004), 0.0025, s0 + i))
    zc, hc = (Z0 + zt) / 2, zt - Z0
    for sx in (-1, 1): P.append(hl.box("side", (0.016, 2 * (hy - L) + 0.002, hc), (sx * (hx - 0.012), 0, zc), oak, None, 0.001, 1, grain="y", seed=s0 + 6 + sx))
    P.append(hl.box("back", (2 * (hx - L) + 0.002, 0.010, hc), (0, hy - 0.012, zc), oak, None, 0.001, 1, grain="x", seed=s0 + 9)); iw = 2 * (hx - L)
    for z in (Z0 + 0.009, Z0 + 0.018 + FRONTS[1] + GAP * 2 + 0.0035, ): P.append(hl.box("rail", (iw + 0.002, 0.030 if z > Z0 + 0.02 else 2 * hy - 0.03, 0.018 if z < Z0 + 0.02 else 0.007), (0, -hy + 0.016 if z > Z0 + 0.02 else 0.005, z), oak, None, 0.001, 1, grain="x", seed=s0 + 11))
    P.append(board_top("shelf", hl.rounded_rect(2 * hx - 0.030, 2 * hy - 0.026, 0.003, 2), 0.016, 3, oak, end, None, (0, 0, 0.115), edge=0.002, seed=s0 + 5, grain="x")); recut(join_at(P, "nightstand_body", root), s0 + 3); box = ctx.mat("oak_cabinet")
    z = Z0 + 0.018 + GAP; ys = -hy + 0.0015
    for k, h in ((0, FRONTS[1]), (1, FRONTS[0])): hh = h if k == 0 else zt - z - GAP; drawer(ctx, root, f"nightstand_drawer_{k}", iw - 2 * GAP, hh, 2 * hy - 0.034, (0, ys, z + hh / 2), oak, box, s0 + 40 + k * 10, 0.30, end, label="top drawer" if k else "bottom drawer", cut=(1 - k if seed % 2 else k, 0.17 + 0.53 * k + 0.31 * seed, k == 1)); z += hh + 2 * GAP + 0.007
    ctx.col(root, (W, D, T), (0, 0, H - T / 2)); ctx.col(root, (2 * hx, 2 * hy, 0.016), (0, 0, 0.107)); ctx.col(root, (2 * hx, 2 * hy, 0.018), (0, 0, Z0 + 0.009)); ctx.col(root, (2 * hx, 0.012, hc), (0, hy - 0.012, zc))
    for sx in (-1, 1): ctx.col(root, (0.020, 2 * hy, hc), (sx * (hx - 0.010), 0, zc))
    for sx in (-1, 1):
        for sy in (-1, 1): ctx.col(root, (L, L, Z0), (sx * (hx - L / 2), sy * (hy - L / 2), Z0 / 2))
    return root
