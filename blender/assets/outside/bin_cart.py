"""Wheeled bin of the city, 95 gallons: tapered body with a rolled rim, ribs, catch bar for the truck, foot well at the axle, domed lid on a back hinge, wheels with tread, hot stamped print, a tied bag or flat boxes inside.
Origin: ground, centre of the footprint; the front (opening side) looks to -Y, the handle and wheels are at +Y. build(ctx, kind="trash" | "recycle", fill=0..1, seed). A prop that can be tipped and pulled; the lid is a joint."""
import math
import numpy as np
import site_common as S
META = {"id": "bin_cart", "size": [0.66, 0.84, 1.13], "room": "ext_yard", "prop": True}
Z0, Z1 = 0.055, 0.985              # bottom and rim of the body
HINGE = (0.0, 0.400, 1.030)       # the lid turns round the handle bar, so it can hang down behind the bin

def sec(z, grow=0.0, n=5):
    """Outline of the body at the height z. The back is nearly upright, the front leans out."""
    t = (z - Z0) / (Z1 - Z0); w = 0.435 + 0.125 * t + 2 * grow; y0 = -0.190 - 0.170 * t - grow; y1 = 0.255 + 0.060 * t + grow; r = 0.055 + 0.02 * t; P = S.rounded(w, y1 - y0, r, n); P[:, 1] += (y0 + y1) / 2; return P
ring = lambda z, g=0.0, dz=0.0: np.column_stack([sec(z, g), np.full(24, z + dz)])

def front(o, sides=False):
    """Letters as a print: only the faces that look out (with their sides if they are raised). A quarter of the triangles."""
    if getattr(o, "data", None) is None: return o
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z < (-0.5 if sides else 0.5)], context="FACES"); bmesh.ops.dissolve_limit(b, angle_limit=0.02, verts=b.verts, edges=b.edges); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o

def build(ctx, kind="trash", fill=0.55, seed=0):
    import hl
    root = ctx.root("bin_cart"); C = "site_bin_grey" if kind == "trash" else "site_bin_blue"; M = S.Mesh(); G = S.rng("bin", kind, seed)
    R = [np.column_stack([sec(Z0, -0.05), np.full(24, Z0 + 0.014)]), np.column_stack([sec(Z0, -0.022), np.full(24, Z0 + 0.004)]), ring(Z0, 0.0, 0.012), ring(0.115), ring(0.30), ring(0.60), ring(0.84), ring(0.845, 0.007), ring(0.868, 0.009), ring(0.873, 0.001), ring(0.945), ring(0.950, 0.018), ring(0.958, 0.024), ring(Z1 - 0.004, 0.025), ring(Z1, 0.021), ring(Z1, 0.0), ring(Z1 - 0.012, -0.0045), ring(0.60, -0.0045), ring(0.115, -0.0045), np.column_stack([sec(Z0, -0.02), np.full(24, Z0 + 0.020)])]
    M.loft(np.array(R), C, closed=True, sharp=42);
    P = sec(Z0, -0.02); T = S.ears(P); V = np.column_stack([P, np.full(24, Z0 + 0.020)]); M.add(V, T, P[T], C); P = sec(Z0, -0.05); V = np.column_stack([P, np.full(24, Z0 + 0.014)]); M.add(V, T[:, ::-1], P[T[:, ::-1]], C)
    for sx in (-1, 1):                       # ribs that keep the side walls straight
        for y in (-0.13, 0.12): Q = [np.array([sx * (0.435 + 0.125 * (z - Z0) / 0.93) / 2 + sx * 0.0015, y - 0.10 * (z - Z0) / 0.93 * (1 if y < 0 else 0.2), z]) for z in (0.13, 0.30, 0.55, 0.80)]; M.tube(Q, [0.006, 0.0095, 0.0095, 0.006], C, 8, flat=1.0)
    M.box((0.30, 0.060, 0.070), (0, -0.140, 0.035), C, 0.012, seed=6, round_=True)          # moulded foot: without it the front hung 59 mm over the ground and the bin fell forward when touched
    M.box((0.40, 0.030, 0.020), (0, -0.352, 0.700), C, 0.006, seed=1, round_=True); M.box((0.36, 0.020, 0.105), (0, -0.331, 0.755), C, 0.005, seed=2, round_=True)              # catch bar for the arm of the truck
    M.tube([(-0.17, -0.352, 0.655), (0.17, -0.352, 0.655)], 0.011, "site_steel", 12); [M.box((0.022, 0.05, 0.04), (sx * 0.175, -0.335, 0.655), C, 0.005, seed=3, round_=True) for sx in (-1, 1)]
    for sx in (-1, 1): M.box((0.052, 0.120, 0.150), (sx * 0.200, 0.262, 0.135), C, 0.012, seed=4, round_=True); M.box((0.030, 0.105, 0.044), (sx * 0.215, 0.330, 0.943), C, 0.010, seed=5, round_=True)
    M.tube([(-0.292, 0.300, 0.128), (0.292, 0.300, 0.128)], 0.0085, "site_steel", 12)
    for sx in (-1, 1): p = S.catmull([(sx * 0.206, 0.312, 0.943), (sx * 0.207, 0.353, 0.9435), (sx * 0.206, 0.3835, 0.965), (sx * 0.203, 0.397, 1.004), (sx * 0.186, 0.400, 1.027), (sx * 0.166, 0.400, 1.030), (sx * 0.08, 0.400, 1.030), (0, 0.400, 1.030)], 5); M.tube(p, 0.0135, C, 12, caps=False)
    for sx in (-1, 1):                       # wheels: solid tyre on a plastic rim
        W = S.move((sx * 0.262, 0.300, 0.128), ry=90 * sx); M.lathe([(0.100, -0.030), (0.118, -0.029), (0.1255, -0.024), (0.128, -0.015), (0.128, 0.015), (0.1255, 0.024), (0.118, 0.029), (0.100, 0.030)], "rubber_black", 40, M=W, sharp=45, wobble=None); M.lathe([(0.022, -0.026), (0.036, -0.026), (0.040, -0.012), (0.088, -0.010), (0.094, -0.026), (0.1002, -0.028)], "site_plastic_dark", 28, M=W, sharp=40)
        M.lathe([(0.1002, 0.028), (0.094, 0.026), (0.088, 0.010), (0.040, 0.012), (0.036, 0.030), (0.020, 0.033), (0.0, 0.034)], "site_plastic_dark", 28, M=W, sharp=40)
        for k in range(6): M.box((0.050, 0.008, 0.014), (0.064, 0, 0.014), "site_plastic_dark", 0.002, M=W @ S.move(rz=k * 60), seed=k)
    S.obj(ctx, M, "bin_body", root); W = S.Mesh(); zs = (0.115, 0.30, 0.60, 0.838)       # dust and splashes from below on all sides, scratches where the arm of the truck takes hold
    for k in (0, 12): q = (np.arange(13) + k + 3) % 24; W.patch(np.stack([np.column_stack([sec(z, 0.0006)[q], np.full(13, z)]) for z in zs], 1), 1, box=(0, 1, 0.34, 1))
    f = sec(0.60, 0.0010); q = np.nonzero(f[:, 1] < f[:, 1].min() + 0.03)[0]; q = q[np.argsort(f[q, 0])]; W.patch(np.stack([np.column_stack([sec(z, 0.0010)[q], np.full(len(q), z)]) for z in (0.60, 0.838)], 1), 2, box=(0.05, 0.95, 0.12, 0.62)); S.obj(ctx, W, "bin_wear", root, shadow=False)
    pr = {"trash": ("TRASH", "95 GAL   MAX 335 LB"), "recycle": ("RECYCLE", "PAPER  CANS  JARS  JUGS")}[kind]; tl = math.degrees(math.atan2(0.170, Z1 - Z0)); fy = lambda z: -0.190 - 0.170 * (z - Z0) / (Z1 - Z0) - 0.0012
    front(hl.text("bin_t1", pr[0], 0.070, 0.0006, (0, fy(0.500), 0.500), ctx.mat("site_bin_print"), root, rot=(90 + tl, 0, 0))); front(hl.text("bin_t2", pr[1], 0.021, 0.0006, (0, fy(0.442), 0.442), ctx.mat("site_bin_print"), root, rot=(90 + tl, 0, 0))); front(hl.text("bin_t3", "ASHBY FALLS   " + ("0418-T" if kind == "trash" else "0418-R"), 0.017, 0.0006, (0, fy(0.405), 0.405), ctx.mat("site_bin_print"), root, rot=(90 + tl, 0, 0)))
    # lid: two hinge arms, shallow dome, drip edge, grip lip at the front
    L = S.Mesh(); lo = lambda g: S.rounded(2 * (0.318 + g), 0.760 + 2 * g, max(0.085 + g, 0.016), 7) + (0, -0.426); tz = lambda x, y: -0.0085 * (-0.048 - y) / 0.754 + 0.0022 * np.sin(5.2 * x + 0.9 + seed) * (-0.05 - y) / 0.75          # falls to the front; polyethylene that lay in the sun is never straight again
    top = [(-0.0008, -0.0365), (-0.0022, -0.0330), (-0.0055, -0.0305), (-0.030, -0.0280), (-0.0345, -0.0268), (-0.0385, -0.0225), (-0.0425, -0.0160), (-0.0470, -0.0128), (-0.075, -0.0085), (-0.120, -0.0035), (-0.175, 0.0005), (-0.235, 0.0028), (-0.290, 0.0036)]; under = [(g - 0.0032, z - 0.0036) for g, z in top]
    ring_ = lambda g, z: (lambda P: np.column_stack([P, z + tz(P[:, 0], P[:, 1])]))(lo(g)); L.loft(np.array([ring_(g, z) for g, z in [*under[::-1], (-0.0038, -0.0590), (-0.0012, -0.0612), (0.0014, -0.0600), (0.0016, -0.0560), *top]]), C, closed=True, sharp=32, caps=True)          # skin of 3.6 mm: rolled drip edge, flat flange, step up to the crowned panel, corners of 85 mm as moulded
    tg, th = np.array([-g for g, z in top[7:]]), np.array([z for g, z in top[7:]]); crown = lambda x, y: np.interp(np.minimum(0.318 - np.abs(x), np.minimum(-0.046 - y, y + 0.806)), tg, th) + tz(x, y)
    for sx, q in ((-1, 1.0), (1, 1.06)):       # two moulded ribs, 34 mm wide and 5 mm high, that run out into the skin at both ends
        X, Y = np.meshgrid(sx * 0.196 + np.array([-17, -13.5, -9.5, -5, 0, 5, 9.5, 13.5, 17]) * 1e-3, np.concatenate([np.linspace(-0.700, -0.625, 6), np.linspace(-0.50, -0.27, 3), np.linspace(-0.190, -0.125, 6)])); u = np.clip(np.abs(X - sx * 0.196) / 0.0165, 0, 1); e = S.smooth((Y + 0.700) / 0.075) * S.smooth((-0.125 - Y) / 0.065); L.loft(np.stack([X, Y, crown(X, Y) - 0.0005 + (0.0054 * q * (1 - u ** 2.6) ** 1.4) * e], 2), C, sharp=80)
    L.box((0.230, 0.034, 0.011), (0, -0.815, -0.0480 + float(tz(0, -0.80))), C, 0.0050, seed=8, round_=True)
    for sx in (-1, 1): L.box((0.036, 0.100, 0.016), (sx * 0.145, -0.0675, -0.012), C, 0.006, seed=9, round_=True); L.lathe([(0.0150, -0.018), (0.0205, -0.018), (0.0205, 0.018), (0.0150, 0.018), (0.0150, -0.018)], C, 14, M=S.move((sx * 0.145, 0, 0), ry=90), sharp=40)
    lid = S.obj(ctx, L, "bin_lid", root, at=HINGE); front(hl.text("bin_t4", "NO HOT ASHES" if kind == "trash" else "NO PLASTIC BAGS", 0.034 if kind == "trash" else 0.028, 0.0012, (0, -0.655, 0.0012 + float(tz(0, -0.655))), ctx.mat(C), lid, rot=(1.1, 0, 0)), True); ctx.hs(lid, {"joint": "hinge", "axis": "-x", "min": 0, "max": 262, "name": "bin lid", "feel": "lid", "mass": 1.6}); S.col(ctx, lid, (0.60, 0.72, 0.030), (0, -0.435, -0.018), mat="plastic")
    I = S.Mesh(); zt = Z0 + 0.03 + max(fill, 0.40) * 0.85          # a tied bag is that tall
    if kind == "trash" and fill > 0:         # white kitchen bag, tied, slumped into the corner
        P = sec(zt - 0.05, -0.030); n = 40; th = np.arange(n) / n * S.TAU; c = np.array([0.02, P[:, 1].mean() + 0.02]); rx, ry = np.ptp(P[:, 0]) / 2 * 0.95, np.ptp(P[:, 1]) / 2 * 0.95; ph = G.uniform(0, 6, 3); fold = lambda f: 1 + f * (0.055 * np.sin(th * 7 + ph[0]) + 0.035 * np.sin(th * 13 + ph[1]) + 0.02 * np.sin(th * 21 + ph[2])); B = []
        for h, s, f, e in ((-0.34, 0.80, 0.4, 0), (-0.26, 0.97, 0.5, 0), (-0.12, 1.0, 0.5, 0), (-0.02, 0.96, 0.6, 0.006), (0.045, 0.78, 0.8, 0.012), (0.080, 0.50, 1.4, 0.015), (0.100, 0.24, 2.4, 0.010), (0.118, 0.085, 3.0, 0), (0.132, 0.055, 1.5, 0), (0.150, 0.10, 4.2, 0.008), (0.185, 0.17, 5.0, 0.016)): q = fold(f) * s; B.append(np.column_stack([c[0] + rx * q * np.cos(th), c[1] + ry * q * np.sin(th), zt + h + e * np.sin(th * 5 + ph[1])]))
        I.loft(np.array(B), "site_bag", closed=True, sharp=80); I.loft(np.array(B[-3:]) * 1.0, "site_bag", closed=True, flip=True, sharp=80)
    elif fill > 0:                           # flattened cartons and one that nobody flattened
        for q in range(4): I.box((0.40 - 0.03 * q, 0.006, 0.46 + 0.05 * (q % 2)), (0.01 * (q - 1), -0.16 + 0.045 * q, zt - 0.10 + 0.02 * q), "site_carton", 0.0015, M=S.move((0, 0, 0), rz=G.uniform(-4, 4), rx=G.uniform(-5, 1)), seed=q)
        I.box((0.27, 0.20, 0.17), (-0.05, 0.150, zt + 0.02), "site_carton", 0.002, M=S.move(rz=9, ry=5), seed=7); I.box((0.30, 0.40, 0.30), (0, 0.02, zt - 0.30), "site_carton", 0.004, seed=8)
    S.obj(ctx, I, "bin_inside", root)
    ctx.hs(root, {"prop": True, "mass": 15.5 + 9 * fill, "mat": "plastic", "collider": "compound", "name": "trash bin" if kind == "trash" else "recycling bin", "com": [0, 0.05, 0.42]})
    lean = math.degrees(math.atan2(0.17, 0.93)); ls = math.degrees(math.atan2(0.0625, 0.93)); lb = math.degrees(math.atan2(0.06, 0.93)); C_ = lambda *a: ctx.col(root, *a)
    C_((0.30, 0.060, 0.070), (0, -0.140, 0.035)); C_((0.40, 0.42, 0.030), (0, 0.030, 0.045)); C_((0.50, 0.018, 0.93), (0, -0.270, 0.520), (lean, 0, 0)); C_((0.50, 0.018, 0.93), (0, 0.281, 0.520), (-lb, 0, 0))
    for sx in (-1, 1): C_((0.018, 0.56, 0.93), (sx * 0.245, 0.005, 0.520), (0, sx * ls, 0)); C_((0.050, 0.20, 0.245), (sx * 0.262, 0.300, 0.1225))
    if fill > 0: C_((0.40, 0.40, zt - 0.10), (0, 0.0, zt / 2 + 0.01))
    C_((0.42, 0.03, 0.03), (0, 0.400, 1.028)); return root
