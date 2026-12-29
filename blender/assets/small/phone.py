"""Smartphone in a rubber case, lies on the table, the top points to +Y. n = 0 black case, 1 sage case, 2 blue case and a cracked corner. face = "up" or "down". A touch lights the screen (behaviour gadget_screen).
bare=True: without the case (thinner, dark metal frame)."""
import math, random
import hl
from desk_common import join, move, paint, prop, rest
from desk_device import edge, loft, patch, screen, shell
META = {"id": "phone", "size": [0.075, 0.151, 0.0105], "room": "f1_kitchen"}

def cracks(ctx, x, y, z, seed):
    """A star of hair cracks from the corner (x, y) inwards, as lines 0.1 mm wide just above the glass."""
    r = random.Random(seed); P = []
    def line(p, a, L, w, deep=0):
        q = [p]; n = max(2, int(L / 0.004))
        for _ in range(n): a += r.uniform(-0.30, 0.30); s = L / n * r.uniform(0.7, 1.3); q.append((q[-1][0] + s * math.cos(a), q[-1][1] + s * math.sin(a)))
        q = [(max(-0.0335, min(0.0335, u)), max(-0.0705, min(0.0705, v)), z) for u, v in q]; P.append(paint(ctx, hl.sweep("crack", q, [(-w, 0), (w, 0), (0, 0.00003)]), "m_alu"))
        if deep < 2:
            for k in range(1, len(q) - 1):
                if r.random() < 0.30: line(q[k][:2], a + r.choice((-1, 1)) * r.uniform(0.5, 1.2), L * r.uniform(0.2, 0.5), w * 0.8, deep + 1)
    for a in (195, 214, 236, 252, 263): line((x, y), math.radians(a + r.uniform(-6, 6)), r.uniform(0.014, 0.050), 0.00007)
    return P

def build(ctx, seed=0, n=0, face="up", bare=False):
    root = ctx.root("phone"); W, H, R, T = (0.0752, 0.1508, 0.0118, 0.0102) if not bare else (0.0716, 0.1468, 0.0100, 0.0080); sw = ["p_soft", "p_sage", "p_navy"][n % 3] if not bare else "m_aludark"; top = T - 0.0009 if not bare else T - 0.0004
    prof = [(2.6e-3, 0.0), (0.0011, 0.0004), (0.0003, 0.0014), (0, 0.0028), (0, T - 0.0022), (0.0004, T - 0.0008), (0.0010, T), (0.0016, T - 0.0001), (0.0018, top)] if not bare else edge(0, T, 0.0022, 0.0018); P = [shell(ctx, "case", W, H, R, prof, sw, {-2: "p_blackgloss"}, 6)]
    isl = shell(ctx, "island", 0.0310, 0.0310, 0.0080, [(0.0010, -0.00045), (0, 0.0002), (0, 0.0010)][::1], "p_blackgloss", None, 4); isl.data.transform(hl.Matrix.Translation((0.0165, H / 2 - 0.0225, 0))); P.append(isl)                # seen from the back it sits top left
    for x, y in ((0.0240, H / 2 - 0.0160), (0.0095, H / 2 - 0.0290), (0.0240, H / 2 - 0.0290)):
        q = hl.lathe("lens", [(0.0058, 0.0002), (0.0058, -0.0011), (0.0054, -0.0014), (0.0050, -0.0011), (0.0020, -0.0009), (0, -0.0009)], (x, y, 0), n=20); paint(ctx, q, "m_steel_dark" if x > 0.02 else "p_blackgloss"); P.append(q)
    P.append(patch(ctx, "flash", 0.0044, 0.0044, 0.0021, (0.0095, H / 2 - 0.0160, -0.00046), "p_offwhite", 0.0002, 4, "-z"))
    for x, y, L in ((W / 2 - 0.0003, 0.020, 0.0110), (-W / 2 + 0.0003, 0.030, 0.0095), (-W / 2 + 0.0003, 0.016, 0.0095)): P.append(patch(ctx, "button", L, 0.0030, 0.0014, (x, y, T * 0.5), sw, 0.0009, 3, "x" if x > 0 else "-x", 0.0003))
    P.append(patch(ctx, "port", 0.0096, 0.0036, 0.0017, (0, -H / 2 - 0.00002, T * 0.47), "p_black", 0.0001, 4, "-y")); P += [patch(ctx, "holes", 0.0012, 0.0012, 0.0005, (s * (0.0110 + i * 0.0024), -H / 2 - 0.00002, T * 0.47), "p_black", 0.0001, 2, "-y") for s in (-1, 1) for i in range(4)]
    P.append(patch(ctx, "cam", 0.0036, 0.0036, 0.0017, (0, H / 2 - 0.0088, top + 0.00052), "p_blackgloss", 0.00002, 4)); P.append(patch(ctx, "ear", 0.0110, 0.0007, 0.0003, (0, H / 2 - 0.0027 if not bare else H / 2 - 0.0016, top + 0.00001), "p_soft", 0.00002, 2))
    if n % 3 == 2: P += cracks(ctx, 0.0325, H / 2 - 0.0075, top + 0.00052, seed + 3)
    o = join(P, "phone"); s = screen(ctx, root, W - 0.0060, H - 0.0062, R - 0.0035, (0, 0, top)); o.parent = root; lift = 0.0014; D = T + lift
    if face == "down": o.rotation_euler = s.rotation_euler = (0, math.pi, 0); o.location = (0, 0, T + 0.0002); s.location = (0, 0, T + 0.0002 - top)
    else: a = math.degrees(math.atan2(lift, H * 0.86)); o.rotation_euler = s.rotation_euler = (math.radians(a), 0, 0); k = math.radians(a); o.location = (0, 0, H / 2 * math.sin(k) + 0.00005); s.location = (0, -top * math.sin(k), H / 2 * math.sin(k) + 0.00005 + top * math.cos(k))   # leans on the camera
    hl.update(); low = min((o.matrix_world @ v.co).z for v in o.data.vertices); o.location.z -= low; s.location.z -= low
    ctx.col(root, (W, H, T), (0, 0, T / 2 + (0.0003 if face == "down" else 0.0006))); return prop(ctx, root, 0.208 if not bare else 0.172, "plastic", "phone", behavior="gadget_screen", kind="phone", look=n % 3, grip={"rot": [68, 0, 0] if face == "up" else [-68, 180, 0], "dist": 0.34, "right": 0.05, "up": -0.08, "upright": True})
