"""Frying pans. Origin: middle of the base, handle to +X.
kind: iron (10.25 inch skillet, seasoned), nonstick (12 inch), nonstick_s (8 inch egg pan, another make), steel (10 inch), griddle (10.5 inch flat iron plate with a low rim).
steel and nonstick rise above their rim at the handle, so stacked pans (cookware_sizes_common.nest) need their handles side by side."""
import hl
import cookware_common as cw, cookware_sizes_common as S
META = {"id": "pan", "size": [0.51, 0.30, 0.09], "room": "f1_kitchen"}
GRIDDLE = dict(rb=0.1300, rt=0.1340, h=0.0125, t=0.0060, floor=0.0055, mass=1.95, handle=0.125)

def eye(x0, x1, z, w0, w1, h, slope=0.0, mat=None, n=28):
    """Last piece of a handle with a real hole in the shape of a drop: from x0 (w0 wide, the bar ends there) to the round end x1 (w1 wide), h thick, middle at height z. slope = rise per metre."""
    np = cw.np; L = x1 - x0; R = w1 / 2; c = L - R; H = h / 2; q = H * 0.72; hole = R - 0.0062; tip = min(0.0185, c - 0.0035); a = np.arange(n) / n * 2 * np.pi + np.pi / n; D = np.stack([np.cos(a), np.sin(a)], 1)
    edge = [(0, -w0 / 2)] + [(c + R * np.cos(t), R * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 17)] + [(0, w0 / 2)]; E = np.array(edge); N = np.roll(E, -1, 0) - E; N = np.stack([N[:, 1], -N[:, 0]], 1); e = ((E - (c, 0)) * N).sum(1); k = D @ N.T; far = np.where(k > 1e-9, e / np.where(k > 1e-9, k, 1), 9).min(1)          # way from the middle of the hole to the outline
    t = np.clip(-D[:, 0], 0, 1) ** 6; near = hole + (tip - hole) * t; ring = lambda r, zz: [(c + d[0] * u, d[1] * u, zz) for d, u in zip(D, r)]
    o = cw.loft("eye", [ring(far - d if out else near + d, zz) for out, d, zz in ((1, q, -H), (1, 0.3 * q, 0.3 * q - H), (1, 0, q - H), (1, 0, H - q), (1, 0.3 * q, H - 0.3 * q), (1, q, H), (0, q, H), (0, 0.3 * q, H - 0.3 * q), (0, 0, H - q), (0, 0, q - H), (0, 0.3 * q, 0.3 * q - H), (0, q, -H), (1, q, -H))], mat, caps=False, angle=50)
    return cw.rot(o, y=-cw.math.degrees(cw.math.atan(slope)), at=(x0, 0, z))

def iron(ctx, k, d, root):
    """One casting: body, short handle with a drop-shaped eye, helper lip on the other side, two pouring lips."""
    m = ctx.mat("cookware_iron"); o = k.vessel("body", d["shell"], m, None, 72); h, rt = d["h"], d["rt"]
    def lips(P):                                                   # the wall bulges out at 90 and 270 degrees
        a = cw.np.arctan2(P[:, 1], P[:, 0]); g = cw.np.exp(-((cw.np.abs(cw.np.abs(a) - cw.math.pi / 2)) / 0.115) ** 2) * cw.np.clip((P[:, 2] - h * 0.45) / (h * 0.55), 0, 1) ** 1.6 * (cw.np.hypot(P[:, 0], P[:, 1]) > 0.09); q = P.copy(); q[:, 1] += cw.np.sign(P[:, 1]) * 0.0085 * g; q[:, 2] -= 0.0018 * g; return q
    cw.bend(o, lips); P = [o]; z = h - 0.0105; L = d["handle"]
    P.append(cw.bar("handle", [(rt - 0.0055, 0, z - 0.002), (rt + 0.010, 0, z), (rt + 0.032, 0, z + 0.0040), (rt + 0.062, 0, z + 0.0068), (rt + L - 0.0410, 0, z + 0.0077)], [0.052, 0.034, 0.0205, 0.0225, 0.0262], [0.0100, 0.0095, 0.0095, 0.0100, 0.0100], m, steps=5, n=14, p=3.0, round_ends=(0, 0)))
    P.append(eye(rt + L - 0.0420, rt + L + 0.0010, z + 0.0077, 0.0262, 0.0295, 0.0100, 0.004, m))
    P.append(cw.bar("helper", [(-rt + 0.0055, 0, z + 0.001), (-rt - 0.006, 0, z + 0.002), (-rt - 0.0165, 0, z + 0.003)], [0.074, 0.064, 0.046], [0.0095, 0.0085, 0.0075], m, steps=3, n=14, p=3.2, round_ends=(0, 0.8)))
    return P, [((L - 0.004, 0.030, 0.0105), (rt + L / 2 + 0.002, 0, z + 0.0045 + cw.GAP), (0, -3, 0)), ((0.022, 0.062, 0.009), (-rt - 0.007, 0, z + 0.002 + cw.GAP))]

def griddle(ctx, k, root):
    d = GRIDDLE; m = ctx.mat("cookware_iron"); sh = S.shell(S.side(d["rb"], d["rt"], d["h"], 0.004), d["t"], d["floor"], "round"); P = [k.vessel("body", sh, m, None, 72)]; rt, L = d["rt"], d["handle"]; z = 0.0065
    P.append(cw.bar("handle", [(rt - 0.004, 0, z), (rt + 0.012, 0, z + 0.0005), (rt + 0.035, 0, z + 0.0050), (rt + 0.080, 0, z + 0.0085), (rt + L - 0.0380, 0, z + 0.0089)], [0.046, 0.030, 0.0200, 0.0225, 0.0238], [0.0090, 0.0085, 0.0085, 0.0090, 0.0088], m, steps=5, n=14, p=3.0, round_ends=(0, 0)))
    P.append(eye(rt + L - 0.0390, rt + L + 0.0020, z + 0.0089, 0.0238, 0.0270, 0.0088, 0.010, m))
    G = cw.GAP; k.hull(root, pts=[(r * a, r * b, zz + G) for a, b in hl.circle(1.0, 20) for r, zz in ((d["rb"], 0.0), (rt, d["h"]))]); ctx.col(root, (L + 0.004, 0.026, 0.009), (rt + L / 2, 0, z + 0.0055 + G), (0, -3.5, 0)); return P, d

def build(ctx, seed=0, kind="iron", level=0.0, content="water"):
    k = cw.Kit(ctx, seed); root = ctx.root("pan_" + kind); G = cw.GAP
    if kind == "griddle":
        P, d = griddle(ctx, k, root); o = k.body(root, P, "pan"); o.location = (0, 0, G); return k.done(root, d["mass"], "metal", "griddle", "compound", behavior="cookpot", container={"capacity": 0.28, "inner": [0.124, 0.127, 0.006], "base": 0.006, "level": 0.0})
    d = S.PANS[kind]; sh = d["shell"]; h, rt, L = d["h"], d["rt"], d["handle"]
    if kind == "iron": P, H = iron(ctx, k, d, root)
    else:
        st = k.steel(); inner = ctx.mat("cookware_nonstick") if kind != "steel" else k.satin(); outer = {"nonstick": ctx.mat("cookware_nonstick"), "nonstick_s": ctx.mat("cookware_enamel_teal"), "steel": st}[kind]; P = [k.vessel("body", sh, outer, inner, 64)]
        P.append(hl.lathe("base", [(0, -0.0004), (d["rb"] - 0.010, -0.0004), (d["rb"] - 0.0092, 0.0003), (d["rb"] - 0.0092, 0.0012), (0, 0.0012)], mat=k.satin(), n=48)); z = h * 0.62; x = S.r_at(sh[0], z)
        if kind == "steel":
            Q = [(x + 0.0008, 0, z), (x + 0.012, 0, z + 0.004), (x + 0.040, 0, z + 0.020), (x + 0.090, 0, z + 0.036), (x + 0.140, 0, z + 0.044), (x + L, 0, z + 0.047)]; P.append(cw.bar("handle", Q, [0.030, 0.0190, 0.0150, 0.0190, 0.0230, 0.0180], [0.0050, 0.0070, 0.0065, 0.0085, 0.0090, 0.0065], st, steps=5, n=12, p=2.8, round_ends=(0, 1))); P.append(hl.box("foot", (0.0040, 0.040, 0.024), (x + 0.0006, 0, z), st, None, 0.0012, rot=(0, 28, 0))); ry = (-0.0125, 0.0125)
        else:
            w = 1.0 if kind == "nonstick" else 0.86; P.append(hl.box("foot", (0.0042, 0.036 * w, 0.021), (x + 0.0006, 0, z), st, None, 0.0012, rot=(0, 34, 0))); P.append(cw.bar("neck", [(x + 0.0008, 0, z), (x + 0.012, 0, z + 0.0045), (x + 0.040, 0, z + 0.0190)], [0.028 * w, 0.0185 * w, 0.0165 * w], [0.0060, 0.0065, 0.0070], st, steps=5, n=12, round_ends=(0, 0)))
            g = cw.bar("grip", [(x + 0.030, 0, z + 0.0140), (x + 0.042, 0, z + 0.0200), (x + 0.080, 0, z + 0.0345), (x + 0.130, 0, z + 0.0450), (x + L - 0.040, 0, z + 0.0474)], [0.0200 * w, 0.0230 * w, 0.0205 * w, 0.0252 * w, 0.0262 * w], [0.0110, 0.0125, 0.0120, 0.0140, 0.0122], None, steps=5, n=14, p=2.5, round_ends=(0.7, 0)); P += [k.c(o, "black" if kind == "nonstick" else "dark") for o in (g, eye(x + L - 0.041, x + L, z + 0.0474, 0.0262 * w, 0.0278 * w, 0.0122, 0.05))]; ry = (-0.0105 * w, 0.0105 * w)
        P += cw.rivets(k, [(S.r_at(sh[1], z) + 0.0002, y, z) for y in ry], (-0.80, 0, 0.60), 0.0038)
        H = [((0.052, 0.022, 0.011), (x + 0.026, 0, z + 0.011 + G), (0, -24, 0)), ((L - 0.046, 0.025, 0.013), (x + 0.048 + (L - 0.046) / 2, 0, z + 0.0370 + G), (0, -13, 0))]
    o = k.body(root, P, "pan"); o.location = (0, 0, G + (0.0004 if kind != "iron" else 0)); k.cols_round(root, sh, 12, 0.004, H)
    return k.done(root, d["mass"], "metal", d["name"], "compound", behavior="cookpot", container={"capacity": round(3.14 * (rt - 0.012) ** 2 * (h - 0.012) * 1000, 2), "inner": [round(S.r_at(sh[1], d["floor"] + 0.008), 4), round(rt - d["t"], 4), round(h - d["floor"], 4)], "base": round(d["floor"] + G, 4), "profile": S.filled(sh[1], d["floor"], G), "content": content, "level": level})
