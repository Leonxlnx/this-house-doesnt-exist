#!/usr/bin/env python
"""pycheck: finds mistakes in the Blender Python of this house without Blender. Standard library only (numpy is used when it is there).

  python cook/tools/pycheck.py                         everything below blender/ and the room layouts
  python cook/tools/pycheck.py small/bottles f1_foyer  some assets, packs (small), layouts or files
  python cook/tools/pycheck.py small/bottles --build   also runs build() on a stand-in for Blender (layoutcheck.py): size, floating parts, materials, hs
  options: --notes (also what is only odd), --static (do not run the layouts), --time

What it reads: the calls against the real signatures of blender/lib, the *_common.py files and every module that is imported; names; kinds of values
(a number where (x, y, z) is needed and the other way round, a material name where ctx.mat(name) is needed); names of materials, kinds, atlas cells,
assets, parameters, behaviours, pictures. It says nothing where it cannot be sure. Output: "file:line  message". Exit code 1 when there are mistakes.
"""
import ast, builtins, difflib, gc, glob, hashlib, importlib, inspect, json, os, re, symtable, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("HOUSE_ROOT") or os.path.dirname(os.path.dirname(HERE))
ROOT = ROOT.replace("\\", "/"); BL = f"{ROOT}/blender"
sys.dont_write_bytecode = True
if HERE not in sys.path: sys.path.insert(0, HERE)

FAKE = {"bpy", "bmesh", "mathutils", "bpy_extras", "gpu", "idprop", "bl_math", "bvhtree"}          # exist only inside Blender
MATHUTILS = {"Vector", "Matrix", "Euler", "Quaternion", "Color", "noise", "bvhtree", "kdtree", "geometry", "interpolate"}
IMAGE = re.compile(r"^[\w ./:\-\\]+\.(png|jpe?g|webp|exr|hdr|ktx2|gltf|glb|npz|blend|json|tif)$", re.I)
SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef, ast.Module, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
FUNCS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
COMPS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
NUM, STR, BOOL, NONE, DICT, MAT, OBJ, FN = "num", "str", "bool", "none", "dict", "mat", "obj", "fn"

LEAF = {"ctx", "op", "ops", "type_comment", "kind", "lineno", "id", "attr", "arg", "conversion"}
_fields = {}
def kids(n):
    """Child nodes without operators and contexts, faster than ast.iter_child_nodes."""
    t = type(n); f = _fields.get(t)
    if f is None: f = _fields[t] = [x for x in t._fields if x not in LEAF or t is ast.ExceptHandler and x == "type"]
    out = []; d = n.__dict__
    for x in f:
        v = d.get(x)
        if type(v) is list: out += [y for y in v if isinstance(y, ast.AST)]
        elif isinstance(v, ast.AST): out.append(v)
    return out
def below(n):
    """The node and everything inside it."""
    st = [n]
    while st: x = st.pop(); yield x; st += kids(x)

def rel(p):
    p = os.path.abspath(p).replace("\\", "/"); r = os.path.abspath(ROOT).replace("\\", "/"); return p[len(r) + 1:] if p.lower().startswith(r.lower() + "/") else p

# ------------------------------------------------------------------ messages
class Report:
    def __init__(self): self.rows, self.seen = [], set()
    def add(self, file, line, text, note=False):
        k = (rel(file), line, text)
        if k not in self.seen: self.seen.add(k); self.rows.append((*k, note))
    def show(self, notes=False, only=None):
        rows = sorted(r for r in self.rows if (notes or not r[3]) and (only is None or r[0] in only))
        for f, l, t, n in rows: print(f"{f}:{l}  {'note: ' if n else ''}{t}")
        return sum(1 for r in rows if not r[3]), sum(1 for r in self.rows if r[3] and (only is None or r[0] in only))
REP = Report()

def like(word, words, n=3):
    m = difflib.get_close_matches(str(word), [str(w) for w in words], n, 0.6); return f" (do you mean {' or '.join(m)}?)" if m else ""

# ------------------------------------------------------------------ modules
class Scope:
    __slots__ = ("node", "up", "names", "mod", "globals")
    def __init__(self, node, up, mod): self.node, self.up, self.names, self.mod, self.globals = node, up, {}, mod, set()
    def bind(self, name, b):
        s = self
        if name in s.globals: s = s.mod.scope
        s.names.setdefault(name, []).append(b)

WANT = (ast.Call, ast.Name, ast.Attribute, ast.Subscript, ast.AugAssign, ast.Import, ast.ImportFrom, ast.Global, ast.FunctionDef, ast.ClassDef, ast.keyword, ast.Dict, ast.Constant, ast.JoinedStr, ast.BinOp)
BINDS = {ast.Assign, ast.AnnAssign, ast.NamedExpr, ast.For, ast.AsyncFor, *COMPS, ast.With, ast.AsyncWith, ast.ExceptHandler, ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda}
class Mod:
    """One parsed file. scope.names: name -> list of what is bound to it."""
    def __init__(self, path):
        self.path = path.replace("\\", "/"); self.rel = rel(path); self.name = os.path.basename(path)[:-3]; self.dir = os.path.dirname(self.path); self.error = None; self._exports = self._stars = None; self.by = {}
        with open(path, encoding="utf-8-sig") as f: self.src = f.read()
        try: self.tree = ast.parse(self.src, self.path)
        except SyntaxError as e: self.error = e; self.tree = ast.parse("")
        self.layout = "/blender/layout/" in self.path; self.scope = Scope(self.tree, None, self); self.tree._s = self.scope; self._index()
    def _index(self):
        stack = [(self.tree, self.scope)]; todo = []; by = self.by = {t: [] for t in WANT}
        while stack:                                        # parents, scopes
            n, s = stack.pop(); n._s = s; t = type(n)
            if t in by: by[t].append(n)
            if isinstance(n, SCOPES) and n is not self.tree: s = Scope(n, s, self); n._in = s
            for c in kids(n): c._p = n; stack.append((c, s))
            if isinstance(n, FUNCS):                        # defaults and decorators belong to the outside
                for c in (*n.args.defaults, *(d for d in n.args.kw_defaults if d is not None), *getattr(n, "decorator_list", ())): c._p = n; stack.append((c, n._s))
            if isinstance(n, ast.Global): s.globals.update(n.names)
            if t in BINDS: todo.append((n, s))
        for n, s in todo:                                   # names
            t = type(n)
            if t is ast.Assign:
                for x in n.targets: self._target(x, s, ("expr", n.value))
            elif t is ast.AnnAssign: self._target(n.target, s, ("expr", n.value) if n.value is not None else ("?",))
            elif t is ast.NamedExpr:
                q = s
                while isinstance(q.node, COMPS): q = q.up
                self._target(n.target, q, ("expr", n.value))
            elif t in (ast.For, ast.AsyncFor): self._target(n.target, s, ("item", n.iter, ()))
            elif t in COMPS:
                for g in n.generators: self._target(g.target, n._in, ("item", g.iter, ()))
            elif t in (ast.With, ast.AsyncWith):
                for i in n.items:
                    if i.optional_vars is not None: self._target(i.optional_vars, s, ("?",))
            elif t is ast.ExceptHandler:
                if n.name: s.bind(n.name, ("?",))
            elif t is ast.Import:
                for a in n.names: s.bind(a.asname or a.name.split(".")[0], ("import", a.name if a.asname else a.name.split(".")[0], n))
            elif t is ast.ImportFrom:
                for a in n.names:
                    if a.name != "*": s.bind(a.asname or a.name, ("from", n.module or "", a.name, n))
            elif t in (ast.FunctionDef, ast.AsyncFunctionDef): n._s.bind(n.name, ("func", n))
            elif t is ast.ClassDef: n._s.bind(n.name, ("class", n))
            if t in FUNCS:
                a = n.args
                for x in (*a.posonlyargs, *a.args, *a.kwonlyargs): n._in.bind(x.arg, ("param", n, x.arg))
                for x in (a.vararg, a.kwarg):
                    if x is not None: n._in.bind(x.arg, ("rest", n, x.arg))
    def _target(self, x, s, b):
        if isinstance(x, ast.Name): s.bind(x.id, b)
        elif isinstance(x, (ast.Tuple, ast.List)):
            star = any(isinstance(e, ast.Starred) for e in x.elts)
            for i, e in enumerate(x.elts):
                if star: self._target(e.value if isinstance(e, ast.Starred) else e, s, ("?",))
                elif b[0] == "expr": self._target(e, s, ("unpack", b[1], (i,)))
                elif b[0] in ("unpack", "item"): self._target(e, s, (b[0], b[1], (*b[2], i)))
                else: self._target(e, s, ("?",))
        elif isinstance(x, ast.Starred): self._target(x.value, s, ("?",))
    def stars(self):
        if self._stars is None: self._stars = [find(n.module, self) for n in self.by[ast.ImportFrom] if any(a.name == "*" for a in n.names)]
        return self._stars
    def exports(self):
        """Names that exist at the top of the module, with those of star imports; None when a star import cannot be followed."""
        if self._exports is None:
            self._exports = set(self.scope.names); out = set(self.scope.names)
            for m in self.stars():
                if isinstance(m, Mod): out |= {n for n in m.exports() if not n.startswith("_")}
                elif m is not None: out |= {n for n in dir(m) if not n.startswith("_")}
            self._exports = out
        return self._exports
    def member(self, name):
        """(bindings, module they belong to) of a top level name."""
        if name in self.scope.names: return self.scope.names[name], self
        for m in self.stars():
            if isinstance(m, Mod) and not name.startswith("_"):
                b, q = m.member(name)
                if b: return b, q
        return [], self

MODS, FILES = {}, {}
def files():
    if not FILES:
        for f in glob.glob(f"{BL}/**/*.py", recursive=True):
            f = f.replace("\\", "/")
            if "__pycache__" not in f: FILES.setdefault(os.path.basename(f)[:-3], []).append(f)
    return FILES
def load(path):
    path = os.path.abspath(path).replace("\\", "/"); k = path.lower()
    if k not in MODS: MODS[k] = Mod(path)
    return MODS[k]

REAL = {}
def real(name):
    """A module of the standard library, or numpy."""
    top = name.split(".")[0]
    if top not in REAL:
        ok = top in sys.stdlib_module_names or top == "numpy"
        try: REAL[top] = importlib.import_module(top) if ok else None
        except Exception: REAL[top] = None
    m = REAL[top]
    if m is None or "." not in name: return m
    try: return importlib.import_module(name)
    except Exception: return None

def find(name, mod):
    """Module object for an import in `mod`: Mod, a real module, "fake" (Blender), or None when nothing has that name."""
    if not name: return "fake"
    top = name.split(".")[0]
    if top in FAKE: return "fake"
    f = files()
    if "." in name:
        a = [p for p in f.get(name.split(".")[-1], []) if p.endswith("/" + name.replace(".", "/") + ".py")]
        if a: return load(a[0])
        return real(name) if real(name) is not None else None
    c = f.get(name, [])
    if c:
        near = [p for p in c if os.path.dirname(p) == mod.dir] or [p for p in c if "/lib/" in p] or [p for p in c if "/shell/" in p and "/assets/" not in p] or [p for p in c if "/assets/kitchen/" in p] or [p for p in c if "/scene/" in p] or c
        return load(near[0])
    if name in ("shell", "scene", "lib", "layout"): return "fake"                                  # a folder used as a package
    if name == "numpy" and real("numpy") is None: return "fake"
    return real(name)

# ------------------------------------------------------------------ facts of the project
_facts = {}
def materials():
    if "mat" not in _facts:
        d, bad = {}, []
        for f in sorted(glob.glob(f"{ROOT}/materials/*.json")):
            try:
                with open(f, encoding="utf-8-sig") as h: j = json.load(h)
            except Exception as e: REP.add(f, getattr(e, "lineno", 1), f"this material file cannot be read: {e}"); continue
            for k, v in j.items():
                if isinstance(v, dict): d[k] = (f, v)
        _facts["mat"] = d
    return _facts["mat"]
def behaviours():
    if "beh" not in _facts: _facts["beh"] = {os.path.basename(f)[:-3] for f in glob.glob(f"{ROOT}/app/src/behaviors/*.js")}
    return _facts["beh"]
def sets():
    """Allowed words of hs from blender/lib/lint.py."""
    if "sets" not in _facts:
        m = load(f"{BL}/lib/lint.py"); _facts["sets"] = {k: set(ast.literal_eval(m.scope.names[k][0][1])) for k in ("JOINTS", "FEELS", "PHYS", "COLLIDERS")}; _facts["sets"]["AX"] = {"x", "y", "z", "-x", "-y", "-z"}
    return _facts["sets"]

# ------------------------------------------------------------------ looking things up
def lookup(name, scope):
    """(bindings, scope) of a name, or (None, None) for a builtin or unknown one."""
    s = scope; first = True
    while s is not None:
        if name in s.names and (first or not isinstance(s.node, ast.ClassDef)): return s.names[name], s
        first = first and isinstance(s.node, COMPS); s = s.up
    b, m = scope.mod.member(name); return (b, m.scope) if b else (None, None)

def chain(n):
    out = []
    while n is not None and not isinstance(n, (ast.Module, *FUNCS, ast.ClassDef)): out.append(n); n = getattr(n, "_p", None)
    return out
def inside(x, a):
    while x is not None:
        if x is a: return True
        x = getattr(x, "_p", None)
    return False
def narrow(b, node):
    """Of several assignments to one name, those that can count where it is read: the loop around it, the last one before it in the same block."""
    if len(b) < 2 or not hasattr(node, "lineno") or not hasattr(node, "_p"): return b
    C = chain(node)
    for a in C:
        if isinstance(a, (ast.For, *COMPS)) and any(x[0] == "item" and inside(x[1], a) and (x[1]._p is a or isinstance(x[1]._p, ast.comprehension)) for x in b) and not (isinstance(a, ast.For) and inside(node, a.iter)):
            b = [x for x in b if len(x) > 1 and isinstance(x[1], ast.AST) and inside(x[1], a) or x[0] == "?"]; break
    pos = lambda n: (n.lineno, n.col_offset); here = pos(node); best = None; blocks = {id(c._p): c for c in C if isinstance(c, ast.stmt)}
    st = {}
    for x in b:
        if x[0] not in ("expr", "item", "unpack") or not hasattr(x[1], "_p"): continue
        q = x[1]
        while q is not None and not isinstance(q, ast.stmt): q = getattr(q, "_p", None)
        if q is None: continue
        st[id(x)] = q; c = blocks.get(id(q._p))
        if c is not None and c is not q and pos(q) < pos(c) and same_list(q, c) and not isinstance(q, (ast.For, ast.While)) and (best is None or pos(q) > pos(best)): best = q
    if best is None: return b
    loops = [a for a in C if isinstance(a, (ast.For, ast.While))]; out = [x for x in b if id(x) not in st or pos(st[id(x)]) >= pos(best) and (pos(st[id(x)]) < here or any(inside(st[id(x)], l) for l in loops))]
    return [x for x in out if x[0] not in ("param", "rest")] or b
def same_list(a, b): return any(isinstance(v, list) and any(x is a for x in v) and any(x is b for x in v) for v in a._p.__dict__.values())

def is_load_asset(c): return isinstance(c, ast.Call) and (c.func.attr if isinstance(c.func, ast.Attribute) else getattr(c.func, "id", "")) == "load_asset"

def module_of(e, scope, depth=0):
    """What an expression means as a module: Mod, real module, "fake", or None."""
    if depth > 6: return None
    if isinstance(e, ast.Name):
        b, s = lookup(e.id, scope)
        if not b: return None
        out = [bound_module(x, s, depth + 1) for x in b]; return out[0] if out[0] is not None and all(o is out[0] for o in out) else None
    if isinstance(e, ast.Attribute):
        m = module_of(e.value, scope, depth + 1)
        if isinstance(m, Mod):
            b, q = m.member(e.attr); return bound_module(b[0], q.scope, depth + 1) if len(b) == 1 else None
        if inspect.ismodule(m): x = getattr(m, e.attr, None); return x if inspect.ismodule(x) else None
        return "fake" if m == "fake" else None
    if is_load_asset(e) and e.args:
        s = texts(e.args[0], scope)
        if len(s[0]) == 1 and s[1]:
            p = f"{BL}/assets/{next(iter(s[0]))}.py"; return load(p) if os.path.exists(p) else None
    return None
def bound_module(b, s, depth):
    if b[0] == "import": return find(b[1], s.mod)
    if b[0] == "from":
        m = find(b[1], s.mod)
        if isinstance(m, Mod): x, q = m.member(b[2]); return bound_module(x[0], q.scope, depth + 1) if len(x) == 1 and depth < 6 else None
        if inspect.ismodule(m): x = getattr(m, b[2], None); return x if inspect.ismodule(x) else None
        a = [p for p in files().get(b[2], []) if p.endswith(f"/{b[1]}/{b[2]}.py")]; return load(a[0]) if a else ("fake" if b[1].split(".")[0] in FAKE else None)
    if b[0] == "expr" and b[1] is not None: return module_of(b[1], s, depth + 1)
    return None

def elements(e, scope, depth=0):
    """The items of a literal sequence as nodes, through enumerate, zip, reversed, sorted, names; None when unknown."""
    if depth > 6: return None
    if isinstance(e, (ast.Tuple, ast.List, ast.Set)):
        out = []
        for x in e.elts:
            if isinstance(x, ast.Starred): return None
            out.append(x)
        return out
    if isinstance(e, ast.Dict): return None if None in e.keys else list(e.keys)
    if isinstance(e, ast.Name):
        b, s = lookup(e.id, scope); return elements(b[0][1], s, depth + 1) if b and len(b) == 1 and b[0][0] == "expr" and b[0][1] is not None and not grows(e.id, s) else None
    if isinstance(e, ast.Call) and not e.keywords and not any(isinstance(a, ast.Starred) for a in e.args):
        f = e.func
        if isinstance(f, ast.Name) and f.id in ("enumerate", "reversed", "sorted", "zip", "list", "tuple", "set") and e.args:
            a = [elements(x, scope, depth + 1) for x in (e.args if f.id == "zip" else e.args[:1])]
            if any(x is None for x in a): return None
            if f.id == "enumerate": return [ast.Tuple(elts=[ast.Constant(value=i), x], ctx=ast.Load()) for i, x in enumerate(a[0])]
            if f.id == "zip": return [ast.Tuple(elts=list(t), ctx=ast.Load()) for t in zip(*a)]
            return a[0]
        if isinstance(f, ast.Attribute) and f.attr in ("items", "keys", "values") and not e.args:
            d = f.value; s = scope
            if isinstance(d, ast.Name): b, s = lookup(d.id, scope); d = b[0][1] if b and len(b) == 1 and b[0][0] == "expr" else None
            if isinstance(d, ast.Dict) and None not in d.keys: return [ast.Tuple(elts=[k, v], ctx=ast.Load()) for k, v in zip(d.keys, d.values)] if f.attr == "items" else list(d.keys) if f.attr == "keys" else list(d.values)
    return None
_grow = {}
def grows(name, scope):
    """Is a list or dict changed after it was written (append, x[k] = v, +=)?"""
    m = scope.mod
    if m not in _grow:
        g = _grow[m] = set()
        for n in (*m.by[ast.AugAssign], *m.by[ast.Subscript], *m.by[ast.Call]):
            if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name): g.add(n.target.id)
            elif isinstance(n, ast.Subscript) and isinstance(n.ctx, (ast.Store, ast.Del)) and isinstance(n.value, ast.Name): g.add(n.value.id)
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.attr in ("append", "extend", "insert", "update", "pop", "add", "setdefault", "remove", "clear"): g.add(n.func.value.id)
    return name in _grow[m]

def values(b, s, depth=0):
    """Nodes a binding can stand for: ([(node, scope)], complete)."""
    if b[0] == "expr" and b[1] is not None: return [(b[1], s)], True
    if b[0] == "from":
        m = find(b[1], s.mod)
        if isinstance(m, Mod):
            x, q = m.member(b[2]); out, ok = [], bool(x)
            for y in x: v, k = values(y, q.scope, depth + 1) if depth < 5 else ([], False); out += v; ok = ok and k
            return out, ok
    if b[0] in ("item", "unpack"):
        E = elements(b[1], s) if b[0] == "item" else [b[1]]
        if E is None: return [], False
        out, ok = [], True
        for x in E:
            sc = s
            for i in b[2]:
                if isinstance(x, ast.Name):
                    q, z = lookup(x.id, sc); x, sc = (q[0][1], z) if q and len(q) == 1 and q[0][0] == "expr" else (None, sc)
                x = x.elts[i] if isinstance(x, (ast.Tuple, ast.List)) and i < len(x.elts) and not any(isinstance(y, ast.Starred) for y in x.elts) else None
                if x is None: break
            if x is None: ok = False
            else: out.append((x, sc))
        return out, ok
    return [], False

def texts(e, scope, depth=0, defaults=True):
    """(set of strings an expression can be, all of them known?). defaults: the default of a parameter counts as a possible text."""
    if depth > 7 or e is None: return set(), False
    if isinstance(e, ast.Constant): return ({e.value}, True) if isinstance(e.value, str) else (set(), e.value is None)
    if isinstance(e, ast.IfExp): a, b = texts(e.body, scope, depth + 1, defaults), texts(e.orelse, scope, depth + 1, defaults); return a[0] | b[0], a[1] and b[1]
    if isinstance(e, ast.BoolOp):
        r = [texts(x, scope, depth + 1, defaults) for x in e.values]; return set().union(*(x[0] for x in r)), all(x[1] for x in r)
    if isinstance(e, ast.Name):
        b, s = lookup(e.id, scope)
        if not b: return set(), False
        out, ok = set(), True
        for x in narrow(b, e):
            if x[0] == "param":
                d = default_of(x[1], x[2]) if defaults else None
                if d is not None and isinstance(d, ast.Constant) and isinstance(d.value, str): out.add(d.value)
                ok = False; continue
            v, k = values(x, s, depth); ok = ok and k
            for n, q in v[:200]: t, k2 = texts(n, q, depth + 1, defaults); out |= t; ok = ok and k2
        return out, ok
    if isinstance(e, ast.Attribute):
        if e.attr == "ROOT": return {ROOT}, True
        m = module_of(e.value, scope)
        if isinstance(m, Mod):
            b, q = m.member(e.attr); out, ok = set(), bool(b)
            for x in b:
                for n, z in values(x, q.scope)[0]: t, k2 = texts(n, z, depth + 1, defaults); out |= t; ok = ok and k2
            return out, ok
        return set(), False
    if isinstance(e, ast.BinOp) and isinstance(e.op, ast.Add):
        a, b = texts(e.left, scope, depth + 1, defaults), texts(e.right, scope, depth + 1, defaults)
        return ({x + y for x in a[0] for y in b[0]}, a[1] and b[1]) if len(a[0]) * len(b[0]) <= 400 else (set(), False)
    if isinstance(e, ast.JoinedStr):
        out, ok = {""}, True
        for p in e.values:
            if isinstance(p, ast.Constant): t, k = {str(p.value)}, True
            elif isinstance(p, ast.FormattedValue) and p.format_spec is None and p.conversion == -1: t, k = texts(p.value, scope, depth + 1, defaults)
            else: t, k = set(), False
            if not t: return set(), False
            out = {a + b for a in out for b in t}; ok = ok and k
            if len(out) > 400: return set(), False
        return out, ok
    if isinstance(e, ast.Subscript):
        v = e.value; s = scope
        if isinstance(v, ast.Name):
            b, s = lookup(v.id, scope)
            if not b or len(b) != 1 or b[0][0] != "expr" or grows(v.id, s): return set(), False
            v = b[0][1]
        L = v.elts if isinstance(v, (ast.Tuple, ast.List)) else v.values if isinstance(v, ast.Dict) and None not in v.keys else None
        if L is None or any(isinstance(x, ast.Starred) for x in L): return set(), False
        if isinstance(v, (ast.Tuple, ast.List)) and isinstance(e.slice, ast.Constant) and isinstance(e.slice.value, int) and -len(L) <= e.slice.value < len(L): L = [L[e.slice.value]]
        if isinstance(v, ast.Dict) and isinstance(e.slice, ast.Constant): L = [x for k, x in zip(v.keys, v.values) if isinstance(k, ast.Constant) and k.value == e.slice.value] or L
        r = [texts(x, s, depth + 1, defaults) for x in L]; return set().union(*(x[0] for x in r)) if r else set(), all(x[1] for x in r)
    return set(), False

# ------------------------------------------------------------------ signatures
class Sig:
    """name, pos [(name, has default)], kw {name: has default}, rest (*args), more (**kw); node + mod for our own functions."""
    __slots__ = ("name", "pos", "kw", "rest", "more", "node", "mod")
    def __init__(self, name, pos, kw, rest, more, node=None, mod=None): self.name, self.pos, self.kw, self.rest, self.more, self.node, self.mod = name, pos, kw, rest, more, node, mod

_sigs = {}
def sig_of(node, mod, name=None, skip=0):
    k = (id(node), skip)
    if k not in _sigs:
        a = node.args; P = [x.arg for x in (*a.posonlyargs, *a.args)]; nd = len(P) - len(a.defaults)
        _sigs[k] = Sig(name or getattr(node, "name", "lambda"), [(p, i >= nd) for i, p in enumerate(P)][skip:], {x.arg: d is not None for x, d in zip(a.kwonlyargs, a.kw_defaults)}, a.vararg is not None, a.kwarg is not None, node, mod)
    return _sigs[k]
_real = {}
def sig_real(f, name, skip=0):
    k = (id(f), skip)
    if k not in _real:
        try:
            s = inspect.signature(f); P, K, rest, more = [], {}, False, False
            for p in s.parameters.values():
                d = p.default is not p.empty
                if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD): P.append((p.name, d))
                elif p.kind == p.KEYWORD_ONLY: K[p.name] = d
                elif p.kind == p.VAR_POSITIONAL: rest = True
                else: more = True
            _real[k] = (f, Sig(name, P[skip:], K, rest, more))
        except (ValueError, TypeError): _real[k] = (f, None)
    return _real[k][1]

def default_of(fn, name):
    a = fn.args; P = [*a.posonlyargs, *a.args]; nd = len(P) - len(a.defaults)
    for i, x in enumerate(P):
        if x.arg == name: return a.defaults[i - nd] if i >= nd else None
    for x, d in zip(a.kwonlyargs, a.kw_defaults):
        if x.arg == name: return d
    return None

def decorated(fn): return [d.id if isinstance(d, ast.Name) else getattr(d, "attr", "?") for d in getattr(fn, "decorator_list", [])]

def method(cls, mod, name, depth=0):
    """(function node, mod) of a method, "attr" when it is only an attribute, None when the class (all bases known) has nothing of that name, "?" when unknown."""
    b = cls._in.names.get(name)
    if b: return (b[-1][1], mod) if b[-1][0] == "func" else "attr"
    if not hasattr(cls, "_attrs"): cls._attrs = {n.attr for n in below(cls) if isinstance(n, ast.Attribute) and (isinstance(n.ctx, ast.Store) or n.attr == "__dict__")} | {n.attr for n in mod.by[ast.Attribute] if isinstance(n.ctx, ast.Store)}
    if name in cls._attrs or "__slots__" in cls._in.names: return "attr"
    if "__dict__" in cls._attrs: return "?"
    if "__getattr__" in cls._in.names or "__getattribute__" in cls._in.names: return "?"
    for x in cls.bases:
        c = class_of(x, cls._s)
        if c is None: return None if isinstance(x, ast.Name) and x.id == "object" else "?"
        r = method(c[0], c[1], name, depth + 1) if depth < 5 else "?"
        if r is not None: return r
    if name in ("__class__", "__dict__", "__name__"): return "attr"
    return None

def class_of(e, scope):
    """(ClassDef, Mod) an expression names, or None."""
    b, s = (lookup(e.id, scope) if isinstance(e, ast.Name) else (None, None))
    if isinstance(e, ast.Attribute):
        m = module_of(e.value, scope)
        if isinstance(m, Mod): b, q = m.member(e.attr); s = q.scope
    for _ in range(5):
        if not b or len(b) != 1: return None
        if b[0][0] == "class": return b[0][1], s.mod
        if b[0][0] == "from":
            m = find(b[0][1], s.mod)
            if not isinstance(m, Mod): return None
            b, q = m.member(b[0][2]); s = q.scope; continue
        return None
    return None

def ctx_class(mod, layout=False):
    layout = layout or mod.layout; m = load(f"{BL}/scene/assemble.py") if layout else load(f"{BL}/lib/hl.py"); n = "LayoutCtx" if layout else "Ctx"; b = m.scope.names.get(n); return (b[0][1], m) if b else None

def instance_of(e, scope, depth=0):
    """Class of the value of an expression, as (ClassDef, Mod), or ("real", class)."""
    if depth > 5: return None
    if isinstance(e, ast.Call):
        c = class_of(e.func, scope)
        if c: return c
        f = e.func
        if isinstance(f, ast.Attribute):
            m = module_of(f.value, scope)
            if inspect.ismodule(m) and inspect.isclass(getattr(m, f.attr, None)): return ("real", getattr(m, f.attr))
        return None
    if isinstance(e, ast.Name):
        b, s = lookup(e.id, scope)
        if not b or len(b) != 1: return None
        if b[0][0] == "expr": return instance_of(b[0][1], s, depth + 1)
        if b[0][0] == "param":
            fn = b[0][1]; first = [*fn.args.posonlyargs, *fn.args.args][:1]; is_first = bool(first) and first[0].arg == e.id
            if e.id == "ctx": return ctx_class(scope.mod, getattr(fn, "name", "") != "build" and any(isinstance(u._p, ast.Attribute) and u._p.attr in ("place", "ids", "where", "room", "items", "house") or isinstance(u._p, ast.Call) and getattr(u._p.func, "id", "") == "getattr" for u in _uses(fn).get("ctx", ())))
            if is_first and not decorated(fn) and isinstance(fn._s.node, ast.ClassDef): return fn._s.node, scope.mod
            if e.id in ("k", "kit") and is_first and s.node is fn:            # functions of a kit module: f(k, ...)
                q, z = lookup("Kit", scope); kit = class_of(ast.Name(id="Kit"), scope) if q else None
                if kit is None: return None
                mods = [scope.mod] + [m for i in (*scope.mod.by[ast.ImportFrom], *scope.mod.by[ast.Import]) for m in [find(i.module if isinstance(i, ast.ImportFrom) else i.names[0].name, scope.mod)] if isinstance(m, Mod)]
                own = {id(c): (c, m) for m in mods for c in m.by[ast.ClassDef] if any(class_of(x, c._s) == kit for x in c.bases)}; return kit if not own else next(iter(own.values())) if len(own) == 1 else None
    return None

def bound_callable(b, s, depth):
    """Binding -> list of Sig, or None (unknown)."""
    if b[0] == "func":
        d = decorated(b[1]); return [sig_of(b[1], s.mod)] if not d or set(d) <= {"cache", "lru_cache", "staticmethod"} else None
    if b[0] == "class":
        r = method(b[1], s.mod, "__init__"); return [sig_of(r[0], r[1], b[1].name, 1)] if isinstance(r, tuple) else None
    if b[0] == "from":
        m = find(b[1], s.mod)
        if isinstance(m, Mod):
            x, q = m.member(b[2]); out = []
            for y in x:
                r = bound_callable(y, q.scope, depth + 1) if depth < 6 else None
                if r is None: return None
                out += r
            return out or None
        if inspect.ismodule(m): f = getattr(m, b[2], None); r = sig_real(f, b[2]) if callable(f) else None; return [r] if r else None
        return None
    if b[0] == "expr" and b[1] is not None: return callables(b[1], s, depth + 1)
    return None

def callables(e, scope, depth=0):
    """Signatures an expression can be called with, or None."""
    if depth > 6: return None
    if isinstance(e, ast.Lambda): return [sig_of(e, scope.mod)]
    if isinstance(e, ast.IfExp):
        a, b = callables(e.body, scope, depth + 1), callables(e.orelse, scope, depth + 1); return a + b if a and b else None
    if isinstance(e, ast.Name):
        b, s = lookup(e.id, scope)
        if not b:
            f = getattr(builtins, e.id, None); r = sig_real(f, e.id) if callable(f) else None; return [r] if r else None
        out = []
        for x in b:
            r = bound_callable(x, s, depth + 1)
            if r is None: return None
            out += r
        return out
    if isinstance(e, ast.Attribute):
        m = module_of(e.value, scope, depth)
        if isinstance(m, Mod):
            b, q = m.member(e.attr); out = []
            for x in b:
                r = bound_callable(x, q.scope, depth + 1)
                if r is None: return None
                out += r
            return out or None
        if inspect.ismodule(m): f = getattr(m, e.attr, None); r = sig_real(f, e.attr) if callable(f) else None; return [r] if r else None
        c = instance_of(e.value, scope)
        if c and c[0] == "real":
            f = getattr(c[1], e.attr, None); r = sig_real(f, e.attr, 1) if callable(f) else None; return [r] if r else None
        if c:
            r = method(c[0], c[1], e.attr)
            if isinstance(r, tuple): return [sig_of(r[0], r[1], e.attr, 0 if "staticmethod" in decorated(r[0]) else 1)] if set(decorated(r[0])) <= {"staticmethod"} else None
        return None
    return None

def assign_args(call, sig):
    """Which argument lands on which parameter: ([(param name, node)], problem or None)."""
    out, bad = [], None; n = 0; star = False; names = [p for p, _ in sig.pos]
    for a in call.args:
        if isinstance(a, ast.Starred): star = True; continue
        if star: continue
        if n < len(names): out.append((names[n], a))
        elif not sig.rest and bad is None: bad = f"{sig.name}() takes {len(names)} argument{'s' if len(names) != 1 else ''} without a name, gets {len([a for a in call.args if not isinstance(a, ast.Starred)])}"
        n += 1
    got = {p for p, _ in out}; dstar = False
    for k in call.keywords:
        if k.arg is None: dstar = True; continue
        if k.arg in got: bad = bad or f"{sig.name}() gets {k.arg!r} twice"
        elif k.arg in names or k.arg in sig.kw: out.append((k.arg, k.value)); got.add(k.arg)
        elif not sig.more: bad = bad or f"{sig.name}() has no parameter {k.arg!r}{like(k.arg, [*names, *sig.kw])}, it has: {', '.join([*names, *sig.kw])}"
    if not star and not dstar and bad is None:
        miss = [p for i, (p, d) in enumerate(sig.pos) if not d and p not in got] + [p for p, d in sig.kw.items() if not d and p not in got]
        if miss: bad = f"{sig.name}() misses {', '.join(miss)}"
    return out, bad

# ------------------------------------------------------------------ kinds of values
# a kind is a word (NUM, STR, ...), ("seq", length or None, all numbers?) or ("keys", frozenset, what) / ("matname",) for parameters
MATHNUM = {n for n in dir(__import__("math")) if callable(getattr(__import__("math"), n)) and n not in ("dist", "fsum", "prod", "hypot", "sumprod", "frexp", "modf")}
HL_OBJ = {"box", "cyl", "lathe", "sphere", "tube", "sweep", "grid", "extrude", "cushion", "join", "empty", "link", "mesh_obj", "shaker_front", "bar_pull", "screw", "copy", "text", "bevel", "smooth", "weighted", "solidify", "subsurf", "boolean", "uv_box", "uv_unit", "displace", "apply_mods", "cloth"}
OBJ_ATTR = {"data", "location", "rotation_euler", "matrix_basis", "matrix_parent_inverse", "modifiers", "children", "matrix_world", "visible_shadow", "hide_render", "display_type"}
_busy = set(); _pk = {}

def is_hl(sig): return sig.mod is not None and sig.mod.rel == "blender/lib/hl.py"
def is_seq(k): return isinstance(k, tuple) and k[0] == "seq"

def kind_of(e, scope, depth=0):
    if depth > 8 or e is None: return None
    t = type(e)
    if t is ast.Constant: v = e.value; return BOOL if isinstance(v, bool) else NUM if isinstance(v, (int, float)) else STR if isinstance(v, str) else NONE if v is None else None
    if t is ast.JoinedStr: return STR
    if t in (ast.Tuple, ast.List):
        if any(isinstance(x, ast.Starred) for x in e.elts): return ("seq", None, None)
        if t is ast.List and not e.elts: return ("seq", None, None)
        return ("seq", len(e.elts), all(kind_of(x, scope, depth + 1) == NUM for x in e.elts) and len(e.elts) > 0)
    if t in (ast.ListComp, ast.GeneratorExp, ast.Set, ast.SetComp): return ("seq", None, None)
    if t in (ast.Dict, ast.DictComp): return DICT
    if t is ast.Lambda: return FN
    if t is ast.Compare: return None                                             # may be an array
    if t is ast.UnaryOp: return BOOL if isinstance(e.op, ast.Not) else NUM if kind_of(e.operand, scope, depth + 1) == NUM else None
    if t is ast.BinOp:
        a, b = kind_of(e.left, scope, depth + 1), kind_of(e.right, scope, depth + 1); o = type(e.op)
        if a == NUM and b == NUM: return NUM
        if o is ast.Add: return STR if a == STR and b == STR else ("seq", a[1] + b[1] if a[1] is not None and b[1] is not None else None, a[2] and b[2]) if is_seq(a) and is_seq(b) else None
        if o is ast.Mult: return ("seq", None, None) if is_seq(a) and b == NUM or is_seq(b) and a == NUM else None
        if o is ast.Mod and a == STR: return STR
        return None
    if t is ast.IfExp: a, b = kind_of(e.body, scope, depth + 1), kind_of(e.orelse, scope, depth + 1); return a if a == b else None
    if t is ast.BoolOp:
        k = [kind_of(x, scope, depth + 1) for x in e.values]; return k[0] if all(x == k[0] for x in k) else None
    if t is ast.Name:
        b, s = lookup(e.id, scope)
        if not b: return None
        out = []
        for x in narrow(b, e)[:12]:
            if x[0] == "param":
                p = param_kind(x[1], x[2], s.mod); p = STR if p == "text" else p; out.append({"matname": STR}.get(p[0], None if p[0] == "keys" else p) if isinstance(p, tuple) and p[0] != "seq" else p)
            elif x[0] == "func": out.append(FN)
            else:
                v, ok = values(x, s)
                if not ok or not v or len(v) > 60: return None
                out += [kind_of(n, q, depth + 1) for n, q in v]
        if out and is_seq(out[0]) and grows(e.id, s): return ("seq", None, None) if all(is_seq(o) for o in out) else None
        return out[0] if out and out[0] is not None and all(o == out[0] for o in out) else ("seq", None, None) if out and all(is_seq(o) for o in out) else None
    if t is ast.Subscript:
        if isinstance(e.slice, ast.Slice): return None
        k = kind_of(e.value, scope, depth + 1)
        if is_seq(k) and k[2] and k[1] is not None: return NUM
        return None
    if t is ast.Attribute:
        m = module_of(e.value, scope)
        if isinstance(m, Mod):
            b, q = m.member(e.attr)
            if len(b) == 1 and b[0][0] in ("expr", "unpack"):
                v, ok = values(b[0], q.scope); return kind_of(v[0][0], v[0][1], depth + 1) if ok and len(v) == 1 else None
        elif inspect.ismodule(m): x = getattr(m, e.attr, None); return NUM if isinstance(x, (int, float)) and not isinstance(x, bool) else None
        return None
    if t is ast.Call:
        f = e.func
        if isinstance(f, ast.Attribute):
            m = module_of(f.value, scope)
            if inspect.ismodule(m) and m.__name__ == "math" and f.attr in MATHNUM | {"hypot", "dist"}: return NUM
            if isinstance(f.value, ast.Name) and f.value.id == "ctx": return {"mat": MAT, "root": OBJ, "fx": OBJ, "col": OBJ, "col_hull": OBJ, "hs": OBJ}.get(f.attr)
            c = instance_of(f.value, scope)
            if c and c[0] == "real" and c[1].__name__ == "Random": return NUM if f.attr in ("uniform", "random", "gauss", "randint", "randrange", "triangular", "normalvariate") else None
        if isinstance(f, ast.Name) and not lookup(f.id, scope)[0]:
            if f.id in ("len", "int", "float", "ord"): return NUM
            if f.id in ("round", "abs", "min", "max", "sum") and e.args and not any(isinstance(a, ast.Starred) for a in e.args): return NUM if all(kind_of(a, scope, depth + 1) == NUM for a in (e.args[:1] if f.id == "round" else e.args)) else None
            if f.id in ("str", "repr", "chr"): return STR
            if f.id in ("tuple", "list", "sorted"): return ("seq", None, None)
            if f.id == "dict": return DICT
            return None
        S = callables(f, scope)
        if S and len(S) == 1 and S[0].node is not None:
            if is_hl(S[0]) and S[0].name in HL_OBJ: return OBJ
            return return_kind(S[0], depth + 1)
    return None

_rk = {}
def return_kind(sig, depth):
    n = sig.node; k = id(n)
    if k in _rk: return _rk[k]
    if k in _busy or depth > 6: return None
    _busy.add(k)
    try:
        if isinstance(n, ast.Lambda): R = [n.body]; gen = False
        else:
            R, gen = [], False; stack = list(n.body)
            while stack:
                x = stack.pop()
                if isinstance(x, (*FUNCS, ast.ClassDef)): continue
                if isinstance(x, ast.Return): R.append(x.value)
                if isinstance(x, (ast.Yield, ast.YieldFrom)): gen = True
                stack += kids(x)
        ks = [kind_of(r, n._in, depth + 1) if r is not None else NONE for r in R]
        out = None if gen or not ks or ks[0] is None else ks[0] if all(x == ks[0] for x in ks) else ("seq", None, None) if all(is_seq(x) for x in ks) else None
    finally: _busy.discard(k)
    _rk[k] = out; return out

def dict_keys(e, scope, depth=0):
    """Keys of a dict that an expression names: (frozenset, label) or None. Literal dicts by reading, others (atlas files, comprehensions) by running the module on stand-ins."""
    if depth > 4: return None
    if isinstance(e, ast.Dict): return literal_keys(e, "this table")
    name, m = None, None
    if isinstance(e, ast.Name):
        b, s = lookup(e.id, scope)
        if b and isinstance(s.node, ast.Module): name, m = e.id, s.mod
        elif b and len(b) == 1 and b[0][0] == "expr" and isinstance(b[0][1], ast.Dict): return None if grows(e.id, s) else literal_keys(b[0][1], e.id)
    elif isinstance(e, ast.Attribute):
        q = module_of(e.value, scope)
        if isinstance(q, Mod) and q.member(e.attr)[0]: name, m = e.attr, q
    if not name: return None
    b, q = m.member(name)
    while len(b) == 1 and b[0][0] == "from":
        x = find(b[0][1], q)
        if not isinstance(x, Mod): return None
        name = b[0][2]; b, q = x.member(name)
    if len(b) != 1 or b[0][0] != "expr" or b[0][1] is None: return None
    v = b[0][1]
    if grows(name, q.scope): return None
    if isinstance(v, ast.Dict):
        r = literal_keys(v, name)
        if r: return r
    if isinstance(v, (ast.Tuple, ast.List, ast.Constant, ast.ListComp)): return None
    d = running(q); d = getattr(d, name, None) if d is not None else None
    return (frozenset(d), name) if isinstance(d, dict) and d and all(isinstance(k, (str, int, tuple)) for k in d) else None
def literal_keys(d, label):
    if None in d.keys or not d.keys: return None
    return (frozenset(k.value for k in d.keys), label) if all(isinstance(k, ast.Constant) for k in d.keys) else None

_run = {}
def running(mod):
    """The module executed on stand-ins for Blender (layoutcheck.Lab), or None."""
    if mod.path not in _run:
        try: import layoutcheck; _run[mod.path] = layoutcheck.LAB.module(mod.path)
        except Exception: _run[mod.path] = None
    return _run[mod.path]

def up(n):
    """Climbs over `x or y` and `a if c else b`: the parent that really uses the value."""
    p = getattr(n, "_p", None)
    while isinstance(p, ast.BoolOp) or isinstance(p, ast.IfExp) and n is not p.test: n, p = p, getattr(p, "_p", None)
    return n, p

def param_kind(fn, name, mod):
    """What a parameter has to be, from its default and from what the function does with it. None = anything or unknown."""
    k = (id(fn), name)
    if k in _pk: return _pk[k]
    if k in _busy or len(_busy) > 40: return None
    _busy.add(k)
    try: r = _param_kind(fn, name, mod)
    finally: _busy.discard(k)
    if not _busy or r is not None: _pk[k] = r
    return r

def _param_kind(fn, name, mod):
    if mod.rel == "blender/lib/hl.py" and name == "mat": return MAT
    d = default_of(fn, name); ev = []; dk = kind_of(d, fn._s) if d is not None else None
    if dk == NUM: ev.append(NUM)
    elif is_seq(dk) and dk[1] == 3 and dk[2]: ev.append(dk)
    elif dk == STR: ev.append(STR)
    n0 = len(ev); soft = 0; loose = False
    b = fn._in.names.get(name, [])
    for x in b:                                              # used under the same name for something else
        if x[0] not in ("param", "expr"): return None
        if x[0] == "expr" and not (isinstance(x[1], (ast.BoolOp, ast.IfExp)) and mentions(x[1], name)): return None
    uses = _uses(fn).get(name, [])
    for use in uses:
        n, p = up(use); t = type(p); n1 = len(ev)
        if t is ast.Call:
            if n in p.args:
                f = p.func; fid = f.id if isinstance(f, ast.Name) else None
                if fid in ("isinstance", "type", "callable", "hasattr", "issubclass"): return None
                if fid in ("range", "float", "int", "round"): ev.append(NUM); continue
                if fid == "len": loose = True; continue
                if fid in ("str", "repr", "print", "bool", "list", "tuple", "sorted", "enumerate", "zip", "iter", "next", "set", "sum", "min", "max", "abs", "map", "dict"): continue
                if isinstance(f, ast.Attribute):
                    if f.attr == "mat" and isinstance(f.value, ast.Name) and f.value.id == "ctx": ev.append(("matname",)); continue
                    m = module_of(f.value, n._s)
                    if inspect.ismodule(m) and m.__name__ == "math": ev += [NUM] if f.attr in MATHNUM else []; continue
            S = callables(p.func, p._s)
            if S and len(S) == 1 and S[0].node is not None:
                a, bad = assign_args(p, S[0]); q = next((x for x, y in a if y is n), None)
                if q: r = param_kind(S[0].node, q, S[0].mod); ev += [r] if r is not None else []; soft += r == NUM and (id(S[0].node), q) not in _hard
        elif t is ast.keyword:
            c = p._p; S = callables(c.func, c._s)
            if p.arg and S and len(S) == 1 and S[0].node is not None and (p.arg in S[0].kw or any(p.arg == x for x, _ in S[0].pos)):
                r = param_kind(S[0].node, p.arg, S[0].mod); ev += [r] if r is not None else []; soft += r == NUM and (id(S[0].node), p.arg) not in _hard
        elif t is ast.Subscript:
            if n is p.value:
                if isinstance(p.slice, ast.Constant) and isinstance(p.slice.value, str): ev.append(DICT)
                elif isinstance(p.slice, ast.Constant) and isinstance(p.slice.value, int): ev.append(("seq", None, None))
            else:
                r = dict_keys(p.value, p._s)
                if r: ev.append(("keys", *r))
        elif t is ast.Assign:
            if n is p.value and isinstance(p.targets[0], (ast.Tuple, ast.List)) and not any(isinstance(x, ast.Starred) for x in p.targets[0].elts): ev.append(("seq", len(p.targets[0].elts), None))
        elif t is ast.UnaryOp and isinstance(p.op, ast.USub): ev.append(NUM)
        elif t is ast.BinOp:
            o = p.right if n is p.left else p.left; k = kind_of(o, p._s, 4) if not (isinstance(o, ast.Name) and o.id == name) else None; q = type(p.op)
            if k == NUM and (q in (ast.Div, ast.Sub, ast.Pow, ast.FloorDiv, ast.Add) or q is ast.Mult and isinstance(o, ast.Constant) and isinstance(o.value, float)): ev.append(NUM)
            elif q is ast.Add and k == STR: ev.append("text")
        elif t is ast.Compare:
            c = p.comparators[0] if n is p.left else p.left; o = p.ops[0]
            if isinstance(o, (ast.In, ast.NotIn)) and n is p.left and not isinstance(c, (ast.Tuple, ast.List, ast.Set, ast.Constant)): return None      # it looks first whether the name exists
            if isinstance(o, (ast.Lt, ast.Gt, ast.LtE, ast.GtE)) and kind_of(c, p._s, 4) == NUM: ev.append(NUM)
        elif t is ast.Attribute and p.attr in OBJ_ATTR: ev.append(OBJ)
        elif t in (ast.Tuple, ast.List):                       # (w, d, h) handed to something that wants three numbers
            q, z = up(p); S, a = None, None
            if isinstance(z, ast.Call) and q in z.args or isinstance(z, ast.keyword):
                c = z if isinstance(z, ast.Call) else z._p; S = callables(c.func, c._s)
                if S and len(S) == 1 and S[0].node is not None:
                    a, _ = assign_args(c, S[0]); w = next((x for x, y in a if y is q), None); r = param_kind(S[0].node, w, S[0].mod) if w else None
                    if is_seq(r) and r[1] == 3: ev.append(NUM)
        elif t is ast.Dict:
            ks = [x.value if isinstance(x, ast.Constant) else None for x in p.keys]; i = p.values.index(n) if n in p.values else -1; key = ks[i] if i >= 0 else None; r = hs_words(ks).get(key)
            if r: ev.append(("keys", frozenset(r[0]), r[1]))
        if any(isinstance(e, tuple) and e[0] == "keys" for e in ev[n1:]) and maybe(use, fn): ev[n1:] = [e for e in ev[n1:] if not (isinstance(e, tuple) and e[0] == "keys")]
    if ev[n0:].count(NUM) > soft: _hard.add((id(fn), name))
    if loose: ev = [("seq", None, None) if is_seq(e) else e for e in ev]        # it asks for the length itself
    return settle(ev, dk)
_hard = set()
def maybe(n, fn):
    """Is this place of a function only reached sometimes (in a branch, after `or`, behind a return)? Then a name that is not in the table there may still be right."""
    c, p = n, getattr(n, "_p", None); above = set()
    while p is not None and c is not fn:
        above.add(id(p))
        if isinstance(p, (ast.If, ast.IfExp, ast.While)) and c is not p.test or isinstance(p, ast.BoolOp) and c is not p.values[0] or isinstance(p, ast.Try) or isinstance(p, ast.comprehension) and p.ifs or isinstance(p, COMPS) and any(g.ifs for g in p.generators): return True
        c, p = p, getattr(p, "_p", None)
    return isinstance(fn.body, list) and any(isinstance(x, (ast.Return, ast.Raise)) and id(x) not in above and (x.lineno, x.col_offset) < (n.lineno, n.col_offset) for q in fn.body if (q.lineno, q.col_offset) < (n.lineno, n.col_offset) for x in below(q)) if hasattr(n, "lineno") else False

def settle(ev, dk):
    if not ev: return None
    keys = [e for e in ev if isinstance(e, tuple) and e[0] == "keys"]; seqs = [e for e in ev if is_seq(e)]; words = {e for e in ev if isinstance(e, str)}; mats = [e for e in ev if e == ("matname",)]
    if keys and not seqs and not mats:
        if words - {STR, "text"} and not (words == {NUM} and all(isinstance(k, int) for e in keys for k in e[1])): return None
        return ("keys", frozenset().union(*(e[1] for e in keys)), keys[0][2])
    if mats: return ("matname",) if not keys and not seqs and not words - {STR, "text"} else None
    if words and seqs: return None
    if seqs:
        L = {e[1] for e in seqs if e[1] is not None}; return ("seq", next(iter(L)) if len(L) == 1 else None, any(e[2] for e in seqs)) if len(L) < 2 else None
    if words == {STR, "text"}: return "text"
    if words == {STR} and dk == STR: return STR
    return next(iter(words)) if len(words) == 1 else None

def mentions(e, name): return any(isinstance(n, ast.Name) and n.id == name for n in below(e)) if e is not None else False

_us = {}
def _uses(fn):
    """name -> nodes that read it inside the function (not below a nested function or comprehension that has its own variable of that name)."""
    k = id(fn)
    if k not in _us:
        out = {}; own = set(fn._in.names); stack = [(c, frozenset()) for c in (fn.body if isinstance(fn.body, list) else [fn.body])]
        while stack:
            n, hide = stack.pop()
            if isinstance(n, ast.Name):
                if isinstance(n.ctx, ast.Load) and n.id not in hide and n.id in own: out.setdefault(n.id, []).append(n)
                continue
            if isinstance(n, SCOPES): hide = hide | (set(n._in.names) & own)
            stack += [(c, hide) for c in kids(n)]
        _us[k] = out
    return _us[k]

def hs_words(keys):
    """Which keys of a hs dict have a fixed list of words: {key: (words, what)}."""
    S = sets(); ks = {k for k in keys if k}; out = {}
    if "joint" in ks: out.update(joint=(S["JOINTS"], "joints"), feel=(S["FEELS"], "feels"), axis=(S["AX"], "axes"))
    if "prop" in ks: out.update(mat=(S["PHYS"], "physics materials"), collider=(S["COLLIDERS"], "colliders"))
    if "behavior" in ks and not {"joint", "prop"} & ks: pass
    return out

SAY = {NUM: "a number", STR: "a text", BOOL: "True or False", NONE: "None", DICT: "a dict", MAT: "a material", OBJ: "an object", FN: "a function"}
def say(k): return SAY.get(k) or (f"{k[1]} values" if is_seq(k) and k[1] is not None else "a list")

def clash(want, node, scope):
    """Does the argument fit the parameter? Returns a text or None."""
    got = kind_of(node, scope)
    if want == ("matname",):
        t, _ = texts(node, scope, 0, False); bad = sorted(x for x in t if x not in materials())
        if bad: return f"material {bad[0]!r} is in no materials/*.json{like(bad[0], materials())}"
        return f"needs the name of a material, gets {say(got)}" if got in (MAT, OBJ, NUM) or is_seq(got) else None
    if isinstance(want, tuple) and want[0] == "keys":
        t, _ = texts(node, scope, 0, False)
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool): t = {node.value}
        bad = sorted((x for x in t if x not in want[1]), key=str); n = len(want[1])
        if bad and any(type(k) is type(bad[0]) for k in want[1]): return f"{bad[0]!r} is not one of the {want[2]}{like(bad[0], want[1])}" + (f": {', '.join(sorted(map(str, want[1])))}" if n <= 24 else f" ({n} names)")
        return None
    if got is None or got in (NONE, BOOL, FN): return None
    if want == NUM: return f"needs a number, gets {say(got)}" if got in (STR, DICT, MAT, OBJ) or is_seq(got) else None
    if is_seq(want):
        if got in (NUM, MAT, OBJ) or got == STR and want[1] in (2, 3): return f"needs {'(x, y, z)' if want[1] == 3 else say(want)}, gets {say(got)}"
        if is_seq(got) and want[1] in (2, 3) and got[1] is not None and got[1] != want[1]: return f"needs {want[1]} values, gets {got[1]}"
        return None
    if want == "text": return f"needs a text, gets {say(got)}" if got != STR else None
    if want == MAT: return f"needs ctx.mat(name), gets {say(got)}" if got in (STR, NUM, OBJ, DICT) or is_seq(got) and got[2] else None
    if want == OBJ: return f"needs an object, gets {say(got)}" if got in (STR, NUM, MAT, DICT) or is_seq(got) and got[2] else None
    if want == DICT: return f"needs a dict, gets {say(got)}" if got in (STR, NUM) else None
    return None

# ------------------------------------------------------------------ the checks
def check_names(m):
    try: T = symtable.symtable(m.src, m.path, "exec")
    except SyntaxError: return
    known = m.exports() | set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__spec__", "__path__", "__package__", "__builtins__", "__loader__"}; bad = {}
    if any(s is None or s == "fake" for s in m.stars()): return
    stack = [T]
    while stack:
        t = stack.pop(); stack += t.get_children()
        for s in t.get_symbols():
            n = s.get_name()
            if t is T: free = s.is_referenced() and not (s.is_assigned() or s.is_imported() or s.is_namespace())
            else: free = s.is_global() and s.is_referenced()
            if free and n not in known: bad.setdefault(n, []).append(t.get_lineno())
    if not bad: return
    for n in m.by[ast.Name]:
        if n.id in bad and isinstance(n.ctx, ast.Load) and not guarded(n, "NameError") and lookup(n.id, n._s)[0] is None: REP.add(m.path, n.lineno, f"{n.id!r} is not defined{like(n.id, [k for k in known if not k.startswith('__')], 1)}")

def guarded(n, *errors):
    """Is the node inside a try that catches such an error?"""
    c = n
    while hasattr(c, "_p"):
        p = c._p
        if isinstance(p, ast.Try) and c in p.body:
            for h in p.handlers:
                names = {x.id for x in ast.walk(h.type) if isinstance(x, ast.Name)} if h.type is not None else {"Exception"}
                if names & {"Exception", "BaseException", *errors}: return True
        c = p
    return False

def check_unbound(m):
    """A local variable that is read before it is set, seen in the byte code (Python 3.11)."""
    import dis
    op = dis.opmap
    if sys.version_info[:2] != (3, 11): return
    LF, SF, JB, EX = op["LOAD_FAST"], op["STORE_FAST"], {op[k] for k in op if k.startswith(("JUMP_BACKWARD", "POP_JUMP_BACKWARD"))}, op["EXTENDED_ARG"]
    try: stack = [compile(m.tree, m.path, "exec")]
    except (SyntaxError, ValueError): return
    while stack:
        c = stack.pop(); stack += [k for k in c.co_consts if hasattr(k, "co_code")]; n = c.co_argcount + c.co_kwonlyargcount + bool(c.co_flags & 4) + bool(c.co_flags & 8)
        if len(c.co_varnames) <= n: continue
        code = c.co_code; first, load, loops, ext = {}, {}, [], 0
        for i in range(0, len(code), 2):
            o, a = code[i], code[i + 1] | ext
            if o == EX: ext = a << 8; continue
            ext = 0
            if o == SF: first.setdefault(a, i)
            elif o == LF and a >= n: load.setdefault(a, i)
            elif o in JB: loops.append((i + 2 - 2 * a, i))
        for v, i in load.items():
            s = first.get(v)
            if s is None or s < i or any(t <= i and s <= j for t, j in loops): continue
            line = next((p[0] for k, p in enumerate(c.co_positions()) if k * 2 == i), c.co_firstlineno); REP.add(m.path, line, f"{c.co_varnames[v]!r} is used before it is set (in {c.co_name})")

def check_imports(m):
    for n in (*m.by[ast.Import], *m.by[ast.ImportFrom]):
        if not guarded(n, "ImportError", "ModuleNotFoundError"):
            for name in ([a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""]):
                q = find(name, m)
                if q is None: REP.add(m.path, n.lineno, f"there is no module {name!r}" + (" in Blender's Python" if name.split(".")[0] in ("PIL", "scipy", "cv2") else like(name, files()))); continue
                c = files().get(name, [])
                if len(c) > 1 and isinstance(q, Mod) and "/assets/" in q.path and "/assets/" in m.path: REP.add(m.path, n.lineno, f"{len(c)} files are called {name}.py ({', '.join(rel(p) for p in c)}): in one Blender session the first one that was imported is used for all of them", True)
            if isinstance(n, ast.ImportFrom):
                q = find(n.module, m)
                for a in n.names:
                    if a.name == "*": continue
                    if isinstance(q, Mod) and a.name not in q.exports() and not q.error: REP.add(m.path, n.lineno, f"{q.rel} has no {a.name!r}{like(a.name, q.exports())}")
                    elif inspect.ismodule(q) and not hasattr(q, a.name) and real(f"{n.module}.{a.name}") is None: REP.add(m.path, n.lineno, f"module {n.module} has no {a.name!r}")
                    elif n.module == "mathutils" and a.name not in MATHUTILS: REP.add(m.path, n.lineno, f"mathutils has no {a.name!r}")

SKIP_REAL = {"numpy"}
def check_attributes(m):
    for n in m.by[ast.Attribute]:
        if not isinstance(n.value, (ast.Name, ast.Attribute)): continue
        q = module_of(n.value, n._s)
        if isinstance(q, Mod):
            if not isinstance(n.ctx, ast.Load) or q.error or n.attr.startswith("__"): continue
            if n.attr not in q.exports() and not guarded(n, "AttributeError"):
                if any(n.attr in x.names for x in q.by[ast.Global]) or "__getattr__" in q.scope.names: continue
                REP.add(m.path, n.lineno, f"{q.rel} has no {n.attr!r}{like(n.attr, q.exports())}")
        elif inspect.ismodule(q) and not hasattr(q, n.attr) and isinstance(n.ctx, ast.Load) and real(f"{q.__name__}.{n.attr}") is None and not guarded(n, "AttributeError"): REP.add(m.path, n.lineno, f"module {q.__name__} has no {n.attr!r}{like(n.attr, dir(q))}")
        elif q is None and isinstance(n.ctx, ast.Load) and isinstance(n.value, ast.Name):
            c = instance_of(n.value, n._s)
            if c and c[0] == "real":
                if not hasattr(c[1], n.attr): REP.add(m.path, n.lineno, f"{c[1].__name__} has no {n.attr!r}{like(n.attr, dir(c[1]))}")
            elif c and method(c[0], c[1], n.attr) is None and not guarded(n, "AttributeError") and not in_subclass(c[0], c[1], n.attr):
                names = [k for k in c[0]._in.names if not k.startswith("__")]; REP.add(m.path, n.lineno, f"{n.value.id} ({c[0].name} of {c[1].rel}) has no {n.attr!r}{like(n.attr, names)}")

def in_subclass(cls, mod, name):
    """A base class may use what only the classes made from it have (same file)."""
    kin = {cls.name}
    for _ in range(3): kin |= {k.name for k in mod.by[ast.ClassDef] if any(isinstance(b, ast.Name) and b.id in kin for b in k.bases)}
    return any(k.name in kin and name in k._in.names for k in mod.by[ast.ClassDef])

def dead(n):
    """Below `x if False else y` or `if False:`."""
    while hasattr(n, "_p"):
        p = n._p
        if isinstance(p, (ast.IfExp, ast.If)) and isinstance(p.test, ast.Constant) and n is not p.test and (any(n is x for x in p.body) if isinstance(p, ast.If) else n is p.body) != bool(p.test.value): return True
        n = p
    return False
def check_calls(m):
    other = {n.value.attr for n in m.by[ast.Subscript] if isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Attribute)} | {n.func.value.attr for n in m.by[ast.Call] if isinstance(n.func, ast.Attribute) and n.func.attr in ("update", "setdefault") and isinstance(n.func.value, ast.Attribute)}      # tables of other modules that this one adds to
    for c in m.by[ast.Call]:
        f = c.func; s = c._s
        if isinstance(f, ast.Attribute) and f.attr == "mat" and isinstance(f.value, ast.Name) and f.value.id == "ctx" and len(c.args) == 1: check_material(m, c.args[0], s)
        if isinstance(f, ast.Attribute) and f.attr == "place" and isinstance(f.value, ast.Name) and f.value.id in ("ctx", "c") and c.args: check_place(m, c, s)
        S = callables(f, s)
        if not S or guarded(c, "TypeError") or dead(c): continue
        R = [assign_args(c, x) for x in S]
        if all(b for _, b in R): REP.add(m.path, c.lineno, R[0][1]); continue
        if len(S) > 1 or S[0].node is None: continue
        sig = S[0]
        for name, node in R[0][0]:
            if m.layout and sig.name == "place" and name == "rot" and sig.mod.rel.endswith("assemble.py"): want = None
            else: want = param_kind(sig.node, name, sig.mod)
            if want is None or want[0] == "keys" and want[2] in other: continue
            t = clash(want, node, s)
            if t and want == NUM and (id(sig.node), name) not in _hard and kind_of(node, s) not in (MAT, OBJ, DICT): continue          # only the default says number
            if t: REP.add(m.path, getattr(node, "lineno", c.lineno), f"{sig.name}({name}=...): {t}" if not t.startswith("material ") else t)

def check_material(m, e, s):
    t, ok = texts(e, s)
    for x in sorted(t):
        if x not in materials(): REP.add(m.path, e.lineno, f"material {x!r} is in no materials/*.json{like(x, materials())}")
    if not t and isinstance(e, ast.JoinedStr):
        r = "".join(re.escape(str(p.value)) if isinstance(p, ast.Constant) else ".*" for p in e.values)
        if not any(re.fullmatch(r, k) for k in materials()): REP.add(m.path, e.lineno, f"no material fits the pattern {r!r}")

def build_sig(mod):
    """Signature of build(ctx, ...) of an asset module, or None. Follows build = assembler({...})."""
    b = mod.scope.names.get("build")
    if not b: return None
    if b[-1][0] == "func": return sig_of(b[-1][1], mod, "build", 1)
    if b[-1][0] == "expr":
        r = callables(b[-1][1], mod.scope)
        if r and len(r) == 1 and r[0].node is not None: return sig_of(r[0].node, r[0].mod, "build", 1)
        if isinstance(b[-1][1], ast.Call):                      # a function that returns a function
            r = callables(b[-1][1].func, mod.scope)
            if r and len(r) == 1 and isinstance(r[0].node, ast.FunctionDef):
                fn = r[0].node; ret = [x.value.id for x in fn.body if isinstance(x, ast.Return) and isinstance(x.value, ast.Name)]; q = fn._in.names.get(ret[0]) if len(ret) == 1 else None
                if q and q[0][0] == "func": return sig_of(q[0][1], r[0].mod, "build", 1)
    return None
def kinds_of(mod):
    """{kind: Sig} of build = assembler({...})."""
    b = mod.scope.names.get("build")
    if not b or b[-1][0] != "expr" or not isinstance(b[-1][1], ast.Call) or not b[-1][1].args or not isinstance(b[-1][1].args[0], ast.Dict): return {}
    d = b[-1][1].args[0]; out = {}
    for k, v in zip(d.keys, d.values):
        if isinstance(k, ast.Constant): r = callables(v, mod.scope); out[k.value] = r[0] if r and len(r) == 1 else None
    return out

DRY = True                     # False with --static: nothing of the project is executed
PLACE = ("asset", "at", "rot", "id", "on", "scale", "open", "params", "seed")
_done = {}
def check_params(asset, params, where, line):
    """params: {name: value or None}. Compares with build() of the asset. The same question is answered once."""
    k = (asset, repr(sorted(params.items(), key=lambda x: x[0])))
    if k not in _done:
        global REP
        keep, REP = REP, Report()
        try: _params(asset, params, where, line)
        finally: _done[k] = [r[2:] for r in REP.rows]; REP = keep
    for t, note in _done[k]: REP.add(where, line, t, note)
def _params(asset, params, where, line):
    mod = load(f"{BL}/assets/{asset}.py"); sig = build_sig(mod); names = set(params)
    if sig is None:
        if "build" not in mod.exports() and not mod.error: REP.add(where, line, f"asset {asset!r} has no build()")
        return
    know = {p for p, _ in sig.pos} | set(sig.kw); K = kinds_of(mod)
    for n in sorted(names - know):
        if not sig.more: REP.add(where, line, f"{asset}: build() has no parameter {n!r}{like(n, know)}, it has: {', '.join(sorted(know)) or 'none'}")
    if K and "kind" in params and isinstance(params["kind"], str):
        if params["kind"] not in K: REP.add(where, line, f"{asset}: there is no kind {params['kind']!r}{like(params['kind'], K)}, there are: {', '.join(K)}"); return
        g = K[params["kind"]]
        if g is not None:
            have = {p for p, _ in g.pos[1:]} | set(g.kw)
            for n in sorted(names - know - have):
                if g.node is not None and not isinstance(g.node, ast.Lambda): REP.add(where, line, f"{asset}: kind {params['kind']!r} " + (f"has no parameter {n!r}{like(n, have)}" if not g.more else f"does nothing with {n!r}{like(n, have)}"), g.more)
    for n, v in params.items():
        if n in know and v is not None and sig.node is not None:
            want = param_kind(sig.node, n, sig.mod)
            if want is None: continue
            try: node = ast.parse(repr(v), mode="eval").body
            except SyntaxError: continue
            t = clash(want, node, load(f"{BL}/lib/hl.py").scope)
            if t and " is not one of " in t:                      # a branch before the table may know the word: only build() itself can tell
                g = None
                if DRY and all(x is not None for x in params.values()): import layoutcheck; g = layoutcheck.geo_of(asset, params)
                if g is None or not g.error or g.error[0] != "error": continue
                t += f" (build() stops: {g.error[3]})"
            if t: REP.add(where, line, f"{asset}: {n}={v!r}: {t}")

def check_place(m, c, s):
    """What can be read from ctx.place(...) without running the layout."""
    t, ok = texts(c.args[0], s)
    for a in sorted(t):
        if not re.fullmatch(r"[\w/]+", a): continue
        if not os.path.exists(f"{BL}/assets/{a}.py"): REP.add(m.path, c.lineno, f"there is no asset {a!r}{like(a, asset_names())}"); continue
        if len(t) > 1 or not ok: continue
        p = {k.arg: k.value for k in c.keywords if k.arg and k.arg not in PLACE}; d = next((k.value for k in c.keywords if k.arg == "params"), None)
        if isinstance(d, ast.Dict): p.update({k.value: v for k, v in zip(d.keys, d.values) if isinstance(k, ast.Constant)})
        if any(k.arg == "seed" for k in c.keywords): p["seed"] = None
        val = {}
        for k, v in p.items():
            try: val[k] = ast.literal_eval(v) if v is not None else None
            except (ValueError, TypeError, SyntaxError): val[k] = None
        check_params(a, val, m.path, c.lineno)
def asset_names():
    if "assets" not in _facts: _facts["assets"] = [f[len(f"{BL}/assets/"):-3] for v in files().values() for f in v if "/assets/" in f and "_common" not in f]
    return _facts["assets"]

def check_hs(m):
    for n in m.by[ast.keyword]:
        if n.arg in ("behavior", "behaviour"): check_behaviour(m, n.value, n.value._s, n.value.lineno)
    for n in m.by[ast.Dict]:
        ks = [k.value if isinstance(k, ast.Constant) else None for k in n.keys]
        if "behaviour" in ks and "name" in ks: REP.add(m.path, n.lineno, "the app reads hs 'behavior', not 'behaviour'")
        for k, v in zip(ks, n.values):
            if k == "behavior": check_behaviour(m, v, n._s, v.lineno)
        for k, (words, what) in hs_words(ks).items():
            if k not in ks: continue
            v = n.values[ks.index(k)]; t, _ = texts(v, n._s)
            for x in sorted(t):
                if x not in words: REP.add(m.path, v.lineno, f"hs {k}={x!r} is not one of the {what}{like(x, words)}")
        if "joint" in ks and "min" in ks and "max" in ks:
            try:
                a, b = ast.literal_eval(n.values[ks.index("min")]), ast.literal_eval(n.values[ks.index("max")])
                if not b > a: REP.add(m.path, n.lineno, f"joint range is empty: min {a}, max {b}")
                j = texts(n.values[ks.index("joint")], n._s)[0]
                if j == {"slide"} and b > 6: REP.add(m.path, n.lineno, f"slide of {b} m: metres are expected")
            except (ValueError, TypeError, SyntaxError): pass
def check_behaviour(m, v, s, line):
    L = v.elts if isinstance(v, (ast.List, ast.Tuple)) else [v]
    for x in L:
        for t in sorted(texts(x, s)[0]):
            if t and t not in behaviours(): REP.add(m.path, line, f"behaviour {t!r}: there is no app/src/behaviors/{t}.js{like(t, behaviours())}")

def check_files(m):
    """Pictures and data files that are named completely."""
    for n in (*m.by[ast.Constant], *m.by[ast.JoinedStr], *m.by[ast.BinOp]):
        p = n._p if hasattr(n, "_p") else None
        if isinstance(p, (ast.BinOp, ast.JoinedStr, ast.FormattedValue, ast.Expr)): continue
        if isinstance(n, ast.Constant) and (not isinstance(n.value, str) or "." not in n.value or "/" not in n.value): continue
        if isinstance(n, ast.BinOp) and not isinstance(n.op, ast.Add): continue
        for t in sorted(texts(n, n._s)[0])[:80]:
            if not IMAGE.match(t) or "/" not in t: continue
            if isinstance(p, ast.Call) and (any(isinstance(a, ast.Constant) and a.value in ("w", "wb", "a") for a in p.args) or "exists" in ast.dump(p.func)): continue
            q = t if os.path.isabs(t) else f"{ROOT}/{t}"
            if not os.path.isabs(t) and not t.startswith(("assets-src/", "materials/", "spec/", "blender/", "app/")): continue
            if "/build/" in q.replace("\\", "/") or os.path.exists(q) or guarded(n, "OSError", "FileNotFoundError", "IOError"): continue
            if made_here(m, t): continue
            REP.add(m.path, n.lineno, f"file is missing: {rel(q)}")
def made_here(m, t): return "exists" in m.src and os.path.basename(t) in m.src

def check_kind_of_file(m):
    r = m.rel.split("/"); top = m.scope.names
    if m.error: REP.add(m.path, m.error.lineno or 1, f"syntax: {m.error.msg}"); return
    if r[1] == "assets" and not m.name.startswith("_") and not m.name.endswith("_common"):
        if "META" in top or "build" in top:
            if "build" not in top: REP.add(m.path, 1, "META but no build(ctx)")
            if "META" not in top: REP.add(m.path, 1, "build() but no META", True)
            else: check_meta(m, top["META"][0])
        elif not any(re.search(rf"\b{m.name}\b", source(f)) for v in files().values() for f in v if f != m.path and "/scene/" not in f): REP.add(m.path, 1, "no build(ctx), and nobody imports this file", True)
        b = top.get("build")
        if b and b[-1][0] == "func" and not b[-1][1].args.args: REP.add(m.path, b[-1][1].lineno, "build() has to take ctx")
    elif r[1] == "layout" and not m.name.startswith("_"):
        need = "place" if len(r) > 3 else "layout"
        if need not in top: REP.add(m.path, 1, f"no {need}(ctx)")
    elif r[1] == "shell" and m.name in ("interior", "stairs", "openings", "exterior", "roof", "porch") and "build" not in top: REP.add(m.path, 1, "no build(ctx, house)")
def check_meta(m, b):
    try: d = ast.literal_eval(b[1])
    except (ValueError, TypeError, SyntaxError): return
    if not isinstance(d, dict): return
    if d.get("id") != m.name: REP.add(m.path, b[1].lineno, f"META id {d.get('id')!r}, the file is called {m.name}", True)
    s = d.get("size")
    if not (isinstance(s, (list, tuple)) and len(s) == 3 and all(isinstance(x, (int, float)) and x > 0 for x in s)): REP.add(m.path, b[1].lineno, f"META size {s!r}: [width x, depth y, height z] in metres is needed")
    elif max(s) > 30: REP.add(m.path, b[1].lineno, f"META size {s}: metres?", True)

def check_materials():
    """The material files themselves: parents, pictures, values."""
    types = {"standard", "glass", "mirror", "emissive", "fabric", "water", "screen", "foliage", "decal"}; D = materials(); lines = {}
    def line(f, k):
        if f not in lines:
            with open(f, encoding="utf-8-sig") as h: lines[f] = h.read()
        i = lines[f].find(f'"{k}"'); return lines[f].count("\n", 0, i) + 1 if i >= 0 else 1
    for k, (f, d) in D.items():
        if "extends" in d and d["extends"] not in D: REP.add(f, line(f, k), f"{k}: extends {d['extends']!r}, which does not exist{like(d['extends'], D)}")
        if d.get("type", "standard") not in types: REP.add(f, line(f, k), f"{k}: unknown type {d['type']!r}{like(d['type'], types)}")
        for a, p in (d.get("maps") or {}).items():
            if isinstance(p, str) and p and not os.path.exists(p if os.path.isabs(p) else f"{ROOT}/{p}"): REP.add(f, line(f, k), f"{k}: picture {a} is missing: {p}")
        for a in ("color", "tint", "emissive"):
            v = d.get(a)
            if isinstance(v, list) and any(isinstance(x, (int, float)) and x > 1.6 for x in v[:3]) and a != "emissive": REP.add(f, line(f, k), f"{k}: {a} {v} is above 1", True)

CHECKS = (check_kind_of_file, check_names, check_unbound, check_imports, check_attributes, check_calls, check_hs, check_files)
CACHE = f"{HERE}/_cache/pycheck.json"; _sha = {}
def sha(p):
    if p not in _sha:
        try:
            with open(p, "rb") as f: _sha[p] = hashlib.sha1(f.read()).hexdigest()[:16]
        except OSError: _sha[p] = ""
    return _sha[p]
def read_json(p):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}
def write_json(p, d):
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True); t = f"{p}.{os.getpid()}.tmp"
        with open(t, "w", encoding="utf-8") as f: json.dump(d, f)
        os.replace(t, p)
    except OSError: pass
def memory(peak=False):
    """Working memory of this process in MB (0 where Windows cannot be asked)."""
    try:
        import ctypes, ctypes.wintypes as w
        class C(ctypes.Structure): _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [(n, ctypes.c_size_t) for n in ("peak", "now", "a", "b", "c", "d", "page", "peakpage")]
        c = C(); c.cb = ctypes.sizeof(C); k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = w.HANDLE; f = ctypes.windll.psapi.GetProcessMemoryInfo; f.argtypes = (w.HANDLE, ctypes.c_void_p, w.DWORD); f(k.GetCurrentProcess(), ctypes.byref(c), c.cb); return (c.peak if peak else c.now) / 1e6
    except Exception: return 0
LIMIT = 260                                                   # MB: above this the syntax trees go and are read again when they are needed
def forget():
    """Drops all syntax trees and everything that is remembered by their address."""
    for d in (MODS, _grow, _sigs, _real, _pk, _rk, _run, _hard, _us, _busy): d.clear()
    gc.unfreeze(); gc.collect()
_near = {}; _text = {}
def source(p):
    if p not in _text:
        try:
            with open(p, encoding="utf-8-sig") as f: _text[p] = f.read()
        except OSError: _text[p] = ""
    return _text[p]
def needs(path):
    """Files of blender/ that a module looks at: its imports and the assets it names. Read as text: a syntax tree of everything around a small file costs seconds and 400 MB."""
    if path not in _near:
        t = source(path); d = os.path.dirname(path); F = files(); out = set(); A = _facts.setdefault("asset set", set(asset_names()))
        for n in re.findall(r"(?m)(?:^|;|:)\s*from\s+([\w.]+)\s+import\b", t) + re.findall(r"(?m)(?:^|;|:)\s*import\s+([\w., ]+)", t) + re.findall(r"""(\w+)\.py["']""", t):
            for m in n.split(","):
                m = m.split(" as ")[0].strip().split(".")[-1]; c = [x for x in F.get(m, []) if "/scene/" not in x and ("/layout/" not in x or os.path.dirname(x) == d)]; out |= {x for x in c if os.path.dirname(x) == d} or {x for x in c if "/lib/" in x or "/shell/" in x} or set(c)
        _near[path] = (out | {f"{BL}/assets/{a}.py" for a in set(re.findall(r"""["'](\w+/\w+)["']""", t)) & A}) - {path}
    return _near[path]
def closure(path):
    out, st = set(), [path]
    while st: x = st.pop(); st += [y for y in needs(x) if y not in out and y != path]; out |= needs(x)
    return out - {path}
def check(paths):
    """Checks files; what has not changed (the file, everything it looks at, the lists of materials, behaviours and assets) comes from the last run."""
    world = hashlib.sha1(sha(__file__).encode()).hexdigest(); old = read_json(CACHE); old = old if old.get("world") == world else {}; keep = old.get("files", {}); changed = False
    for p in paths:
        e = keep.get(rel(p))
        if e and e["sha"] == sha(p) and all(sha(f"{ROOT}/{q}") == h for q, h in e["near"].items()) and not any(re.search("material|behaviour|no asset|file is missing|no module|nobody imports", r[2]) for r in e["rows"]) and all(x in materials() for x in e["mats"]):
            for f, l, t, n in e["rows"]: REP.add(f"{ROOT}/{f}", l, t, n)
            continue
        if memory() > LIMIT: forget()
        m = load(p); before = len(REP.rows); check_kind_of_file(m); changed = True
        for f in (() if m.error else CHECKS[1:]):
            try: f(m)
            except RecursionError: pass
        near = {} if m.error else {rel(q): sha(q) for q in closure(p)} | {"blender/lib/hl.py": sha(f"{BL}/lib/hl.py"), "blender/lib/lint.py": sha(f"{BL}/lib/lint.py"), "blender/scene/assemble.py": sha(f"{BL}/scene/assemble.py")}
        keep[rel(p)] = {"sha": sha(p), "near": near, "rows": REP.rows[before:], "mats": sorted({n.value for n in m.by[ast.Constant] if isinstance(n.value, str) and n.value in materials()})}
    if changed: write_json(CACHE, {"world": world, "files": keep})

def targets(args):
    """Files and rooms for words on the command line."""
    every = sorted(f for v in files().values() for f in v if "/scene/" not in f and not f.endswith("/preview.py"))
    if not args: return every, None
    out, rooms = [], []
    for a in args:
        a = a.replace("\\", "/").rstrip("/"); q = a[len(ROOT) + 1:] if a.lower().startswith(ROOT.lower() + "/") else a
        hit = [f for f in every if rel(f) == q] or [f for f in every if rel(f) in (f"blender/assets/{q}.py", f"blender/layout/{q}.py", f"blender/{q}.py", f"blender/lib/{q}.py", f"blender/shell/{q}.py")] + [f for f in every if rel(f).startswith((f"blender/assets/{q}/", f"blender/layout/{q}_parts/", f"blender/{q}/", f"blender/layout/{q}/", f"{q}/"))]
        if not hit and os.path.exists(a) and a.endswith(".py"): hit = [os.path.abspath(a).replace("\\", "/")]
        if not hit: print(f"nothing is called {a!r}{like(a, [rel(f) for f in every])}")
        out += [h for h in hit if h not in out]
    return out, None

def rooms_of(paths):
    """Rooms whose layout or parts are among the files."""
    r = set()
    for p in paths:
        q = rel(p).split("/")
        if q[:2] == ["blender", "layout"]: r.add(q[2][:-6] if q[2].endswith("_parts") else q[2][:-3])
    return sorted(r)

def quiet():
    """One thread only. No lower priority any more (lead, 26 Dec 12:25): on a full machine a check below normal got 0 s of processor time in 207 s and never came to an end; at normal priority it is through in seconds."""
    for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(k, "1")

def main():
    gc.disable(); quiet(); a = sys.argv[1:]; opt = {x for x in a if x.startswith("--")}; words = [x for x in a if not x.startswith("--")]; t = time.time()
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if "--help" in opt or "-h" in a: print(__doc__); return 0
    paths, _ = targets(words); globals()["DRY"] = "--static" not in opt
    if words and not paths: return 2
    check(paths); t1 = time.time()
    if not words: check_materials()
    if DRY:
        import layoutcheck
        for r in rooms_of(paths): layoutcheck.placements(r, REP); memory() > LIMIT and (forget(), layoutcheck.forget("--build" in opt))
    if "--build" in opt:
        import layoutcheck
        for p in paths:
            if memory() > LIMIT: forget(); layoutcheck.forget(True)
            if "/assets/" in p and "build" in load(p).scope.names: layoutcheck.try_build(p, REP)
        layoutcheck.save_store()
    only = {rel(p) for p in paths} if words else None
    if only: only |= {f for f, *_ in REP.rows if f.startswith("materials/")} if not words else set()
    bad, notes = REP.show("--notes" in opt, only)
    print(f"{len(paths)} files, {bad} mistake{'s' if bad != 1 else ''}" + (f", {notes} notes (--notes)" if notes and "--notes" not in opt else "") + (f", {t1 - t:.1f} + {time.time() - t1:.1f} s, {memory(True):.0f} MB" if "--time" in opt or not words else "")); return 1 if bad else 0

if __name__ == "__main__":
    sys.modules.setdefault("pycheck", sys.modules["__main__"])        # layoutcheck imports the same module, with the same report
    sys.exit(main())
