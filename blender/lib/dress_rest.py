"""Whole-room floors for the small things of the rooms without furniture yet (lane D, dress_rest): put a thing THERE in world metres, it moves to the nearest free place where it really rests.
Built on blender/lib/clutter.py (sizes, physics of lying, leaning, hanging). Used by blender/layout/<room>_parts/small.py. Test: cook/lanes/D/dress_rest/test.py <room>.

    from dress_rest import Room
    def place(ctx):
        s = Room(ctx, "f1_powder", seed=3)
        s.solid("toilet", 9.85, 0.86, 0.448, 0.766, 0.77, rot=90)      # what stands there already
        s.way((10.2, 1.4), (10.8, 2.5))                                # stays free to walk
        s.at("toy_car", 10.4, 0.6, yaw=30)                             # name of clutter.KINDS
        s.wall("small/photo_frame", "W", 1.9, 1.55, {"kind": "wall"}, roll=1.1)
        s.done()
Furniture that other builders add later is found in ctx.items and becomes a solid by itself: my things then step aside or stay away, nothing is cut."""
import json, math, os, random, re
import clutter as cl
from clutter import Item, KINDS, Board, Surface, Arr, block, disc, thing, rect, _rect, _area, _clip, _depth

ROOT = cl.ROOT; F1, F2, F3, G = 0.0, 3.40, 6.49, -0.40
# finished wall faces x0, x1, y0, y1 and the floor
RECT = {"f1_study": (0.10, 4.54, 0.10, 4.74, F1), "f1_mudhall": (9.46, 15.90, 2.66, 4.74, F1), "f1_powder": (9.46, 11.54, 0.10, 2.54, F1), "f1_laundry": (11.66, 15.90, 0.10, 2.54, F1), "garage": (16.10, 22.90, 1.30, 8.30, G),
        "f2_hall": (4.66, 15.90, 4.86, 6.34, F2), "f2_primary": (0.10, 5.54, 6.46, 11.70, F2), "f2_primary_bath": (0.10, 4.54, 3.26, 6.34, F2), "f2_hallbath": (5.66, 8.34, 6.46, 11.70, F2), "f2_kid": (8.46, 12.14, 6.46, 11.70, F2),
        "f2_guest": (12.26, 15.90, 6.46, 11.70, F2), "f2_office": (9.46, 15.90, 0.10, 4.74, F2), "f3_loft": (0.10, 12.94, 2.06, 9.74, F3)}
YAW = {"N": 0.0, "S": 180.0, "E": -90.0, "W": 90.0}; NRM = {"N": (0.0, 1.0), "S": (0.0, -1.0), "E": (1.0, 0.0), "W": (-1.0, 0.0)}       # out of the room, into the wall
BASE, SHOE = (0.015, 0.140), (0.027, 0.019)             # baseboard with its shoe moulding: how far into the room, how high
MINE = {}                                               # my kinds, seen only here: clutter.py has some of the same names for its own recipes
def _mine(name, *a, **k): old = KINDS.get(name); cl.thing(name, *a, **k); MINE[name] = KINDS.pop(name); old is not None and KINDS.update({name: old})
def _kind(name): return MINE.get(name) or KINDS.get(name)
_mine("bin_steel", "small/rest_bits", (0.262, 0.299), 0.62, foot=0.092, inner=(0.080, 0.0070), aim="any", p={"kind": "bin_steel"}, seeds=3); _mine("bin_bag", "small/rest_bits", (0.246, 0.274), 0.36, foot=0.078, inner=(0.062, 0.0105), aim="any", p={"kind": "bin_bag"}, seeds=3)
_mine("bin_pedal", "small/rest_bits", (0.206, 0.244, 0.283), 1.25, foot=(0.17, 0.17), com=0.4, p={"kind": "bin_pedal"}); _mine("kid_stool", "small/rest_bits", (0.355, 0.215, 0.205), 1.7, look=[({"colour": "mint"}, None), ({"colour": "paint_white"}, None), ({"colour": "sky"}, None)], bears=True, com=0.6, p={"kind": "kid_stool"})
_mine("dumbbell", "small/rest_bits", (0.236, 0.100, 0.087), 4.54, foot=(0.23, 0.048), aim="any", p={"kind": "dumbbell"}); _mine("lint", "small/rest_bits", (0.058, 0.044, 0.034), 0.002, foot=(0.02, 0.016), aim="any", seeds=4, p={"kind": "lint"}); _mine("tube", "small/rest_bits", (0.102, 0.0424, 0.043), 0.005, foot=(0.10, 0.006), aim="any", p={"kind": "tube"})
_mine("pawn", "small/rest_bits", (0.030, 0.051), 0.022, aim="any", many=True, p={"kind": "pawn"}); _mine("dart", "small/rest_bits", (0.070, 0.0137, 0.0137), 0.0013, foot=(0.06, 0.003), aim="any", many=True, look=[({"colour": "blue"}, None), ({"colour": "green"}, None)], p={"kind": "dart"}); _mine("submarine", "small/rest_bits", (0.139, 0.060, 0.091), 0.085, foot=(0.068, 0.020), com=0.4, aim="any", p={"kind": "submarine"})
_mine("loo_roll", "small/inside_bath", (0.114, 0.101), 0.115, foot=0.041, aim="any", bears=True, p={"kind": "toilet_roll"}, seeds=4); _mine("basketball", "small/balls", (0.239, 0.239), 0.60, foot=0.013, aim="any", p={"kind": "basketball"}); _mine("doormat", "small/doormat", (0.775, 0.476, 0.030), 2.16, foot=(0.74, 0.44), aim=0, spread=4, bears=False)
_mine("dog_bed", "small/dog_things", (0.830, 0.620, 0.164), 2.4, foot=(0.74, 0.54), aim="any", p={"kind": "bed"}, inner=(0.20, 0.17, 0.070)); _mine("cord_heap", "small/extension_cord", (1.06, 0.72, 0.030), 0.9, foot=(0.34, 0.34), aim="any", p={"kind": "heap"}); _mine("step_stool", "small/step_stool", (0.440, 0.520, 0.822), 5.2, com=0.44, p={}); _mine("bucket_blue", "small/bucket", (0.320, 0.315, 0.275), 0.62, foot=(0.19, 0.19), aim="any", p={"colour": "blue"}, seeds=2, inner=(0.085, 0.0085))
_mine("photo_off", "small/pinned", (0.32, 0.020, 0.42), 1.1, lean=(7, 11), aim=0, look=[({"art": 2}, None), ({"art": 1}, (0.42, 0.020, 0.32))], p={"kind": "photo_off"})
_mine("vacuum", "small/vacuum", (0.33, 0.36, 1.12), 6.2, aim="any", com=0.25); _mine("cushion", "living/pillow", (0.505, 0.505, 0.228), 0.65, aim="any", lift=0.1145, seeds=3, look=[({"kind": q}, None) for q in ("rust", "blue", "ochre", "green")], foot=(0.30, 0.30))
_mine("heap", "small/blanket", (1.19, 0.74, 0.155), 1.05, aim="any", look=[({"color": 0}, None), ({"color": 1}, None), ({"color": 2}, None)], seeds=2, foot=(0.8, 0.45), p={"kind": "heap"}); _mine("half_puzzle", "small/games", (0.42, 0.38, 0.004), 0.09, aim="any", foot=(0.30, 0.25), p={"kind": "puzzle"})
for _q, _s in {"craft": (0.60, 0.48, 0.03), "homework": (0.45, 0.33, 0.03), "gaming": (0.47, 0.26, 0.065), "office": (0.72, 0.36, 0.02), "pocket": (0.46, 0.30, 0.02)}.items(): _mine("set_" + _q, "small/desk_sets", _s, 0.3, aim="any", look=[({"n": 0}, None), ({"n": 1}, None)], p={"kind": _q})
_mine("tote_hook", "small/on_hook", (0.390, 0.095, 0.690), 0.42, parts=[cl.B(0.385, 0.090, -0.690, -0.290, 0, -0.050), cl.B(0.200, 0.050, -0.290, 0.004, 0, -0.026)], hang=True, look=[({"art": 0}, None), ({"art": 1}, None)], p={"kind": "tote"}); _mine("leash_hook", "small/on_hook", (0.085, 0.050, 0.655), 0.16, parts=[cl.B(0.085, 0.046, -0.652, 0.006, 0, -0.002)], hang=True, p={"kind": "leash"})
_mine("hamper", "closet/things", (0.452, 0.436, 0.516), 2.6, foot=(0.26, 0.26), com=0.42, aim="any", p={"kind": "hamper"}); _mine("suitcase", "closet/things", (0.385, 0.245, 0.622), 3.4, foot=(0.28, 0.15), com=0.5, p={"kind": "suitcase"}); _mine("hat", "closet/things", (0.272, 0.320, 0.112), 0.12, foot=(0.17, 0.20), aim="any", look=[({"n": 1}, None), ({"n": 0}, None)], p={"kind": "hat"})
_mine("belt", "closet/things", (0.090, 0.090, 0.039), 0.2, aim="any", look=[({"n": 0}, None), ({"n": 1}, None)], p={"kind": "belt"}); _mine("hand_towel", "small/inside_linen", (0.284, 0.198, 0.044), 0.19, bears=True, look=[({"n": i}, None) for i in range(4)], p={"kind": "hand_towel"}, seeds=3); _mine("washcloth", "small/inside_linen", (0.156, 0.150, 0.021), 0.045, bears=True, aim="any", look=[({"n": i}, None) for i in range(4)], p={"kind": "washcloth"}, seeds=3)
_mine("lotion", "small/inside_bath", (0.068, 0.056, 0.190), 0.26, foot=(0.060, 0.038), com=0.36, look=[({"n": i}, None) for i in range(3)], p={"kind": "lotion"}); _mine("comb", "small/inside_bath", (0.041, 0.179, 0.005), 0.014, aim="any", look=[({"n": i}, None) for i in range(3)], p={"kind": "comb"}); _mine("bouncy", "small/balls", (0.028, 0.028), 0.0115, foot=0.003, aim="any", look=[({"color": i}, None) for i in range(3)], p={"kind": "bouncy"})
_mine("pingpong", "small/balls", (0.040, 0.040), 0.0027, foot=0.003, aim="any", p={"kind": "pingpong"}); _mine("biscuit", "small/dog_things", (0.068, 0.116, 0.009), 0.0052, aim="any", foot=(0.02, 0.05), p={"kind": "biscuits"}, seeds=3); _mine("bobby_pin", "small/toiletries", (0.07, 0.12, 0.002), 0.0005, aim="any", foot=(0.02, 0.02), p={"kind": "bobby_pin"}, seeds=3)
_mine("paper_plane", "small/toys", (0.130, 0.278, 0.044), 0.0045, aim="any", foot=(0.03, 0.18), p={"kind": "paper_plane"}, seeds=3); _mine("wagon", "small/family_things", (0.034, 0.078, 0.040), 0.052, aim="any", p={"kind": "wagon"}); _mine("score", "study/sheet_music", (0.462, 0.306, 0.009), 0.16, aim="any", bears=True); _mine("bubble_wrap", "small/bubble_wrap", (0.354, 0.292, 0.053), 0.02, aim="any", foot=(0.24, 0.20), seeds=2)
LOG = {}                                                # room -> Room, for the tests
_H = _POSE = None

def openings(room):
    """[(wall letter, from, to, sill, head, id)] of the shell, on the faces of this room."""
    global _H
    if _H is None:
        with open(ROOT + "/spec/house.json", encoding="utf-8") as f: _H = json.load(f)
    x0, x1, y0, y1, z = RECT[room]; W = {w["id"]: w for w in _H["walls"]}; lev = "garage" if room == "garage" else room[:2]; out = []
    for o in _H["openings"]:
        w = W[o["wall"]]; (ax, ay), (bx, by) = w["a"], w["b"]; al = ay == by; c = ay if al else ax
        if w["level"] != lev and o["id"] != "door_garage_int": continue
        for side, flat, face, lo, hi in (("S", True, y0, x0, x1), ("N", True, y1, x0, x1), ("W", False, x0, y0, y1), ("E", False, x1, y0, y1)):
            if al == flat and abs(c - face) < 0.13 and o["from"] < hi and o["to"] > lo: out.append((side, o["from"], o["to"], o["sill"], o["head"], o["id"]))
    return out

_SIZE = re.compile(r'META\s*=\s*\{.*?"size"\s*:\s*[\[(]([^\])]+)[\])]', re.S); _meta = {}
def size_of(asset):
    if asset not in _meta:
        try:
            with open(f"{ROOT}/blender/assets/{asset}.py", encoding="utf-8") as f: _meta[asset] = tuple(float(v) for v in _SIZE.search(f.read()).group(1).split(","))
        except Exception: _meta[asset] = None
    return _meta[asset]

class Room:
    def __init__(s, ctx, room, seed=1, known=(), base=True, key=None, keep=(), area=None, z=None, walls="NSEW"):
        """known: assets whose places the part gives by hand with solid(). area: x0, x1, y0, y1, z for places that are no room (porch). walls: which sides are walls."""
        s.ctx, s.room, s.seed = ctx, room, seed; s.key = key or room.split("_", 1)[-1]; s.x0, s.x1, s.y0, s.y1, s.z = area or RECT[room]; s.z = s.z if z is None else z
        face = {"N": s.y1, "S": -s.y0, "E": s.x1, "W": -s.x0}; s.face = face; closed = [(*NRM[w], face[w]) for w in walls]
        s.b = Board(rect(s.x0, s.y0, s.x1, s.y1), s.z, closed); sf = Surface([s.b], zone="floor", keep=list(keep)); sf.users = [((s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2)]
        s.a = Arr(sf, seed, "rest_" + room); s.known = set(known); s.n = 0; s.fixed = 0; s.missing = []; s.rugs = []; s.drops = []; s.plan = {}; s.hung = set(); LOG[s.key] = s
        if base and area is None: s._baseboards(walls)
        for w, p, q, sill, head, _id in openings(room) if area is None else ():                              # nothing lies in a doorway, whichever room the door belongs to
            if sill > s.z + 0.2 or head < s.z + 1.5: continue
            f = s.face[w] if w in "NE" else -s.face[w]; d = 0.78 if q - p < 2.5 else 0.45; s.way((p, f), (q, f - d if w == "N" else f + d)) if w in "NS" else s.way((f, p), (f - d if w == "E" else f + d, q))
        s._others()

    # ------------------------------------------------------------ what is there already
    def solid(s, name, x, y, w, d, h, rot=0.0, z=0.0, bears=False):
        """A box that stands there: middle in plan, size, height, turned, z above the floor."""
        s._block(block(x, y, w, d, h, rot, z, name, bears)); return s.a.puts[-1]
    def round(s, name, x, y, r, h=0.5, z=0.0): s._block(disc(x, y, r, h, z, name)); return s.a.puts[-1]
    def rug(s, x, y, w, d, t, rot=0.0): q = s.solid("rug", x, y, w, d, t, rot, bears=True); s.rugs.append(q); return q
    def _block(s, t, b=None):
        a = s.a; b = b or s.b; n = len(a.puts); keep, a.puts = a.puts, []; tmp = Arr(Surface([b], taken=[t]), 0, "x"); q = tmp.puts[0]; q.board = b; a.puts = keep + [q]; a.where.setdefault(b, []).append((*q.c, q.rad, q)); assert len(a.puts) == n + 1
    def _baseboards(s, walls):
        for w in walls:
            lo, hi = (s.x0, s.x1) if w in "NS" else (s.y0, s.y1); cut = sorted((o[1] - 0.10, o[2] + 0.10) for o in openings(s.room) if o[0] == w and o[3] < s.z + 0.2 and o[4] > s.z + 0.5); u = lo; runs = []
            for p, q in cut + [(hi, hi)]:
                if p > u + 0.02: runs.append((u, min(p, hi)))
                u = max(u, q)
            for p, q in runs:
                for t, h in (BASE, SHOE):
                    m, L = (p + q) / 2, q - p; f = s.face[w]; x, y = (m, (f if w == "N" else -f) - (t / 2 if w == "N" else -t / 2)) if w in "NS" else ((f if w == "E" else -f) - (t / 2 if w == "E" else -t / 2), m)
                    s.solid("base", x, y, L if w in "NS" else t, t if w in "NS" else L, h)
    def _others(s):
        """Furniture of other topics that is placed before this part (small.py comes late in the alphabet)."""
        for it in getattr(s.ctx, "items", None) or []:
            a = it.get("asset", "")
            if a in s.known or a.split("/")[0] == "shell": continue
            z = size_of(a); M = it.get("M"); small = a.split("/")[0] in ("small", "kitchenware", "food") or a.startswith("living/book")
            if small:                                                     # small things that others have put on the floor: their measured size, where clutter knows it
                P = it.get("params") or {}; k = max((k for k in (*KINDS.values(), *MINE.values()) if k.asset == a and all(P.get(u) == v for u, v in k.p.items())), key=lambda k: len(k.p), default=None); z = k.size if k and len(k.size) == 3 else (k.size[0], k.size[0], k.size[1]) if k else None
            if not z or len(z) < 3 or M is None or z[2] < (0.002 if small else 0.04): continue
            x, y, h = float(M[0][3]), float(M[1][3]), float(M[2][3]) - s.z
            if not (s.x0 - 0.1 < x < s.x1 + 0.1 and s.y0 - 0.1 < y < s.y1 + 0.1 and -0.05 < h < 0.35) or math.hypot(float(M[0][2]), float(M[1][2])) > 0.1: continue
            c, n = float(M[0][0]), float(M[1][0]); k = math.hypot(c, n) or 1; c, n = c / k, n / k; bx, by = -n, c; w, d = z[0] * k, z[1] * k; off = 0.0; w, d = (min(w, 0.40), min(d, 0.40)) if a.startswith("green/") else (w, d)          # leaves are no obstacle, the pot is
            for p in "NSEW":                                              # its origin lies on a wall: the body stands in front of it
                nx, ny = NRM[p]
                if abs(nx * x + ny * y - s.face[p]) < 0.035 and nx * bx + ny * by > 0.7: off = -d / 2
            s.solid("#" + a, x + bx * off, y + by * off, w + 0.02, d + 0.02, z[2], math.degrees(math.atan2(n, c)), max(0.0, h))
    def way(s, a, b): s.a.keep.append(rect(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))
    def swing(s, hx, hy, w, a0, a1):
        """The floor a door sweeps: hinge, width of the leaf, from angle to angle (degrees, 0 = east, against the clock)."""
        n = 6; s.a.keep.append(cl._hull([(hx, hy)] + [(hx + w * math.cos(math.radians(a0 + (a1 - a0) * i / n)), hy + w * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]))
    def plane(s, name, x0, x1, y0, y1, z, walls="", top=None):
        """Another support: a window sill, a landing. z = absolute height of its upper side; walls: on which of its sides something closes it."""
        e = {"N": y1, "S": -y0, "E": x1, "W": -x0}; b = Board(rect(x0, y0, x1, y1), z, [(*NRM[w], e[w]) for w in walls], top, name); s.a.s.boards.append(b); return b

    # ------------------------------------------------------------ things that lie or stand
    def _item(s, name, look, seed, rng, flat=False):
        """flat: something will lie on it, so rather a sheet or a magazine without corners that curl up."""
        k = _kind(name)
        if k is None or not cl.exists(k.asset): s.missing.append(name); return None
        if look is None:
            old = KINDS.get(name); KINDS[name] = k
            try: return s.a.take({"thing": name, "again": True}, rng, flat=flat)
            finally: KINDS.pop(name) if old is None else KINDS.update({name: old})
        i = look % len(k.var); used = s.a.used.setdefault(k.asset, set()); p = json.dumps({**k.p, **k.var[i][0]}, sort_keys=True); free = [v for v in range(k.seeds) if (p, v) not in used] or [0]; q = seed if seed is not None else min(free, key=lambda v: k.shape(i, v).ear) if flat else free[0]; used.add((p, q % k.seeds)); return Item(k, i, q % k.seeds if seed is None else q)
    def _add(s, p, id, group=None):
        s.a.group += 1; p.group = s.a.group if group is None else group; return s.a.add(p, {"id": id} if id else None)
    def at(s, name, x, y, yaw=None, look=None, seed=None, id=None, r=0.30, over=False, on=None, b=None, way=True, inside=None, flat=False):
        """Name of KINDS at x, y with this angle, or as near as it can rest. over: it may lie across other things. on: only on that Put. way=False: may lie where people walk. None when nothing within r works."""
        a = s.a; s.n += 1; rng = a.rng("at", name, round(x, 3), round(y, 3), s.n); it = s._item(name, look, seed, rng, flat)
        if it is None: return None
        yaw = rng.uniform(0, 360) if yaw is None else yaw; b = b or (on.board if on is not None else s.b); may = [on] if on is not None else True if over else list(s.rugs) or None; g = rng.uniform(0, 6.28); lim = it.k.over if b is s.b or on is not None else None; N = 90
        for i in range(N):
            d = r * math.sqrt(i / N); u, v = x + d * math.cos(g + 2.39996 * i), y + d * math.sin(g + 2.39996 * i); w = yaw + (rng.gauss(0, 2 + 0.12 * i) if i else 0); p = a.settle(it, u, v, w, b, may, inside, keep=way and on is None, over=0.045 if over and it.k.tilt > 3 else lim)
            if p is None or (on is not None and on not in p.on) or a.dull(p, False): continue
            p.parallel = on is not None; return s._add(p, id, on.group if on is not None else None)
        a.left.append(f"{id or name}: no room at {x:.2f}, {y:.2f}"); return None
    def many(s, name, n, x, y, r, over=False, look=None, yaw=None, b=None, way=True, on=None):
        """n of them (or a list of names) dropped around x, y, denser in the middle."""
        names = [name] * n if isinstance(name, str) else list(name); rng = s.a.rng("many", names[0], round(x, 3), round(y, 3)); out = []
        for i, q in enumerate(names):
            d, f = r * abs(rng.gauss(0, 0.55)), rng.uniform(0, 6.283); p = s.at(q, x + d * math.cos(f), y + d * math.sin(f), None if yaw is None else yaw + rng.gauss(0, 14), look, over=over, r=0.10 + r / 2, b=b, way=way, on=on)
            if p: out.append(p)
        return out
    def stack(s, names, x, y, yaw, looks=None, b=None, loose=0.007, turn=5.0, ids=None, way=True):
        """From below to the top, each one a little beside and turned."""
        rng = s.a.rng("stack", names[0], round(x, 3), round(y, 3)); last = None; out = []
        for i, q in enumerate(names):
            L = looks[i] if looks else None; I_ = ids[i] if ids else None
            more = i < len(names) - 1
            if last is None: p = s.at(q, x, y, yaw, L, b=b, id=I_, way=way, flat=more)
            else:
                it = s._item(q, L, None, rng, more); p = None
                for t in range(40):
                    if it is None: break
                    c = cl._centre(last.top[0]) if last.top else last.c; w = last.yaw + rng.gauss(0, turn) / (1 + t / 12); e = cl._centre(it.s.foot); co, si = math.cos(math.radians(w)), math.sin(math.radians(w)); l = loose / (1 + t / 12)
                    v = s.a.settle(it, c[0] + rng.gauss(0, l) - e[0] * co + e[1] * si, c[1] + rng.gauss(0, l) - e[0] * si - e[1] * co, w, last.board, True, keep=False, over=0.03)
                    if v and last in v.on and v.tilt < 0.03 and abs(w - last.yaw) > 0.3: v.parallel = True; p = s._add(v, I_, last.group); break
                if p is None: s.a.left.append(f"{q}: does not stay on the stack")
            if p is None: return out
            out.append(p); last = p
            if last.top is None: break
        return out
    def into(s, T, name, look=None, id=None):
        """Drops a thing into the dish, box or basket T (a Put whose kind has an inside)."""
        if T is None or not T.item.k.inner: return None
        inn = T.item.k.inner; b = s.a.inner.get(T.tag)
        if b is None:
            c, q = math.cos(math.radians(T.yaw)), math.sin(math.radians(T.yaw)); poly = cl._ring(inn[0], 14, *T.c) if len(inn) == 2 else _rect(inn[0], inn[1], T.c[0], T.c[1], T.yaw); z = T.at[2] - T.item.k.lift + cl.AIR + inn[-1]; e = []
            for i in range(len(poly)): (ax, ay), (bx, by) = poly[i - 1], poly[i]; L = math.hypot(bx - ax, by - ay); n = ((by - ay) / L, (ax - bx) / L); e.append((n[0], n[1], n[0] * ax + n[1] * ay))
            b = Board(poly, z, e, None, T.tag); s.a.inner[T.tag] = b
        return s.at(name, T.c[0], T.c[1], None, look, id=id, r=0.12, over=True, b=b, way=False, inside=T)

    # ------------------------------------------------------------ things that lean, hang, stick
    def lean(s, name, wall, along, look=None, seed=None, id=None, of=None, b=None, r=0.12):
        """Leaning against a wall (letter) at x (N, S) or y (E, W), or against the thing `of` that leans or stands there."""
        a = s.a; s.n += 1; rng = a.rng("lean", name, along, s.n); it = s._item(name, look, seed, rng)
        if it is None: return None
        nx, ny = NRM[wall]; b = b or s.b; W = next((c for c in b.closed if abs(c[0] - nx) + abs(c[1] - ny) < 0.01), (nx, ny, s.face[wall]))
        for i in range(24):
            m = along + (rng.uniform(-1, 1) * r * i / 12 if i else 0); k = {"N": m, "S": m, "E": m, "W": -m}[wall]; p = a.stand_against(it, [W], b, k, rng, {}, None, None)
            if p: return s._add(p, id)
        a.left.append(f"{id or name}: cannot lean on {wall} at {along:.2f}"); return None
    def corner(s, name, c, look=None, id=None, seed=None):
        """Leaning in a corner of the room: "NE", "SW", ..."""
        a = s.a; s.n += 1; rng = a.rng("corner", name, c, s.n); it = s._item(name, look, seed, rng)
        if it is None: return None
        w = [next(q for q in s.b.closed if abs(q[0] - NRM[k][0]) + abs(q[1] - NRM[k][1]) < 0.01) for k in (c[1], c[0])]
        for _ in range(10):
            p = a.stand_against(it, w, s.b, 0.0, rng, {})
            if p: return s._add(p, id)
        a.left.append(f"{id or name}: cannot lean in the corner {c}"); return None
    def hang(s, name, wall, along, z, out, look=None, seed=None, id=None, turn=None):
        """On a hook: along the wall, z above the floor and `out` metres in front of it = the lowest point where a loop rests."""
        a = s.a; s.n += 1; rng = a.rng("hang", name, along, s.n); it = s._item(name, look, seed, rng)
        if it is None: return None
        nx, ny = NRM[wall]; f = s.face[wall] - out; x, y = (along, ny * f) if wall in "NS" else (nx * f, along)
        for t in range(10):
            v = (rng.gauss(0, 3.2) if turn is None else turn) * (1 - t / 11); p = a.make(it, (x, y, s.z + z - cl.AIR), (0.0, 0.0, YAW[wall] + v), s.b, None, parallel=True); p.lean = ("hook", 0)
            if a.fits(p, 0.002, keep=False): return s._add(p, id)
        a.left.append(f"{id or name}: no room on the hook at {along:.2f}"); return None
    def wall(s, asset, wall, along, z, params=None, roll=0.0, out=0.0, id=None, seed=None, open=None, yaw=0.0):
        """Fixed or stuck to a wall: its origin lies on the wall face (out metres in front). roll: degrees off the horizontal, z above the floor."""
        if not cl.exists(asset): s.missing.append(asset); return None
        f = s.face[wall] - out; nx, ny = NRM[wall]; at = (along, ny * f, s.z + z) if wall in "NS" else (nx * f, along, s.z + z); return s.raw(asset, at, (0.0, roll, YAW[wall] + yaw) if roll else YAW[wall] + yaw, params, id, seed, open)
    def raw(s, asset, at, rot=0.0, params=None, id=None, seed=None, open=None):
        if not cl.exists(asset): s.missing.append(asset); return None
        kw = {}; s.fixed += 1; id = f"sm_{s.key}_{id or asset.split('/')[-1] + str(s.fixed)}"
        if params: kw["params"] = dict(params)
        if seed is not None: kw["seed"] = seed
        if open: kw["open"] = open
        return s.ctx.place(asset, at=tuple(round(v, 5) for v in at), rot=rot, id=id, **kw) or id
    def plug(s, wall, along, path, kind="charger", up=True, n=0, zc=0.40, wound=False, id=None):
        """Something in the receptacle of the shell at `along` (cook/lanes/D/dress_rest/outlets.py lists them) and its cable over the floor through the world points path = [(x, y), ...]. The cable keeps other things off."""
        nx, ny = NRM[wall]; f = s.face[wall] - 0.0058; px, py = (along, ny * f) if wall in "NS" else (nx * f, along); ex, ey = {"N": (1, 0), "S": (-1, 0), "E": (0, -1), "W": (0, 1)}[wall]; h = zc + (0.0178 if up else -0.0178); loc = [[round((x - px) * ex + (y - py) * ey, 4), round((x - px) * nx + (y - py) * ny, 4)] for x, y in path]
        q = [(px - nx * 0.05, py - ny * 0.05)] + list(path)
        for (ax, ay), (bx, by) in zip(q, q[1:]): L = math.hypot(bx - ax, by - ay); s.solid("cable", (ax + bx) / 2, (ay + by) / 2, L + 0.012, 0.012, 0.005, math.degrees(math.atan2(by - ay, bx - ax)))
        if wound: s.round("cable", *path[-1], 0.13, 0.008)
        return s.raw("small/plugged", (px, py, s.z + h), YAW[wall], {"kind": kind, "n": n, "h": round(h, 4), "path": loc, "wound": wound}, id or f"plug_{wall.lower()}{int(along * 100)}")
    def drop(s, name, x, y, z, rot=(0, 0, 0), look=0, seed=0, id=None):
        """Let go in the air (z over the floor of the room), into a basket or a bucket. Where it comes to rest is computed by the real physics once and kept in blender/layout/dress_rest_poses.json (cook/lanes/D/dress_rest/poses.mjs)."""
        k = _kind(name)
        if k is None or not cl.exists(k.asset): s.missing.append(name); return
        s.drops.append((id or name, k, {**k.p, **k.var[look % len(k.var)][0]}, seed % k.seeds, (x, y, s.z + z), rot))
    def done(s):
        """Writes the lying, leaning, hanging and dropped things into the layout. A pose that the physics has corrected by a few millimetres is used as long as the plan has not changed."""
        global _POSE
        if _POSE is None:
            try:
                with open(ROOT + "/blender/layout/dress_rest_poses.json", encoding="utf-8") as f: _POSE = json.load(f)
            except Exception: _POSE = {}
        def pose(i, at, rot):
            s.plan[i] = [list(at), list(rot)]; q = _POSE.get(i) if not os.environ.get("DRESS_PLAN") else None
            return (tuple(q["at"]), tuple(q["rot"])) if q and max(abs(a - b) for a, b in zip(q["plan"][0] + q["plan"][1], list(at) + list(rot))) < 0.002 else (at, rot)
        real, box = s.ctx, s
        class Way:                                                        # clutter.put talks to this instead of the layout
            def place(self, asset, at, rot, id, **kw):
                r = tuple(rot) if isinstance(rot, (tuple, list)) else (0.0, 0.0, rot); a, r = (at, r) if id in box.hung else pose(id, tuple(at), r); return real.place(asset, at=a, rot=r if r[0] or r[1] else r[2], id=id, **kw)
        s.hung = {f"sm_{s.key}_{p.tag}" for p in s.a.things if p.lean and p.lean[0] == "hook"}; s.ids = cl.put(Way(), s.a, "sm_" + s.key)
        for n, k, p, seed, at, rot in s.drops:
            i = f"sm_{s.key}_{n}"; a, r = pose(i, at, rot); kw = {"params": p} if p else {}
            if k.seeds > 1: kw["seed"] = seed
            real.place(k.asset, at=a, rot=r, id=i, **kw)
        return s
