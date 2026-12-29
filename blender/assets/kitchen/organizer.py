"""Bamboo helpers inside cupboards and drawers. Origin: middle of the footprint, on the floor it stands on; front -Y.
kind "riser": spice riser with three treads, w wide; TREADS = height of every tread, ROWS = its middle (y), for the layout.
kind "tray": drawer insert w x d with a floor and walls = [(size x, size y, x, y), ...], the walls that inside_kit.tray_cells gives."""
import hl
META = {"id": "organizer", "size": [0.420, 0.162, 0.128], "room": "f1_kitchen"}
D, T, S = 0.0540, 0.0080, 0.0080; TREADS = (0.0120, 0.0700, 0.1280); ROWS = (-0.0540, 0.0, 0.0540)      # tread depth, board, side panel
H, F = 0.050, 0.005                                                                                     # insert: height, floor (as inside_kit.TRAY)

def riser(ctx, w=0.420):
    root = ctx.root("organizer_riser"); m = ctx.mat("tableware_bamboo"); P = []; z0 = 0.0
    for i, (h, y) in enumerate(zip(TREADS, ROWS)):
        e = 0.0078 * (i < 2); P.append(hl.box("tread", (w - 2 * S - 0.0002, D - 0.0002 + e, T), (0, y + e / 2, h - T / 2), m, None, 0.0012, 2, grain="x", seed=3 + i))          # runs back under the board behind it
        if h - T - z0 > 0.004: P.append(hl.box("face", (w - 2 * S - 0.0002, 0.0060, h - T - z0 - 0.0002), (0, y - D / 2 + 0.0052, (h - T + z0) / 2), m, None, 0.0004, 1, grain="x", seed=9 + i))
        z0 = h; ctx.col(root, (w, D, h), (0, y, h / 2))
    e = 0.0030; a = -1.5 * D; pts = [(a, 0.0)]; z = 0.0
    for i, h in enumerate(TREADS): pts += [(a + i * D, h + e), (a + (i + 1) * D, h + e)]
    pts.append((a + 3 * D, 0.0)); q = [pts[0]]
    for p in pts[1:]: q.append(p) if abs(p[0] - q[-1][0]) + abs(p[1] - q[-1][1]) > 1e-6 else None
    for s in (-1, 1): P.append(hl.extrude("side", q, S, (s * (w - S) / 2 - S / 2, 0, 0), m, None, 0.0008, 1, plane="yz", grain="y", seed=20 + s))
    o = hl.join(P, "riser"); o.parent = root; ctx.hs(root, {"name": "spice riser", "body": "static", "mat": "wood"}); return root

def tray(ctx, w=0.338, d=0.460, walls=()):
    root = ctx.root("organizer_tray"); m = ctx.mat("tableware_bamboo"); P = [hl.box("floor", (w, d, F), (0, 0, F / 2), m, None, 0.0006, 1, grain="y", seed=2)]; ctx.col(root, (w, d, F), (0, 0, F / 2))
    for i, (sx, sy, x, y) in enumerate(walls): P.append(hl.box("wall", (sx, sy, H - F), (x, y, F + (H - F) / 2), m, None, 0.0012, 2, grain="x" if sx > sy else "y", seed=5 + i)); ctx.col(root, (sx, sy, H), (x, y, H / 2))
    o = hl.join(P, "tray"); o.parent = root; ctx.hs(root, {"prop": True, "mass": round(0.4 + 2.4 * w * d, 3), "mat": "wood", "collider": "compound", "name": "drawer insert"}); return root

def build(ctx, seed=0, kind="riser", **p): return {"riser": riser, "tray": tray}[kind](ctx, **p)
