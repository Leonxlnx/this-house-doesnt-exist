"""Blender side of the topic tableware (cook/lanes/B/tableware.md): turns a Shape of tableware_shapes_common.py into an object with colliders, empties and hs. The shapes themselves know no bpy."""
import bpy, bmesh, hl
import numpy as np
from tableware_shapes_common import GAP

def make(ctx, name, shape):
    root = ctx.root(name); g = shape.geo; me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in g.P], [], g.F)
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([q for f in g.UV for q in f], np.float32).ravel())
    for m in g.mats: me.materials.append(ctx.mat(m))
    me.polygons.foreach_set("material_index", np.array(g.M, np.int32)); me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=0.70); me.update()          # 40 degrees: rounded edges are modelled, only cut faces stay sharp
    o = bpy.data.objects.new(name + "_mesh", me); o.location = (0, 0, GAP); hl.link(o, root); hl.split_normals(me)
    for i, c in enumerate(shape.cols):
        if c[0] == "box": ctx.col(root, c[1], (c[2][0], c[2][1], c[2][2] + GAP), c[3]); continue
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in np.asarray(c[1], float) + (0, 0, GAP)]; bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
        for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); h = hl.mesh_obj(f"col_{name}_{i}", bm, None, root, smooth=False, uv=None); h.display_type = "WIRE"; h.hide_render = True; ctx.hs(h, {"collider": "hull"})
    for n, data, at in shape.fx:
        d = dict(data)
        for k in ("from", "to"):
            if k in d: d[k] = [d[k][0], d[k][1], round(d[k][2] + GAP, 5)]
        ctx.fx(n, d, (at[0], at[1], at[2] + (GAP if "from" not in d else 0)), root)
    hs = dict(shape.hs)
    if hs.get("collider") == "compound" and not shape.cols: hs["collider"] = "hull"          # round and hollow (plate, bowl, mug, glass): app/src/physics/vessel.js builds the hollow compound of about 25 parts from the mesh itself
    if "container" in hs:          # heights count from the origin of the prop
        c = dict(hs["container"]); c["base"] = round(c["base"] + GAP, 4); c["profile"] = [[r, round(z + GAP, 4)] for r, z in c["profile"]]; hs["container"] = {k: v for k, v in c.items() if v is not None}
    if "top" in hs: hs["top"] = round(hs["top"] + GAP, 4)
    ctx.hs(root, hs); return root
