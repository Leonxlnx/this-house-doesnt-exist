"""Where every slat of a blind is. The same numbers live in app/src/behaviors/blinds.js (function `slat`): change both. Only numpy, so it can be tested without Blender:
    python blender/assets/decor/blind_decor_common.py      prints the vertices of a small blind as JSON for cook/lanes/C_tools/tests/decor.test.mjs
Frame: x along the slats, y into the window, z up from the sill; angles in degrees, positive = the edge on the room side goes down."""
import json, math
import numpy as np
PROFILE = [(-0.0250, -0.0007), (-0.0242, -0.0014), (0.0242, -0.0014), (0.0250, -0.0007), (0.0250, 0.0007), (0.0242, 0.0014), (-0.0242, 0.0014), (-0.0250, 0.0007)]          # 2 in slat, 2.8 mm thick, (chord, thickness)

def spec(W, H, lift=0.0, tilt=0.0, skew=0.0, slip=(-1, 0.0)):
    """W, H = clear width and height of the opening (sill to head). Everything the behaviour has to know."""
    top = H - 0.063; pitch, stack, rail, zr = 0.044, 0.0032, 0.018, 0.0025; n = int((top - rail - 0.030) / pitch); up = top - n * stack - rail - 0.008 - zr
    return {"w": round(W - 0.018, 4), "n": n, "top": round(top, 4), "pitch": pitch, "stack": stack, "rail": rail, "zr": zr, "yc": 0.031, "max": round(up, 3), "lift": lift, "tilt": tilt, "skew": skew, "slip": list(slip)}

def rail_z(b, x, lift, skew): return b["zr"] + lift + skew * x / b["w"]          # height of the lower side of the bottom rail

def slat(b, i, x, lift, tilt, skew):
    """Height and angle (radians) of slat i (0 = the top one) at x. It hangs on its ladder until the pile on the rail reaches it."""
    hang = b["top"] - b["pitch"] * (i + 1) - (b["slip"][1] * max(0.0, -2 * x / b["w"]) if i == b["slip"][0] else 0.0); pile = rail_z(b, x, lift, skew) + b["rail"] + b["stack"] * (b["n"] - i - 0.5); return max(hang, pile), math.radians(tilt) * min(1.0, max(0.0, (hang - pile) / 0.02))

def mesh(b, lift, tilt, skew):
    """Vertices (n * 16, 3), faces, UV in metres."""
    V, F, UV = [], [], []; k = len(PROFILE); per = [0.0]
    for p, q in zip(PROFILE, PROFILE[1:] + PROFILE[:1]): per.append(per[-1] + math.dist(p, q))
    for i in range(b["n"]):
        o = len(V)
        for s in (-1, 1):
            x = s * b["w"] / 2; z, a = slat(b, i, x, lift, tilt, skew); c_, s_ = math.cos(a), math.sin(a)
            for c, t in PROFILE: V.append((x, b["yc"] + c * c_ - t * s_, z + c * s_ + t * c_))
        for j in range(k): m = (j + 1) % k; F.append((o + m, o + k + m, o + k + j, o + j)); UV += [(per[j + 1] + 0.13 * i, 0), (per[j + 1] + 0.13 * i, b["w"]), (per[j] + 0.13 * i, b["w"]), (per[j] + 0.13 * i, 0)]
        for e, r in ((0, -1), (k, 1)): f = [o + e + j for j in range(k)][::r]; F.append(f); UV += [(PROFILE[(q - o) % k][0], PROFILE[(q - o) % k][1]) for q in f]
    return np.array(V), F, UV

if __name__ == "__main__":
    q = spec(1.196, 1.703, 0.42, 24.0, 0.04, (9, 0.012)); V, F, _ = mesh(q, q["lift"], q["tilt"], q["skew"])
    out = []
    for j, f in enumerate(F):
        P = V[list(f)]; mid = V[j // 10 * 16:j // 10 * 16 + 16].mean(0); out.append(bool(np.cross(P[1] - P[0], P[2] - P[1]) @ (P.mean(0) - mid) > 0))          # the skin looks outwards
    print(json.dumps({"spec": q, "v": np.round(V, 6).tolist(), "outward": all(out)}))
