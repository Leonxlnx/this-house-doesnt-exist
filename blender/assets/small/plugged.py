"""Things that sit in an outlet near the floor, with a cable that goes down in front of the baseboard and on over the floor (part dress_rest). Fixed. Origin = middle of the receptacle on the face of the plate, front -Y.
kind: charger (white or black phone charger n 0..1, USB plug at the end), adapter (black wall wart with a round plug at the end), plug (the lead of a lamp or an appliance: path must lead to it).
h = height of the receptacle over the floor (0.4178 upper, 0.3822 lower one). path = [[x, y], ...] points on the floor in the frame of the asset (y negative = into the room). wound=True: what is left lies in two loops at the end."""
import math
import hl
from desk_common import cable, join, move, paint
from charger import block, usbc
META = {"id": "plugged", "size": [0.04, 0.05, 0.45], "room": "f2_office"}

def _loops(p, q, r, n=2):
    """Points of n loose loops that carry on from p in the direction p - q."""
    a = math.atan2(p[1] - q[1], p[0] - q[0]); cx, cy = p[0] + 0.055 * math.cos(a + 1.5708), p[1] + 0.055 * math.sin(a + 1.5708); out = []
    for i in range(1, 8 * n + 3): t = i / 8 * 2 * math.pi; e = 1 + 0.10 * math.sin(i * 1.9) + 0.012 * i; out.append((cx + 0.055 * e * 1.25 * math.cos(a - 1.5708 + t), cy + 0.055 * e * 0.86 * math.sin(a - 1.5708 + t), r + (0.0038 if i > 8 else 0.0)))
    return out

def build(ctx, seed=0, kind="charger", n=0, h=0.4178, path=((0.03, -0.12), (0.12, -0.20)), wound=False):
    root = ctx.root("plugged"); black = n % 2 if kind == "charger" else 0 if kind == "plug" and n == 0 else 1; r = {"charger": 0.0017, "adapter": 0.0022, "plug": 0.0032}[kind]; sw = ["cord_white", "cord_black"][black]; z0 = -h + r + 0.0003; P = []
    if kind == "charger": P += [block(ctx), usbc(ctx, (0, -0.0455, -0.004), (0, 1, 0), ["p_white", "p_soft"][black])]; a = (0, -0.0500, -0.004); out = 0.066
    elif kind == "adapter": q = hl.extrude("wart", hl.rounded_rect(0.052, 0.074, 0.006, 4), 0.040, (0, 0, -0.012), None, None, 0.0035, 2, rot=(90, 0, 0)); P.append(paint(ctx, q, "p_soft")); a = (0, -0.022, -0.049); out = 0.034
    else: q = hl.extrude("plug", hl.rounded_rect(0.026, 0.028, 0.008, 3), 0.021, (0, 0, 0), None, None, 0.0030, 2, rot=(90, 0, 0)); P.append(paint(ctx, q, ["p_offwhite", "p_soft"][black])); a = (0, -0.0200, -0.006); out = 0.046
    k = path[0]; d = [a, (0, -out, a[2] - 0.008), (0.002, -out - 0.003, a[2] - 0.040), (0.004 + 0.1 * k[0], -out * 0.86, -0.42 * h), (0.3 * k[0], -max(0.048, out * 0.72), -0.74 * h), (0.6 * k[0], min(-0.046, 0.55 * k[1]), z0 + 0.030)] if kind != "adapter" else [a, (0, -0.026, a[2] - 0.020), (0.002 + 0.1 * k[0], -0.036, -0.52 * h), (0.3 * k[0], -0.044, -0.78 * h), (0.6 * k[0], min(-0.046, 0.55 * k[1]), z0 + 0.030)]
    f = [(x, y, z0) for x, y in path]; f += _loops(f[-1], f[-2] if len(f) > 1 else d[-1], z0) if wound else []; c = cable(ctx, "cable", [(x, y, z + h) for x, y, z in d + f], r, sw, 7, 6, floor=True); move(c, (0, 0, -h)); P.append(c); e, g = f[-1], f[-2] if len(f) > 1 else d[-1]; v = hl.Vector((e[0] - g[0], e[1] - g[1], 0)).normalized()
    if kind == "charger": P.append(usbc(ctx, (e[0], e[1], z0 + 0.0014), tuple(v), ["p_white", "p_soft"][black]))
    elif kind == "adapter": q = hl.cyl("jack", 0.0046, 0.030, (e[0], e[1], z0 + 0.0026), None, None, 0.0008, 12, (0, 0, math.degrees(math.atan2(v.y, v.x))), "x"); P.append(paint(ctx, q, "p_soft"))
    join(P, "plugged", root); w, D, H, c = {"charger": (0.032, 0.031, 0.040, 0), "adapter": (0.052, 0.040, 0.074, -0.012), "plug": (0.026, 0.021, 0.028, 0)}[kind]; ctx.col(root, (w, D, H), (0, -D / 2, c)); return ctx.hs(root, {"mat": "plastic", "name": "charger" if kind != "plug" else "plug"})
