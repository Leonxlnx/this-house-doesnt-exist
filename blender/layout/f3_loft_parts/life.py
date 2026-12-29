"""Game room under the roof, last layer of life (lane D, life_kid_loft): the evening is a film, the afternoon was everything else. World metres, floor 6.49.
What stands here:
  chess on the games table: three weeks old, black to move, a tower of white bricks for the rook the dog has eaten
  the guitar that Mark takes when nobody listens, on its hook under the slope
The vote, the kernels, the cables, the tickets and the sleeping bag are gone (detail_loft, 28 Dec; old file: cook/snapshots/detail_loft).
"""
import math
import hl
F3, N, G = 6.49, 9.74, 0.0005
SM = "small/"

def chess(ctx):
    """On the round games table (detail.py), white towards the bay. Pieces stand where a hand puts them: 1 to 2 mm off the middle, knights look where they want to go."""
    M = hl.load_asset(SM + "lk_chess"); T = hl.load_asset("loft/game_table"); bx, by, rot = 0.0, 0.0, 0.0; a = math.radians(rot); c, s = math.cos(a), math.sin(a); H = T.PLAY; j = lambda *k: hl.stable("chess", *k) / 999 - 0.5
    def put(kind, x, y, z, turn, id, **p): ctx.place(SM + "lk_chess", on="game_table", at=(round(bx + x * c - y * s, 5), round(by + x * s + y * c, 5), z), rot=round(rot + turn, 1), id="lk_chess_" + id, params={"kind": kind, **p})
    put("board", 0, 0, H, 0, "board")
    for dark, men in ((False, M.SQUARES), (True, M.BLACK)):
        for kind, fields in men.items():
            for f in fields: x, y = M.square(f); put(kind, x + 0.0036 * j(f), y + 0.0036 * j(f, 1), H + M.TOP, (0 if dark else 180) + (30 if kind == "knight" else 300) * j(f, 2), f, **({"dark": True} if dark else {}))
    # taken: two on each side of the board
    for i, ((kind, dark), (x, y)) in enumerate(zip(M.TAKEN, ((0.236, 0.093), (0.231, 0.052), (0.229, -0.118), (0.243, -0.081)))): put(kind, x, y, H, 77 * i, f"taken_{i}", **({"dark": True} if dark else {}))

def corner(ctx):
    """The guitar hangs in its fork on the north knee wall: block on the wall, neck GAP in front of it."""
    P = ctx.place; g = hl.load_asset(SM + "lk_guitar").GAP; P(SM + "lk_guitar", at=(5.955, N, F3 + 1.02), rot=0, id="lk_guitar_hook", params={"kind": "hook"}); P(SM + "lk_guitar", at=(5.955, N - g, F3 + 1.02), rot=0, id="lk_guitar", params={"kind": "guitar"})

def place(ctx): chess(ctx); corner(ctx)
