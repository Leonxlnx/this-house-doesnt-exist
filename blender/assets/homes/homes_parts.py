"""Parts of the neighbour houses: windows with curtains and rooms behind them, doors, garage doors, shutters, porches, chimneys, lamps, utilities.
Every function takes a House H (homes_common.py) and, for things on a wall, the body b, the side ('S' front, 'N' back, 'E', 'W') and `at`, the world x or y of the middle.
Local frame on a wall: x = to the right seen from outside, y = outwards, z = up."""
import math
from homes_common import *          # noqa: F401,F403
from homes_common import Face, X, Y, Z, add, norm, cross, dot, sub, neg, sub_frame, ID, rotz, cut_spans

def skin(b, side, z):
    c = (b.clad or {}).get(side) or (b.clad or {}).get("*") or [(-9, "lap", "")]; k = c[0][1]
    for zz, kind, _ in c:
        if zz <= z + 0.02: k = kind
    return k

# ------------------------------------------------------------------ rooms and curtains behind a window
def pleats(H, fr, u0, u1, z0, z1, d, mat, wave=0.095, amp=0.024, hem=0.0):
    """Hanging cloth: folds that get a little wider towards the hem."""
    m, r = H.m, H.r; n = max(1, round((u1 - u0) / wave)); k = {0: 6, 1: 3, 2: 0}[H.lod]; tone = r.uniform(-0.4, 0.4)
    if not k: m.quad(fr, [(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1)], (0, 1, 0), mat, None, tone); return
    N = n * k; ph = r.uniform(0, 6.28); top = []; bot = []
    for i in range(N + 1):
        t = i / N; a = t * n * 2 * math.pi + ph + 0.6 * math.sin(t * 7 + ph); u = u0 + (u1 - u0) * t; s = (u1 - u0) / N; g = amp * 2 * math.pi * n / (u1 - u0); nn = norm((-g * math.cos(a) * (1.0 if H.lod == 0 else 0.45), 1.0, 0.0)); top.append((u, d + amp * 0.8 * math.sin(a), z1, nn)); bot.append((u + hem * (t - 0.5), d + amp * 1.15 * math.sin(a + 0.25), z0, nn))
    from homes_common import at as place, turn
    for i in range(N): q = (bot[i], bot[i + 1], top[i + 1], top[i]); m.face([place(fr, p[:3]) for p in q], [turn(fr, p[3]) for p in q], mat, None, tone + 0.35 * math.sin(i * 2.399))

def behind(H, fr, u0, u1, z0, z1, look, lit, d=-0.10):
    """What one sees through the glass: a real shallow room, and cloth, blinds or a shade in front of it."""
    m, r, lod = H.m, H.r, H.lod; w, h = u1 - u0, z1 - z0; back = "homes_glow" if lit and H.glow else r.choice(("p:room", "p:room_dark", "p:room")); drop = look.get("drop", 0.4); cloth = look.get("cloth", "p:linen")
    if lod == 2:                                             # flat, close behind the glass and wider than the window, else one looks past it from the side
        d = -0.045; m.quad(fr, [(u0 - 0.12, d - 0.015, z0 - 0.12), (u1 + 0.12, d - 0.015, z0 - 0.12), (u1 + 0.12, d - 0.015, z1 + 0.12), (u0 - 0.12, d - 0.015, z1 + 0.12)], (0, 1, 0), back if back == "homes_glow" else "p:room_dark")
        if look["kind"] in ("blind", "shade", "sheer", "closed"): m.quad(fr, [(u0, d, z1 - h * (1 if look["kind"] in ("sheer", "closed") else drop)), (u1, d, z1 - h * (1 if look["kind"] in ("sheer", "closed") else drop)), (u1, d, z1), (u0, d, z1)], (0, 1, 0), {"blind": "p:blind", "shade": "p:shade", "sheer": "p:sheer", "closed": cloth}[look["kind"]])
        elif look["kind"] == "drapes": [m.quad(fr, [(a, d, z0), (c, d, z0), (c, d, z1), (a, d, z1)], (0, 1, 0), cloth) for a, c in ((u0, u0 + w * 0.22), (u1 - w * 0.22, u1))]
        return
    a, c, e, f, g = u0 - 0.28, u1 + 0.28, z0 - 0.55, z1 + 0.28, d - (1.35 if lod == 0 else 1.0); wall = "p:room" if back != "p:room_dark" else "p:room_dark"
    m.quad(fr, [(a, g, e), (c, g, e), (c, g, f), (a, g, f)], (0, 1, 0), back); m.quad(fr, [(a, g, e), (a, d, e), (a, d, f), (a, g, f)], (1, 0, 0), wall, None, -0.6); m.quad(fr, [(c, g, e), (c, d, e), (c, d, f), (c, g, f)], (-1, 0, 0), wall, None, 0.4)
    m.quad(fr, [(a, g, f), (c, g, f), (c, d, f), (a, d, f)], (0, 0, -1), "p:room_ceiling"); m.quad(fr, [(a, g, e), (c, g, e), (c, d, e), (a, d, e)], (0, 0, 1), "p:room_floor")
    k = look["kind"]
    if k in ("blind", "blind_drapes"):                      # 50 mm slats on two ladders, one end sometimes hangs a little lower
        n = max(3, int(h * drop / 0.046)); tilt = look.get("tilt", 0.5); lean = r.choice((0, 0, 0, 0.012, -0.018)); s, co = math.sin(tilt) * 0.025, math.cos(tilt) * 0.025
        for i in range(n):
            z = z1 - 0.045 - i * 0.046; dz = lean * (i / n) ** 2; m.quad(fr, [(u0 + 0.012, d - 0.03 + co, z - s - dz), (u1 - 0.012, d - 0.03 + co, z - s + dz), (u1 - 0.012, d - 0.03 - co, z + s + dz), (u0 + 0.012, d - 0.03 - co, z + s - dz)], norm((0, s, co)), "p:blind", None, r.uniform(-0.3, 0.3))
            m.quad(fr, [(u0 + 0.012, d - 0.03 + co, z - s - dz - 0.003), (u1 - 0.012, d - 0.03 + co, z - s + dz - 0.003), (u1 - 0.012, d - 0.03 - co, z + s + dz - 0.003), (u0 + 0.012, d - 0.03 - co, z + s - dz - 0.003)], norm((0, -s, -co)), "p:blind", None, -0.6)
        z = z1 - 0.045 - n * 0.046; m.box(fr, (u0 + 0.01, d - 0.055, z1 - 0.05), (u1 - 0.01, d - 0.005, z1), "p:blind", skip="-y"); m.box(fr, (u0 + 0.012, d - 0.052, z - 0.010), (u1 - 0.012, d - 0.008, z + 0.010), "p:blind", skip="-y")
        if lod == 0: [m.box(fr, (u - 0.009, d - 0.001, z), (u + 0.009, d, z1 - 0.05), "p:blind", skip="-y", tone=-0.4) for u in (u0 + w * 0.2, u1 - w * 0.2)]
    if k == "shade":
        z = z1 - h * drop; m.quad(fr, [(u0 + 0.008, d - 0.02, z), (u1 - 0.008, d - 0.02, z), (u1 - 0.008, d - 0.02, z1), (u0 + 0.008, d - 0.02, z1)], (0, 1, 0), look.get("cloth", "p:shade")); m.box(fr, (u0 + 0.008, d - 0.026, z - 0.018), (u1 - 0.008, d - 0.012, z), "p:shade", skip="-y")
    if k in ("sheer", "sheer_drapes"): pleats(H, fr, u0 - 0.03, u1 + 0.03, z0 - 0.10, z1 + 0.04, d - 0.075, "p:sheer", 0.075, 0.016)
    if k in ("drapes", "blind_drapes", "sheer_drapes"):
        a_, b_ = r.uniform(0.13, 0.24), r.uniform(0.13, 0.24); pleats(H, fr, u0 - 0.06, u0 + w * a_, z0 - 0.25, z1 + 0.05, d - 0.125, cloth, hem=0.02); pleats(H, fr, u1 - w * b_, u1 + 0.06, z0 - 0.25, z1 + 0.05, d - 0.125, cloth, hem=0.02)
    if k == "closed": g_ = r.uniform(-0.05, 0.08) * w; pleats(H, fr, u0 - 0.04, (u0 + u1) / 2 + g_ - 0.012, z0 - 0.2, z1 + 0.05, d - 0.09, cloth); pleats(H, fr, (u0 + u1) / 2 + g_ + 0.012, u1 + 0.04, z0 - 0.2, z1 + 0.05, d - 0.09, cloth)
    if lod == 0 and k not in ("closed", "sheer", "sheer_drapes") and w > 0.6 and r.random() < 0.35:      # a lamp, a plant or a few things on the sill
        u = r.uniform(u0 + 0.2, u1 - 0.2); q = sub_frame(fr, (u, d - 0.30, z0 - 0.02)); t = r.random()
        if t < 0.45: m.lathe(q, [(0, 0), (0.06, 0), (0.05, 0.02), (0.016, 0.05), (0.045, 0.12), (0.016, 0.20), (0.010, 0.26)], r.choice(("p:drape_blue", "p:brass", "p:sheer")), 12); m.lathe(q, [(0.145, 0.24), (0.105, 0.43)], "p:lamp_shade", 16)
        elif t < 0.8: m.lathe(q, [(0, 0), (0.055, 0), (0.075, 0.11), (0.068, 0.11), (0, 0.10)], "p:terracotta", 12); [m.face([add((1, q[0]), (0.02 * math.cos(x), q[1]), (0.02 * math.sin(x), q[2]), (0.10, Z)), add((1, q[0]), (0.13 * math.cos(x), q[1]), (0.13 * math.sin(x), q[2]), (0.22 + 0.05 * math.sin(x * 3), Z)), add((1, q[0]), (0.05 * math.cos(x + 0.5), q[1]), (0.05 * math.sin(x + 0.5), q[2]), (0.30, Z))], None, "p:leaf_wreath", None, math.sin(x * 5)) for x in [i * 0.7 for i in range(9)]]
        else: [m.box(sub_frame(q, (0.05 * i, 0, 0)), (0, -0.07, 0), (0.032, 0.07, 0.19 + 0.03 * (i * 7 % 3)), ("p:drape_rust", "p:drape_blue", "p:sheer", "p:drape_green")[i % 4]) for i in range(4)]

LOOKS = [dict(kind="blind", drop=1.0, tilt=0.45), dict(kind="blind", drop=0.55, tilt=0.9), dict(kind="blind_drapes", drop=1.0, tilt=0.3), dict(kind="drapes"), dict(kind="drapes"), dict(kind="sheer"), dict(kind="sheer_drapes"), dict(kind="shade", drop=0.35), dict(kind="shade", drop=0.6), dict(kind="closed"), dict(kind="none")]
def household(H):
    """A family has one taste: two or three kinds of window dressing and one cloth per floor, and one window that is different."""
    if not hasattr(H, "taste"):
        r = H.r; H.taste = [(r.sample(LOOKS, 3), r.choice(("p:linen", "p:linen", "p:drape_grey", "p:drape_blue", "p:drape_green", "p:drape_rust"))) for _ in range(3)]; H.nwin = 0; H.odd = r.randrange(3, 14)
    return H.taste

def glass(H, fr, u0, u1, z0, z1, d, look=True):
    """One pane. Real panes are never exactly parallel: each mirrors another piece of the sky."""
    r = H.r; a, b, c = (r.uniform(-0.0022, 0.0022) for _ in range(3)); P = [(u0, d, z0), (u1, d + a, z0), (u1, d + a + b, z1), (u0, d + b, z1)]; n = norm((-a / max(u1 - u0, 0.1), 1.0, -b / max(z1 - z0, 0.1))); H.m.quad(fr, P, n, "homes_glass", [(p[0], p[2]) for p in P])

def bars(H, fr, u0, u1, z0, z1, d, grid, mat, w=0.018):
    if not grid or H.lod == 2: return                        # thinner than a quarter of a pixel at 70 m: would only flicker
    nx, ny = grid[:2]; t = 0.011; m = H.m; sk = "-y"
    if len(grid) > 2:                                        # prairie: one line close to every edge
        e = 0.13; U, V = (u0 + e, u1 - e), ((z1 - e,) if grid[2] == "top" else (z0 + e, z1 - e))
    else: U, V = [u0 + (u1 - u0) * i / nx for i in range(1, nx)], [z0 + (z1 - z0) * i / ny for i in range(1, ny)]
    for u in U: m.box(fr, (u - w / 2, d, z0), (u + w / 2, d + t, z1), mat, skip=sk + "-z+z", tone=0)
    for z in V: m.box(fr, (u0, d, z - w / 2), (u1, d + t * 0.98, z + w / 2), mat, skip=sk + "-x+x", tone=0)

def window(H, b, side, at, sill, w=0.91, h=1.45, units=1, kind="hung", grid=None, grid2="same", trim="flat", shutters=None, look=None, lit=None, open_=None, floor=None, frame=None, arch=False, planter=False):
    """Double-hung window (or casement, fixed, slider) with casing, sashes, muntin bars, glass and a room behind it. grid: panes per sash (across, up), grid2: the lower sash."""
    F = b.face(side); fr = F.fr; m, r = H.m, H.r; u = F.u(at); U0, U1, Z0, Z1 = u - w / 2, u + w / 2, sill, sill + h; tr, co = H.col["trim"], frame or H.col["frame"]; brick = skin(b, side, sill + h / 2) in ("brick", "stone"); lod = H.lod; grid2 = grid if grid2 == "same" else grid2
    grow = 0.0 if brick else 0.045; b.holes[side].append((U0 - grow, U1 + grow, Z0 - (0.03 if not brick else 0.0), Z1 + grow)); back = -0.10 if brick else 0.0
    taste = household(H); H.nwin += 1; fl = floor if floor is not None else (0 if sill < 2.4 else 1); looks, cloth = taste[fl]
    if look is None: look = dict(r.choice(LOOKS) if H.nwin == H.odd else r.choices(looks, (5, 3, 1))[0]); look["drop"] = min(1.0, max(0.18, look.get("drop", 0.4) + r.uniform(-0.12, 0.12)))
    else: look = dict({"kind": look} if isinstance(look, str) else look)
    look.setdefault("cloth", cloth if look["kind"] != "shade" else "p:shade"); lit = r.random() < 0.48 if lit is None else lit
    # casing
    if lod == 2 and trim != "brick": e = 0.09 if trim == "flat" else 0.055; m.ring(fr, U0 - e, U1 + e, Z0 - e, Z1 + e * 1.2, e, 0.0, 0.028, tr, inner=False, tone=0)
    elif trim == "flat":
        c = 0.09
        for a, q in ((U0 - c, U0), (U1, U1 + c)): m.box(fr, (a, back, Z0), (q, 0.028, Z1), tr, skip="-y-z+z", tone=0)
        m.box(fr, (U0 - c - 0.010, back, Z1), (U1 + c + 0.010, 0.032, Z1 + 0.115), tr, skip="-y", tone=0.1)
        if lod < 2: m.box(fr, (U0 - c - 0.030, back, Z1 + 0.115), (U1 + c + 0.030, 0.052, Z1 + 0.135), tr, skip="-y", tone=0.3); m.box(fr, (U0 - c, 0, Z0 - 0.115), (U1 + c, 0.024, Z0 - 0.042), tr, skip="-y+z", tone=-0.1)
        m.box(fr, (U0 - c - 0.022, back, Z0 - 0.042), (U1 + c + 0.022, 0.058, Z0), tr, skip="-y", tone=0.2); e = c
    elif trim == "slim": m.ring(fr, U0 - 0.055, U1 + 0.055, Z0 - 0.055, Z1 + 0.055, 0.055, 0.0, 0.022, tr, inner=False); e = 0.055
    else:                                                    # brick: thin mould in the reveal, sill of bricks on edge, soldier course above
        m.ring(fr, U0, U1, Z0, Z1, 0.045, -0.09, -0.028, tr, outer=False); bk = [q for z, k, q in (b.clad.get(side) or b.clad["*"]) if k == "brick"][:1] or ["homes_brick_red"]
        if lod < 2:
            n = max(2, round((U1 - U0 + 0.13) / 0.0677))
            m.face([F.p(U0 - 0.065, 0.035, Z0 - 0.095), F.p(U1 + 0.065, 0.035, Z0 - 0.095), F.p(U1 + 0.065, 0.028, Z0 - 0.005), F.p(U0 - 0.065, 0.028, Z0 - 0.005)], F.n, bk[0], [(0, 0), (0, n * 0.0677), (0.10, n * 0.0677), (0.10, 0)])
            m.face([F.p(U0 - 0.065, 0.028, Z0 - 0.005), F.p(U1 + 0.065, 0.028, Z0 - 0.005), F.p(U1 + 0.065, -0.10, Z0 + 0.014), F.p(U0 - 0.065, -0.10, Z0 + 0.014)], Z, bk[0], [(0.10, 0), (0.10, n * 0.0677), (0.20, n * 0.0677), (0.20, 0)]); m.face([F.p(U0 - 0.065, 0.035, Z0 - 0.095), F.p(U1 + 0.065, 0.035, Z0 - 0.095), F.p(U1 + 0.065, 0, Z0 - 0.095), F.p(U0 - 0.065, 0, Z0 - 0.095)], (0, 0, -1), "p:mortar", None, -1)
            for s, q in ((-1, U0 - 0.065), (1, U1 + 0.065)): m.face([F.p(q, 0.035, Z0 - 0.095), F.p(q, 0.028, Z0 - 0.005), F.p(q, 0, Z0), F.p(q, 0, Z0 - 0.095)], tuple(s * k for k in F.tv), bk[0], [(0, 0), (0.1, 0), (0.1, 0.03), (0, 0.03)])
            n = max(2, round((U1 - U0 + 0.2) / COURSE)); g = (U1 - U0 + 0.2) / n      # soldier course: bricks on end, near ones each from another row of the picture (even rows: joints at whole bricks)
            for i in range(n) if lod == 0 else (): p, q = U0 - 0.10 + i * g, U0 - 0.10 + (i + 1) * g; o, k = r.randrange(24) * BRICK, 2 * r.randrange(9) * COURSE; m.face([F.p(p, 0.006, Z1), F.p(q, 0.006, Z1), F.p(q, 0.006, Z1 + BRICK), F.p(p, 0.006, Z1 + BRICK)], F.n, bk[0], [(o, k + COURSE), (o, k), (o + BRICK, k), (o + BRICK, k + COURSE)])
            if lod: m.face([F.p(U0 - 0.10, 0.006, Z1), F.p(U1 + 0.10, 0.006, Z1), F.p(U1 + 0.10, 0.006, Z1 + BRICK), F.p(U0 - 0.10, 0.006, Z1 + BRICK)], F.n, bk[0], [(0, 0.03), (0, 0.03 + U1 - U0 + 0.2), (BRICK, 0.03 + U1 - U0 + 0.2), (BRICK, 0.03)])
        e = 0.0
    o = -0.028 if brick else 0.0                             # windows in brick sit deeper
    q = sub_frame(fr, (0, o, 0)); i0 = 0.035; m.ring(q, U0, U1, Z0, Z1, i0, -0.10, 0.010 if not brick else -0.008, co, outer=not brick and lod < 2, inner=lod < 2, tone=0)
    uw = (w - 2 * i0 + 0.03) / units if units > 1 else w - 2 * i0; op = open_ if open_ is not None else (r.choice((0.0,) * 7 + (0.10, 0.22)) if lod == 0 and kind == "hung" and fl else 0.0)
    for j in range(units):
        a = U0 + i0 + j * uw; c = a + uw - (0.03 if units > 1 and j < units - 1 else 0.0) - (0.03 if units > 1 and j == units - 1 else 0.0); lo, hi = Z0 + i0, Z1 - i0; mid = (lo + hi) / 2
        if units > 1 and j < units - 1: m.box(q, (c, -0.10, Z0 + 0.01), (c + 0.03, 0.004, Z1 - 0.01), co, skip="-y", tone=0)
        if lod == 2:
            m.ring(q, a, c, lo, hi, 0.045, -0.03, -0.012, co, inner=False, outer=False, tone=0); glass(H, q, a, c, lo, hi, -0.030)
            if kind == "hung": m.quad(q, [(a, -0.012, mid - 0.022), (c, -0.012, mid - 0.022), (c, -0.012, mid + 0.022), (a, -0.012, mid + 0.022)], (0, 1, 0), co, None, 0); bars(H, q, a, c, mid, hi, -0.026, grid, co); bars(H, q, a, c, lo, mid, -0.026, grid2, co)
            else: bars(H, q, a, c, lo, hi, -0.026, grid, co)
        elif kind == "hung":
            m.ring(q, a, c, lo + op, mid + 0.020 + op, 0.042, -0.082, -0.050, co, foot=0.060, tone=-0.1); m.ring(q, a, c, mid - 0.018, hi, 0.040, -0.048, -0.014, co, tone=0.1)
            glass(H, q, a + 0.036, c - 0.036, mid + 0.018, hi - 0.036, -0.030); glass(H, q, a + 0.038, c - 0.038, lo + op + 0.055, mid - 0.018 + op, -0.066); bars(H, q, a + 0.04, c - 0.04, mid + 0.022, hi - 0.04, -0.030, grid, co); bars(H, q, a + 0.042, c - 0.042, lo + op + 0.060, mid - 0.022 + op, -0.066, grid2, co)
            if lod == 0: m.box(q, ((a + c) / 2 - 0.03, -0.050, mid + 0.018 + op), ((a + c) / 2 + 0.03, -0.030, mid + 0.030 + op), "p:nickel", skip="-y-z")
        else:                                                # casement, fixed, slider, picture
            n = 2 if kind == "slider" else 1; g = (c - a) / n
            for s in range(n): d = -0.014 - 0.034 * s; m.ring(q, a + g * s - (0.02 if s else 0), a + g * (s + 1), lo, hi, 0.048, d - 0.034, d, co, tone=0); glass(H, q, a + g * s + 0.03, a + g * (s + 1) - 0.044, lo + 0.044, hi - 0.044, d - 0.016); bars(H, q, a + g * s + 0.048, a + g * (s + 1) - 0.048, lo + 0.048, hi - 0.048, d - 0.016, grid, co)
    behind(H, q, U0 + i0, U1 - i0, Z0 + i0, Z1 - i0, look, lit)
    if shutters and w < 2.2: [shutter(H, F, s, U0 - e - 0.012 if s < 0 else U1 + e + 0.012, Z0 - (0.04 if trim == "flat" else 0.02), Z1 + 0.02, shutters if isinstance(shutters, str) else "panel", min(0.42, max(0.30, w * 0.40))) for s in (-1, 1)]
    if lod == 0 and not planter and Z0 > 0.6 and r.random() < 0.75: k = 0.0 if brick else e + 0.022; g = Z0 - (0.10 if brick else 0.045 if trim != "flat" else 0.117); H.grime(F, U0 - k - 0.05, U1 + k + 0.05, max(g - r.uniform(0.45, 0.95), 0.05), g, 0, 0.0185 if b.clad and any(q[1] == "shake" for v in b.clad.values() for q in v) else 0.0165)
    if planter and lod < 2: flower_box(H, F, U0 - 0.05, U1 + 0.05, Z0 - 0.12)

def shutter(H, F, s, u, z0, z1, kind, w):
    m, fr, col = H.m, F.fr, H.col["shutter"]; a, c = (u - w, u) if s < 0 else (u, u + w); t = 0.034; m.box(fr, (a, 0, z0), (c, t - 0.012, z1), col, skip="-y", tone=0)
    if H.lod == 2: return
    if kind == "board":
        n = 4; g = w / n; [m.box(fr, (a + i * g + 0.002, t - 0.012, z0), (a + (i + 1) * g - 0.002, t, z1), col, skip="-y") for i in range(n)]; [m.box(fr, (a + 0.01, t, z), (c - 0.01, t + 0.018, z + 0.09), col, skip="-y") for z in (z0 + (z1 - z0) * 0.10, z0 + (z1 - z0) * 0.83)]; return
    mid = z0 + (z1 - z0) * 0.54; st = 0.05
    for lo, hi in ((z0, mid + 0.025), (mid - 0.025, z1)): m.ring(fr, a, c, lo, hi, st, t - 0.012, t, col, tone=0)
    for lo, hi in ((z0 + st, mid - 0.025), (mid + 0.025, z1 - st)):
        if kind == "louver":
            n = max(3, round((hi - lo) / (0.036 if H.lod == 0 else 0.072))); g = (hi - lo) / n; [m.quad(fr, [(a + st, t - 0.003, lo + i * g), (c - st, t - 0.003, lo + i * g), (c - st, t - 0.012, lo + (i + 1.15) * g), (a + st, t - 0.012, lo + (i + 1.15) * g)], norm((0, 1, 0.25)), col) for i in range(n)]
        else: panel(H, fr, a + st, c - st, lo, hi, t - 0.004, col, 0)

def panel(H, fr, u0, u1, z0, z1, d, col, tone=None, deep=0.010, raise_=True):
    """Raised panel: sloped edge down, sloped edge up to the field."""
    m = H.m; tone = H.r.uniform(-0.2, 0.2) if tone is None else tone
    if H.lod == 2: m.quad(fr, [(u0, d - deep, z0), (u1, d - deep, z0), (u1, d - deep, z1), (u0, d - deep, z1)], (0, 1, 0), col, None, tone - 0.6); return
    R = [(0.0, d), (0.012, d - deep)] + ([(0.034, d - deep), (0.058, d - 0.002)] if raise_ and min(u1 - u0, z1 - z0) > 0.16 and H.lod == 0 else [])
    for (a, p), (c, q) in zip(R, R[1:]):
        O = [(u0 + a, z0 + a), (u1 - a, z0 + a), (u1 - a, z1 - a), (u0 + a, z1 - a)]; I = [(u0 + c, z0 + c), (u1 - c, z0 + c), (u1 - c, z1 - c), (u0 + c, z1 - c)]; k = (p - q) / (c - a)
        for i, s in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))): j = (i + 1) % 4; m.quad(fr, [(O[i][0], p, O[i][1]), (O[j][0], p, O[j][1]), (I[j][0], q, I[j][1]), (I[i][0], q, I[i][1])], norm((-s[0] * k, 1, -s[1] * k)), col, None, tone)
    a, p = R[-1]; m.quad(fr, [(u0 + a, p, z0 + a), (u1 - a, p, z0 + a), (u1 - a, p, z1 - a), (u0 + a, p, z1 - a)], (0, 1, 0), col, None, tone)

def leaf(H, fr, u0, u1, z0, z1, d, col, cols, rows, fill, tone=0.0):
    """Door leaf front at depth d: stiles and rails around a grid of fields. cols, rows: [(from, to)] from the lower left corner. fill(i, j, u0, u1, z0, z1): what goes into the field."""
    m = H.m; q = lambda a, c, e, f: c - a > 1e-4 and f - e > 1e-4 and m.quad(fr, [(a, d, e), (c, d, e), (c, d, f), (a, d, f)], (0, 1, 0), col, None, tone); u = u0
    for i, (a, c) in enumerate(cols):
        q(u, u0 + a, z0, z1); z = z0
        for j, (e, f) in enumerate(rows): q(u0 + a, u0 + c, z, z0 + e); fill(i, j, u0 + a, u0 + c, z0 + e, z0 + f); z = z0 + f
        q(u0 + a, u0 + c, z, z1); u = u0 + c
    q(u, u1, z0, z1)

def lite(H, fr, u0, u1, z0, z1, d, col, grid=None, lit=False, room=True):
    """Glass field in a door."""
    m = H.m; m.ring(fr, u0 - 0.012, u1 + 0.012, z0 - 0.012, z1 + 0.012, 0.018, d - 0.02, d + 0.007, col, tone=0) if H.lod < 2 else None; glass(H, fr, u0, u1, z0, z1, d - 0.012); bars(H, fr, u0, u1, z0, z1, d - 0.012, grid, col); room and m.quad(fr, [(u0 - 0.17, d - 0.07, z0 - 0.17), (u1 + 0.17, d - 0.07, z0 - 0.17), (u1 + 0.17, d - 0.07, z1 + 0.17), (u0 - 0.17, d - 0.07, z1 + 0.17)], (0, 1, 0), "homes_glow" if lit and H.glow else "p:room_dark")

def door(H, b, side, at, sill, w=0.914, h=2.032, style="six", color=None, lights=0, transom=False, surround="flat", metal="p:nickel", swing=1, wreath=False, mat=True, kick=False, lit=True):
    """Front door in its frame with side lights, transom, hardware, threshold and mat. Returns the half width of the whole unit."""
    F = b.face(side); fr = F.fr; m, r = H.m, H.r; u = F.u(at); tr = H.col["trim"]; col = color or H.col["door"]; j = 0.045; sl = 0.36 if lights else 0.0; W = w / 2 + j + sl * (1 if lights else 0); U0 = u - W if lights != 1 else u - w / 2 - j; U1 = u + W; top = sill + h + 0.05; Z1 = top + (0.36 if transom else 0.0); d = -0.055
    b.holes[side].append((U0 - 0.045, U1 + 0.045, sill - 0.02, Z1 + 0.045)); c = 0.115
    if surround in ("flat", "entablature"):
        for a, q in ((U0 - c, U0), (U1, U1 + c)): m.box(fr, (a, 0, sill), (q, 0.030, Z1), tr, skip="-y-z", tone=0)
        H_ = 0.14 if surround == "flat" else 0.30; m.box(fr, (U0 - c - 0.012, 0, Z1), (U1 + c + 0.012, 0.036, Z1 + H_), tr, skip="-y", tone=0.1); m.box(fr, (U0 - c - 0.045, 0, Z1 + H_), (U1 + c + 0.045, 0.075, Z1 + H_ + 0.035), tr, skip="-y", tone=0.2)
    elif surround == "pilaster":                             # fluted pilasters, frieze, cornice, triangular pediment
        for a, q in ((U0 - 0.19, U0 - 0.01), (U1 + 0.01, U1 + 0.19)):
            m.box(fr, (a, 0, sill), (q, 0.045, Z1), tr, skip="-y-z", tone=0); m.box(fr, (a - 0.015, 0, sill), (q + 0.015, 0.062, sill + 0.20), tr, skip="-y-z", tone=0); m.box(fr, (a - 0.015, 0, Z1 - 0.09), (q + 0.015, 0.066, Z1), tr, skip="-y", tone=0)
            if H.lod == 0: [m.box(fr, (a + 0.028 + i * 0.034, 0.045, sill + 0.24), (a + 0.044 + i * 0.034, 0.054, Z1 - 0.13), tr, skip="-y", tone=-0.2) for i in range(4)]
        a, q = U0 - 0.21, U1 + 0.21; m.box(fr, (a, 0, Z1), (q, 0.052, Z1 + 0.22), tr, skip="-y", tone=0); m.box(fr, (a - 0.05, 0, Z1 + 0.22), (q + 0.05, 0.12, Z1 + 0.27), tr, skip="-y", tone=0.2); mid = (a + q) / 2; z = Z1 + 0.27; hh = (q - a) * 0.19
        m.quad(fr, [(a - 0.05, 0.04, z), (q + 0.05, 0.04, z), (mid, 0.04, z + hh)], (0, 1, 0), tr, None, -0.2)
        for x0, x1, s in ((a - 0.07, mid, -1), (q + 0.07, mid, 1)):
            n = norm((s * hh, 0, abs(x1 - x0))); P, Q = (x0, z - 0.005), (x1, z + hh + 0.012); t = 0.055
            m.quad(fr, [(P[0], 0.13, P[1]), (Q[0], 0.13, Q[1]), (Q[0], 0.13, Q[1] + t), (P[0], 0.13, P[1] + t)], (0, 1, 0), tr, None, 0.2); m.quad(fr, [(P[0], 0, P[1] + t), (Q[0], 0, Q[1] + t), (Q[0], 0.13, Q[1] + t), (P[0], 0.13, P[1] + t)], n, tr, None, 0.3); m.quad(fr, [(P[0], 0, P[1]), (Q[0], 0, Q[1]), (Q[0], 0.13, Q[1]), (P[0], 0.13, P[1])], neg(n), tr, None, -0.3); m.quad(fr, [(P[0], 0, P[1]), (P[0], 0.13, P[1]), (P[0], 0.13, P[1] + t), (P[0], 0, P[1] + t)], (s, 0, 0), tr, None, 0)
    # frame, threshold
    m.ring(fr, U0, U1, sill - 0.01, Z1, j, -0.13, 0.008, tr, outer=True, tone=0); m.box(fr, (U0 + 0.02, -0.12, sill - 0.012), (U1 - 0.02, 0.045, sill + 0.022), "p:bronze", skip="-y-z"); L0 = u - w / 2; L1 = u + w / 2; z0 = sill + 0.024; z1 = sill + h
    for a, q in ((L0 - j, L0), (L1, L1 + j)): m.box(fr, (a, -0.12, sill), (q, 0.0, top), tr, skip="-y-z", tone=0)
    m.box(fr, (U0 + 0.01, -0.12, top - j), (U1 - 0.01, 0.0, top), tr, skip="-y", tone=0)
    if transom: n = 3 if lights else 2; lite(H, fr, U0 + j + 0.02, U1 - j - 0.02, top + 0.02, Z1 - j - 0.02, -0.03, tr, (n * 2, 1) if style != "full" else None, lit)
    for a, q in ([(U0 + j, L0 - j)] if lights == 2 else []) + ([(L1 + j, U1 - j)] if lights else []):
        if q - a > 0.1: leaf(H, fr, a, q, z0, top - j, -0.03, tr, [(0.05, q - a - 0.05)], [(0.12, 0.62), (0.74, top - j - z0 - 0.09)], lambda i, k, x0, x1, y0, y1: panel(H, fr, x0, x1, y0, y1, -0.03, tr, 0) if k == 0 else lite(H, fr, x0, x1, y0, y1, -0.03, tr, (1, 4) if style in ("six", "half") else None, lit))
    # the leaf
    g = 0.004; a, q = L0 + g, L1 - g; ww, hh = q - a, z1 - z0
    if style == "six": leaf(H, fr, a, q, z0, z1, d, col, [(0.115, ww / 2 - 0.055), (ww / 2 + 0.055, ww - 0.115)], [(0.235, 0.79), (0.965, 1.52), (1.615, hh - 0.125)], lambda i, k, x0, x1, y0, y1: panel(H, fr, x0, x1, y0, y1, d, col))
    elif style == "craftsman":
        leaf(H, fr, a, q, z0, z1, d, col, [(0.13, ww / 2 - 0.05), (ww / 2 + 0.05, ww - 0.13)], [(0.22, 1.30)], lambda i, k, x0, x1, y0, y1: panel(H, fr, x0, x1, y0, y1, d, col, raise_=False)); zz = z0 + 1.42; lite(H, fr, a + 0.13, q - 0.13, zz + 0.06, z1 - 0.14, d + 0.012, col, (3, 2), lit); m.box(fr, (a + 0.09, d, zz), (q - 0.09, d + 0.045, zz + 0.030), col, skip="-y", tone=0.2); [m.box(fr, (a + 0.12 + i * (ww - 0.29) / 4, d, zz - 0.035), (a + 0.17 + i * (ww - 0.29) / 4, d + 0.030, zz), col, skip="-y+z") for i in range(5)] if H.lod == 0 else None
    elif style == "half": leaf(H, fr, a, q, z0, z1, d, col, [(0.125, ww / 2 - 0.05), (ww / 2 + 0.05, ww - 0.125)], [(0.22, 0.86)], lambda i, k, x0, x1, y0, y1: panel(H, fr, x0, x1, y0, y1, d, col)); lite(H, fr, a + 0.14, q - 0.14, z0 + 1.02, z1 - 0.15, d + 0.012, col, (3, 3), lit)
    elif style == "full": leaf(H, fr, a, q, z0, z1, d, col, [(0.12, ww - 0.12)], [(0.22, hh - 0.14)], lambda i, k, x0, x1, y0, y1: lite(H, fr, x0, x1, y0, y1, d, col, None, lit))
    elif style == "modern": leaf(H, fr, a, q, z0, z1, d, col, [(0.16, ww - 0.16)], [(0.30 + 0.43 * i, 0.56 + 0.43 * i) for i in range(4)], lambda i, k, x0, x1, y0, y1: lite(H, fr, x0, x1, y0, y1, d, col, None, lit))
    else:                                                    # planks with a small window and strap hinges
        n = 6; gg = ww / n; m.quad(fr, [(a, d - 0.008, z0), (q, d - 0.008, z0), (q, d - 0.008, z1), (a, d - 0.008, z1)], (0, 1, 0), "p:seam"); [m.box(fr, (a + i * gg + 0.0025, d - 0.01, z0), (a + (i + 1) * gg - 0.0025, d + r.uniform(-0.001, 0.001), z1), col, skip="-y") for i in range(n)]; lite(H, fr, a + ww / 2 - 0.12, a + ww / 2 + 0.12, z0 + 1.38, z0 + 1.70, d + 0.016, "p:metal_black", (2, 2), lit); [m.box(fr, ((a if swing > 0 else q - 0.62), d, z0 + z), ((a + 0.62 if swing > 0 else q), d + 0.008, z0 + z + 0.045), "p:metal_black", skip="-y") for z in (0.24, hh - 0.30)]
    if H.lod < 2:
        k = q - 0.070 if swing > 0 else a + 0.070; q0 = sub_frame(fr, (k, d, sill + 0.94), X, (0, 0, 1), (0, 1, 0)); m.lathe(q0, [(0, 0), (0.033, 0), (0.033, 0.006), (0.012, 0.010), (0.011, 0.040), (0.026, 0.046), (0.029, 0.060), (0.020, 0.072), (0, 0.075)], metal, 16 if H.lod == 0 else 8, tone=0); m.lathe(sub_frame(fr, (k, d, sill + 1.10), X, (0, 0, 1), (0, 1, 0)), [(0, 0), (0.030, 0), (0.028, 0.012), (0.012, 0.016), (0, 0.017)], metal, 16 if H.lod == 0 else 8, tone=0)
        if kick: m.box(fr, (a + 0.05, d, z0 + 0.03), (q - 0.05, d + 0.002, z0 + 0.20), metal, skip="-y", tone=0)
        if wreath: ring_wreath(H, sub_frame(fr, (u, d + 0.03, sill + 1.52)))
        if mat: [m.box(fr, (u - 0.40, 0.10, sill - 0.02), (u + 0.40, 0.56, sill + 0.012), "p:coir", skip="-z", bev=0.003 if H.lod == 0 else 0), m.box(fr, (u - 0.34, 0.16, sill + 0.0), (u + 0.34, 0.50, sill + 0.0135), "p:rubber", skip="-z")]
        kk = U1 + c + 0.09 if swing > 0 else U0 - c - 0.09; m.box(fr, (kk - 0.028, 0, sill + 1.08), (kk + 0.028, 0.026, sill + 1.20), "p:metal_black", skip="-y", bev=0.004 if H.lod == 0 else 0)      # bell
    return max(U1 - u, u - U0) + c

def ring_wreath(H, fr, R=0.20):
    m, r = H.m, H.r; n = 110 if H.lod == 0 else 30
    from homes_common import at as place, turn
    for i in range(n):
        a = i / n * 6.283 + r.uniform(-0.1, 0.1); q = R + r.uniform(-0.045, 0.045); d = 0.02 + r.uniform(-0.02, 0.045); c, s = math.cos(a), math.sin(a); t = a + r.choice((-1, 1)) * r.uniform(0.6, 1.6); l = r.uniform(0.05, 0.085) * (1 if H.lod == 0 else 1.7); w = l * 0.32; dx, dz = math.cos(t), math.sin(t); P = [(q * c, d, q * s), (q * c + dx * l * 0.5 - dz * w, d + 0.008, q * s + dz * l * 0.5 + dx * w), (q * c + dx * l, d + 0.012, q * s + dz * l), (q * c + dx * l * 0.5 + dz * w, d + 0.002, q * s + dz * l * 0.5 - dx * w)]
        m.face([place(fr, p) for p in P], turn(fr, norm((c * 0.3 * r.uniform(-1, 1), 1, s * 0.3))), "p:leaf_wreath", None, r.uniform(-1, 1))
    for s in (-1, 1): m.quad(fr, [(0, 0.055, -R + 0.02), (s * 0.09, 0.065, -R + 0.06), (s * 0.095, 0.060, -R - 0.01)], (0, 1, 0), "p:ribbon", None, s * 0.4); m.quad(fr, [(0, 0.055, -R + 0.01), (s * 0.02, 0.058, -R - 0.17), (s * 0.065, 0.058, -R - 0.15)], (0, 1, 0), "p:ribbon", None, -s * 0.4)

def under(H, fr, a, c, z, d, up):
    """What the gap below an open garage door shows: a stretch of floor that gets dark, a box and a broom that somebody left behind the door."""
    m, r = H.m, H.r; e = d - 2.2; m.quad(fr, [(a, d, z), (c, d, z), (c, d - 0.7, z), (a, d - 0.7, z)], (0, 0, 1), "p:concrete_dark", None, -0.4); m.quad(fr, [(a, d - 0.7, z), (c, d - 0.7, z), (c, e, z), (a, e, z)], (0, 0, 1), "p:concrete_dark", None, -1.0)
    m.quad(fr, [(a, e, z), (c, e, z), (c, e, z + up + 0.9), (a, e, z + up + 0.9)], (0, 1, 0), "p:room_dark", None, -0.6); [m.quad(fr, [(x, d, z), (x, e, z), (x, e, z + up + 0.9), (x, d, z + up + 0.3)], (s, 0, 0), "p:room_dark", None, 0.0) for x, s in ((a, 1), (c, -1))]; m.quad(fr, [(a, d, z + up + 0.05), (c, d, z + up + 0.05), (c, e, z + up + 0.9), (a, e, z + up + 0.9)], norm((0, -0.36, -0.93)), "p:seam", None, 0)
    w = c - a; x = a + w * r.uniform(0.58, 0.72); m.box((at(fr, (x, d - 0.62, z)), *fr[1:]), (0, -0.40, 0), (0.52, 0, 0.36), "p:tan", bev=0.004, skip="-z", tone=-0.4); x = a + w * r.uniform(0.18, 0.34); m.box((at(fr, (x, d - 0.45, z)), *fr[1:]), (0, -0.05, 0.002), (0.32, 0, 0.13), "p:shake_tan", bev=0.006, tone=-0.2); m.box((at(fr, (x + 0.15, d - 0.475, z)), *fr[1:]), (-0.012, -0.012, 0.13), (0.012, 0.012, 1.0), "p:deck", tone=0.2)

def garage(H, b, side, at, w=4.88, h=2.13, style="short", glass_row=True, color="p:white", sill=0.02):
    """Sectional garage door: four sections in a recess, seams, panels, top row of windows, handles, bottom seal. H.ajar: metres the first door of the house stands open (for the cat, for the air)."""
    F = b.face(side); fr = F.fr; m, r = H.m, H.r; u = F.u(at); a, c = u - w / 2, u + w / 2; tr = H.col["trim"]; brick = skin(b, side, 1.0) in ("brick", "stone"); d = -0.11; b.holes[side].append((a, c, sill - 0.3, sill + h)); t = 0.14; up = 0.0 if H.lod == 2 or "gates" in H.__dict__ else getattr(H, "ajar", 0.0); H.__dict__.setdefault("gates", []).append((at - w / 2, at + w / 2, F.c))
    if not brick:
        for p, q in ((a - t, a), (c, c + t)): m.box(fr, (p, 0, sill), (q, 0.030, sill + h), tr, skip="-y", tone=0)
        m.box(fr, (a - t - 0.01, 0, sill + h), (c + t + 0.01, 0.036, sill + h + 0.17), tr, skip="-y", tone=0.1); H.lod < 2 and m.box(fr, (a - t - 0.04, 0, sill + h + 0.17), (c + t + 0.04, 0.062, sill + h + 0.195), tr, skip="-y", tone=0.2)
    for (p, z0), (q, z1), n in () if brick else (((a, sill - 0.05), (a, sill + h), (1, 0, 0)), ((c, sill - 0.05), (c, sill + h), (-1, 0, 0)), ((a, sill + h), (c, sill + h), (0, 0, -1))): m.quad(fr, [(p, 0.03, z0), (q, 0.03, z1), (q, d - 0.01, z1), (p, d - 0.01, z0)], n, tr, None, 0)
    m.quad(fr, [(a, 0, sill), (c, 0, sill), (c, d - 0.05, sill), (a, d - 0.05, sill)], (0, 0, 1), "p:concrete_dark"); m.quad(fr, [(a, d - 0.012, sill + up), (c, d - 0.012, sill + up), (c, d - 0.012, sill + h), (a, d - 0.012, sill + h)], (0, 1, 0), "p:seam"); hs = (h - 0.02) / 4; foot = sill
    if up: under(H, fr, a, c, sill, d - 0.05, up)
    if H.lod < 2:                                            # weather strip along the frame
        for p, q in ((a, a + 0.035), (c - 0.035, c)): m.box(fr, (p, d, sill), (q, d + 0.012, sill + h), tr, skip="-y", tone=-0.3)
        m.box(fr, (a, d, sill + h - 0.035), (c, d + 0.012, sill + h), tr, skip="-y", tone=-0.3)
    sill += up; m.box(fr, (a + 0.01, d - 0.04, sill), (c - 0.01, d + 0.002, sill + 0.03), "p:rubber", skip="-y" if up else "-y-z"); n = {"short": max(4, round(w / 0.61)), "long": max(2, round(w / 1.22)), "carriage": max(2, round(w / 1.22)), "modern": 1, "flush": 1}[style]; g = (c - a) / n; mg = 0.055
    for i in range(4):
        z0 = sill + 0.02 + i * hs + 0.003; z1 = z0 + hs - 0.006; tone = r.uniform(-0.25, 0.25); top = i == 3 and glass_row
        if H.lod == 2 and not top and style in ("modern", "flush"): m.quad(fr, [(a, d, z0), (c, d, z0), (c, d, z1), (a, d, z1)], (0, 1, 0), color, None, tone); continue
        def fill(k, _, x0, x1, y0, y1):
            if top: return lite(H, fr, x0, x1, y0 + (0.03 if style != "modern" else 0), y1 - 0.02, d, color, (2, 2) if style == "short" else (4, 2) if style == "carriage" else None, False)
            if style in ("modern", "flush"):
                return m.quad(fr, [(x0, d, y0), (x1, d, y0), (x1, d, y1), (x0, d, y1)], (0, 1, 0), color, None, tone)
            if style == "carriage":                          # vertical planks pressed into the steel
                k2 = 5; q = (x1 - x0) / k2; [m.quad(fr, [(x0 + j * q + 0.004, d - 0.004, y0), (x0 + (j + 1) * q - 0.004, d - 0.004, y0), (x0 + (j + 1) * q - 0.004, d - 0.004, y1), (x0 + j * q + 0.004, d - 0.004, y1)], (0, 1, 0), color, None, tone) for j in range(k2)]; return m.quad(fr, [(x0, d - 0.007, y0), (x1, d - 0.007, y0), (x1, d - 0.007, y1), (x0, d - 0.007, y1)], (0, 1, 0), color, None, -1.0)
            panel(H, fr, x0, x1, y0, y1, d, color, tone, 0.011)
        k = max(n, 4) if top and style in ("modern", "flush") else n; q = (c - a) / k; leaf(H, fr, a, c, z0, z1, d, color, [(j * q + mg, (j + 1) * q - mg) for j in range(k)], [(0.075, hs - 0.081)], fill, tone)
        if H.lod < 2: m.quad(fr, [(a, d, z0), (c, d, z0), (c, d - 0.012, z0 - 0.003), (a, d - 0.012, z0 - 0.003)], (0, 0.5, -0.8), color, None, -1.0)
    if H.lod < 2:
        if style == "carriage":
            for s, p in ((1, a + 0.05), (-1, c - 0.05)):
                for z in (sill + 0.30, sill + h - 0.80): m.box(fr, (min(p, p + s * 0.42), d, z), (max(p, p + s * 0.42), d + 0.007, z + 0.045), "p:metal_black", skip="-y"); m.quad(fr, [(p + s * 0.42, d + 0.006, z - 0.012), (p + s * 0.50, d + 0.006, z + 0.022), (p + s * 0.42, d + 0.006, z + 0.057)], (0, 1, 0), "p:metal_black")
            [m.box(fr, (u + s * 0.05 - 0.012, d, sill + 0.86), (u + s * 0.05 + 0.012, d + 0.038, sill + 1.12), "p:metal_black", skip="-y") for s in (-1, 1)]
        else: m.box(fr, (u - 0.07, d, sill + 0.12), (u + 0.07, d + 0.03, sill + 0.15), "p:nickel", skip="-y")
        sill = foot; kk = c + 0.24 if not brick else c + 0.18; m.box(fr, (kk - 0.03, 0, 1.32), (kk + 0.03, 0.03, 1.47), "p:pipe_white", skip="-y")      # keypad
    return w / 2 + t

# ------------------------------------------------------------------ porch parts
def lantern(H, F, u, z, size=1.0, up=True):
    """Wall lantern: back plate, arm, black cage with glass and a bulb that comes on with the street_homes lights."""
    m, fr = H.m, F.fr; s = size; k = "p:metal_black"
    if H.lod == 2: m.box(fr, (u - 0.07 * s, 0, z - 0.16 * s), (u + 0.07 * s, 0.18 * s, z + 0.12 * s), k, skip="-y"); return
    m.box(fr, (u - 0.055 * s, 0, z - 0.10 * s), (u + 0.055 * s, 0.018, z + 0.12 * s), k, skip="-y"); q = sub_frame(fr, (u, 0.115 * s, z)); m.box(fr, (u - 0.009, 0.01, z + 0.155 * s), (u + 0.009, 0.12 * s, z + 0.170 * s), k); a = 0.062 * s
    m.lathe(q, [(0.02 * s, 0.215 * s), (0.028 * s, 0.200 * s), (a * 1.55, 0.125 * s), (a * 1.55, 0.115 * s), (0, 0.115 * s)][::-1], k, 4, 45, 405); m.box(q, (-a * 1.1, -a * 1.1, -0.17 * s), (a * 1.1, a * 1.1, -0.155 * s), k)
    for sx in (-1, 1):
        for sy in (-1, 1): m.box(q, (sx * a - 0.005, sy * a - 0.005, -0.155 * s), (sx * a + 0.005, sy * a + 0.005, 0.115 * s), k, skip="-z+z")
    for v, n in (((0, 1, 0), 1), ((1, 0, 0), 1), ((-1, 0, 0), 1)):
        t = (v[1], -v[0], 0); m.face([add((1, q[0]), *[(p, e) for p, e in zip([v[0] * a + t[0] * x, v[1] * a + t[1] * x, zz], q[1:])]) for x, zz in ((-a, -0.155 * s), (a, -0.155 * s), (a, 0.115 * s), (-a, 0.115 * s))], tuple(v[0] * q[1][i] + v[1] * q[2][i] for i in range(3)), "homes_glass", [(0, 0), (1, 0), (1, 1), (0, 1)])
    if H.glow: m.lathe(q, [(0, -0.10 * s), (0.016 * s, -0.095 * s), (0.026 * s, -0.045 * s), (0.014 * s, 0.0), (0, 0.004)], "homes_glow", 8)

def column(H, x, y, z0, z1, kind="square", w=0.20, pier=0.0, stone="stone"):
    m = H.m; tr = H.col["trim"]; fr = ((x, y, 0.0), X, Y, Z); bv = 0.004 if H.lod == 0 else 0
    if pier:                                                 # craftsman: masonry pier with a cap, tapered shaft on it
        p = 0.30; top = z0 + pier
        if stone == "brick": m.box(fr, (-p, -p, -0.2), (p, p, top), H.col.get("brick", "homes_brick_red"), skip="+z-z", grain="z")
        else:
            for s in "SNEW": F = Face(s, {"S": y - p + 0.045, "N": y + p - 0.045, "E": x + p - 0.045, "W": x - p + 0.045}[s]); c = F.u(x if F.ax == 0 else y); e = p if s in "SN" else p - 0.045; H.stones(F, [(c - e, c + e, c - e, c + e, -0.15, top)], 0)
        m.box(fr, (-p - 0.05, -p - 0.05, top), (p + 0.05, p + 0.05, top + 0.075), "p:concrete", bev=0.008 if H.lod == 0 else 0); z0 = top + 0.075; a, c = 0.20, 0.135; A = [(-a, -a), (a, -a), (a, a), (-a, a)]; C = [(-c, -c), (c, -c), (c, c), (-c, c)]
        for i, n in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))): j = (i + 1) % 4; k = (a - c) / (z1 - 0.13 - z0); m.quad(fr, [(*A[i], z0), (*A[j], z0), (*C[j], z1 - 0.13), (*C[i], z1 - 0.13)], norm((n[0], n[1], k)), tr, None, 0)
        m.box(fr, (-a - 0.03, -a - 0.03, z0), (a + 0.03, a + 0.03, z0 + 0.09), tr, skip="-z", bev=bv, tone=0); m.box(fr, (-c - 0.045, -c - 0.045, z1 - 0.13), (c + 0.045, c + 0.045, z1), tr, bev=bv, tone=0)
    elif kind == "round":
        r = w / 2; m.box(fr, (-r * 1.35, -r * 1.35, z0), (r * 1.35, r * 1.35, z0 + 0.06), tr, skip="-z", bev=bv, tone=0); n = (24, 12, 6)[H.lod]; L = z1 - z0
        m.lathe(fr, [(r * 1.30, z0 + 0.06), (r * 1.36, z0 + 0.085), (r * 1.30, z0 + 0.11), (r * 1.08, z0 + 0.13), (r, z0 + 0.17), (r, z0 + L * 0.33), (r * 0.97, z0 + L * 0.55), (r * 0.90, z0 + L * 0.80), (r * 0.84, z1 - 0.19), (r * 0.94, z1 - 0.175), (r * 0.94, z1 - 0.155), (r * 0.86, z1 - 0.145), (r * 0.88, z1 - 0.10), (r * 1.18, z1 - 0.06)], tr, n, tone=0); m.box(fr, (-r * 1.28, -r * 1.28, z1 - 0.06), (r * 1.28, r * 1.28, z1), tr, bev=bv, tone=0)
    elif kind == "post": m.box(fr, (-0.055, -0.055, z0), (0.055, 0.055, z1), tr, skip="-z+z", bev=bv, tone=0); m.box(fr, (-0.075, -0.075, z0), (0.075, 0.075, z0 + 0.12), tr, skip="-z", tone=0)
    elif kind == "turned":
        m.box(fr, (-0.055, -0.055, z0), (0.055, 0.055, z0 + 0.95), tr, skip="-z", bev=bv, tone=0); m.lathe(fr, [(0.05, z0 + 0.95), (0.056, z0 + 0.98), (0.038, z0 + 1.03), (0.052, z0 + 1.15), (0.046, z0 + 1.45), (0.038, z1 - 0.52), (0.056, z1 - 0.46), (0.05, z1 - 0.42)], tr, (16, 8, 5)[H.lod], tone=0); m.box(fr, (-0.055, -0.055, z1 - 0.42), (0.055, 0.055, z1), tr, skip="+z", bev=bv, tone=0)
    else:
        a = w / 2; m.box(fr, (-a, -a, z0), (a, a, z1), tr, skip="-z+z", bev=bv, tone=0)
        for p, q, e in ((z0, z0 + 0.19, 0.022), (z0 + 0.19, z0 + 0.215, 0.012), (z1 - 0.13, z1, 0.022), (z1 - 0.155, z1 - 0.13, 0.034)): m.box(fr, (-a - e, -a - e, p), (a + e, a + e, q), tr, skip="-z" if p == z0 else "", tone=0.1)
    H.cols.append(((x - max(w / 2, 0.30 if pier else 0), y - max(w / 2, 0.30 if pier else 0), 0), (x + max(w / 2, 0.30 if pier else 0), y + max(w / 2, 0.30 if pier else 0), z1)))

def railing(H, p, q, z, h=0.91, col=None, gap=0.115, wall=True):
    """Porch railing between two points: moulded top rail, bottom rail 7 cm above the floor, square balusters."""
    m = H.m; col = col or H.col["trim"]; d = sub((*q, 0), (*p, 0)); L = math.hypot(d[0], d[1]); t = norm(d); fr = ((p[0], p[1], z), t, cross(Z, t), Z); m.box(fr, (0, -0.045, h - 0.04), (L, 0.045, h), col, bev=0.008 if H.lod == 0 else 0, skip="-x+x", tone=0.1); m.box(fr, (0, -0.022, h - 0.095), (L, 0.022, h - 0.04), col, skip="-x+x+z", tone=0); m.box(fr, (0, -0.022, 0.07), (L, 0.022, 0.135), col, skip="-x+x", tone=0)
    gap = gap * (1, 1, 2.6)[H.lod]; n = max(1, round(L / gap)); g = L / n; w = 0.016 * (1, 1, 1.8)[H.lod]; [m.box(fr, (g * (i + 0.5) - w, -w, 0.135), (g * (i + 0.5) + w, w, h - 0.095), col, skip="-z+z", tone=0) for i in range(n)]
    a, c = (min(p[0], q[0]) - 0.04, min(p[1], q[1]) - 0.04), (max(p[0], q[0]) + 0.04, max(p[1], q[1]) + 0.04); H.cols.append(((*a, z), (*c, z + h)))

def steps(H, x0, x1, y, z, n, going=0.30, mat="p:concrete", side="S", cheek=None, rail=False):
    """n steps down from a floor at height z, going out from the line y (side S: towards -Y). The first tread lies one riser below the floor."""
    m = H.m; F = Face(side, y); a, c = sorted((F.u(x0), F.u(x1))); k = z / (n + 1)
    for i in range(n): zt = z - k * (i + 1); d0, d1 = i * going, (i + 1) * going; wood = mat in ("p:deck", "p:porch_grey"); m.box(F.fr, (a, d0 - 0.02, -0.25 if not wood else zt - 0.035), (c, d1 + (0.025 if wood else 0), zt), mat, skip="-z" if not wood else "", bev=0.010 if H.lod == 0 else 0); wood and m.quad(F.fr, [(a, d1 - 0.005, -0.1), (c, d1 - 0.005, -0.1), (c, d1 - 0.005, zt - 0.03), (a, d1 - 0.005, zt - 0.03)], (0, 1, 0), H.col["trim"]); P, Q = F.p(a, d0, 0), F.p(c, d1, zt); H.cols.append((tuple(min(P[j], Q[j]) for j in range(2)) + (-0.2,), tuple(max(P[j], Q[j]) for j in range(2)) + (zt,)))
    L = n * going
    if side == "S": H.foot = (min(x0, x1), max(x0, x1), y - L)         # where the front walk begins
    if cheek: [m.box(F.fr, (u, 0, -0.25), (u + 0.24, L + 0.06, z - k * 0.5), cheek, skip="-z", grain="z") or m.box(F.fr, (u - 0.02, 0, z - k * 0.5), (u + 0.26, L + 0.08, z - k * 0.5 + 0.06), "p:concrete") for u in (a - 0.24, c)]
    if rail and n > 2:
        for u in (a + 0.05, c - 0.05):                       # sloped handrail with posts
            P, Q = F.p(u, 0.06, z + 0.90), F.p(u, L - 0.05, k + 0.90); m.sweep([P, Q], [(-0.022, -0.02), (0.022, -0.02), (0.022, 0.02), (-0.022, 0.02)], "p:metal_black"); B = 9 if H.lod == 0 else 5
            for i in range(B + 1): t = i / B; w = 0.016 if i in (0, B) else 0.007; e = 0.06 + (L - 0.11) * t; zz = z - (z - k) * t; m.box(F.fr, (u - w, e - w, zz - k * 0.6 if i in (0, B) else zz + 0.10), (u + w, e + w, zz + 0.90), "p:metal_black", skip="-z+z", tone=0)

def porch(H, x0, x1, y0, y1, z, floor="p:porch_grey", skirt=None, boards=True, ceiling=None, beam=None, cmat="p:haint", overhang=0.03, sides="SEW"):
    """Porch floor with its skirt, ceiling and beam. y1 = house wall. ceiling: height, beam: (depth, height) along the open sides."""
    m = H.m; fr = ID; skirt = skirt or H.col["base"]; tr = H.col["trim"]
    if boards and H.lod < 2:                                # tongue and groove boards run away from the house
        n = max(1, round((x1 - x0 + 2 * overhang) / (0.083 if H.lod == 0 else 0.25))); g = (x1 - x0 + 2 * overhang) / n; m.quad(fr, [(x0, y0, z - 0.004), (x1, y0, z - 0.004), (x1, y1, z - 0.004), (x0, y1, z - 0.004)], Z, "p:seam")
        for i in range(n): a = x0 - overhang + i * g; m.box(fr, (a + 0.0012, y0 - overhang, z - 0.024), (a + g - 0.0012, y1, z), floor, skip="+y-z")
        m.box(fr, (x0, y0, z - 0.21), (x1, y1, z - 0.024), tr, skip="-z+z+y")
    else: m.box(fr, (x0 - overhang * 0.5, y0 - overhang * 0.5, z - 0.10), (x1 + overhang * 0.5, y1, z), floor, skip="+y-z", bev=0.012 if H.lod == 0 else 0)
    for s in sides:
        F = Face(s, {"S": y0 + 0.03, "E": x1 - 0.03, "W": x0 + 0.03}[s]); a, c = sorted((F.u(x0 + 0.03), F.u(x1 - 0.03))) if s == "S" else sorted((F.u(y0 + 0.03), F.u(y1)))
        if skirt == "lattice":
            for i in range(int((c - a) / 0.11)): u = a + i * 0.11; m.quad(F.fr, [(u, 0, -0.1), (u + 0.035, 0, -0.1), (u + 0.035 + z - 0.1, 0, z - 0.2), (u + z - 0.1, 0, z - 0.2)], (0, 1, 0), tr) if u + z < c else None
        elif skirt.startswith("stone"): H.stones(F, [(a, c, a, c, -0.15, z - 0.05)], 0)
        else: m.quad(F.fr, [(a, 0, -0.3), (c, 0, -0.3), (c, 0, z - 0.03), (a, 0, z - 0.03)], (0, 1, 0), skirt)
    if ceiling:
        zc = ceiling; bd, bh = beam or (0.20, 0.28); m.quad(fr, [(x0 + 0.02, y0 + 0.02, zc), (x1 - 0.02, y0 + 0.02, zc), (x1 - 0.02, y1, zc), (x0 + 0.02, y1, zc)], (0, 0, -1), cmat)
        if H.lod == 0: n = int((y1 - y0) / 0.10); [m.quad(fr, [(x0 + bd, y0 + bd + i * 0.10, zc - 0.001), (x1 - bd, y0 + bd + i * 0.10, zc - 0.001), (x1 - bd, y0 + bd + i * 0.10 + 0.005, zc - 0.001), (x0 + bd, y0 + bd + i * 0.10 + 0.005, zc - 0.001)], (0, 0, -1), cmat, None, -1.0) for i in range(n)]
        m.box(fr, (x0, y0, zc - bh), (x1, y0 + bd, zc + 0.05), tr, skip="+z", tone=0)
        for x, s in ((x0, "W"), (x1 - bd, "E")):
            if s in sides: m.box(fr, (x, y0 + bd, zc - bh), (x + bd, y1, zc + 0.05), tr, skip="+z-y+y", tone=0)
    H.cols.append(((x0, y0, -0.3), (x1, y1, z)))

# ------------------------------------------------------------------ on the roof and at the walls
def chimney(H, x0, x1, y0, y1, z0, z1, mat="homes_brick_red", shoulder=None, pots=1):
    """Brick chimney with corbelled top, mortar crown, clay flues and cap. shoulder: (height, x0, x1, y0, y1) of a wider foot."""
    m = H.m; g = "z"
    def shaft(a, c, e, f, p, q):
        for s, k, lo, hi in (("S", e, a, c), ("N", f, a, c), ("E", c, e, f), ("W", a, e, f)): F = Face(s, k); u0, u1 = sorted((F.u(lo), F.u(hi))); m.face([F.p(u0, 0, p), F.p(u1, 0, p), F.p(u1, 0, q), F.p(u0, 0, q)], F.n, mat, [(u0, p), (u1, p), (u1, q), (u0, q)])
    if shoulder:
        zs, a, c, e, f = shoulder; shaft(a, c, e, f, z0, zs); t = max(x0 - a, c - x1, y0 - e, f - y1) * 1.5; A = [(a, e), (c, e), (c, f), (a, f)]; B = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i, n in enumerate(((0, -1, 0.7), (1, 0, 0.7), (0, 1, 0.7), (-1, 0, 0.7))): j = (i + 1) % 4; P = [(*A[i], zs), (*A[j], zs), (*B[j], zs + t), (*B[i], zs + t)]; m.face(P, norm(n), mat, [(p[0] + p[1], p[2]) for p in P])
        z0 = zs + t; H.cols.append(((a, e, 0), (c, f, zs)))
    shaft(x0, x1, y0, y1, z0, z1 - 0.27)
    for i, e in enumerate((0.022, 0.044, 0.044, 0.022)): a, c, y2, y3 = x0 - e, x1 + e, y0 - e, y1 + e; p = z1 - 0.27 + i * 0.0677; shaft(a, c, y2, y3, p, p + 0.0677); m.quad(ID, [(a, y2, p), (c, y2, p), (c, y3, p), (a, y3, p)], (0, 0, -1), "p:mortar"); m.quad(ID, [(a, y2, p + 0.0677), (c, y2, p + 0.0677), (c, y3, p + 0.0677), (a, y3, p + 0.0677)], Z, "p:mortar")
    e = 0.05; A = [(x0 - e, y0 - e), (x1 + e, y0 - e), (x1 + e, y1 + e), (x0 - e, y1 + e)]; k = 0.16; B = [(x0 + k, y0 + k), (x1 - k, y0 + k), (x1 - k, y1 - k), (x0 + k, y1 - k)]
    for i, n in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))): j = (i + 1) % 4; m.quad(ID, [(*A[i], z1), (*A[j], z1), (*A[j], z1 + 0.05), (*A[i], z1 + 0.05)], (*n, 0), "p:concrete"); m.quad(ID, [(*A[i], z1 + 0.05), (*A[j], z1 + 0.05), (*B[j], z1 + 0.11), (*B[i], z1 + 0.11)], norm((n[0] * 0.3, n[1] * 0.3, 1)), "p:concrete")
    if H.lod < 2:
        for i in range(pots):
            cx = x0 + (x1 - x0) * (i + 0.5) / pots; cy = (y0 + y1) / 2; r = 0.10; m.ring(((cx, cy, z1 + 0.34), X, Z, neg(Y)), -r, r, -r, r, 0.022, -0.26, 0.0, "p:terracotta")
            if i == 0: [m.box(((cx, cy, z1 + 0.30), X, Y, Z), (sx * 0.09 - 0.006, sy * 0.09 - 0.006, 0), (sx * 0.09 + 0.006, sy * 0.09 + 0.006, 0.20), "p:metal_black") for sx in (-1, 1) for sy in (-1, 1)]; m.box(((cx, cy, z1 + 0.50), X, Y, Z), (-0.17, -0.17, 0), (0.17, 0.17, 0.012), "p:metal_black")

def flash_line(H, x0, x1, y0, y1, zf):
    """Lead at the foot of a chimney: a band that follows the roof. zf(x, y) = roof height."""
    for s, k, lo, hi in (("S", y0, x0, x1), ("N", y1, x0, x1), ("E", x1, y0, y1), ("W", x0, y0, y1)):
        F = Face(s, k); a, c = sorted((F.u(lo), F.u(hi))); f = lambda u: zf(*(F.p(u, 0, 0)[:2])); H.m.face([F.p(a, 0.006, f(a) - 0.02), F.p(c, 0.006, f(c) - 0.02), F.p(c, 0.006, f(c) + 0.13), F.p(a, 0.006, f(a) + 0.13)], F.n, "p:galv", None, -0.6)

def vent_pipe(H, x, y, z, h=0.38, r=0.045):
    if H.lod < 2: q = ((x, y, z), X, Y, Z); H.m.lathe(q, [(0.13, -0.05), (0.12, 0.02), (r + 0.012, 0.055), (r + 0.012, 0.075)], "p:rubber", 12); H.m.lathe(q, [(r, 0.0), (r, h), (r - 0.006, h), (r - 0.006, h - 0.15), (0, h - 0.15)], "p:pipe_white", 12 if H.lod == 0 else 6)
def roof_box(H, F, u, d, z, k):
    """Low attic ventilator that lies on the slope: d inside of the wall line, k slope."""
    if H.lod == 2: return
    s = math.hypot(1, k); q = sub_frame(F.fr, (u, -d, z), X, (0, -1 / s, k / s), (0, k / s, 1 / s)); H.m.box(q, (-0.20, -0.20, 0.0), (0.20, 0.20, 0.015), "p:gutter_dark"); H.m.box(q, (-0.15, -0.15, 0.015), (0.15, 0.15, 0.11), "p:gutter_dark", bev=0.012 if H.lod == 0 else 0)

def louver(H, F, u, z, w=0.46, h=0.62, kind="rect"):
    """Gable vent with sloped blades."""
    m, fr, tr = H.m, F.fr, H.col["trim"]
    if kind == "round":
        n = (20, 12, 8)[H.lod]; r = w / 2; q = sub_frame(fr, (u, 0, z), X, (0, 0, 1), (0, 1, 0)); m.lathe(q, [(r + 0.07, 0), (r + 0.07, 0.03), (r, 0.03), (r, 0.0)], tr, n); m.lathe(q, [(r, 0.004), (0, 0.004)], "p:seam", n); a, c, e, f = u - r * 0.7, u + r * 0.7, z - r * 0.7, z + r * 0.7
    else: a, c, e, f = u - w / 2, u + w / 2, z - h / 2, z + h / 2; m.ring(fr, a - 0.07, c + 0.07, e - 0.07, f + 0.07, 0.07, 0.0, 0.030, tr); m.quad(fr, [(a, 0.004, e), (c, 0.004, e), (c, 0.004, f), (a, 0.004, f)], (0, 1, 0), "p:seam")
    n = max(3, round((f - e) / (0.055 if H.lod == 0 else 0.09))); g = (f - e) / n; [m.quad(fr, [(a, 0.026, e + i * g), (c, 0.026, e + i * g), (c, 0.006, e + (i + 0.85) * g), (a, 0.006, e + (i + 0.85) * g)], norm((0, 1, 0.45)), tr, None, 0) for i in range(n)]

def bracket(H, F, u, z, reach=0.42):
    """Knee brace under a craftsman gable."""
    m, tr, w = H.m, H.col["trim"], 0.045; m.box(F.fr, (u - w, 0, z - 0.55), (u + w, 0.09, z), tr, skip="-y"); m.box(F.fr, (u - w, 0, z - 0.09), (u + w, reach, z), tr, skip="-y"); s = math.sqrt(0.5); q = sub_frame(F.fr, (u, 0.06, z - 0.46), X, (0, s, s), (0, -s, s)); m.box(q, (-w * 0.8, 0, -0.04), (w * 0.8, (reach - 0.12) / s, 0.04), tr)

def flower_box(H, F, u0, u1, z):
    m, r = H.m, H.r; m.box(F.fr, (u0, 0, z - 0.18), (u1, 0.19, z), H.col["trim"], skip="-y")
    for i in range(int((u1 - u0) * 60)): u, d, zz = r.uniform(u0 + 0.03, u1 - 0.03), r.uniform(0.03, 0.22), z + r.uniform(0.0, 0.20); s = r.uniform(0.03, 0.055); a = r.uniform(0, 6.3); m.quad(F.fr, [(u, d, zz), (u + s * math.cos(a), d + 0.02, zz + s * math.sin(a)), (u + s * math.cos(a + 1.2), d + 0.03, zz + s * math.sin(a + 1.2))], norm((0.3 * math.cos(a), 1, 0.4)), r.choices(("p:leaf_wreath", "p:door_red", "p:white"), (7, 2, 1))[0], None, r.uniform(-1, 1))

def lounger(H, x, y, z, rot=0, kind="rocker", col="p:white"):
    """Porch rocking chair, slats and all."""
    if H.lod == 2: return
    q = rotz((x, y, z), rot); m = H.m; t = 0.016
    for s in (-1, 1):
        A = [(s * 0.26, 0.42 - 0.92 * i / 8, 0.012 + 0.10 * ((i - 4) / 4) ** 2) for i in range(9)]; from homes_common import at as place
        m.sweep([place(q, p) for p in A], [(-0.015, -0.012), (0.015, -0.012), (0.015, 0.02), (-0.015, 0.02)], col); m.box(q, (s * 0.26 - t, -0.27, 0.05), (s * 0.26 + t, -0.27 + 2 * t, 0.62), col); m.box(q, (s * 0.26 - t, 0.20, 0.03), (s * 0.26 + t, 0.20 + 2 * t, 0.42), col); m.box(q, (s * 0.27 - 0.045, -0.32, 0.62), (s * 0.27 + 0.045, 0.27, 0.642), col)
    n = 7 if H.lod == 0 else 4; [m.box(q, (-0.25, -0.27 + i * 0.49 / n, 0.40 - 0.010 * i), (0.25, -0.27 + i * 0.49 / n + 0.49 / n - 0.012, 0.418 - 0.010 * i), col) for i in range(n)]; k = 0.20; s = math.hypot(1, k); b = sub_frame(q, (0, 0.20, 0.36), X, (0, 1 / s, -k / s), (0, k / s, 1 / s)); [m.box(b, (-0.235 + i * 0.47 / n, 0, 0), (-0.235 + (i + 1) * 0.47 / n - 0.014, 0.016, 0.66 + 0.05 * math.sin(math.pi * (i + 0.5) / n)), col) for i in range(n)]; m.box(b, (-0.26, -0.01, 0.56), (0.26, 0.004, 0.62), col)
    if H.r.random() < 0.6: m.box(q, (-0.22, -0.24, 0.415), (0.22, 0.17, 0.47), H.r.choice(("p:cushion", "p:drape_blue", "p:drape_rust")), bev=0.02)

def meter(H, F, u, z=1.45):
    if H.lod == 2: return
    m, fr = H.m, F.fr; m.box(fr, (u - 0.14, 0, z - 0.24), (u + 0.14, 0.11, z + 0.20), "p:meter", skip="-y", bev=0.006 if H.lod == 0 else 0); m.lathe(sub_frame(fr, (u, 0.11, z), X, (0, 0, -1), (0, 1, 0)), [(0.095, 0), (0.095, 0.02), (0.085, 0.03), (0.085, 0.10), (0.070, 0.125), (0, 0.13)], "p:meter", 16 if H.lod == 0 else 8); m.box(fr, (u - 0.025, 0.02, -0.1), (u + 0.025, 0.07, z - 0.24), "p:meter", skip="-z"); m.box(fr, (u + 0.24, 0, z - 0.30), (u + 0.46, 0.09, z + 0.05), "p:meter", skip="-y")

def condenser(H, x, y, rot=0):
    """Air conditioner on its pad: louvred box, dark coil, fan grille."""
    if H.lod == 2: H.m.box(((x, y, 0), X, Y, Z), (-0.36, -0.36, 0), (0.36, 0.36, 0.80), "p:ac"); return
    q = rotz((x, y, 0), rot); m = H.m; m.box(q, (-0.48, -0.48, -0.1), (0.48, 0.48, 0.06), "p:concrete", skip="-z"); m.box(q, (-0.345, -0.345, 0.08), (0.345, 0.345, 0.80), "p:seam", skip="-z"); n = 22 if H.lod == 0 else 8; g = 0.70 / n
    for i in range(4):
        w = rotz((x, y, 0), rot + 90 * i); [m.quad(w, [(-0.34, -0.362, 0.10 + j * g), (0.34, -0.362, 0.10 + j * g), (0.34, -0.350, 0.10 + (j + 0.62) * g), (-0.34, -0.350, 0.10 + (j + 0.62) * g)], norm((0, -1, 0.35)), "p:ac", None, 0) for j in range(n)]; m.box(w, (-0.365, -0.365, 0.06), (-0.315, -0.315, 0.82), "p:ac")
    m.ring(((x, y, 0.835), q[1], Z, neg(q[2])), -0.365, 0.365, -0.365, 0.365, 0.075, -0.03, 0.0, "p:ac"); [m.sweep([(x + r * math.cos(k * 0.5236), y + r * math.sin(k * 0.5236), 0.842) for k in range(12)], [(-0.003, -0.003), (0.003, -0.003), (0.003, 0.003), (-0.003, 0.003)], "p:metal_black", closed=True) for r in ((0.07, 0.12, 0.17, 0.22, 0.27) if H.lod == 0 else (0.14, 0.26))]; m.box(q, (-0.30, -0.006, 0.836), (0.30, 0.006, 0.840), "p:metal_black"); H.cols.append(((x - 0.37, y - 0.37, 0), (x + 0.37, y + 0.37, 0.83)))

def bin_(H, x, y, col="p:plastic_green", rot=0, open_=0.0):
    """Wheeled bin beside the garage."""
    if H.lod == 2: return
    q = rotz((x, y, 0), rot); m = H.m; A = [(-0.24, -0.27), (0.24, -0.27), (0.24, 0.25), (-0.24, 0.25)]; C = [(-0.29, -0.36), (0.29, -0.36), (0.29, 0.34), (-0.29, 0.34)]
    for i, n in enumerate(((0, -1, -0.1), (1, 0, -0.06), (0, 1, -0.1), (-1, 0, -0.06))): j = (i + 1) % 4; m.quad(q, [(*A[i], 0.05), (*A[j], 0.05), (*C[j], 0.98), (*C[i], 0.98)], norm(n), col, None, 0)
    m.box(q, (-0.305, -0.385, 0.98), (0.305, 0.36, 1.035), col, bev=0.018, tone=0.2); m.box(q, (-0.30, 0.34, 0.92), (0.30, 0.40, 0.955), col, tone=-0.2); [m.lathe(sub_frame(q, (s * 0.275 - 0.03 * (s > 0), 0.27, 0.12), (0, 1, 0), (0, 0, 1), (1, 0, 0)), [(0, 0), (0.115, 0), (0.125, 0.01), (0.125, 0.045), (0.115, 0.055), (0, 0.055)], "p:rubber", 14) for s in (-1, 1)]; H.cols.append(((x - 0.33, y - 0.38, 0), (x + 0.33, y + 0.40, 1.03)))

def _arc(cx, cy, rx, ry, a, b, n): return [(cx + rx * math.cos(math.radians(a + (b - a) * i / n)), cy + ry * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
def _digit(c):
    """Strokes of a digit in a box 0.6 wide and 1 high."""
    O = lambda cx, cy, rx, ry: _arc(cx, cy, rx, ry, 90, 450, 16)
    return {"0": [O(.3, .5, .27, .48)], "1": [[(.10, .80), (.34, .98), (.34, 0)]], "2": [_arc(.3, .71, .26, .27, 165, -38, 9) + [(.05, .02), (.58, .02)]], "3": [_arc(.28, .745, .24, .24, 150, -80, 9), _arc(.28, .26, .28, .255, 80, -150, 10)],
            "4": [[(.43, 0), (.43, .97), (.02, .30), (.60, .30)]], "5": [[(.54, .97), (.13, .97), (.08, .54)] + _arc(.28, .31, .28, .30, 118, -150, 10)], "6": [O(.3, .29, .27, .285), [(.055, .40), (.43, .98)]], "7": [[(.03, .97), (.57, .97), (.20, 0)]],
            "8": [O(.3, .74, .225, .24), O(.3, .255, .27, .25)], "9": [O(.3, .69, .27, .285), [(.545, .58), (.17, 0)]]}[c]
def number(H, F, u, z, text, size=0.13, mat="p:metal_black", d=0.0, thick=0.014):
    """House number from flat metal digits that stand 8 mm off the wall. A mirrored house gets digits that still read the right way."""
    if H.lod == 2: return
    m = H.m; s = -1 if m.mirror else 1; w = 0.78 * size; x0 = -w * len(text) / 2 + 0.09 * size; t = size * 0.075
    for i, c in enumerate(str(text)):
        for P in _digit(c): m.sweep([F.p(u + s * (x0 + i * w + a * size), d, z + (b - 0.5) * size) for a, b in P], [(-t, 0.004), (t, 0.004), (t, thick), (-t, thick)], mat, up=F.n, tone=0)

def deck(H, side, c, a, b, depth, z, col="p:treated", rail=True, stair=None):
    """Wooden deck behind a house: boards along the wall, rim joist, posts, railing with a gap for the stairs. a, b: world x (or y) of its ends."""
    F = Face(side, c); fr = F.fr; m, r = H.m, H.r; u0, u1 = sorted((F.u(a), F.u(b)))
    if H.lod == 2: m.box(fr, (u0, 0, z - 0.25), (u1, depth, z), col, skip="-y")
    else:
        w = 0.140 if H.lod == 0 else 0.42; n = round(depth / w); w = depth / n; m.quad(fr, [(u0, 0, z - 0.03), (u1, 0, z - 0.03), (u1, depth, z - 0.03), (u0, depth, z - 0.03)], (0, 0, 1), "p:seam")
        for i in range(n): m.box(fr, (u0 - 0.02, i * w + 0.0025, z - 0.030), (u1 + 0.02, (i + 1) * w - 0.0025, z), col, skip="-z")
        m.box(fr, (u0, 0, z - 0.27), (u1, depth - 0.01, z - 0.03), col, skip="-y+z-z")
        for i in range(max(2, round((u1 - u0) / 2.2)) + 1): u = u0 + 0.05 + (u1 - u0 - 0.1) * i / max(2, round((u1 - u0) / 2.2)); m.box(fr, (u - 0.045, depth - 0.14, -0.3), (u + 0.045, depth - 0.05, z - 0.03), col, skip="-z+z")
    lo, hi = F.p(u0, 0, -0.3), F.p(u1, depth, z); H.cols.append((tuple(min(p, q) for p, q in zip(lo, hi)), tuple(max(p, q) for p, q in zip(lo, hi)))); s0, s1 = stair or (None, None)
    if rail and z > 0.35:
        P = lambda u, d: F.p(u, d, 0)[:2]; e = depth - 0.05; L = [((u0 + 0.05, 0.02), (u0 + 0.05, e)), ((u1 - 0.05, 0.02), (u1 - 0.05, e))]; k = sorted((F.u(s0), F.u(s1))) if stair else None; L += [((u0 + 0.05, e), (k[0], e)), ((k[1], e), (u1 - 0.05, e))] if stair else [((u0 + 0.05, e), (u1 - 0.05, e))]
        for p, q in L:
            if math.dist(p, q) < 0.25: continue
            railing(H, P(*p), P(*q), z, 0.92, col)
            for g in (p, q): m.box(fr, (g[0] - 0.045, g[1] - 0.045, z), (g[0] + 0.045, g[1] + 0.045, z + 1.0), col, skip="-z", tone=0)
    if stair: steps(H, s0, s1, F.p(0, depth, 0)[1 - F.ax], z, max(1, round(z / 0.18) - 1), 0.28, col, side)

def flat_roof(H, b, rail=False):
    """Low flat roof with a cornice, optionally a balustrade (sun rooms)."""
    m, tr = H.m, H.col["trim"]; z = b.plate; e = 0.16; fr = ID; m.box(fr, (b.x0 - 0.03, b.y0 - 0.03, z - 0.30), (b.x1 + 0.03, b.y1 + 0.03, z), tr, skip="-z+z", tone=0); m.box(fr, (b.x0 - e, b.y0 - e, z), (b.x1 + e, b.y1 + e, z + 0.13), tr, bev=0.01 if H.lod == 0 else 0, tone=0.1); m.box(fr, (b.x0 - e + 0.03, b.y0 - e + 0.03, z + 0.13), (b.x1 + e - 0.03, b.y1 + e - 0.03, z + 0.15), "p:gutter_dark", skip="-z")
    if rail:
        for p, q in (((b.x0, b.y0), (b.x1, b.y0)), ((b.x0, b.y0), (b.x0, b.y1)), ((b.x0, b.y1), (b.x1, b.y1))): railing(H, p, q, z + 0.15, 0.75)
        for x, y in ((b.x0, b.y0), (b.x0, b.y1), ((b.x0 + b.x1) / 2, b.y0), ((b.x0 + b.x1) / 2, b.y1)): m.box(((x, y, 0), X, Y, Z), (-0.07, -0.07, z + 0.15), (0.07, 0.07, z + 1.0), tr, skip="-z", tone=0)

def timber(H, b, side, z0, col="p:timber", gap=0.56, w=0.13, rails=(1.35,)):
    """Half timbering on a gable: sill beam, rails, posts up to the rake boards and two braces."""
    F = b.face(side); fr, m = F.fr, H.m; e0, e1 = b.ends(side); t = 0.026; top = lambda u: b.z0 + b.rise(min(u - e0, e1 - u)) - b.fh + 0.02; O = b.holes[side]; mid = (e0 + e1) / 2
    def span(z): d = b.inset(max(0.0, z + b.fh - 0.02 - b.z0)); return (e0 + (d if d is not None else b.half), e1 - (d if d is not None else b.half))
    m.box(fr, (e0, 0, z0 - 0.09), (e1, 0.045, z0 + 0.11), col, skip="-y", tone=0.4)
    for q in rails:
        a, c = span(z0 + q + w)
        for p, s in H.beside(O, a + 0.02, c - 0.02, z0 + q, z0 + q + w): m.box(fr, (p, 0, z0 + q), (s, t, z0 + q + w), col, skip="-y")
    n = int((e1 - e0) / 2 / gap)
    for i in range(-n, n + 1):
        u = mid + i * gap; zt = min(top(u - w / 2), top(u + w / 2)); L = [(z0 + 0.11, zt)]
        for a, c, p, q in O:
            if a - 0.12 < u + w / 2 and c + 0.12 > u - w / 2: L = cut_spans(L, p - 0.12, q + 0.14)
        for p, q in L:
            if q - p > 0.12: m.box(fr, (u - w / 2, 0, p), (u + w / 2, t + 0.002, q), col, skip="-y")
    for s in (-1, 1):                                        # braces in the outer fields
        a, c = mid + s * (n - 0.2) * gap, mid + s * (n - 1.6) * gap; za, zb = z0 + 0.11, z0 + rails[0]
        if n > 2 and zb < top(a + s * w) and not any(p - 0.05 < max(a, c) and q + 0.05 > min(a, c) and zz < zb for p, q, zz, _ in O): d = norm((c - a, 0, zb - za)); L = math.dist((a, za), (c, zb)); m.box(sub_frame(fr, (a, 0, za), (d[2], 0, -d[0]), Y, d), (-w / 2, 0, 0), (w / 2, t - 0.003, L), col, skip="-y")

def arch(H, b, side, at_, w, z0, zs, rise=0.42, mat="p:stone_tan"):
    """Stone surround with a flat arch over a door: quoins left and right, wedge stones, a wooden panel under the arch. zs: springing height."""
    F = b.face(side); fr, m, r = F.fr, H.m, H.r; u = F.u(at_); a = w / 2; n = 9; T = 0.26; d = 0.055; k = 0
    P = lambda q, g=0.0: (u - (a + g) * math.cos(q), zs + (rise + g) * math.sin(q)); m.poly([F.p(*x) for x in [(u - a, 0.012, zs - 0.10), (u + a, 0.012, zs - 0.10)] + [(P(math.pi - math.pi * i / 14)[0], 0.012, P(math.pi - math.pi * i / 14)[1]) for i in range(15)]], F.n, H.col["trim"], 0)
    z = z0
    while z < zs - 0.05:
        h = min(0.26, zs - z); e = T if k % 2 else T * 0.68; k += 1
        for s in (-1, 1): p, q = sorted((u + s * a, u + s * (a + e))); m.box(fr, (p, 0, z + 0.004), (q, d + r.uniform(-0.004, 0.004), z + h - 0.004), mat, skip="-y", bev=0.008 if H.lod == 0 else 0)
        z += h
    for i in range(n):
        q0, q1 = math.pi * i / n + 0.006, math.pi * (i + 1) / n - 0.006; g = T * (1.25 if i == n // 2 else 0.95); C = [P(q0), P(q1), P(q1, g), P(q0, g)]; t = d + r.uniform(-0.004, 0.006) + (0.02 if i == n // 2 else 0); tone = r.uniform(-1, 1); m.quad(fr, [(x, t, zz) for x, zz in C], (0, 1, 0), mat, None, tone)
        for j in range(4): (x0, y0), (x1, y1) = C[j], C[(j + 1) % 4]; nn = norm((y1 - y0, 0, -(x1 - x0))); c = (sum(x for x, _ in C) / 4, sum(y for _, y in C) / 4); nn = nn if (x0 - c[0]) * nn[0] + (y0 - c[1]) * nn[2] > 0 else neg(nn); m.quad(fr, [(x0, t, y0), (x1, t, y1), (x1, 0, y1), (x0, 0, y0)], nn, mat, None, tone - 0.3)
