"""Framed pictures, own art (cook/lanes/C_tools/decor_art.mjs). Origin: wall plane, middle of the picture, front -Y. A prop that hangs on one nail: swings, comes off, the glass breaks alone.
art: name in atlas_decor_common.py, 30 pictures of the sheet art, photos ph0..ph7. w: width of the visible picture in metres (height follows). mat: width of the board round it (0 = none).
kind: box (oak, deep and plain), thin (black aluminium), white (flat painted wood), walnut (round edge), gilt (old hollow profile, rubbed), wide (broad pale oak), canvas (on a stretcher, no glass),
poster (bare paper, one corner of tape has let go), rail (paper between two oak bars on a cord). tilt: degrees off the horizontal, None = a little by the seed."""
from decor_common import *
META = {"id": "frame_art", "size": [0.42, 0.034, 0.54], "room": "f2_hall"}

# profile of the moulding: (distance from the outer edge, height over the wall). It runs from the back outside over the front to the rabbet; lip = height of the lower side of the lip, w = width
def _prof(kind):
    if kind == "thin": return [(0, 0), (0, 0.0213), (0.0007, 0.0220), (0.0058, 0.0220), (0.0065, 0.0213), (0.0065, 0.0166), (0.0016, 0.0166), (0.0016, 0), (0, 0)], 0.0065, 0.0166
    if kind == "white": return [(0, 0), (0, 0.0176), (0.0014, 0.0190), (0.0246, 0.0190), (0.0260, 0.0178), (0.0260, 0.0110), (0.0210, 0.0110), (0.0210, 0), (0, 0)], 0.026, 0.0110
    if kind == "walnut": return [(0, 0), (0, 0.0190), (0.0012, 0.0222), (0.0042, 0.0246), (0.0080, 0.0252), (0.0114, 0.0238), (0.0136, 0.0205), (0.0140, 0.0180), (0.0140, 0.0128), (0.0096, 0.0128), (0.0096, 0), (0, 0)], 0.014, 0.0128
    if kind == "gilt": return [(0, 0), (0, 0.0170), (0.0022, 0.0210), (0.0060, 0.0262), (0.0105, 0.0280), (0.0150, 0.0268), (0.0185, 0.0225), (0.0240, 0.0172), (0.0310, 0.0142), (0.0372, 0.0136), (0.0384, 0.0162), (0.0410, 0.0174), (0.0436, 0.0162), (0.0450, 0.0136), (0.0450, 0.0098), (0.0400, 0.0098), (0.0400, 0), (0, 0)], 0.045, 0.0098
    if kind == "wide": return [(0, 0), (0, 0.0205), (0.0018, 0.0220), (0.0370, 0.0190), (0.0385, 0.0176), (0.0385, 0.0112), (0.0335, 0.0112), (0.0335, 0), (0, 0)], 0.0385, 0.0112
    return [(0, 0), (0, 0.0305), (0.0012, 0.0318), (0.0148, 0.0318), (0.0160, 0.0305), (0.0160, 0.0140), (0.0115, 0.0140), (0.0115, 0), (0, 0)], 0.016, 0.0140          # box
WOOD = {"box": "oak_furniture", "wide": "liv_oakq", "walnut": "walnut", "white": "liv_painted_white", "gilt": "decor_gilt", "thin": "metal_black"}
Y0 = 0.0012                                    # two felt dots keep the lower edge off the wall

def _rect(a, b, y, up=0.0): return np.array([(-a, y, up - b), (a, y, up - b), (a, y, up + b), (-a, y, up + b)])

def framed(k, name, w, mat, kind):
    """(opaque parts, glass, W, H, depth). Back at y = -Y0."""
    h = w / aspect(name); prof, fw, lip = _prof(kind); aw, ah = w / 2 + mat, h / 2 + mat * 1.06; W, H = 2 * (aw + fw), 2 * (ah + fw); P = []; low_ = mat * 0.06          # the lower margin is a touch wider, as framers cut it
    dv = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(prof, prof[1:])])]); c = [0, W, W + H, 2 * W + H, 2 * W + 2 * H]; g = 0.13 * k.seed + w; m = k.m(WOOD[kind])
    P.append(loft("frame", [_rect(W / 2 - o, H / 2 - o, -Y0 - y) for o, y in prof], m, caps=False, uv=lambda i, j: (dv[j] + g, c[i] + g), angle=32))
    iw, ih = aw + 0.0042, ah + 0.0042; y = -Y0 - lip; G = sheet("glass", np.array([_rect(iw, ih, y + 0.0007)[[0, 1]], _rect(iw, ih, y + 0.0007)[[3, 2]]]), k.m("glass_thin"))
    if mat:
        r = [_rect(iw, ih, y + 0.0016), _rect(w / 2, h / 2, y + 0.0016, low_), _rect(w / 2 - 0.0013, h / 2 - 0.0013, y + 0.0029, low_)]; P.append(loft("board", r, k.m("liv_mat_board"), caps=False, angle=20)); a, b, yy, up = w / 2, h / 2, y + 0.0031, low_
    else: a, b, yy, up = iw, ih, y + 0.0016, 0.0
    q = _rect(a, b, yy, up); s = sheet("picture", np.array([q[[0, 1]], q[[3, 2]]])); k.art(s, name); P.append(s)
    P.append(k.c(hl.box("back", (2 * iw - 0.002, 0.0022, 2 * ih - 0.002), (0, y + 0.0052, 0), None, None, 0.0003, 1), "kraft"))
    if W > 0.30:                                                          # wire and two rings, one sees them when it is taken off the wall
        zz = H * 0.22; P += [hl.tube("wire", hl.catmull([(-W * 0.36, -Y0 - 0.0030, zz - 0.012), (-W * 0.12, -Y0 - 0.0020, zz + 0.010), (0, -Y0 - 0.0018, zz + 0.016), (W * 0.12, -Y0 - 0.0020, zz + 0.010), (W * 0.36, -Y0 - 0.0030, zz - 0.012)], 4), 0.0007, mat=k.m("nickel_brushed"), n=5)]
    P += [k.c(hl.cyl("dot", 0.0050, Y0 + 0.0004, (sx * (W / 2 - fw * 0.5), 0.0, -(H / 2 - fw * 0.5)), None, None, 0.0003, 10, axis="y"), "charcoal") for sx in (-1, 1)]
    return P, G, W, H, max(y for _, y in prof) + Y0

def canvas(k, name, w):
    h = w / aspect(name); d = 0.0330; y = -Y0 - d / 2; b = hl.box("canvas", (w, d, h), (0, y, 0), None, None, 0.0022, 2); k.chip(b, "ivory"); bake(b); front = hl.extrude("face", hl.rounded_rect(w - 0.0008, h - 0.0008, 0.0014, 2), 0.0005, (0, -Y0 - d + 0.0003, 0), None, None, 0, 1, plane="xz"); bake(front); k.art(front, name, limit=-2, faces=lambda n, c: np.ones(len(n), bool))
    return [b, front], None, w, h, d + Y0

def _paper(k, name, w, h, belly=0.002, curl=0.0, side=1):
    """Paper on the wall: waves of a few millimetres, one lower corner can come forward."""
    nx, ny = max(6, round(w / 0.045)), max(8, round(h / 0.045)); u, v = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1), np.linspace(0, 1, ny + 1)); s = k.seed * 1.7; keep = np.sin(np.pi * np.clip(v, 0.0, 1)) ** 0.5 * np.clip(np.hypot((0.5 - np.abs(u)) * w, (0.5 - np.abs(v - 0.5)) * h) / 0.09 - 0.6, 0, 1)          # flat below the tape
    y = 0.0014 + belly * (0.9 + 0.8 * np.sin(u * 4.4 + s) * np.cos(v * 5.1 + s * 0.6)) * keep; d = np.clip(1 - np.hypot((u - 0.5 * side) * w, v * h) / (0.42 * w), 0, 1); y = y + curl * d ** 1.8; x = u * w - side * curl * 0.18 * d ** 2; z = (v - 0.5) * h + curl * 0.30 * d ** 2
    P = np.stack([x, -y, z], -1); f = sheet("front", P); k.art(f, name, rect=(-w / 2, w / 2, -h / 2, h / 2), faces=lambda n, c: np.ones(len(n), bool)); bk = sheet("backside", P[:, ::-1] + [0, 0.00025, 0]); k.c(bk, "paper"); return [f, bk]

def poster(k, name, w, loose=1):
    """loose: which lower corner has come off (1 right, -1 left, 0 none)."""
    h = w / aspect(name); P = _paper(k, name, w, h, 0.0022, 0.045 if loose else 0.0, loose or 1); n = 0
    for sx, sz in ((-1, 1), (1, 1), (-1, -1), (1, -1)):
        if sz < 0 and sx == loose: continue
        L = k.r.uniform(0.052, 0.074); t = hl.box("tape", (L, 0.0003, 0.0150), (0, 0, 0), None, None, 0); k.art(t, ("wa_teal", "wa_stripe", "wa_grid")[(n + k.seed) % 3], sub=(0.1 * n, 0, 0.1 * n + 0.42, 1), faces=lambda q, c: np.ones(len(q), bool)); n += 1
        spin(t, (0, sx * sz * k.r.uniform(32, 54), 0), (sx * (w / 2 - 0.006), -0.0018, sz * (h / 2 - 0.006))); P.append(t)
    return P, None, w, h, 0.006

def rail(k, name, w):
    """Two pairs of oak slats hold the paper with magnets, a cord goes to the nail."""
    h = w / aspect(name); P = _paper(k, name, w - 0.012, h - 0.006, 0.0016); oak = k.m("oak_furniture")
    for z in (h / 2 - 0.004, -h / 2 + 0.004):
        for y, t in ((-0.0068, 0.0080), (-0.00065, 0.0011)): P.append(hl.box("slat", (w + 0.012, t, 0.0210), (0, y, z), oak, None, 0.0012 if t > 0.002 else 0.0002, 2, grain="x", seed=int(z * 100) + 7))
    a = w / 2 - 0.030; P.append(hl.tube("cord", [(-a, -0.0068, h / 2 + 0.004), (-a, -0.0062, h / 2 + 0.0090), (-0.004, -0.0040, h / 2 + 0.0855), (0, -0.0040, h / 2 + 0.0870), (0.004, -0.0040, h / 2 + 0.0855), (a, -0.0062, h / 2 + 0.0090), (a, -0.0068, h / 2 + 0.004)], 0.0010, mat=k.m("liv_cord"), n=6))
    return P, None, w + 0.012, h + 0.013, 0.0108

def build(ctx, seed=0, art="pears", w=0.30, mat=0.0, kind="box", tilt=None, loose=1):
    k = K(ctx, seed); root = ctx.root("frame_" + kind); tilt = k.r.choice((-1, 1)) * k.r.uniform(0.2, 1.1) if tilt is None else tilt
    P, G, W, H, D = canvas(k, art, w) if kind == "canvas" else poster(k, art, w, loose) if kind == "poster" else rail(k, art, w) if kind == "rail" else framed(k, art, w, mat, kind)
    e = hl.empty("tilt", (0, 0, 0), root, (0, tilt, 0)); join_at([bake(hl.join([bake(p) for p in P], "frame"))], "frame", e)
    if G: join_at([bake(G)], "glass", e)
    if kind == "poster": k.cols(root, ((W - 0.01, 0.0030, H - 0.01), (0, -0.0022, 0))); return k.prop(root, max(0.004, W * H * 0.15), "paper", "poster", "compound", behavior=["gadget_stuck", "use_target"], hang=[0, 0, H * 0.46])
    if kind == "rail": k.cols(root, ((W, 0.0100, 0.021), (0, -0.0056, H / 2 - 0.0105)), ((W, 0.0100, 0.021), (0, -0.0056, -H / 2 + 0.0105)), ((W - 0.02, 0.0030, H - 0.05), (0, -0.0030, 0))); return k.prop(root, 0.10 + 0.32 * W + 0.2 * W * H, "wood", "picture", "compound", hang=[0, -0.004, H / 2 + 0.080])
    k.cols(root, ((W, D - Y0 - 0.0004, H), (0, -(D + Y0) / 2, 0))); area = W * H; mass = 0.15 + 0.55 * (W + H) * (0.5 if kind == "thin" else 0.9 if kind != "gilt" else 1.3) + (0.9 if G else 0.7) * area * (6.2 if G else 1.0)
    return k.prop(root, mass, "wood" if kind != "thin" else "metal_thin", "photo" if art.startswith("ph") else "picture", "compound", hang=[0, 0, round(H * 0.36, 4)], **({"breakable": True} if G else {}))
