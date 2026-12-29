"""Wrist watch that shows the time (gadget_desk: parts hour, minute, second). kind = analog (n = 0 cream dial and leather, 1 navy dial and steel) or smart (screen, gadget_screen).
state = flat (strap open, dial up, 12 towards +Y) or closed (buckled, lies on its side, dial towards -Y)."""
import math
import numpy as np
import hl
from desk_common import join, lay, move, paint, prop, rest, slab
from desk_device import patch, screen, shell, edge
META = {"id": "watch", "size": [0.042, 0.232, 0.0125], "room": "f2_bedroom"}

def build(ctx, seed=0, kind="analog", n=0, state="flat"):
    root = ctx.root("watch"); n %= 2; smart = kind == "smart"; body = hl.empty("body", (0, 0, 0), root); zc = 0.0024; P = []; metal = "m_aludark" if smart else ["m_gold", "m_steel"][n]; steel = not smart and n == 1; sw = "p_black" if smart else "tan_leather"; top = 0.0
    if smart: P.append(shell(ctx, "case", 0.0380, 0.0440, 0.0105, edge(zc - 0.0010, zc + 0.0092, 0.0030, 0.0030), metal, {-2: "p_blackgloss"}, 5)); top = zc + 0.0092; P.append(patch(ctx, "crown", 0.0068, 0.0068, 0.0033, (0.0188, 0.0080, zc + 0.0042), metal, 0.0014, 5, "x", 0.0004)); P.append(patch(ctx, "side", 0.0110, 0.0030, 0.0014, (0.0189, -0.0080, zc + 0.0042), metal, 0.0004, 3, "x", 0.0001))
    else:
        R = 0.0200; c = hl.lathe("case", [(0, zc - 0.0010), (R - 0.0040, zc - 0.0010), (R - 0.0010, zc), (R, zc + 0.0016), (R, zc + 0.0050), (R - 0.0006, zc + 0.0062), (R - 0.0022, zc + 0.0072), (R - 0.0028, zc + 0.0070), (R - 0.0031, zc + 0.0056), (0, zc + 0.0056)], n=44); paint(ctx, c, metal); d = hl.cyl("dial", R - 0.0031, 0.0002, (0, 0, zc + 0.0056), None, None, 0, 40); paint(ctx, d, "p_black"); lay(ctx, d, f"dial_{n}", "z", (-R + 0.0031, -R + 0.0031, R - 0.0031, R - 0.0031), dot=0.9); P += [c, d]; cr = hl.lathe("crown", [(0.0020, 0)] + [(0.0029 - 0.0002 * (i % 2), 0.0004 + i * 0.0005) for i in range(6)] + [(0.0022, 0.0036), (0, 0.0037)], (R - 0.0004, 0, zc + 0.0034), n=12, axis="x"); P.append(paint(ctx, cr, metal))
        for sx in (-1, 1):
            for sy in (-1, 1): l = hl.sweep("lug", hl.catmull([(sx * 0.0116, sy * 0.0140, zc + 0.0030), (sx * 0.0118, sy * 0.0200, zc + 0.0026), (sx * 0.0116, sy * 0.0240, zc + 0.0002)], 3), hl.rounded_rect(0.0032, 0.0038, 0.0010, 2)); P.append(paint(ctx, l, metal))
    ha = 0.0220 if not smart else 0.0210; w0 = 0.0192 if not smart else 0.0220
    def strap(L, y0, sgn, w1, t):
        """Strap half from the case outwards, drawn as a slab along y that takes the curve f."""
        f = curve(sgn, y0, L); return slab(ctx, "strap", w0, L, sw if not steel else metal, sw if not steel else metal, sw if not steel else metal, t, lambda x, y: (x * (1 + (w1 / w0 - 1) * np.clip((y + L / 2) / L, 0, 1)) * (1 if sgn > 0 or steel else np.sqrt(np.clip(1 - 0.80 * np.clip((y - L / 2 + 0.008) / 0.008, 0, 1) ** 2.4, 0, 1))), *f(y + L / 2)), nx=2, ny=30)
    A, B = 0.0285, 0.0225                                                        # closed: half axes of the loop, behind the dial
    def curve(sgn, y0, L):
        if state == "flat": return lambda s: (sgn * (y0 + s), 0.0002 + (zc + 0.0008) * np.exp(-s / 0.008) + 0.0010 * np.sin(s * 40 + sgn) ** 2)
        def f(s):
            t = np.linspace(0, 1.12 * math.pi, 300); py = A * np.sin(t * 1.0) * 1.0 + y0 * (1 - t / math.pi) * 0.25; pz = zc - B + B * np.cos(t); py = np.where(t < 0.3, np.maximum(py, y0 * 0.25 + A * np.sin(t)), py); d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(py), np.diff(pz)))]); q = np.clip(s / L, 0, 1) * d[-1] * (0.985 if sgn > 0 else 0.93); return sgn * np.interp(q, d, py), np.interp(q, d, pz) - (0.0012 if sgn < 0 else 0)
        return f
    t = 0.0024 if not steel else 0.0030; a, b = (0.078, 0.112) if not steel else (0.080, 0.080)
    if state == "flat":
        up, dn = strap(a, ha, 1, 0.0165, t), strap(b, ha, -1, 0.0165, t); P += [up, dn]
        if steel: P += [patch(ctx, "joint", 0.0200 - 0.0030 * i / 9, 0.0007, 0, (0, s * (ha + 0.0060 + i * 0.0079), 0.0036 + 0.0008 * (i < 1)), "m_steel_dark", 0.0004) for s in (-1, 1) for i in range(9)]; P.append(patch(ctx, "clasp", 0.0180, 0.0280, 0.002, (0, ha + 0.0800, 0.0002), metal, 0.0046, 2, "z", 0.0008))
        else:
            P += [patch(ctx, "hole", 0.0018, 0.0026, 0.0008, (0, -(ha + 0.0480 + i * 0.0070), 0.0028 + 0.0008), "p_black", 0.0002) for i in range(6)]; e = ha + a; bk = hl.sweep("buckle", hl.fillet_path([(-0.0105, e - 0.0020, 0.0030), (-0.0105, e + 0.0080, 0.0042), (0.0105, e + 0.0080, 0.0042), (0.0105, e - 0.0020, 0.0030)], 0.003, 3), hl.circle(0.0010, 7)); pin = hl.tube("pin", [(0, e - 0.0020, 0.0040), (0, e + 0.0086, 0.0054)], 0.0008, n=6); lo = hl.sweep("keeper", hl.catmull([(-0.0098, 0, 0.0002), (0.0098, 0, 0.0002), (0.0098, 0, 0.0046), (-0.0098, 0, 0.0046)], 2, closed=True), hl.rounded_rect(0.0052, 0.0010, 0.0003, 1), closed=True); move(lo, (0, e - 0.0120, 0)); P += [paint(ctx, bk, metal), paint(ctx, pin, metal), paint(ctx, lo, sw)]
    else: P += [strap(0.098, ha, 1, 0.0175, t), strap(0.092, ha, -1, 0.0175, t)]
    o = join(P, "watch", body); hl.update(); ps = [v.co for v in o.data.vertices]; low = min(p.z for p in ps)
    if smart: screen(ctx, body, 0.0325, 0.0385, 0.0080, (0, 0, top), (0, 0, 0), 0.0004)
    else:
        z = zc + 0.0058
        for part, L, w, dz, c in (("hour", 0.0088, 0.0014, 0.0003, ["p_black", "p_white"][n]), ("minute", 0.0134, 0.0010, 0.0006, ["p_black", "p_white"][n]), ("second", 0.0140, 0.0003, 0.0009, "p_red" if n == 0 else "p_orange")):
            q = hl.extrude(part, [(-w / 2, -0.0024), (w / 2, -0.0024), (w * 0.42, L * 0.8), (0, L), (-w * 0.42, L * 0.8)], 0.00018, (0, 0, 0), None, None, 0); paint(ctx, q, c); h = hl.cyl("hub", 0.0010, 0.0002, (0, 0, 0), None, None, 0, 10); paint(ctx, h, c); q = join([q, h], part, body, (0, 0, z + dz), (0, 0, {"hour": -304, "minute": -48, "second": -210}[part])); ctx.hs(q, {"part": part})
        g = hl.lathe("glass", [(0.0169, zc + 0.0070), (0.0140, zc + 0.0077), (0.0080, zc + 0.0081), (0, zc + 0.0082)], n=30); g.data.materials.append(ctx.mat("glass_thin")); hl.uv_box(g); g.parent = body
    H = (zc + 0.0082) if not smart else top
    if state == "flat": body.location = (0, 0.017, max(0, -low)); ctx.col(root, (0.040, 0.044, H), (0, 0.017, H / 2)); ctx.col(root, (0.0190, 0.080, 0.0036), (0, 0.017 + 0.062, 0.0019)); ctx.col(root, (0.0185, 0.112, 0.0036), (0, 0.017 - 0.078, 0.0019))
    else:                                                                        # on its side it leans: the crown side of the case and the lower edge of the strap touch the table
        z0 = max(max(p.x for p in ps), 0.0200); low = z0 - 0.0085; a = math.atan2(low, 0.043); lean = hl.Matrix.Translation((0, 0, -0.021 * math.sin(a))) @ hl.Matrix.Rotation(-a, 4, "X")
        m = lean @ hl.Matrix.Translation((0, -0.022, z0)) @ hl.Matrix.Rotation(math.radians(90), 4, "X") @ hl.Matrix.Rotation(math.radians(-90), 4, "Z"); body.location = m.to_translation(); body.rotation_euler = m.to_euler()
        for size, at in [((0.044, 0.0100, z0 + 0.020), (0, -0.026, (z0 + 0.020) / 2)), ((0.040, 0.0040, 0.017), (0, 0.020, z0))] + [((0.0040, 0.040, 0.017), (s * 0.0270, -0.004, z0)) for s in (-1, 1)]: ctx.col(root, size, tuple(lean @ hl.Vector(at)), (-math.degrees(a), 0, 0))
    hs = {"behavior": "gadget_screen", "kind": "smartwatch"} if smart else {"behavior": "gadget_desk", "kind": "watch"}; return prop(ctx, root, 0.052 if smart else [0.058, 0.118][n], "metal", "smart watch" if smart else "watch", look=n, **hs)
