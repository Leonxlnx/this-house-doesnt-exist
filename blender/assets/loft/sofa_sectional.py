"""Sofa with a chaise for film nights, 2.70 x 0.98 m, chaise 1.62 m long on the right (+X), seat 0.44 high: oat linen, straight track arms with piping, low black block feet, three loose seat cushions and three soft back cushions.
The cushions are props (behaviour sofa_cushion: a click sits down, holding the button lifts the cushion), one seat per slot; on the chaise one sits near its end. The covers of the seat cushions are cloth simulations, cached like those of living/sofa_linen (LOFT_SKETCH=1 leaves them out).
Front -Y, origin on the floor below the middle of the whole outline (2.70 x 1.62): the back is at y = +0.81, the main part ends at y = -0.17, the chaise (x = 0.39 to 1.35) at y = -0.81."""
import math, os
import numpy as np
import bmesh
import bpy
import hl
from loft_common import *
from living_common import plump, welt
META = {"id": "sofa_sectional", "size": [2.70, 1.62, 0.86], "room": "f3_loft"}
W, D, ARM, HEM, DECK = 2.70, 0.98, 0.170, 0.052, 0.272; ARM_TOP, BACK_TOP, CUSHION = 0.600, 0.700, 0.158; LONG = 1.62; BACK_Y = D / 2 - 0.170; INNER = W - 2 * ARM; w3 = INNER / 3; LEAN = 6.0; SHIFT = LONG / 2 - D / 2             # everything below is built round the middle of the main part and moved at the end

def flat_below(o, lim):
    """The cloth simulation lets the lower panel hang through the frame (81 mm): what is deeper than lim lies flat on it."""
    d = o.data.vertices; v = np.empty(len(d) * 3, np.float32); d.foreach_get("co", v); v = v.reshape(-1, 3); q = v[:, 2] < lim; v[q, 2] = lim + np.maximum((v[q, 2] - lim) * 0.02, -0.0015); d.foreach_set("co", v.ravel()); o.data.update(); return o

def _cords(o, keep, r=0.0031, n=5):
    """Fewer triangles in the cloth of a box_cushion, but none taken from its two welts: they would break up into dashes. The welts are the last points of the mesh, rings of six."""
    d = o.data; v = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get("co", v); v = v.reshape(-1, 3); bm = bmesh.new(); bm.from_mesh(d); bm.verts.ensure_lookup_table(); seen, isle = set(), []
    for s in bm.verts:
        if s.index in seen: continue
        todo, own = [s], []; seen.add(s.index)
        while todo:
            a = todo.pop(); own.append(a.index)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen: seen.add(b.index); todo.append(b)
        isle.append(sorted(own))
    isle.sort(key=len); body = isle.pop(); cords = [v[i].reshape(-1, 6, 3) for i in isle if len(i) % 6 == 0]; assert len(cords) == 2 and all(abs(np.linalg.norm(c[:, :1] - c.mean(1, keepdims=True), axis=2).mean() - 0.003) < 0.002 for c in cords), [len(i) for i in isle]
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in set(range(len(v))) - set(body)], context="VERTS"); bm.to_mesh(d); bm.free(); d.update(); o.modifiers.new("thin", "DECIMATE").ratio = keep; hl.apply_mods(o); mid = v[body].mean(0); mat = o.data.materials[0]; T = []
    for c in cords:
        p = c.mean(1); q = p - mid; q[:, 2] = 0; q /= np.linalg.norm(q, axis=1)[:, None]; T.append(hl.tube("cord", [tuple(map(float, k)) for k in p + q * 0.0016 + np.array([0, 0, 0.0013 if p[:, 2].mean() > mid[2] else 0])], r, mat=mat, n=n, closed=True))
    name, up, M = o.name, o.parent, o.matrix_basis.copy(); o.parent = None; o.matrix_basis = Matrix.Identity(4); o = hl.join([o] + T, name); o.parent = up; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = M; hl.weighted(o); return o

def _soft(hx, hy, hz, seed, puff=0.006, R=0.0, top=None):
    """Tight upholstery over a frame: panels stand out a little between their seams, shallow dimples and pulls."""
    def form(P):
        u, v, z = P[:, 0] / hx, P[:, 1] / hy, P[:, 2] / hz; q = P.copy(); s = np.array([seed * 1.9, seed * 0.7, seed * 1.1]); au, av, az = (np.minimum(np.abs(a), 1) for a in (u, v, z)); w = noise(P + s, (4, 3.4, 5), seed) * 0.0024 + noise(P + s, 14, seed + 1) * 0.0007 - creases(P + s, (2.8, 2.6, 5), seed + 2, 0.22) * 0.0026
        for a, (k, o1, o2) in enumerate(((au, av, az), (av, au, az), (az, au, av))): f = k ** 14 * np.sign((u, v, z)[a]); q[:, a] += f * (puff * (1 - o1 ** 5) * (1 - o2 ** 5) + w * (1 - np.maximum(o1, o2) ** 16))
        return q
    return form

def _panel_seam(name, x0, x1, z0, z1, y, form, mat, at, r=0.0022, bottom=False):
    pts = [(x0, y, z0 + (z1 - z0) * i / 24) for i in range(25)] + [(x0 + (x1 - x0) * i / 40, y, z1) for i in range(1, 40)] + [(x1, y, z1 - (z1 - z0) * i / 24) for i in range(25)]
    return welt(name, pts, r, form, mat, None, at, closed=False)

def _down(w, k, mat):
    """Back cushion k = 1..3: a soft knife-edge pillow that leans on the frame, more slumped where the children sit."""
    V, F, UV, rim = plump(w * (1.030, 1.020, 1.015)[k - 1], 0.500, 0.235, 38, 80 + k, (0.46, 0.50, 0.44)[k - 1], 0.020, (0.034, 0.016, 0.010)[k - 1], (0.40, 0.30, 0.24)[k - 1], 1.0, 1.5)
    soft = lambda x, lim, give: np.where(x < lim, lim + (x - lim) * give, x); V[:, 2] = soft(V[:, 2], -0.058, 0.30); V[:, 1] = soft(V[:, 1], -0.500 * 0.42, 0.55); return hl.join([np_mesh("down", V, F, UV, mat), welt("down_w", V[rim], 0.0022, None, mat)], f"sofa_back_{k}"), V.min(0), V.max(0)

def _throw(ctx, root, mat):
    """Folded wool blanket over the left arm: two layers with a soft fold edge, hanging to the outside with a short fringe, inside it ends above the seat cushion."""
    m = ctx.mat(mat); a, b = -W / 2, -W / 2 + ARM; r = 0.026; yc, w = -0.215, 0.340; P = []
    for q, (t, o, ww, z0, z1) in enumerate(((0.0060, 0.0098, w, 0.205, 0.462), (0.0056, 0.0160, w - 0.012, 0.222, 0.474))):
        pts = [(a - o, yc, z0 + (ARM_TOP - r - z0) * i / 9) for i in range(10)] + [(a + r - (r + o) * math.cos(f), yc, ARM_TOP - r + (r + o) * math.sin(f)) for f in [math.pi / 2 * i / 5 for i in range(1, 6)]] + [(a + r + (ARM - 2 * r) * i / 3, yc, ARM_TOP + o) for i in (1, 2)] + [(b - r + (r + o) * math.sin(f), yc, ARM_TOP - r + (r + o) * math.cos(f)) for f in [math.pi / 2 * i / 5 for i in range(6)]] + [(b + o, yc, ARM_TOP - r - (ARM_TOP - r - z1) * i / 4 if z1 < ARM_TOP - r else z1) for i in range(1, 5)]
        nr = [(-1, 0, 0)] * 10 + [(-math.cos(math.pi / 2 * i / 5), 0, math.sin(math.pi / 2 * i / 5)) for i in range(1, 6)] + [(0, 0, 1)] * 2 + [(math.sin(math.pi / 2 * i / 5), 0, math.cos(math.pi / 2 * i / 5)) for i in range(6)] + [(1, 0, 0)] * 4
        P.append(strip("throw", pts, nr, ww, t, m, uv0=0.37 * q))
    for i in range(26): y = yc - w / 2 + 0.008 + (w - 0.016) * i / 25; k = 0.0016 * math.sin(i * 2.4); P.append(hl.tube("fringe", [(a - 0.0130, y, 0.208), (a - 0.0135, y + k, 0.180), (a - 0.0128, y + 2 * k, 0.155)], 0.0020, mat=m, n=4))
    one(P, "sofa_throw", root); ctx.col(root, (0.012, w, 0.40), (a - 0.010, yc, 0.405))

def build(ctx, seed=0, cloth="liv_linen_oat", rug=0.0, throw="liv_wool_herringbone"):
    """rug: thickness of a rug below the front feet, they are that much shorter."""
    root = ctx.root("sofa_sectional"); cloth, black = ctx.mat(cloth), ctx.mat("loft_powder"); real = bool(getattr(getattr(bpy, "app", None), "binary_path", "")); slack = 0.022 if real and not os.environ.get("LOFT_SKETCH") else 0.0          # the numeric checks have no cloth
    P = []; yf = -D / 2; yl = D / 2 - LONG
    # frame: seat box of the main part, box of the chaise, arms, back
    def box(name, a, b, k, r=0.012, puff=0.005, step=0.034, skip=""):
        s = [b[i] - a[i] for i in range(3)]; at = [(a[i] + b[i]) / 2 for i in range(3)]; f = _soft(s[0] / 2, s[1] / 2, s[2] / 2, k, puff); P.append(softbox(name, s, r, step, 2, f, cloth, None, at, seed=k, skip=skip)); return f, at, s
    x2 = W / 2 - ARM - w3                                                      # where the chaise begins
    f, at, s = box("seat_box", (-W / 2 + ARM - 0.004, yf + 0.012, HEM), (x2 + 0.004, D / 2 - 0.02, DECK), 3); P.append(welt("w", [(-s[0] / 2 + s[0] * i / 80, -s[1] / 2 + 0.001, s[2] / 2 - 0.0015) for i in range(81)], 0.0022, f, cloth, None, at, closed=False))
    f, at, s = box("chaise_box", (x2 + 0.002, yl, HEM), (W / 2 - 0.002, D / 2 - 0.02, DECK), 5)
    P.append(welt("w", [(-s[0] / 2 + 0.001, s[1] / 2 - 0.62 - (s[1] - 0.62) * i / 40, s[2] / 2 - 0.0015) for i in range(41)] + [(-s[0] / 2 + s[0] * i / 34, -s[1] / 2 + 0.001, s[2] / 2 - 0.0015) for i in range(1, 34)] + [(s[0] / 2 - 0.001, -s[1] / 2 + (s[1] - 0.95) * i / 26, s[2] / 2 - 0.0015) for i in range(27)], 0.0022, f, cloth, None, at, closed=False))
    for k in (-1, 1):
        a, b = sorted((k * W / 2, k * (W / 2 - ARM))); f, at, s = box("arm", (a, yf, HEM), (b, D / 2, ARM_TOP), 8 + k, 0.020, 0.007, 0.030); e = 0.0035
        for y in (-s[1] / 2 + 0.0030, s[1] / 2 - 0.0030): P.append(_panel_seam("arm_w", -s[0] / 2 + e, s[0] / 2 - e, -s[2] / 2 + 0.012, s[2] / 2 - e, y, f, cloth, at))
    hb = BACK_TOP - HEM; lean = lambda g: (lambda Q: (lambda q: np.stack([q[:, 0], q[:, 1] + np.clip(q[:, 2] + (BACK_TOP + HEM) / 2 - DECK, 0, 1) * 0.105, q[:, 2]], 1))(g(Q)))
    at = (0, D / 2 - 0.095, (BACK_TOP + HEM) / 2); f = lean(_soft(INNER / 2, 0.075, hb / 2, 21, 0.007)); P.append(softbox("back", (INNER + 0.008, 0.150, hb), 0.022, 0.040, 2, f, cloth, None, at, seed=21)); P.append(welt("back_w", [(-INNER / 2 + INNER * i / 90, 0.0715, hb / 2 - 0.0035) for i in range(91)], 0.0022, f, cloth, None, at, closed=False)); P.append(welt("back_w", [(-INNER / 2 + INNER * i / 90, -0.0715, hb / 2 - 0.0035) for i in range(91)], 0.0022, f, cloth, None, at, closed=False))
    # behind, where one comes up the stairs: the cover is sewn from three widths, closed with a hidden zip along the hem, with a small woven label at the last seam
    for x in (-INNER / 6, INNER / 6): P.append(welt("back_seam", [(x, 0.0747, hb * (0.5 - 0.012) - (hb - 0.030) * i / 40) for i in range(41)], 0.0019, f, cloth, None, at, closed=False))
    P.append(welt("back_hem", [(-INNER / 2 + 0.010 + (INNER - 0.020) * i / 90, 0.0747, -hb / 2 + 0.034) for i in range(91)], 0.0015, f, cloth, None, at, closed=False))
    q = f(np.array([[INNER / 6 + 0.030, 0.0750, -hb / 2 + 0.100]]))[0] + np.array(at); lab = hl.box("label", (0.046, 0.0012, 0.020), (0, 0, 0), ctx.mat("canvas"), None, 0.0003); lab.location = tuple(q + np.array([0, 0.0006, 0])); lab.rotation_euler = (math.radians(-LEAN), 0, 0); P.append(lab)
    body = one(P, "sofa_body", root); F = []
    for x, y in ((-W / 2 + 0.085, yf + 0.085), (-W / 2 + 0.085, D / 2 - 0.085), (W / 2 - 0.085, yf + 0.40), (W / 2 - 0.085, D / 2 - 0.085), (W / 2 - 0.085, yl + 0.085), (x2 + 0.085, yl + 0.085), (x2 - 0.05, yf + 0.085), (x2 - 0.05, D / 2 - 0.085)): g = rug if y < yf + 0.1 else 0.0; F.append(hl.box("foot", (0.072, 0.072, 0.056 - g), (x, y, 0.0285 + g / 2), ctx.mat("walnut"), None, 0.003, 2))
    one(F, "sofa_feet", root)
    # cushions
    for k in (1, 2, 3):
        x = (k - 2) * w3; y0, y1 = (yf if k < 3 else yl) - 0.010, BACK_Y - 0.006; d = y1 - y0; more = 0.0 if k < 3 else ARM - 0.004; wc = w3 - 0.004 + more; hw = wc / 2; ya = yf - (y0 + y1) / 2                # the chaise cushion is an L: in front of the arm it reaches as far as the frame
        def el(Q, hw=hw, ya=ya, more=more): t = np.clip((Q[:, 1] - (ya - 0.022)) / 0.026, 0, 1); t = t * t * (3 - 2 * t); out = Q.copy(); out[:, 0] = -hw + (Q[:, 0] + hw) * (2 * hw - more * t) / (2 * hw); return out
        c = box_cushion(f"loft_sofa_seat_{k}", (wc, d, CUSHION), cloth, root, (x + more / 2, (y0 + y1) / 2, DECK + CUSHION / 2 + 0.0045), crown=0.030, crown_low=0.004, sag=(0.020, 0.013, 0.016)[k - 1], wrinkle=0.0045, soft=0.35, plan=0.020 if k == 3 else 0.030, bulge=0.016, seed=seed * 7 + k + 30, step=0.0225 if k < 3 else 0.0270, cord=0.0030, slack=slack, deform=el if k == 3 else None); flat_below(c, -(CUSHION / 2 - 0.0030)); c = _cords(c, 0.30) if real else c
        ctx.hs(c, {"prop": True, "mass": 3.6 if k < 3 else 6.0, "mat": "foam", "collider": "compound", "behavior": "sofa_cushion", "role": "seat", "slot": k, "name": "seat cushion"}); ctx.col(c, (w3 - 0.014, d - 0.012, CUSHION + 0.012), (-more / 2, 0, 0.0045)); k == 3 and ctx.col(c, (more, yf - y0 - 0.034, CUSHION + 0.012), (w3 / 2 - 0.006, (y0 + yf - 0.024) / 2 - (y0 + y1) / 2, 0.0045)); top = DECK + CUSHION + 0.012
        ctx.fx(f"seat_{k}", {"seat": True, "eye": 0.73, "slot": k, "name": "sofa"}, (x, -0.16 if k < 3 else yl + 0.42, top), root)
        b, lo, hi = _down(w3, k, cloth); b.parent = root; t = math.radians((79.0, 80.5, 81.0)[k - 1]); z = DECK + CUSHION + 0.022 - lo[1] * math.sin(t); M = Matrix.Translation((x, BACK_Y - 0.010 + 0.105 * (z - DECK) + lo[2], z)) @ Matrix.Rotation(t, 4, "X") @ Matrix.Rotation(math.radians((-1.6, 0.8, -0.6)[k - 1]), 4, "Z"); b.matrix_basis = M
        ctx.hs(b, {"prop": True, "mass": 1.5, "mat": "fabric", "collider": "compound", "behavior": "sofa_cushion", "role": "back", "slot": k, "name": "back cushion"}); to = M.inverted(); wide = (hi - lo)[0] - 0.034
        for dd, h, y, z, le in ((0.170, 0.190, BACK_Y - 0.093, DECK + CUSHION + 0.1105, 0), (0.160, 0.225, BACK_Y - 0.058, 0.735, -LEAN)): ctx.col(b, (wide, dd, h), tuple(to @ Vector((x, y, z))), tuple(math.degrees(q) for q in (to @ Matrix.Rotation(math.radians(le), 4, "X")).to_euler()))
    c = lambda lo, hi: ctx.col(root, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3)))
    c((-W / 2 + ARM, yf + 0.01, HEM), (x2, D / 2 - 0.02, DECK)); c((x2, yl, HEM), (W / 2, D / 2 - 0.02, DECK)); c((-W / 2, yf, HEM), (-W / 2 + ARM, D / 2, ARM_TOP)); c((W / 2 - ARM, yf, HEM), (W / 2, D / 2, ARM_TOP)); ctx.col(root, (INNER, 0.150, hb), (0, D / 2 - 0.060, (BACK_TOP + HEM) / 2), (-LEAN, 0, 0))
    if throw: _throw(ctx, root, throw)
    for o in list(root.children): o.location = (o.location[0], o.location[1] + SHIFT, o.location[2])
    hl.update(); ctx.hs(root, {"name": "sofa", "mat": "fabric"}); return thin(root, 0.36, sofa_body=0.25, sofa_feet=1, sofa_throw=1, **({f"loft_sofa_seat_{k}": 1 for k in (1, 2, 3)} if real else {}))
