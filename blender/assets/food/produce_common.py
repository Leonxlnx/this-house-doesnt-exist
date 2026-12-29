"""Turns the numpy things of produce_build.py into Blender objects: one mesh per moving part, materials by name, physics on the root (or on a child in a set)."""
import os, sys
import bpy, hl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, hl.ROOT + "/blender/assets/living")
from living_common import np_mesh
import produce_build as pb

def mesh(ctx, m, name, parent, at=(0, 0, 0)):
    """Edges sharper than 52 degrees (cut faces, corners) stay sharp, the rest is smooth."""
    return np_mesh(name, m.V, m.F, m.UV.reshape(-1, 2), [ctx.mat(x) for x in m.mats], parent, at, angle=52, mat_index=m.MI)
def colliders(ctx, item, parent):
    for c in item.cols:
        if c[0] == "box": ctx.col(parent, c[1], c[2], c[3])
        else: o = np_mesh("hull_src", c[1].V, c[1].F, None, None, parent, normals=False); ctx.col_hull(o, parent, 26); bpy.data.objects.remove(o)
def put(ctx, item, node):
    """The thing itself on `node` (origin = middle of its footprint)."""
    mesh(ctx, item.m, item.name.replace(" ", "_"), node); colliders(ctx, item, node)
    if item.col: ctx.hs(node, {"prop": True, "mass": round(max(item.mass, 0.0005), 5), "mat": item.mat, "collider": item.col, "name": item.name, **item.hs})
    for k in item.kids: e = hl.empty(k.name, k.at, node); mesh(ctx, k.m, k.name + "_mesh", e); colliders(ctx, k, e); ctx.hs(e, k.joint)
    return node
def single(ctx, id, thing, seed=0, **p): root = ctx.root(id); return put(ctx, pb.make(thing, seed, **p), root)
def child(ctx, root, name, item, at=(0, 0, 0), rot=(0, 0, 0)): return put(ctx, item, hl.empty(name, at, root, rot))
