"""Shared code of the part life_study_office (ls_*.py). One material "ls_sheet": the picture assets-src/generated/d_life_study_office/col.png with all prints and
their plain parts (cells in atlas.json there, drawn by make.mjs). Metres, Z up, the side one reads looks to +Z when it lies and to -Y when it hangs.

The kit is the one of the desk things and of the office (desk_common.py, office_common.Kit), loaded a second time so that it uses this picture.
Loose things of ls_*.py rest at z = 0 of their own: whoever places them adds the 0.5 mm air (small/README). ls_tea, ls_things: see there."""
import importlib.util, json, math, os, random, sys
import bpy  # noqa: F401
import numpy as np
from mathutils import Matrix, Vector
import hl

RAD = math.radians
HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); PACKS = os.path.dirname(HERE)
for _p in (HERE, PACKS + "/living", PACKS + "/office"):
    if _p not in sys.path: sys.path.append(_p)

def _own(name, file):
    sp = importlib.util.spec_from_file_location(name, f"{PACKS}/{file}.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

_GEN = f"{hl.ROOT}/assets-src/generated/d_life_study_office"
MAT = "ls_sheet"; ATLAS = json.load(open(f"{_GEN}/atlas.json", encoding="utf-8"))
# second picture, col2.png of make2.mjs (map, circle of fifths, recital card, note cards, licence, labels). Its cells are in the same table; slab() and paint() take the right material by the name of the cell
MAT2 = "ls_sheet2"; ATLAS2 = json.load(open(f"{_GEN}/atlas2.json", encoding="utf-8")); assert not set(ATLAS) & set(ATLAS2); ATLAS.update(ATLAS2); TWIN = {"paper": "paper2", "paper_edge": "edge2", "tape": "tape2"}
dk = _own("ls_desk_kit", "small/desk_common"); dk.ATLAS, dk.PX, dk.MAT = ATLAS, 1 / 2048, MAT
def use(ctx, o, mat=MAT): o.data.materials.clear(); o.data.materials.append(ctx.mat(mat)); return o
dk.use = use                                                                       # the kit's own default was bound to the desk atlas
def paint(ctx, o, name, mask=None, seed=0):
    r = dk.paint(ctx, o, name, mask, seed)
    if name in ATLAS2: use(ctx, o, MAT2)
    return r
lay, wrap, join, move, prop, rest, np_mesh, bend, limp, dogear, child, cell, noise2 = dk.lay, dk.wrap, dk.join, dk.move, dk.prop, dk.rest, dk.np_mesh, dk.bend, dk.limp, dk.dogear, dk.child, dk.cell, dk.noise2
reading, size_of, PAPER = dk.reading, dk.size_of, dk.PAPER

_np = dk.np_mesh
def _twin(name, verts, faces, uvs, mat=None, parent=None, angle=40):
    """np_mesh for a slab: every four-cornered face of the upper side and the one below it are cut along the SAME diagonal. Left to the exporter they were cut crosswise, and where a sheet curls up
    the lower side came through the print (seen 26 Dec: title block of the plan, practice table, lesson pad, label of the song book)."""
    n = len(verts) // 2; F, U, c = [], [], 0
    for f in faces:
        u = uvs[c:c + len(f)]; c += len(f); cuts = ((0, 1, 2), (0, 2, 3)) if len(f) == 4 and max(f) < n else ((0, 1, 3), (1, 2, 3)) if len(f) == 4 and min(f) >= n else (range(len(f)),)
        for t in cuts: F.append([f[i] for i in t]); U += [u[i] for i in t]
    return _np(name, verts, F, U, mat, parent, angle)

def slab(ctx, name, w, h, top, bottom="paper", edge="paper_edge", **kw):
    two = top in ATLAS2; bottom, edge = [TWIN.get(q, q) if two else q for q in (bottom, edge)]; assert two == (bottom in ATLAS2) == (edge in ATLAS2), (top, bottom, edge); dk.np_mesh = _twin
    try: return dk.slab(ctx, name, w, h, top, bottom, edge, mat=MAT2 if two else MAT, **kw)
    finally: dk.np_mesh = _np

import office_common as _oc  # noqa: E402

def surface(ctx, o, m, seed=0):
    """m: word of this picture or the name of a material."""
    if m in ATLAS: return paint(ctx, o, m, seed=seed)
    o.data.materials.clear(); o.data.materials.append(ctx.mat(m)); return o

class Kit(_oc.Kit):
    """Collects parts, one word per surface: k.box(a, b, "ply"), k.cyl(r, h, at, "steel_blued"), k.done(name, parent). See office_common.Kit."""
    def add(k, o, m=None):
        k.n += 1
        if m: surface(k.ctx, o, m, k.seed + k.n)
        k.P.append(o); return o
    def print(k, *a, **kw): raise NotImplementedError("use lay() on a box")
    def done(k, name, parent=None, at=(0, 0, 0), rot=(0, 0, 0), pivot=(0, 0, 0)):
        P, k.P = k.P, []; return join(P, name, parent, at, rot, pivot)

def scale_uv(o, f):
    """Texture metres times f (things that are smaller than the wood they are cut from)."""
    l = o.data.uv_layers[0].data; a = np.empty(len(l) * 2, np.float32); l.foreach_get("uv", a); l.foreach_set("uv", a * f); return o
