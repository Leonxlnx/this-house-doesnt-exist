"""Small things of the ground services. build(ctx, kind="head" | "valve_box" | "meter_lid" | "cleanout", seed). Origin: ground, centre; they sit flush with the lawn."""
import math
import numpy as np
import site_common as S
META = {"id": "irrigation", "size": [0.3, 0.45, 0.02], "room": "ext_yard"}

def build(ctx, kind="head", seed=0):
    import hl
    root = ctx.root("irrigation"); M = S.Mesh(); D = "site_plastic_dark"
    if kind == "head":                       # pop-up head, pushed in, grass clippings round it
        M.lathe([(0.030, -0.05), (0.030, 0.004), (0.028, 0.0065), (0.0215, 0.0070), (0.0205, 0.0045), (0.0125, 0.0045), (0.0120, 0.0062), (0.0105, 0.0072), (0.0, 0.0072)], D, 18, sharp=38); M.box((0.011, 0.0022, 0.002), (0, 0, 0.0070), "site_crack", 0.0004); M.box((0.004, 0.004, 0.0012), (0.0075, 0.0, 0.0072), "site_digit", 0.0004)
        for k in range(10): a = k * S.TAU / 10; M.box((0.0022, 0.0035, 0.004), (0.0292 * math.cos(a), 0.0292 * math.sin(a), 0.0005), D, 0, M=None, seed=k)
        M.sheet(np.linspace(-0.055, 0.055, 5), np.linspace(-0.055, 0.055, 5), lambda x, y: 0.0025 - 0.02 * np.clip((np.hypot(x, y) - 0.03) / 0.03, 0, 1), "site_soil")
    elif kind == "valve_box":                # green lid of the irrigation valves, two fingers holes, a bolt
        g = "site_box_green"; M.prism(S.rounded(0.43, 0.30, 0.055, 5), -0.10, 0.010, g, bev=0.004, sharp=45); M.prism(S.rounded(0.392, 0.262, 0.042, 5), 0.0102, 0.0150, g, bev=0.0025, sharp=45)
        for i in range(-5, 6):
            for j in range(-3, 4):
                if abs(i) <= 3 and abs(j) <= 1 or abs(i) == 5 and abs(j) == 3: continue
                M.box((0.018, 0.018, 0.0016), (i * 0.034, j * 0.034, 0.0155), g, 0.0006, seed=1)
        M.nut((0.168, -0.0, 0.0150), 0.0085, 0.005, "site_steel", 5); [M.box((0.050, 0.016, 0.0010), (0, s * 0.112, 0.0152), "site_crack", 0.0) for s in (-1, 1)]; hl.text("vb", "IRRIGATION", 0.028, 0.0016, (0, 0, 0.0153), ctx.mat(g), root, rot=(0, 0, 0))
    elif kind == "meter_lid":                # cast lid of the water meter in the planting strip
        M.lathe([(0.165, -0.08), (0.165, 0.007), (0.162, 0.010), (0.150, 0.0105), (0.148, 0.008), (0.146, 0.0035)], "site_iron", 48, sharp=35); M.lathe([(0.1445, 0.002), (0.1445, 0.0080), (0.141, 0.0098), (0.0, 0.0098)], "site_iron", 48, sharp=35)
        for r in (0.128, 0.062): M.lathe([(r - 0.003, 0.0095), (r - 0.002, 0.0118), (r + 0.002, 0.0118), (r + 0.003, 0.0095)][::-1], "site_iron_worn", 48, sharp=50)
        for k in range(24): a = k * S.TAU / 24; M.box((0.015, 0.0035, 0.0022), (0, 0, 0), "site_iron_worn", 0.0007, M=S.move((0.045 * math.cos(a), 0.045 * math.sin(a), 0.0105), rz=math.degrees(a)), seed=k)
        for q, ch in enumerate("WATER METER"): a = math.pi / 2 + (5 - q) * 0.27; hl.text(f"wm{q}", ch, 0.027, 0.0022, (0.094 * math.cos(a), 0.094 * math.sin(a), 0.0107), ctx.mat("site_iron_worn"), root, rot=(0, 0, math.degrees(a) - 90)) if ch != " " else None
    else:                                    # sewer cleanout: white cap in the lawn beside the walk
        M.lathe([(0.060, -0.06), (0.060, 0.006), (0.057, 0.0095), (0.0, 0.0095)], "plastic_white", 36, sharp=38); M.box((0.030, 0.030, 0.016), (0, 0, 0.0170), "plastic_white", 0.003, seed=1, round_=True)
    flat = lambda w, h, z, cell, box, **k: M.patch(np.stack([*np.meshgrid(np.linspace(-w / 2, w / 2, 3), np.linspace(-h / 2, h / 2, 3), indexing="ij"), np.full((3, 3), z)], 2), cell, box=box, **k)      # dust, clippings and rust on top
    if kind == "valve_box": flat(0.39, 0.26, 0.0174, 1, (0.05, 0.95, 0.03, 0.66))
    elif kind == "meter_lid": M.wrap([(0.1405, 0.0104), (0.07, 0.0104), (0.001, 0.0104)], 3, (0, 360), n=49, uv=None, box=(0.02, 0.98, 0.10, 0.62))
    elif kind == "cleanout": M.wrap([(0.0565, 0.0098), (0.022, 0.0098)], 1, (0, 360), n=33, box=(0, 1, 0.02, 0.50))
    S.obj(ctx, M, kind, root); size = {"head": (0.06, 0.06, 0.02), "valve_box": (0.42, 0.29, 0.04), "meter_lid": (0.30, 0.30, 0.04), "cleanout": (0.11, 0.11, 0.03)}[kind]; S.col(ctx, root, size, (0, 0, {"head": -0.004, "valve_box": -0.005, "meter_lid": -0.010, "cleanout": -0.004}[kind]), mat="metal" if kind == "meter_lid" else "plastic"); return root
