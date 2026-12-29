"""Cars that stand in the street and in the driveways of the neighbours: the shell of cars_common / carbody_common with a plain inside, one piece without joints except the wheels
(objects "wheel_fl" .. "wheel_rr": behaviour life_street.js turns them when it lets a car drive past). build(ctx, paint=, plate=, lod=, ...): lod 1 = seen from the garden, 2 = across the street.
Every car is the Brenner Vale with its lines carried to other lengths and heights and a body of its own; all names are invented."""
import numpy as np
from cars_common import *                                                 # noqa: F401,F403
from cars_common import Body, Part
from carbody_common import Shell, VALE, carry                             # noqa: F401
import carfit_common as fit

PAINTS = {"white": "cars_paint_white", "silver": "cars_paint_silver", "graphite": "cars_paint_graphite", "red": "cars_paint_red", "champagne": "cars_paint_champagne", "slate": "cars_paint_slate"}
line_ = lambda a, b, c, d: (lambda v: c + (d - c) * (v - a) / (b - a))    # straight map that takes a to c and b to d

def wheels(ctx, root, b, R, W, r, style, mat="k:alloy", x=None, lod=1, cap="k:alloy_dark", turn=0.0, seed=0):
    """Four wheels as own objects, middle of the axle = origin. turn: angle of the front wheels, parked cars rarely stand straight."""
    x = x or float(b.half(b.axles[0], b.hub)) - 0.012 - W / 2; g = np.random.default_rng(seed)
    for i, a in enumerate(b.axles):
        for s in (1, -1):
            w = Part(f"wheel_{'fr'[i]}{'l' if s > 0 else 'r'}", (x, a, b.hub), s, (0, 0, (turn if i == 0 else 0) * s), seed=seed + i * 2 + (s > 0))
            with w.only(s), w.fr((x, a, b.hub), (0, 0, (turn if i == 0 else 0) * s)):
                with w.fr((0, 0, 0), (float(g.uniform(0, 360)), 0, 0)): fit.tyre(w, R, W, r, lod=lod, flat=None); fit.rim(w, r, W * 0.92, style, lod, mat, cap)
                if lod < 2: fit.brake(w, r * 0.62, 0.0, lod)
            w.obj(ctx, root, None, {"part": w.name}, None)

def car(ctx, name, b, lines, paint, plate, lod, wheel, seats, rear_y, tint="cars_glass_dark", trim=None, wipers=True, extra=None, dirt=("%dust_low", "%dust_arch"), kind="hatch", inside="k:grey_int", grille=None, handles=((-0.02, 0.16), (0.82, 0.99)), handle_mat=None, plate_z=None, plate_rot=0.0, mirror_y=-0.70, seed=0, roof_rails=False, mirror_mat=None, turn=0.0):
    root = ctx.root(name); ctx.hs(root, {"name": "car"}); paint = PAINTS.get(paint, paint); trim = trim or {}; sh = Shell(b, paint, lod=lod, **trim, **lines); n = sh.n; p = Part(name + "_body", seed=seed); ax = n["lc"] is not None
    with p.both():
        for k in ("fender", "cant", "quarter", "bumper_f", "skirt_f", "bumper_r", "skirt_r", "trim_side", "hood", "cowl", "roof"): getattr(sh, k)(p)
        sh.windscreen(p, "cars_glass"); sh.door(p, "f"); sh.door(p, "r", tint) if ax else None; sh.quarter_glass(p, tint)
        if kind == "hatch": sh.gate_low(p); sh.gate_top(p); sh.gate_glass(p, tint)
        else: sh.rear_glass(p, "cars_glass"); sh.trunk_lid(p)
        fit.headlamp(sh, p, glass=lod < 2); fit.taillamp(sh, p); fit.grille(sh, p, **(grille or {})); fit.well(sh, p, 0); fit.well(sh, p, 1); sill = lambda y: float(sh.sill(y)); H = b.S.pos(np.array([[mirror_y, sill(mirror_y) + 0.050]]))[0] + [-0.006, 0, 0]; fit.mirror(p, H, mirror_mat or paint, lod=1, size=(0.165, 0.10, 0.125)); box(p, (0.030, 0.050, 0.044), H + [-0.010, 0, -0.022], "k:plastic", 0.010, seg=1)
        for y0, y1 in handles[:2 if ax else 1]: fit.handle(sh, p, y0, y1, sill(y0) - 0.105, handle_mat or paint, 0.02)
        if roof_rails: fit.rail_roof(sh, p, *roof_rails)
    fit.underside(sh, p); fit.cabin_plain(sh, p, seats, rear_y, n["rock"] - (0.06 if b.back else 0.02), inside)
    if plate: z = plate_z; O = b.R.pos(np.array([[b.R.mid, z]]))[0]; m = b.normal(O[None])[0]; fit.plate(p, plate, (0.0, O[1] + 0.007, z), (float(np.degrees(np.arctan2(m[2], m[1]))), plate_rot, 180))
    if wipers and lod < 2:
        T = b.T; a, c = n["wind"]; f = lambda x, up: (x, a + c * x * x + up); fit.wiper(sh, p, T, f(0.56, 0.012), f(0.20, 0.10), [f(-0.06, 0.055), f(0.46, 0.135)]); fit.wiper(sh, p, T, f(-0.10, 0.012), f(-0.42, 0.09), [f(-0.64, 0.11), f(-0.20, 0.055)])
    if dirt and lod < 2:
        with p.both(): sticker(p, b.S, (0.5 * (n["la"][0][0] + n["lb"][0][0]), n["rock"] + 0.085), 0.85, 0.15, dirt[0], 0, n=(5, 2)); sticker(p, b.S, (b.axles[1] + b.arch + 0.16, b.hub + 0.27), 0.26, 0.15, dirt[1], 0, n=(3, 3))
    extra(sh, p) if extra else None; p.obj(ctx, root); R, W, r, style = wheel[:4]; wheels(ctx, root, b, R, W, r, style, wheel[4] if len(wheel) > 4 else "k:alloy", lod=lod, turn=turn, seed=seed); return root, sh, p

def colliders(ctx, root, b, z0, belt, roof, y0, y1, w=0.90, ya=-0.95, yb=1.7):
    """Three boxes: body, cabin, nothing else; a parked car is an obstacle, not a machine."""
    L = y1 - y0 - 0.10; ctx.col(root, (2 * w - 0.06, L, belt - z0), (0, (y0 + y1) / 2, (belt + z0) / 2)); ctx.col(root, (2 * w - 0.42, yb - ya, roof - belt), (0, (ya + yb) / 2, (belt + roof) / 2))
