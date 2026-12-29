"""Drawing kit of the kd_* modules (cook/lanes/D/dress_kitchen.md): inside_parts.Kit plus one more picture sheet, and the bent paper of desk_common.

Cells: "kd_name" = my sheet (assets-src/generated/d_dress_kitchen/atlas.json, material kd_atlas), "name" = small_tools (dt_atlas), "@name" = any normal material.
My cells are also entered in the lists of the two helpers under their own names, so their functions take them. Not called *_common.py on purpose (that would rebuild the whole pack small)."""
import json, math
import bmesh
import numpy as np
import hl
import desk_common as dc
import inside_parts as ip
import st_common as st
from mathutils import Matrix

with open(f"{hl.ROOT}/assets-src/generated/d_dress_kitchen/atlas.json", encoding="utf-8") as _f: SHEET = json.load(_f)
with open(f"{hl.ROOT}/blender/assets/small/_data/kd_shapes.json", encoding="utf-8") as _f: SHAPES = json.load(_f)["shapes"]
_S = SHEET["size"]; _I = ip.sheet(); _K = _I["size"] / _S
for _n, _c in SHEET["cells"].items():
    dc.ATLAS[_n] = {"x": _c["x"] / _S, "y": _c["y"] / _S, "w": _c["w"] / _S, "h": _c["h"] / _S, "mm": _c["mm"]}
    _I["cells"][_n] = {"x": _c["x"] * _K, "y": _c["y"] * _K, "w": _c["w"] * _K, "h": _c["h"] * _K, "ppm": _c["ppm"] * _K}

class Kit(ip.Kit):
    def keep(self, o, cell, mode="fold", turn=False, scale=1.0, dens=None):
        mine = cell[:3] == "kd_"; super().keep(o, "$" + cell if mine else cell, mode, turn, scale, dens)
        if mine: o.data.materials[0] = self.ctx.mat("kd_atlas")
        return o
    def child(self, name, at=(0, 0, 0), rot=(0, 0, 0), seed=None): return Kit(self.ctx, hl.empty(name, at, self.root, rot), self.seed if seed is None else seed)
    def own(self, o, dens=0.8):
        """A finished object that already has its picture and its material."""
        st.bake(o); self._n += 1; self.parts.append(o); self.weights.append(dens * 1000); return o
    def page(self, w, h, top, back="kd_paper", edge=None, t=0.00022, fn=None, th=None, nx=10, ny=16, r=0.0, lines=False, angle=30, **kw):
        """Bent sheet of paper or card (desk_common.slab) with prints of my sheet: x right, y up the page, z out of the table."""
        return self.own(dc.slab(self.ctx, "page", w, h, top, back, edge or back, t=t, fn=fn, th=th, nx=nx, ny=ny, r=r, lines=lines, angle=angle, mat="kd_atlas", **kw))
    def shape(self, name):
        """A paper as it lies, from kd_shapes.json: its sheets with a front, a back and a rim, and one hull collider per panel between the folds. The same faces as mesh() in cook/lanes/D/dress_kitchen/paper.mjs."""
        for q in SHAPES[name]["parts"]:
            I, J = q["n"]; K = I * J; V = np.array(q["up"] + q["low"], float).reshape(-1, 3) / 1e5; uv = np.array(q["uv"], float).reshape(-1, 2); u, v = uv[:, 0], uv[:, 1]
            if q["map"] == "quarter": u, v = 1 - np.abs(2 * u - 1), 1 - np.abs(2 * v - 1)          # the picture is one corner of the mat, hem at its left and lower edge
            tu, tv = dc.cell(q["top"], u, v); bu, bv = dc.cell(q["back"], 1 - u, v); F, UV = [], []
            for j in range(J - 1):
                for i in range(I - 1):
                    n = [j * I + i, j * I + i + 1, (j + 1) * I + i + 1, (j + 1) * I + i]; F.append(n); UV += [(tu[a], tv[a]) for a in n]
                    n = n[::-1]; F.append([K + a for a in n]); UV += [(bu[a], bv[a]) for a in n]
            ring = [i for i in range(I - 1)] + [j * I + I - 1 for j in range(J - 1)] + [(J - 1) * I + i for i in range(I - 1, 0, -1)] + [j * I for j in range(J - 1, 0, -1)]; m = len(ring)
            for k, a in enumerate(ring):
                b = ring[(k + 1) % m]; F.append([K + a, K + b, b, a]); UV += [dc.cell(q["edge"], x, y) for x, y in ((k / m, 0.02), ((k + 1) / m, 0.02), ((k + 1) / m, 0.06), (k / m, 0.06))]
            self.own(dc.np_mesh("page", V, F, UV, self.ctx.mat("kd_atlas"), None, 24))
        for P in SHAPES[name]["hulls"]: self.hull(np.array(P, float).reshape(-1, 3) / 1e5)
    def hull(self, P):
        """Convex collider round some points (as Kit.col_of does it for parts)."""
        bm = bmesh.new(); vs = [bm.verts.new(tuple(float(x) for x in p)) for p in P]; bmesh.ops.convex_hull(bm, input=vs, use_existing_faces=False)
        for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); self._n += 1; o = hl.mesh_obj(f"col_h{self._n}_{self.root.name}", bm, None, self.root, smooth=False, uv=None)
        o.display_type = "WIRE"; o.hide_render = True; self.ctx.hs(o, {"collider": "hull"}); self.cols.append(o); return o
    def put(self, o, at=(0, 0, 0), rot=(0, 0, 0)):
        """Moves one finished part."""
        o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X")); o.data.update(); return o

def assembler(table):
    def build(ctx, kind=None, seed=0, **p):
        kind = kind or next(iter(table)); root = ctx.root(kind); table[kind](Kit(ctx, root, seed), **p); return root
    return build
