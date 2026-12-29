"""Billiard ball, 57.15 mm. n = 0 cue ball, 1..8 full, 9..15 with a stripe. Origin in the MIDDLE of the ball (pool.js moves it), the numbers lie at both ends of local Z, the stripe runs round local X.
Colours and numbers from one picture (loft_art.mjs balls): discs of 26 mm, ramps across the stripe, so every ball costs no texture of its own."""
import math
import hl
from loft_common import *
META = {"id": "pool_ball", "size": [0.05715, 0.05715, 0.05715], "room": "f3_loft"}

def build(ctx, seed=0, n=0):
    root = ctx.root("pool_ball"); R = BALL_R; N = 28; cap = 0.0125; ca = math.asin(cap / R); lat = [ca * i / 3 for i in range(4)] + [ca + (math.pi - 2 * ca) * i / 9 for i in range(1, 9)] + [math.pi - ca + ca * i / 3 for i in range(4)]          # 16 balls: 28 corners round are 0.2 mm off the circle
    V, F, U = [(0, 0, R)], [], []; rings = lat[1:-1]; ring = lambda k: 1 + k * N
    for t in rings: V += [(R * math.sin(t) * math.cos(2 * math.pi * i / N), R * math.sin(t) * math.sin(2 * math.pi * i / N), R * math.cos(t)) for i in range(N)]
    V.append((0, 0, -R)); last = len(V) - 1; cx, cy = (n % 4) * 224 + 112, (n // 4) * 224 + 112; ry = 896 + (n // 4) * 32 + 16; k = 224 / 0.026
    def disc(i): x, y, z = V[i]; x = x if z > 0 else -x; return ((cx + x * k) / 1024, 1 - (cy - y * k) / 1024)          # seen from outside the number is never mirrored
    def ramp(i): return (((n % 4) * 256 + 128 + V[i][0] / R * 126.5) / 1024, 1 - ry / 1024)
    def face(f, d): F.append(f); U.extend([(disc if d else ramp)(i) for i in f])
    for i in range(N): face((0, 1 + i, 1 + (i + 1) % N), True); a = ring(len(rings) - 1); face((last, a + (i + 1) % N, a + i), True)
    for r in range(len(rings) - 1):
        d = rings[r + 1] <= ca + 1e-6 or rings[r] >= math.pi - ca - 1e-6
        for i in range(N): j = (i + 1) % N; face((ring(r) + i, ring(r + 1) + i, ring(r + 1) + j, ring(r) + j), d)
    np_mesh("ball", V, F, U, ctx.mat("loft_ball"), root, angle=120)
    ctx.hs(root, {"prop": True, "mass": POOL["m"], "mat": "plastic", "collider": "sphere", "rolls": True, "restitution": 0.55, "behavior": "pool_ball", "ball": n, "name": "cue ball" if n == 0 else f"ball {n}"}); return root
