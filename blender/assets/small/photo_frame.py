"""Family pictures without people: lake, mountains, coast, dunes (own prints from CC0 panoramas). kind: stand (on a table, size 0..1), wall (origin = wall plane, middle of the frame, size 0..2, hangs a little crooked; tilt = degrees off the horizontal, 0 for one that leans on the floor).
art 0, 2 upright, 1, 3 wide. frame 0 oak, 1 black, 2 white. The glass is its own mesh, so a hit cracks only the glass."""
from small_home_common import *
META = {"id": "photo_frame", "size": [0.18, 0.11, 0.23], "room": "f1_living"}

def frame(k, W, H, w, d, style, art, mat_w, y0=0.0):
    """Frame standing in the XZ plane, middle at 0, back at y = y0, front towards -Y. mat_w = width of the white board around the picture (0 = none). Returns (parts, glass)."""
    P = []; ring = lambda o, y: np.array([(-(W / 2 - o), y0 - y, -(H / 2 - o)), (W / 2 - o, y0 - y, -(H / 2 - o)), (W / 2 - o, y0 - y, H / 2 - o), (-(W / 2 - o), y0 - y, H / 2 - o)])
    prof = [(0, 0), (0, d - 0.0012), (0.0012, d), (w * 0.62, d), (w - 0.0016, d - 0.0030), (w, d - 0.0042), (w, d - 0.0110), (w - 0.004, d - 0.0110), (w - 0.004, 0), (0, 0)]; prof = prof if style != 2 else [(0, 0), (0, d - 0.004), (0.002, d - 0.001), (0.004, d), (w - 0.004, d - 0.001), (w - 0.001, d - 0.003), (w, d - 0.006), (w, d - 0.011), (w - 0.004, d - 0.011), (w - 0.004, 0), (0, 0)]
    dv = np.concatenate([[0], np.cumsum([math.dist(prof[i], prof[i + 1]) for i in range(len(prof) - 1)])]); c = [0, W, W + H, 2 * W + H, 2 * W + 2 * H]; o = loft("frame", [ring(*q) for q in prof], k.m("oak_furniture") if style == 0 else None, caps=False, uv=lambda i, j: (dv[j] + 0.07 * k.seed, c[i]), angle=30)
    if style: k.c(o, ["", "blackmatte", "offwhite"][style])
    P.append(o); ys = y0 - d + 0.0085; iw, ih = W / 2 - w + 0.003, H / 2 - w + 0.003; q = lambda a, b, y: [[(-a, y, -b), (a, y, -b)], [(-a, y, b), (a, y, b)]]; pw, ph = iw, ih
    if mat_w:
        ar = 0.75 if art % 2 == 0 else 4 / 3; pw, ph = W / 2 - w - mat_w, H / 2 - w - mat_w
        if pw / ph > ar: pw = ph * ar
        else: ph = pw / ar
        rr = lambda a, b, y: np.array([(-a, y, -b), (a, y, -b), (a, y, b), (-a, y, b)]); up = ih * 0.03; r2 = [rr(iw, ih, ys), rr(pw, ph, ys) + [0, 0, up], rr(pw - 0.0012, ph - 0.0012, ys + 0.0012) + [0, 0, up]]; P.append(k.c(loft("board", r2, None, caps=False, angle=20), "paper")); pz = up
    else: pz = 0
    ph_ = sheet("photo", np.array(q(pw + 0.0004, ph + 0.0004, ys + 0.0014)) + [0, 0, pz]); k.pic(ph_, f"photo{art % 4}", "-y"); P.append(ph_); back = hl.box("back", (W - 2 * w + 0.006, 0.0030, H - 2 * w + 0.006), (0, y0 - d + 0.0135, 0), None, None, 0.0004, 1); P.append(k.c(back, "board"))
    g = sheet("glass", q(iw, ih, ys - 0.0012), k.m("glass_thin")); return P, g

def stand(ctx, k, root, art=0, size=0, frame_=1, **_):
    W, H = [(0.130, 0.168), (0.180, 0.230)][size % 2]; W, H = (W, H) if art % 2 == 0 else (H, W); w, d = [0.016, 0.020][size % 2], 0.017; P, g = frame(k, W, H, w, d, frame_, art, 0 if size % 2 == 0 else 0.014); a = 13 + k.r.uniform(-1.5, 1.5); L = H * 0.74
    st = hl.box("strut", (0.040, 0.0024, L), (0, 0, -L / 2), None, None, 0.0004, 1); k.c(st, "blackmatte"); bake(st); top = H * 0.26; pose(st, (25, 0, 0), (0, 0, 0)); st.data.transform(Matrix.Translation((0, 0.0005, top))); P.append(st); rib = k.c(web("ribbon", [(0, 0.002, -H * 0.36), (0.004, 0.022, -H * 0.40), (0, 0.284 * H, -H * 0.36)], [(0, 0, 1)] * 3, 0.005, 0.0006, None, 3), "black"); P.append(rib)
    o = bake(hl.join(P, "frame")); g = bake(g); lean = Matrix.Rotation(RAD(-a), 4, "X"); [q.data.transform(lean) for q in (o, g)]; c = coords(o); back = c[:, 1] > 0.02; low = c[~back][:, 2].min(); strut = c[back & (c[:, 2] < 0)]; dz = GAP - min(low, strut[:, 2].min() if len(strut) else low); c[:, 2] += dz; bl = c[back]; k_ = (bl[:, 2].min() - GAP) if len(bl) else 0
    if k_ > 0: t = np.clip((c[:, 1] - 0.012) / max(bl[:, 1].max() - 0.012, 1e-6), 0, 1) * (c[:, 1] > 0.012); c[:, 2] -= t * k_
    m = np.array([0, (c[:, 1].max() + c[:, 1].min()) / 2, 0]); set_coords(o, c - m); set_coords(g, coords(g) + [0, 0, dz] - m); [x.data.update() for x in (o, g)]; join_at([o], "frame", root); join_at([g], "glass", root); cc = coords(o); yb = cc[:, 1].max(); yf = cc[:, 1].min()
    k.cols(root, ((W, 0.020, H), (0, yf + 0.014 + math.sin(RAD(a)) * H / 2, H / 2 * math.cos(RAD(a)) + 0.003), (-a, 0, 0)), ((0.040, 0.012, 0.012), (0, yb - 0.006, 0.0066))); return k.prop(root, [0.24, 0.41][size % 2], "wood", "photo", "compound", breakable=True)

def wall(ctx, k, root, art=0, size=1, frame_=0, tilt=None, **_):
    W, H, mw = [(0.23, 0.28, 0.026), (0.32, 0.42, 0.045), (0.43, 0.53, 0.062)][size % 3]; W, H = (W, H) if art % 2 == 0 else (H, W); P, g = frame(k, W, H, 0.018, 0.020, frame_, art, mw, -0.0012); e = hl.empty("tilt", (0, 0, 0), root, (0, k.r.choice((-1, 1)) * k.r.uniform(0.4, 1.3) if tilt is None else tilt, 0)); a = bake(hl.join(P, "frame")); g = bake(g); join_at([a], "frame", e); join_at([g], "glass", e); k.cols(root, ((W, 0.020, H), (0, -0.0115, 0))); return k.prop(root, [0.6, 1.1, 1.8][size % 3], "wood", "photo", "compound", breakable=True, hang=True)

def build(ctx, seed=0, kind="stand", art=None, size=None, frame=None, tilt=None):
    k = Kit(ctx, seed); art = seed % 4 if art is None else art % 4; fr = (seed + 1) % 3 if frame is None else frame % 3; root = ctx.root("photo_" + kind); return (wall if kind == "wall" else stand)(ctx, k, root, art=art, size=(1 if kind == "wall" else seed % 2) if size is None else size, frame_=fr, tilt=tilt)
