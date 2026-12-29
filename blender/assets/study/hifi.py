"""Loudspeaker and amplifier of the study, in walnut like the record player. kind "speaker": 0.205 x 0.250 x 0.345 m, two-way, on rubber feet, side = -1 | 1 (tweeter offset, mirrored pair).
kind "amp": 0.430 x 0.330 x 0.128 m, brushed aluminium front with volume knob (rotary "volume"), selector, two tone knobs, power switch and lamp (parts "power", "lamp"). Front faces -Y, back at y = +depth/2."""
import math
import hl
from study_common import B, arc, block, join_at, lettering, ringed
import lean
META = {"id": "hifi", "size": [0.43, 0.33, 0.35], "room": "f1_study"}

def speaker(ctx, root, side):
    w, d, h = 0.205, 0.250, 0.345; wood, bk, al = ctx.mat("study_walnut_oil"), ctx.mat("study_baffle"), ctx.mat("study_alu"); P = []; z0 = 0.006; t = 0.018
    B(P, "side", (-w / 2, -d / 2, z0), (-w / 2 + t, d / 2, z0 + h), wood, 0.0018, 3, "z", 3); B(P, "side", (w / 2 - t, -d / 2, z0), (w / 2, d / 2, z0 + h), wood, 0.0018, 3, "z", 4); B(P, "top", (-w / 2 + t - 0.001, -d / 2, z0 + h - t), (w / 2 - t + 0.001, d / 2, z0 + h), wood, 0.0018, 3, "x", 5); B(P, "bottom", (-w / 2 + t - 0.001, -d / 2, z0), (w / 2 - t + 0.001, d / 2, z0 + t), wood, 0.0018, 3, "x", 6)
    yb = -d / 2 + 0.0060; B(P, "baffle", (-w / 2 + t - 0.001, yb, z0 + t - 0.001), (w / 2 - t + 0.001, yb + 0.018, z0 + h - t + 0.001), bk, 0.0004, 1); B(P, "back", (-w / 2 + t - 0.001, d / 2 - 0.014, z0 + t - 0.001), (w / 2 - t + 0.001, d / 2 - 0.004, z0 + h - t + 0.001), bk, 0.0004, 1)
    L = lambda n, prof, x, z, m, seg=48: P.append(hl.lathe(n, prof, (x, yb, z), m, None, seg, axis="y"))
    # woofer: cast ring, rubber surround, paper cone, dust cap. Profiles: (radius, distance towards the room)
    zw = z0 + 0.118; f = lambda pts: [(r, q) for r, q in pts]
    L("basket", f([(0.0690, 0.0), (0.0690, 0.0028), (0.0680, 0.0036), (0.0590, 0.0036), (0.0582, 0.0028), (0.0582, 0.0)]), 0, zw, ctx.mat("study_black_metal"), 56); L("surround", f([(0.0584, 0.0022)] + [(0.0525 + 0.0055 * math.cos(a), 0.0022 + 0.0046 * math.sin(a)) for a in [math.pi * i / 6 for i in range(1, 6)]] + [(0.0466, 0.0018)]), 0, zw, ctx.mat("study_rubber"), 56)
    L("cone", f([(0.0468, 0.0018), (0.0400, -0.0040), (0.0300, -0.0110), (0.0215, -0.0150)]), 0, zw, ctx.mat("study_cone"), 56); L("cap", f([(0.0216, -0.0150), (0.0205, -0.0112), (0.0160, -0.0078), (0.0090, -0.0058), (0, -0.0052)]), 0, zw, ctx.mat("study_cone"), 40)
    xt, zt = side * 0.012, z0 + 0.258; L("tw_plate", f([(0.0440, 0.0), (0.0440, 0.0022), (0.0432, 0.0030), (0.0300, 0.0030), (0.0220, 0.0012), (0.0160, -0.0030), (0.0140, -0.0040)]), xt, zt, ctx.mat("study_black_metal"), 48); L("dome", f([(0.0142, -0.0040), (0.0132, 0.0010), (0.0100, 0.0046), (0.0055, 0.0066), (0, 0.0072)]), xt, zt, ctx.mat("study_silk"), 32)
    for r, x, z, k in ((0.0635, 0, zw, 6), (0.0372, xt, zt, 4)): P += [hl.lathe("bolt", [(0, 0.0014), (0.0012, 0.0014), (0.0013, 0.0024), (0.0026, 0.0022), (0.0030, 0.0)], (x + r * math.cos(a), yb - 0.0033, z + r * math.sin(a)), ctx.mat("study_steel"), None, 10, axis="y") for a in [2 * math.pi * (i + 0.5) / k for i in range(k)]]
    P.append(hl.lathe("port", [(0.0225, 0.0), (0.0215, 0.0015), (0.0180, 0.0010), (0.0165, -0.0060), (0.0160, -0.0500), (0, -0.0500)], (0, d / 2 - 0.0040, z0 + 0.250), bk, None, 32, axis="y", rot=(0, 0, 180))); B(P, "terminal", (-0.035, d / 2 - 0.0045, z0 + 0.075), (0.035, d / 2 - 0.0020, z0 + 0.120), ctx.mat("plastic_black"), 0.0008, 1)
    for s, m in ((-1, "study_wire_red"), (1, "study_rubber")): P.append(hl.cyl("post", 0.0055, 0.0130, (s * 0.011, d / 2 - 0.0025, z0 + 0.098), ctx.mat(m), None, 0.0010, 14, axis="y", rot=(0, 0, 180)))
    P.append(lettering("name", "Harrow", 0.0072, al, (0, yb - 0.0001, z0 + 0.0290), "palatino", 0.00025))
    for x in (-1, 1): P += [hl.cyl("foot", 0.0085, 0.0062, (x * 0.082, y * 0.103, 0), ctx.mat("study_rubber"), None, 0.0008, 16) for y in (-1, 1)]
    join_at(P, "speaker_body", root); ctx.col(root, (w, d, h + 0.006), (0, 0, (h + 0.006) / 2)); ctx.fx("sound", {"part": "sound"}, (0, -d / 2, zw), root); ctx.hs(root, {"prop": True, "mass": 5.4, "mat": "wood", "name": "loudspeaker", "part": "speaker"})

def amp(ctx, root):
    w, d, h = 0.430, 0.330, 0.128; wood, al, bk = ctx.mat("study_walnut_oil"), ctx.mat("study_alu"), ctx.mat("study_black_metal"); prt = ctx.mat("study_print_dark"); P = []; z0 = 0.014; zt = h; yf = -d / 2 + 0.006
    for s in (-1, 1): B(P, "cheek", (s * w / 2, -d / 2 + 0.004, z0 - 0.002), (s * (w / 2 - 0.016), d / 2, zt), wood, 0.0022, 3, "y", 4 + s)
    B(P, "body", (-w / 2 + 0.015, yf + 0.004, z0), (w / 2 - 0.015, d / 2 - 0.004, zt - 0.0030), bk, 0.0008, 1); P.append(hl.box("front", (w - 0.0325, 0.0060, zt - z0), (0, yf + 0.0010, (zt + z0) / 2), al, None, 0.0010, 2, grain="x", seed=3))
    for i in range(13): B(P, "slot", (-0.150 + i * 0.025 - 0.0045, -0.020, zt - 0.0031), (-0.150 + i * 0.025 + 0.0045, 0.110, zt - 0.0028), ctx.mat("study_felt_black"), 0)
    for x in (-1, 1): P += [hl.lathe("foot", [(0, 0), (0.0150, 0), (0.0165, 0.0020), (0.0165, 0.0120), (0.0150, 0.0142), (0, 0.0142)], (x * 0.165, y * 0.125, 0), ctx.mat("study_rubber"), None, 20) for y in (-1, 1)]
    yp = yf - 0.0021; zc = 0.072; mark = lambda tx, x, z, s=0.0052, a="CENTER": P.append(lettering("t", tx, s, prt, (x, yp, z), "sans", 0.00008, align=a))
    mark("Volume", 0.132, 0.0215); mark("Bass", -0.030, 0.0350); mark("Treble", 0.030, 0.0350); mark("Phono", -0.127, 0.099); mark("Line", -0.093, 0.099); mark("Power", -0.172, 0.0350); P.append(lettering("name", "Harrow", 0.0125, prt, (0.0, yp, 0.103), "palatino", 0.0001))
    for i in range(11): a = math.radians(225 - i * 27); P.append(hl.cyl("tick", 0.0007, 0.0002, (0.132 + 0.0335 * math.cos(a), yp + 0.0001, zc + 0.002 + 0.0335 * math.sin(a)), prt, None, 0, 6, axis="y"))
    join_at(P, "amp_body", root); knob = lambda r, L: ringed(hl.lathe("knob", [(0, L), (r - 0.0012, L), (r, L - 0.0010), (r, 0.0026), (r - 0.0008, 0.0018), (r - 0.0008, 0)], (0, 0, 0), al, None, 48, axis="y"))
    def rot(nm, r, L, x, z, hs): k = join_at([knob(r, L), hl.box("line", (0.0011, 0.0003, r * 0.42), (0, -L - 0.0001, r * 0.66), prt, None, 0, 1)], nm, root, (x, yp + 0.0006, z)); ctx.hs(k, {"joint": "rotary", "axis": "-y", "feel": "knob", **hs}); ctx.col(k, (2 * r, L, 2 * r), (0, -L / 2, 0))
    rot("volume", 0.0250, 0.0220, 0.132, zc + 0.002, {"min": -135, "max": 135, "name": "volume", "part": "volume"}); rot("bass", 0.0105, 0.0150, -0.030, zc - 0.012, {"min": -120, "max": 120, "name": "bass", "part": "bass"}); rot("treble", 0.0105, 0.0150, 0.030, zc - 0.012, {"min": -120, "max": 120, "name": "treble", "part": "treble"}); rot("source", 0.0140, 0.0170, -0.110, zc - 0.002, {"min": -30, "max": 30, "detents": [-30, 30], "name": "source", "part": "source", "feel": "knob_click"})
    s = hl.box("power", (0.0100, 0.0070, 0.0190), (0, 0, 0), al, None, 0.0014, 2); s = join_at([s], "power", root, (-0.172, yp - 0.0022, zc - 0.012)); ctx.hs(s, {"joint": "toggle", "axis": "x", "min": -8, "max": 8, "name": "amplifier", "part": "power", "feel": "switch"}); ctx.col(s, (0.016, 0.010, 0.024), (0, -0.002, 0))
    l = hl.sphere("amp_lamp", 0.0022, (-0.172, yp, zc + 0.014), ctx.mat("study_led_warm"), root, 10); ctx.hs(l, {"part": "lamp"}); ctx.col(root, (w, d, h), (0, 0, h / 2)); ctx.hs(root, {"name": "amplifier", "part": "amp"})

@lean.on
def build(ctx, seed=0, kind="speaker", side=1):
    root = ctx.root("loudspeaker" if kind == "speaker" else "amplifier"); (speaker(ctx, root, side) if kind == "speaker" else amp(ctx, root)); return root
