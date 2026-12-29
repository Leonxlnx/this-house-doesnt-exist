"""The bed of the child, made: a soft duvet pulled up smooth from the footboard to the pillow, its upper end turned over once so that the white sheet shows. Same origin as kids/bed_twin (place both at the same spot with the same turn).
Z = where something rests that lies on the duvet, ZF on the turned over strip (y FOLD0 to FOLD1, frame of the bed, head +Y)."""
import math, os, sys
import numpy as np
import hl
if f"{hl.ROOT}/blender/assets/kids" not in sys.path: sys.path.append(f"{hl.ROOT}/blender/assets/kids")
from kid_common import sheet, join_at, noise, thin
import bed_twin as B
META = {"id": "u_twin_bedding", "size": [1.05, 1.62, 0.30], "room": "f2_kid"}
TOP = B.TOP; X0, XE, R = -0.462, 0.460, 0.066; DROP = 0.225; CLEAR = 0.050; LEN = (XE - X0) + R * math.pi / 2 + DROP; V0, V1 = B.MY - B.ML / 2 + 0.012, 0.415; FOLD0, FOLD1 = 0.150, V1 + 0.012
H = 0.046; Z, ZF = TOP + 0.004 + H - 0.003, TOP + 0.004 + H + 0.014          # thickness of the duvet over the mattress

def _across(u):
    """u (metres along the cloth from the wall side) -> x, z above TOP, normal: over the mattress, round its edge, down in front of the rail."""
    a = np.clip((u - (XE - X0)) / R, 0, math.pi / 2); x = np.where(u < XE - X0, X0 + u, XE + R * np.sin(a)); z = np.where(u < XE - X0, 0, R * np.cos(a) - R) - np.maximum(0, u - (XE - X0) - R * math.pi / 2); return x, z + 0.004, np.sin(a), np.cos(a)

def _puff(u, v, v0, v1, h, edge, amp):
    """Thickness: soft hollows, long low folds along the bed, rounded at the rim."""
    q = lambda f, s: noise(np.stack([u.ravel() * f[0], v.ravel() * f[1], 0 * u.ravel()], 1), 1.0, s).reshape(u.shape); hang = np.clip((u - (XE - X0) - 0.02) / 0.14, 0, 1)
    t = h * (1 - 0.35 * hang) + amp * (0.0052 * q((3.4, 2.2), 5) + 0.0036 * q((10.0, 3.2), 6) + 0.0016 * q((23.0, 14.0), 7)); d = np.minimum(np.minimum(u, LEN - u), np.minimum(v - v0, v1 - v)); k = np.clip(d / edge, 0, 1); return np.maximum(0.0, t * np.sqrt(np.clip(1 - (1 - k) ** 2, 0, 1)))

def _foot(u, v):
    """The part that hangs over the side begins behind the footboard and its post, not in it."""
    return CLEAR * np.clip((u - (XE - X0) + 0.035) / 0.050, 0, 1) * np.clip(1 - (v - V0) / 0.35, 0, 1)

def build(ctx, seed=0, mat="kid_duvet", lining="bed_percale_white"):
    root = ctx.root("u_twin_bedding"); O = []
    def layer(name, v0, v1, nu, nv, lift, h, edge, amp, m, flip=False):
        u, v = np.meshgrid(np.linspace(0, LEN, nu + 1), np.linspace(v0, v1, nv + 1)); x, z, nx, nz = _across(u); t = lift(u, v) + _puff(u, v, v0, v1, h, edge, amp); wob = 0.006 * noise(np.stack([u.ravel() * 5, 0 * u.ravel(), 0 * u.ravel() + v0], 1), 1, 9).reshape(u.shape); P = np.stack([x + nx * t, v + wob + _foot(u, v), TOP + z + nz * t], 2); O.append(sheet(name, P[:, ::-1] if flip else P, ctx.mat(m), angle=150))
    zero = lambda u, v: 0 * u; duv = lambda u, v: _puff(u, v, V0, V1, H, 0.055, 1.0)
    layer("top", V0, V1, 58, 56, zero, H, 0.055, 1.0, mat); layer("fold", FOLD0, FOLD1, 58, 16, lambda u, v: np.where(v > V1 - 0.03, H * 0.75, duv(u, np.minimum(v, V1 - 0.03))) + 0.0015, 0.0165, 0.018, 0.5, lining)
    u, v = np.meshgrid(np.linspace(0.004, LEN - 0.004, 21), np.linspace(V0 + 0.004, FOLD1 - 0.004, 7)); x, z, _, _ = _across(u); O.append(sheet("under", np.stack([x, v + _foot(u, v), TOP + z], 2)[:, ::-1], ctx.mat(lining), angle=150))
    o = join_at(O, "duvet_twin", root); ctx.hs(root, {"soft": "bed", "name": "bed"}); ctx.hs(o, {"soft": "bed", "behavior": "seat", "name": "bed"})
    ctx.col(root, (XE - X0 + 0.02, FOLD0 - V0, H - 0.004), (0, (V0 + FOLD0) / 2, TOP + 0.004 + (H - 0.004) / 2)); ctx.col(root, (XE - X0 + 0.02, FOLD1 - FOLD0, H + 0.013), (0, (FOLD0 + FOLD1) / 2, TOP + 0.004 + (H + 0.013) / 2)); ctx.col(root, (0.030, V1 - V0 - 0.04, DROP), (XE + R + 0.017, (V0 + V1) / 2, TOP - R - DROP / 2 + 0.02)); return root
