"""Fixtures of a planned garden. kind:
path_light: low voltage light along the front walk, aged bronze, 46 cm: a ribbed hat of 18 cm on a stem with a small foot plate, the lamp under the hat (group ext_house_main: they hang on the circuit of the porch and lie in its light map).
spot: small bronze spot on a spike in a bed, it washes the wall of the front gable with warm light. lean = degrees above the horizon.
post_dress: what a carpenter puts on the bare 4 x 4 posts of the string lights: a stained cedar sleeve with a plinth and a moulded band at the foot, a black metal cap. h = height of the post. Leans with the post (0.5, -0.7 degrees)."""
import math
import numpy as np
import hl
import site_common as S
META = {"id": "fixtures", "size": [0.18, 0.18, 0.46], "room": "ext_yard"}

def path_light(ctx, seed=0):
    root = ctx.root("path_light"); M = S.Mesh(); k = "ext_metal_black"; H = 0.455
    M.lathe([(0.0, -0.10), (0.006, -0.10), (0.012, -0.004), (0.034, -0.003), (0.036, 0.0), (0.036, 0.006), (0.031, 0.010), (0.014, 0.014), (0.0092, 0.022), (0.0092, H - 0.120), (0.0125, H - 0.116), (0.0125, H - 0.106), (0.0092, H - 0.102), (0.0092, H - 0.072), (0.017, H - 0.068), (0.019, H - 0.058), (0.019, H - 0.044)], k, 20)
    # hat: under side, rim, three steps to the top, a turned knob
    M.lathe([(0.0, H - 0.0405), (0.030, H - 0.0405), (0.086, H - 0.0615), (0.0895, H - 0.0630), (0.0910, H - 0.0610), (0.0895, H - 0.0585), (0.066, H - 0.0440), (0.064, H - 0.0405), (0.043, H - 0.0270), (0.041, H - 0.0235), (0.021, H - 0.0135), (0.018, H - 0.010), (0.0072, H - 0.0065), (0.0066, H - 0.001), (0.0095, H + 0.004), (0.0080, H + 0.010), (0.0, H + 0.012)], k, 32)
    S.obj(ctx, M, "path_light", root); L = S.Mesh(); L.lathe([(0.0125, H - 0.0440), (0.0165, H - 0.0425), (0.0245, H - 0.0420), (0.0290, H - 0.0412)], "ext_lens", 24); L.lathe([(0.0105, H - 0.102), (0.0118, H - 0.098), (0.0118, H - 0.076), (0.0105, H - 0.072)], "ext_lens", 20); o = S.obj(ctx, L, "path_light_lens", root, shadow=False); o["group"] = "ext_house_main"
    ctx.fx("path_light_lamp", {"light": {"group": "ext_house_main", "type": "rect", "size": [0.070, 0.070], "watts": 1.6, "lumens": 160, "kelvin": 2700}}, (0, 0, H - 0.0465), root)
    S.col(ctx, root, (0.03, 0.03, H - 0.06), (0, 0, (H - 0.06) / 2), mat="metal"); S.col(ctx, root, (0.16, 0.16, 0.05), (0, 0, H - 0.03), mat="metal"); return root

def spot(ctx, seed=0, lean=66.0):
    root = ctx.root("garden_spot"); M = S.Mesh(); k = "ext_metal_black"; M.lathe([(0.0, -0.16), (0.004, -0.16), (0.011, -0.004), (0.026, -0.003), (0.028, 0.0), (0.028, 0.005), (0.010, 0.009), (0.0085, 0.050), (0.0, 0.050)], k, 16)          # spike, foot plate, stem
    T = S.move((0, 0, 0.078), rx=90.0 - lean)          # the head looks along its own +Z, tilted to -Y
    for s in (-1, 1): M.box((0.0035, 0.022, 0.062), (s * 0.0335, 0, 0.062), k, 0.0015); M.lathe([(0.0, 0.0), (0.0085, 0.0), (0.0085, 0.004), (0.0, 0.005)], k, 12, M=S.move((s * 0.0352, 0, 0.078), ry=s * 90.0))
    M.box((0.0705, 0.022, 0.0035), (0, 0, 0.0325), k, 0.001); M.tube([(0, 0, 0.030), (0, 0, 0.034)], [0.0085, 0.0085], k, 10)
    M.lathe([(0.0, -0.040), (0.018, -0.040), (0.026, -0.034), (0.0265, -0.030), (0.0240, -0.029), (0.0240, -0.026), (0.0265, -0.025), (0.0265, -0.021), (0.0240, -0.020), (0.0240, -0.017), (0.0300, -0.014), (0.0310, 0.050), (0.0285, 0.0505), (0.0280, 0.034), (0.0, 0.034)], k, 24, M=T)          # cooling fins, barrel, a glare rim of 16 mm
    S.obj(ctx, M, "garden_spot", root); L = S.Mesh(); L.lathe([(0.0275, 0.0345), (0.015, 0.0365), (0.0, 0.037)], "ext_lens", 20, M=T); o = S.obj(ctx, L, "garden_spot_lens", root, shadow=False); o["group"] = "ext_house_main"
    at = T @ np.array([0, 0, 0.052, 1.0]); ctx.fx("garden_spot_lamp", {"light": {"group": "ext_house_main", "type": "spot", "size": [0.02], "watts": 60.0, "lumens": 500, "kelvin": 2700, "angle": 46, "blend": 0.8, "dir": [0, 0, -1]}}, tuple(float(v) for v in at[:3]), root, (270.0 - lean, 0, 0))
    # 60: Blender gives a spot the brightness of a bare bulb of the same power, without the reflector that packs 500 lm into 46 degrees (12 times as bright). Seen in s3_nfront: with 5 the wall stayed dark
    S.col(ctx, root, (0.07, 0.07, 0.11), (0, 0, 0.055), mat="metal"); return root

def post_dress(ctx, h=2.75, seed=0):
    root = ctx.root("post_dress"); M = S.Mesh(); T = S.move((0, 0, 0), rx=0.5, ry=-0.7); c = "ext_cedar"; w = 0.0455                      # half of the post, half a millimetre of air
    def frame_(z0, z1, a, t, mat, bev=0.003, seed_=0):
        """Four boards round the post, mitred look: two run past, two between them. a: inner half width, t: thickness."""
        for i, (s, ax) in enumerate(((1, 0), (-1, 0), (1, 1), (-1, 1))):
            size = (t, 2 * a + 2 * t, z1 - z0) if ax == 0 else (2 * a, t, z1 - z0); at = (s * (a + t / 2), 0, (z0 + z1) / 2) if ax == 0 else (0, s * (a + t / 2), (z0 + z1) / 2); M.box(size, at, mat, bev, M=T, seed=(seed, seed_, i))
    frame_(-0.05, 0.900, w, 0.019, c, seed_=1); frame_(-0.05, 0.150, w + 0.0195, 0.019, c, 0.005, 2); frame_(0.858, 0.884, w + 0.0195, 0.014, c, 0.004, 3)          # sleeve up to 90 cm, plinth, band
    k = "ext_metal_black"; P = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float); z = h
    for r0, z0, r1, z1 in ((0.0495, z - 0.030, 0.0495, z + 0.006), (0.0495, z + 0.006, 0.062, z + 0.006), (0.062, z + 0.006, 0.062, z + 0.013), (0.062, z + 0.013, 0.046, z + 0.019), (0.046, z + 0.019, 0.0, z + 0.052)): V = np.concatenate([np.column_stack([P * r0, np.full(4, z0)]), np.column_stack([P * max(r1, 1e-4), np.full(4, z1)])]); i = np.arange(4); j = (i + 1) % 4; F = np.stack([i, j, j + 4, i + 4], 1); M.add(V, F, S.box_uv(V, F), k, M=T, sharp=20)
    S.obj(ctx, M, "post_dress", root); S.col(ctx, root, (0.13, 0.13, 0.90), (0, 0, 0.45), (0.5, -0.7, 0), mat="wood"); return root

def build(ctx, kind="path_light", seed=0, **k): return {"path_light": path_light, "post_dress": post_dress, "spot": spot}[kind](ctx, seed=seed, **k)
