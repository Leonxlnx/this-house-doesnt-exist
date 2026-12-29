"""Mixing bowls, nested sets of loose pieces. Origin: middle of the foot.
kind: steel (n 0 to 3: 28, 24, 20, 16 cm), glass (n 0 to 2: 26, 21, 16 cm), batter (stoneware bowl with a lip, by the potter of the family), colander (steel, real holes, three feet).
One bowl in the other: z = cookware_sizes_common.nest(small["shell"], big["shell"]). Bowls without handles get their hollow collider from the app."""
import bmesh, hl
import cookware_common as cw, cookware_sizes_common as S
META = {"id": "mixing_bowl", "size": [0.29, 0.29, 0.13], "room": "f1_kitchen"}
np, G = cw.np, cw.GAP

def colander(ctx, k, root):
    """One sheet with holes cut out of the lattice, then thickened: the rim bead and the feet are separate."""
    d = S.COLANDER; st = k.satin(); out = S.cut(S.offset(S.dome(d["rf"], d["rt"], d["h"], 14, 0.95), d["t"] / 2), d["h"] - 0.0055); n = 60; fine = [out[0]]
    for a, b in zip(out, out[1:]): m = max(1, int(round(cw.math.dist(a, b) / 0.0068))); fine += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(1, m + 1)]
    o = hl.lathe("bowl", fine, mat=st, n=n); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); kill = []
    for i, f in enumerate(bm.faces):                             # faces come ring by ring, n in each: slots stand in bands, turned from band to band
        ring, s = divmod(i, n); r = f.calc_center_median(); rr = cw.math.hypot(r.x, r.y)
        if len(f.verts) == 4 and rr > 0.020 and 2 < ring < len(fine) - 5 and ring % 3 == 1 and (s + (ring // 3) * 3) % 6 < (2 if rr > 0.052 else 3 if rr > 0.035 else 4): kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); q = sum((f.normal.dot(f.calc_center_median() - cw.Vector((0, 0, 0.2)))) * f.calc_area() for f in bm.faces)
    if q < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); hl.solidify(o, d["t"], 0); hl.smooth(o, 40); z = d["foot"]; o.location = (0, 0, z); rt = d["rt"]
    P = [o, hl.tube("rim", [(rt * a, rt * b, z + d["h"] - 0.0055) for a, b in hl.circle(1.0, 56)], 0.0030, mat=k.steel(), n=8, closed=True)]
    for i in range(3): a = cw.RAD(120 * i + 30); r = 0.058; P.append(hl.tube("foot", [(r * cw.math.cos(a + s * 0.30), r * cw.math.sin(a + s * 0.30), zz) for s, zz in ((-1, z + 0.0014), (-0.75, 0.0020), (0.75, 0.0020), (1, z + 0.0014))], 0.0020, mat=k.steel(), n=6, fillet=0.005))
    for s in (-1, 1): P.append(hl.tube("ear", [(s * (rt + 0.0020), -0.032, z + d["h"] - 0.0055), (s * (rt + 0.026), -0.026, z + d["h"] - 0.0035), (s * (rt + 0.026), 0.026, z + d["h"] - 0.0035), (s * (rt + 0.0020), 0.032, z + d["h"] - 0.0055)], 0.0028, mat=k.steel(), n=8, fillet=0.014))
    sh = [[(r, zz + z) for r, zz in d["shell"][0]], [(r, zz + z) for r, zz in d["shell"][1]]]; f = hl.cyl("col_floor", 0.0600, z + 0.004, (0, 0, G), None, root, 0, 12); f.display_type = "WIRE"; f.hide_render = True; ctx.hs(f, {"collider": "hull"}); w = d["shell"][0]; t = 0.004
    for z0, z1 in ((0.003, 0.036), (0.036, d["h"] * 0.9)):
        r0, r1 = S.r_at(w, z0), S.r_at(w, z1); a = cw.math.atan2(r1 - r0, z1 - z0); L = cw.math.hypot(r1 - r0, z1 - z0) + 0.002
        for i in range(12): b = 2 * cw.math.pi * (i + 0.5) / 12; x = (r0 + r1) / 2 - cw.math.cos(a) * t / 2; ctx.col(root, (t, 2 * r1 * cw.math.tan(cw.math.pi / 12), L), (x * cw.math.cos(b), x * cw.math.sin(b), z + (z0 + z1) / 2 + cw.math.sin(a) * t / 2 + G), (0, cw.math.degrees(a), cw.math.degrees(b)))
    for s in (-1, 1): ctx.col(root, (0.028, 0.060, 0.007), (s * (rt + 0.014), 0, z + d["h"] - 0.0045 + G))
    return P, d["mass"], "colander"

def build(ctx, seed=0, kind="steel", n=0, glaze="k_stoneware_green"):
    k = cw.Kit(ctx, seed); root = ctx.root(f"bowl_{kind}_{n}"); col = "hull"; mat = {"steel": "metal_thin", "colander": "metal_thin", "glass": "glass"}.get(kind, "ceramic")
    if kind == "colander": P, mass, name = colander(ctx, k, root); col = "compound"
    elif kind == "batter":
        sh = S.shell(S.dome(0.048, 0.1040, 0.1080, 14, 0.95), 0.0056, 0.0066, "round"); o = k.vessel("bowl", sh, ctx.mat(glaze), None, 64)
        def lip(P): a = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1]); g = np.exp(-(a / 0.20) ** 2) * np.clip((P[:, 2] - 0.066) / 0.042, 0, 1) ** 1.5 * (r > 0.07); q = P.copy(); q[:, 0] += 0.0170 * g; q[:, 2] += 0.0035 * g; w = 1 + 0.004 * np.sin(a * 2 + 1.1) * np.clip(P[:, 2] / 0.1, 0, 1); q[:, 0] *= w; q[:, 1] *= w; return q
        cw.bend(o, lip); P = [o]; mass, name = 1.05, "batter bowl"
    else:
        d = S.BOWLS[kind][n]; P = [k.vessel("bowl", d["shell"], k.steel() if kind == "steel" else ctx.mat("k_glass_thin"), k.satin() if kind == "steel" else None, 64)]; mass, name = d["mass"], d["name"]
    o = k.body(root, P, "bowl"); o.location = (0, 0, G); return k.done(root, mass, mat, name, col, **({"breakable": True} if kind in ("glass", "batter") else {}))
