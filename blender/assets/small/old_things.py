"""Cardboard box that was packed years ago and never unpacked, "GARAGE" written on it. Records, a biscuit tin, tapes, a school trophy, a string of lights, something wrapped in newspaper. Loose: one record, the tin, the trophy, two tapes.
kind: box (all of it), record, tin, cassette, trophy (each alone)."""
import math
import numpy as np
import hl
from mathutils import Matrix
from st_common import Kit, assembler, noise, np_mesh, softbox
import parcel
META = {"id": "old_things", "size": [0.45, 0.34, 0.32], "room": "garage"}
parcel.SIZE.setdefault("old", (0.45, 0.34, 0.30, 5.0))

def record(k, side="record", **_):
    q, t = 0.312, 0.0036; k.box("aged_white", (q, t, q), (0, 0, q / 2), bev=0.0006, segs=1); s = k.seed; k.picture(side, q - 0.001, q - 0.001, (0, -t / 2 - 0.0003, q / 2)); k.done(0.24, "cardboard", "old record", collider="box")

def tin(k, **_):
    w, d, h = 0.222, 0.152, 0.070; f = lambda a, b, z, r=0.012: [(x, y, z) for x, y in hl.rounded_rect(a, b, r, 4)]; k.loft("steel_brushed", [f(w - 0.008, d - 0.008, 0.0), f(w - 0.004, d - 0.004, 0.003), f(w - 0.004, d - 0.004, h - 0.020)], angle=40, dens=0.4); k.loft("red_chipped" if False else "green", [f(w, d, h - 0.024), f(w, d, h - 0.003), f(w - 0.004, d - 0.004, h), f(w - 0.030, d - 0.030, h + 0.0005)], angle=40, dens=0.4); k.picture("tin", w - 0.008, d - 0.008, (0, 0, h + 0.0009), (-90, 0, 0)); k.box("steel_brushed", (w - 0.003, d - 0.003, 0.0012), (0, 0, h - 0.0245), bev=0.0005, segs=1); k.done(0.46, "metal_thin", "biscuit tin", collider="box")

def cassette(k, **_):
    w, h, t = 0.1090, 0.0700, 0.0160; k.box("dark_grey", (w - 0.004, h - 0.004, t - 0.005), (0, 0, t / 2), bev=0.001, segs=1); k.box("@dt_clear", (w, h, t), (0, 0, t / 2), bev=0.0010, segs=1); k.picture("cassette", 0.101, 0.064, (0, 0, t - 0.0018), (-90, 0, 0)); k.done(0.075, "plastic", "old cassette", collider="box")

def trophy(k, **_):
    k.box("red_wood", (0.070, 0.070, 0.036), (0, 0, 0.018), bev=0.003); k.box("brass", (0.046, 0.0010, 0.016), (0, -0.0354, 0.018), bev=0); k.text("rubber", "SPELLING BEE 1994", 0.0044, (0, -0.0361, 0.018), (90, 0, 0), 0.0001); k.lathe("brass", [(0, 0.036), (0.022, 0.036), (0.021, 0.041), (0.008, 0.047), (0.0055, 0.060), (0.0085, 0.066), (0.0055, 0.072), (0.010, 0.080), (0.026, 0.098), (0.0325, 0.122), (0.0345, 0.150), (0.0365, 0.153), (0.0340, 0.1535), (0.0318, 0.150), (0.0300, 0.122), (0.023, 0.100), (0, 0.090)], n=32); k.bend(lambda P: P + np.stack([-0.006 * np.exp(-((P[:, 0] - 0.03) / 0.012) ** 2 - ((P[:, 2] - 0.13) / 0.014) ** 2), 0 * P[:, 0], 0 * P[:, 0]], 1))
    for s in (-1, 1): k.tube("brass", [(s * 0.0325, 0, 0.143), (s * 0.050, 0, 0.146), (s * 0.056, 0, 0.128), (s * 0.042, 0, 0.108), (s * 0.028, 0, 0.101)], 0.0024, 8, smooth=4)
    k.col((0.070, 0.070, 0.036), (0, 0, 0.018)); k.col((0.030, 0.030, 0.050), (0, 0, 0.060)); k.col((0.066, 0.066, 0.068), (0, 0, 0.119)); k.done(0.34, "metal", "old trophy", com=(0, 0, 0.050))

def _ball(k, at, r, s, cell="newspaper"):
    """Something wrapped in newspaper."""
    o = hl.sphere("p", 1.0, (0, 0, 0), None, None, 26, (1, 1, 1)); P = np.array([v.co[:] for v in o.data.vertices]); n = P / np.linalg.norm(P, axis=1)[:, None]; e = 1 + 0.12 * noise(n, 1.6, s) - 0.20 * np.abs(noise(n, 3.0, s + 1)) ** 0.8 - 0.09 * np.abs(noise(n, 7, s + 2)) + 0.03 * noise(n, 15, s + 3); Q = n * e[:, None] * np.array(r) + np.array(at); o.data.vertices.foreach_set("co", Q.astype(np.float32).ravel()); o.data.update(); o.data.set_sharp_from_angle(angle=math.radians(13)); k.keep(o, cell, scale=0.055, dens=0.2)

def box(k, loose=True, mark="garage", **_):
    r = k.r; T = 0.0055; w, d, h, _m = parcel.SIZE["old"]
    # inside first, then the carton around it (box() joins)
    z0 = 0.150; nx, ny = 20, 14; s = k.seed + 2; u, v = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1), np.linspace(-0.5, 0.5, ny + 1)); P = np.stack([u.ravel() * (w - 0.012), v.ravel() * (d - 0.012), 0 * u.ravel()], 1); P[:, 2] = z0 - 0.004 - 0.030 * np.abs(noise(P, 12, s)) - 0.016 * np.abs(noise(P, 26, s + 1)); F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]; k.keep(np_mesh("p", P, F, [(P[i][0], P[i][1]) for f in F for i in f], None, angle=14), "newspaper", scale=0.9, dens=0)
    for i, c in enumerate(("aged_white", "sage", "cream", "sky")): y = d / 2 - 0.012 - 0.0050 * i; z = 0.0065 + 0.312 / 2; k.box(c, (0.312, 0.0040, 0.312), (0.048 + 0.004 * (i % 3), y - 0.0012, z), (3.0 + 0.4 * i, 0, 0.3 * i), bev=0.0005, segs=1)
    _ball(k, (-0.150, 0.052, z0 + 0.040), (0.062, 0.056, 0.058), s); _ball(k, (-0.165, -0.095, z0 + 0.020), (0.046, 0.052, 0.040), s + 7)
    L = []; n = 15                                   # string of lights, wound up any old how
    for i in range(n * 7): a = 2 * math.pi * i / 7.0; rr = 0.052 + 0.014 * math.sin(i * 1.7) + 0.006 * r.random(); L.append((0.100 + rr * math.cos(a) * 1.25, -0.092 + rr * math.sin(a) * 0.86, z0 + 0.004 + 0.030 * (i / (n * 7)) + 0.008 * math.sin(i * 0.9)))
    k.tube("green", L, 0.0014, 4, smooth=1 if False else 2, dens=0)
    for i in range(3, len(L), 5): p = L[i]; c = ("red", "yellow", "blue", "orange", "green")[(i // 5) % 5]; k.lathe(c, [(0, 0.024), (0.0020, 0.021), (0.0046, 0.012), (0.0042, 0.006), (0.0030, 0.004)], p, (r.uniform(-70, 70), r.uniform(-70, 70), 0), n=8, dens=0); a = k.parts[-1]; k.lathe("green", [(0, -0.003), (0.0034, -0.003), (0.0034, 0.005), (0, 0.005)], p, (r.uniform(-70, 70), r.uniform(-70, 70), 0), n=6, dens=0)
    k.col((w - 0.012, d - 0.012, z0 - 0.030), (0, 0, 0.006 + (z0 - 0.030) / 2)); k.col((0.312, 0.024, 0.306), (0.052, d / 2 - 0.022, 0.162)); k.col((0.105, 0.095, 0.095), (-0.150, 0.052, z0 + 0.034)); k.col((0.080, 0.090, 0.066), (-0.165, -0.095, z0 + 0.012)); k.col((0.145, 0.110, 0.036), (0.104, -0.097, z0 + 0.012))
    parcel.box(k, "old", open=True, label="b", mark=mark, paper=False, dent=1.6, full=0); h2 = hl.hs_of(k.root); h2.update({"mass": 4.4, "name": "box with old things"}); k.ctx.hs(k.root, h2)
    if loose:
        c = k.child("tin", (0.036, 0.047, z0 - 0.0238), (0, 0, -8), 0); tin(c); c = k.child("tape_0", (0.030, 0.050, z0 + 0.0475), (0, 0, 14), 0); cassette(c); c = k.child("tape_1", (0.066, 0.040, z0 + 0.0640), (0, 0, -21), 1); cassette(c)
        c = k.child("trophy", (-0.068, -0.078, z0 - 0.0238), (0, 0, 24), 0); trophy(c)

build = assembler({"box": box, "record": record, "tin": tin, "cassette": cassette, "trophy": trophy})
