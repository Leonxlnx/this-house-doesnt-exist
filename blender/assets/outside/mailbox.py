"""Curb side mailbox, 6.9 x 8.9 x 20 inch: thin steel sheet with a rolled hem at the mouth, pressed beads behind it, ribbed floor, door with pressed letters that hangs at the bottom, hook handle, plastic flag on a bracket, house number on vinyl tiles. It stands on a painted cedar post with arm, mounting board and brace.
Nine winters old: one kicked corner, scratches of rings and keys, dust on the roof, rust only where sheet really rusts (hems, rivets, chips). All of that is in the pictures of cook/lanes/C_tools/site_box.mjs, which uses the same numbers.
Origin: ground below the middle of the box; the door looks to -Y (the street), the post stands behind the box (middle at y = POST) with 6 mm of air between them. build(ctx, number, flag=0..90 (position at the start), seed). FLOOR: point on the ribs of the floor where mail lies."""
import math
import numpy as np
import site_common as S
META = {"id": "mailbox", "size": [0.24, 0.72, 1.42], "room": "ext_street"}
W, L, H0, HEM = 0.175, 0.510, 0.1385, 0.014      # width, length, height of the straight sides over the floor, how far the sides reach down over the mounting board
R, T = W / 2, 0.0008                             # radius of the roof, thickness of the sheet
Y0, BZ = -0.355, 0.975                           # mouth of the box, height of its floor
RIB = 0.0125                                     # tops of the ribs over BZ
FLOOR = (0.0, Y0 + 0.19, BZ + RIB)
POST = 0.207                                     # middle of the post; its back, where the list for the party hangs, is 0.0465 further
PIVOT = (Y0 + 0.100, BZ + 0.098)                 # of the flag
RIVETS = (0.030, 0.140, 0.255, 0.370, 0.480)     # along the lower hem, 6.5 mm below the floor
SIDE = H0 + HEM; ARC = 2 * SIDE + math.pi * R    # way over the skin from hem to hem

ZS = np.array([-HEM, -0.010, 0.0, 0.012, 0.028, 0.045, 0.062, 0.080, 0.098, 0.114, 0.128, H0]); NA = 32
def section(o=0.0):
    """Section of the skin, o outside of the sheet: right side up, over the roof, left side down. Points (x, z) and the way along the skin. The roof runs into the sides without a kink."""
    a = np.arange(1, NA) / NA * math.pi; x = np.concatenate([np.full(len(ZS), R + o), (R + o) * np.cos(a), np.full(len(ZS), -R - o)]); z = np.concatenate([ZS, H0 + (R + o) * np.sin(a), ZS[::-1]]); way = np.concatenate([ZS + HEM, SIDE + R * a, ARC - HEM - ZS[::-1]]); return x, z, way
def beaten(P):
    """What nine winters did to the box: a ball on the left side, a branch on the roof, a parcel on the right, the mouth a millimetre out of true (only inwards, the door has to close over it)."""
    P = np.array(P, float); x, y, z = P[..., 0], P[..., 1] - Y0, P[..., 2] - BZ; L_, R_ = x < -0.03, x > 0.03
    dx = L_ * (0.0068 * np.exp(-((y - 0.325) / 0.052) ** 2 - ((z - 0.100) / 0.036) ** 2) + 0.0012 * np.exp(-(y / 0.030) ** 2 - ((z - 0.085) / 0.045) ** 2)) - R_ * (0.0024 * np.exp(-((y - 0.215) / 0.028) ** 2 - ((z - 0.118) / 0.020) ** 2) + 0.0007 * np.exp(-(y / 0.035) ** 2 - ((z - 0.050) / 0.030) ** 2))
    P[..., 2] = P[..., 2] - 0.0055 * np.exp(-((y - 0.402) / 0.050) ** 2 - ((x - 0.022) / 0.038) ** 2) * (z > 0.14); P[..., 0] = x + dx; return P

BD, NR = 0.0927, 32                              # half width of the door, it closes over the hem with 0.8 mm of air
def plate(e, h, low=None):
    """Outline of the door, e inside its edge, at the height h outwards. low: height of the points along the bottom edge, which has no flange (it would turn up through the floor)."""
    r = BD - e; zc, zb = H0 - 0.001, -0.0005 + e; a = np.arange(1, NR) / NR * math.pi; k = np.linspace(0, 1, 9); bx = np.linspace(-(r - 0.0006), r - 0.0006, 13)
    x = np.concatenate([np.full(9, r), r * np.cos(a), np.full(9, -r), bx]); z = np.concatenate([zb + (zc - zb) * k, zc + r * np.sin(a), zc - (zc - zb) * k, np.full(13, zb)]); d = np.full(len(x), float(h)); d[-13:] = h if low is None else low; return np.stack([x, z, d], 1)
def kicked(x, z): return -0.0028 * np.exp(-((x - 0.060) / 0.0125) ** 2 - ((z - 0.031) / 0.012) ** 2) + 0.0007 * np.exp(-((x - 0.044) / 0.010) ** 2 - ((z - 0.045) / 0.011) ** 2) - 0.0016 * np.exp(-((x + 0.040) / 0.022) ** 2 - ((z - 0.165) / 0.020) ** 2)      # the snow plough, and a football

def fillet(P, r, n=3):
    """Polygon with rounded corners."""
    P = np.asarray(P, float); out = []
    for i in range(len(P)):
        a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]; u, v = S.unit(a - b), S.unit(c - b); k = min(r / max(math.tan(math.acos(np.clip(u @ v, -1, 1)) / 2), 0.2), 0.45 * np.linalg.norm(a - b), 0.45 * np.linalg.norm(c - b)); p, q = b + u * k, b + v * k
        for t in np.linspace(0, 1, n + 1): out.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    return np.array(out)
def rivet(M, at, r=0.0040, h=0.0017, mat="site_box_in", **k): M.lathe([(r, 0), (r * 0.92, h * 0.45), (r * 0.58, h * 0.86), (0, h)], mat, 10, M=S.move(at, **k), sharp=70)

def build(ctx, number="418", flag=0, seed=0):
    import hl
    root = ctx.root("mailbox"); M = S.Mesh(); y1 = Y0 + L; SK, IN = "site_box_skin", "site_box_in"
    # ---- sheet: hem of 4.4 mm rolled round a wire, three beads behind it, two at the back
    th = np.radians([-90, -50, -10, 30, 65, 100, 140]); rc = 0.0022; hem = [(rc - rc * math.cos(q), rc - T + rc * math.sin(q)) for q in th]; bead = lambda c: [(c + d, o) for d, o in ((-0.0033, 0), (-0.0017, 0.0008), (0, 0.0015), (0.0017, 0.0008), (0.0033, 0))]
    body = [(0.0060, 0.0), *bead(0.0165), *bead(0.0255), *bead(0.0345), *[(v, 0.0) for v in (0.055, 0.085, 0.115, 0.145, 0.170, 0.190, 0.205, 0.220, 0.240, 0.265, 0.290, 0.310, 0.330, 0.350, 0.370, 0.390, 0.410, 0.435, 0.455)], *bead(0.4710), *bead(0.4800), (L - 0.0030, 0.0)]
    notch = lambda y: np.interp(y, [0.0088, 0.0135], [0.0068, -HEM])          # the lower corners of the mouth are cut away, the door turns through there
    def rows(L_): P, U = [], []; [(lambda x, z, w: (P.append(np.stack([x, np.full(len(x), Y0 + y), BZ + np.maximum(z, notch(y))], 1)), U.append(np.stack([w / ARC, np.full(len(x), 0.2 + 0.8 * y / L)], 1))))(*section(o)) for y, o in L_]; return beaten(np.array(P)), np.array(U)
    P, U = rows([*hem, *body, (L, -0.0018)]); M.loft(P, SK, uv=U, flip=True, sharp=62); Q, V = rows([(hem[0][0], -T), *[(y, o - T) for y, o in body]]); M.loft(Q, IN, sharp=62)
    a, b = P[len(hem):-1], Q[1:]                                                                   # cut edges below
    M.loft(np.stack([a[:, 0], b[:, 0]], 1), IN, flip=False, sharp=30); M.loft(np.stack([b[:, -1], a[:, -1]], 1), IN, flip=False, sharp=30)
    x, z, _ = section(-0.0018); M.prism(np.stack([x, z], 1), 0.0, 0.0030, IN, bev=0.0006, M=S.move((0, y1 - 0.0030, BZ), rx=90) @ S.move(ry=180), bottom=True)
    for sx in (-1, 1): [rivet(M, (sx * (R - 0.0002), Y0 + y, BZ - 0.0065), ry=90 * sx) for y in RIVETS]
    # ---- floor: 22 ribs lengthwise, let in 8 mm behind the mouth, its front edge bent down
    n = 6 * 21; hx = R - T - 0.0006; x = np.linspace(-hx, hx, n + 1); w = x + R; rib = BZ + RIB - 0.0024 * (0.5 + 0.5 * np.cos(w / 0.008 * S.TAU)); fl = lambda y, z: np.stack([x, np.full(n + 1, y), np.broadcast_to(z, n + 1)], 1); fy = (Y0 + 0.0085, Y0 + 0.0085, Y0 + 0.17, Y0 + 0.34, y1 - 0.0040); F = np.array([fl(fy[0], BZ - 0.010), *[fl(v, rib - 0.0006 * math.sin(math.pi * k / 3)) for k, v in enumerate(fy[1:])]]); U = np.stack([np.repeat(((np.array(fy) - Y0) / L)[:, None], n + 1, 1), np.repeat((0.2 * (0.02 + 0.96 * w / W))[None], 5, 0)], 2); U[0, :, 0] += 0.02; M.loft(F, SK, uv=U, sharp=62)
    # spring clip of the latch on the roof
    c = np.array([(0.0145, 0.0052), (0.0175, 0.0058), (0.0215, 0.0040), (0.0250, 0.0026), (0.0440, 0.0026)]); zr = BZ + H0 + R; M.loft(np.array([[(-0.009, Y0 + y, zr + h), (0.009, Y0 + y, zr + h), (0.009, Y0 + y, zr + h - 0.0011), (-0.009, Y0 + y, zr + h - 0.0011)] for y, h in c]), "site_steel", closed=True, caps=True, sharp=40); [M.lathe([(0.0024, 0), (0.0020, 0.0008), (0, 0.0011)], "site_steel", 10, M=S.move((sx, Y0 + 0.0385, zr + 0.0026)), sharp=70) for sx in (-0.0050, 0.0050)]
    # bracket of the flag
    M.box((0.0110, 0.030, 0.045), (R + 0.0053, *PIVOT), IN, 0.0022, seed=4, round_=True); S.obj(ctx, M, "mailbox_box", root)
    # ---- number on vinyl tiles, stuck on by eye; one corner has come loose
    N = S.Mesh(); G = S.rng("mailbox digits", number); k0 = (len(number) - 1) / 2
    for sx in (1, -1):
        for k, ch in enumerate(number):
            tilt = float(G.uniform(-1.8, 1.8)); c = np.array([Y0 + 0.268 + sx * (k - k0) * 0.0465 + G.normal(0, 0.0007), BZ + 0.0445 + G.normal(0, 0.0009)]); ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); O = S.rounded(0.0430, 0.0610, 0.0025, 3); loose = 0.0045 if (sx, k) == (1, len(number) - 1) else 0.0; g = [O * s for s in (1.0, 0.86, 0.60, 0.02)]
            def lay(P, h): u, v = P[:, 0], P[:, 1]; up = loose * np.clip((u / 0.0215 + v / 0.0305 - 1.22) / 0.78, 0, 1) ** 1.6; return beaten(np.stack([np.full(len(u), sx * R), c[0] + sx * (u * ca - v * sa), BZ * 0 + c[1] + u * sa + v * ca], 1)) + np.stack([sx * (0.0002 + h + up), 0 * u, 0 * u], 1)
            N.loft(np.array([lay(g[0], 0.0), lay(g[0], 0.00028), *[lay(q, 0.00028) for q in g[1:]]]), "site_vinyl", closed=True, sharp=40); N.loft(np.array([lay(g[0], 0.0), lay(g[1], 0.0), lay(g[2], 0.0)]), "site_vinyl", closed=True, flip=True, sharp=40)
            q = beaten(np.array([[sx * R, c[0], c[1]]]))[0]; hl.text(f"num_{sx}_{k}", ch, 0.054, 0.00012, (float(q[0]) + sx * 0.00052, float(c[0]), float(c[1])), ctx.mat("site_digit"), root, rot=(90, tilt, 90 * sx))
    S.obj(ctx, N, "mailbox_tiles", root, shadow=False)
    # ---- post 4 x 4, cap, mounting board, arm, brace. The grain and the brush marks follow each board
    P = S.Mesh(); Wd = "site_post_paint"; lying = lambda y, z: S.move((0, y, z), rx=90); P.box((0.092, 0.092, 1.33), (0, POST, 0.645), Wd, 0.0028, seed=11, round_=True); P.box((0.128, 0.128, 0.020), (0, POST, 1.316), Wd, 0.004, seed=12, round_=True); a = 0.056; V = np.array([(-a, POST - a, 1.326), (a, POST - a, 1.326), (a, POST + a, 1.326), (-a, POST + a, 1.326), (0, POST, 1.368)]); F = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]); P.add(V, F, S.box_uv(V, F, 13), Wd, sharp=20)
    P.box((W - 0.0026, 0.019, 0.462), (0, 0, 0), Wd, 0.0015, seed=15, M=lying(Y0 + 0.262, BZ - 0.0085)); ya, yb = Y0 + 0.036, POST + 0.084; P.box((0.088, 0.062, yb - ya), (0, 0, 0), Wd, 0.0030, seed=14, round_=True, M=lying((ya + yb) / 2, BZ - 0.0490))
    u = np.linspace(0, 1, 12); top = BZ - 0.0812; lo = np.stack([-0.0012 - 0.290 * u, 0.555 + (top - 0.555) * u ** 0.72], 1); hi = np.stack([-0.0012 - 0.214 * u[::-1], 0.662 + (top - 0.662) * u[::-1] ** 0.80], 1); br = np.concatenate([lo, hi]); br = br if _area(br) > 0 else br[::-1]; P.prism(br + (POST - 0.046, 0), -0.021, 0.021, Wd, bev=0.0024, M=_yz(), bottom=True, seed=16)          # a joint of 1.2 mm is open at both ends
    plug = lambda at, **k: P.lathe([(0.0047, 0), (0.0044, 0.00035), (0.0030, 0.00018), (0, 0.00010)], Wd, 14, M=S.move(at, **k), sharp=60)          # screw heads under filler
    for sx in (-1, 1): [plug((sx * 0.0460, POST + dy, BZ + dz), ry=90 * sx) for dy, dz in ((-0.021, -0.037), (0.018, -0.062))]; [plug((sx * 0.0210, POST - 0.046 + dy, z), ry=90 * sx) for dy, z in ((-0.017, 0.596), (-0.021, 0.648), (-0.222, 0.880), (-0.262, 0.884))]
    S.obj(ctx, P, "mailbox_post", root)
    K = S.Mesh(); g = np.linspace                     # soil, algae, the string trimmer and a split at the foot of the post: one picture for the four faces
    for k, (nx, ny) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))): u, v = np.meshgrid(g(-0.0432, 0.0432, 2), g(0.0, 0.36, 4), indexing="ij"); K.patch(np.stack([nx * 0.0466 - u * ny, POST + ny * 0.0466 + u * nx, v], 2), 0, "site_post_foot", grid=(1, 1), box=(k / 4, k / 4 + 0.25, 0, 1))
    S.obj(ctx, K, "post_dirt", root, shadow=False)
    for k, ch in enumerate(number): hl.text(f"num_p{k}", ch, 0.060, 0.0012, (float(G.normal(0, 0.0009)), POST - 0.0467, 0.500 - k * 0.0745), ctx.mat("site_box_black"), root, rot=(90, float(G.uniform(-1.4, 1.4)), 0))
    # ---- door: one pressed sheet with a rolled border and a flange over the hem at the sides and the top; it hangs in two pins
    D = S.Mesh(); d = (0.0, Y0 + 0.0022, BZ + 0.001); TX = S.move(rx=90)
    def sheet(E, inner):
        rings = [plate(e, h, low) for e, h, low in E]; last = rings[-1]; rings += [np.column_stack([last[:, 0] * s, 0.100 + (last[:, 1] - 0.100) * s, last[:, 2]]) for s in (0.93, 0.86, 0.79, 0.72, 0.64, 0.55, 0.45, 0.34, 0.22, 0.10, 0.004)]; A = np.array(rings); A[..., 2] += kicked(A[..., 0], A[..., 1]) * (A[..., 2] > 0.0021)
        C = np.concatenate([A, A[:, :1]], 1); u = (C[..., 0] + 0.095) / 0.190 * 0.5; D.loft(A, "site_box_door", closed=True, uv=np.stack([1 - u if inner else u, np.minimum((C[..., 1] + 0.001 + 0.008) / 0.2375, 0.998)], 2), M=TX, flip=inner, sharp=62)
    sheet([(0, -0.0095, 0.0026), (0, 0.0030, 0.0030), (0.0005, 0.0043, 0.0043), (0.0015, 0.0049, 0.0049), (0.0030, 0.0051, 0.0051), (0.0046, 0.0048, 0.0048), (0.0062, 0.0041, 0.0041), (0.0078, 0.0038, 0.0038), (0.0105, 0.0038, 0.0038)], False)
    sheet([(0, -0.0095, 0.0026), (T, -0.0095, 0.0026), (T, 0.0024, 0.0028), (0.0016, 0.0038, 0.0038), (0.0030, 0.0043, 0.0043), (0.0046, 0.0040, 0.0040), (0.0062, 0.0033, 0.0033), (0.0078, 0.0030, 0.0030), (0.0105, 0.0030, 0.0030)], True)
    h = np.array([(0.0040, 0.1750), (0.0040, 0.1900), (0.0056, 0.2060), (0.0058, 0.2280), (0.0072, 0.2358), (0.0120, 0.2412), (0.0190, 0.2430), (0.0258, 0.2405), (0.0300, 0.2348), (0.0305, 0.2290)]); t = S.unit(np.gradient(h, axis=0)); o = np.stack([t[:, 1], -t[:, 0]], 1) * 0.0017; w = np.array([0.0076, 0.0078, 0.0076, 0.0074, 0.0074, 0.0074, 0.0074, 0.0073, 0.0070, 0.0062])          # hook handle: strap on the door, over the rim, curled to the street
    D.loft(np.array([[(-b, -p[0], p[1]), (b, -p[0], p[1]), (b, -p[0] - q[0], p[1] + q[1]), (-b, -p[0] - q[0], p[1] + q[1])] for p, q, b in zip(h, o, w)]), IN, closed=True, caps=True, sharp=50); [rivet(D, (0, -0.0055, z), 0.0026, 0.0013, rx=90) for z in (0.1808, 0.1935)]; [rivet(D, (0, -0.0031, z), 0.0024, 0.0006, rx=-90) for z in (0.1808, 0.1935)]
    D.box((0.0150, 0.0200, 0.0014), (0, 0.0048, 0.2326), IN, 0.0005, seed=22)                    # tab that snaps under the clip
    for sx in (-1, 1): D.lathe([(0.0042, 0), (0.0040, 0.0012), (0.0026, 0.0021), (0, 0.0023)], "site_steel", 14, M=S.move((sx * (BD - 0.0002), 0, 0.0036), ry=90 * sx), sharp=60)
    dr = S.obj(ctx, D, "mailbox_door", root, at=d); ctx.hs(dr, {"joint": "hinge", "axis": "x", "min": 0, "max": 98, "name": "mailbox door", "feel": "lid", "gravity": False, "friction": 0.8, "hold": 7}); S.col(ctx, dr, (W, 0.010, 0.225), (0, -0.004, 0.1125), mat="metal_thin")
    # ---- flag on the right side when you stand in the street: one piece of plastic, arm and sign share one straight edge
    F = S.Mesh(); fc = "site_flag_worn"; O = fillet([(-0.012, -0.0075), (0.158, -0.0075), (0.158, 0.0375), (0.106, 0.0375), (0.091, 0.0075), (-0.012, 0.0075)], 0.0035); F.prism(O, 0.0, 0.0021, fc, bev=0.0005, M=_yz(), bottom=True)
    for z in (-0.0038, 0.0038): F.box((0.0012, 0.078, 0.0020), (0.0026, 0.051, z), fc, 0.0005)
    F.lathe([(0.0068, 0.0021), (0.0068, 0.0028), (0.0034, 0.0030), (0.0034, 0.0044), (0.0022, 0.0053), (0, 0.0055)], "site_steel", 16, M=S.move(ry=90), sharp=50)
    f = S.obj(ctx, F, "mailbox_flag", root, at=(R + 0.0116, *PIVOT)); ctx.hs(f, {"joint": "hinge", "axis": "x", "min": 0, "max": 90, "name": "mail flag", **({"start": flag} if flag else {}), "feel": "generic", "mass": 0.05, "friction": 2.2, "hand": 14}); S.col(ctx, f, (0.008, 0.17, 0.03), (0.002, 0.080, 0.006), mat="metal_thin")
    M2 = "metal_thin"; S.col(ctx, root, (W, L, 0.012), (0, Y0 + L / 2, BZ + 0.006), mat=M2)
    for sx in (-1, 1): S.col(ctx, root, (0.006, L, H0 + 0.03), (sx * (R - 0.002), Y0 + L / 2, BZ + (H0 + 0.03) / 2), mat=M2); S.col(ctx, root, (0.069, L, 0.006), (sx * 0.0585, Y0 + L / 2, BZ + H0 + 0.0585), (0, sx * 45, 0), mat=M2)
    S.col(ctx, root, (0.078, L, 0.006), (0, Y0 + L / 2, BZ + H0 + R - 0.003), mat=M2); S.col(ctx, root, (W, 0.006, 0.215), (0, y1 - 0.002, BZ + 0.110), mat=M2); S.col(ctx, root, (0.095, 0.095, 1.36), (0, POST, 0.68), mat="wood"); S.col(ctx, root, (0.09, 0.50, 0.080), (0, -0.090, BZ - 0.042), mat="wood"); return root

def _area(P): x, y = P[:, 0], P[:, 1]; return float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum() / 2)
def _yz():
    """(a, b, h) -> (h, a, b): a profile drawn in y, z and pushed along x."""
    M = np.eye(4); M[:3, :3] = np.array([(0, 0, 1), (1, 0, 0), (0, 1, 0)], float); return M
