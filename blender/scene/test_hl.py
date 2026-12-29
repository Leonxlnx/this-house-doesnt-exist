"""Unit tests of blender/lib/hl.py in one Blender run.
node tools/bl.mjs blender/scene/test_hl.py [-- --render]   (--render also writes build/preview/_test_hl.png)
"""
import bpy, bmesh, sys, os, math, time, traceback, json
import numpy as np
from mathutils import Vector, Matrix
import hl

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
hl.reset(); ctx = hl.Ctx(); R = ctx.root("tests"); results = []; shown = []

def near(a, b, tol=1e-5):
    a, b = np.array(a, float).ravel(), np.array(b, float).ravel(); return a.shape == b.shape and bool(np.all(np.abs(a - b) <= tol))
def ok(cond, msg):
    if not cond: raise AssertionError(msg)
def bounds(o):
    co = np.array([tuple(hl.world(o) @ v.co) for v in o.data.vertices]); return co.min(0), co.max(0)
def closed(o, name=""):
    bm = bmesh.new(); bm.from_mesh(o.data); bad = [e for e in bm.edges if len(e.link_faces) != 2]; vol = bm.calc_volume(signed=True); loose = [v for v in bm.verts if not v.link_faces]
    zero = [f for f in bm.faces if f.calc_area() < 1e-13]; bm.free()
    ok(not bad, f"{name}: {len(bad)} open or non-manifold edges"); ok(vol > 0, f"{name}: inside out, volume {vol}"); ok(not loose, f"{name}: loose vertices"); ok(not zero, f"{name}: {len(zero)} zero-area faces")
    return vol
def uvs(o):
    u = o.data.uv_layers.get("UVMap"); ok(u is not None, o.name + ": no UVMap"); a = np.empty(len(o.data.loops) * 2, np.float32); u.data.foreach_get("uv", a); return a.reshape(-1, 2)
def texel_ratio(o):
    """UV area / surface area per face: 1 means UVs in metres."""
    uv = uvs(o); r = []
    for p in o.data.polygons:
        if p.area < 1e-9: continue
        q = uv[list(p.loop_indices)]; a = 0.5 * abs(sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))); r.append((a / p.area, p.area))
    r = np.array(r); return float((r[:, 0] * r[:, 1]).sum() / r[:, 1].sum())
def cn(o): return hl._corner_normals(o.data)

def test(fn):
    t = time.time()
    try: note = fn() or ""; results.append((fn.__name__, True, note, time.time() - t))
    except Exception as e:
        results.append((fn.__name__, False, f"{type(e).__name__}: {e}" + ("" if isinstance(e, AssertionError) else "\n" + traceback.format_exc()), time.time() - t))
    return fn

@test
def t_box():
    o = hl.box("b", (0.6, 0.4, 0.2), (1, 0, 0), parent=R); v = closed(o, "box"); ok(near(bounds(o)[1] - bounds(o)[0], (0.6, 0.4, 0.2)), "size"); ok(abs(v - 0.048) < 1e-4, f"volume {v}")
    n = cn(o); big = [p for p in o.data.polygons if p.area > 0.01]; ok(len(big) == 6, "six big faces")
    for p in big: ok(near(n[list(p.loop_indices)], [tuple(p.normal)] * len(p.vertices), 0.02), "flat faces keep flat normals")
    ok(sum(e.use_edge_sharp for e in o.data.edges) == 0, "bevel has sharp edges"); ok(abs(texel_ratio(o) - 1) < 0.03, "uv in metres")
    b = hl.box("b2", (0.6, 0.4, 0.2), origin="bottom", bev=0); ok(abs(bounds(b)[0][2]) < 1e-6, "origin bottom"); c = hl.box("b3", (0.1, 0.1, 0.1), origin=(0.05, 0, 0), bev=0); ok(abs(bounds(c)[0][0]) < 1e-6, "origin offset")
    uv = uvs(b)
    for p in b.data.polygons:
        q = uv[list(p.loop_indices)]; a = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4)); ok(a > 0, f"mirrored uv on {tuple(p.normal)}")
@test
def t_box_speed():
    t = time.time()
    for i in range(200): hl.box("s", (0.1, 0.2, 0.3))
    return f"{(time.time()-t)/200*1000:.1f} ms per beveled box"
@test
def t_extrude():
    for pl, ax, sg in (("xy", 2, 1), ("xz", 1, -1), ("yz", 0, 1)):
        o = hl.extrude("e", hl.rounded_rect(0.4, 0.2, 0.03), 0.02, plane=pl, bev=0.002); closed(o, "extrude " + pl); lo, hi = bounds(o)
        ok(near((lo[ax], hi[ax]), (0, 0.02) if sg > 0 else (-0.02, 0), 1e-5), f"{pl} direction {lo[ax]} {hi[ax]}"); bpy.data.objects.remove(o)
    o = hl.extrude("top", hl.rounded_rect(0.64, 0.64, 0.004, 3), 0.03, (0, 0, 0), None, R, 0.003, 3, holes=[hl.circle(0.12, 40)]); v = closed(o, "extrude hole")
    ok(abs(v - (0.64 ** 2 - math.pi * 0.12 ** 2) * 0.03) < 2e-4, f"volume with hole {v}"); closed(hl.extrude("neg", hl.circle(0.1, 24), -0.02), "negative depth"); closed(hl.extrude("sq", hl.rounded_rect(0.1, 0.1, 0), 0.02), "square")
    L = hl.extrude("L", [(0, 0), (0.3, 0), (0.3, 0.1), (0.1, 0.1), (0.1, 0.3), (0, 0.3)], 0.05); closed(L, "concave outline")
@test
def t_cyl():
    o = hl.cyl("c", 0.05, 0.2, (2, 0, 0), parent=R); v = closed(o, "cyl"); ok(abs(v - math.pi * 0.05 ** 2 * 0.2) < 2e-5, f"volume {v}"); ok(near((bounds(o)[0][2], bounds(o)[1][2]), (0, 0.2)), "height")
    n = cn(o); cap = [p for p in o.data.polygons if p.normal.z > 0.999]; ok(cap, "cap"); ok(all(n[l][2] > 0.99 for p in cap for l in p.loop_indices), "cap normals flat")
    x = hl.cyl("cx", 0.01, 0.2, axis="x"); closed(x); ok(near((bounds(x)[0][0], bounds(x)[1][0]), (0, 0.2)), "axis x"); y = hl.cyl("cy", 0.01, 0.2, axis="y"); closed(y); ok(near((bounds(y)[0][1], bounds(y)[1][1]), (-0.2, 0)), "axis y grows to -Y")
    k = hl.cyl("cone", 0.05, 0.1, r2=0); closed(k, "cone"); ok(abs(bounds(k)[1][2] - 0.1) < 1e-6, "cone tip"); closed(hl.cyl("up", 0.0, 0.1, r2=0.05), "inverted cone"); closed(hl.cyl("thin", 0.001, 0.2, r2=0.05), "thin foot"); closed(hl.cyl("nob", 0.05, 0.1, bev=0), "no bevel")
@test
def t_lathe():
    o = hl.lathe("bowl", [(0, 0), (0.03, 0), (0.05, 0.004), (0.085, 0.03), (0.1, 0.07), (0.097, 0.07), (0.08, 0.032), (0.045, 0.008), (0, 0.006)], (2.5, 0, 0), None, R); closed(o, "bowl"); ok(0.8 < texel_ratio(o) < 1.6, f"uv scale {texel_ratio(o)}")
    s = hl.lathe("vase", [(0, 0), (0.05, 0), (0.07, 0.08), (0.03, 0.18), (0.045, 0.22), (0.042, 0.22), (0.027, 0.18), (0.066, 0.08), (0.046, 0.004), (0, 0.004)], (2.8, 0, 0), None, R, smooth_profile=True, steps=8); closed(s, "smooth vase")
    t = hl.lathe("ring", [(0.05, 0), (0.06, 0), (0.06, 0.01), (0.05, 0.01), (0.05, 0)]); closed(t, "closed ring profile"); closed(hl.lathe("ax", [(0, 0), (0.05, 0), (0.05, 0.1), (0, 0.1)], axis="x"), "lathe x")
    p = hl.sphere("ball", 0.1, (3.1, 0, 0.1), None, R); v = closed(p, "sphere"); ok(abs(v - 4 / 3 * math.pi * 0.001) < 1e-4, "sphere volume"); closed(hl.sphere("egg", 0.1, scale=(1, 1, 1.3)), "egg")
@test
def t_paths():
    f = hl.fillet_path([(0, 0, 0), (0.1, 0, 0), (0.1, 0.1, 0)], 0.02); d = [math.dist(f[i], (0.08, 0.02, 0)) for i in range(1, len(f) - 1)]; ok(all(abs(x - 0.02) < 1e-5 for x in d), "fillet radius")
    c = hl.catmull([(0, 0), (1, 0), (1, 1)], 4); ok(near(c[0], (0, 0)) and near(c[-1], (1, 1)) and near(c[4], (1, 0)), "catmull passes the points"); ok(len(hl.catmull([(0, 0), (1, 0), (1, 1)], 4, closed=True)) == 12, "closed catmull")
@test
def t_sweep():
    sec = [(-0.01, 0), (0.01, 0), (0.01, 0.1), (-0.01, 0.1)]
    o = hl.sweep("trim", [(0, 0, 0), (1, 0, 0), (1, 1, 0)], sec, (4, 0, 0), None, R); v = closed(o, "mitred trim"); ok(abs(v - 0.02 * 0.1 * 2.0) < 1e-6, f"mitre keeps the section, volume {v}")
    q = hl.sweep("x", [(0, 0, 0), (1, 0, 0)], [(0, 0), (0.05, 0), (0.05, 0.02), (0, 0.02)]); lo, hi = bounds(q); ok(near((lo[1], hi[1], lo[2], hi[2]), (-0.05, 0, 0, 0.02)), f"profile x is right of travel, y is up: {lo} {hi}"); closed(q)
    fr = hl.sweep("frame", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], sec, closed=True); v = closed(fr, "closed frame"); ok(abs(v - 0.02 * 0.1 * 4) < 1e-6, f"closed frame volume {v}")
    knot = hl.sweep("knot", [(math.cos(a), math.sin(a), 0.4 * math.sin(2 * a)) for a in np.linspace(0, 2 * math.pi, 65)[:-1]], hl.rounded_rect(0.06, 0.02, 0.004), closed=True); closed(knot, "non-planar loop")
    ln = [e.calc_length() if hasattr(e, "calc_length") else 0 for e in []]; me = knot.data; m = max((me.vertices[e.vertices[0]].co - me.vertices[e.vertices[1]].co).length for e in me.edges); ok(m < 0.16, f"loop closes without a twist jump, longest edge {m}")
    ok(abs(texel_ratio(o) - 1) < 0.1, "uv in metres"); t = hl.tube("pipe", [(0, 0, 0), (0, 0, 0.3), (0.2, 0, 0.3), (0.2, 0, 0.2)], 0.011, (5.4, 0, 0), None, R, fillet=0.06); closed(t, "tube")
    dup = hl.tube("dup", [(0, 0, 0), (0, 0, 0), (0, 0, 0.1)], 0.01, scale=[1, 1, 0.5]); closed(dup, "duplicate path points")
@test
def t_cushion():
    o = hl.cushion("pillow", (0.5, 0.5, 0.16), (6, 0, 0.1), None, R, puff=0.5); bm = bmesh.new(); bm.from_mesh(o.data); open_ = [e for e in bm.edges if len(e.link_faces) != 2]; bm.free(); ok(not open_, f"{len(open_)} open edges")
    lo, hi = bounds(o); ok(0.13 < hi[2] - lo[2] < 0.19 and 0.47 < hi[0] - lo[0] < 0.52, f"size {hi-lo}"); ok(abs(texel_ratio(o) - 1) < 0.12, f"uv scale {texel_ratio(o)}"); hl.cushion("noseam", (0.5, 0.5, 0.1), seam=0, sag=0.02)
@test
def t_grid():
    g = hl.grid("g", 1, 0.5, 20, 10, lambda u, v: 0.02 * math.sin(u * 12), (7, 0, 0.1), None, R, thickness=0.004); closed(g, "solid grid"); hl.grid("g2", 1, 1, 4, 4, lambda u, v: (u, v, 0)); hl.grid("g3", 1, 1, 4, 4)
@test
def t_cloth():
    t = time.time(); ball = hl.sphere("cball", 0.12, (0, 0, 0.12)); fl = hl.box("cfloor", (1, 1, 0.02), (0, 0, -0.01), bev=0); c = hl.grid("cl", 0.5, 0.5, 24, 24, at=(0, 0, 0.3)); hl.cloth(c, [ball, fl], frames=30, quality=5)
    lo, hi = bounds(c); ok(lo[2] > -0.005, f"fell through the floor {lo[2]}"); ok(0.2 < hi[2] < 0.27, f"rests on the ball {hi[2]}"); ok(not c.modifiers and not ball.modifiers and not c.vertex_groups, "clean afterwards")
    p = hl.grid("cl2", 0.4, 0.4, 12, 12, at=(0, 0, 2)); hl.cloth(p, pins=lambda co: 1 if co.y > 0.19 else 0, frames=20, self_col=False); lo, hi = bounds(p); ok(abs(hi[2] - 2) < 0.01 and lo[2] < 1.98, f"pinned edge holds {lo[2]} {hi[2]}")
    for o in (ball, fl): bpy.data.objects.remove(o)
    c.parent = R; c.location.x += 8; return f"{time.time()-t:.1f} s"
@test
def t_boolean():
    a = hl.box("a", (0.2, 0.2, 0.2), (9, 0, 0.1), None, R, bev=0); c = hl.cyl("cut", 0.05, 0.4, (9, 0, -0.1), bev=0); n0 = len(bpy.data.objects); hl.boolean(a, c, bevel_w=0.002); v = closed(a, "boolean + bevel"); ok(abs(v - (0.008 - math.pi * 0.0025 * 0.2)) < 2e-4, f"volume {v}"); ok(len(bpy.data.objects) == n0 - 1, "cutter removed")
    b = hl.box("b", (0.2, 0.2, 0.2), bev=0); k = hl.box("k", (0.1, 0.1, 0.4), bev=0); hl.boolean(b, k, keep=True); closed(b); ok(k.name in bpy.data.objects, "keep"); u = hl.box("u", (0.2, 0.05, 0.05), bev=0); hl.boolean(b, u, "UNION"); closed(b, "union"); ok(abs(texel_ratio(b) - 1) < 1e-3, "uv")
    g, w = ctx.mat("_test_green"), ctx.mat("_test_brass"); q = hl.box("q", (0.2, 0.2, 0.2), mat=g, bev=0); hl.boolean(q, hl.box("k2", (0.1, 0.1, 0.4), bev=0)); ok([m.name for m in q.data.materials] == ["_test_green"], "one material after a plain cutter")
    hl.boolean(q, hl.box("k3", (0.05, 0.4, 0.05), mat=w, bev=0)); ok([m.name for m in q.data.materials] == ["_test_green", "_test_brass"], "cutter material moves to the cut")
    n = cn(b); ok(all(near(n[l], p.normal, 0.02) for p in b.data.polygons for l in p.loop_indices), "flat after boolean")
@test
def t_bevel_misc():
    a = hl.box("a", (0.2, 0.2, 0.2), bev=0); hl.bevel(a, 0.01, 3); closed(a, "bevel"); two = hl.copy(a); hl.bevel(two, 0.002); ok(two.data is not a.data, "bevel does not touch a shared mesh")
    s = hl.subsurf(hl.box("s", (0.2, 0.2, 0.2), bev=0), 2); closed(s, "subsurf"); hl.solidify(hl.grid("p", 0.2, 0.2, 2, 2), 0.01); d = hl.displace(hl.sphere("pot", 0.05), 0.004, 12); closed(d, "displace")
    u = hl.box("card", (0.3, 0.002, 0.2), bev=0); hl.uv_unit(u); fr = [p for p in u.data.polygons if p.normal.y < -0.9][0]; uv = uvs(u); co = {tuple(np.round(uv[l], 3)): u.data.vertices[u.data.loops[l].vertex_index].co for l in fr.loop_indices}
    ok(set(co) == {(0, 0), (1, 0), (1, 1), (0, 1)}, f"unit uv {set(co)}"); ok(co[(0, 0)].x < 0 and co[(0, 0)].z < 0, "image upright and not mirrored from the front")
@test
def t_text():
    o = hl.text("t", "Hello 123", 0.1, 0.002, (10, 0, 0.1), None, R); lo, hi = bounds(o); ok(hi[0] - lo[0] > 0.3 and abs(hi[1] - lo[1] - 0.002) < 1e-5, f"size {hi-lo}"); uvs(o); ok(o.type == "MESH", "mesh"); f = hl._font(); ok(f is not None, "font"); return f.name
@test
def t_join():
    p = hl.empty("jp", (1, 2, 3), rot=(0, 0, 30)); a = hl.box("a", (0.1, 0.1, 0.1), (0.5, 0, 0), ctx.mat("_test_green"), p); b = hl.cyl("b", 0.05, 0.1, (0, 0.5, 0), ctx.mat("_test_brass"), p, rot=(20, 0, 0)); k = hl.empty("kid", (0, 0, 1), b)
    wk = hl.world(k).copy(); fb = [(tuple(hl.world(b) @ f.center), tuple((hl.world(b).to_3x3() @ f.normal))) for f in b.data.polygons]; nb = cn(b) @ np.array(hl.world(b).to_3x3()).T; ub = uvs(b).copy(); na = len(a.data.polygons); la = len(a.data.loops); wa = hl.world(a).copy()
    j = hl.join([a, b, None], "joined"); ok(near(hl.world(j), wa), "pivot of the first object"); ok(j.parent is p, "parent kept"); ok([m.name for m in j.data.materials] == ["_test_green", "_test_brass"], "materials"); ok(near(hl.world(k), wk, 1e-5) and k.parent is j, "child keeps its place")
    ok(all(q.material_index == (0 if i < na else 1) for i, q in enumerate(j.data.polygons)), "material index"); ok(near(uvs(j)[la:], ub, 1e-5), "uvs of the second part"); ok(near(hl.world(j) @ j.data.polygons[na].center, fb[0][0], 1e-5), "geometry in place"); nj = cn(j)[la:] @ np.array(hl.world(j).to_3x3()).T; ok(near(nj, nb, 0.02), f"custom normals kept, max error {np.abs(nj-nb).max()}")
@test
def t_copy():
    p = hl.empty("cp"); a = hl.box("a", (0.1, 0.1, 0.1), parent=p); c = hl.box("c", (0.05, 0.05, 0.05), (0, 0, 0.1), parent=a); ctx.hs(c, {"prop": True}); n = hl.copy(a, at=(1, 0, 0), rot=(0, 0, 90)); hl.update()
    ok(n.data is a.data, "linked mesh"); ok(len(n.children) == 1 and near(hl.world(n.children[0]).translation, (1, 0, 0.1)), "children follow"); ok(hl.hs_of(n.children[0]) == {"prop": True}, "hs copied"); u = hl.copy(a, linked=False); ok(u.data is not a.data, "unlinked"); hl.delete(n); ok(a.name in bpy.data.objects and a.data.name, "delete keeps the shared mesh")
@test
def t_shaker():
    g = ctx.mat("_test_green")
    for org, x in (("center", (-0.3, 0.3)), ("left", (0, 0.6)), ("right", (-0.6, 0))):
        p = hl.empty("sp", (0, 0, 0)); d = hl.shaker_front(ctx, "door", 0.6, 0.8, g, at=(0.5, -0.3, 0.4), parent=p, origin=org); lo, hi = bounds(d)
        ok(near((lo[0] - 0.5, hi[0] - 0.5), x, 1e-5), f"{org}: {lo[0]-0.5} {hi[0]-0.5}"); ok(near((lo[1], hi[1]), (-0.32, -0.3), 1e-5), f"depth {lo[1]} {hi[1]}"); ok(near((lo[2], hi[2]), (0, 0.8), 1e-5), "height"); ok(near(d.location, (0.5, -0.3, 0.4)) and d.parent is p, "pivot")
    d.parent = R; d.location = (11, 0, 0.4); b = hl.bar_pull(ctx, "pull", 0.14, ctx.mat("_test_brass"), (0, -0.02, 0), d, vertical=True); lo, hi = bounds(b); ok(abs(hi[2] - lo[2] - 0.14) < 1e-4 and abs(lo[1] - (-0.02 - 0.032 - 0.005)) < 1e-4, f"pull {lo} {hi}")
    s = hl.screw(ctx, "scr", 0.004, (0, -1, 0), g); closed(s, "screw"); lo, hi = bounds(s); ok(lo[1] < -1.001 and abs(hi[1] + 1) < 1e-5, f"screw looks to -Y {lo} {hi}")
@test
def t_col():
    a = hl.sphere("ball", 0.1, (0.3, 0, 0), None, hl.empty("q", (1, 1, 1))); c = ctx.col(a.parent, (0.1, 0.2, 0.3), (0, 0, 1)); ok(c.name.startswith("col_") and c.hide_render and near(bounds(c)[1] - bounds(c)[0], (0.1, 0.2, 0.3)), "col box")
    h = ctx.col_hull(a); closed(h, "hull"); ok(h.name.startswith("col_") and h.parent is a and len(h.data.vertices) <= 64, "hull"); ok(near(bounds(h)[1], bounds(a)[1], 0.012), "hull covers the source"); g = ctx.col_hull(a, a.parent); ok(near(bounds(g)[1], bounds(h)[1], 1e-4), "hull in another parent's space"); ok(hl.hs_of(h)["collider"] == "hull", "hs")
    b = ctx.col_hull(hl.box("bx", (0.1, 0.1, 0.1), bev=0)); ok(len(b.data.vertices) == 8, "hull of a box has 8 corners")
@test
def t_open():
    r = hl.empty("r"); d = hl.shaker_front(ctx, "door", 0.6, 0.8, None, at=(-0.3, -0.3, 0.4), parent=r, origin="left"); ctx.hs(d, {"joint": "hinge", "axis": "-z", "min": 0, "max": 90}); k = hl.box("knob", (0.02, 0.02, 0.02), (0.55, -0.03, 0), parent=d)
    w = hl.shaker_front(ctx, "drawer", 0.6, 0.2, None, at=(0, -0.3, 0.9), parent=r); ctx.hs(w, {"joint": "slide", "axis": "-y", "min": 0, "max": 0.4}); hl.set_open(r, 1); ok(near(k.matrix_world.translation, (-0.3 - 0.03, -0.3 - 0.55, 0.4), 1e-5), f"door opens towards the front {tuple(k.matrix_world.translation)}"); ok(near(w.matrix_world.translation, (0, -0.7, 0.9)), "drawer")
    hl.set_open(r, 1); ok(near(w.matrix_world.translation, (0, -0.7, 0.9)), "twice is the same"); hl.set_open(r, 0); ok(near(w.matrix_world.translation, (0, -0.3, 0.9)) and near(k.matrix_world.translation, (0.25, -0.33, 0.4)), "back to rest")
@test
def t_mats():
    for n in ("_test_green", "_test_brass"): ok(ctx.mat(n).name == n, n)
    import mats
    bad = []
    for n in list(mats.defs()):
        try: mats.get(n)
        except Exception as e: bad.append(f"{n}: {e}")
    ok(not bad, "; ".join(bad)); return f"{len(mats.defs())} materials build"

fails = [r for r in results if not r[1]]
for n, good, note, dt in results: print(("PASS " if good else "FAIL ") + n + f" ({dt:.2f} s) " + str(note))
print(f"RESULT {len(results)-len(fails)} of {len(results)} passed")
if "--render" in ARGS:
    sc = bpy.context.scene; hl.update(); w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.9, 1, 1)
    for o in bpy.data.objects:
        if o.type == "MESH":
            top = o
            while top.parent: top = top.parent
            if top is not R: o.hide_render = True
            elif not o.data.materials: o.data.materials.append(ctx.mat("_test_stone"))
    for i, o in enumerate(R.children): o.location.x = i * 0.75; o.location.y = 0
    hl.box("fl", (40, 8, 0.02), (5, 0, -0.2), ctx.mat("_test_wood"), bev=0)
    sun = bpy.data.lights.new("s", "SUN"); sun.energy = 3; sun.angle = 0.05; so = bpy.data.objects.new("s", sun); so.rotation_euler = (0.8, 0.2, 0.5); sc.collection.objects.link(so)
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; n = len(R.children); cam.type = "ORTHO"; cam.ortho_scale = n * 0.75 + 0.4; co.location = (n * 0.375 - 0.4, -6, 3.2); co.rotation_euler = (math.radians(63), 0, 0); cam.clip_end = 60
    sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.resolution_x = 1400; sc.render.resolution_y = 260; sc.render.filepath = f"{hl.ROOT}/build/preview/_test_hl.png"; bpy.ops.render.render(write_still=True)
sys.exit(1 if fails else 0)
