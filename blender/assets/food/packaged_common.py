"""Blender side of the topic packaged (cook/lanes/B/packaged.md): turns a Shape of packaged_specs_common.py into an object with parts, colliders, empties and hs. The shapes themselves know no bpy."""
import bpy, hl
import numpy as np
from packaged_specs_common import make

def mesh(ctx, name, g, parent, at=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in g.P], [], g.F); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([q for f in g.UV for q in f], np.float32).ravel())
    for m in g.mats: me.materials.append(ctx.mat(m))
    me.polygons.foreach_set("material_index", np.array(g.M, np.int32)); me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=0.70); me.update(); o = bpy.data.objects.new(name, me); o.location = at; hl.link(o, parent); hl.split_normals(me); return o

def pack(ctx, kind, seed=0, **more):
    """kind: a name of K in packaged_specs_common.py. more: opened (angle of the flap or True), level (0..1)."""
    s = make(kind, seed, **more); nm = "pack_" + kind; root = ctx.root(nm); mesh(ctx, nm + "_mesh", s.geo, root)
    for n, g, at, h in s.parts:
        o = mesh(ctx, f"{nm}_{n}", g, root, at)
        if h: ctx.hs(o, h)
    for size, at, *kind in s.cols:          # boxes; ('cylinder') as third value: a round one from the same bounds
        c = ctx.col(root, size, at)
        if kind: ctx.hs(c, {"collider": kind[0]})
    for n, h, at in s.fx: ctx.fx(n, h, tuple(float(q) for q in at), root)
    ctx.hs(root, s.hs); return root
