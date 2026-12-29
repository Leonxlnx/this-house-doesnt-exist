"""Used dish sponge, 108 x 68 x 26 mm: yellow cellulose, pressed corners, green scouring side worn thin at one end. Loose thing. Origin: middle of its lower long edge face, stands on edge, scouring side to -Y."""
import sys, math, bmesh, hl
from mathutils import Vector, noise
sys.path.insert(0, hl.ROOT + "/blender/assets/kitchen")
import kitchen_common as kc
sys.path.append(hl.ROOT + "/blender/assets/living")
import lean
META = {"id": "sink_sponge", "size": [0.108, 0.026, 0.068], "room": "f1_kitchen"}

def slab(ctx, name, w, h, t, r, mat, seed, y0, parent, amp):
    """Rounded block, wavy and slightly squeezed, with UVs in metres."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, t, h), verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=3, profile=0.5, affect="EDGES", clamp_overlap=True)
    long = [e for e in bm.edges if e.calc_length() > 0.012]; bmesh.ops.subdivide_edges(bm, edges=long, cuts=7, use_grid_fill=True); o = Vector((seed * 3.1, 0, 0))
    for v in bm.verts:
        p = v.co.copy(); u = p.x / w; k = 1 - 0.10 * math.exp(-((abs(u) - 0.5) / 0.10) ** 2)          # ends are thinner from squeezing
        v.co = Vector((p.x, p.y * k + y0 + 0.0022 * math.sin(u * 2.6 + 0.4) + noise.noise(p * 28 + o) * amp, p.z + noise.noise(p * 24 + o * 2) * amp * 0.9 + 0.0010 * math.cos(u * 3.0)))
    return hl.mesh_obj(name, bm, ctx.mat(mat), parent, uv="box", grain="x", angle=math.radians(80))

@lean.on
def build(ctx, seed=0):
    root = slab(ctx, "sponge", 0.108, 0.068, 0.0195, 0.0035, "surfaces_sponge", 1 + seed, 0.0030, None, 0.0011); s = slab(ctx, "scourer", 0.1075, 0.0675, 0.0065, 0.0016, "surfaces_scourer", 1 + seed, -0.0098, None, 0.0011)
    o = hl.join([root, s], "sink_sponge"); lo = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices: v.co.z -= lo
    kc.prop(ctx, o, 0.022, "foam", "sponge", "box"); return o
