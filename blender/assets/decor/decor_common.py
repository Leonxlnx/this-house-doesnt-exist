"""Shared helpers of the decor pack (lane C, topic decor). Units metres, Z up, front faces -Y.

Everything of living_common and small_home_common is available through `from decor_common import *`: join_at, softbox, loft, sheet, web, pose, bend, creases, noise ...
K(ctx, seed) is the Kit of small_home_common with three more picture sheets (cook/lanes/C_tools/decor_art.mjs, names in atlas_decor_common.py):
    k.art(o, "pears")          a picture of the sheets art, paper or rug on the faces that look to -Y (same arguments as Kit.pic)
    k.chip(o, "teal")          a plain colour of the paper sheet; k.c(o, "navy") is one of the 72 colours of shm_print
    k.tile(o, "wa_teal", ...)  see art; washi strips
Plain wood, metal and cloth keep their own materials: k.m("liv_oak")."""
import os, sys
import hl
for _d in ("living", "small"):
    _p = f"{hl.ROOT}/blender/assets/{_d}"
    if _p not in sys.path: sys.path.append(_p)
import small_home_common as _s
from small_home_common import *  # noqa: F401,F403
from living_common import block, board_top, box_cushion, densify, leg, plump, simulated as _simulated, turned, welt, wood_sweep  # noqa: F401
from atlas_decor_common import R as CELL
import living_common as _lc
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_data")
for _n, _q in CELL.items():                          # Kit.pic and Kit.c look names up in this table: mine start with "d."
    _s.RECT[("c_d." + _n[2:]) if _n.startswith("c_") else "d." + _n] = _q[1:5]

def aspect(name): q = CELL[name]; return q[5] / q[6]

def simulated(name, make, mat, parent=None, at=(0, 0, 0), rot=(0, 0, 0), version=1, stand_in=None):
    """Cloth simulation with a cache in decor/_data/<name>.npz (as living_common.simulated). While there is no cache and DECOR_SIM is not set, stand_in() gives the shape by hand:
    render `DECOR_SIM=1 node tools/bl.mjs blender/preview.py -- --asset decor/<id>` once and the simulated one is used from then on."""
    if stand_in and not os.path.exists(os.path.join(DATA, name + ".npz")) and not os.environ.get("DECOR_SIM"):
        o = stand_in(); o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.location = at; o.rotation_euler = [RAD(a) for a in rot]; return o
    keep, _lc.DATA = _lc.DATA, DATA
    try: return _simulated(name, make, mat, parent, at, rot, version)
    finally: _lc.DATA = keep

class K(_s.Kit):
    def _with(self, mat, fn):
        keep, self.sheet = self.sheet, self.ctx.mat(mat)
        try: return fn()
        finally: self.sheet = keep
    def art(self, o, name, *a, **kw): return self._with("decor_" + CELL[name][0], lambda: self.pic(o, "d." + name, *a, **kw))
    def chip(self, o, name, faces=None): return self._with("decor_paper", lambda: self.c(o, "d." + name, faces))
    def round(self, o, name, z0, z1, **kw): return self._with("decor_" + CELL[name][0], lambda: self.wrap(o, "d." + name, z0, z1, **kw))
    def plain(self, o, name):
        """Colour by name: a chip of my sheet if there is one, else of shm_print, else a material."""
        if "c_" + name in CELL: return self.chip(o, name)
        if "c_" + name in _s.RECT: return self.c(o, name)
        o.data.materials.clear(); o.data.materials.append(self.ctx.mat(name)); return o

def tri(name, V, F, mat=None, angle=40):
    """Small closed part from vertices and faces, UVs in metres from the side it shows most."""
    V = np.asarray(V, float); UV = []
    for f in F:
        p = V[list(f)]; n = np.abs(np.cross(p[1] - p[0], p[2] - p[0])); a, b = [(1, 2), (0, 2), (0, 1)][int(np.argmax(n))]; UV += [(q[a], q[b]) for q in p]
    return np_mesh(name, V, F, UV, mat, None, angle=angle)

def lift(o, dx=0.0, dy=0.0, dz=0.0): c = coords(o); return set_coords(o, c + [dx, dy, dz], False)

def spin(o, rot=(0, 0, 0), at=(0, 0, 0), pivot=(0, 0, 0)):
    """Turns a finished mesh about a point (degrees x, y, z in this order), then moves it."""
    bake(o); p = Vector(pivot); o.data.transform(Matrix.Translation(p + Vector(at)) @ Matrix.Rotation(RAD(rot[2]), 4, "Z") @ Matrix.Rotation(RAD(rot[1]), 4, "Y") @ Matrix.Rotation(RAD(rot[0]), 4, "X") @ Matrix.Translation(-p)); o.data.update(); return o

def low(root):
    """Lowest and highest point of the visible meshes below root (metres in the frame of root)."""
    hl.update(); inv = hl.world(root).inverted(); z = [(inv @ hl.world(o) @ Vector(c)).z for o in hl.walk(root) if o.type == "MESH" and not o.name.startswith("col_") for c in o.bound_box]; return min(z), max(z)
