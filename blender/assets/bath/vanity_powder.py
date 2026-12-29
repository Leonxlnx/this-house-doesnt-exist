"""Powder room vanity 0.92 wide in walnut: four legs, a closed body with two framed doors, a slatted shelf near the floor, marble top with one basin. Every board is its own piece of the veneer: cathedrals in the door and side panels, calm grain in the frames, end grain on slats and feet.
Origin: finished wall on the floor, middle, front -Y. Counter 0.892 high, 0.562 deep, 0.945 wide. Basin at x 0, y -0.322; faucet at y -0.098; shelf top z 0.158."""
import os, sys, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bath_fixtures_common as bc
from bath_fixtures_common import skin, sc, board
META = {"id": "vanity_powder", "size": [0.945, 0.562, 0.992], "room": "f1_powder"}
W, LEG, Z0, SHELF = 0.920, 0.044, 0.330, 0.158; SINKS = (0.0,)

def leg(ctx, color, x, y, sx, sy, i):
    """Square leg, tapered on the two inner sides below the body, on a 2 mm felt pad."""
    R = []; h = LEG / 2; w = bc.wood_of(color)
    for z, t in ((0.0020, 0.0125), (0.0034, 0.0106), (0.0060, 0.0100), (Z0 - 0.03, 0.0), (0.60, 0.0), (bc.CAB_H - 0.0005, 0.0)):
        a, b = (-h + (t if sx > 0 else 0), h - (t if sx < 0 else 0)), (-h + (t if sy > 0 else 0), h - (t if sy < 0 else 0)); R.append([(x + p, y + q, z) for p, q in sc.rrect(a[0], a[1], b[0], b[1], 0.0016, 3, 2, 2)])
    o = skin("leg", R, ctx.mat(w["key"] + ("", "_b", "_c", "")[i] if w else color), None, cap0=True, cap1=True); hl.uv_box(o, "z", 51 + i)
    if w:
        for l in o.data.uv_layers["UVMap"].data: l.uv = (l.uv[0] * 0.55 + w["calm"][i % 3] - 0.02, l.uv[1])          # a leg is narrow: straight grain only
        bc.end_grain(ctx, o, w, "z", 60 + i)
    return o

def build(ctx, seed=0, color="bath_fixtures_walnut", stone="bath_fixtures_marble_top", pull="k_brass", kind="oval", id=None):
    root = ctx.root("vanity_powder"); H, yf = bc.CAB_H, bc.YF; xl, y0, y1 = W / 2 - LEG / 2, yf - 0.020 + LEG / 2, -0.001 - LEG / 2; iw = W - 2 * LEG; P = []; B = lambda name, size, at, grain, key, fig=False, **k: board(ctx, name, size, at, color, root, grain, ("pw", key, seed), fig, 0.0013, 2, **k)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x, y = sx * xl, y0 if sy < 0 else y1; P.append(leg(ctx, color, x, y, sx, sy, i)); hl.box("pad", (0.022, 0.022, 0.0024), (x - sx * 0.005, y - sy * 0.005, 0.0012), ctx.mat("k_rubber_black"), root, 0); ctx.col(root, (LEG, LEG, H), (x, y, H / 2))
    L = hl.join(P, "legs"); L.parent = root
    with bc.style(pull, True) as cc:
        bc.bay(ctx, root, 0, iw, Z0, H, shelves=()); rail = 0.040
        B("rail_top", (iw - 0.001, 0.0200, rail), (0, yf - 0.0095, H - rail / 2 - 0.0005), "x", 1); B("rail_low", (iw - 0.001, 0.0200, 0.030), (0, yf - 0.0095, Z0 + 0.015), "x", 2)
        cc.doors2(ctx, root, "door", iw, Z0 + 0.030, H - rail, yf, color, "top", "vanity")
    for s in (-1, 1):          # framed sides between the legs, set back 6 mm
        x = s * (W / 2 - 0.006 - 0.009); D = y1 - y0 - LEG; yc = (y0 + y1) / 2; hz = H - Z0; B("side", (0.0100, D + 0.002, hz - 0.08), (x - s * 0.004, yc, Z0 + hz / 2), "z", (3, s), 2 if s > 0 else 1)
        for q, z in enumerate((Z0 + 0.022, H - 0.0225)): B("side_rail", (0.0180, D + 0.0008, 0.044), (x, yc, z), "y", (4, s, q))
        ctx.col(root, (0.02, D, hz), (x, yc, Z0 + hz / 2)); B("low_rail", (0.0200, D + 0.006, 0.0340), (s * xl, yc, SHELF - 0.0360), "y", (5, s))
    for q, y in enumerate((y0, y1)): B("low_rail", (iw + 0.010, 0.0200, 0.0340), (0, y, SHELF - 0.0360), "x", (6, q))
    n = 7; a, b = y0 - 0.010, y1 + 0.010; p = (b - a) / n          # slats: gaps differ by a hair; the first and the last lie on the front and back rail between the legs, the others on the side rails (x 0.428 to 0.448)
    S = [B("shelf", (iw + (0.012 if i in (0, n - 1) else 0.054), p - 0.012, 0.0190), (0, a + p * (i + 0.5) + 0.0006 * ((i * 5) % 3 - 1), SHELF - 0.0095), "x", (7, i), ends=True) for i in range(n)]; hl.join(S, "shelf"); ctx.col(root, (W - 0.05, b - a, 0.019), (0, (a + b) / 2, SHELF - 0.0095))
    bc.counter(ctx, root, W + 0.025, stone, SINKS, kind, seed=8 + seed); bc.hang(root, 3 + seed); return root
