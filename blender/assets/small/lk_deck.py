"""Theo's parking garage: a flattened carton as the ground floor, a second carton on six paper tubes, a half deck on four more, a ramp of carton, bays drawn along the edge of a book, a P, masking tape.
Front -Y = the side of the ramp (it comes down to -Y at x = +0.171). Origin = middle of the footprint 0.43 x 0.66 m on the floor. Loose prop of 0.22 kg, ten tubes and three decks as boxes.
Bays for the layout: at(name) -> (x, y, z) in this frame, names "1".."4" (back row), "5", "6", "rex" (front row), "lane"; floor 0 = below the deck, 1 = on it; TOP2 = middle of the half deck."""
import math
import numpy as np
import hl
from lk_kit import Kit, LIFT, assembler, np_mesh
META = {"id": "lk_deck", "size": [0.43, 0.663, 0.262], "room": "f2_kid"}
W, D, T = 0.430, 0.310, 0.0040                         # carton of 4 mm (one wall of C flute)
TUBE, TR = 0.102, 0.0212                               # core of a toilet roll: 102 mm long, 42.4 mm across
RAMP_L, RAMP_W, RX = 0.370, 0.088, 0.171               # it covers the right column of the drawing (342 to 430 mm)
Z1 = T + TUBE + T; Z2 = Z1 + TUBE + T                  # upper sides: 0.110 and 0.216
RUN = math.sqrt(RAMP_L ** 2 - Z1 ** 2); Y0 = RUN / 2; FRONT = Y0 - D / 2          # y of the middle of the decks, y of their front edge
W2, D2, X2, Y2 = 0.262, 0.166, -0.084, Y0 + 0.072      # half deck over the bays 1 to 3
TOP2 = (X2, Y2, Z2 + LIFT)

def at(bay, floor=1):
    """Place of a bay. Numbers from the drawing (make.mjs, cell deck): bays of 82 x 104 mm, the first line at 14 mm, the front row begins at 96 mm."""
    px, py = {"1": (55, 62), "2": (137, 62), "3": (219, 62), "4": (301, 62), "5": (137, 254), "6": (219, 254), "rex": (301, 254), "lane": (250, 158)}[bay]; return (px / 1000 - W / 2, Y0 + D / 2 - py / 1000, (Z1 if floor else T) + LIFT)

def board(k, w, d, z, at=(0, 0), top=None, sag=0.0, warp=0.0, seed=0):
    """Carton w x d x T, its upper side at z: drawing on top, kraft below, the flutes in the edges. warp lifts the corners a little, sag lets the middle hang."""
    nx, ny = 8, 6; X, Y = np.meshgrid(np.linspace(-0.5, 0.5, nx + 1), np.linspace(-0.5, 0.5, ny + 1)); s = [1, -0.4, 0.7, 0.2]; e = (np.abs(X * 2) * np.abs(Y * 2)) ** 3 * np.where(X > 0, np.where(Y > 0, s[seed % 4], s[(seed + 1) % 4]), np.where(Y > 0, s[(seed + 2) % 4], s[(seed + 3) % 4]))
    Z = z + np.maximum(warp * e, 0) - sag * np.cos(X * math.pi) * np.cos(Y * math.pi); P = np.stack([X * w + at[0], Y * d + at[1], Z], 2)
    for low in (0, 1):
        Q = (P - [0, 0, T * low]).reshape(-1, 3); F, UV = [], []
        for j in range(ny):
            for i in range(nx): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q[::-1] if low else q; F.append([b * (nx + 1) + a for a, b in q]); UV += [(a / nx, b / ny) if top and not low else (a / nx * w, b / ny * d) for a, b in q]
        k.keep(np_mesh("p", Q, F, UV, None, angle=60), top if top and not low else "#kraft", "cover" if top and not low else "fold", dens=0.06)
    rim = [(j, i) for j, i in [(0, i) for i in range(nx + 1)] + [(j, nx) for j in range(1, ny + 1)] + [(ny, i) for i in range(nx - 1, -1, -1)] + [(j, 0) for j in range(ny - 1, 0, -1)]]; E = np.array([P[j, i] for j, i in rim]); n = len(E); V = np.concatenate([E - [0, 0, T], E]); F, UV = [], []
    for i in range(n):
        m = (i + 1) % n; F.append((i, m, n + m, n + i)); u = min(1.0, float(np.linalg.norm(E[m] - E[i])) / 0.064); UV += [(0, 0), (u, 0), (u, 1), (0, 1)]          # counter-clockwise from above: the faces look outwards; 64 mm of flutes per picture
    k.keep(np_mesh("p", V, F, UV, None, angle=20), "corrugate", "cover", dens=0.0)

def tube(k, x, y, z, squeeze=0.0, seed=0):
    """Core of a roll, 0.8 mm board, open above and below (nobody sees into it: a dark disc 6 mm deep closes it)."""
    a = seed * 1.3; fn = lambda P: np.stack([x + (P[:, 0]) * (1 + squeeze * math.cos(a)), y + P[:, 1] * (1 - squeeze * math.cos(a)), P[:, 2]], 1)
    k.lathe("#tube", [(TR, 0), (TR, TUBE)], (0, 0, z), n=20, dens=0.02); k.bend(fn, angle=60)

def deck(k, sign=True, **_):
    r = k.r; board(k, W, D, T, (0, Y0), None, 0.0, 0.0, 1); board(k, W, D, Z1, (0, Y0), "#deck", 0.0008, 0.0030, 2); board(k, W2, D2, Z2, (X2, Y2), "#kraft", 0.0005, 0.0040, 3)
    low = [(x, Y0 + y, T) for y in (-0.122, 0.124) for x in (-0.184, 0.004, 0.186)]; up = [(X2 + sx * 0.106, Y2 + sy * 0.058, Z1) for sx in (-1, 1) for sy in (-1, 1)]
    for i, (x, y, z) in enumerate(low + up): tube(k, x + r.uniform(-1, 1) * 0.002, y + r.uniform(-1, 1) * 0.002, z, r.uniform(0.01, 0.06), i); k.col((0.0375, 0.0375, TUBE), (x, y, z + TUBE / 2))
    # ramp: from the front edge of the deck to the floor. Its picture runs down, "slow" at the top; the lower end is cut to the floor by its own weight, so it ends flat
    n = 12; a = math.atan2(Z1, RUN); V, F, UV = [], [], []; m = 0
    for i in range(n + 1):
        u = i / n; y = FRONT - u * RUN; z = Z1 * (1 - u) - 0.0040 * math.sin(math.pi * u) ** 2; z = max(z, 0.0044 * (1 - u) + 0.0006)
        V += [(RX - RAMP_W / 2, y, z), (RX + RAMP_W / 2, y, z)]
    for i in range(n): F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)); UV += [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)]          # right of the picture = down (-Y), so its upper edge is +X
    P = np.array(V); k.keep(np_mesh("p", P, F, UV, None, angle=60), "#ramp", "cover", dens=0.05); q = P.copy(); q[:, 2] = np.maximum(P[:, 2] - T, 0.0); k.keep(np_mesh("p", q, [f[::-1] for f in F], [(b * 0.09, c * 0.37) for f in range(n) for b, c in ((1, f / n), (1, (f + 1) / n), (0, (f + 1) / n), (0, f / n))], None, angle=60), "#kraft", dens=0.05)
    for s in (0, 1):                                   # its two edges
        A, B, E, U = P[s::2], q[s::2], [], []
        for i in range(n): E.append((i, i + 1, n + 2 + i, n + 1 + i) if s == 1 else (i + 1, i, n + 1 + i, n + 2 + i)); u = 0.48; U += [(0, 1), (u, 1), (u, 0), (0, 0)] if s == 1 else [(u, 1), (0, 1), (0, 0), (u, 0)]
        k.keep(np_mesh("p", np.concatenate([A, B]), E, U, None, angle=20), "corrugate", "cover", dens=0.0)
    # masking tape: over the joint of the ramp, over two tubes, one strip that has given up
    k.picture("%tape_mask", 0.074, 0.030, (RX + 0.003, FRONT + 0.004, Z1 + 0.0005), (-90, 0, 3), 1, 4, lambda Q: np.stack([Q[:, 0], np.where(Q[:, 2] < -0.004, Q[:, 1] - (Q[:, 2] + 0.004) * math.tan(a), Q[:, 1]), Q[:, 2]], 1))
    for x, y, t in ((-0.183, Y0 - 0.150, 8), (0.010, Y0 - 0.151, -5)): k.picture("%tape_mask", 0.024, 0.040, (x, FRONT - 0.0006, Z1 - 0.018), (0, t, 0))
    if sign:
        k.stick("#dinosign", (-0.092, FRONT - 0.0008, Z1 - 0.0200), (0, 1.8, 0), w=0.158); y = Y2 - D2 / 2 - 0.0016; k.box("#kraft", (0.060, 0.0028, 0.062), (X2 + 0.082, y, Z2 + 0.020), (0, -4, 0), bev=0.0006, segs=1, dens=0.06); k.stick("#psign", (X2 + 0.082, y - 0.0017, Z2 + 0.020), (0, -4, 0), w=0.056)          # the P stands against the front edge of the half deck, taped on
    k.col((W, D, T), (0, Y0, T / 2)); k.col((W, D, T), (0, Y0, Z1 - T / 2)); k.col((W2, D2, T), (X2, Y2, Z2 - T / 2))
    c = RAMP_L - 0.012; k.col((RAMP_W, c, 0.0030), (RX, FRONT - c / 2 * math.cos(a) + 0.0015 * math.sin(a), Z1 - c / 2 * math.sin(a) - 0.0015 * math.cos(a)), (math.degrees(a), 0, 0))          # 12 mm short, so that its lower corner stays above the floor
    k.done(0.22, "cardboard", "Theo's parking garage", com=(-0.02, Y0 - 0.03, 0.085), friction=0.7)

build = assembler({"deck": deck})
