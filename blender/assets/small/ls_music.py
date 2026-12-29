"""What a music teacher brings home from Room 12 in June. Every kind is a prop. kind:
ukulele   soprano, 0.53 m long, body 0.24 x 0.165 x 0.058 m, scale 345 mm, 12 frets to the body, laminated mahogany, hollow, a gold star of a pupil below the bridge.
          Origin: lowest point of its back edge, back to +Y, front to -Y, neck up. It stands on that edge and leans on its pegs: LEAN = degrees it is tipped back, REACH = how far
          behind the origin the wall is then (both computed here, take them from the module)
recorder  soprano, ivory with brown joints, 330 mm; lies along X, mouthpiece at -X, holes up, rests at z = 0
egg       egg shaker, 62 x 43 mm; lies along X, rests at z = 0. n = 0 red, 1 teal. Rattles when it is moved (use_rattle)"""
from ls_common import Kit, RAD, hl, lay, math, np, paint, prop, slab, wrap  # noqa: F401
META = {"id": "ls_music", "size": [0.165, 0.080, 0.530], "room": "f1_study"}
D, NUT, SCALE = 0.058, 0.415, 0.345                                                  # depth of the body, height of the nut, nut to saddle: the 12th fret lies at 0.2425, where the body begins
HALF = [(0.040, 0.0020), (0.068, 0.020), (0.0815, 0.052), (0.0825, 0.066), (0.076, 0.098), (0.060, 0.128), (0.0555, 0.145), (0.058, 0.165), (0.0625, 0.188), (0.058, 0.212), (0.040, 0.232), (0.018, 0.2385)]   # half width, height
HOLE, HR, TILT = 0.150, 0.0235, 8.0                                                 # sound hole; the head leans back
HY, HZ = -0.046, 0.4175                                                             # where the head begins (its back)
LEAN = 14.0
_c, _s = math.cos(RAD(TILT)), math.sin(RAD(TILT)); H = lambda x, y, z: (x, HY + y * _c + z * _s, HZ - y * _s + z * _c)          # point of the head: y from its back (minus = front), z along it
PEG = 0.0163                                                                        # middle of the peg buttons behind the head, they are 5.8 mm thick
_b = H(0, PEG + 0.0030, 0.078); REACH = round(_b[1] * math.cos(RAD(LEAN)) + _b[2] * math.sin(RAD(LEAN)) + 0.0008, 4)

def outline(inset=0.0):
    """Counter-clockwise in (x, z): smooth line through HALF and its mirror image."""
    loop = [(0, 0, 0)] + [(x, z, 0) for x, z in HALF] + [(0, 0.239, 0)] + [(-x, z, 0) for x, z in HALF[::-1]]; P = np.array([(p[0], max(p[1], 0.0)) for p in hl.catmull(loop, 2, True)])
    if inset: T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); P = P + np.stack([-T[:, 1], T[:, 0]], 1) * inset
    return [tuple(map(float, p)) for p in P]

def ukulele(ctx, root, seed, **_):
    k = Kit(ctx, seed); O = outline(); hole = [(HR * math.cos(2 * math.pi * i / 24), HOLE + HR * math.sin(2 * math.pi * i / 24)) for i in range(24)]
    # back, sides, top: a real box, one looks through the hole at the inside of the back
    for y, t, holes in ((0.0, 0.0020, ()), (-D + 0.0020, 0.0020, [hole])): k.add(lay(ctx, lay(ctx, hl.extrude("plate", O, t, (0, y, 0), None, None, 0, 1, (0, 0, 0), "xz", holes), "uke", "-y", turn=1, rest="uke"), "uke", "y", turn=1))
    k.add(wrap(ctx, hl.extrude("side", O, D - 0.0040, (0, -0.0020, 0), None, None, 0, 1, (0, 0, 0), "xz", [outline(0.0022)]), "uke", "y", rest="uke", turns=2.0))
    k.tube([(x * 1.23, -D - 0.0001, HOLE + (z - HOLE) * 1.23) for x, z in hole], 0.0008, "nylon", 4, closed=True)                                                                 # rosette: one ivory line
    # neck: flat in front, round behind, thicker at the heel
    prof = [(0.0172 * math.cos(math.pi * i / 8), 0.0150 * math.sin(math.pi * i / 8)) for i in range(9)]; k.sweep([(0, -0.0575, 0.2365), (0, -0.0575, 0.2550), (0, -0.0575, 0.2800), (0, -0.0575, NUT + 0.0045)], prof, "uke", up=(0, 1, 0), scale=[1.24, 1.08, 1.0, 0.98])
    k.box((-0.0178, -0.0615, 0.2060), (0.0178, -0.0573, NUT), "uke_dark", 0.0006, 1); fret = lambda n: NUT - SCALE * (1 - 2 ** (-n / 12))
    for n in range(1, 15): k.box((-0.0174, -0.0624, fret(n) - 0.0006), (0.0174, -0.0612, fret(n) + 0.0006), "liv_brass", 0, 1)
    for n in (5, 7, 10): z = (fret(n) + fret(n - 1)) / 2; k.cyl(0.0022, 0.0003, (0, -0.0615, z), "nylon", "y", 0, 8)
    k.box((-0.0178, -0.0640, NUT), (0.0178, -0.0575, NUT + 0.0035), "nylon", 0.0005, 1)
    pts = [(-0.0176, 0), (0.0176, 0), (0.0235, 0.018), (0.0290, 0.030), (0.0275, 0.068), (0.0310, 0.097), (0.0120, 0.106), (0, 0.1015), (-0.0120, 0.106), (-0.0310, 0.097), (-0.0275, 0.068), (-0.0290, 0.030), (-0.0235, 0.018)]
    k.ext(pts, 0.0120, (0, HY, HZ), "uke", "xz", 0.0008, 1, rot=(-TILT, 0, 0))
    k.box((-0.0400, -D - 0.0045, 0.0600), (0.0400, -D + 0.0002, 0.0775), "uke_dark", 0.0014, 1); k.box((-0.0290, -D - 0.0075, 0.0693), (0.0290, -D - 0.0040, 0.0713), "nylon", 0.0005, 1)
    # four friction pegs; the strings run from their posts over nut and saddle into the bridge
    for i, (s, z) in enumerate(((-1, 0.040), (-1, 0.076), (1, 0.076), (1, 0.040))):
        x = s * 0.0165; k.rod(H(x, -0.0115, z), H(x, -0.0210, z), 0.0028, "liv_brass", 8, 0); k.rod(H(x, 0.0002, z), H(x, 0.0110, z), 0.0040, "nylon", 8, 0); k.box((x - 0.0085, HY + PEG - 0.0029 + z * _s, HZ + z * _c - 0.0060), (x + 0.0085, HY + PEG + 0.0029 + z * _s, HZ + z * _c + 0.0060), "nylon", 0.0024, 2, rot=(-TILT, 0, (18, -34, 7, 52)[i]))
        a, b = (i - 1.5) * 0.0094, (i - 1.5) * 0.0130; k.tube([H(x * 0.86, -0.0170, z), (a, -0.0644, NUT + 0.0018), (b, -D - 0.0079, 0.0703), (b, -D - 0.0042, 0.0622)], 0.00042, "nylon", 3)
    k.add(slab(ctx, "star", 0.0188, 0.0188, "stickers", "sheet_white", "sheet_white", t=0.0001, r=0.0088, nx=1, ny=1, crop=(0.766, 0.757, 0.954, 0.883), fn=lambda x, y: (x + 0.0470, 0 * x - D - 0.0001, y + 0.0330)))
    k.done("ukulele_body", root)
    ctx.col(root, (0.090, D, 0.020), (0, -D / 2, 0.0100)); ctx.col(root, (0.156, D, 0.092), (0, -D / 2, 0.0640)); ctx.col(root, (0.116, D, 0.128), (0, -D / 2, 0.1700)); ctx.col(root, (0.036, 0.0200, 0.1830), (0, -0.0530, 0.3260))
    c = H(0, -0.0060, 0.0530); ctx.col(root, (0.058, 0.0130, 0.106), c, (-TILT, 0, 0)); y0, y1 = 0.0010, PEG + 0.0030; ctx.col(root, (0.0480, y1 - y0, 0.0480), H(0, (y0 + y1) / 2, 0.0580), (-TILT, 0, 0))
    return prop(ctx, root, 0.42, "wood", "ukulele", behavior="use_target")

REC = [(0.0140, 0.0098), (0.0340, 0.0112), (0.0480, 0.0122), (0.0960, 0.0122), (0.0985, 0.0141), (0.1190, 0.0143), (0.1215, 0.0118), (0.2680, 0.0100), (0.2700, 0.0128), (0.2880, 0.0130), (0.2905, 0.0108), (0.3130, 0.0108), (0.3240, 0.0134), (0.3300, 0.0130), (0.3298, 0.0070), (0.3180, 0.0052), (0.3180, 0.0)]     # way from the lips, radius
def recorder(ctx, root, seed, **_):
    k = Kit(ctx, seed); r0 = 0.0143; L = 0.330; z = r0; o = hl.lathe("tube", [(0, 0.0)] + [(r, s) for s, r in [(0.0, 0.0078)] + REC], n=18, axis="x"); hl.update()
    for v in o.data.vertices:                                                       # the mouthpiece is cut away below, in a hollow line
        s = v.co.x
        if s < 0.034: v.co.z = max(v.co.z, -0.0010 - 0.0102 * (max(0.0, s) / 0.034) ** 1.7); v.co.z *= 0.80 + 0.20 * min(1, s / 0.020)
        v.co.x -= L / 2; v.co.z += z
    o.data.update(); k.add(o, "rec_ivory")
    for a, b, r in ((0.0980, 0.1195, 0.0145), (0.2695, 0.2885, 0.0132)): k.add(hl.lathe("ring", [(r - 0.002, a), (r, a + 0.001), (r, b - 0.001), (r - 0.002, b), (r - 0.002, a)], (-L / 2, 0, z), n=18, axis="x"), "rec_brown")
    k.box((0.0520 - L / 2, -0.0052, z + 0.0085), (0.0570 - L / 2, 0.0052, z + 0.01235), "velvet", 0, 1)                                                                        # window, and behind it the ramp
    ramp = hl.box("ramp", (0.0170, 0.0104, 0.0010), (0.0655 - L / 2, 0, z + 0.0113), None, None, 0, 1, (0, -7, 0)); k.add(ramp, "paper_edge")
    for s, r in ((0.1370, 0.0028), (0.1600, 0.0030), (0.1830, 0.0030), (0.2060, 0.0031), (0.2290, 0.0024), (0.2520, 0.0022)): h = 0.0118 - 0.0018 * (s - 0.1215) / 0.1465; k.cyl(r, 0.0020, (s - L / 2, 0, z + h - 0.0017), "velvet", bev=0, n=10)
    k.cyl(0.0024, 0.0020, (0.3020 - L / 2, 0.0014, z + 0.0092), "velvet", bev=0, n=10); k.done("recorder_body", root)
    ctx.col(root, (0.030, 0.0180, 0.0150), (0.0190 - L / 2, 0, z + 0.0010)); ctx.col(root, (0.294, 0.0220, 0.0240), (0.0350 - L / 2 + 0.147, 0, z - 0.0023)); ctx.col(root, (0.022, 0.0260, 0.0286), (0.1085 - L / 2, 0, z)); ctx.col(root, (0.016, 0.0230, 0.0286), (0.3220 - L / 2, 0, z))
    return prop(ctx, root, 0.115, "plastic", "recorder", behavior="use_target")

def egg(ctx, root, seed, n=0, **_):
    """Two shells, their seam shows. The thick end is at -X; it lies with its long side level because the grains inside keep it down."""
    k = Kit(ctx, seed); R, A, B = 0.0215, 0.0275, 0.0345; P = []
    for i in range(13): a = math.pi * i / 12; c = -math.cos(a); P.append((R * math.sin(a) ** 0.96 if 0 < i < 12 else 0.0, c * (B if c > 0 else A)))
    m = ("egg_red", "egg_teal")[n % 2]; o = hl.lathe("egg", P, (0, 0, R), n=18, axis="x"); k.add(o, m); k.add(hl.lathe("seam", [(R - 0.0006, -0.0006), (R + 0.00012, -0.0004), (R + 0.00012, 0.0004), (R - 0.0006, 0.0006), (R - 0.0006, -0.0006)], (0, 0, R), n=18, axis="x"), "velvet")
    k.done("egg_body", root); h = hl.lathe("h", P, (0, 0, R), n=12, axis="x", parent=root); hl.update(); ctx.col_hull(h, root); hl.delete(h)
    return prop(ctx, root, 0.034, "plastic", "egg shaker", behavior=["use_rattle", "use_target"], rattle="seeds", com=[0, 0, 0.0150])

KIND = {"ukulele": ukulele, "recorder": recorder, "egg": egg}
def build(ctx, seed=0, kind="ukulele", **p): return KIND[kind](ctx, ctx.root("ls_" + kind), seed, **p)
