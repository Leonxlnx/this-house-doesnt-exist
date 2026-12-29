"""The board over the toy shelf: cork in a plain oak frame, 1.20 x 0.80, everything on it straight and with air around it, as the mother hangs it up: award, reading log, the page of the beetles, two drawings, the birthday card, a row of spare pins.
Every sheet hangs on real push pins, stands off a little and a lower corner comes forward. Fixed. Origin: middle of the board on the wall, front -Y (24 mm deep)."""
from kid_common import *
if f"{hl.ROOT}/blender/assets/decor" not in sys.path: sys.path.append(f"{hl.ROOT}/blender/assets/decor")
import decor_common  # noqa: E402,F401  (puts the drawings of decor_art into RECT as "d.<name>")
META = {"id": "pin_board", "size": [1.20, 0.024, 0.80], "room": "f2_kid"}
W, H, FW, D, Y0 = 1.200, 0.800, 0.022, 0.0215, 0.0010; CORK = -0.0135          # outer size, width and depth of the moulding, air behind it, front of the cork
PINS = ["kred", "kyellow", "kblue", "kgreen", "kwhite", "korange", "kteal"]

def note(k, name, w, h, x, z, turn=0.0, lift=0.012, side=1, seed=0, art=None):
    """A sheet that hangs from its upper edge: middle at (x, z), turn = degrees, the lower corner on `side` stands off by `lift`."""
    u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 10)); down = 1 - v; out = 0.0007 + 0.0016 * np.sin(np.pi * np.clip(down * 1.15, 0, 1)) * (0.7 + 0.3 * np.cos(2.1 * u + seed)) + lift * np.clip((down - 0.45) / 0.55, 0, 1) ** 2.2 * (0.45 + 0.55 * (1 + u * side) / 2)
    X, Z = u * w / 2, (v - 0.5) * h; a = RAD(turn); c, s = math.cos(a), math.sin(a); g = np.stack([x + X * c - Z * s, CORK - out, z + X * s + Z * c], 2); P = []
    f = np_mesh("sheet", g.reshape(-1, 3), [[j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i] for j in range(9) for i in range(8)], [q for j in range(9) for i in range(8) for q in [(i / 8, j / 9), ((i + 1) / 8, j / 9), ((i + 1) / 8, (j + 1) / 9), (i / 8, (j + 1) / 9)]], angle=60)
    b = np_mesh("back", (g + [0, 0.00025, 0]).reshape(-1, 3), [[j * 9 + i, (j + 1) * 9 + i, (j + 1) * 9 + i + 1, j * 9 + i + 1] for j in range(9) for i in range(8)], [(0, 0)] * (72 * 4), angle=60); k.pic(b, "blank", "y", faces=lambda n, c: np.ones(len(n), bool))
    uv = uv_get(f); R = RECT[("d." if art else "") + name]; uv_set(f, np.stack([R[0] + uv[:, 0] * (R[2] - R[0]), R[1] + uv[:, 1] * (R[3] - R[1])], 1)); f.data.materials.clear(); f.data.materials.append(k.ctx.mat(art or "kid_print")); return [f, b]

def pin(k, x, z, col, out=0.0010):
    """Push pin: foot, waist, cap."""
    return k.c(bake(hl.lathe("pin", [(0, 0), (0.0052, 0), (0.0052, 0.0014), (0.0029, 0.0030), (0.0027, 0.0082), (0.0046, 0.0098), (0.0046, 0.0114), (0.0036, 0.0122), (0, 0.0122)], (x, CORK - out, z), None, None, 10, axis="y")), col)

def build(ctx, seed=0):
    root = ctx.root("pin_board"); k = K(ctx, seed); oak = ctx.mat("oak_furniture"); P = []; y = -(Y0 + D / 2)
    for s in (-1, 1):
        P.append(hl.box("rail", (W, D, FW), (0, y, s * (H - FW) / 2), oak, None, 0.0014, 2, grain="x", seed=seed + s)); P.append(hl.box("stile", (FW, D, H - 2 * FW), (s * (W - FW) / 2, y, 0), oak, None, 0.0014, 2, grain="z", seed=seed + 4 + s))
    P.append(hl.box("cork", (W - 2 * FW + 0.003, 0.0090, H - 2 * FW + 0.003), (0, CORK + 0.0045, 0), ctx.mat("cork"), None, 0, 1))
    N = [("award", 0.254, 0.203, -0.425, 0.222, 0.6, 0.008, 1, None), ("art_worm", 0.216, 0.160, -0.120, 0.232, -1.2, 0.007, -1, None), ("dogkid", 0.200, 0.250, 0.145, 0.190, 0.9, 0.013, 1, "decor_art"), ("log", 0.216, 0.279, 0.425, 0.178, -0.5, 0.015, -1, None),
         ("bugpage", 0.432, 0.280, -0.330, -0.120, 0.4, 0.012, 1, None), ("card_front", 0.127, 0.178, 0.020, -0.120, -1.0, 0.004, 1, None), ("bridgekid", 0.216, 0.270, 0.270, -0.190, -0.8, 0.012, -1, "decor_art")]; r = random.Random(seed + 11); c = 0
    for i, (n, w, h, x, z, t, lift, side, art) in enumerate(N):
        P += note(k, n, w, h, x, z, t, lift, side, i, art); a = RAD(t); top = h / 2 - 0.010
        for px in ((-w / 2 + 0.014, w / 2 - 0.014) if w > 0.15 else (0.0,)): P.append(pin(k, x + px * math.cos(a) - top * math.sin(a), z + px * math.sin(a) + top * math.cos(a), PINS[c % 7])); c += 1
    for i in range(5): P.append(pin(k, 0.452 + 0.020 * i, -0.335, PINS[(i * 3 + 1) % 7], 0.0))
    join_at(P, "board", root); ctx.col(root, (W, D, H), (0, y, 0)); return ctx.hs(root, {"name": "pin board"})
