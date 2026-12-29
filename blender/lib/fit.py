"""Makes one room out of the things of many builders, without touching their files (lane D, fit_ground). One list per room: blender/layout/<room>_parts/fit.json, read by the fit.py beside it.

    {"leave": {"sm_x": "why"},                                          a double, or a thing nobody would put there: it is not built
     "move":  [{"id": "lgm_mug", "was": [13.128, 4.622], "to": [12.765, 4.655], "turn": 25, "why": "..."}],
     "set":   [{"id": "kd_x", "params": {"used": 0.3}, "why": "..."}],
     "add":   [{"id": "fit_x", "asset": "small/pen", "at": [x, y, z], "rot": 30, "params": {}, "seed": 2, "why": "..."}]}

move   was   where the other builder had put it, metres in the world (x, y or x, y, z). When it is not there any more (2 cm, or "near": metres), somebody has thought again: my move is left out and reported.
       to    the new place (x, y keeps the height; x, y, z) or  by: [dx, dy, dz]
       turn  degrees about the upright axis of the world, on top of what it had, or  yaw: the heading of its x axis in the world, whatever it had (with a larger "near" for things that dress_rest
             puts down where it finds room: they stand elsewhere as soon as anything in the room changes). tilt: [degrees, ax, ay]: afterwards leaned about a level axis (ax, ay) through its origin
       with  names (or beginnings with *) of things that lie in or on it and were placed in world metres: they go along as one stiff group. Things placed with on=<id> AFTER it follow by themselves.
set    params are laid over the old ones, open and scale replace (scale: a factor on what it had).
add    on=<id> is allowed; when that thing comes from a later part, mine waits for it. in/on numbers are in the frame of that thing.
The parts of a room run in the order of the alphabet. What stands there already is changed at once, everything placed after this part is changed the moment it is placed.
Works in the assembler and in cook/tools/layoutcheck.py (ctx.items) and in the preview scenes, which put objects down at once."""
import fnmatch, json, math, os

def _pos(M): return (M[0][3], M[1][3], M[2][3])
def _spin(M, turn, about, to):
    """M turned by `turn` degrees about the upright line through `about`, which itself goes to `to`."""
    M = M.copy(); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for j in range(4):
        a, b = M[0][j], M[1][j]
        if j == 3: a, b = a - about[0], b - about[1]
        M[0][j] = c * a - s * b + (to[0] if j == 3 else 0.0); M[1][j] = s * a + c * b + (to[1] if j == 3 else 0.0)
    M[2][3] += to[2] - about[2]; return M
def _lean(M, deg, ax, ay):
    """M leaned by deg about the level axis (ax, ay) through its own origin."""
    M = M.copy(); n = math.hypot(ax, ay) or 1.0; x, y = ax / n, ay / n; c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); k = 1 - c
    R = ((c + x * x * k, x * y * k, y * s), (x * y * k, c + y * y * k, -x * s), (-y * s, x * s, c))
    for j in range(3):
        v = (M[0][j], M[1][j], M[2][j])
        for i in range(3): M[i][j] = R[i][0] * v[0] + R[i][1] * v[1] + R[i][2] * v[2]
    return M
def _grow(M, f):
    M = M.copy(); f = f if isinstance(f, (list, tuple)) else (f, f, f)
    for i in range(3):
        for j in range(3): M[i][j] *= f[j]
    return M

class Fit:
    def __init__(self, ctx, plan, room):
        self.ctx, self.room, self.items, self.ids = ctx, room, getattr(ctx, "items", None), getattr(ctx, "ids", None)
        self.leave = dict(plan.get("leave", {})); self.move = {m["id"]: m for m in plan.get("move", [])}; self.set = {m["id"]: m for m in plan.get("set", [])}; self.wait = list(plan.get("add", []))
        self.along = {}                                   # name or pattern -> (turn, about, to) of the thing it goes along with
        self.put = ctx.place; self.seen = set(); self.busy = False
    def say(self, text):
        text = f"fit {self.room}: {text}"; r = getattr(self.ctx, "report", None)
        if isinstance(r, list): r.append(text)
        else: print(text)
    # ------------------------------------------------ one thing that is there, as a dict of ctx.items or as an object of a preview scene
    def item(self, id): return next((i for i in reversed(self.items) if i.get("id") == id), None) if isinstance(self.items, list) else None
    def obj(self, id):
        if isinstance(self.items, list): return None
        try: import bpy
        except ImportError: return None
        o = next((o for o in bpy.data.objects if id in (o.get("iid"), o.get("inst"))), None)
        if o is not None: bpy.context.view_layer.update()
        return o
    def matrix(self, id):
        i = self.item(id)
        if i is not None: return i["M"]
        o = self.obj(id); return o.matrix_world.copy() if o is not None else None
    def write(self, id, M):
        i = self.item(id)
        if i is not None: i["M"] = M
        else:
            o = self.obj(id)
            if o is not None: o.matrix_world = M
        if isinstance(self.ids, dict): self.ids[id] = M
    def drop(self, id):
        i = self.item(id)
        if i is not None: self.items.remove(i); return     # its name stays in ctx.ids: what was to lie on it still finds the place, and nobody else gets the name
        o = self.obj(id)
        if o is not None: M = o.matrix_world.copy(); M[2][3] -= 1000.0; o.matrix_world = M
    # ------------------------------------------------
    def treat(self, id):
        """Everything the list says about this one thing, once."""
        if id in self.seen or id is None: return
        M = self.matrix(id)
        if M is None: return
        self.seen.add(id)
        if id in self.leave: self.drop(id); return
        m, s = self.move.get(id), self.set.get(id)
        if m is not None:
            here = _pos(M); was = m.get("was", here[:2]); far = max(abs(a - b) for a, b in zip(here, was))
            if far > m.get("near", 0.02): self.say(f"{id} is not where it was ({', '.join(f'{x:.3f}' for x in here)} and not {', '.join(f'{x:.3f}' for x in was)}): left as it is, look at my note again")
            else:
                to = [a + b for a, b in zip(here, [*m["by"], 0.0, 0.0][:3])] if "by" in m else [*m["to"], here[2]][:3] if len(m["to"]) == 2 else list(m["to"])
                turn = m["yaw"] - math.degrees(math.atan2(M[1][0], M[0][0])) if "yaw" in m else m.get("turn", 0.0); N = _spin(M, turn, here, to)
                if "tilt" in m: N = _lean(N, *m["tilt"])
                for q in m.get("with", []): self.along[q] = (turn, here, to)
                M = N; self.write(id, M)
                for q in m.get("with", []):
                    for k in self.names(q): self.follow(k)
        else: self.follow(id)
        if s is not None:
            i = self.item(id)
            if "scale" in s: self.write(id, _grow(self.matrix(id), s["scale"]))
            if i is not None:
                if "params" in s: i["params"] = {**(i.get("params") or {}), **s["params"]}
                if "open" in s: i["open"] = {**i["open"], **s["open"]} if isinstance(i.get("open"), dict) and isinstance(s["open"], dict) else s["open"]
    def names(self, q): return [i["id"] for i in self.items if fnmatch.fnmatchcase(i["id"], q)] if isinstance(self.items, list) else ([q] if self.obj(q) is not None else [])
    def follow(self, id):
        if id in self.move or id in self.leave: return
        for q, (turn, about, to) in self.along.items():
            if fnmatch.fnmatchcase(id, q) and ("follow", id) not in self.seen: self.seen.add(("follow", id)); self.write(id, _spin(self.matrix(id), turn, about, to)); return
    def add(self):
        """Puts down what I add, as far as the thing it stands on is there."""
        rest = []
        for t in self.wait:
            on = t.get("on")
            if on is not None and isinstance(self.ids, dict) and on not in self.ids: rest.append(t); continue
            r = t.get("rot", 0); r = tuple(r) if isinstance(r, list) else r; k = {q: t[q] for q in ("scale", "open", "seed") if q in t}
            self.put(t["asset"], at=tuple(t["at"]), rot=r, id=t["id"], on=on, params=dict(t.get("params", {})), **k)
        self.wait = rest
    def place(self, asset, *a, **k):
        """Stands in for ctx.place while the later parts are at work."""
        got = self.put(asset, *a, **k)
        if isinstance(self.items, list): id = self.items[-1].get("id") if self.items else None
        else: id = k.get("id")
        self.treat(id)
        if self.wait and not self.busy:
            self.busy = True
            try: self.add()
            finally: self.busy = False
        return got

def apply(ctx, file, room=None):
    """Called by <room>_parts/fit.py with its own __file__."""
    here = os.path.dirname(os.path.abspath(file)); room = room or os.path.basename(here).replace("_parts", "")
    with open(os.path.join(here, "fit.json"), encoding="utf-8") as f: plan = json.load(f)
    F = Fit(ctx, plan, room)
    for id in [*F.leave, *F.move, *F.set]: F.treat(id)      # what is there already; with a preview scene the names it does not know are skipped
    F.add(); ctx.place = F.place; ctx.fit = F; return F
