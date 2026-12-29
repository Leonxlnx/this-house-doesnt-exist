"""Paper that hangs on the walls of this house (part dress_rest). kind = note: n = lint, jiggle, nogrownups, buglist, studio, cow, schedule, dinosaurs. Origin = middle of its upper edge on the wall, front -Y. It rides on what is behind it and can be taken off (behaviour gadget_stuck).
kind = framed: n = heron, barn. Origin = middle of the frame on the wall, hangs on its nail, the glass breaks alone. frame 0 oak, 1 black, 2 white. tilt = degrees off the horizontal.
kind = photo_off: a family photo (art 0..3 of photo_frame.py) without a nail, stands on its lower edge.
tape: "tape" (cream), "bluetape" or None. loose: 0 none, -1 / 1 = the lower left / right corner has come off the wall."""
import json, math, random
import numpy as np
import hl
from mathutils import Matrix
import small_home_common as sh
import photo_frame as pf
META = {"id": "pinned", "size": [0.28, 0.02, 0.22], "room": "f2_kid"}
A = json.load(open(f"{hl.ROOT}/assets-src/generated/d_dress_rest/atlas.json", encoding="utf-8"))
TITLE = {"lint": "note", "jiggle": "note", "nogrownups": "sign", "buglist": "bug list", "studio": "sign", "cow": "sticky note", "schedule": "team schedule", "dinosaurs": "poster"}
BACK = {"nogrownups": "kraft", "cow": "kraft"}

def cell(name, u, v):
    """0-1 in a cell (v up) -> 0-1 on the sheet."""
    c = A["cells"][name]; s = A["size"]; return (c["x"] + 0.5 + np.asarray(u) * (c["w"] - 1)) / s, 1 - (c["y"] + 0.5 + (1 - np.asarray(v)) * (c["h"] - 1)) / s

def patch(ctx, name, c, P, nx, ny, flip=False):
    """Grid of points (ny + 1) x (nx + 1) with the picture of a cell, seen from -Y (flip: from +Y)."""
    F, UV = [], []
    for j in range(ny):
        for i in range(nx): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q[::-1] if flip else q; F.append([b * (nx + 1) + a for a, b in q]); u, v = cell(c, [a / nx for a, _ in q], [b / ny for _, b in q]); UV += list(zip(u.tolist(), v.tolist()))
    return sh.np_mesh(name, np.asarray(P, float).reshape(-1, 3), F, UV, ctx.mat("dr_sheet"))

def note(ctx, seed=0, n="lint", tape="tape", loose=0, **_):
    root = ctx.root("pinned"); r = random.Random(seed * 71 + hl.stable(n)); w, h = [v / 1000 for v in A["cells"][n]["mm"]]; nx, ny = max(4, round(w / 0.030)), max(5, round(h / 0.030)); u, v = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1), np.linspace(0, 1, ny + 1)); X, Z = u * w, (v - 1) * h; big = max(w, h)
    low = np.clip((0.55 - v) / 0.55, 0, 1); belly = 0.0035 * big / 0.3 * np.sin(np.clip(v, 0, 1) * math.pi) * (0.6 + 0.4 * np.cos(u * 5 + seed)); Y = 0.0011 + belly + (0.007 + 0.010 * r.random()) * min(1.0, big / 0.25) * low ** 2.2 * (0.75 + 0.5 * u * (1 if r.random() < 0.5 else -1))         # the lower edge stands off the wall a little
    if loose: d = np.clip(1 - np.hypot((u - 0.5 * loose) * w, v * h) / (0.30 * big), 0, 1); Y = Y + 0.090 * big * d ** 1.7; X = X - loose * 0.020 * big * d ** 2; Z = Z + 0.028 * big * d ** 2
    P = np.stack([X, -Y, Z], -1); parts = [patch(ctx, "front", n, P, nx, ny), patch(ctx, "back", BACK.get(n, "back"), P + [0, 0.00022, 0], nx, ny, True)]
    if tape and n != "cow":
        at = [(-1, 1), (1, 1)] + ([(-1, 0), (1, 0)] if big > 0.35 else []); tw = 0.019 if tape == "tape" else 0.024
        for sx, top in at:
            if top == 0 and sx == loose: continue
            L = tw * r.uniform(1.9, 2.7); a = math.radians(-sx * (1 if top else -1) * r.uniform(28, 58)); cx, cz = sx * (w / 2 - 0.004), 0.0 - (0.006 if top else h - 0.006); q = np.array([(-L / 2, -tw / 2), (0, -tw / 2), (L / 2, -tw / 2), (-L / 2, tw / 2), (0, tw / 2), (L / 2, tw / 2)]); j = np.array([[r.uniform(-1, 1) * 0.0008, 0] for _ in range(6)]); q = q + j; c, s = math.cos(a), math.sin(a); xz = np.stack([q[:, 0] * c - q[:, 1] * s + cx, q[:, 0] * s + q[:, 1] * c + cz], 1); inside = (np.abs(xz[:, 0]) < w / 2) & (xz[:, 1] < 0) & (xz[:, 1] > -h); y0 = 0.0016 + (0.0035 if top == 0 else 0.0006)
            parts.append(patch(ctx, "tape", tape, np.stack([xz[:, 0], -np.where(inside, y0, 0.0007), xz[:, 1]], 1), 2, 1))
    o = hl.join(parts, "paper"); o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4); y = 0.0012 if not loose else 0.0016; ctx.col(root, (w - 0.004, y, h - 0.004), (0, -0.0004 - y / 2, -h / 2))
    ctx.hs(root, {"prop": True, "mass": round(max(0.0012, w * h * 0.13), 4), "mat": "paper", "collider": "compound", "name": TITLE[n], "behavior": ["gadget_stuck", "use_target"], "hang": [0, 0, 0], "grip": {"rot": [-14, 0, 0], "dist": round(0.24 + big * 0.7, 2), "right": 0.03, "up": round(0.5 * h - 0.10, 3), "upright": True}}); return root

class _Kit(sh.Kit):
    """photo_frame.py builds the frame, the picture in it is one of mine."""
    art = "heron"
    def pic(self, o, name, axis):
        P = sh.coords(o); lo, hi = P.min(0), P.max(0); e = np.maximum(hi - lo, 1e-9); L = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", L); q = P[L]; u, v = cell(self.art, (q[:, 0] - lo[0]) / e[0], (q[:, 2] - lo[2]) / e[2])
        o.data.uv_layers["UVMap"].data.foreach_set("uv", np.stack([u, v], 1).astype(np.float32).ravel()); o.data.materials.clear(); o.data.materials.append(self.ctx.mat("dr_sheet")); return o

def framed(ctx, seed=0, n="heron", frame=0, tilt=0.0, **_):
    k = _Kit(ctx, seed); k.art = n; root = ctx.root("pinned_frame"); e = hl.empty("tilt", (0, 0, 0), root, (0, tilt, 0)); up = n == "heron"; W, H, m = (0.265, 0.335, 0.032) if up else (0.375, 0.305, 0.034); P, g = pf.frame(k, W, H, 0.016, 0.019, frame % 3, 0 if up else 1, m, -0.0012)
    a, g = sh.bake(hl.join(P, "frame")), sh.bake(g); sh.join_at([a], "frame", e); sh.join_at([g], "glass", e); k.cols(root, ((W, 0.019, H), (0, -0.0107, 0))); return k.prop(root, 0.75 if up else 0.9, "wood", "print", "compound", breakable=True, hang=True)

def photo_off(ctx, seed=0, art=2, frame=0, **_):
    """The family picture that fell off the wall: no nail, stands on its lower edge (origin there, front -Y), to be leaned against something."""
    k = sh.Kit(ctx, seed); root = ctx.root("photo_off"); W, H = (0.32, 0.42) if art % 2 == 0 else (0.42, 0.32); P, g = pf.frame(k, W, H, 0.018, 0.020, frame % 3, art, 0.045, 0.010); up = Matrix.Translation((0, 0, H / 2 + 0.0005)); a, g = sh.bake(hl.join(P, "frame")), sh.bake(g); [(o.data.transform(up), o.data.update()) for o in (a, g)]
    sh.join_at([a], "frame", root); sh.join_at([g], "glass", root); k.cols(root, ((W, 0.020, H), (0, 0, H / 2 + 0.0005))); return k.prop(root, 1.1, "wood", "photo", "compound", breakable=True)

def build(ctx, kind="note", **p): return {"note": note, "framed": framed, "photo_off": photo_off}[kind](ctx, **p)
