"""Wireless game controller, lies on its grips and triggers, the player side towards -Y. n = 0 white, 1 black, 2 blue. All moulded parts in one mesh."""
import bpy, math
import hl
from mathutils.bvhtree import BVHTree
from desk_common import join, lay, move, paint, pick, prop, rest, use
from desk_device import patch
META = {"id": "gamepad", "size": [0.153, 0.104, 0.060], "room": "f1_living"}

def body(ctx, sw):
    """Moulded shell: a union of soft balls and grips, remeshed, smoothed and thinned out."""
    def ball(x, y, z, a, b, c, rot=(0, 0, 0)): o = hl.sphere("b", 1, n=24); o.data.transform(hl.Matrix.Translation((x, y, z)) @ hl.Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ hl.Matrix.Rotation(math.radians(rot[0]), 4, "X") @ hl.Matrix.Diagonal((a, b, c, 1))); return o
    P = [ball(0, 0.012, 0.0370, 0.062, 0.0330, 0.0170), ball(0, 0.020, 0.0360, 0.050, 0.0280, 0.0170), ball(0, -0.0020, 0.0370, 0.047, 0.0270, 0.0140)]
    for s in (-1, 1):
        P += [ball(s * 0.0430, 0.0150, 0.0370, 0.0330, 0.0345, 0.0185)]; path = hl.catmull([(s * 0.0460, 0.0140, 0.0350), (s * 0.0530, -0.0060, 0.0315), (s * 0.0580, -0.0240, 0.0245), (s * 0.0600, -0.0380, 0.0175), (s * 0.0600, -0.0440, 0.0150)], 4)
        P.append(hl.sweep("grip", path, hl.circle(1, 16, 0.92), scale=[0.0225 - 0.0100 * (i / 16) ** 1.2 for i in range(17)]))
    o = hl.join(P, "body"); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = 0.0016; m = o.modifiers.new("s", "SMOOTH"); m.factor = 0.5; m.iterations = 16; hl.apply_mods(o)
    for v in o.data.vertices:                                                   # the face of a controller is nearly flat, the back is hollow between the grips
        z = v.co.z; v.co.z = 0.0490 + (z - 0.0490) * 0.45 if z > 0.0490 else z
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, 2000 / hl.tris(o)); hl.apply_mods(o); o.data.shade_smooth(); hl.weighted(o); return paint(ctx, o, sw)

def build(ctx, seed=0, n=0):
    root = ctx.root("gamepad"); n %= 3; sw = ["p_offwhite", "p_soft", "p_blue"][n]; key = ["p_soft", "p_black", "p_white"][n]; b = body(ctx, sw); hl.update(); T = BVHTree.FromPolygons([v.co.copy() for v in b.data.vertices], [list(p.vertices) for p in b.data.polygons]); P = [b]
    def top(x, y): h = T.ray_cast(hl.Vector((x, y, 0.2)), hl.Vector((0, 0, -1))); return h[0].z if h[0] else 0.049
    for x, y, tip in ((-0.0410, 0.0230, (-4, 3)), (0.0215, -0.0030, (2, -3))):
        z = top(x, y); d = hl.lathe("dish", [(0.0128, -0.0010), (0.0130, 0.0004), (0.0122, 0.0010), (0.0108, 0.0004), (0.0098, -0.0002), (0, -0.0002)][::1], (x, y, z), n=24); P.append(paint(ctx, d, "p_black")); s = hl.lathe("stick", [(0.0052, -0.001), (0.0046, 0.0060), (0.0062, 0.0074), (0.0088, 0.0084), (0.0092, 0.0096), (0.0088, 0.0106), (0.0074, 0.0106), (0.0062, 0.0098), (0, 0.0092)], n=18); paint(ctx, s, "rubber_black"); move(s, (x, y, z), (tip[0], tip[1], 0)); P.append(s)
    x, y = -0.0215, -0.0030; z = top(x, y); P.append(paint(ctx, hl.lathe("plate", [(0.0132, -0.0014), (0.0134, 0.0003), (0.0126, 0.0008), (0, 0.0001)], (x, y, z), n=28), "p_black" if n != 1 else "p_soft")); c = 0.0040; a = 0.0112; cross = [(-c, -a), (c, -a), (c, -c), (a, -c), (a, c), (c, c), (c, a), (-c, a), (-c, c), (-a, c), (-a, -c), (-c, -c)]; P.append(paint(ctx, hl.extrude("cross", cross, 0.0042, (x, y, z - 0.0006), None, None, 0.0009, 2), key))
    for i, (dx, dy) in enumerate(((0, 1), (0, -1), (-1, 0), (1, 0))):
        x, y = 0.0425 + dx * 0.0112, 0.0225 + dy * 0.0112; z = top(x, y); k = hl.lathe("face_key", [(0.0052, -0.0020), (0.0052, 0.0022), (0.0046, 0.0032), (0.0034, 0.0037), (0, 0.0039)], (0, 0, 0), n=18); paint(ctx, k, "p_black"); q = i; w = 0.0480; lay(ctx, k, "pad_marks", "z", (-0.0060 - 0.012 * q, -0.0060, 0.0420 - 0.012 * q, 0.0060), dot=0.75); move(k, (x, y, z)); P.append(k)
    z = top(0, 0.0330); P.append(paint(ctx, hl.lathe("home", [(0.0068, -0.0010), (0.0068, 0.0007), (0.0060, 0.0013), (0, 0.0016)], (0, 0.0330, z), n=22), "m_nickel")); P += [patch(ctx, "small", 0.0062, 0.0030, 0.0014, (sx * 0.0115, 0.0195, top(sx * 0.0115, 0.0195) - 0.0003), key, 0.0014, 3, "z", 0.0004) for sx in (-1, 1)]; P.append(patch(ctx, "share", 0.0052, 0.0034, 0.0015, (0, 0.0120, top(0, 0.012) - 0.0003), key, 0.0011, 3, "z", 0.0003))
    for s in (-1, 1):
        bp = hl.catmull([(s * 0.0190, 0.0445, 0.0430), (s * 0.0400, 0.0450, 0.0440), (s * 0.0620, 0.0370, 0.0420), (s * 0.0715, 0.0250, 0.0395)], 4); o = hl.sweep("bumper", bp, hl.rounded_rect(0.0105, 0.0088, 0.0036, 2), scale=[0.7 + 0.3 * math.sin(math.pi * i / 12) ** 0.6 for i in range(13)]); P.append(paint(ctx, o, key if n != 2 else "p_navy"))
        tr = hl.extrude("trigger", hl.catmull([(0.0300, 0.0360), (0.0440, 0.0350), (0.0520, 0.0270), (0.0560, 0.0140), (0.0500, 0.0130), (0.0420, 0.0210), (0.0320, 0.0230)], 3, closed=True), 0.0255, (0, 0, 0), None, None, 0.0040, 2, plane="yz"); move(tr, (s * 0.0460 - 0.01275, 0, 0), (0, 0, 0)); P.append(paint(ctx, tr, key if n != 2 else "p_navy"))
    P.append(patch(ctx, "port", 0.0100, 0.0040, 0.0018, (0, 0.0462, 0.0350), "p_black", 0.0010, 3, "y")); o = join(P, "gamepad"); rest(o); o.parent = root; co = [tuple(v.co) for v in o.data.vertices]
    for name, take in (("mid", lambda x, y, z: abs(x) < 0.052 and y > -0.016 and 0.018 < z < 0.052), ("left", lambda x, y, z: x < -0.036 and y < 0.010), ("right", lambda x, y, z: x > 0.036 and y < 0.010), ("trigger_l", lambda x, y, z: x < -0.030 and y > 0.008 and z < 0.050), ("trigger_r", lambda x, y, z: x > 0.030 and y > 0.008 and z < 0.050)):
        me = bpy.data.meshes.new(name); me.from_pydata([p for p in co if take(*p)], [], []); t = bpy.data.objects.new(name, me); hl.link(t, root); hl.update(); ctx.col_hull(t, root, 28); hl.delete(t)
    return prop(ctx, root, 0.278, "plastic", "game controller")
