"""Shared helpers of the scene pipeline: paths, hashes, the node tree the pipeline works on, caches, materials, sky.
Scripts in this folder run through  node tools/bl.mjs blender/scene/<script>.py -- args  (or tools/build.mjs). See blender/README.md.
"""
import ast, bpy, contextlib, glob, hashlib, io, json, math, os, re, sys, time, traceback
import numpy as np
from mathutils import Matrix, Vector

_here = os.path.dirname(os.path.abspath(__file__))
for _p in (_here, os.path.dirname(_here), os.path.join(os.path.dirname(_here), "lib"), os.path.join(os.path.dirname(_here), "shell")):
    if _p not in sys.path: sys.path.insert(0, _p)
import hl, mats  # noqa: E402

ROOT = hl.ROOT
BUILD, SCENE, CACHE = f"{ROOT}/build", f"{ROOT}/build/scene", f"{ROOT}/build/cache"
VERSION = "1"                    # raise it when the meaning of cached files changes
LAMP = 0.04                      # Blender watts per electrical watt of an LED lamp (100 lm). See blender/README.md, "Light units"
T0 = time.time()

def log(*a): print(f"[{time.time() - T0:6.1f}]", *a, flush=True)

# ------------------------------------------------------------------ files
def sha(*parts):
    h = hashlib.sha1()
    for p in parts: h.update(p if isinstance(p, bytes) else json.dumps(p, sort_keys=True, default=str).encode())
    return h.hexdigest()[:16]

_sig = {}
def file_sig(*paths):
    """Hash of the contents of some files (missing files count as empty)."""
    out = []
    for p in paths:
        if p not in _sig:
            try: _sig[p] = hashlib.sha1(open(p, "rb").read()).hexdigest()
            except OSError: _sig[p] = ""
        out.append(_sig[p])
    return sha(out)

def write_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "wb") as f: f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
    for i in range(360):
        try: os.replace(tmp, path); return
        except PermissionError:
            if i >= 6:                                    # the finder of overlaps (cook/tools/clash.mjs) keeps rooms open for minutes: node lets an open file be renamed, so the old one steps aside (the dining room was lost on 26 Dec 19:37)
                old = f"{path}.{os.getpid()}.{i}.old"
                try: os.rename(path, old)
                except OSError: pass
                else:
                    os.replace(tmp, path)
                    try: os.remove(old)
                    except OSError: pass
                    return
            time.sleep(0.5)           # a reader has it open (Windows); 5 s were too short on the full machine, the loft was lost that way on 26 Dec
    os.replace(tmp, path)

def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return default

def house():
    with open(f"{ROOT}/spec/house.json", encoding="utf-8") as f: return json.load(f)

def args_after_dashes(): return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

def asked_to_stop():
    """node tools/job.mjs stop"""
    return bool(os.environ.get("HOUSE_JOB")) and os.path.exists(os.environ["HOUSE_JOB"] + ".stop")

def base(name): return re.sub(r"\.\d{3,}$", "", name)

INDOOR = [r["id"] for r in house()["rooms"]]
def is_outdoor(room): return room not in INDOOR

# ------------------------------------------------------------------ materials
def stub_material(name):
    """Empty material with the right name. Assembling needs names only: no images are loaded, caches stay small and never go stale."""
    m = bpy.data.materials.get(name)
    if m is None: m = bpy.data.materials.new(name); m.use_fake_user = False
    return m

class StubMats:
    """Stands in for lib/mats.py while assets are built."""
    get = staticmethod(stub_material)
    defs = staticmethod(mats.defs)

def material_type(name): return mats.defs().get(name, {}).get("type", "standard")

_mean, _mean_file = None, f"{CACHE}/colours.json"
def mean_colour(name):
    """Mean base colour of a material, linear. Kept on disk, because it needs every texture once."""
    global _mean
    if _mean is None: _mean = read_json(_mean_file, {})
    d = mats.defs().get(name, {}); f = (d.get("maps") or {}).get("col"); p = f"{ROOT}/{f}" if f else None
    if not p or not os.path.exists(p): return mats.lin(d.get("color") or [0.6, 0.6, 0.6])[:3]
    key = f"{f}|{os.path.getsize(p)}"
    if key not in _mean:
        im = bpy.data.images.load(p); im.colorspace_settings.name = "Non-Color"; k = im.channels; im.scale(64, 64); a = np.empty(64 * 64 * k, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(-1, k); w = np.maximum(a[:, 3:4], 0) + 1e-4 if k == 4 else np.ones((len(a), 1)); a = a[:, :3] if k >= 3 else np.repeat(a[:, :1], 3, 1)
        a = np.where(a <= 0.04045, a / 12.92, ((np.maximum(a, 0) + 0.055) / 1.055) ** 2.4); _mean[key] = [round(float(x), 5) for x in (a * w).sum(0) / w.sum()]; write_atomic(_mean_file, json.dumps(_mean))
    return [a * b for a, b in zip(_mean[key], mats.lin(d.get("tint") or [1, 1, 1]))]

def flat_material(name):
    """Plain matt surface in the mean colour of a material. What a light map gets by reflection does not depend on grain or gloss, and Cycles is about twice as fast without them."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfDiffuse"); c = [min(max(x, 0), 0.95) for x in mean_colour(name)]; k = mats.cloth_share(name, mats.defs().get(name, {})); b.inputs[0].default_value = (*[x * (1 - k) for x in c], 1)
    if k > 0: mats.through_cloth(nt, b.outputs[0], c, k, o)          # curtains and shades glow, as in the app
    else: nt.links.new(b.outputs[0], o.inputs[0])
    return m

SEE_THROUGH = {"glass", "water", "foliage", "decal"}
def realize_materials(dark_lamps=True, flat=False):
    """Turns the named stubs of a loaded scene into real node materials (lib/mats.py). dark_lamps: emissive ones do not emit. flat: see flat_material (bakes)."""
    n = 0
    for m in list(bpy.data.materials):
        if m.users == 0 or m.get("_real") or m.name.startswith("_"): continue
        name = base(m.name); have = bpy.data.materials.get(name)
        if have is None or not have.get("_real"):
            if have is not None: have.name = "stub:" + name
            d = mats.defs().get(name); plain = flat and d is not None and d.get("type", "standard") not in SEE_THROUGH and not d.get("alpha")
            try: have = flat_material(name) if plain else mats.get(name)
            except Exception as e:                                         # a picture that cannot be read, a number that is a word: grey instead of no light at all
                log(f"material {name} failed, it is plain grey here: {e!r}"); have = bpy.data.materials.get(name) or bpy.data.materials.new(name); have.use_nodes = True; have.node_tree.nodes.clear(); b, o = have.node_tree.nodes.new("ShaderNodeBsdfDiffuse"), have.node_tree.nodes.new("ShaderNodeOutputMaterial"); b.inputs[0].default_value = (0.5, 0.5, 0.5, 1); have.node_tree.links.new(b.outputs[0], o.inputs[0])
            have["_real"] = 1; n += 1
            if dark_lamps and have.node_tree:
                b = next((x for x in have.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
                if b: b.inputs["Emission Strength"].default_value = 0
        if m is not have: m.user_remap(have)
    return n

# ------------------------------------------------------------------ node tree
class Node:
    """One object, free of Blender's scene graph: assets are built once and placed many times without copying objects."""
    __slots__ = ("name", "mesh", "M", "parent", "children", "hs", "id", "asset", "room", "group", "shadow", "col", "planar", "root", "src", "unwrap")
    def __init__(self, name, mesh=None, M=None):
        self.name, self.mesh, self.M = name, mesh, M if M is not None else Matrix.Identity(4)
        self.parent, self.children, self.hs, self.id, self.asset, self.room, self.group = None, [], None, None, None, None, None
        self.shadow, self.col, self.planar, self.root, self.src, self.unwrap = True, False, False, False, None, 0.0
    def add(self, c): c.parent = self; self.children.append(c); return c
    def walk(self):
        yield self
        for c in self.children: yield from c.walk()
    def world(self):
        m = self.M; p = self.parent
        while p is not None: m = p.M @ m; p = p.parent
        return m
    def clone(self):
        n = Node(self.name, self.mesh, self.M.copy()); n.hs = dict(self.hs) if self.hs else None
        for k in ("id", "asset", "room", "group", "shadow", "col", "planar", "root", "src", "unwrap"): setattr(n, k, getattr(self, k))
        for c in self.children: n.add(c.clone())
        return n

def no_number(c): raise ValueError(f"{c} is no number")          # a browser cannot read these

def from_objects(objs, report=None):
    """Blender objects -> list of root Nodes. Reads hs, id, room, group, lm_planar and collider names."""
    objs = list(objs); own = set(objs); kids = {}; roots = []
    for o in objs:
        if o.parent in own: kids.setdefault(o.parent, []).append(o)
        else: roots.append(o)
    def make(o, room):
        n = Node(base(o.name), o.data if o.type == "MESH" else None, (o.matrix_parent_inverse @ o.matrix_basis) if o.parent else o.matrix_basis.copy())
        room = o.get("room", room); n.room = room; n.group = o.get("group"); n.id = o.get("id"); n.planar = bool(o.get("lm_planar")); n.unwrap = float(o.get("lm_unwrap") or 0); n.shadow = bool(o.visible_shadow); n.col = n.name.startswith("col_")
        if o.type not in ("MESH", "EMPTY") and report is not None: report.append(f"{o.name}: type {o.type} is not exported")
        if o.type == "MESH" and len(o.modifiers) and report is not None: report.append(f"{o.name}: modifiers are not applied")
        if "hs" in o:
            try:
                n.hs = json.loads(o["hs"], parse_constant=no_number)
                if not isinstance(n.hs, dict): raise ValueError(f"it is {type(n.hs).__name__}, not a dictionary")
            except (ValueError, TypeError) as e: n.hs = None; report is not None and report.append(f"{o.name}: bad hs ({e})")
        if n.hs and n.hs.get("group"): n.group = n.hs["group"]
        if "opening" in o and n.id is None: n.id = o["opening"]; n.src = "opening"
        for c in kids.get(o, []): n.add(make(c, room))
        if n.src == "opening" and any(c.id == n.id for c in n.walk() if c is not n): n.id = n.src = None        # the leaf itself carries the id
        return n
    return [make(o, None) for o in roots]

def pose(node, amount):
    """Rest pose of the joints below a node: a number 0..1 for all, or {part name: 0..1}. hs min/max move along, so 0 stays the pose in the file."""
    for n in node.walk():
        h = n.hs or {}; j = h.get("joint")
        if j not in ("hinge", "slide", "toggle", "rotary"): continue
        k = amount
        if isinstance(amount, dict): k = next((amount[x] for x in (n.name, h.get("name"), h.get("part"), n.id) if x in amount), None)
        if not k: continue
        lo, hi = h.get("min", 0), h.get("max", 0); v = lo + (hi - lo) * float(k); a = hl.AX[h.get("axis", "z")]
        n.M = n.M @ (Matrix.Translation(a * v) if j == "slide" else Matrix.Rotation(math.radians(v), 4, a))
        h["min"], h["max"] = round(lo - v, 5), round(hi - v, 5)
        if "detents" in h: h["detents"] = [round(d - v, 5) for d in h["detents"]]

def purge(objs):
    for o in objs: bpy.data.objects.remove(o)

# ------------------------------------------------------------------ building with a cache of .blend files
class Ear(io.TextIOBase):
    """Passes everything on that is printed and keeps the lines that speak of trouble: some loaders catch the errors of their parts and only print them."""
    WORDS = re.compile(r"\b(failed|failure|broken|missing|unknown|not found|skipped|left out|bad|error|traceback)\b", re.I)
    def __init__(self, other): self.other, self.rest, self.heard = other, "", []
    def write(self, s):
        self.other.write(s); *lines, self.rest = (self.rest + s).split("\n")
        for x in lines:
            x = x.strip()
            if x and self.WORDS.search(x) and x not in self.heard and len(self.heard) < 40: self.heard.append(x[:240])
        return len(s)
    def flush(self): self.other.flush()
    def writable(self): return True

def last_good(key, label, params):
    """The newest cached result of the same thing with the same parameters, for the time in which its present version does not work: (key, when) or None."""
    d, name = os.path.split(f"{CACHE}/{key}"); found = []
    for f in glob.glob(f"{d}/{name.rsplit('_', 1)[0]}_*.blend"):
        n = read_json(f[:-6] + ".notes.json")
        if n is None and params is None: found.append((os.path.getmtime(f), f)); continue          # shell modules from before there were notes: the name is enough
        if n is not None and n.get("label") == label and n.get("params") == sha(params) and not n.get("notes"): found.append((os.path.getmtime(f), f))
    if not found: return None
    t, f = max(found); return f"{os.path.relpath(f, CACHE)[:-6]}".replace("\\", "/"), time.strftime("%d %b %H:%M", time.localtime(t))

DEATHS = 2                       # times a builder may take the whole of Blender down before it is left alone
class Attempt:
    """A file that is open while a builder runs. An error in Python is caught; a crash of Blender is not, and again.mjs would start the same crash up to forty times. Windows
    does not let anybody rename a file that another process has open: one that can be renamed belongs to a process that died in the middle of this builder."""
    def __init__(self, key, label):
        self.key, self.path, self.file = key, f"{CACHE}/{key}.{os.getpid()}.building", None; lib = max(os.path.getmtime(f"{ROOT}/blender/lib/{m}.py") for m in ("hl", "mats"))
        for f in glob.glob(f"{CACHE}/{key}.*.building"):
            try: os.replace(f, f[:-9] + ".died")
            except OSError: pass                                                                    # somebody is building it right now
        n = sum(os.path.getmtime(f) > lib for f in glob.glob(f"{CACHE}/{key}.*.died"))              # with another library it gets a new chance
        if n >= DEATHS: raise RuntimeError(f"Blender died {n} times while it was being built (or was stopped in the middle). It is tried again after a change of its file or of the library, or with --fresh")
        if n: log(f"{label}: Blender died here before, once more")
        os.makedirs(os.path.dirname(self.path), exist_ok=True); self.file = open(self.path, "w"); self.file.write(label); self.file.flush()
    def over(self):
        """It came back, with a result or with an error."""
        if self.file: self.file.close()
        for f in [self.path, *glob.glob(f"{CACHE}/{self.key}.*.died")]:
            try: os.remove(f)
            except OSError: pass

def build_cached(key, builder, label, report, fresh=False, params=None):
    """Runs builder() (returns root objects) or loads its result from build/cache/<key>.blend. Returns root Nodes; the objects themselves are gone.
    What was printed about broken parts is kept next to the cache file (<key>.notes.json) and goes into the report every time."""
    path = f"{CACHE}/{key}.blend"; before = set(bpy.data.objects); t = time.time(); hit = os.path.exists(path) and not fresh
    if hit:
        try:
            with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = src.objects
        except OSError as e: log("cache unreadable, building again:", path, e); hit = False
    if not hit:
        if fresh: [os.remove(f) for f in glob.glob(f"{CACHE}/{key}.*.died")]
        ear = Ear(sys.stdout); attempt = Attempt(key, label)
        try:
            with contextlib.redirect_stdout(ear): builder()
            hl.update(); objs = [o for o in bpy.data.objects if o not in before]; tmp = f"{path}.{os.getpid()}.tmp"; bpy.data.libraries.write(tmp, set(objs), compress=True); os.replace(tmp, path)
        except (Exception, SystemExit) as e:
            purge([o for o in bpy.data.objects if o not in before])
            if isinstance(e, SystemExit): raise RuntimeError(f"it called exit({e.code!r})") from e
            raise
        finally: attempt.over()
        write_atomic(f"{CACHE}/{key}.notes.json", json.dumps({"label": label, "params": sha(params), "notes": ear.heard, "seconds": round(time.time() - t, 1)}))
    report += [f"{label}: said \"{x}\"" for x in (read_json(f"{CACHE}/{key}.notes.json") or {}).get("notes", [])]
    objs = [o for o in bpy.data.objects if o not in before]; canonical_materials()
    notes = []; roots = from_objects(objs, notes); purge(objs); report += [f"{label}: {x}" for x in notes[:20]]
    if not hit or time.time() - t > 3: log(f"{'loaded' if hit else 'built'} {label} in {time.time() - t:.1f} s, {len(objs)} objects")
    return roots

def canonical_materials():
    """Appending a cache file makes 'oak.001' next to 'oak': one material per name."""
    for m in list(bpy.data.materials):
        b = base(m.name)
        if b == m.name: continue
        have = bpy.data.materials.get(b)
        if have is None: m.name = b
        else: m.user_remap(have); bpy.data.materials.remove(m)

def asset_file(path): return f"{ROOT}/blender/assets/{path}.py"
def asset_key(path, params):
    """Unchanged file + pack helpers + params = same key. hl.py is left out on purpose (use --fresh after a change of the library)."""
    f = asset_file(path); usual = [f, *sorted(glob.glob(os.path.dirname(f) + "/*_common.py"))]; more = helpers(*usual); return f"assets/{path.replace('/', '__')}_{sha(VERSION, file_sig(*usual), params, *([file_sig(*more)] if more else []))}"

_reads, _where = {}, {}
def _named(f):
    """Files of the project that a Python file names: modules it imports, assets it loads, data it reads. Best effort, from the text alone."""
    if f in _reads: return _reads[f]
    out = _reads[f] = set()
    try: tree = ast.parse(open(f, encoding="utf-8").read())
    except (OSError, ValueError, SyntaxError): return out
    if not _where:
        for p in glob.glob(f"{ROOT}/blender/assets/*/*.py") + glob.glob(f"{ROOT}/blender/lib/*.py") + glob.glob(f"{ROOT}/blender/shell/*.py"): _where.setdefault(os.path.basename(p)[:-3], []).append(p.replace("\\", "/"))
    here = os.path.dirname(f).replace("\\", "/")
    def module(name):
        name = name.split(".")[-1]
        if name in ("hl", "mats", "layout_parts"): return
        found = _where.get(name, []); near = [p for p in found if os.path.dirname(p) == here]; out.update(near or found[:1])
    for n in ast.walk(tree):
        if isinstance(n, ast.Import): [module(a.name) for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.module: module(n.module)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 200:
            if re.search(r"[\w\-]\.(json|npz|npy|csv|txt|py)$", n.value): out.update(q for b in (here, here + "/_data", f"{ROOT}/blender/assets", ROOT) for q in [os.path.normpath(f"{b}/{n.value.lstrip('/')}").replace("\\", "/")] if os.path.isfile(q))
            elif re.fullmatch(r"[a-z_]+/[\w]+", n.value) and os.path.isfile(asset_file(n.value)): out.add(asset_file(n.value))
    out.discard(f); return out

def helpers(*files):
    """Everything these files pull in, over any number of steps, without themselves. A change in there builds the asset anew as well."""
    seen, todo = {f.replace("\\", "/") for f in files}, list(files)
    while todo:
        for p in _named(todo.pop().replace("\\", "/")):
            if p not in seen: seen.add(p); todo.append(p)
    return sorted(seen - {f.replace("\\", "/") for f in files})

def triangle_ids(P):
    """A number per triangle (T,3,3) that survives a new assembly: its place, to 1 mm."""
    q = np.rint(P.astype(np.float64).mean(1) * 1000).astype(np.int64); return q[:, 0] * 73856093 ^ q[:, 1] * 19349663 ^ q[:, 2] * 83492791

def bake_id(npz):
    """Identity of a bake target: maps stay valid while the lightmapped surfaces and their places in the atlas stay the same (to 0.5 mm)."""
    r = lambda a, k: np.rint(np.asarray(a, np.float64) * k).astype(np.int32).tobytes(); S = int(npz["size"]); return sha(S, r(npz["P"], 2000), r(npz["uv"], S * 4), r(npz["rects"], 1), np.asarray(npz["chart"], np.int32).tobytes(), np.asarray(npz["inner"], np.uint8).tobytes())

# ------------------------------------------------------------------ geometry
_geo = {}
def geometry(me):
    """Corner data of a mesh as triangles, in its own space: P (T,3,3), N (T,3,3), UV (T,3,2), V (T,3) vertex numbers, MI (T) material slot."""
    g = _geo.get(me.name)
    if g is not None: return g
    me.calc_loop_triangles(); T = len(me.loop_triangles); nv, nl = len(me.vertices), len(me.loops)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    V = np.empty(T * 3, np.int32); me.loop_triangles.foreach_get("vertices", V); L = np.empty(T * 3, np.int32); me.loop_triangles.foreach_get("loops", L)
    MI = np.empty(T, np.int32); me.loop_triangles.foreach_get("material_index", MI)
    nr = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get("vector", nr); nr = nr.reshape(-1, 3)
    layer = me.uv_layers.get("UVMap") or (me.uv_layers[0] if len(me.uv_layers) else None); uv = np.zeros(nl * 2, np.float32)
    if layer is not None: layer.uv.foreach_get("vector", uv)
    nr = np.where(np.isfinite(nr).all(1, keepdims=True), nr, np.float32((0, 0, 1))); uv = np.nan_to_num(uv, nan=0.0, posinf=0.0, neginf=0.0)
    g = (co[V].reshape(-1, 3, 3), nr[L].reshape(-1, 3, 3), uv.reshape(-1, 2)[L].reshape(-1, 3, 2), V.reshape(-1, 3), MI)
    _geo[me.name] = g; return g

FAR = 3000.0                     # metres: nothing in this house is larger or further away
def sound_matrix(M):
    """Can this matrix be used and turned around? One that is squashed to nothing, or holds a number that is none, takes a whole room down."""
    a = np.array(M, np.float64); return bool(np.isfinite(a).all() and np.abs(a[:3, 3]).max() < FAR and 1e-12 < abs(np.linalg.det(a[:3, :3])) < 1e9)

def sort_out(roots, report):
    """Takes what is broken out of a freshly built tree and says so, so that the rest of the asset (and of the room) stays."""
    def visit(n):
        if not sound_matrix(n.M): report.append(f"{n.name}: its place is broken ({'a number that is none' if not np.isfinite(np.array(n.M)).all() else 'squashed or far away'}), left out with everything on it"); return False
        if n.mesh is not None and len(n.mesh.polygons):
            P = geometry(n.mesh)[0]
            if len(P) and not (np.isfinite(P).all() and np.abs(P).max() < FAR): report.append(f"{n.name}: mesh with broken corners ({int((~np.isfinite(P)).any((1, 2)).sum())} of {len(P)} triangles), left out"); n.mesh = None
        n.children = [c for c in n.children if visit(c)]; return True
    return [n for n in roots if visit(n)]

def transform(P, N, M):
    """Moves corner data by a 4x4 matrix. Mirrored matrices flip the winding (returned as an index order for the corners)."""
    m = np.array(M, np.float64); A = m[:3, :3]; P2 = (P.reshape(-1, 3) @ A.T + m[:3, 3]).reshape(P.shape); C = np.linalg.inv(A).T
    N2 = N.reshape(-1, 3) @ C.T; N2 /= np.maximum(np.linalg.norm(N2, axis=1, keepdims=True), 1e-12); N2 = N2.reshape(N.shape)
    order = (0, 2, 1) if np.linalg.det(A) < 0 else (0, 1, 2)
    return P2, N2, order

# ------------------------------------------------------------------ sky and sun
def kelvin(T):
    """Linear sRGB of a black body, luminance 1. Same fit as app/src/world/light.js."""
    T = min(max(T, 1700), 15000); t = 1000 / T; t2, t3 = t * t, t ** 3
    x = -0.2661239 * t3 - 0.234358 * t2 + 0.8776956 * t + 0.17991 if T < 4000 else -3.0258469 * t3 + 2.1070379 * t2 + 0.2226347 * t + 0.24039; x2, x3 = x * x, x ** 3
    y = -1.1063814 * x3 - 1.3481102 * x2 + 2.18555832 * x - 0.20219683 if T < 2222 else -0.9549476 * x3 - 1.37418593 * x2 + 2.09137015 * x - 0.16748867 if T < 4000 else 3.081758 * x3 - 5.8733867 * x2 + 3.75112997 * x - 0.37001483
    X, Z = x / y, (1 - x - y) / y
    return (max(0, 3.2404542 * X - 1.5371385 - 0.4985314 * Z), max(0, -0.969266 * X + 1.8760108 + 0.041556 * Z), max(0, 0.0556434 * X - 0.2040259 + 1.0572252 * Z))

HDR = f"{ROOT}/assets-src/hdri/kloofendal_38d_partly_cloudy_puresky/kloofendal_38d_partly_cloudy_puresky_4k.hdr"
SUN = (4.1, 3.75, 3.25)          # irradiance on a surface facing the sun, same numbers as app/src/render/config.js 'afternoon'
SKY_CLIP = 24.0                  # brighter pixels of the photo are its sun; the sun is a lamp of its own
SKY_E = 0.66                     # irradiance of the open sky on level ground (about 15 % of the sun's 3.8, a bright day with some clouds)

def sky_facts():
    """What lights the house from outside: {hdr, gain, turn, clip, sun, toSun, sh, key}. spec/sky.json (tools/sky_make.mjs) decides.
    Without it the raw Poly Haven photo is measured here and the result kept in build/sky.json (pack.mjs reads the same two files)."""
    s = read_json(f"{ROOT}/spec/sky.json")
    if s and os.path.exists(f"{ROOT}/{s['hdr']}"):
        p = f"{ROOT}/{s['hdr']}"; return {"key": sha(s, os.path.getsize(p)), "sun": [c * s["sunIntensity"] for c in s["sunColor"]], "toSun": s["toSun"], "clip": SKY_CLIP, "hdr": p, "gain": s.get("skyIntensity", 1.0), "turn": math.radians(s.get("rotation", 0)), "sh": s.get("sh"), "angle": s.get("sunAngle", 0.533)}
    key = sha(VERSION, HDR, os.path.getsize(HDR) if os.path.exists(HDR) else 0, SUN, SKY_CLIP, SKY_E, "a"); path = f"{BUILD}/sky.json"; old = read_json(path)
    if old and old.get("key") == key: return old
    to = np.array(house()["sun"]["toSun"], float); to /= np.linalg.norm(to); f = {"key": key, "sun": list(SUN), "toSun": to.round(5).tolist(), "clip": SKY_CLIP, "hdr": None, "gain": 1.0, "turn": 0.0}
    if os.path.exists(HDR):
        im = bpy.data.images.load(HDR); W, H = im.size; p = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(p); bpy.data.images.remove(im)
        p = p.reshape(H, W, 4)[..., :3].astype(np.float64); el = ((np.arange(H) + 0.5) / H - 0.5) * np.pi; dw = np.cos(el) * (np.pi / H) * (2 * np.pi / W); L = p @ [0.2126, 0.7152, 0.0722]
        bright = L > 0.5 * L.max(); j, i = np.nonzero(bright); us = np.average((i + 0.5) / W, weights=L[bright])           # the photo's sun
        phi = (us - 0.5) * 2 * np.pi; theta = math.atan2(-to[1], to[0]); turn = (theta - phi + np.pi) % (2 * np.pi) - np.pi
        up = np.maximum(np.sin(el), 0) * dw; E0 = float((np.minimum(L, 12.0) * up[:, None]).sum()); gain = SKY_E / E0
        E = (np.minimum(p * gain, SKY_CLIP) * up[:, None, None]).sum((0, 1))
        # radiance as spherical harmonics in Blender axes, ground below the horizon
        az = -(((np.arange(W) + 0.5) / W - 0.5) * 2 * np.pi) - turn          # Blender angle of a pixel column in the world
        rad = np.minimum(p * gain, SKY_CLIP); ground = 0.17 * (np.array(SUN) * to[2] + E) / np.pi; rad[el < 0] = ground
        ce, se = np.cos(el)[:, None], np.sin(el)[:, None]; x, y, z = ce * np.cos(az)[None], ce * np.sin(az)[None], np.broadcast_to(se, (H, W))
        Y = [0.282095 * np.ones_like(x), 0.488603 * y, 0.488603 * z, 0.488603 * x, 1.092548 * x * y, 1.092548 * y * z, 0.315392 * (3 * z * z - 1), 1.092548 * x * z, 0.546274 * (x * x - y * y)]
        f.update(hdr=HDR, gain=round(gain, 6), turn=round(turn, 6), sky_irradiance=E.round(4).tolist(), photo_sun_elevation=round(float(np.degrees(np.average(el[j], weights=L[bright]))), 2), sh=[round(float((rad[..., c] * b * dw[:, None]).sum()), 5) for b in Y for c in range(3)])
    write_atomic(path, json.dumps(f)); log("sky:", {k: v for k, v in f.items() if k != "sh"}); return f

def setup_sky(sc, sun=True, sky=True):
    """World and sun lamp for bakes and stills. Returns the sun object."""
    f = sky_facts(); w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes, nt.links; N.clear()
    out = N.new("ShaderNodeOutputWorld"); bg = N.new("ShaderNodeBackground"); L.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = 1.0 if sky else 0.0
    if f["hdr"]:
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, f["turn"]); e = N.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(f["hdr"], check_existing=True)
        g = N.new("ShaderNodeVectorMath"); g.operation = "SCALE"; g.inputs[3].default_value = f["gain"]; c = N.new("ShaderNodeVectorMath"); c.operation = "MINIMUM"; c.inputs[1].default_value = (SKY_CLIP,) * 3
        L.new(tc.outputs["Generated"], mp.inputs[0]); L.new(mp.outputs[0], e.inputs[0]); L.new(e.outputs[0], g.inputs[0]); L.new(g.outputs[0], c.inputs[0]); L.new(c.outputs[0], bg.inputs[0])
    else: bg.inputs[0].default_value = (0.16, 0.21, 0.30, 1)
    w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 1024
    k = max(f["sun"]); l = bpy.data.lights.new("sun", "SUN"); l.energy = k if sun else 0.0; l.color = [c / k for c in f["sun"]]; l.angle = math.radians(f.get("angle", 0.533))
    o = bpy.data.objects.new("sun", l); o.rotation_euler = Vector(f["toSun"]).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(o)
    return o

def cycles(sc, samples, threads=None, bounces=10):
    sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = samples; c.max_bounces = bounces; c.diffuse_bounces = bounces; c.glossy_bounces = 4; c.transmission_bounces = 8; c.transparent_max_bounces = 64          # leaves are pictures with holes: through a crown a ray meets 20 to 50 of them, and what is over the limit counts as black
    c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0; c.sample_clamp_indirect = 12.0; c.use_light_tree = True
    sc.render.threads_mode = "FIXED"; sc.render.threads = int(threads or os.environ.get("HOUSE_THREADS", 4))

LEVEL_OUT = 0.10                 # glazing stands about this far from the wall line
def portals(sc, rooms, H):
    """Light portals just outside every glazed opening of the given rooms: Cycles then aims its sky samples at the windows."""
    n = 0; W = {w["id"]: w for w in H["walls"]}; R = {r["id"]: r for r in H["rooms"]}
    for o in H["openings"]:
        if not (o["type"].startswith("window") or o["type"] in ("door_slider", "door_front")): continue
        w = W[o["wall"]]; ax = 0 if w["a"][1] == w["b"][1] else 1; line = w["a"][1 - ax]; mid = (o["from"] + o["to"]) / 2; z = (o["sill"] + o["head"]) / 2
        for s in (-1, 1):
            p = [0, 0]; p[ax] = mid; p[1 - ax] = line + s * 0.3; r = next((r for r in H["rooms"] if r["x"][0] < p[0] < r["x"][1] and r["y"][0] < p[1] < r["y"][1] and (r["level"] == w["level"] or (r["id"] == "f1_foyer" and w["level"] == "f2" and p[1] < 4.8))), None)
            if r is None or r["id"] not in rooms: continue
            l = bpy.data.lights.new("portal", "AREA"); l.shape = "RECTANGLE"; l.size = o["to"] - o["from"]; l.size_y = o["head"] - o["sill"]; l.cycles.is_portal = True
            q = [0, 0, z]; q[ax] = mid; q[1 - ax] = line - s * 0.16; d = [0, 0, 0]; d[1 - ax] = s; ob = bpy.data.objects.new("portal", l); ob.location = q
            ob.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(ob); n += 1
    if "f3_loft" in rooms:
        for o in H.get("roofOpenings", []):
            x0, x1 = o["x"]
            if o["type"] == "skylight": y0, y1 = o["yRange"]; f = lambda y: 6.05 + 0.8333 * (y if y < 5.9 else 11.8 - y) + 0.45; c, d, sy = ((x0 + x1) / 2, (y0 + y1) / 2, f((y0 + y1) / 2)), Vector((0, -0.8333, -1)), (y1 - y0) * 1.3
            else: c, d, sy = ((x0 + x1) / 2, 1.2, (o["sill"] + o["head"]) / 2), Vector((0, 1, 0)), o["head"] - o["sill"]
            l = bpy.data.lights.new("portal", "AREA"); l.shape = "RECTANGLE"; l.size = x1 - x0; l.size_y = sy; l.cycles.is_portal = True; ob = bpy.data.objects.new("portal", l); ob.location = c; ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(ob); n += 1
    return n

def lamp(sc, L, name="lamp"):
    """Blender lamp for one entry of <room>.json 'lights': {group, type, watts, kelvin, size, M (row major world matrix)}."""
    kind = {"rect": "AREA", "point": "POINT", "spot": "SPOT"}.get(L.get("type", "point"), "POINT"); l = bpy.data.lights.new(name, kind); c = kelvin(L.get("kelvin", 3000)); k = max(c); l.color = [x / k for x in c]
    l.energy = L.get("watts", 5) * LAMP * k; s = L.get("size") or [0.05, 0.05]; s = s if isinstance(s, list) else [s, s]
    if kind == "AREA": l.shape = "RECTANGLE"; l.size, l.size_y = max(s[0], 0.005), max(s[-1], 0.005)
    else: l.shadow_soft_size = max(s[0] / 2, 0.005)
    if kind == "SPOT": l.spot_size = math.radians(L.get("angle", 80)); l.spot_blend = L.get("blend", 0.5)
    o = bpy.data.objects.new(name, l); m = L["M"]; o.matrix_world = Matrix([m[0:4], m[4:8], m[8:12], m[12:16]]); sc.collection.objects.link(o)
    return o

def load_rooms(ids, sc):
    """Appends build/scene/<room>.blend files. Returns {room: [objects]}."""
    out = {}
    for r in ids:
        p = f"{SCENE}/{r}.blend"
        if not os.path.exists(p): continue
        try:
            with bpy.data.libraries.load(p, link=False) as (src, dst): dst.objects = src.objects
        except (OSError, RuntimeError) as e: log(f"{p} cannot be read, the room is missing here (assemble.py --force --rooms {r}): {e}"); continue
        c = bpy.data.collections.new(r); sc.collection.children.link(c); out[r] = [o for o in dst.objects if o]
        for o in out[r]: c.objects.link(o)
    return out

def far_ground(sc, z=None):
    """Lawn-coloured ground under everything, so that no light comes from below the horizon. Where the real land is loaded (blender/assets/outside) it lies below that."""
    if z is None: z = -2.6 if any(re.search(r"lawn|site_woods", m.name) for o in sc.objects if o.type == "MESH" and str(o.get("room", "")).startswith("ext_") for m in o.data.materials if m) else -1.15
    me = bpy.data.meshes.new("_ground"); s = 600; me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new("_ground"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.20, 0.205, 0.165, 1); b.inputs["Roughness"].default_value = 1; me.materials.append(m); o = bpy.data.objects.new("_ground", me); sc.collection.objects.link(o); return o
