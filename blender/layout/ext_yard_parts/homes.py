"""Fences and gates of our own lot (x -6 to 29, y up to 26). Cedar behind and in the east, white vinyl in the west behind the hedge, a gate on each side of the house.
Cedar shows posts and rails to our side, its good side looks out (that is how builders set it)."""
import math

def ground(x, y):
    """Soil: the same numbers as ground() of ext_yard_parts/green.py for the sides and the back."""
    if y < 0: return -0.45 - 0.30 * min(1, max(0, (-y - 3.0) / 8.0))
    if y < 13: t = min(1, max(0, (y - 5) / 8)); return -0.45 + 0.15 * t * t * (3 - 2 * t)
    return -0.30

W, E, N = -6.0, 29.0, 26.0                                  # lines of the lot
YE, YW = 1.90, 0.75                                         # returns to the house: beside the garage and beside the study
def profile(a, b, along):
    """Heights every metre from a to b, relative to the first."""
    n = max(1, round(abs(b - a))); z = [along(a + (b - a) * i / n) for i in range(n + 1)]; return [[round(abs(b - a) * i / n, 3), round(q - z[0], 4)] for i, q in enumerate(z)]

def place(ctx):
    P = lambda asset, x, y, rot, id, seed=0, **p: ctx.place("homes/" + asset, at=(round(x, 4), round(y, 4), round(ground(x, y), 4)), rot=rot, id="h_" + id, params=p, seed=seed)
    P("fence_cedar", W + 0.09, N, 0, "cedar_n", 1, length=E - W - 0.09)                                                          # behind the garden
    P("fence_cedar", E, N - 0.02, -90, "cedar_e", 2, length=N - 0.02 - YE, profile=profile(N - 0.02, YE, lambda y: ground(E, y)), end0=False)
    g = 24.90; o = 1.07; p = 0.089                                                                                                 # gate beside the garage, wide enough for the bins
    P("fence_cedar", E, YE, 180, "cedar_f1", 3, length=E - (g + o / 2 + p), nails=True, end0=False, end1=False); P("gate", g, YE, 180, "gate_garage", 4, style="cedar", width=o, hand=1, cord=True); P("fence_cedar", g - o / 2 - p, YE, 180, "cedar_f2", 5, length=g - o / 2 - p - 23.14, nails=True, end0=False)
    P("fence_white", W, YW, 90, "white_w", 6, length=N - YW, profile=profile(YW, N, lambda y: ground(W, y)))
    g = -1.25; o = 1.07; p = 0.127                                                                                                 # gate beside the study, the hedge ends the fence at x -4.85
    P("fence_white", -4.88, YW, 0, "white_f1", 7, length=g - o / 2 - p + 4.88 + p, end1=False); P("gate", g, YW, 180, "gate_study", 8, style="white", width=o, hand=-1); P("fence_white", g + o / 2, YW, 0, "white_f2", 9, length=-0.13 - (g + o / 2), end0=False)          # 27 Dec: at an end without a post fence_white leaves the width of a post free, so both panels run to the axis line of the gate posts
