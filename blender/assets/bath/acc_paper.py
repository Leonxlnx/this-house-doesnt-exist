"""Toilet paper holders with the roll that hangs on them (topic bath_accessories). kind:
arm: round rosette, post and an open bar with a small ball at the end. shelf: folded sheet metal with a tray for a phone or the next roll on top, bar below. stand: heavy foot, pole and bar, loose, stands beside a toilet without a wall.
left = share of the paper that is left (1 = new, 112 mm across), under=True: hung up the wrong way round, the paper comes off at the wall side.
Origin: arm, shelf = wall plane at the height of the bar, middle of the roll in x, front -Y. stand = floor, middle of the foot.
The roll is a node of its own with the behaviour use_roll (pull: it turns, paper hangs down and tears). The loose end belongs to the holder, so it stays in front while the roll turns behind it.
A roll hangs: its core (inside radius 20.5 mm) rests on the bar (radius 5.5 mm), so its middle is 15 mm below the bar. Tray 200 x 118 mm, upper side 63.5 mm above the bar: a standing roll (113 mm) has room."""
import math, os, sys
import numpy as np
import hl
sys.path.append(hl.ROOT + "/blender/assets/small")
from inside_parts import Kit
META = {"id": "acc_paper", "size": [0.200, 0.120, 0.110], "room": "f1_powder"}
CORE, NEW, W, BAR = 0.0205, 0.0560, 0.1000, 0.0055; DROP = CORE - BAR; METRES = 26.0
TRAY = 0.0635

def roll(ctx, root, at, left, seed, metal_col=True):
    """Axis along X. Slightly out of round, the face of the wound paper not quite flat, tube 0.9 mm."""
    r = max(CORE + 0.0013, math.sqrt(CORE ** 2 + left * (NEW ** 2 - CORE ** 2))); rt = CORE + (0.0005 if r < CORE + 0.0030 else 0.0009); ri = rt + (0.0001 if r < CORE + 0.0030 else -0.0001); q = Kit(ctx, hl.empty("roll", at, root), seed + 5); e = min(0.0022, (r - CORE) * 0.45)
    q.lathe("$cotton", [(ri, 0.0006), (r - e, 0.0), (r - e * 0.2, e * 0.35), (r, e), (r + 0.0003, W * 0.5), (r, W - e), (r - e * 0.2, W - e * 0.35), (r - e, W), (ri, W - 0.0006)], (-W / 2, 0, 0), axis="x", n=36); o = q.parts[-1]
    def soft(P): a = np.arctan2(P[:, 2], P[:, 1]); g = np.clip((np.hypot(P[:, 1], P[:, 2]) - CORE) / max(r - CORE, 1e-6), 0, 1); f = 1 + g * (0.010 * np.sin(2 * a + 0.7 + seed) + 0.006 * np.sin(3 * a + 2.1 * seed)) * min(1.0, (r - CORE) / 0.02); P = P.copy(); P[:, 1] *= f; P[:, 2] *= f; return P
    q.bend(soft); q.lathe("$tan", [(CORE, 0.0002), (rt, 0.0002), (rt, W - 0.0002), (CORE, W - 0.0002), (CORE, 0.0002)], (-W / 2, 0, 0), axis="x", n=24, dens=0.3)
    q.join("paper_roll", rest=None)
    for i in range(4): q.col((W, 2 * r * 0.985, 2 * r * math.tan(math.pi / 8)), rot=(45 * i, 0, 0))
    ctx.hs(q.root, {"behavior": "use_roll", "name": "toilet paper", "mat": "paper", "sheet": 0.10, "left": round(METRES * left, 2)}); return r

def end(k, at, r, free, seed, under=False, skew=0.0):
    """The loose end: lies on the roll for a sixth of a turn, leaves it as a tangent and hangs; the paper remembers the roll and curls back a little. Torn along the holes, not quite straight."""
    ph = seed * 1.7; rr = r * 1.012 + 0.0009; A = math.radians(58); L = rr * A; n = 15; m = 7; S = np.linspace(0, L + free, n); P, F, UV = [], [], []; sg = 1 if under else -1
    for j in range(m):
        u = j / (m - 1); x = -W / 2 + 0.0006 + u * (W - 0.0012); cut = 0.0022 * math.sin(u * 17 + ph) + 0.0012 * math.sin(u * 41 + ph) + skew * (u - 0.5)
        for s in S:
            if s <= L: a = A - s / rr; y, z = rr * math.cos(a), rr * math.sin(a)
            else: d = (s - L) * (1 + cut / free); y, z = rr - 1.5 * d * d + 0.0024 * math.sin(d * 55 + u * 2.6 + ph) * d / free, -d
            P.append((at[0] + x, at[1] + sg * y, at[2] + z))            # Kit.sheet knows no place of its own
    for j in range(m - 1):
        for i in range(n - 1): q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; F.append([a * n + b for a, b in q]); UV += [(a / (m - 1) * W, S[b]) for a, b in q]
    import st_common as st
    o = st.np_mesh("p", np.array(P), F, UV, None); k.sheet(o, "$cotton", 0.0006); return k.parts[-1]

def build(ctx, kind="arm", seed=0, left=0.6, mat="@k_brass", free=0.055, under=False, skew=0.004, **_):
    root = ctx.root("paper_" + kind); k = Kit(ctx, root, seed); B = BAR
    if kind == "stand":
        H = 0.600; px = -0.070; k.lathe(mat, [(0, 0.0010), (0.0720, 0.0010), (0.0745, 0.0), (0.0850, 0.0), (0.0865, 0.0016), (0.0865, 0.0090), (0.0850, 0.0112), (0.0100, 0.0130), (0, 0.0130)], n=56)
        k.tube(mat, [(px + 0.040, 0, 0.0115), (px + 0.040, 0, H - 0.090), (px, 0, H - 0.045), (px, 0, H), (0.066, 0, H)], B, n=16, fillet=0.018); k.sphere(mat, 0.0088, (0.069, 0, H), n=20); at = (0.0, 0, H - DROP)
        r = roll(ctx, root, at, left, seed); end(k, at, r, free, seed, under, skew); k.join(rest=None, com=(0, 0, 0.12)); k.col((0.164, 0.120, 0.0125), (0, 0, 0.00625)); k.col((0.120, 0.164, 0.0125), (0, 0, 0.00625)); k.col((0.012, 0.012, 0.50), (px + 0.040, 0, 0.262)); k.col((0.150, 0.012, 0.012), (0, 0, H))
        ctx.hs(root, {"prop": True, "mass": 1.65, "mat": "metal", "collider": "compound", "name": "paper stand", "com": [0, 0, 0.13]}); return root
    y = -0.0660; at = (0, y, -DROP); r = roll(ctx, root, at, left, seed); end(k, at, r, free, seed, under, skew)
    if kind == "arm":
        px = -0.0660; k.lathe(mat, [(0.0265, 0), (0.0265, 0.0042), (0.0258, 0.0056), (0.0240, 0.0062), (0.0110, 0.0068), (0.0085, 0.0084), (0.0078, 0.0110), (0, 0.0110)], (px, 0, 0), axis="y", n=48); k.cyl("black", 0.0016, 0.0012, (px, -0.0034, -0.0268), (-90, 0, 0), n=10, bev=0, dens=0)
        k.tube(mat, [(px, -0.0060, 0), (px, y, 0), (0.0640, y, 0)], B, n=16, fillet=0.0130); k.sphere(mat, 0.0085, (0.0665, y, 0), n=20); k.col((0.054, 0.010, 0.054), (px, -0.005, 0)); k.col((0.012, 0.062, 0.012), (px, -0.034, 0))
    else:
        t = 0.0030; w = 0.2000; d = 0.1180; z = TRAY - t
        k.sweep(mat, [(-w / 2, 0, 0), (w / 2, 0, 0)], [(yy, zz) for yy, zz in _fold(d, t, z)], up=(0, 0, 1))          # one bent sheet: back plate, tray, lip
        for s in (-1, 1): k.lathe(mat, [(0, 0.0020), (0.0024, 0.0018), (0.0044, 0.0010), (0.0050, 0.0)], (s * 0.070, -t, 0.0360), axis="y", n=16); k.box("black", (0.0060, 0.0002, 0.0010), (s * 0.070, -t - 0.0020, 0.0360), (0, 17 + 50 * s, 0), bev=0, dens=0)
        px = -0.0740; k.tube(mat, [(px, -0.0010, 0.0220), (px, y, 0.0220), (px, y, 0), (0.0600, y, 0), (0.0680, y, 0.0080)], B, n=14, fillet=0.0100); k.col((w, d, t), (0, -d / 2, TRAY - t / 2)); k.col((w, 0.006, 0.052), (0, -0.003, 0.036))
    k.col((0.140, 0.012, 0.012), (0, y, 0)); k.join(rest=None); return root

def _fold(d, t, z):
    """Section of the tray in (to the front, up), against the clock seen along +X: back plate 48 mm down the wall, tray, a lip of 7 mm. sweep: x of the profile points to the right of the path (travel +X, up +Z: right = -Y)."""
    r = 0.0040; q = lambda cx, cz, a0, a1, rr: [(cx + rr * math.cos(math.radians(a0 + (a1 - a0) * i / 4)), cz + rr * math.sin(math.radians(a0 + (a1 - a0) * i / 4))) for i in range(5)]
    out = [(0.0, z - 0.048), (t, z - 0.048)] + q(t + r, z - r, 180, 90, r) + q(d - t - r, z - r, 90, 0, r) + [(d - t, z - 0.0070), (d, z - 0.0070)] + q(d - r - t, z - r, 0, 90, r + t) + q(t + r, z - r, 90, 180, r + t)
    return out
