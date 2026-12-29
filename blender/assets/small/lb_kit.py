"""Placing helper of the parts life.py of the grown-ups' bedrooms (cook/lanes/D/life_bedrooms.md). No asset. It stands on dress_rest.Room (floor, sills, walls in world metres) and adds the tops of the furniture:

    s = Life(ctx, "f2_primary", seed=41, known=(...))
    T = s.top("dresser", (1.02, 6.73), 180, 1.52, 0.48, 4.24, back=True)      # frame of the furniture: middle, turn, width, depth, height of its upper side in the world; back: a wall behind it
    T.solid("tray", 0.03, 0.02, 0.47, 0.30, 0.07, rot=3)                      # what stands there already, in the frame of the furniture
    T.at("lint_roller", -0.02, -0.18, 5)                                      # as Room.at, in the frame of the furniture; the angle too
    s.move("receipt_dresser", dx, dy, turn)                                   # a thing of another part a little further (world metres, degrees about itself)
    s.swap("hang_1_5", "closet/hall_coat", {"kind": "wire"})                  # another thing in its place
    s.take("phone_bed")                                                       # not at home today
    s.done()
Ids: sm_lb_<room>_<name>. Everything is placed through ctx.place. Kinds of lb_bits: crown, theo_card, sketch, necklace, studs, ear_plugs, gift_bag."""
import math
import os
import sys
_l = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
if _l not in sys.path: sys.path.append(_l)
import clutter as cl
from clutter import Board, block, disc
import dress_rest as dr
from dress_rest import Room

# sizes measured on the stand-ins (cook/lanes/D/life_bedrooms/kinds.py lb_bits); lift 0: they bring their half millimetre of air along. The leaf of the sketch counts as 1.3 mm (only its far edge curls up to 7.6)
_B = "small/lb_bits"
dr._mine("crown", _B, (0.204, 0.172, 0.110), 0.021, foot=(0.17, 0.14), lift=0.0, com=0.4, spread=20, p={"kind": "crown"}); dr._mine("theo_card", _B, (0.146, 0.118, 0.110), 0.0052, foot=(0.13, 0.10), lift=0.0, p={"kind": "card", "look": "theo"})
dr._mine("sketch", _B, (0.128, 0.204, 0.0013), 0.0021, foot=(0.12, 0.19), lift=0.0, bears=True, p={"kind": "card", "look": "sketch"}); dr._mine("necklace", _B, (0.094, 0.092, 0.0035), 0.0021, foot=(0.07, 0.064), lift=0.0, aim="any", p={"kind": "jewel", "look": "chain"})
dr._mine("studs", _B, (0.036, 0.026, 0.007), 0.0016, foot=(0.034, 0.016), lift=0.0, aim="any", p={"kind": "jewel", "look": "studs"}); dr._mine("ear_plugs", _B, (0.048, 0.036, 0.0145), 0.0009, foot=(0.040, 0.026), lift=0.0, aim="any", p={"kind": "jewel", "look": "plugs"}); dr._mine("gift_bag", _B, (0.270, 0.250, 0.398), 0.46, foot=(0.24, 0.12), lift=0.0, com=0.40, p={"kind": "gift_bag"})

class Top:
    def __init__(s, room, name, at, rot, w, d, z, back=False, inset=0.003, round_=False, clear=None):
        s.room, s.name, s.o, s.rot, s.z = room, name, at, rot, z; a = math.radians(rot); s.c, s.s = math.cos(a), math.sin(a); h, e = w / 2 - inset, d / 2 - inset
        poly = [s.p(h * math.cos(math.pi * i / 12), h * math.sin(math.pi * i / 12)) for i in range(24)] if round_ else [s.p(x, y) for x, y in ((-h, -e), (h, -e), (h, e), (-h, e))]; n = (-s.s, s.c); q = s.p(0, d / 2)
        s.b = Board(poly, z, [(*n, n[0] * q[0] + n[1] * q[1])] if back else [], clear, name); room.a.s.boards.append(s.b)
    def p(s, x, y): return s.o[0] + x * s.c - y * s.s, s.o[1] + x * s.s + y * s.c
    def solid(s, name, x, y, w, d, h, rot=0.0, z=0.0, bears=False): s.room._block(block(*s.p(x, y), w, d, h, rot + s.rot, z, name, bears), s.b); return s.room.a.where[s.b][-1][3]
    def round(s, name, x, y, r, h=0.2, z=0.0): s.room._block(disc(*s.p(x, y), r, h, z, name), s.b); return s.room.a.where[s.b][-1][3]
    def at(s, name, x, y, yaw=None, look=None, r=0.03, **k): return s.room.at(name, *s.p(x, y), None if yaw is None else yaw + s.rot, look, r=r, b=s.b, way=False, **k)
    def stack(s, names, x, y, yaw, looks=None, **k): return s.room.stack(names, *s.p(x, y), yaw + s.rot, looks, b=s.b, way=False, **k)
    def raw(s, asset, x, y, z=0.0, rot=0.0, id=None, **k):
        """Placed by its own numbers: z above the top, rot in the frame of the furniture (degrees, or three)."""
        r = (rot[0], rot[1], rot[2] + s.rot) if isinstance(rot, tuple) else rot + s.rot; return s.room.raw(asset, (*s.p(x, y), s.z + z), r, id=id, **k)

class Life(Room):
    def __init__(s, ctx, room, seed=1, known=(), **k): super().__init__(ctx, room, seed=seed, known=known, key=k.pop("key", "lb_" + room.split("_", 1)[-1]), **k)
    def top(s, *a, **k): return Top(s, *a, **k)
    def raw(s, asset, at, rot=0.0, params=None, id=None, seed=None, open=None, scale=None):
        if not cl.exists(asset): s.missing.append(asset); return None
        kw = {k: v for k, v in (("params", dict(params) if params else None), ("seed", seed), ("open", open), ("scale", scale)) if v is not None}; s.fixed += 1; id = f"sm_{s.key}_{id or asset.split('/')[-1] + str(s.fixed)}"; return s.ctx.place(asset, at=tuple(round(v, 5) for v in at), rot=rot, id=id, **kw) or id
    def item(s, id):
        """The entry of a thing that is placed already; None in the preview scenes, which put objects down at once."""
        L = getattr(s.ctx, "items", None); it = next((i for i in L if i.get("id") == id), None) if isinstance(L, list) else None
        if it is None and isinstance(L, list): s.a.left.append(f"nothing to change: {id}")
        return it
    def move(s, id, dx=0.0, dy=0.0, turn=0.0, dz=0.0):
        """In world metres, turned about its own upright axis. The matrix is changed in place, so what stands `on` it later follows."""
        it = s.item(id)
        if it is None: return False
        M = it["M"]; c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for j in range(3): a, b = M[0][j], M[1][j]; M[0][j] = c * a - n * b; M[1][j] = n * a + c * b
        M[0][3] += dx; M[1][3] += dy; M[2][3] += dz; return True
    def pose(s, id, at, rot):
        """Puts a thing that is placed already somewhere else: world metres, degrees (rx, ry, rz) in the order of Blender's Euler XYZ, as ctx.place does it."""
        it = s.item(id)
        if it is None: return False
        x, y, z = (math.radians(v) for v in rot); cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z); M = it["M"]
        R = ((cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx), (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx), (-sy, cy * sx, cy * cx))
        for i in range(3):
            for j in range(3): M[i][j] = R[i][j]
            M[i][3] = at[i]
        return True
    def swap(s, id, asset, params):
        it = s.item(id)
        if it is None or not cl.exists(asset): return False
        it["asset"], it["params"] = asset, dict(params); return True
    def take(s, id):
        """Takes a thing of another part out of the room: what is not at home today (canon). Before anything of mine is placed there."""
        it = s.item(id)
        if it is None: return False
        s.ctx.items.remove(it); return True
    def ajar(s, id, part, share):
        """Opens a drawer or a door by a share of its travel."""
        it = s.item(id)
        if it is None: return False
        o = it.get("open"); it["open"] = {**(o if isinstance(o, dict) else {}), part: share}; return True
