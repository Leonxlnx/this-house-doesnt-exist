"""Quart jar for what comes out of the pockets: 63 cents, two stones, a toy brick, a bus ticket, a shirt button. Lid lies beside it (no lid). Origin: middle of the footprint."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/laundry")
import laundry_mud_common as lm, kitchen_common as kc, appliances_common as ac
META = {"id": "pocket_jar", "size": [0.094, 0.094, 0.135], "room": "f1_laundry"}

# where everything came to rest: node cook/tools_b/laundry_mud_settle.mjs jar 3 (place in metres, quaternion w x y z)
REST = {"quarter_1": (0.00971, 0.00004, 0.00766, 0.2826, -0.0008, 0.0015, 0.9592), "penny_1": (-0.00424, 0.00786, 0.00886, 0.47, -0.0659, -0.0045, 0.8802), "quarter_2": (0.01908, -0.00522, 0.00942, 0.2833, -0.0005, 0.0019, 0.959), "dime": (-0.01406, 0.00603, 0.00922, -0.2441, -0.0565, 0.0402, 0.9673), "stone_1": (-0.01076, 0.01845, 0.01606, 0.9254, -0.3534, -0.0203, 0.1357), "penny_2": (-0.02543, -0.01106, 0.01066, 0.0172, 0.282, -0.9592, -0.0099), "penny_3": (-0.02883, -0.01219, 0.00929, 0.0045, -0.9992, -0.0352, 0.0171), "stone_2": (0.01039, 0.00761, 0.01549, -0.426, 0.0717, 0.1663, 0.8864), "button": (0.00314, -0.01246, 0.00963, 0.9705, 0.0817, -0.1128, -0.1968), "brick": (-0.01315, -0.00893, 0.011, 0.9865, 0.0753, 0.0407, 0.1399)}

def coin(ctx, r, t, mat):
    o = hl.lathe("coin", [(0, 0), (r * 0.86, 0), (r * 0.90, 0.0001), (r - 0.0002, 0.0001), (r, 0.0003), (r, t - 0.0003), (r - 0.0002, t - 0.0001), (r * 0.90, t - 0.0001), (r * 0.86, t), (0, t)], (0, 0, 0), ctx.mat(mat), None, 32)
    e = ac.skin(ctx, "coin", [ac.egg(r * 0.62, r * 0.86, z, 0, 0, 16, 2.2) for z in (t - 0.00005, t + 0.00018)], mat, cap0=False); return hl.join([o, e], "coin")

def build(ctx, seed=0):
    R = 0.0445; h = 0.132
    o = hl.lathe("jar", [(0, 0.0050), (0.0300, 0.0044), (0.0380, 0), (0.0415, 0.0008), (0.0440, 0.0045), (R, 0.0100), (R, 0.0980), (0.0425, 0.1080), (0.0370, 0.1160), (0.0350, 0.1200), (0.0362, 0.1215), (0.0350, 0.1230), (0.0362, 0.1245), (0.0350, 0.1260), (0.0345, 0.1310), (0.0330, h), (0.0315, 0.1310), (0.0315, 0.1200), (0.0340, 0.1140), (0.0392, 0.1060), (0.0412, 0.0970), (0.0412, 0.0110), (0.0390, 0.0080), (0, 0.0078)], (0, 0, 0), ctx.mat("glass_drink"), None, 56)
    def lay(p, name): p.location = (0, 0, 0); p.data.transform(lm.posed(*REST[name])); p.parent = o; return p
    q = "aluminium"; c = "copper"
    for name, r, t, m in (("quarter_1", 0.01213, 0.00175, q), ("quarter_2", 0.01213, 0.00175, q), ("dime", 0.00895, 0.00135, q), ("penny_1", 0.00953, 0.0015, c), ("penny_2", 0.00953, 0.0015, c), ("penny_3", 0.00953, 0.0015, c)): lay(coin(ctx, r, t, m), name)
    for i, k in enumerate((1.0, 0.8)): p = hl.sphere("stone", 0.0110 * k, (0, 0, 0), ctx.mat("k_stoneware_raw" if i else "concrete"), None, 18, (1.25, 0.9, 0.62)); hl.displace(p, 0.0014, 60, 3 + i); lay(p, f"stone_{i + 1}")
    b = ac.one([hl.box("brick", (0.0158, 0.0318, 0.0096), (0, 0, 0.0048), ctx.mat("k_silicone_red"), None, 0.0003)] + [hl.cyl("brick", 0.0024, 0.0017, (sx * 0.0040, (k - 1.5) * 0.0080, 0.0096), ctx.mat("k_silicone_red"), None, 0.0002, 16) for sx in (-1, 1) for k in range(4)], "brick"); lay(b, "brick")
    lay(hl.lathe("button", [(0.0010, 0), (0.0056, 0), (0.0062, 0.0008), (0.0060, 0.0018), (0.0046, 0.0022), (0.0040, 0.0015), (0.0010, 0.0015), (0.0010, 0)], (0, 0, 0), ctx.mat("porcelain_white"), None, 24), "button")
    # ticket stands along the glass, bent by it
    w, hh = lm.ATLAS["bus_ticket"]["size"]; r = 0.0400; k = ctx.mat("paper_white")
    lm.bent(ctx, "ticket", "bus_ticket", w, hh, lambda x, zz: (r * math.sin(x / r + 0.5), -r * math.cos(x / r + 0.5) + 0.10 * zz * 0.2, 0.0120 + zz), o, nx=12, ny=4); lm.flip(lm.bent(ctx, "ticket_back", "bus_ticket", w, hh, lambda x, zz: ((r - 0.0003) * math.sin(x / r + 0.5), -(r - 0.0003) * math.cos(x / r + 0.5) + 0.10 * zz * 0.2, 0.0120 + zz), o, nx=12, ny=4, mat="paper_white"))
    kc.prop(ctx, o, 0.46, "glass", "jar with things from pockets", breakable=True, part="jar"); return o
