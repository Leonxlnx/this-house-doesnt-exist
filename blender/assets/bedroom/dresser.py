"""Six-drawer dresser in solid walnut: glued top, mitred case with a shadow gap, inset fronts of one long board per row, brass knobs, tapered legs on a low base.
Six working drawers (nightstand.drawer). Numbers for the layout: floor_z(row), X (centre of the columns)."""
import math
import hl
from bed_common import board_top, join_at, leg, recut
from nightstand import WOOD, drawer
META = {"id": "dresser", "size": [1.52, 0.48, 0.84], "room": "f2_primary"}
W, D, H, T = 1.52, 0.48, 0.84, 0.026; ZB, SIDE, MID, GAP = 0.170, 0.022, 0.024, 0.0025; ROWS = (0.222, 0.208, 0.180)
X = [-(W - 2 * SIDE - 0.02) / 4 - MID / 4, (W - 2 * SIDE - 0.02) / 4 + MID / 4]
def _rows():
    z, out = ZB + 0.020 + GAP, []
    for h in ROWS: out.append((z, h)); z += h + 2 * GAP + 0.006
    return out
def floor_z(row): return _rows()[row][0] + 0.014 + 0.014          # upper side of the drawer bottom
def floor_size(): return ((W - 2 * SIDE - 0.02 - MID) / 2 - 2 * GAP - 0.055, D - 0.10)

def build(ctx, seed=0, wood="walnut"):
    root = ctx.root("dresser"); wd, end = (ctx.mat(q) for q in WOOD[wood]); s0 = seed * 41 + 7; P = []; hx, hy = W / 2 - 0.010, D / 2 - 0.010; zt = H - T; hc = zt - ZB; zc = (zt + ZB) / 2
    P.append(board_top("top", hl.rounded_rect(W, D, 0.006, 3), T, 3, wd, end, None, (0, 0, H), edge=0.0035, seed=s0, grain="x"))
    for s in (-1, 1): P.append(hl.box("side", (SIDE, 2 * hy, hc), (s * (hx - SIDE / 2), 0, zc), wd, None, 0.0015, 2, grain="z", seed=s0 + s + 2))
    iw = 2 * (hx - SIDE); P.append(hl.box("floor", (iw + 0.002, 2 * hy - 0.002, 0.020), (0, 0, ZB + 0.010), wd, None, 0.0012, 1, grain="x", seed=s0 + 4)); P.append(hl.box("mid", (MID, 2 * hy - 0.006, hc - 0.018), (0, 0.003, zc + 0.009), wd, None, 0.0010, 1, grain="z", seed=s0 + 5))
    P.append(hl.box("back", (iw + 0.002, 0.008, hc - 0.01), (0, hy - 0.012, zc), wd, None, 0, grain="x", seed=s0 + 6)); cw = (iw - MID) / 2; cx = [-(cw + MID) / 2, (cw + MID) / 2]; ys = -hy + 0.0015; box = ctx.mat("oak_cabinet")
    for z, h in _rows()[:-1]:
        for x in cx: P.append(hl.box("rail", (cw + 0.002, 0.05, 0.006), (x, -hy + 0.026, z + h + GAP + 0.003), wd, None, 0.0008, 1, grain="x", seed=s0 + 8))
    B = [hl.box("apron", (2 * hx - 0.16, 0.022, 0.045), (0, y, ZB - 0.0235), wd, None, 0.002, 2, grain="x", seed=s0 + 12) for y in (-hy + 0.045, hy - 0.045)]
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): B.append(leg("leg", ZB, (0.044, 0.044), (0.026, 0.026), wd, None, (sx * (hx - 0.060), sy * (hy - 0.045), 0), (sx * 0.012, sy * 0.008), 0.003, s0 + 20 + i))
    recut(join_at(P + B, "dresser_body", root), s0 + 2); ctx.col(root, (W, D, T), (0, 0, H - T / 2)); ctx.col(root, (iw, 2 * hy, 0.02), (0, 0, ZB + 0.01)); ctx.col(root, (iw, 0.01, hc), (0, hy - 0.012, zc)); ctx.col(root, (MID, 2 * hy, hc), (0, 0, zc))
    for s in (-1, 1): ctx.col(root, (SIDE, 2 * hy, hc), (s * (hx - SIDE / 2), 0, zc))
    for sx in (-1, 1):
        for sy in (-1, 1): ctx.col(root, (0.044, 0.044, ZB), (sx * (hx - 0.060), sy * (hy - 0.045), ZB / 2))
    for r, (z, h) in enumerate(_rows()):
        h = h if r < 2 else zt - z - GAP
        for c in (0, 1): drawer(ctx, root, f"dresser_drawer_{r}{c}", cw - 2 * GAP, h, 2 * hy - 0.030, (cx[c], ys, z + h / 2), wd, box, s0 + 50 + r * 10, 0.34, end, knobs=(-cw * 0.27, cw * 0.27), knob_r=0.0138, label=("bottom", "middle", "top")[r] + (" left" if c == 0 else " right") + " drawer", cut=((0, 1, 0)[r], (0.30, 0.86, 0.95)[r] + (cx[c] if r != 1 else -cx[c]) + 0.23 * seed, r == 1))          # one board runs through both fronts of a row
    return root
