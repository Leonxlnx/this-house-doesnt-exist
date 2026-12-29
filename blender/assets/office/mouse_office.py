"""Computer mouse without a cable, 63 x 113 x 38 mm. Origin: on the table under its middle, the fingers point to +Y (away from the person). Parts: left, right (press joints), wheel (turns), side (thumb key).
Behaviour computer (role "mouse"): moving it moves the arrow on the screen."""
import numpy as np
import hl
from office_common import Kit, math, np_mesh, paint
META = {"id": "mouse_office", "size": [0.063, 0.113, 0.0390], "room": "f2_office"}
A, B, H = 0.0315, 0.0565, 0.0380

def top(x, y):
    """Height of the shell: highest behind the middle, lower at the finger end, a little higher on the thumb side."""
    a = np.abs(np.asarray(x, float)) / A; y = np.asarray(y, float); b = np.abs(y) / B; c = np.clip(1 - a ** 2.7, 0, 1) ** 0.52 * np.clip(1 - b ** 2.6, 0, 1) ** 0.50; return (H - 0.0065 * np.clip((y + 0.012) / 0.068, 0, 1) ** 1.4 - 0.05 * np.asarray(x, float)) * c

def half(y): return A * (1 - 0.10 * math.exp(-((y - 0.006) / 0.020) ** 2))                    # waist where thumb and ring finger hold it

def plate(ctx, name, x0, x1, y0, y1, up, sw, nx=6, ny=9):
    """Key on the shell: follows it `up` higher, with a rim."""
    X, Y = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1)); y = y0 + (y1 - y0) * Y; edge = np.sqrt(np.clip(1 - (np.abs(y) / (B - 0.0030)) ** 2.6, 0.02, 1)) ** 0.7; hi = x1 * edge if x1 > 0 else x1; lo = x0 * edge if x0 < 0 else x0; x = lo + (hi - lo) * X; z = top(x, y) + up
    V = np.stack([x, y, z], -1).reshape(-1, 3); n = len(V); V = np.concatenate([V, V - [0, 0, 0.0030]]); I = nx + 1; F = []
    for j in range(ny):
        for i in range(nx): F.append([j * I + i, j * I + i + 1, (j + 1) * I + i + 1, (j + 1) * I + i])
    ring = [i for i in range(nx)] + [j * I + nx for j in range(ny)] + [ny * I + i for i in range(nx, 0, -1)] + [j * I for j in range(ny, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]): F.append([a + n, b + n, b, a])
    o = np_mesh(name, V, F, np.zeros((len(F) * 4, 2)), None, None, 40); return paint(ctx, o, sw)

def build(ctx, seed=0):
    root = ctx.root("mouse"); k = Kit(ctx, seed); n, m = 36, 9; V, F = [], []
    for j in range(m + 1):                                   # shell from the rim to the crown
        s = math.sin(math.pi / 2 * (1 - j / m)) if j < m else 0.0
        for i in range(n if j < m else 1): t = 2 * math.pi * i / n; c, q = math.cos(t), math.sin(t); y = B * s * math.copysign(abs(q) ** 0.80, q) * 0.999; x = half(y) * s * math.copysign(abs(c) ** 0.80, c) * 0.999; V.append((x, y, 0.0012 + max(float(top(x, y)), 0.0) * 0.9684 + (0.0 if s < 0.9999 else 0.002)))
    for j in range(m - 1):
        for i in range(n): F.append([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i])
    c = m * n; F += [[(m - 1) * n + i, (m - 1) * n + (i + 1) % n, c] for i in range(n)]; b = len(V); V += [(x * 0.93, y * 0.95, 0.0009) for x, y, _ in V[:n]]; F += [[b + i, b + (i + 1) % n, (i + 1) % n, i] for i in range(n)] + [[b + i for i in range(n)][::-1]]
    o = np_mesh("shell", V, F, np.zeros((sum(len(f) for f in F), 2)), None, None, 55); k.add(o, "p_dark")
    for y in (-0.044, 0.044): k.box((-0.014, y - 0.0035, 0), (0.014, y + 0.0035, 0.0012), "p_light", 0.0004, 1)
    k.box((-0.0062, 0.0090, 0.0300), (0.0062, 0.0098, 0.0330), "p_soft", 0, 1); k.done("shell", root)
    for name, x0, x1 in (("left", -0.0285, -0.0046), ("right", 0.0046, 0.0285)):
        y0, y1 = 0.0060, 0.0500; o = plate(ctx, name, x0, x1, y0, y1, 0.0011, "p_black"); o.parent = root; ctx.hs(o, {"joint": "press", "axis": "-z", "depth": 0.0007, "feel": "button", "part": name, "name": f"{name} mouse button"}); cx = (x0 + x1) / 2; ctx.col(o, (0.021, 0.040, 0.004), (cx, 0.028, float(top(cx, 0.028)) - 0.0008), (-9, 0, 0))
    r = 0.0118; zc = float(top(0, 0.026)) - r + 0.0032; k.cyl(r, 0.0064, (-0.0032, 0, 0), "p_mid", "x", 0.0012, 28)
    for i in range(20): a = i * math.pi / 10; k.box((-0.0024, math.cos(a) * r - 0.0004, math.sin(a) * r - 0.0004), (0.0024, math.cos(a) * r + 0.0004, math.sin(a) * r + 0.0004), "p_soft", 0, 1)
    w = k.done("wheel", root, (0, 0.026, zc)); ctx.hs(w, {"joint": "rotary", "axis": "x", "min": 0, "max": 360, "endless": True, "feel": "knob", "part": "wheel", "name": "mouse wheel"}); ctx.col(w, (0.0060, 0.020, 0.020), (0, 0, 0))
    ctx.col(root, (0.056, 0.104, 0.0200), (0, 0, 0.0100)); ctx.col(root, (0.046, 0.066, 0.0130), (0, -0.016, 0.0265))
    return ctx.hs(root, {"prop": True, "mass": 0.098, "mat": "plastic", "collider": "compound", "name": "mouse", "behavior": "computer", "role": "mouse", "friction": 0.22})
