"""The chess set of the loft: a game that has been going since June 21, Jess (black) to move. kind: board (0.40 x 0.40 x 0.017 m, walnut frame, fields of 44 mm, white sits at -Y), king, queen, rook, bishop, knight, pawn (dark=True: black), brick (three white bricks: the rook that got lost).
Origin under the middle; TOP = upper side of the board. SQUARES = the position after 15 moves (Italian game: 1 e4 e5 2 Nf3 Nc6 3 Bc4 Bc5 4 c3 Nf6 5 d3 d6 6 O-O O-O 7 Re1 a6 8 Bb3 Ba7 9 h3 h6 10 Nbd2 Re8 11 Nf1 Be6 12 Bxe6 Rxe6 13 Ng3 d5 14 exd5 Qxd5 15 Qc2), square(name) -> (x, y) in the frame of the board, TAKEN = what is off."""
import math, os, sys
import hl
_d = f"{hl.ROOT}/blender/assets/kids"
if _d not in sys.path: sys.path.append(_d)
import kid_common as kc                                # noqa: E402
from toys import BH, brick as _brick                   # noqa: E402
from lk_kit import Kit, LIFT, Matrix, assembler        # noqa: E402
META = {"id": "lk_chess", "size": [0.40, 0.40, 0.018], "room": "f3_loft"}
F, TOP = 0.044, 0.0170 + LIFT
SQUARES = {"king": ("g1",), "queen": ("c2",), "rook": ("e1",), "brick": ("a1",), "bishop": ("c1",), "knight": ("f3", "g3"), "pawn": ("a2", "b2", "c3", "d3", "f2", "g2", "h3")}
BLACK = {"king": ("g8",), "queen": ("d5",), "rook": ("a8", "e6"), "bishop": ("a7",), "knight": ("c6", "f6"), "pawn": ("a6", "b7", "c7", "e5", "f7", "g7", "h6")}
TAKEN = (("bishop", False), ("pawn", False), ("bishop", True), ("pawn", True))
square = lambda s: (("abcdefgh".index(s[0]) - 3.5) * F, (int(s[1]) - 4.5) * F)
# turned men: (radius, height) in mm; mass in grams
MEN = {"pawn": (9, [(0, 0), (12.5, 0), (13, 0.8), (13, 3), (12, 5), (9, 7), (10, 9), (6, 13), (4.5, 22), (5, 26), (8.5, 28), (8.5, 29), (5, 30.5), (6.5, 33), (7.6, 36.5), (6.5, 40), (4, 42.2), (0, 43)]),
       "rook": (17, [(0, 0), (14.5, 0), (15, 0.8), (15, 3.5), (13.5, 6), (10.5, 8), (11.5, 10), (8, 15), (7, 30), (8, 36), (11, 38), (11, 47), (8.2, 47), (8.2, 44), (0, 44)]),
       "bishop": (15, [(0, 0), (14, 0), (14.5, 0.8), (14.5, 3.5), (13, 6), (10, 8), (11, 10), (6.5, 15), (5, 32), (5.8, 38), (10, 40), (10, 41.5), (6, 43), (6.5, 46), (9, 51), (8.6, 55), (5, 61), (2, 63.5), (2.6, 65), (2.2, 67), (0, 68)]),
       "queen": (24, [(0, 0), (16, 0), (16.5, 0.8), (16.5, 4), (15, 7), (11.5, 9), (12.5, 11.5), (8, 17), (6, 38), (6.5, 46), (11.5, 48.5), (11.5, 50), (7.5, 51.5), (8, 55), (11.5, 66), (10.2, 66.5), (8.5, 65), (3.5, 67.5), (3.5, 69), (3, 72), (0, 73)]),
       "king": (28, [(0, 0), (16.5, 0), (17, 0.8), (17, 4), (15.5, 7), (12, 9), (13, 11.5), (8.5, 17), (6.5, 42), (7, 50), (12, 52.5), (12, 54), (8, 55.5), (8.5, 59), (11.5, 70), (9, 73), (3, 75), (0, 75.5)]),
       "knight": (17, [(0, 0), (14.5, 0), (15, 0.8), (15, 3.5), (13.5, 6), (10.5, 8), (11.5, 10), (10.5, 13), (0, 14)])}
# head of the knight, seen from its left side: x forwards, y up (mm), nose to the right
HORSE = [(-8.5, 12), (9.0, 12), (7.6, 17), (3.6, 23), (3.4, 26.5), (6.0, 28.0), (11.4, 27.2), (13.4, 29.4), (12.6, 33.0), (7.0, 38.4), (5.0, 42.6), (3.6, 47.4), (1.6, 44.0), (-2.6, 42.4), (-6.8, 37.2), (-9.4, 29.0), (-9.8, 20.0)]

def man(k, kind, dark=False, **_):
    g, P = MEN[kind]; c = "=darkwood" if dark else "=boxwood"; k.lathe(c, [(r / 1000, z / 1000) for r, z in P], n=16, dens=0.7)
    if kind == "king": k.box(c, (0.0034, 0.0030, 0.0125), (0, 0, 0.0810), bev=0.0006, segs=1, dens=0.7); k.box(c, (0.0100, 0.0030, 0.0034), (0, 0, 0.0822), bev=0.0006, segs=1, dens=0.7)
    if kind == "knight": k.extrude(c, [(x / 1000, y / 1000) for x, y in HORSE], 0.0105, (0, 0, 0), plane="xy", bev=0.0024, segs=2, dens=0.7); m = [v for v in k.parts[-1].data.vertices]; mid = (min(v.co.z for v in m) + max(v.co.z for v in m)) / 2; k.turn(Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Translation((0, 0, -mid)), 1)          # stands up, nose to -Y
    k.done(g / 1000, "wood", ("black " if dark else "white ") + kind, "hull")

def board(k, **_):
    w, h = 0.400, 0.0170; k.box("=darkwood", (w, w, h), (0, 0, h / 2), bev=0.0020, segs=2, dens=0.65); k.picture("=chess", w - 0.004, w - 0.004, (0, 0, h + 0.0002), (-90, 0, 0)); k.col((w, w, h), (0, 0, h / 2)); k.done(1.15, "wood", "chess board", com=(0, 0, h / 2), friction=0.6)

def white_brick(k, **_):
    q = kc.K(k.ctx, k.seed); P = []
    for i in range(3): o = _brick(q, 2, 2, "brickwhite", BH, i == 2, i == 0); kc.bake(o); o.data.transform(Matrix.Rotation(0.03 * i, 4, "Z")); o.data.transform(Matrix.Translation((0, 0, i * BH))); o.data.update(); P.append(o)
    q.one(k.root, P, "rook", 0.0036, "plastic", "white rook", "hull")

_of = lambda n: lambda k, **p: man(k, n, **p)
build = assembler({"board": board, "brick": white_brick, "king": _of("king"), "queen": _of("queen"), "rook": _of("rook"), "bishop": _of("bishop"), "knight": _of("knight"), "pawn": _of("pawn")})
