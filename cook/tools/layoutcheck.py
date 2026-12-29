"""Runs the layouts and the asset builders WITHOUT Blender, on small stand-ins for bpy, bmesh and mathutils, and looks at the result with plain arithmetic.

  python cook/tools/layoutcheck.py f1_living            the report of one room (several names, or none = all rooms)
  python cook/tools/layoutcheck.py f1_living --short    only what is wrong, without the figures
  python cook/tools/layoutcheck.py f1_living --list     also every thing: id, asset, place, size, what it stands on
  python cook/tools/layoutcheck.py f1_living --quick    no dry build of assets: sizes only from the store, build/scene and META
  python cook/tools/layoutcheck.py f1_living --all      also the notes that are often fine
  python cook/tools/layoutcheck.py f1_living --fresh    runs the layout again although nothing seems to have changed

Nothing is rendered, nothing is written outside cook/tools/_cache: while project code runs, every writing function is switched off.
What the stand-in does not know is in cook/tools/README.md."""
import ast, builtins, contextlib, gc, hashlib, importlib, io, json, math, os, pickle, random, re, shutil, subprocess, sys, threading, time, traceback, types, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
try: import numpy as np
except ImportError: np = None
if __name__ == "__main__": sys.modules.setdefault("layoutcheck", sys.modules["__main__"])
import pycheck
ROOT = os.path.dirname(os.path.dirname(HERE)).replace("\\", "/")
CACHE = os.path.join(HERE, "_cache", "geo")
RAD = math.radians

class Lacks(AttributeError):
    """The stand-in has no such thing. Says nothing about the project."""
class TooLong(BaseException): pass

# =========================================================================================== mathutils
def _num(v):
    try: return [float(x) for x in v]
    except TypeError as e: raise TypeError(f"Vector: expected numbers, got {v!r}"[:160]) from e

class Vector:
    __slots__ = ("d",)
    def __init__(s, v=(0.0, 0.0, 0.0)):
        s.d = _num(v)
        if len(s.d) < 2: raise ValueError("Vector: needs at least 2 numbers")
    @classmethod
    def raw(c, d): v = c.__new__(c); v.d = d; return v
    @classmethod
    def Fill(c, n, x=0.0): return c.raw([float(x)] * n)
    def __len__(s): return len(s.d)
    def __iter__(s): return iter(s.d)
    def __getitem__(s, i): return s.d[i] if not isinstance(i, slice) else tuple(s.d[i])
    def __setitem__(s, i, v): s.d[i] = float(v) if not isinstance(i, slice) else _num(v)
    def __repr__(s): return "Vector(%s)" % (tuple(round(x, 5) for x in s.d),)
    def __array__(s, dtype=None, copy=None): return np.array(s.d, dtype or np.float64)
    def __add__(s, o): return Vector.raw([a + b for a, b in zip(s.d, _same(s, o))])
    __radd__ = __add__
    def __sub__(s, o): return Vector.raw([a - b for a, b in zip(s.d, _same(s, o))])
    def __rsub__(s, o): return Vector.raw([b - a for a, b in zip(s.d, _same(s, o))])
    def __mul__(s, o):
        if isinstance(o, (Vector,)): return Vector.raw([a * b for a, b in zip(s.d, o.d)])
        if isinstance(o, (Matrix, Quaternion, tuple, list)): return NotImplemented
        o = float(o); return Vector.raw([a * o for a in s.d])
    def __rmul__(s, o):
        if isinstance(o, (tuple, list)): return NotImplemented
        o = float(o); return Vector.raw([a * o for a in s.d])
    def __truediv__(s, o): o = float(o); return Vector.raw([a / o for a in s.d])
    def __iadd__(s, o): o = _same(s, o); s.d[:] = [a + b for a, b in zip(s.d, o)]; return s
    def __isub__(s, o): o = _same(s, o); s.d[:] = [a - b for a, b in zip(s.d, o)]; return s
    def __imul__(s, o): s.d[:] = [a * b for a, b in zip(s.d, o.d)] if isinstance(o, Vector) else [a * float(o) for a in s.d]; return s
    def __itruediv__(s, o): s.d[:] = [a / float(o) for a in s.d]; return s
    def __neg__(s): return Vector.raw([-a for a in s.d])
    def __pos__(s): return s.copy()
    def __eq__(s, o): return isinstance(o, Vector) and len(o.d) == len(s.d) and all(abs(a - b) <= 1e-6 * max(1, abs(a)) for a, b in zip(s.d, o.d))
    def __ne__(s, o): return not s == o
    def __lt__(s, o): return s.length < o.length
    def __gt__(s, o): return s.length > o.length
    def __hash__(s): return hash(tuple(s.d))
    def __matmul__(s, o):
        if isinstance(o, Vector): return s.dot(o)
        if isinstance(o, Matrix): return Vector.raw([sum(s.d[i] * o.m[i][j] for i in range(len(s.d))) for j in range(len(o.m[0]))])
        return NotImplemented
    def copy(s): return Vector.raw(s.d[:])
    __copy__ = copy
    def __deepcopy__(s, _): return s.copy()
    def freeze(s): return s
    def dot(s, o): return sum(a * b for a, b in zip(s.d, _same(s, o)))
    def cross(s, o):
        o = _same(s, o)
        if len(o) == 2: return s.d[0] * o[1] - s.d[1] * o[0]
        a, b, c = s.d[:3]; x, y, z = o[:3]; return Vector.raw([b * z - c * y, c * x - a * z, a * y - b * x])
    @property
    def length(s): return math.sqrt(sum(a * a for a in s.d))
    @length.setter
    def length(s, v): k = v / (s.length or 1); s.d[:] = [a * k for a in s.d]
    magnitude = length
    @property
    def length_squared(s): return sum(a * a for a in s.d)
    def normalize(s): k = s.length; s.d[:] = [a / k for a in s.d] if k > 1e-30 else [0.0] * len(s.d)
    def normalized(s): v = s.copy(); v.normalize(); return v
    def negate(s): s.d[:] = [-a for a in s.d]
    def angle(s, o, fallback=None):
        o = Vector(o); k = s.length * o.length
        if k < 1e-30:
            if fallback is None: raise ValueError("Vector.angle(other): zero length vectors have no valid angle")
            return fallback
        return math.acos(max(-1.0, min(1.0, s.dot(o) / k)))
    def angle_signed(s, o, fallback=None): return math.atan2(-s.cross(o), s.dot(o))
    def lerp(s, o, t): return Vector.raw([a + (b - a) * t for a, b in zip(s.d, _same(s, o))])
    def slerp(s, o, t, fallback=None):
        a, b = s.normalized(), Vector(o).normalized(); w = a.angle(b, 0.0)
        return a.lerp(b, t).normalized() if w < 1e-6 or math.pi - w < 1e-6 else (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)
    def project(s, o): o = Vector(o); return o * (s.dot(o) / (o.length_squared or 1))
    def reflect(s, n): n = Vector(n).normalized(); return s - n * (2 * s.dot(n))
    def orthogonal(s): x, y, z = s.d; return Vector((-y, x, 0)) if abs(z) < max(abs(x), abs(y)) else Vector((0, -z, y))
    def rotation_difference(s, o):
        a, b = s.normalized(), Vector(o).normalized(); c = a.dot(b)
        if c > 1 - 1e-12: return Quaternion()
        if c < -1 + 1e-12: return Quaternion(a.orthogonal().normalized(), math.pi)
        x = a.cross(b); return Quaternion((1 + c, *x.d)).normalized()
    def to_track_quat(s, track="Z", up="Y"):
        z = s.normalized() * (-1 if "-" in track else 1); u = Vector((0, 0, 1)) if abs(z.z) < 0.999 else Vector((0, 1, 0)); a = track.strip("-").upper(); b = up.upper()
        y = (u - z * u.dot(z)).normalized(); R = {a: z, b: y}; c = [k for k in "XYZ" if k not in R][0]; i = "XYZ".index(c); p, q = "XYZ"[(i + 1) % 3], "XYZ"[(i + 2) % 3]; R[c] = R[p].cross(R[q])
        return Matrix([[R[k].d[r] for k in "XYZ"] for r in range(3)]).to_quaternion()
    def rotate(s, r): s.d[:] = (_rot3(r) @ s).d
    def to_tuple(s, n=None): return tuple(s.d) if n is None else tuple(round(x, n) for x in s.d)
    def to_2d(s): return Vector.raw(s.d[:2])
    def to_3d(s): return Vector.raw((s.d + [0.0])[:3])
    def to_4d(s): return Vector.raw((s.d + [0.0, 1.0])[:4] if len(s.d) == 2 else (s.d + [1.0])[:4])
    resize_2d = to_2d
def _same(s, o):
    if isinstance(o, Vector): return o.d
    if isinstance(o, (int, float, str)) or o is None or not hasattr(o, "__len__"): raise TypeError(f"Vector and {type(o).__name__} cannot be combined")
    if len(o) != len(s.d): raise ValueError(f"Vector: {len(s.d)} numbers and {len(o)} numbers cannot be combined")
    return o
def _swizzle(names):
    ix = ["xyzw".index(c) for c in names]
    def get(s): return s.d[ix[0]] if len(ix) == 1 else Vector.raw([s.d[i] for i in ix])
    def put(s, v):
        if len(ix) == 1: s.d[ix[0]] = float(v)
        else:
            for i, x in zip(ix, v): s.d[i] = float(x)
    return property(get, put)
for _n in ("x", "y", "z", "w", "xy", "xz", "yz", "yx", "zx", "zy", "xyz"): setattr(Vector, _n, _swizzle(_n))

class Matrix:
    __slots__ = ("m",)
    def __init__(s, rows=None):
        s.m = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)] if rows is None else [_num(r) for r in rows]
    @classmethod
    def raw(c, m): x = c.__new__(c); x.m = m; return x
    @classmethod
    def Identity(c, n): return c.raw([[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)])
    @classmethod
    def Translation(c, v):
        v = _num(v)
        if len(v) < 3: raise ValueError("Matrix.Translation: needs 3 numbers")
        M = c.Identity(4)
        for i in range(3): M.m[i][3] = v[i]
        return M
    @classmethod
    def Rotation(c, a, n, axis=None):
        a = float(a)
        if n == 2: return c.raw([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        if axis is None: raise ValueError("Matrix.Rotation(angle, size, axis): axis of rotation for 3d and 4d matrices is required")
        if isinstance(axis, str): axis = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis]
        R = Quaternion(axis, a).to_matrix(); return R if n == 3 else R.to_4x4()
    @classmethod
    def Scale(c, k, n, axis=None):
        if axis is None: M = c.Identity(n); [M.m[i].__setitem__(i, float(k)) for i in range(min(n, 3))]; return M
        u = Vector(axis).normalized(); M = c.raw([[(1.0 if i == j else 0.0) + (k - 1) * u.d[i] * u.d[j] for j in range(3)] for i in range(3)]); return M if n == 3 else M.to_4x4()
    @classmethod
    def Diagonal(c, v): v = _num(v); return c.raw([[v[i] if i == j else 0.0 for j in range(len(v))] for i in range(len(v))])
    @classmethod
    def LocRotScale(c, l, r, k):
        R = _rot3(r) if r is not None else c.Identity(3); k = Vector(k) if k is not None else Vector((1, 1, 1)); M = c.raw([[R.m[i][j] * k.d[j] for j in range(3)] for i in range(3)]).to_4x4()
        if l is not None: M.translation = l
        return M
    @classmethod
    def OrthoProjection(c, ax, n): raise Lacks("Matrix.OrthoProjection")
    def __len__(s): return len(s.m)
    def __iter__(s): return iter([Vector.raw(r) for r in s.m])
    def __getitem__(s, i): return Vector.raw(s.m[i]) if not isinstance(i, slice) else [Vector.raw(r) for r in s.m[i]]
    def __setitem__(s, i, v): s.m[i][:] = _num(v)
    def __array__(s, dtype=None, copy=None): return np.array(s.m, dtype or np.float64)
    def __repr__(s): return "Matrix(%s)" % ([[round(x, 4) for x in r] for r in s.m],)
    def __eq__(s, o): return isinstance(o, Matrix) and all(abs(a - b) < 1e-6 for p, q in zip(s.m, o.m) for a, b in zip(p, q))
    def __hash__(s): return id(s)
    def copy(s): return Matrix.raw([r[:] for r in s.m])
    __copy__ = copy
    def __deepcopy__(s, _): return s.copy()
    def freeze(s): return s
    def __matmul__(s, o):
        if isinstance(o, Matrix):
            if len(s.m[0]) != len(o.m): raise ValueError("Matrix multiplication: the matrices do not fit together (3x3 and 4x4?)")
            C = list(zip(*o.m)); return Matrix.raw([[sum(a * b for a, b in zip(r, c)) for c in C] for r in s.m])
        if isinstance(o, (Vector, tuple, list)):
            v = o.d if isinstance(o, Vector) else _num(o); n = len(s.m[0])
            if len(v) == n: return Vector.raw([sum(a * b for a, b in zip(r, v)) for r in s.m])
            if n == 4 and len(v) == 3: x, y, z = v; return Vector.raw([r[0] * x + r[1] * y + r[2] * z + r[3] for r in s.m[:3]])
            raise ValueError("Matrix @ Vector: the sizes do not fit together")
        return NotImplemented
    def __mul__(s, k): return Matrix.raw([[a * float(k) for a in r] for r in s.m])
    __rmul__ = __mul__
    def __add__(s, o): return Matrix.raw([[a + b for a, b in zip(p, q)] for p, q in zip(s.m, o.m)])
    def __sub__(s, o): return Matrix.raw([[a - b for a, b in zip(p, q)] for p, q in zip(s.m, o.m)])
    def __neg__(s): return s * -1
    def transposed(s): return Matrix.raw([list(r) for r in zip(*s.m)])
    def transpose(s): s.m = s.transposed().m
    def identity(s): s.m = Matrix.Identity(len(s.m)).m
    def zero(s): s.m = [[0.0] * len(r) for r in s.m]
    def determinant(s): a, b, c = [r[:3] for r in s.m[:3]]; return a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]) if len(s.m) > 2 else s.m[0][0] * s.m[1][1] - s.m[0][1] * s.m[1][0]
    def inverted(s, fallback=None):
        n = len(s.m); A = [r[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, r in enumerate(s.m)]
        for i in range(n):
            p = max(range(i, n), key=lambda k: abs(A[k][i]))
            if abs(A[p][i]) < 1e-14:
                if fallback is not None: return fallback
                raise ValueError("Matrix.invert(ed): matrix does not have an inverse")
            A[i], A[p] = A[p], A[i]; k = A[i][i]; A[i] = [x / k for x in A[i]]
            for j in range(n):
                if j != i and A[j][i]: k = A[j][i]; A[j] = [x - k * y for x, y in zip(A[j], A[i])]
        return Matrix.raw([r[n:] for r in A])
    def inverted_safe(s): return s.inverted(Matrix.Identity(len(s.m)))
    def invert(s, fallback=None): s.m = s.inverted(fallback).m
    def to_3x3(s): return Matrix.raw([r[:3] for r in s.m[:3]])
    def to_4x4(s): return Matrix.raw([(r + [0.0] * 4)[:4] for r in s.m[:3]] + [[0.0, 0.0, 0.0, 1.0]]) if len(s.m) < 4 else s.copy()
    @property
    def translation(s): return Vector.raw([r[3] for r in s.m[:3]])
    @translation.setter
    def translation(s, v):
        for i, x in enumerate(_num(v)[:3]): s.m[i][3] = x
    def to_translation(s): return s.translation
    def to_scale(s): return Vector.raw([math.sqrt(sum(s.m[i][j] ** 2 for i in range(3))) for j in range(3)])
    def normalized(s): k = s.to_scale().d; M = s.copy(); [M.m[i].__setitem__(j, M.m[i][j] / (k[j] or 1)) for i in range(3) for j in range(3)]; return M
    def to_quaternion(s):
        m = s.normalized().m; t = m[0][0] + m[1][1] + m[2][2]
        if t > 0: k = math.sqrt(t + 1) * 2; return Quaternion((k / 4, (m[2][1] - m[1][2]) / k, (m[0][2] - m[2][0]) / k, (m[1][0] - m[0][1]) / k))
        i = max(range(3), key=lambda a: m[a][a]); j, k = (i + 1) % 3, (i + 2) % 3; r = math.sqrt(max(1 + m[i][i] - m[j][j] - m[k][k], 1e-30)) * 2; q = [0.0] * 4
        q[0] = (m[k][j] - m[j][k]) / r; q[i + 1] = r / 4; q[j + 1] = (m[j][i] + m[i][j]) / r; q[k + 1] = (m[k][i] + m[i][k]) / r; return Quaternion(q)
    def to_euler(s, order="XYZ", compat=None):
        m = s.normalized().m; c = math.hypot(m[0][0], m[1][0])
        return Euler((math.atan2(m[2][1], m[2][2]), math.atan2(-m[2][0], c), math.atan2(m[1][0], m[0][0])) if c > 1e-6 else (math.atan2(-m[1][2], m[1][1]), math.atan2(-m[2][0], c), 0))
    def decompose(s): return s.translation, s.to_quaternion(), s.to_scale()
    @property
    def col(s): return [Vector.raw([r[j] for r in s.m]) for j in range(len(s.m[0]))]
    @property
    def row(s): return [Vector.raw(r) for r in s.m]
    @property
    def is_negative(s): return s.determinant() < 0

class Euler:
    __slots__ = ("d", "order")
    def __init__(s, v=(0, 0, 0), order="XYZ"): s.d = _num(v); s.order = order; s._three()
    def _three(s):
        if len(s.d) != 3: raise ValueError("Euler: needs 3 numbers")
    def __len__(s): return 3
    def __iter__(s): return iter(s.d)
    def __getitem__(s, i): return s.d[i]
    def __setitem__(s, i, v): s.d[i] = float(v)
    def __repr__(s): return "Euler(%s)" % (tuple(round(x, 4) for x in s.d),)
    def copy(s): return Euler(s.d, s.order)
    def to_matrix(s):
        R = Matrix.Identity(3)
        for k in s.order: i = "XYZ".index(k); R = Matrix.Rotation(s.d[i], 3, k) @ R
        return R
    def to_quaternion(s): return s.to_matrix().to_quaternion()
    def rotate(s, r): s.d = (_rot3(r) @ s.to_matrix()).to_euler().d
    def rotate_axis(s, ax, a): s.d = (s.to_matrix() @ Matrix.Rotation(a, 3, ax)).to_euler().d
for _n in "xyz": setattr(Euler, _n, _swizzle(_n))

class Quaternion:
    __slots__ = ("d",)
    def __init__(s, a=(1, 0, 0, 0), angle=None):
        if angle is None: s.d = _num(a) if len(a) == 4 else Euler(a).to_quaternion().d
        else: v = Vector(a).normalized(); k = math.sin(float(angle) / 2); s.d = [math.cos(float(angle) / 2), *[x * k for x in v.d]]
    def __len__(s): return 4
    def __iter__(s): return iter(s.d)
    def __getitem__(s, i): return s.d[i]
    def __repr__(s): return "Quaternion(%s)" % (tuple(round(x, 4) for x in s.d),)
    w, x, y, z = (property(lambda s, i=i: s.d[i]) for i in range(4))
    def copy(s): return Quaternion(s.d)
    def normalized(s): k = math.sqrt(sum(a * a for a in s.d)) or 1; return Quaternion([a / k for a in s.d])
    def normalize(s): s.d = s.normalized().d
    def conjugated(s): a, b, c, d = s.d; return Quaternion((a, -b, -c, -d))
    def inverted(s): return s.conjugated().normalized()
    def dot(s, o): return sum(a * b for a, b in zip(s.d, o.d))
    @property
    def angle(s): return 2 * math.acos(max(-1, min(1, s.d[0])))
    @property
    def axis(s): v = Vector(s.d[1:]); return v.normalized() if v.length > 1e-9 else Vector((1, 0, 0))
    def to_axis_angle(s): return s.axis, s.angle
    def to_matrix(s): w, x, y, z = s.normalized().d; return Matrix.raw([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
    def to_euler(s, order="XYZ", compat=None): return s.to_matrix().to_euler()
    def rotation_difference(s, o): return s.inverted() @ o
    def slerp(s, o, t):
        c = s.dot(o); b = o if c >= 0 else Quaternion([-x for x in o.d]); c = min(abs(c), 1); w = math.acos(c)
        if w < 1e-6: return b.copy()
        return Quaternion([(math.sin((1 - t) * w) * p + math.sin(t * w) * q) / math.sin(w) for p, q in zip(s.d, b.d)])
    def __matmul__(s, o):
        if isinstance(o, Quaternion): a, b, c, d = s.d; e, f, g, h = o.d; return Quaternion((a * e - b * f - c * g - d * h, a * f + b * e + c * h - d * g, a * g - b * h + c * e + d * f, a * h + b * g - c * f + d * e))
        if isinstance(o, (Vector, tuple, list)): return s.to_matrix() @ Vector(o)
        return NotImplemented
def _rot3(r): return r.to_3x3() if isinstance(r, Matrix) else r.to_matrix() if isinstance(r, (Euler, Quaternion)) else Euler(r).to_matrix()

class noise:
    """Value noise, smooth and between -1 and 1 like the real one, but with other values."""
    @staticmethod
    def _h(i, j, k): n = (i * 73856093 ^ j * 19349663 ^ k * 83492791) & 0xffffffff; n = (n ^ (n >> 13)) * 1274126177 & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
    @staticmethod
    def noise(p, noise_basis=None):
        x, y, z = p[0], p[1], p[2]; i, j, k = math.floor(x), math.floor(y), math.floor(z); u, v, w = x - i, y - j, z - k; u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w); h = noise._h
        a = h(i, j, k) * (1 - u) + h(i + 1, j, k) * u; b = h(i, j + 1, k) * (1 - u) + h(i + 1, j + 1, k) * u; c = h(i, j, k + 1) * (1 - u) + h(i + 1, j, k + 1) * u; d = h(i, j + 1, k + 1) * (1 - u) + h(i + 1, j + 1, k + 1) * u
        return 0.7 * ((a * (1 - v) + b * v) * (1 - w) + (c * (1 - v) + d * v) * w)
    @staticmethod
    def fractal(p, H=1.0, lacunarity=2.0, octaves=4, noise_basis=None): return noise.noise(p) + 0.5 * noise.noise([q * lacunarity for q in p])
    turbulence_vector = staticmethod(lambda p, *a, **k: noise.noise_vector(p))
    turbulence = staticmethod(lambda p, octaves=2, hard=False, **k: abs(noise.noise(p)))
    hetero_terrain = hybrid_multi_fractal = multi_fractal = ridged_multi_fractal = staticmethod(lambda p, *a, **k: noise.noise(p))
    cell = staticmethod(lambda p: noise._h(*[math.floor(q) for q in p]))
    @staticmethod
    def noise_vector(p, noise_basis=None): return Vector((noise.noise(p), noise.noise((p[1] + 31.4, p[2], p[0])), noise.noise((p[2], p[0] + 17.7, p[1]))))
    _r = random.Random(1)
    seed_set = staticmethod(lambda n: noise._r.seed(n)); random = staticmethod(lambda: noise._r.random())
    @staticmethod
    def random_unit_vector(size=3): return Vector([noise._r.gauss(0, 1) for _ in range(size)]).normalized()
    @staticmethod
    def voronoi(p, *a, **k):
        P = [Vector(p) + noise.noise_vector([q + i for q in p]) for i in range(4)]; P.sort(key=lambda q: (q - Vector(p)).length); return [(q - Vector(p)).length for q in P], P

class BVHTree:
    """Rays against all triangles, one after the other: slow for many rays, but short to write and right."""
    def __init__(s, T, ids): s.T, s.ids = T, ids; s.e1, s.e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; s.lo, s.hi = T.min(1) if len(T) else None, T.max(1) if len(T) else None
    @classmethod
    def FromPolygons(c, V, F, all_triangles=False, epsilon=0.0):
        V = np.array([tuple(v) for v in V], float).reshape(-1, 3); t = [(f[0], f[i], f[i + 1], k) for k, f in enumerate(F) for i in range(1, len(f) - 1)]; t = np.array(t, int).reshape(-1, 4); return c(V[t[:, :3]], t[:, 3])
    @classmethod
    def FromBMesh(c, bm, epsilon=0.0): V = {v: i for i, v in enumerate(bm.verts)}; return c.FromPolygons([v.co for v in V], [[V[v] for v in f.verts] for f in bm.faces])
    @classmethod
    def FromObject(c, o, dg=None, **k): return c.FromPolygons(o.data.arr(), [p.vertices for p in o.data.polygons])
    def ray_cast(s, o, d, far=1e30):
        if not len(s.T): return None, None, None, None
        o, d = np.array(tuple(o), float), np.array(tuple(d), float); d = d / (np.linalg.norm(d) or 1); ax = int(np.argmax(np.abs(d))); a, b = [i for i in range(3) if i != ax]
        if abs(d[ax]) > 0.9999: I = np.nonzero((s.lo[:, a] <= o[a] + 1e-6) & (s.hi[:, a] >= o[a] - 1e-6) & (s.lo[:, b] <= o[b] + 1e-6) & (s.hi[:, b] >= o[b] - 1e-6))[0]
        else: I = np.arange(len(s.T))
        if not len(I): return None, None, None, None
        e1, e2 = s.e1[I], s.e2[I]; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-14; inv = 1 / np.where(ok, det, 1); t0 = o - s.T[I, 0]; u = (t0 * p).sum(1) * inv; q = np.cross(t0, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv
        ok &= (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t >= 0) & (t <= far)
        if not ok.any(): return None, None, None, None
        k = int(np.argmin(np.where(ok, t, 1e30))); n = np.cross(e1[k], e2[k]); n = n / (np.linalg.norm(n) or 1); return Vector(o + d * t[k]), Vector(n), int(s.ids[I[k]]), float(t[k])
    def find_nearest(s, p, far=1e30):
        if not len(s.T): return None, None, None, None
        p = np.array(tuple(p), float); c = np.maximum(np.maximum(s.lo - p, p - s.hi), 0); c = np.einsum("ij,ij->i", c, c); near = np.argpartition(c, 24)[:24] if len(c) > 24 else np.arange(len(c)); near = near[np.argsort(c[near])]; best = (1e30, None, None)
        for i in near:
            if c[i] > best[0] ** 2: break                          # the box of this triangle is further away than the best point
            q = _on_triangle(p, *s.T[i]); r = float(np.linalg.norm(q - p))
            if r < best[0]: best = (r, q, i)
        r, q, i = best
        if r > far: return None, None, None, None
        n = np.cross(s.e1[i], s.e2[i]); return Vector(q), Vector(n / (np.linalg.norm(n) or 1)), int(s.ids[i]), r
    def find_nearest_range(s, p, far=1e30): r = s.find_nearest(p, far); return [r] if r[0] is not None else []
    def overlap(s, o): return [(int(s.ids[i]), int(o.ids[j])) for i in range(len(s.T)) for j in np.nonzero((o.lo <= s.hi[i]).all(1) & (o.hi >= s.lo[i]).all(1))[0]]
def _on_triangle(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a; d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0: return a
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3: return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: return a + ab * (d1 / ((d1 - d3) or 1))
    cp = p - c; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6: return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: return a + ac * (d2 / ((d2 - d6) or 1))
    va = d3 * d6 - d5 * d4
    if va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0: return b + (c - b) * ((d4 - d3) / (((d4 - d3) + (d5 - d6)) or 1))
    k = 1 / ((va + vb + vc) or 1); return a + ab * (vb * k) + ac * (vc * k)

def _area2(P): return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
def _in_poly(p, P):
    x, y = p[0], p[1]; c = False; j = len(P) - 1
    for i in range(len(P)):
        if (P[i][1] > y) != (P[j][1] > y) and x < (P[j][0] - P[i][0]) * (y - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]: c = not c
        j = i
    return c
HINTS = []                     # what a dry build notices on the way: (file, line, text)
def fill(loops):
    """Triangles of flat outlines with holes, as numbers into all points one after the other. Outlines that lie in another one are its holes. Ears are cut one by one."""
    base, L = 0, []
    for p in loops: L.append([(q[0], q[1], base + i) for i, q in enumerate(p)]); base += len(p)
    L = [p for p in L if len(p) > 2]
    if len(L) > 1:
        big = max(L, key=lambda p: abs(_area2(p))); cross = [q for q in L if q is not big and any(_cross(q[i], q[(i + 1) % len(q)], big[j], big[(j + 1) % len(big)]) for i in range(len(q)) for j in range(len(big)))]
        if cross: L = [q for q in L if not any(q is c for c in cross)]; HINTS.append((*here("/assets/", "/shell/"), "a hole goes through the outline it is cut into"))
    depth = [sum(1 for q in L if q is not p and _in_poly(p[0], q)) for p in L]; out = []
    for p, d in zip(L, depth):
        if d % 2: continue
        P = p if _area2(p) > 0 else p[::-1]; holes = [q if _area2(q) < 0 else q[::-1] for q, e in zip(L, depth) if e == d + 1 and _in_poly(q[0], p)]
        for h in sorted(holes, key=lambda q: -max(a[0] for a in q)):         # a cut from the rightmost point of the hole to a point of the outline it can see
            k = max(range(len(h)), key=lambda i: h[i][0]); a = h[k]; best = None
            for i, b in sorted(enumerate(P), key=lambda t: (t[1][0] - a[0]) ** 2 + (t[1][1] - a[1]) ** 2)[:40]:
                if not any(_cross(a, b, P[j], P[(j + 1) % len(P)]) for j in range(len(P))) and not any(_cross(a, b, h[j], h[(j + 1) % len(h)]) for j in range(len(h))): best = i; break
            best = best if best is not None else 0; P = P[:best + 1] + h[k:] + h[:k + 1] + P[best:]
        guard = 0
        while len(P) > 3 and guard < len(P):
            a, b, c = P[-1], P[0], P[1]; s = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if s > 1e-16 and not any(_in_tri(q, a, b, c) for q in P[2:-1] if q[2] not in (a[2], b[2], c[2])): out.append((a[2], b[2], c[2])); P = P[1:]; guard = 0
            elif abs(s) <= 1e-16: P = P[1:]; guard = 0
            else: P = P[1:] + P[:1]; guard += 1
        out += [(P[0][2], P[i][2], P[i + 1][2]) for i in range(1, len(P) - 1)]
    return out
def _side(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
def _in_tri(q, a, b, c): return _side(a, b, q) >= -1e-14 and _side(b, c, q) >= -1e-14 and _side(c, a, q) >= -1e-14
def _cross(a, b, c, d):
    if a[2] in (c[2], d[2]) or b[2] in (c[2], d[2]): return False
    return (_side(a, b, c) > 0) != (_side(a, b, d) > 0) and (_side(c, d, a) > 0) != (_side(c, d, b) > 0)
def tessellate_polygon(loops):
    P = [Vector(p) for l in loops for p in l]; n = Vector((0, 0, 0)); f = loops[0]
    for i in range(len(f)): n += Vector(f[i]).to_3d().cross(Vector(f[(i + 1) % len(f)]).to_3d())
    d = max(range(3), key=lambda i: abs(n.d[i])); a, b = [i for i in range(3) if i != d]; return fill([[(p[a], p[b]) for p in l] for l in loops])

# =========================================================================================== bpy: names, meshes, objects
class Bag:
    """Settings of something the stand-in does not calculate (cloth, lights, nodes): takes everything, answers with more of the same."""
    def __init__(s, **k): s.__dict__.update(k)
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        b = Bag(); s.__dict__[n] = b; return b
    def __call__(s, *a, **k): return Bag()
    def __getitem__(s, k): return Bag()
    def __setitem__(s, k, v): pass
    def __iter__(s): return iter(())
    def __len__(s): return 0
    def __bool__(s): return True
    def __contains__(s, k): return False
    def __float__(s): return 0.0

class Material:
    def __init__(s, name): s.name, s.users = name, 1
    def __repr__(s): return f"<material {s.name}>"
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        return s.__dict__.setdefault(n, Bag())
    def copy(s): return Material(s.name + ".001")

class Slots(list):
    def append(s, m):
        if m is not None and not isinstance(m, Material): raise TypeError(f"materials.append() wants a material, got {m!r} (ctx.mat(name) forgotten?)"[:160])
        list.append(s, m)
    def clear(s): del s[:]
    def pop(s, index=-1): return list.pop(s, index)
    def get(s, n, d=None): return next((m for m in s if m and m.name == n), d)
    def keys(s): return [m.name if m else "" for m in s]

class Layer:
    """UV map or another attribute of a mesh. The numbers are kept only where somebody sets them with foreach_set."""
    def __init__(s, me, name, n, kind="uv"): s.me, s.name, s.n, s.kind, s.a, s.active, s.active_render = me, name, n, kind, None, True, True
    @property
    def data(s): return s
    uv = data
    def __len__(s): return s.n()
    def arr(s):
        if s.a is None or len(s.a) != s.n() * s.wide(): s.a = np.zeros(s.n() * s.wide())
        return s.a
    def wide(s): return {"uv": 2, "FLOAT2": 2, "FLOAT_VECTOR": 3, "FLOAT_COLOR": 4, "BYTE_COLOR": 4}.get(s.kind, 1)
    def foreach_get(s, name, buf): _get(buf, s.arr(), name)
    def foreach_set(s, name, buf): s.a = _set(buf, s.n() * s.wide(), name)
    def __getitem__(s, i): return LayerItem(s, i)
    def __iter__(s): return (LayerItem(s, i) for i in range(len(s)))
class LayerItem:
    __slots__ = ("l", "i")
    def __init__(s, l, i): s.l, s.i = l, i
    def _g(s): w = s.l.wide(); a = s.l.arr()[s.i * w:s.i * w + w]; return Vector(a) if w > 1 else a[0]
    def _p(s, v): w = s.l.wide(); s.l.arr()[s.i * w:s.i * w + w] = tuple(v) if w > 1 else v
    uv = vector = color = value = property(_g, _p)
class Layers:
    def __init__(s, me, n, kind="uv"): s.me, s.n, s.kind, s.l = me, n, kind, []
    def new(s, name="UVMap", type=None, domain=None, do_init=True):
        n = {"POINT": lambda: len(s.me.arr()), "CORNER": lambda: len(s.me.lv), "FACE": lambda: len(s.me.ls), "EDGE": lambda: len(s.me.edge_array()[0])}.get(domain, s.n); l = Layer(s.me, name, n, type or s.kind); s.l.append(l); return l
    def get(s, n, d=None): return next((l for l in s.l if l.name == n), d)
    def __contains__(s, n): return s.get(n) is not None
    def __getitem__(s, k):
        if isinstance(k, (int, slice)): return s.l[k]
        l = s.get(k)
        if l is None: raise KeyError(f'bpy_prop_collection[key]: key "{k}" not found')
        return l
    def __iter__(s): return iter(list(s.l))
    def __len__(s): return len(s.l)
    def remove(s, l): s.l.remove(l)
    def keys(s): return [l.name for l in s.l]
    @property
    def active(s): return s.l[0] if s.l else None
    @active.setter
    def active(s, v): pass

def _get(buf, a, name):
    a = np.asarray(a).ravel()
    if len(buf) != len(a): raise ValueError(f"foreach_get({name!r}): the array has {len(buf)} places, {len(a)} are needed")
    buf[:] = a if isinstance(buf, np.ndarray) else a.tolist()
def _set(buf, n, name):
    a = np.array(buf, float).ravel()
    if len(a) != n: raise ValueError(f"foreach_set({name!r}): the array has {len(a)} numbers, {n} are needed")
    return a

class MVert:
    __slots__ = ("co", "index", "me", "select", "hide")
    def __init__(s, me, i, co): s.me, s.index, s.co = me, i, co
    def __setattr__(s, n, v): object.__setattr__(s, n, Vector(v) if n == "co" and not isinstance(v, Vector) else v)
    @property
    def normal(s): return Vector(s.me.vert_normals()[s.index])
    @property
    def groups(s): return []
class MPoly:
    __slots__ = ("me", "index")
    def __init__(s, me, i): s.me, s.index = me, i
    @property
    def loop_start(s): return int(s.me.ls[s.index])
    @property
    def loop_total(s): return int(s.me.lt[s.index])
    @property
    def loop_indices(s): a = s.loop_start; return range(a, a + s.loop_total)
    @property
    def vertices(s): a = s.loop_start; return s.me.lv[a:a + s.loop_total].tolist()
    @property
    def normal(s): return Vector(s.me.face_normals()[0][s.index])
    @property
    def area(s): return float(s.me.face_normals()[1][s.index])
    @property
    def center(s): return Vector(s.me.arr()[s.vertices].mean(0))
    material_index = property(lambda s: int(s.me.mi[s.index]), lambda s, v: s.me.mi.__setitem__(s.index, int(v)))
    use_smooth = property(lambda s: True, lambda s, v: None); select = property(lambda s: False, lambda s, v: None)
    edge_keys = property(lambda s: [tuple(sorted((a, b))) for a, b in zip(s.vertices, s.vertices[1:] + s.vertices[:1])])
    def flip(s): a = s.loop_start; n = s.loop_total; s.me.lv[a:a + n] = s.me.lv[a:a + n][::-1].copy(); s.me.dirty()
class MLoop:
    __slots__ = ("me", "index")
    def __init__(s, me, i): s.me, s.index = me, i
    vertex_index = property(lambda s: int(s.me.lv[s.index])); edge_index = property(lambda s: int(s.me.edge_array()[1][s.index]))
    normal = property(lambda s: Vector(s.me.face_normals()[0][s.me.loop_face()[s.index]]))
class MEdge:
    __slots__ = ("me", "index")
    def __init__(s, me, i): s.me, s.index = me, i
    vertices = property(lambda s: s.me.edge_array()[0][s.index].tolist()); key = property(lambda s: tuple(s.vertices))
    use_edge_sharp = property(lambda s: False, lambda s, v: None); use_seam = property(lambda s: False, lambda s, v: None)
class MTri:
    __slots__ = ("me", "index")
    def __init__(s, me, i): s.me, s.index = me, i
    vertices = property(lambda s: s.me.triangles()[0][s.index].tolist()); polygon_index = property(lambda s: int(s.me.triangles()[1][s.index])); material_index = property(lambda s: int(s.me.mi[s.polygon_index]))
    loops = property(lambda s: s.me.triangles()[2][s.index].tolist())
class Many:
    """vertices, polygons, loops, edges of a mesh."""
    def __init__(s, me, what): s.me, s.what = me, what
    def __len__(s): m = s.me; return len(m.arr()) if s.what == "v" else len(m.ls) if s.what == "p" else len(m.lv) if s.what == "l" else len(m.edge_array()[0]) if s.what == "e" else len(m.triangles()[0])
    def __bool__(s): return len(s) > 0
    def _one(s, i): return s.me.verts()[i] if s.what == "v" else {"p": MPoly, "l": MLoop, "e": MEdge, "t": MTri}[s.what](s.me, i)
    def __getitem__(s, i):
        n = len(s)
        if isinstance(i, slice): return [s._one(k) for k in range(*i.indices(n))]
        if not -n <= i < n: raise IndexError(f"bpy_prop_collection[index]: index {i} out of range, size {n}")
        return s._one(int(i) % n)
    def __iter__(s): return iter(s.me.verts()) if s.what == "v" else (s._one(i) for i in range(len(s)))
    def add(s, n):
        m = s.me; m.dirty()
        if s.what == "v": m.set_co(np.vstack([m.arr(), np.zeros((n, 3))]))
        elif s.what == "l": m.lv = np.concatenate([m.lv, np.zeros(n, int)])
        elif s.what == "p": m.ls, m.lt, m.mi = [np.concatenate([a, np.zeros(n, int)]) for a in (m.ls, m.lt, m.mi)]
        else: pass
    def foreach_get(s, name, buf): _get(buf, s.me.read(s.what, name), name)
    def foreach_set(s, name, buf): s.me.write(s.what, name, buf, len(s))

class Mesh:
    def __init__(s, name="Mesh"):
        s.name, s.users, s._co, s._v, s.lv, s.ls, s.lt, s.mi, s.materials, s.more, s.times, s.cuts, s.tag, s._c, s.p = name, 0, np.zeros((0, 3)), None, np.zeros(0, int), np.zeros(0, int), np.zeros(0, int), np.zeros(0, int), Slots(), 0, 1.0, {}, None, {}, {}
        s.uv_layers = Layers(s, lambda: len(s.lv)); s.attributes = Layers(s, lambda: len(s.arr()), "FLOAT"); s.color_attributes = s.vertex_colors = Layers(s, lambda: len(s.lv), "FLOAT_COLOR"); s.shape_keys = None; s.use_auto_smooth = True
    vertices = property(lambda s: Many(s, "v")); polygons = property(lambda s: Many(s, "p")); loops = property(lambda s: Many(s, "l")); edges = property(lambda s: Many(s, "e")); loop_triangles = property(lambda s: Many(s, "t"))
    corner_normals = property(lambda s: Many(s, "l")); vertex_normals = property(lambda s: Many(s, "v")); polygon_normals = property(lambda s: Many(s, "p"))
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        raise Lacks(f"stand-in: Mesh.{n}")
    def __getitem__(s, k): return s.p[k]
    def __setitem__(s, k, v): s.p[k] = v
    def __contains__(s, k): return k in s.p
    def get(s, k, d=None): return s.p.get(k, d)
    def dirty(s): s._c = {}
    def arr(s):
        if s._v is not None: s._co = np.array([v.co.d for v in s._v], float).reshape(-1, 3); s._v = None; s.dirty()
        return s._co
    def set_co(s, a): s._co, s._v = np.asarray(a, float).reshape(-1, 3), None; s.tag = s.tag if s.tag is not None and len(s.tag) == len(s._co) else None; s.dirty()
    def verts(s):
        if s._v is None: s._v = [MVert(s, i, Vector.raw(c)) for i, c in enumerate(s._co.tolist())]
        return s._v
    def loop_face(s): return np.repeat(np.arange(len(s.lt)), s.lt)
    def triangles(s):
        """Triangle corners (vertex numbers), their polygon, their loops: fans."""
        if "t" not in s._c:
            n = np.maximum(s.lt - 2, 0); f = np.repeat(np.arange(len(n)), n); k = np.arange(len(f)) - np.repeat(np.cumsum(n) - n, n); a = s.ls[f]; L = np.stack([a, a + k + 1, a + k + 2], 1) if len(f) else np.zeros((0, 3), int); s._c["t"] = (s.lv[L], f, L)
        return s._c["t"]
    def face_normals(s):
        s.arr()
        if "n" not in s._c:
            T, f, _ = s.triangles(); P = s._co[T] if len(T) else np.zeros((0, 3, 3)); c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); N = np.stack([np.bincount(f, c[:, i], len(s.ls)) for i in range(3)], 1) if len(f) else np.zeros((len(s.ls), 3)); a = np.linalg.norm(N, axis=1); s._c["n"] = (N / np.maximum(a, 1e-30)[:, None], a / 2)
        return s._c["n"]
    def vert_normals(s):
        s.arr()
        if "vn" not in s._c: N, A = s.face_normals(); w = N[s.loop_face()] * A[s.loop_face()][:, None]; V = np.stack([np.bincount(s.lv, w[:, i], len(s._co)) for i in range(3)], 1); s._c["vn"] = V / np.maximum(np.linalg.norm(V, axis=1), 1e-30)[:, None]
        return s._c["vn"]
    def edge_array(s):
        if "e" not in s._c:
            nx = np.arange(len(s.lv)) + 1; nx[(s.ls + s.lt - 1)[s.lt > 0]] = s.ls[s.lt > 0]; E = np.sort(np.stack([s.lv, s.lv[nx]], 1), 1) if len(s.lv) else np.zeros((0, 2), int); s._c["e"] = tuple(np.unique(E, axis=0, return_inverse=True)) if len(E) else (E, np.zeros(0, int)); s._c["e"] = (s._c["e"][0], s._c["e"][1].ravel())
        return s._c["e"]
    def read(s, what, name):
        if what == "v": return {"co": s.arr, "normal": s.vert_normals, "vector": s.vert_normals, "index": lambda: np.arange(len(s.arr()))}[name]()
        if what == "l":
            if name in ("vector", "normal"): return s.face_normals()[0][s.loop_face()]
            return {"vertex_index": lambda: s.lv, "edge_index": lambda: s.edge_array()[1], "index": lambda: np.arange(len(s.lv))}[name]()
        if what == "e": return s.edge_array()[0] if name in ("vertices", "key") else np.zeros(len(s.edge_array()[0]))
        if what == "t": T, f, L = s.triangles(); return {"vertices": lambda: T, "loops": lambda: L, "polygon_index": lambda: f, "material_index": lambda: s.mi[f], "normal": lambda: s.face_normals()[0][f]}[name]()
        if name == "center": f = s.loop_face(); P = s.arr()[s.lv]; return np.stack([np.bincount(f, P[:, i], len(s.ls)) for i in range(3)], 1) / np.maximum(s.lt, 1)[:, None]
        return {"loop_start": lambda: s.ls, "loop_total": lambda: s.lt, "material_index": lambda: s.mi, "normal": lambda: s.face_normals()[0], "vector": lambda: s.face_normals()[0], "area": lambda: s.face_normals()[1], "vertices": lambda: s.lv, "use_smooth": lambda: np.ones(len(s.ls))}[name]()
    def write(s, what, name, buf, n):
        s.arr()
        if (what, name) == ("v", "co"): s.set_co(_set(buf, n * 3, name))
        elif (what, name) == ("l", "vertex_index"): s.lv = _set(buf, n, name).astype(int); s.dirty()
        elif what == "p" and name in ("loop_start", "loop_total", "material_index"): setattr(s, {"loop_start": "ls", "loop_total": "lt", "material_index": "mi"}[name], _set(buf, n, name).astype(int)); s.dirty(); s._total()
        elif name in ("use_smooth", "use_edge_sharp", "vertices", "select", "hide", "sharp_face"): pass
        else: raise Lacks(f"stand-in: foreach_set({name!r})")
    def _total(s):
        if len(s.ls) and not s.lt.any(): s.lt = np.diff(np.append(s.ls, len(s.lv)))
    def from_pydata(s, V, E, F, shade_flat=True):
        V = [tuple(v) for v in V]; F = [tuple(int(i) for i in f) for f in F]
        for v in V:
            if len(v) != 3: raise ValueError(f"from_pydata: a vertex with {len(v)} numbers")
        for f in F:
            if len(f) < 3: raise ValueError(f"from_pydata: a face with {len(f)} corners")
            if max(f) >= len(V): raise IndexError(f"from_pydata: face {f} uses a vertex that does not exist ({len(V)} vertices)")
        s.set_co(np.array(V, float)); s.lt = np.array([len(f) for f in F], int); s.ls = np.cumsum(s.lt) - s.lt; s.lv = np.array([i for f in F for i in f], int); s.mi = np.zeros(len(F), int); s.dirty()
    def update(s, *a, **k): s.arr(); s.dirty(); s._total()
    def validate(s, *a, **k): s._total(); return False
    def calc_loop_triangles(s): pass
    def calc_normals(s, *a): pass
    def calc_tangents(s, *a, **k): pass
    def calc_normals_split(s, *a): pass
    def free_tangents(s): pass
    def shade_smooth(s): pass
    def shade_flat(s): pass
    def set_sharp_from_angle(s, angle=3.14159): float(angle)
    def normals_split_custom_set(s, a):
        if len(a) != len(s.lv): raise RuntimeError(f"normals_split_custom_set: {len(a)} normals for {len(s.lv)} corners")
    def normals_split_custom_set_from_vertices(s, a): pass
    def flip_normals(s): s.lv = np.concatenate([s.lv[a:a + n][::-1] for a, n in zip(s.ls, s.lt)]) if len(s.ls) else s.lv; s.dirty()
    def transform(s, M, shape_keys=False):
        m = np.array(M.m if isinstance(M, Matrix) else Matrix(M).m); s.set_co(s.arr() @ m[:3, :3].T + (m[:3, 3] if m.shape[1] > 3 else 0)); s.cuts = {k: [(P @ m[:3, :3].T + (m[:3, 3] if m.shape[1] > 3 else 0), T) for P, T in c] for k, c in s.cuts.items()}
    def clear_geometry(s): s.set_co(np.zeros((0, 3))); s.lv = s.ls = s.lt = s.mi = np.zeros(0, int)
    def copy(s):
        m = Mesh(s.name); m.set_co(s.arr().copy()); m.lv, m.ls, m.lt, m.mi, m.more, m.times, m.cuts, m.tag = s.lv.copy(), s.ls.copy(), s.lt.copy(), s.mi.copy(), s.more, s.times, dict(s.cuts), s.tag; m.materials[:] = s.materials; m.p = dict(s.p)
        for l in s.uv_layers: k = m.uv_layers.new(name=l.name); k.a = None if l.a is None else l.a.copy()
        return m
    def tris(s): return int((np.maximum(s.lt - 2, 0).sum() + s.more) * s.times)

_cut = [0]
def add_cut(me, co, T):
    """Remembers that a body was cut out of the whole mesh (boolean difference): the columns of the parts leave it out."""
    _cut[0] += 1; n = len(me.arr()); old = me.tag if me.tag is not None else np.zeros(n, int); tag = np.zeros(n, int); t0 = _cut[0]
    for i, k in enumerate(np.unique(old)): me.cuts[t0 + i] = list(me.cuts.get(int(k), [])) + [(co, T)]; tag[old == k] = t0 + i
    _cut[0] += len(np.unique(old)); me.tag = tag

class Curve:
    def __init__(s, name, type="FONT"): s.name, s.kind, s.users, s.materials, s.body, s.size, s.extrude, s.align_x, s.align_y, s.space_character, s.space_line, s.bevel_depth, s.offset, s.text_boxes = name, type, 0, Slots(), "", 1.0, 0.0, "LEFT", "TOP_BASELINE", 1.0, 1.0, 0.0, 0.0, []
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        if n == "splines": raise Lacks("stand-in: Curve.splines")
        return s.__dict__.setdefault(n, Bag())
    def mesh(s):
        """Every letter a small plate (Inter: about 0.58 of the size wide, capitals 0.73 high)."""
        me = Mesh(s.name); lines = str(s.body).split("\n"); V, F = [], []; h = 0.73 * s.size; e = s.extrude + s.bevel_depth or 1e-5; H = (len(lines) - 1) * s.size * float(s.space_line)
        for j, l in enumerate(lines):
            a = 0.58 * s.size * float(s.space_character); w = a * len(l); x0 = {"CENTER": -w / 2, "RIGHT": -w}.get(s.align_x, 0); y0 = -j * s.size + (H / 2 - h / 2 if s.align_y == "CENTER" else 0)
            for i, c in enumerate(l):
                if c == " ": continue
                x = x0 + i * a; n = len(V); V += [(x + p * a * 0.88, y0 + q * h, r * e) for r in (-1, 1) for p, q in ((0, 0), (1, 0), (1, 1), (0, 1))]; F += [(n + 3, n + 2, n + 1, n), (n + 4, n + 5, n + 6, n + 7)] + [(n + k, n + (k + 1) % 4, n + 4 + (k + 1) % 4, n + 4 + k) for k in range(4)]
        me.from_pydata(V, [], F); me.more = 60 * len(F) // 6; me.materials[:] = s.materials; return me

class Mods(list):
    def new(s, name, type): m = Bag(name=name, type=type, ratio=1.0, levels=1, thickness=0.01, offset=-1.0, object=None, operation="DIFFERENCE", show_viewport=True, factor=0.5, iterations=1, subdivision_type="CATMULL_CLARK", voxel_size=0.1); s.append(m); return m
    def remove(s, m): s[:] = [x for x in s if x is not m]
    def clear(s): del s[:]
    def get(s, n, d=None): return next((m for m in s if m.name == n), d)
class Groups(list):
    def new(s, name="Group"): g = Bag(name=name, index=len(s)); s.append(g); return g
    def clear(s): del s[:]
    def remove(s, g): s[:] = [x for x in s if x is not g]

class OwnMatrix(Matrix):
    """The matrix of an object: identity() on it moves the object."""
    __slots__ = ("o",)
    def identity(s): s.o.matrix_basis = Matrix.Identity(4)
class Obj:
    """An object of the scene. location, rotation and scale are the truth, matrices are calculated from them."""
    def __init__(s, name, data):
        d = s.__dict__; d.update(_name=name, _data=None, _parent=None, _kids=[], _loc=Vector((0, 0, 0)), _rot=Euler(), _q=Quaternion(), _scale=Vector((1, 1, 1)), rotation_mode="XYZ", matrix_parent_inverse=Matrix.Identity(4), modifiers=Mods(), vertex_groups=Groups(), p={}, collision=Bag(), gone=False, hide_render=False, hide_viewport=False, display_type="TEXTURED", empty_display_size=1.0, empty_display_type="PLAIN_AXES", constraints=Mods()); s.data = data
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        if n in ("cycles", "display", "active_material", "active_material_index", "visible_shadow", "visible_camera", "users_collection", "animation_data", "particle_systems", "color", "pass_index", "show_name", "lineart", "delta_location", "is_shadow_catcher"): return s.__dict__.setdefault(n, Bag())
        raise Lacks(f"stand-in: Object.{n}")
    name = property(lambda s: s._name, lambda s, v: BPY.rename(s, v))
    @property
    def data(s): return s._data
    @data.setter
    def data(s, d):
        if s._data is not None: s._data.users -= 1
        s.__dict__["_data"] = d
        if d is not None: d.users += 1
    type = property(lambda s: "EMPTY" if s._data is None else "MESH" if isinstance(s._data, Mesh) else s._data.kind)
    @staticmethod
    def _three(v, what):
        v = Vector(v)
        if len(v.d) != 3: raise ValueError(f"Object.{what}: 3 numbers wanted, got {len(v.d)}")
        return v
    location = property(lambda s: s._loc, lambda s, v: s.__dict__.__setitem__("_loc", s._three(v, "location"))); scale = property(lambda s: s._scale, lambda s, v: s.__dict__.__setitem__("_scale", s._three(v, "scale")))
    rotation_euler = property(lambda s: s._rot, lambda s, v: s.__dict__.__setitem__("_rot", v.copy() if isinstance(v, Euler) else Euler(tuple(v)))); rotation_quaternion = property(lambda s: s._q, lambda s, v: s.__dict__.__setitem__("_q", Quaternion(tuple(v))))
    @property
    def matrix_basis(s):
        M = OwnMatrix.raw(Matrix.LocRotScale(s._loc, s._q if s.rotation_mode == "QUATERNION" else s._rot, s._scale).m); M.o = s; return M
    @matrix_basis.setter
    def matrix_basis(s, M):
        k = M.to_scale(); R = M.to_3x3()
        if M.determinant() < 0: k.d[0] = -k.d[0]
        R = Matrix.raw([[R.m[i][j] / (k.d[j] or 1) for j in range(3)] for i in range(3)]); s.__dict__.update(_loc=M.translation, _scale=k)
        if s.rotation_mode == "QUATERNION": s.__dict__["_q"] = R.to_quaternion()
        else: s.__dict__["_rot"] = R.to_euler()
    @property
    def matrix_local(s): return s.matrix_parent_inverse @ s.matrix_basis if s._parent else s.matrix_basis
    @matrix_local.setter
    def matrix_local(s, M): s.matrix_basis = s.matrix_parent_inverse.inverted() @ M if s._parent else M
    @property
    def matrix_world(s): return s._parent.matrix_world @ s.matrix_local if s._parent else s.matrix_basis
    @matrix_world.setter
    def matrix_world(s, M): s.matrix_local = s._parent.matrix_world.inverted() @ M if s._parent else M
    @property
    def parent(s): return s._parent
    @parent.setter
    def parent(s, p):
        if p is not None and not isinstance(p, Obj): raise TypeError(f"Object.parent: an object wanted, got {type(p).__name__}")
        if s._parent is not None: s._parent._kids[:] = [k for k in s._parent._kids if k is not s]
        s.__dict__["_parent"] = p
        if p is not None: p._kids.append(s)
    children = property(lambda s: tuple(s._kids))
    @property
    def children_recursive(s): return [x for c in s._kids for x in (c, *c.children_recursive)]
    def __getitem__(s, k): return s.p[k]
    def __setitem__(s, k, v): s.p[k] = v
    def __delitem__(s, k): del s.p[k]
    def __contains__(s, k): return k in s.p
    def keys(s): return s.p.keys()
    def items(s): return s.p.items()
    def get(s, k, d=None): return s.p.get(k, d)
    def pop(s, k, *d): return s.p.pop(k, *d)
    def copy(s):
        o = BPY.new(s._name, s._data); o.__dict__.update(_loc=s._loc.copy(), _rot=s._rot.copy(), _q=s._q.copy(), _scale=s._scale.copy(), rotation_mode=s.rotation_mode, matrix_parent_inverse=s.matrix_parent_inverse.copy(), p=dict(s.p), hide_render=s.hide_render, display_type=s.display_type); o.modifiers += s.modifiers; o.parent = s._parent; return o
    def evaluated_get(s, dg): return s
    def to_mesh(s, *a, **k): return evaluate(s)
    def to_mesh_clear(s): pass
    def select_set(s, v): pass
    def select_get(s): return False
    def hide_set(s, v): pass
    def shape_key_add(s, *a, **k): raise Lacks("stand-in: shape keys")
    def animation_data_clear(s): pass
    @property
    def bound_box(s): a = s._data.arr(); lo, hi = a.min(0), a.max(0); return [[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i, j, k in ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), (1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0))]
    @property
    def dimensions(s): a = s._data.arr() if isinstance(s._data, Mesh) else np.zeros((1, 3)); return Vector([(a[:, i].max() - a[:, i].min()) * s._scale.d[i] for i in range(3)])
    material_slots = property(lambda s: [Bag(material=m, name=m.name if m else "") for m in s._data.materials] if s._data is not None else [])

def evaluate(o):
    """The mesh of an object with its modifiers, as far as they change size and number of triangles."""
    if isinstance(o.data, Curve): return o.data.mesh()
    if not isinstance(o.data, Mesh): raise RuntimeError("Error: Object does not have geometry data")
    me = o.data.copy()
    for m in o.modifiers:
        if m.type == "SUBSURF" or m.type == "MULTIRES": me.times *= 4 ** int(m.levels)
        elif m.type == "DECIMATE": me.times *= min(max(float(m.ratio), 0.01), 1) if not isinstance(m.ratio, Bag) else 0.5
        elif m.type == "SOLIDIFY" and len(me.ls):
            P, N, n = me.arr(), me.vert_normals(), len(me.arr()); t = float(m.thickness); k = float(m.offset); E, _ = me.edge_array(); q = np.bincount(me.edge_array()[1], minlength=len(E)); rim = set(map(tuple, E[q == 1].tolist())); F = [me.lv[a:a + c].tolist() for a, c in zip(me.ls, me.lt)]
            side = [(b, a, a + n, b + n) for f in F for a, b in zip(f, f[1:] + f[:1]) if (min(a, b), max(a, b)) in rim]; mi, mats, more, times = me.mi, me.materials[:], me.more, me.times; cuts = me.cuts; tag = me.tag
            hi, lo = P + N * t * (1 + k) / 2, P - N * t * (1 - k) / 2; me.from_pydata(np.vstack([hi, lo]).tolist(), [], F + [[i + n for i in f[::-1]] for f in F] + side); me.mi = np.concatenate([mi, mi, np.zeros(len(side), int)]); me.cuts, me.tag, me.more, me.times = cuts, None if tag is None else np.concatenate([tag, tag]), more * 2, times
        elif m.type == "BOOLEAN" and isinstance(m.object, Obj):
            c = m.object; R = np.array((o.matrix_world.inverted() @ c.matrix_world).m); P = c.data.arr() @ R[:3, :3].T + R[:3, 3]; T = c.data.triangles()[0]
            if m.operation == "DIFFERENCE": add_cut(me, P, T); me.more += len(T) + 24
            elif m.operation == "UNION": n = len(me.arr()); me.set_co(np.vstack([me.arr(), P])); me.ls = np.concatenate([me.ls, c.data.ls + len(me.lv)]); me.lv = np.concatenate([me.lv, c.data.lv + n]); me.lt = np.concatenate([me.lt, c.data.lt]); me.mi = np.concatenate([me.mi, c.data.mi]); me.dirty()
        elif m.type == "MIRROR": raise Lacks("stand-in: MIRROR modifier")
        elif m.type == "ARRAY": raise Lacks("stand-in: ARRAY modifier")
    return me

class Things:
    """bpy.data.objects, meshes, ..."""
    def __init__(s, make): s.make, s.d = make, {}
    def new(s, name, *a, **k): return s.make(str(name), *a, **k)
    def load(s, path, check_existing=False):
        if not os.path.exists(path) and not path.startswith("//fonts"): raise RuntimeError(f"Error: Cannot read '{path}': No such file or directory")
        return Bag(name=os.path.basename(path), size=(64, 64), filepath=path, pixels=[0.0] * 4)
    def remove(s, x, do_unlink=True): s.d.pop(getattr(x, "name", None), None)
    def get(s, n, d=None): return s.d.get(n, d)
    def __getitem__(s, k): return list(s.d.values())[k] if isinstance(k, (int, slice)) else s.d[k]
    def __iter__(s): return iter(list(s.d.values()))
    def __len__(s): return len(s.d)
    def __contains__(s, k): return k in s.d or any(k is x for x in s.d.values())
    def values(s): return list(s.d.values())
    def keys(s): return list(s.d)
class Objects(Things):
    def remove(s, o, do_unlink=True):
        if o.gone: raise ReferenceError("StructRNA of type Object has been removed")
        o.parent = None; o.__dict__["gone"] = True; s.d.pop(o._name, None); o.data = None
        for k in list(o._kids): k.parent = None
class Bpy:
    """import bpy"""
    def __init__(s): s.reset(); s.types = types.SimpleNamespace(Mesh=Mesh, Object=Obj, Material=Material, Curve=Curve, Context=Bag, Scene=Bag); s.app = types.SimpleNamespace(version=(5, 2, 0), background=True, version_string="5.2.0", handlers=Bag(), timers=Bag(), tempdir="", binary_path=""); s.utils = types.SimpleNamespace(system_resource=lambda *a, path="", **k: "//fonts/" + path, user_resource=lambda *a, **k: "", register_class=lambda c: None); s.path = types.SimpleNamespace(abspath=lambda p: p); s.props = Bag()
    def reset(s):
        s.data = types.SimpleNamespace(objects=Objects(s.new), meshes=Things(Mesh), materials=Things(Material), images=Things(lambda n, *a, **k: Bag(name=n)), curves=Things(Curve), fonts=Things(Bag), lights=Things(lambda n, *a, **k: Bag(name=n, users=0, kind="LIGHT", type=(a or [k.get("type", "POINT")])[0])), cameras=Things(lambda n: Bag(name=n, users=0, kind="CAMERA")), worlds=Things(Bag), collections=Things(lambda n: Bag(name=n)), node_groups=Things(Bag), textures=Things(Bag), libraries=Bag())
        scene = Bag(collection=Bag(objects=Bag(link=s.link, unlink=lambda o: None)), frame_set=lambda f, subframe=0: None, objects=s.data.objects); s.context = types.SimpleNamespace(scene=scene, view_layer=Bag(update=lambda: None, objects=Bag()), evaluated_depsgraph_get=lambda: Bag(update=lambda: None), collection=scene.collection, preferences=Bag(), temp_override=lambda **k: contextlib.nullcontext(), object=None, selected_objects=[]); s.data.meshes.new_from_object = lambda o, preserve_all_data_layers=False, depsgraph=None: evaluate(o); s.data.scenes = [scene]
        s.ops = Ops()
    def link(s, o):
        if o.gone: raise ReferenceError("StructRNA of type Object has been removed")
    def new(s, name, data=None): o = Obj("", data); s.rename(o, name); return o
    def rename(s, o, name):
        name = str(name)[:63]; d = s.data.objects.d; d.pop(o._name, None); n, i = name, 0
        while n in d: i += 1; n = f"{name[:59]}.{i:03d}"
        o.__dict__["_name"] = n; d[n] = o
class Ops:
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        if n in ("wm", "object", "mesh", "render", "import_scene", "export_scene"): return OpsOf(n)
        raise Lacks(f"stand-in: bpy.ops.{n}")
class OpsOf:
    def __init__(s, n): s.n = n
    def __getattr__(s, n):
        if s.n == "wm": return lambda *a, **k: None
        raise Lacks(f"stand-in: bpy.ops.{s.n}.{n}")
BPY = Bpy()

# =========================================================================================== bmesh
class BV:
    __slots__ = ("_c", "lf", "bm", "index", "k", "x", "select", "tag", "hide")
    def __init__(s, bm, co, k=0): s._c, s.lf, s.bm, s.index, s.k, s.x, s.select, s.tag, s.hide = co, [], bm, -1, k, None, False, False, False
    co = property(lambda s: s._c, lambda s, v: setattr(s, "_c", v if isinstance(v, Vector) and len(v.d) == 3 else Obj._three(v, "co")))
    link_faces = property(lambda s: list(s.lf)); link_edges = property(lambda s: list(s.bm._edges()[1].get(s, ()))); link_loops = property(lambda s: [l for f in s.lf for l in f.loops if l.vert is s])
    @property
    def normal(s):
        n = Vector((0, 0, 0))
        for f in s.lf: n += f.normal
        n.normalize(); return n
    is_wire = property(lambda s: not s.lf); is_boundary = property(lambda s: any(len(e.lf) == 1 for e in s.link_edges)); is_manifold = property(lambda s: all(len(e.lf) == 2 for e in s.link_edges)); is_valid = property(lambda s: s in s.bm.verts.d)
    def __getitem__(s, l): return (s.x or {}).get(l, l.zero())
    def __setitem__(s, l, v): s.x = s.x or {}; s.x[l] = v
    def copy_from(s, o): pass
    def normal_update(s): pass
    def calc_shell_factor(s): return 1.0
class BE:
    __slots__ = ("verts", "lf", "bm", "index", "x", "select", "tag", "seam", "smooth", "hide")
    def __init__(s, bm, a, b): s.verts, s.lf, s.bm, s.index, s.x, s.select, s.tag, s.seam, s.smooth, s.hide = (a, b), [], bm, -1, None, False, False, False, True, False
    link_faces = property(lambda s: list(s.lf)); link_loops = property(lambda s: [l for f in s.lf for l in f.loops if l.vert in s.verts and l.link_loop_next.vert in s.verts]); is_manifold = property(lambda s: len(s.lf) == 2); is_boundary = property(lambda s: len(s.lf) == 1); is_wire = property(lambda s: not s.lf); is_contiguous = is_manifold; is_valid = property(lambda s: s.key in s.bm._edges()[0])
    key = property(lambda s: frozenset(s.verts))
    def other_vert(s, v): return s.verts[1] if v is s.verts[0] else s.verts[0]
    def calc_length(s): return (s.verts[0].co - s.verts[1].co).length
    def _ang(s): return s.lf[0].normal.angle(s.lf[1].normal, 0.0)
    def calc_face_angle(s, d=None):
        if len(s.lf) == 2: return s._ang()
        if d is None: raise ValueError("BMEdge.calc_face_angle(): edge does not use 2 faces")
        return d
    def calc_face_angle_signed(s, d=None):
        if len(s.lf) != 2: return s.calc_face_angle(d)
        a, b = s.lf; c = b.calc_center_median() - s.verts[0].co; return -s._ang() if a.normal.dot(c) > 0 else s._ang()
    def __getitem__(s, l): return (s.x or {}).get(l, l.zero())
    def __setitem__(s, l, v): s.x = s.x or {}; s.x[l] = v
    def normal_update(s): pass
class BUV:
    __slots__ = ("uv", "select", "pin_uv", "vector")
    def __init__(s): s.uv = Vector((0, 0))
class BLoop:
    __slots__ = ("vert", "face", "x", "index", "tag")
    def __init__(s, v, f): s.vert, s.face, s.x, s.index = v, f, None, -1
    def __getitem__(s, l):
        if s.x is None: s.x = {}
        r = s.x.get(l)
        if r is None: r = s.x[l] = l.zero()
        return r
    def __setitem__(s, l, v): s.x = s.x or {}; s.x[l] = v
    def _step(s, k): L = s.face.loops; return L[(L.index(s) + k) % len(L)]
    link_loop_next = property(lambda s: s._step(1)); link_loop_prev = property(lambda s: s._step(-1)); edge = property(lambda s: s.face.bm._edges()[0][frozenset((s.vert, s._step(1).vert))])
    def calc_angle(s): a, b = s._step(-1).vert.co - s.vert.co, s._step(1).vert.co - s.vert.co; return a.angle(b, 0.0)
    def calc_normal(s): return s.face.normal
class BF:
    __slots__ = ("verts", "_l", "bm", "index", "x", "select", "tag", "smooth", "material_index", "hide")
    def __init__(s, bm, vs): s.verts, s._l, s.bm, s.index, s.x, s.select, s.tag, s.smooth, s.material_index, s.hide = vs, None, bm, -1, None, False, False, False, 0, False
    @property
    def loops(s):
        if s._l is None: s._l = [BLoop(v, s) for v in s.verts]
        return s._l
    @property
    def _n2(s):
        P = [v._c.d for v in s.verts]; x = y = z = 0.0; a = P[-1]
        for b in P: x += (a[1] - b[1]) * (a[2] + b[2]); y += (a[2] - b[2]) * (a[0] + b[0]); z += (a[0] - b[0]) * (a[1] + b[1]); a = b
        return Vector.raw([x, y, z])
    @property
    def normal(s): n = s._n2; n.normalize(); return n
    @normal.setter
    def normal(s, v): pass
    edges = property(lambda s: [s.bm._edges()[0][frozenset((a, b))] for a, b in zip(s.verts, s.verts[1:] + s.verts[:1])]); is_valid = property(lambda s: s in s.bm.faces.d)
    def calc_area(s): return s._n2.length / 2
    def calc_perimeter(s): return sum((a.co - b.co).length for a, b in zip(s.verts, s.verts[1:] + s.verts[:1]))
    def calc_center_median(s): n = len(s.verts); return Vector.raw([sum(v._c.d[i] for v in s.verts) / n for i in range(3)])
    calc_center_median_weighted = calc_center_median
    def calc_center_bounds(s): return Vector.raw([(min(v._c.d[i] for v in s.verts) + max(v._c.d[i] for v in s.verts)) / 2 for i in range(3)])
    def calc_tangent_edge(s): v = s.verts; return (v[1].co - v[0].co).normalized()
    def normal_flip(s): s.verts = s.verts[::-1]; s._l = None if s._l is None else s._l[::-1]
    def normal_update(s): pass
    def copy(s, verts=True, edges=True): return s.bm.faces.new([s.bm.verts.new(v.co) for v in s.verts])
    def copy_from(s, o): s.material_index = o.material_index
    def __getitem__(s, l): return (s.x or {}).get(l, l.zero())
    def __setitem__(s, l, v): s.x = s.x or {}; s.x[l] = v
class BLayer:
    def __init__(s, name, kind): s.name, s.kind = name, kind
    def zero(s): return BUV() if s.kind == "uv" else Vector((0, 0, 0, 1)) if "color" in s.kind else Vector((0, 0, 0)) if "vector" in s.kind else {} if s.kind == "deform" else b"" if s.kind == "string" else 0
    def copy_from(s, o): pass
class BLayers:
    def __init__(s, kind): s.kind, s.l = kind, []
    def new(s, name=""): l = BLayer(name or "Layer", s.kind); s.l.append(l); return l
    def get(s, n, d=None): return next((l for l in s.l if l.name == n), d)
    def verify(s): return s.l[0] if s.l else s.new("UVMap" if s.kind == "uv" else s.kind)
    def remove(s, l): s.l.remove(l)
    def __getitem__(s, k):
        if isinstance(k, (int, slice)): return s.l[k]
        l = s.get(k)
        if l is None: raise KeyError(f"BMLayerCollection[key]: key {k!r} not found")
        return l
    def __contains__(s, k): return s.get(k) is not None
    def __iter__(s): return iter(list(s.l))
    def __len__(s): return len(s.l)
    active = property(lambda s: s.l[0] if s.l else None); keys = lambda s: [l.name for l in s.l]; items = lambda s: [(l.name, l) for l in s.l]
class BAll:
    def __init__(s): s.d = {}
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        return s.d.setdefault(n, BLayers(n))
class BSeq:
    def __init__(s, bm, make): s.bm, s.d, s.l, s.make, s.layers = bm, {}, None, make, BAll()
    def new(s, *a, **k): return s.make(*a, **k)
    def add(s, x): s.d[x] = None; s.l = None; return x
    def _list(s):
        if s.l is None: s.l = list(s.d)
        return s.l
    def __iter__(s): return iter(s._list())
    def __len__(s): return len(s.d)
    def __bool__(s): return bool(s.d)
    def __getitem__(s, i): return s._list()[i]
    def __contains__(s, x): return x in s.d
    def ensure_lookup_table(s): s.index_update()
    def index_update(s):
        for i, x in enumerate(s._list()): x.index = i
    def sort(s, key=None, reverse=False): s.d = dict.fromkeys(sorted(s.d, key=key or (lambda x: x.index), reverse=reverse)); s.l = None
class BVerts(BSeq):
    def remove(s, v):
        for f in list(v.lf): s.bm.faces.remove(f)
        s.bm.wire = {k: e for k, e in s.bm.wire.items() if v not in k}; s.d.pop(v, None); s.l = None; s.bm.em = None
class BFaces(BSeq):
    def remove(s, f):
        for v in f.verts:
            if f in v.lf: v.lf.remove(f)
        s.d.pop(f, None); s.l = None; s.bm.em = None
    def get(s, vs, d=None): vs = list(vs); k = set(vs); return next((f for f in vs[0].lf if len(f.verts) == len(k) and set(f.verts) == k), d)
class BEdges:
    def __init__(s, bm): s.bm, s.layers = bm, BAll()
    def _l(s): return list(s.bm._edges()[0].values())
    def __iter__(s): return iter(s._l())
    def __len__(s): return len(s.bm._edges()[0])
    def __bool__(s): return len(s) > 0
    def __getitem__(s, i): return s._l()[i]
    def __contains__(s, e): return e.key in s.bm._edges()[0]
    def new(s, vs, example=None):
        a, b = vs
        if a is b: raise ValueError("edges.new(): BMesh.edges.new(verts): the same vertex twice")
        k = frozenset((a, b)); old = s.bm._edges()[0].get(k)
        if old is not None: raise ValueError("edges.new(): this edge exists")
        e = BE(s.bm, a, b); s.bm.wire[k] = e; s.bm.em = None; return e
    def get(s, vs, d=None): return s.bm._edges()[0].get(frozenset(vs), d)
    def remove(s, e):
        for f in list(e.lf): s.bm.faces.remove(f)
        s.bm.wire.pop(e.key, None); s.bm.em = None
    def ensure_lookup_table(s): s.index_update()
    def index_update(s):
        for i, e in enumerate(s._l()): e.index = i
class BMesh:
    def __init__(s): s.verts, s.faces, s.edges, s.wire, s.em, s.keep, s.more, s.cuts, s.select_mode = BVerts(s, s._vert), BFaces(s, s._face), BEdges(s), {}, None, {}, 0, {}, {"VERT"}; s.loops = types.SimpleNamespace(layers=BAll())
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        raise Lacks(f"stand-in: BMesh.{n}")
    def _vert(s, co=(0, 0, 0), example=None): v = BV(s, Vector.raw(co.d[:]) if isinstance(co, Vector) and len(co.d) == 3 else Obj._three(co, "vertex")); s.verts.d[v] = None; s.verts.l = None; return v
    def _face(s, vs, example=None):
        vs = list(vs); n = len(set(vs))
        if len(vs) < 3: raise ValueError(f"faces.new(verts): a face with {len(vs)} corners")
        if n != len(vs): raise ValueError("faces.new(verts): found the same (BMVert) used multiple times")
        if len(vs[0].lf) and s.faces.get(vs) is not None: raise ValueError("faces.new(verts): face already exists")
        return s._put(vs)
    def _put(s, vs, mi=0):
        f = BF(s, vs); f.material_index = mi; s.faces.d[f] = None; s.faces.l = None; s.em = None
        for v in vs: v.lf.append(f)
        return f
    def _edges(s):
        if s.em is None:
            D, V = dict(s.wire), {}
            for e in D.values(): e.lf = []
            for f in s.faces.d:
                a = f.verts[-1]
                for b in f.verts:
                    k = frozenset((a, b)); e = D.get(k)
                    if e is None: e = s.keep.get(k); e = D[k] = e if e is not None else BE(s, a, b); e.lf = []
                    e.lf.append(f); a = b
            for e in D.values():
                for v in e.verts: V.setdefault(v, []).append(e)
            s.keep = D; s.em = (D, V)
        return s.em
    def from_mesh(s, me, face_normals=True, use_shape_key=False, **k):
        co, tag = me.arr(), me.tag; V = [BV(s, Vector.raw(c)) for c in co.tolist()]; s.verts.d.update(dict.fromkeys(V)); s.verts.l = None
        if tag is not None:
            for v, t in zip(V, tag.tolist()): v.k = t
            s.cuts.update(me.cuts)
        lv = me.lv.tolist(); up = [(s.loops.layers.uv.get(l.name) or s.loops.layers.uv.new(l.name), l.a.reshape(-1, 2).tolist()) for l in me.uv_layers if l.a is not None and len(l.a) == 2 * len(lv)]
        for l in me.uv_layers:
            if s.loops.layers.uv.get(l.name) is None: s.loops.layers.uv.new(l.name)
        for a, n, m in zip(me.ls.tolist(), me.lt.tolist(), me.mi.tolist()):
            f = s._put([V[i] for i in lv[a:a + n]], m)
            for l, U in up:
                for i, lo in enumerate(f.loops): lo[l].uv = Vector.raw(U[a + i])
        s.verts.index_update(); s.faces.index_update()
        s.more += me.more + (int(np.maximum(me.lt - 2, 0).sum() * (me.times - 1)) if me.times != 1 else 0)
    def from_object(s, o, dg=None, **k): s.from_mesh(evaluate(o))
    def to_mesh(s, me):
        V = {v: i for i, v in enumerate(s.verts.d)}; me.set_co(np.array([v._c.d for v in V], float)); me.lt = np.array([len(f.verts) for f in s.faces.d], int); me.ls = np.cumsum(me.lt) - me.lt; me.lv = np.array([V[v] for f in s.faces.d for v in f.verts], int); me.mi = np.array([f.material_index for f in s.faces.d], int); me.more, me.times = s.more, 1.0; me.cuts = dict(s.cuts); me.tag = np.array([v.k for v in V], int) if s.cuts else None; me.dirty()
        for l in s.loops.layers.uv:
            k = me.uv_layers.get(l.name) or me.uv_layers.new(name=l.name)
            if any(f._l for f in s.faces.d): k.a = np.array([x for f in s.faces.d for lo in f.loops for x in (tuple(lo.x[l].uv) if lo.x and l in lo.x else (0.0, 0.0))], float)
    def free(s): pass
    def clear(s): s.__init__()
    def copy(s):
        b = BMesh(); M = {v: b.verts.new(v.co) for v in s.verts}
        for f in s.faces: b._put([M[v] for v in f.verts], f.material_index)
        b.more, b.cuts = s.more, dict(s.cuts); return b
    def normal_update(s): pass
    def transform(s, M, filter=None): OPS.transform(s, matrix=M, verts=s.verts)
    def calc_volume(s, signed=False): v = sum(_vol(f) for f in s.faces.d); return v if signed else abs(v)
    def calc_loop_triangles(s): return [tuple(f.loops[i] for i in (0, k, k + 1)) for f in s.faces for k in range(1, len(f.verts) - 1)]
    def select_flush(s, v): pass
    def select_flush_mode(s): pass
def _vol(f):
    P = [v._c.d for v in f.verts]; a = P[0]; r = 0.0
    for b, c in zip(P[1:], P[2:]): r += a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])
    return r / 6

class Ops_bm:
    """bmesh.ops: what the project uses. A bevel changes nothing but the number of triangles."""
    def __getattr__(s, n):
        if n.startswith("__"): raise AttributeError(n)
        raise Lacks(f"stand-in: bmesh.ops.{n}")
    @staticmethod
    def _m(verts, M, bm=None):
        verts = list(verts); m = [r[:] for r in (M.to_4x4() if isinstance(M, Matrix) else Matrix(M)).m]
        for v in verts:
            if not isinstance(v, BV): raise TypeError(f"verts: vertices wanted, got {type(v).__name__}")
            x, y, z = v._c.d; v._c = Vector.raw([r[0] * x + r[1] * y + r[2] * z + r[3] for r in m[:3]])
        if bm is not None and bm.cuts and len(verts) == len(bm.verts): a = np.array(m); bm.cuts = {k: [(P @ a[:3, :3].T + a[:3, 3], T) for P, T in c] for k, c in bm.cuts.items()}
    def transform(s, bm, matrix, space=None, verts=(), use_shapekey=False): s._m(verts, matrix, bm); return {}
    def translate(s, bm, vec, space=None, verts=(), use_shapekey=False): s._m(verts, Matrix.Translation(vec), bm); return {}
    def scale(s, bm, vec, space=None, verts=(), use_shapekey=False): v = Obj._three(vec, "scale"); s._m(verts, Matrix.Diagonal((*v.d, 1)), bm); return {}
    def rotate(s, bm, cent=(0, 0, 0), matrix=None, verts=(), space=None, use_shapekey=False): s._m(verts, Matrix.Translation(cent) @ _rot3(matrix).to_4x4() @ Matrix.Translation(-Vector(cent)), bm); return {}
    def _solid(s, bm, V, F): v = [bm.verts.new(p) for p in V]; f = [bm._put([v[i] for i in q]) for q in F]; bm.verts.index_update(); bm.faces.index_update(); return {"verts": v, "faces": f, "geom": v + f}
    def create_cube(s, bm, size=1.0, matrix=None, calc_uvs=False): h = size / 2; r = s._solid(bm, [(x * h, y * h, z * h) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); return s._placed(r, matrix)
    def _placed(s, r, M):
        if M is not None: s._m(r["verts"], M)
        return r
    def create_grid(s, bm, x_segments=1, y_segments=1, size=1.0, matrix=None, calc_uvs=False): n, m = x_segments, y_segments; return s._placed(s._solid(bm, [((i / n * 2 - 1) * size, (j / m * 2 - 1) * size, 0) for j in range(m + 1) for i in range(n + 1)], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]), matrix)
    def create_uvsphere(s, bm, u_segments=16, v_segments=8, radius=1.0, matrix=None, calc_uvs=False): return s._ball(bm, u_segments, v_segments, radius, matrix)
    def create_icosphere(s, bm, subdivisions=1, radius=1.0, matrix=None, calc_uvs=False): n = 5 * 2 ** (subdivisions - 1); r = s._ball(bm, n, max(n // 2 + 1, 3), radius, matrix); return r
    def _ball(s, bm, n, m, r, M):
        V = [(0, 0, -r)] + [(r * math.sin(math.pi * j / m) * math.cos(2 * math.pi * i / n), r * math.sin(math.pi * j / m) * math.sin(2 * math.pi * i / n), -r * math.cos(math.pi * j / m)) for j in range(1, m) for i in range(n)] + [(0, 0, r)]; k = lambda j, i: 1 + (j - 1) * n + i % n; t = len(V) - 1
        return s._placed(s._solid(bm, V, [(0, k(1, i + 1), k(1, i)) for i in range(n)] + [(k(j, i), k(j, i + 1), k(j + 1, i + 1), k(j + 1, i)) for j in range(1, m - 1) for i in range(n)] + [(k(m - 1, i), k(m - 1, i + 1), t) for i in range(n)]), M)
    def create_circle(s, bm, cap_ends=False, cap_tris=False, segments=8, radius=1.0, matrix=None, calc_uvs=False): V = [(radius * math.cos(2 * math.pi * i / segments), radius * math.sin(2 * math.pi * i / segments), 0) for i in range(segments)]; return s._placed(s._solid(bm, V, [tuple(range(segments))] if cap_ends else []), matrix)
    def create_cone(s, bm, cap_ends=True, cap_tris=False, segments=16, radius1=1.0, radius2=0.0, depth=1.0, matrix=None, calc_uvs=False): n = segments; r2 = max(radius2, 1e-9); V = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for r, z in ((radius1, -depth / 2), (r2, depth / 2)) for i in range(n)]; return s._placed(s._solid(bm, V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + ([tuple(range(n))[::-1], tuple(range(n, 2 * n))] if cap_ends else [])), matrix)
    def bevel(s, bm, geom=(), offset=0.0, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=False, **k): geom = list(geom); n = sum(1 for e in geom if isinstance(e, BE) and len(e.lf) == 2); bm.more += int(n * segments * 2 + len({v for e in geom if isinstance(e, BE) for v in e.verts}) * segments * segments * 0.8) if affect == "EDGES" and float(offset) > 0 else 0; return {"faces": [], "edges": [], "verts": []}
    def recalc_face_normals(s, bm, faces=()):
        faces = list(faces); seen = set(); bad = False
        for f in faces:
            a = f.verts[-1]
            for b in f.verts:
                if (a, b) in seen: bad = True; break
                seen.add((a, b)); a = b
            if bad: break
        if not bad:
            if sum(_vol(f) for f in faces) < 0: [f.normal_flip() for f in faces]
            return {}
        E = bm._edges()[0]; todo = dict.fromkeys(faces); 
        while todo:                                    # every connected piece: the same turning sense, then outwards
            f0 = next(iter(todo)); del todo[f0]; part, q = [f0], [f0]
            while q:
                f = q.pop(); a = f.verts[-1]
                for b in f.verts:
                    L = E[frozenset((a, b))].lf if len(E) else ()
                    if len(L) == 2:
                        g = L[0] if L[1] is f else L[1]
                        if g in todo:
                            del todo[g]; gv = g.verts; i = gv.index(a)
                            if gv[(i + 1) % len(gv)] is b: g.normal_flip()
                            part.append(g); q.append(g)
                    a = b
            c = part[0].verts[0]._c.d; v = 0.0
            for f in part:
                P = f.verts; p = P[0]._c.d; p = (p[0] - c[0], p[1] - c[1], p[2] - c[2])
                for i in range(1, len(P) - 1): u, w = P[i]._c.d, P[i + 1]._c.d; u = (u[0] - c[0], u[1] - c[1], u[2] - c[2]); w = (w[0] - c[0], w[1] - c[1], w[2] - c[2]); v += p[0] * (u[1] * w[2] - u[2] * w[1]) - p[1] * (u[0] * w[2] - u[2] * w[0]) + p[2] * (u[0] * w[1] - u[1] * w[0])
            if v < 0: [f.normal_flip() for f in part]
        return {}
    def reverse_faces(s, bm, faces=(), flip_multires=False): [f.normal_flip() for f in faces]; return {}
    def remove_doubles(s, bm, verts=(), dist=0.0, **k):
        verts = list(verts); g = max(dist, 1e-9); cell, to = {}, {}
        for v in verts:
            c = [math.floor(x / g) for x in v._c.d]; hit = None
            for i in (0, -1, 1):
                for j in (0, -1, 1):
                    for l in (0, -1, 1):
                        for w in cell.get((c[0] + i, c[1] + j, c[2] + l), ()):
                            if math.dist(w._c.d, v._c.d) <= dist: hit = w; break
                        if hit: break
                    if hit: break
                if hit: break
            if hit: to[v] = hit
            else: cell.setdefault(tuple(c), []).append(v)
        for f in {f for v in to for f in v.lf}:
            vs = [to.get(v, v) for v in f.verts]; vs = [v for i, v in enumerate(vs) if v is not vs[i - 1]]; bm.faces.remove(f)
            if len(set(vs)) > 2 and bm.faces.get(vs) is None: bm._put(list(dict.fromkeys(vs)), f.material_index)
        for v in to: bm.verts.d.pop(v, None)
        bm.verts.l = None; bm.em = None; return {}
    def weld_verts(s, bm, targetmap): raise Lacks("stand-in: bmesh.ops.weld_verts")
    def delete(s, bm, geom=(), context="VERTS"):
        if context not in ("VERTS", "EDGES", "FACES_ONLY", "EDGES_FACES", "FACES", "FACES_KEEP_BOUNDARY", "TAGGED_ONLY"): raise TypeError(f"bmesh.ops.delete: context {context!r} is not one of VERTS, EDGES, FACES_ONLY, EDGES_FACES, FACES")
        geom = list(geom)
        if context == "VERTS": [bm.verts.remove(v) for v in geom if isinstance(v, BV)]; return {}
        F = {f for f in geom if isinstance(f, BF)} | ({f for e in geom if isinstance(e, BE) for f in e.lf} if context in ("EDGES", "EDGES_FACES") else set()); V = {v for f in F for v in f.verts}; [bm.faces.remove(f) for f in F]
        if context in ("FACES", "EDGES"): [bm.verts.remove(v) for v in V if not v.lf]
        return {}
    def triangulate(s, bm, faces=(), quad_method="BEAUTY", ngon_method="BEAUTY"):
        out = []
        for f in list(faces):
            v = f.verts
            if len(v) == 3: out.append(f); continue
            T = [(0, i, i + 1) for i in range(1, len(v) - 1)] if len(v) == 4 else [t for t in tessellate_polygon([[x.co for x in v]])]; bm.faces.remove(f); out += [bm._put([v[i] for i in t], f.material_index) for t in T]
        return {"faces": out, "edges": [], "face_map": {}}
    def triangle_fill(s, bm, use_beauty=False, use_dissolve=False, edges=(), normal=(0, 0, 0)):
        near = {}
        for e in edges: a, b = e.verts; near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
        loops, left = [], dict.fromkeys(near)
        while left:
            v = next(iter(left)); p = [v]; del left[v]
            while True:
                w = next((x for x in near[p[-1]] if x in left), None)
                if w is None: break
                del left[w]; p.append(w)
            loops.append(p)
        V = [v for p in loops for v in p]; T = tessellate_polygon([[v.co for v in p] for p in loops]); f = [bm._put([V[i] for i in t]) for t in T if len(set(t)) == 3]; return {"geom": f}
    def contextual_create(s, bm, geom=(), mat_nr=0, use_smooth=False): v = [x for x in geom if isinstance(x, BV)]; f = [bm.faces.new(v)] if len(v) > 2 else []; return {"faces": f, "edges": []}
    def extrude_face_region(s, bm, geom=(), **k):
        F = [f for f in geom if isinstance(f, BF)]; IN = set(F); M = {}; n = {}
        for f in F:
            a = f.verts[-1]
            for b in f.verts: n.setdefault(frozenset((a, b)), []).append((a, b)); a = b
        E = bm._edges()[0]; outer = any(any(g not in IN for g in E[k].lf) for k in n if k in E)
        for f in F:
            for v in f.verts:
                if v not in M: M[v] = bm.verts.new(v.co); M[v].k = v.k
        top = [bm._put([M[v] for v in f.verts], f.material_index) for f in F]
        side = [bm._put([a, b, M[b], M[a]], F[0].material_index) for q in n.values() if len(q) == 1 for a, b in q]
        if outer: [bm.faces.remove(f) for f in F]
        else: [f.normal_flip() for f in F]
        new = list(M.values()); D = bm._edges()[0]; s_ = set(new); return {"geom": new + [e for e in D.values() if e.verts[0] in s_ and e.verts[1] in s_] + top}
    def extrude_discrete_faces(s, bm, faces=(), **k):
        out = []
        for f in list(faces): m = {v: bm.verts.new(v.co) for v in f.verts}; out.append(bm._put([m[v] for v in f.verts], f.material_index)); a = f.verts[-1]; [bm._put([a, b, m[b], m[a]], f.material_index) for a, b in zip(f.verts, f.verts[1:] + f.verts[:1])]; bm.faces.remove(f)
        return {"faces": out}
    def extrude_edge_only(s, bm, edges=(), **k):
        M = {}
        for e in edges:
            for v in e.verts: M.setdefault(v, None)
        for v in M: M[v] = bm.verts.new(v.co)
        f = [bm._put([e.verts[0], e.verts[1], M[e.verts[1]], M[e.verts[0]]]) for e in edges]; return {"geom": list(M.values()) + f}
    def inset_region(s, bm, faces=(), **k): bm.more += 2 * sum(len(f.verts) for f in faces); return {"faces": []}
    inset_individual = inset_region
    def subdivide_edges(s, bm, edges=(), cuts=1, **k): bm.more += int(2 * len(list(edges)) * cuts); return {"geom_inner": [], "geom_split": [], "geom": []}
    def dissolve_limit(s, bm, **k): return {"region": []}
    def smooth_vert(s, bm, **k): return {}
    def duplicate(s, bm, geom=(), dest=None, **k):
        F = [f for f in geom if isinstance(f, BF)]; M = {v: bm.verts.new(v.co) for v in dict.fromkeys([v for v in geom if isinstance(v, BV)] + [v for f in F for v in f.verts])}; f = [bm._put([M[v] for v in x.verts], x.material_index) for x in F]; return {"geom": list(M.values()) + f, "vert_map": M}
    def bisect_plane(s, bm, geom=(), dist=0.0, plane_co=(0, 0, 0), plane_no=(0, 0, 1), use_snap_center=False, clear_outer=False, clear_inner=False):
        c, n = Vector(plane_co), Vector(plane_no).normalized(); eps = max(dist, 1e-9); D = {v: (v.co - c).dot(n) for v in bm.verts}; new = {}; cut = [v for v, d in D.items() if abs(d) <= eps]
        for f in [f for f in geom if isinstance(f, BF)]:
            d = [D[v] for v in f.verts]
            if min(d) >= -eps or max(d) <= eps: continue
            A, B = [], []
            for i, v in enumerate(f.verts):
                w = f.verts[(i + 1) % len(f.verts)]; a, b = D[v], D[w]
                if a >= -eps: A.append(v)
                if a <= eps: B.append(v)
                if (a > eps and b < -eps) or (a < -eps and b > eps):
                    k = frozenset((v, w)); m = new.get(k)
                    if m is None: m = new[k] = bm.verts.new(v.co.lerp(w.co, a / (a - b))); m.k = v.k; D[m] = 0.0; cut.append(m)
                    A.append(m); B.append(m)
            bm.faces.remove(f)
            for P in (A, B):
                if len(P) > 2: bm._put(P, f.material_index)
        if clear_outer: [bm.verts.remove(v) for v, d in D.items() if d > eps]
        if clear_inner: [bm.verts.remove(v) for v, d in D.items() if d < -eps]
        on = set(cut); return {"geom_cut": [v for v in cut if v in bm.verts.d] + [e for e in bm.edges if e.verts[0] in on and e.verts[1] in on], "geom": list(bm.verts) + list(bm.faces)}
    def holes_fill(s, bm, edges=(), sides=0):
        r = s.triangle_fill(bm, edges=[e for e in edges if len(e.lf) == 1]); return {"faces": r["geom"]}
    edgeloop_fill = holes_fill
    def convex_hull(s, bm, input=(), use_existing_faces=False):
        V = [v for v in input if isinstance(v, BV)]; T = hull(np.array([v._c.d for v in V], float)); f = [bm._put([V[i] for i in t]) for t in T]; on = {i for t in T for i in t}; inner = [v for i, v in enumerate(V) if i not in on]; return {"geom": [V[i] for i in on] + f, "geom_interior": inner, "geom_unused": inner, "geom_holes": []}
def hull(P):
    """Triangles of the convex hull, point by point."""
    n = len(P)
    if n < 4: return [(0, 1, 2)] if n == 3 else []
    k = float(np.ptp(P, axis=0).max()) or 1.0; rnd = np.random.RandomState(1); Q = P + rnd.uniform(-1, 1, P.shape) * k * 1e-7; a = int(np.argmin(Q[:, 0])); b = int(np.argmax(np.linalg.norm(Q - Q[a], axis=1))); u = Q[b] - Q[a]; c = int(np.argmax(np.linalg.norm(np.cross(Q - Q[a], u), axis=1))); N = np.cross(u, Q[c] - Q[a]); h = (Q - Q[a]) @ N; d = int(np.argmax(np.abs(h)))
    if len({a, b, c, d}) < 4: return []
    m = (Q[a] + Q[b] + Q[c] + Q[d]) / 4; F = []
    def tri(i, j, l):
        x = np.cross(Q[j] - Q[i], Q[l] - Q[i])
        if x @ (Q[i] - m) < 0: j, l, x = l, j, -x
        return (i, j, l), x, x @ Q[i]
    F = [tri(a, b, c), tri(a, b, d), tri(a, c, d), tri(b, c, d)]; done = {a, b, c, d}
    while True:                                        # always the point that sticks out most of a face
        best = None
        for t, x, o in F:
            g = Q @ x - o; i = int(np.argmax(g))
            if g[i] > 1e-12 * k * k * k and i not in done and (best is None): best = i; break
        if best is None: break
        i = best; done.add(i); see = [f for f in F if Q[i] @ f[1] - f[2] > 0]
        if not see: continue
        E = {}
        for t, *_ in see:
            for p, q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])): E[(p, q)] = 1
        gone = {id(f) for f in see}; F = [f for f in F if id(f) not in gone] + [tri(p, q, i) for p, q in E if (q, p) not in E]
    return [t for t, *_ in F]
OPS = Ops_bm()
def _update_edit(*a, **k): raise Lacks("stand-in: edit mode")

# =========================================================================================== running project code
class Npz(dict):
    """An opened .npz with all its arrays read once."""
    @staticmethod
    def of(z): d = Npz({n: z[n] for n in z.files}) if hasattr(z, "files") else z; return d
    files = property(lambda s: list(s)); close = lambda s: None; __enter__ = lambda s: s; __exit__ = lambda s, *a: None
@contextlib.contextmanager
def locked():
    """While project code runs nothing can be written, started or deleted, print is silent, and the search path stays as it was."""
    real_open, saved = builtins.open, []
    def look(f, mode="r", *a, **k):
        if any(c in mode for c in "wax+"): return io.BytesIO() if "b" in mode else io.StringIO()
        return real_open(f, mode, *a, **k)
    def swap(o, n, f):
        if hasattr(o, n): saved.append((o, n, getattr(o, n))); setattr(o, n, f)
    no = lambda *a, **k: None
    for o, names in ((os, "makedirs mkdir remove unlink rename replace rmdir removedirs system utime startfile chmod truncate"), (shutil, "rmtree copy copy2 copyfile copytree move"), (subprocess, "run call check_call check_output Popen"), (np, "save savez savez_compressed savetxt")):
        for n in names.split() if o is not None else (): swap(o, n, no)
    if np is not None: load = np.load; swap(np, "load", lambda f, *a, **k: Npz.of(load(f, *a, **k)))
    swap(builtins, "open", look); swap(io, "open", look); path, out = sys.path[:], sys.stdout; sys.stdout = io.StringIO()
    try: yield
    finally:
        sys.stdout = out; sys.path[:] = path
        for o, n, f in reversed(saved): setattr(o, n, f)

@contextlib.contextmanager
def at_most(seconds):
    """Stops project code that runs away: raises TooLong in it after so many seconds of its own computing time."""
    import ctypes
    me, done, end = threading.get_ident(), threading.Event(), time.process_time() + seconds
    def watch():
        while not done.wait(1.0):
            if time.process_time() > end: ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(me), ctypes.py_object(TooLong)); return
    t = threading.Thread(target=watch, daemon=True); t.start()
    try: yield
    finally: done.set()

def norm(p): return os.path.abspath(p).replace("\\", "/")
BL = ROOT + "/blender"
def frames(e):
    tb, out = e.__traceback__, []
    while tb: out.append((norm(tb.tb_frame.f_code.co_filename), tb.tb_lineno, tb.tb_frame.f_code.co_name)); tb = tb.tb_next
    return [f for f in out if f[0].startswith(BL + "/")]
def spot(e, *folders):
    """file, line and a short chain of calls of an error: the innermost place in one of the folders."""
    F = frames(e); a = [f for f in F if any(x in f[0] for x in folders)] or F
    if isinstance(e, SyntaxError) and e.filename: return norm(e.filename), e.lineno or 1, ""
    if not a: return None, 1, ""
    i = F.index(a[-1]); return a[-1][0], a[-1][1], " > ".join(f"{os.path.basename(f)}:{l}" for f, l, _ in F[i + 1:][-3:])
def tell(e): return f"{type(e).__name__}: {str(e)[:220]}".strip()

class Lab:
    """Loads modules of blender/ without Blender. Every module once, under its path; sys.modules stays clean."""
    def __init__(s):
        s.mods, s.swallowed, s.unknown = {}, [], {}
        s.b = types.ModuleType("builtins"); s.b.__dict__.update(builtins.__dict__); s.b.__import__ = s._import; s.b.open = lambda *a, **k: builtins.open(*a, **k); s.b.print = lambda *a, **k: None
        m = types.ModuleType("mathutils"); m.Vector, m.Matrix, m.Euler, m.Quaternion, m.noise = Vector, Matrix, Euler, Quaternion, noise; m.Color = Vector; m.bvhtree = types.SimpleNamespace(BVHTree=BVHTree); m.geometry = types.SimpleNamespace(tessellate_polygon=tessellate_polygon, delaunay_2d_cdt=delaunay, intersect_line_plane=_line_plane, intersect_point_line=_point_line, normal=lambda *p: (Vector(p[1]) - Vector(p[0])).cross(Vector(p[2]) - Vector(p[0])).normalized(), area_tri=lambda a, b, c: (Vector(b) - Vector(a)).cross(Vector(c) - Vector(a)).length / 2); m.kdtree = types.SimpleNamespace(KDTree=KDTree)
        b = types.ModuleType("bmesh"); b.new = lambda **k: BMesh(); b.ops = OPS; b.types = types.SimpleNamespace(BMVert=BV, BMEdge=BE, BMFace=BF, BMLoop=BLoop, BMesh=BMesh); b.from_edit_mesh = b.update_edit_mesh = _update_edit
        u = types.ModuleType("importlib.util"); u.spec_from_file_location = s._spec; u.module_from_spec = lambda sp: sp.module(); u.find_spec = lambda n: None
        i = types.ModuleType("importlib"); i.util, i.import_module, i.reload = u, lambda n, package=None: s._import(n, {}, {}, ("x",)), lambda m: m
        t = types.ModuleType("traceback"); t.__dict__.update(traceback.__dict__); t.print_exc = lambda *a, **k: s.swallowed.append(sys.exc_info()[1])
        s.fake = {"bpy": BPY, "bmesh": b, "bmesh.ops": OPS, "bmesh.types": b.types, "mathutils": m, "mathutils.noise": noise, "mathutils.bvhtree": m.bvhtree, "mathutils.geometry": m.geometry, "mathutils.kdtree": m.kdtree, "importlib": i, "importlib.util": u, "traceback": t}
        if np is None: s.fake["numpy"] = Bag()
    def _spec(s, name, path, **k):
        path = norm(path); r = types.SimpleNamespace(name=name, origin=path); box = {}; base = os.path.basename(path)[:-3]
        key = path.lower() + ("" if name == base or str(name).startswith("asset_") else "|" + str(name))              # loaded under another name on purpose: a copy of its own
        def module():
            m = s.mods.get(key)
            if m is None and not os.path.exists(path): m = types.ModuleType(name)
            elif m is None: m = s.shell_of(path, key)
            box["m"] = m; return m
        def run(m):
            if not os.path.exists(path): raise FileNotFoundError(2, "No such file or directory", path)
            s.run(path, key)
        r.module = module; r.loader = types.SimpleNamespace(exec_module=run, load_module=lambda n=None: (module(), run(None), box["m"])[2]); return r
    def _import(s, name, g=None, l=None, fromlist=(), level=0):
        g = g or {}; top = name.split(".")[0]
        if name in s.fake or top in ("bpy", "bmesh", "mathutils", "bpy_extras", "gpu", "gpu_extras", "bgl", "blf"):
            if name not in s.fake: raise Lacks(f"stand-in: import {name}")
            return s.fake[name] if fromlist or "." not in name else s.fake[top]
        f = g.get("__file__"); q = None
        if f: 
            if name in ("shell", "lib", "scene") and os.path.isdir(f"{BL}/{name}"):
                pack = types.SimpleNamespace(__name__=name)
                for x in fromlist or (): setattr(pack, x, s.module(f"{BL}/{name}/{x}.py"))
                return pack
            near = os.path.join(os.path.dirname(f), name.split(".")[-1] + ".py")
            if "." not in name and os.path.exists(near): q = types.SimpleNamespace(path=norm(near))
            else: q = pycheck.find(name, types.SimpleNamespace(dir=norm(os.path.dirname(f))))
        elif top not in sys.stdlib_module_names: q = pycheck.find(name, types.SimpleNamespace(dir=""))
        if hasattr(q, "path") and isinstance(getattr(q, "path"), str) and q.path.endswith(".py") and (isinstance(q, pycheck.Mod) or isinstance(q, types.SimpleNamespace)): return s.module(q.path)
        return builtins.__import__(name, g, l, fromlist, level)
    def shell_of(s, path, key=None):
        m = types.ModuleType(os.path.basename(path)[:-3]); m.__file__ = path; m.__dict__["__builtins__"] = s.b.__dict__; s.mods[key or path.lower()] = m; m.__dict__["_lab"] = 0; return m
    def module(s, path): path = norm(path); s.mods.get(path.lower()) or s.shell_of(path); return s.run(path)
    def run(s, path, key=None):
        key = key or path.lower(); m = s.mods[key]
        if m._lab: return m
        m._lab = 1
        try:
            with builtins.open(path, encoding="utf-8-sig") as h: src = h.read()
            exec(compile(src, path, "exec"), m.__dict__)
            if path == BL + "/lib/hl.py": quick(m)
            if path == BL + "/lib/mats.py": m.get, m.defs = s.material, (lambda: {k: v[1] for k, v in pycheck.materials().items()})
        except BaseException: s.mods.pop(key, None); raise
        return m
    def load(s, path):
        with locked(): return s.module(path)
    def material(s, name):
        if not isinstance(name, str): raise TypeError(f"ctx.mat() wants a name, got {name!r}"[:120])
        if name not in pycheck.materials(): s.unknown.setdefault(name, here("/assets/", "/shell/", "/layout/"))
        m = s.mat.get(name)
        if m is None: m = s.mat[name] = Material(name)
        return m
    mat = {}
def here(*folders):
    f = sys._getframe(2)
    while f:
        p = f.f_code.co_filename.replace("\\", "/")
        if any(BL + x in p for x in folders) and "/lib/" not in p: return norm(p), f.f_lineno
        f = f.f_back
    return None, 1


def delaunay(P, E, F, kind, eps, need_ids=True):
    """Delaunay triangles of flat points, kept where they lie inside the outline made of the given edges (only the kinds the project uses)."""
    V = np.array([tuple(p) for p in P], float); n = len(V); c = V.mean(0); k = np.ptp(V, axis=0).max() * 20; S = np.vstack([V + np.random.RandomState(0).uniform(-1, 1, V.shape) * k * 1e-10, c + [-k, -k], c + [k, -k], c + [0, k]]); T = [(n, n + 1, n + 2)]; C = {}
    def circle(t):
        if t not in C: a, b, d = S[t[0]], S[t[1]], S[t[2]]; q = 2 * ((b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])) or 1e-30; u, w = (b - a) @ (b - a), (d - a) @ (d - a); x, y = ((d[1] - a[1]) * u - (b[1] - a[1]) * w) / q, ((b[0] - a[0]) * w - (d[0] - a[0]) * u) / q; C[t] = (a[0] + x, a[1] + y, x * x + y * y)
        return C[t]
    for i in range(n):
        x, y = S[i]; bad = [t for t in T if (circle(t)[0] - x) ** 2 + (circle(t)[1] - y) ** 2 < circle(t)[2]]; D = {(a, b) for t in bad for a, b in zip(t, t[1:] + t[:1])}; B = set(bad); T = [t for t in T if t not in B] + [(a, b, i) for a, b in D if (b, a) not in D]
    T = [t for t in T if max(t) < n]
    if kind and E:
        near = {}
        for a, b in E: near.setdefault(a, []).append(b)
        left, loops = set(near), []
        while left:
            a = left.pop(); p = [a]
            while near.get(p[-1]) and near[p[-1]][0] in left: p.append(near[p[-1]][0]); left.discard(p[-1])
            loops.append([tuple(V[i]) for i in p])
        T = [t for t in T if sum(_in_poly(V[list(t)].mean(0), l) for l in loops) % 2]
    return [Vector(v) for v in V], [], [list(t) for t in T], [[i] for i in range(n)], [], []
def _line_plane(a, b, c, n, no_flip=False): a, b, c, n = map(Vector, (a, b, c, n)); d = (b - a).dot(n); return None if abs(d) < 1e-12 else a + (b - a) * ((c - a).dot(n) / d)
def _point_line(p, a, b): p, a, b = map(Vector, (p, a, b)); t = (p - a).dot(b - a) / ((b - a).length_squared or 1); return a + (b - a) * t, t
class KDTree:
    def __init__(s, n): s.p, s.i = [], []
    def insert(s, p, i): s.p.append(tuple(p)); s.i.append(i)
    def balance(s): s.a = np.array(s.p, float).reshape(-1, 3)
    def find_n(s, p, n): d = np.linalg.norm(s.a - np.array(tuple(p)), axis=1); return [(Vector(s.p[k]), s.i[k], float(d[k])) for k in np.argsort(d)[:n]]
    def find(s, p): return s.find_n(p, 1)[0]
    def find_range(s, p, r): d = np.linalg.norm(s.a - np.array(tuple(p)), axis=1); return [(Vector(s.p[k]), s.i[k], float(d[k])) for k in np.argsort(d) if d[k] <= r]

def quick(hl):
    """hl.py stays as it is; only what costs much time and changes neither size nor place gets a short version with the same parameters."""
    cube = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) if np is not None else None; quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    def put(name, V, lt, lv, mat, parent, at, rot, more=0):
        me = Mesh(name); me.set_co(V); me.lt = np.asarray(lt, int); me.ls = np.cumsum(me.lt) - me.lt; me.lv = np.asarray(lv, int).ravel(); me.mi = np.zeros(len(me.lt), int); me.more = more; me.uv_layers.new(name="UVMap"); o = BPY.new(name, me); o.location = at; o.rotation_euler = [RAD(r) for r in (rot if isinstance(rot, (tuple, list)) else (0, 0, rot))]
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]) if mat is not None else (): me.materials.append(m)
        return hl.link(o, parent)
    def box(name, size, at=(0, 0, 0), mat=None, parent=None, bev=0.0015, segs=2, rot=(0, 0, 0), origin="center", grain="long", seed=None):
        off = {"center": (0, 0, 0), "bottom": (0, 0, size[2] / 2)}.get(origin, origin) if isinstance(origin, str) else origin; b = min(bev, min(size) * 0.45); return put(name, cube * np.array(Obj._three(size, "size").d) + np.array(Obj._three(off, "origin").d), [4] * 6, quads, mat, parent, at, rot, int(24 * segs + 6.4 * segs * segs) if b > 0 else 0)
    def lathe(name, profile, at=(0, 0, 0), mat=None, parent=None, n=48, rot=(0, 0, 0), axis="z", steps=1, smooth_profile=False, uv_m=True):
        p = hl.catmull(profile, steps if steps > 1 else 6) if smooth_profile else profile; p = [(max(q[0], 0.0), q[1]) for q in p]; p = [q for i, q in enumerate(p) if i == 0 or math.dist(q, p[i - 1]) > 1e-8]
        ring = len(p) > 3 and p[0][0] > 1e-6 and math.dist(p[0], p[-1]) < 1e-7; P = p[:-1] if ring else p; a = 2 * math.pi * np.arange(n) / n; c, s = np.cos(a), np.sin(a); V, S, k = [], [], 0; max(r for r, _ in P)
        for r, z in P:
            one = r < 1e-6; V.append(np.array([[0, 0, z]]) if one else np.stack([r * c, r * s, np.full(n, float(z))], 1)); S.append((k, one)); k += 1 if one else n
        i = np.arange(n); j = (i + 1) % n; lt, lv = [], []
        for q in range(len(p) - 1):
            (a0, o0), (b0, o1) = S[q], S[(q + 1) % len(S)]
            if o0 and o1: continue
            f = np.stack([np.full(n, a0), b0 + j, b0 + i], 1) if o0 else np.stack([a0 + i, a0 + j, np.full(n, b0)], 1) if o1 else np.stack([a0 + i, a0 + j, b0 + j, b0 + i], 1); lt.append(np.full(n, f.shape[1])); lv.append(f.ravel())
        V = np.vstack(V); used = np.unique(np.concatenate(lv)) if lv else np.zeros(0, int)
        if len(used) < len(V): to = np.zeros(len(V), int); to[used] = np.arange(len(used)); V = V[used]; lv = [to[x] for x in lv]
        if axis != "z": V = np.stack([V[:, 2], V[:, 1], -V[:, 0]], 1) if axis == "x" else np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
        area = sum((p[q + 1][1] - p[q][1]) * (p[q + 1][0] + p[q][0]) ** 2 for q in range(len(p) - 1)); lv = [x.reshape(n, -1)[:, ::-1].ravel() for x in lv] if area < 0 else lv
        return put(name, V, np.concatenate(lt) if lt else [], np.concatenate(lv) if lv else [], mat, parent, at, rot)
    def own(o, *a, **k):
        if len(o.modifiers): hl.apply_mods(o)
        hl._own_mesh(o); return o
    def bevel(obj, w=0.001, segs=2, angle=30, clamp=True):
        own(obj); me = obj.data; E, ix = me.edge_array(); N, _ = me.face_normals(); f = me.loop_face(); o = np.argsort(ix, kind="stable"); q = np.bincount(ix, minlength=len(E)); st = np.cumsum(q) - q; two = np.nonzero(q == 2)[0]
        if len(two): d = (N[f[o[st[two]]]] * N[f[o[st[two] + 1]]]).sum(1); me.more += int((d < math.cos(RAD(angle))).sum() * (segs * 2 + segs * segs * 0.6))
        return obj
    def join(objs, name=None):
        objs = [o for o in objs if o is not None]; base = objs[0]; inv = hl.world(base).inverted(); mats, co, lt, lv, mi, uv, tag, cuts, more, n, any_uv = [], [], [], [], [], [], [], {}, 0, 0, False
        for o in objs:
            m = o.data
            if not isinstance(m, Mesh): raise AttributeError(f"'{type(m).__name__}' object has no attribute 'copy'")
            A = np.array((inv @ hl.world(o)).m); P = m.arr() @ A[:3, :3].T + A[:3, 3]; re_ = []
            for x in (m.materials[:] or [None]):
                if x not in mats: mats.append(x)
                re_.append(mats.index(x))
            L = m.lv if np.linalg.det(A[:3, :3]) > 0 or not len(m.ls) else np.concatenate([m.lv[a:a + c][::-1] for a, c in zip(m.ls, m.lt)])
            co.append(P); lt.append(m.lt); lv.append(L + n); mi.append(np.array(re_)[np.minimum(m.mi, len(re_) - 1)] if len(m.mi) else m.mi); tag.append(m.tag if m.tag is not None else np.zeros(len(P), int)); more += m.more + int(np.maximum(m.lt - 2, 0).sum() * (m.times - 1)); n += len(P)
            u = m.uv_layers.get("UVMap") or m.uv_layers.active; uv.append(u.a if u and u.a is not None and len(u.a) == 2 * len(m.lv) else np.zeros(2 * len(m.lv)))
            for k, c in m.cuts.items(): cuts[k] = [(Q @ A[:3, :3].T + A[:3, 3], T) for Q, T in c]
        me = Mesh(name or base.name); me.set_co(np.vstack(co)); me.lt = np.concatenate(lt); me.ls = np.cumsum(me.lt) - me.lt; me.lv = np.concatenate(lv); me.mi = np.concatenate(mi); me.more, me.cuts = more, cuts; me.tag = np.concatenate(tag) if cuts else None; me.uv_layers.new(name="UVMap").a = np.concatenate(uv)
        for x in mats: me.materials.append(x)
        base.data = me
        if name: base.name = name
        for o in objs[1:]:
            for c in list(o.children): mw = hl.world(c); c.parent = base; c.matrix_parent_inverse = Matrix.Identity(4); c.matrix_basis = hl.world(base).inverted() @ mw
            BPY.data.objects.remove(o)
        return base
    def col_hull(self, src, parent=None, max_verts=64):
        P = src.data.arr()
        if parent is not None and parent != src: A = np.array((hl.world(parent).inverted() @ hl.world(src)).m); P = P @ A[:3, :3].T + A[:3, 3]
        lo, hi = P.min(0), P.max(0); o = put("col_h_" + src.name, cube * (hi - lo) + (lo + hi) / 2, [4] * 6, quads, None, parent if parent is not None else src, (0, 0, 0), (0, 0, 0)); return self.hs(o, {"collider": "hull"})
    def cloth(obj, colliders=(), pins=None, frames=60, quality=8, mass=0.3, stiffness=15, bending=0.5, self_col=True, pressure=0, shrink=0, thickness=0.004): return own(obj)
    if np is None: return
    hl._uv_box = lambda bm, grain="long", seed=None, rot=0.0: bm.loops.layers.uv.verify(); hl.split_normals = lambda me: me; hl.weighted = lambda obj: own(obj); hl.smooth = lambda obj, angle=None: own(obj); hl.uv_box = lambda obj, grain="long", seed=None: (own(obj), obj.data.uv_layers.get("UVMap") or obj.data.uv_layers.new(name="UVMap"))[0]
    hl.uv_unit = lambda obj, axis="y", flip=False: ("xyz".index(axis.strip("-")), hl.uv_box(obj))[1]; hl.displace = lambda obj, amp, scale, seed=0, along="normal": (float(amp), float(scale), obj)[2]
    hl.box, hl.lathe, hl.bevel, hl.join, hl.cloth, hl.Ctx.col_hull = box, lathe, bevel, join, cloth, col_hull
LAB = Lab()

# =========================================================================================== layouts
class Item:
    __slots__ = ("asset", "at", "rot", "id", "on", "open", "params", "M", "file", "line", "part", "geo", "P", "ok")
def number(x): return isinstance(x, (int, float)) and not isinstance(x, bool) or (np is not None and isinstance(x, np.number))
def three(v): return isinstance(v, (tuple, list, Vector, Euler)) and len(v) == 3 and all(number(x) for x in v) or (np is not None and isinstance(v, np.ndarray) and v.shape == (3,))

def caller():
    """The line of the layout that asked for this thing: the innermost place( with the name of the asset in it, else the innermost line."""
    f = sys._getframe(2); first = None
    while f:
        p = f.f_code.co_filename.replace("\\", "/")
        if "/blender/layout/" in p or "/blender/assets/" in p or "/blender/shell/" in p:
            if first is None or ("/layout/" in p and "/layout/" not in first[0]): first = (norm(p), f.f_lineno)
            if "/layout/" in p and re.search(r"""\(\s*f?["'][\w{}/]+["']""", line_of(p, f.f_lineno)): return norm(p), f.f_lineno
        f = f.f_back
    return first or (BL + "/layout", 1)
_lines = {}
def line_of(p, n):
    if p not in _lines:
        try:
            with builtins.open(p, encoding="utf-8") as h: _lines[p] = h.read().split("\n")
        except OSError: _lines[p] = []
    return _lines[p][n - 1] if 0 < n <= len(_lines[p]) else ""

def layout_ctx(room, rep):
    hl = LAB.module(BL + "/lib/hl.py")
    class LayoutCtx(hl.Ctx):
        """Same rules as blender/scene/assemble.py LayoutCtx, with checks."""
        def __init__(s):
            super().__init__(); s.room, s.report, s.items, s.ids, s.all, s.part, s.pairs = room, [], [], {}, [], "", []
            with builtins.open(ROOT + "/spec/house.json", encoding="utf-8") as h: s.house = json.load(h)
        def place(s, asset, at=(0, 0, 0), rot=0, id=None, on=None, scale=None, open=None, params=None, seed=None, **kw):
            f, l = caller(); say = lambda t, note=False: rep.add(f, l, t, note); p = {**(params or {}), **kw}
            if seed is not None: p["seed"] = seed
            if not isinstance(asset, str): raise TypeError(f"ctx.place: the name of an asset is wanted, got {asset!r}"[:140])
            if id is None: id = f"{s.room}_{asset.split('/')[-1]}_{sum(1 for i in s.items if i['asset'] == asset) + 1}"
            if id in s.ids: say(f"id {id!r} is used twice in {s.room}"); id = f"{id}_{len(s.items)}"
            it = Item(); it.asset, it.id, it.on, it.open, it.params, it.file, it.line, it.part, it.geo, it.P, it.ok = asset, id, on, open, p, f, l, s.part, None, None, True
            if not three(at): say(f"{id}: at={at!r}: three numbers are wanted"[:200]); at = (0, 0, 0)
            if not (number(rot) or three(rot)): say(f"{id}: rot={rot!r}: a number (degrees) or three numbers are wanted"[:200]); rot = 0
            if any(x != x or abs(x) > 1e4 for x in at): say(f"{id}: at={tuple(at)} is not a place"); at = (0, 0, 0)
            sc = scale if isinstance(scale, (tuple, list)) else [scale or 1] * 3; r = [RAD(a) for a in (rot if not number(rot) else (0, 0, rot))]; it.at, it.rot = tuple(float(x) for x in at), tuple(math.degrees(x) for x in r)
            M = Matrix.Translation(at) @ Euler(r).to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1))
            if on is not None:
                if on in s.ids: M = s.ids[on] @ M
                else: say(f"{id!r} stands on {on!r}, which is not there" + pycheck.like(on, s.ids)); it.ok = False
            it.M = M; s.ids[id] = M; s.items.append({"asset": asset, "M": M, "id": id, "open": open, "params": p}); s.all.append(it); s.pairs.append((s.items[-1], it))
            if not os.path.exists(f"{BL}/assets/{asset}.py"): say(f"there is no asset {asset!r}" + pycheck.like(asset, pycheck.asset_names())); it.ok = False
            return id
        def where(s, id): return s.ids.get(id)
    return LayoutCtx()

_room, FRESH = {}, [False]
def room_key(room):
    F = [f"{BL}/layout/{room}.py", *sorted(x for v in pycheck.files().values() for x in v if f"/layout/{room}_parts/" in x)]; A = sorted({q for f in F if os.path.exists(f) for q in (f, *deps(f))} | {f"{BL}/lib/hl.py", f"{BL}/lib/lint.py", f"{BL}/lib/clutter.py", f"{ROOT}/spec/house.json", norm(__file__), norm(pycheck.__file__)}); J = {x for d in {os.path.dirname(a) for a in A} if "/assets/" in d or "/layout/" in d for x in (os.path.join(d, y) for y in os.listdir(d)) if x.endswith(".json")}
    return hashlib.sha1("|".join([*(q + pycheck.sha(q) for q in A), *(pycheck.sha(q) for q in sorted(J)), *sorted(pycheck.asset_names()), *sorted(pycheck.materials())]).encode()).hexdigest()
def run_room(room, rep):
    """All things of a room, with the mistakes that stop or spoil it. A room where nothing has changed comes from the store."""
    if room in _room: return _room[room]
    f = os.path.join(os.path.dirname(CACHE), "rooms", room + ".pkl"); key = room_key(room)
    if not FRESH[0]:
        try:
            with builtins.open(f, "rb") as h: d = pickle.load(h)
        except Exception: d = {}
        if d.get("key") == key:
            for r in d["rows"]: rep.add(f"{ROOT}/{r[0]}", *r[1:])
            _room[room] = [thaw(x) for x in d["items"]]; return _room[room]
    old, mine = pycheck.REP, pycheck.Report(); pycheck.REP = mine
    try: items = _run_room(room, mine)
    finally: pycheck.REP = old
    for r in mine.rows: rep.add(f"{ROOT}/{r[0]}", *r[1:])
    if not any(re.search("Error|stops|longer than", r[2]) for r in mine.rows):
        try:
            os.makedirs(os.path.dirname(f), exist_ok=True); t = f"{f}.{os.getpid()}.tmp"
            with builtins.open(t, "wb") as h: pickle.dump({"key": key, "rows": mine.rows, "items": [[getattr(i, k) for k in KEEP] + [i.M.m] for i in items]}, h, 4)
            os.replace(t, f)
        except Exception: pass
    return items
KEEP = ("asset", "at", "rot", "id", "on", "open", "params", "file", "line", "part", "ok")
def thaw(x):
    i = Item(); i.geo = i.P = None; i.M = Matrix.raw(x[-1])
    for k, v in zip(KEEP, x): setattr(i, k, v)
    return i
def _run_room(room, rep):
    LAB.swallowed.clear(); LAB.unknown.clear(); c = None
    def step(what, path, f, *a):
        try:
            with at_most(60): return f(*a)
        except Lacks as e: rep.add(path, 1, f"cannot be run without Blender ({e})", True)
        except TooLong: rep.add(path, 1, f"{what} runs longer than 60 s")
        except (KeyboardInterrupt, MemoryError): raise
        except BaseException as e: p, l, via = spot(e, "/layout/"); rep.add(p or path, l, f"{what} stops here: {tell(e)}" + (f"  ({via})" if via else ""))
    with locked():
        f = f"{BL}/layout/{room}.py"; c = step("the layout", f, layout_ctx, room, rep)
        if c is None: _room[room] = []; return []
        own = os.path.exists(f); src = "\n".join(_src(f)) if own else ""
        if own:
            m = step("the layout", f, LAB.module, f)
            if m is not None:
                if not hasattr(m, "layout"): rep.add(f, 1, "a layout file needs layout(ctx)")
                else: step("the layout", f, m.layout, c)
        if not (own and re.search(r"glob\([^\n]*[\"']" + re.escape(room) + r"_parts[\"']", src)):      # the same rule as blender/lib/layout_parts.py (lead, 25 Dec 23:00): only a real loop over the folder counts
            for p in sorted(x for x in pycheck.files().values() for x in x if f"/layout/{room}_parts/" in x):
                n = os.path.basename(p)[:-3]
                if n.startswith("_"): continue
                c.part = n; m = step(f"the part {n}", p, LAB.module, p)
                if m is not None:
                    if not hasattr(m, "place"): rep.add(p, 1, "a part of a room needs place(ctx)")
                    else: step(f"the part {n}", p, m.place, c)
    there = {id(d) for d in c.items}; c.all = [i for d, i in c.pairs if id(d) in there]             # a later part may take out, move, open or swap what an earlier one has placed
    for d, i in c.pairs: i.asset, i.M, i.open, i.params = d.get("asset", i.asset), d.get("M", i.M), d.get("open", i.open), d.get("params", i.params) or {}
    for e in LAB.swallowed:
        if isinstance(e, Lacks): continue
        p, l, via = spot(e, "/layout/"); rep.add(p or f, l, f"stops here, the rest of this part is missing: {tell(e)}" + (f"  ({via})" if via else ""))
    for t in c.report: rep.add(f if own else f"{BL}/layout/{room}_parts", 1, f"the layout says: {t}"[:260], True)
    for i in c.all:
        if i.ok or i.on is not None and os.path.exists(f"{BL}/assets/{i.asset}.py"): pycheck.check_params(i.asset, i.params, i.file, i.line)
    for n, (p, l) in LAB.unknown.items(): rep.add(p or f, l, f"there is no material {n!r}" + pycheck.like(n, pycheck.materials()))
    _room[room] = c.all; return c.all
def _src(p): line_of(p, 1); return _lines[p]
def placements(room, rep): return run_room(room, rep)

# =========================================================================================== building an asset without Blender, and its size
VERSION = 6                    # raise it when the meaning of the stored sizes changes
SOFT = {"fabric", "foam", "leather", "food_soft", "paper"}
class Piece:
    """A connected body: box in the frame of the asset, some of its outermost points, and columns: for a grid over the box up to three solid ranges of z."""
    __slots__ = ("name", "lo", "hi", "pts", "iv", "tris", "loose", "joint")
class Geo:
    __slots__ = ("pieces", "tris", "lo", "hi", "prop", "soft", "mats", "hs", "names", "floats", "lint", "error", "mass", "dry")

Piece.__module__ = Geo.__module__ = "layoutcheck"            # the store is read from pycheck.py too

def closed(P, T):
    """Is the surface closed (every edge has two sides)? Open skins like the liner of a fridge are sheets, not bodies."""
    _, w = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_inverse=True); t = w.ravel()[T]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    if not len(t): return False
    e = np.sort(np.concatenate([t[:, :2], t[:, 1:], t[:, [2, 0]]]), 1).astype(np.int64); _, c = np.unique(e[:, 0] * (t.max() + 1) + e[:, 1], return_counts=True); return float((c % 2 == 1).mean()) < 0.01
RANGES = 6
def columns(P, T, cuts, nx, ny, lo, hi, full=True):
    """Solid ranges of z over the middles of nx x ny cells: every triangle over a point is a crossing, two crossings make a range (in open skins every crossing is a thin sheet)."""
    X = lo[0] + (np.arange(nx) + 0.5 + 0.0137) / nx * (hi[0] - lo[0]); Y = lo[1] + (np.arange(ny) + 0.5 - 0.0191) / ny * (hi[1] - lo[1]); X, Y = [q.ravel() for q in np.meshgrid(X, Y, indexing="ij")]; H = hits(P, T, X, Y); C = [hits(Q, U, X, Y) for Q, U in cuts]; out = np.full((nx * ny, RANGES, 2), np.nan, np.float32); most = 1
    for k, h in enumerate(H):
        r = ranges(h) if full else [(z, z) for i, z in enumerate(h) if i == 0 or z - h[i - 1] > 2e-5]
        for c in C:
            for a, b in ranges(c[k]): r = [q for s, e in r for q in ((s, min(e, a)), (max(s, b), e)) if q[1] - q[0] > 1e-6 or (s == e and (e < a or s > b) and q[0] == s and q[1] == e)]
        r = sorted(set(r))
        while len(r) > RANGES: g = [r[i + 1][0] - r[i][1] for i in range(len(r) - 1)]; i = g.index(min(g)); r[i:i + 2] = [(r[i][0], r[i + 1][1])]
        for i, q in enumerate(r): out[k, i] = q
        most = max(most, len(r))
    return out[:, :most].reshape(nx, ny, most, 2)
def hits(P, T, X, Y):
    out = [[] for _ in X]
    if not len(T): return out
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; d = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0]); ok = np.abs(d) > 1e-14; A, B, C, d = A[ok], B[ok], C[ok], d[ok]
    if not len(d): return out
    x0, x1 = np.minimum(np.minimum(A[:, 0], B[:, 0]), C[:, 0]), np.maximum(np.maximum(A[:, 0], B[:, 0]), C[:, 0]); y0, y1 = np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1]), np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1])
    for k, (x, y) in enumerate(zip(X, Y)):
        i = np.nonzero((x0 <= x) & (x1 >= x) & (y0 <= y) & (y1 >= y))[0]
        if not len(i): continue
        a, b, c = A[i], B[i], C[i]; u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / d[i]; v = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / d[i]; m = (u >= 0) & (v >= 0) & (u + v <= 1)
        if m.any(): out[k] = np.sort((a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2]))[m]).tolist()
    return out
def ranges(h):
    h = [z for i, z in enumerate(h) if i == 0 or z - h[i - 1] > 1e-7]; n = len(h)
    return [] if not n else [(h[0], h[0])] if n == 1 else [(h[i], h[i + 1]) for i in range(0, n, 2)] if n % 2 == 0 else [(h[0], h[-1])] if n == 3 else [(z, z) for z in h]

def _file_of(root): return BUILDING[0], 1
BUILDING = [""]
_dirs = None
def outermost(P):
    """The points that stick out furthest in 62 directions."""
    global _dirs
    if _dirs is None: k = np.arange(56) + .5; f = np.arccos(1 - 2 * k / 56); t = np.pi * (1 + 5 ** .5) * k; _dirs = np.vstack([np.stack([np.cos(t) * np.sin(f), np.sin(t) * np.sin(f), np.cos(f)], 1), np.eye(3), -np.eye(3)])
    return P if len(P) <= 24 else P[np.unique(np.argmax(P @ _dirs.T, axis=0))]
def connected(P, T):
    """Number of the body for every triangle. Points in the same place (0.02 mm) count as one."""
    if not len(T): return np.zeros(0, int)
    _, w = np.unique(np.round(np.nan_to_num(P, nan=1e3) / 2e-5).astype(np.int64), axis=0, return_inverse=True); t = w.ravel()[T]; lab = np.arange(t.max() + 1)
    while True:
        m = lab[t].min(1); new = lab.copy(); np.minimum.at(new, t.ravel(), np.repeat(m, 3)); new = new[new]
        if np.array_equal(new, lab): return lab[t[:, 0]]
        lab = new
def pieces_of(root):
    """[Piece] of a built asset, without colliders, in the frame of its root."""
    hl = LAB.module(BL + "/lib/hl.py"); inv = np.array(hl.world(root).inverted().m); out = []; joints = {}
    for o in hl.walk(root):
        h = hl.hs_of(o); joints[id(o)] = "joint" in h or bool(h.get("prop")) and o is not root or (o.parent is not None and joints.get(id(o.parent), False))
        if o.type != "MESH" or o.name.startswith("col_") or not len(o.data.ls): continue
        me = o.data; A = inv @ np.array(hl.world(o).m); P = me.arr() @ A[:3, :3].T + A[:3, 3]; T = me.triangles()[0]
        if not len(T): continue
        if not np.isfinite(P).all(): HINTS.append((*_file_of(root), f"{o.name}: {int((~np.isfinite(P)).any(1).sum())} corners are not numbers (nan): a division by zero")); T = T[np.isfinite(P[T]).all((1, 2))]
        if not len(T): continue
        lab = connected(P, T); ids, cnt = np.unique(lab, return_counts=True); k = me.tris() / max(len(T), 1); small = len(ids) > 60; got = []
        if small:                      # leaves, crumbs, letters: the big bodies one by one, the rest together
            order = np.argsort(-cnt); lo = np.full((lab.max() + 1, 3), 1e9); hi = -lo; np.minimum.at(lo, np.repeat(lab, 3), P[T.ravel()]); np.maximum.at(hi, np.repeat(lab, 3), P[T.ravel()]); s = (hi - lo)[ids].max(1); keep = ids[np.argsort(-s)[:24]]; got = [(np.nonzero(lab == i)[0], False) for i in keep]; r = np.nonzero(~np.isin(lab, keep))[0]; got += [(r, True)] if len(r) else []
        else: got = [(np.nonzero(lab == i)[0], False) for i in ids] if len(ids) > 1 else [(np.arange(len(T)), False)]
        for ix, loose in got:
            t = T[ix]; v = np.unique(t); q = Piece(); q.name, q.loose, q.joint = o.name, loose, joints[id(o)]; q.lo, q.hi = P[v].min(0), P[v].max(0); q.tris = len(ix) * k; q.pts = outermost(P[v]).astype(np.float32); s = q.hi - q.lo; n = [int(min(max(3, math.ceil(x / 0.03)), 24)) for x in s[:2]]
            cuts = [(Q @ A[:3, :3].T + A[:3, 3], U) for Q, U in me.cuts.get(int(me.tag[v[0]]), [])] if me.tag is not None and me.cuts else []; q.iv = columns(P, t, cuts, n[0], n[1], q.lo, q.hi, closed(P[v], np.searchsorted(v, t))) if not loose and s[0] > 1e-5 and s[1] > 1e-5 else None; out.append(q)
    return out
def floating(Q):
    """Bodies of an asset that touch nothing: neither the others nor the floor nor the wall plane. [(name, distance, place)]"""
    n = len(Q)
    if n < 2 or n > 700: return []
    lo, hi = np.array([q.lo for q in Q]), np.array([q.hi for q in Q]); up = list(range(n)); a = 0.0015
    def top(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    for i in range(n):
        for j in np.nonzero((lo[i + 1:] <= hi[i] + a).all(1) & (hi[i + 1:] >= lo[i] - a).all(1))[0]: up[top(i + 1 + int(j))] = top(i)
    G = {}
    for i in range(n): G.setdefault(top(i), []).append(i)
    if len(G) == 1: return []
    vol = {g: max(float(np.prod(np.maximum(hi[i] - lo[i], 1e-3))) for i in m) for g, m in G.items()}; main = max(vol, key=vol.get); out = []; rest = [i for i in range(n)]
    for g, m in G.items():
        a0, a1 = lo[m].min(0), hi[m].max(0)
        if g == main or a0[2] < 0.004 or a1[1] > -0.004 and lo[:, 2].min() > 0.01 or any(Q[i].loose for i in m): continue
        o = [i for i in rest if top(i) != g]; gap = np.linalg.norm(np.maximum(np.maximum(lo[o] - a1, a0 - hi[o]), 0), axis=1).min(); out.append((Q[m[0]].name, float(gap), tuple(round(float(x), 3) for x in (a0 + a1) / 2)))
    return [f for f in out if f[1] > 0.0025]

def colliders(root):
    """Props whose colliders are clearly larger or smaller than what one sees: [text]. Compared are the boxes around both, in the frame of the prop."""
    hl = LAB.module(BL + "/lib/hl.py"); out = []
    for o in hl.walk(root):
        h = hl.hs_of(o)
        if not h.get("prop"): continue
        inv = np.array(hl.world(o).inverted().m); see, col = [], []; todo = [o]
        while todo:
            x = todo.pop(); todo += [c for c in x.children if not hl.hs_of(c).get("prop")]
            if x.type != "MESH" or not len(x.data.arr()): continue
            A = inv @ np.array(hl.world(x).m); (col if x.name.startswith("col_") else see).append(x.data.arr() @ A[:3, :3].T + A[:3, 3])
        if not see or not col: continue
        S, C = np.vstack(see), np.vstack(col); d = np.concatenate([C.min(0) - S.min(0), S.max(0) - C.max(0)]); size = float(np.ptp(S, axis=0).max()); k = int(np.abs(d).argmax()); side = ("left", "front", "bottom", "right", "back", "top")[k]
        if abs(d[k]) > max(0.012, 0.12 * size) or abs(d[2]) > max(0.004, 0.03 * size):
            if abs(d[2]) > max(0.004, 0.03 * size): k, side = 2, "bottom"
            out.append(f"{o.name}: the colliders end {abs(d[k]) * 1000:.0f} mm {'inside of' if d[k] > 0 else 'outside of'} what one sees ({side})")
    return out

def pose(root, amount):
    """Opens the joints like pose() in blender/scene/scenelib.py: a number for all, or {part: 0..1}."""
    hl = LAB.module(BL + "/lib/hl.py")
    for o in list(hl.walk(root)):
        h = hl.hs_of(o); j = h.get("joint")
        if j not in ("hinge", "slide", "toggle", "rotary"): continue
        k = next((amount[x] for x in (o.name, h.get("name"), h.get("part")) if x in amount), None) if isinstance(amount, dict) else amount
        if k: lo, hi = h.get("min", 0), h.get("max", 0); v = lo + (hi - lo) * float(k); a = Vector(hl.AX[h.get("axis", "z")]); o.matrix_basis = o.matrix_basis @ (Matrix.Translation(a * v) if j == "slide" else Matrix.Rotation(math.radians(v), 4, a))
def build(asset, params, seconds=90, open=None):
    """Runs build() on the stand-ins. Returns (Geo, None) or (None, the error)."""
    path = f"{BL}/assets/{asset}.py"; hl = LAB.module(BL + "/lib/hl.py"); BPY.reset(); LAB.mat.clear(); BUILDING[0] = path
    with at_most(seconds):
        m = LAB.module(path); ctx = hl.Ctx(); p = dict(params); root = m.build(ctx, **p)
    if open and isinstance(root, Obj): pose(root, open)
    if not isinstance(root, Obj): raise TypeError(f"build() returned {type(root).__name__}, not its root object")
    g = Geo(); g.pieces = pieces_of(root); g.tris = int(sum(q.tris for q in g.pieces)); H = [(o.name, hl.hs_of(o)) for o in hl.walk(root) if "hs" in o]; g.hs = H; g.prop = any(h.get("prop") for _, h in H); g.soft = any(h.get("prop") and h.get("mat") in SOFT for _, h in H); g.mass = sum(h.get("mass", 0) for _, h in H if h.get("prop")); g.names = [o.name for o in hl.walk(root)]; g.mats = sorted({x.name for o in hl.walk(root) if o.type == "MESH" and not o.name.startswith("col_") for x in o.data.materials if x}); g.floats = floating(g.pieces); g.dry = True; g.error = None
    g.lo = np.min([q.lo for q in g.pieces], 0) if g.pieces else np.zeros(3); g.hi = np.max([q.hi for q in g.pieces], 0) if g.pieces else np.zeros(3)
    try: g.lint = LAB.module(BL + "/lib/lint.py").check(root, pycheck.materials())
    except Exception as e: g.lint = [f"lint.py stops: {tell(e)}"]
    g.lint = list(g.lint) + ["collider " + t for t in colliders(root)]
    return g

def deps(path): return sorted(pycheck.closure(norm(path)))
def sweep_up():
    """Vertices, faces and objects of the stand-ins point at each other: without this every built asset stays in memory. What is left afterwards (modules, syntax trees) is not looked at again."""
    BPY.reset(); LAB.mat.clear(); LAB.swallowed.clear(); gc.collect(); gc.freeze()
def forget(rooms_stay=False):
    """Everything that is done: rooms, sizes (they are on disk), modules, lines."""
    save_store()
    for d in (_store, LAB.mods, _lines, pycheck._near, pycheck._text, *(() if rooms_stay else (_room,))): d.clear()
    BPY.reset(); LAB.mat.clear(); gc.unfreeze(); gc.collect()
_store = {}
def store(asset):
    """Sizes kept from earlier runs, valid while the asset and what it is made of have not changed."""
    if asset not in _store:
        p = f"{BL}/assets/{asset}.py"; key = hashlib.sha1("|".join([str(VERSION), *(pycheck.sha(q) for q in (p, f"{BL}/lib/hl.py", *deps(p))), *(pycheck.sha(q) for q in data_files(p))]).encode()).hexdigest(); _store[asset] = {"key": key, "file": f"{CACHE}/{asset.replace('/', '__')}.pkl", "v": {}, "time": 0}; from_disk(_store[asset])
    return _store[asset]
def from_disk(s):
    """Takes over what another run has stored meanwhile."""
    try: t = os.path.getmtime(s["file"])
    except OSError: return
    if t == s["time"]: return
    s["time"] = t
    try:
        with builtins.open(s["file"], "rb") as h: d = pickle.load(h)
    except Exception: return
    if d.get("key") == s["key"]: s["v"] = {**{k: g for k, g in d["v"].items() if not (g.error and g.error[0] == "error") and not any("\0there is no material" in t for t in g.lint)}, **s["v"]}
def in_work(s):
    """Several builders check at the same time: only one of them builds an asset, the others wait for its result. Returns the lock to remove, or None."""
    f = s["file"] + ".lock"; os.makedirs(CACHE, exist_ok=True); end = time.time() + 100
    while True:
        try: os.close(os.open(f, os.O_CREAT | os.O_EXCL)); return f
        except FileExistsError:
            try: old = time.time() - os.path.getmtime(f) > 100
            except OSError: continue
            if old or time.time() > end:
                try: os.remove(f)
                except OSError: return None
                if time.time() > end: return None
            time.sleep(0.4)
        except OSError: return None
def data_files(p):
    """json files with the name of the asset or its pack beside it."""
    d = os.path.dirname(p); return sorted(os.path.join(d, x) for x in os.listdir(d) if x.endswith(".json"))
def save_store():
    if np is None: return
    os.makedirs(CACHE, exist_ok=True)
    for s in _store.values():
        if s.pop("new", False):
            t = f"{s['file']}.{os.getpid()}.tmp"; from_disk(s)
            try:
                with builtins.open(t, "wb") as h: pickle.dump({"key": s["key"], "v": s["v"]}, h, 4)
                os.replace(t, s["file"]); s["time"] = os.path.getmtime(s["file"])
            except OSError: pass
def geo_of(asset, params, dry=True, open=None):
    """Geo of an asset with these parameters: from the store, else built on the stand-ins, else None. An error comes as Geo with .error."""
    if np is None: return None
    s = store(asset); k = json.dumps(params, sort_keys=True, default=str) + (f" open {json.dumps(open, sort_keys=True, default=str)}" if open else "")
    if k in s["v"]: return s["v"][k]
    if not dry or asset in SKIP: return None
    lock = in_work(s); from_disk(s)
    try: return s["v"][k] if k in s["v"] else _geo_of(asset, params, open, s, k)
    finally:
        if lock:
            try: os.remove(lock)
            except OSError: pass
def _geo_of(asset, params, open, s, k):
    c = time.process_time()
    def bad(e, kind): g = Geo(); g.pieces, g.tris, g.lo, g.hi, g.prop, g.soft, g.mats, g.hs, g.names, g.floats, g.lint, g.mass, g.dry = [], 0, None, None, False, False, [], [], [], [], [], 0, False; p, l, via = spot(e, "/assets/"); g.error = (kind, p, l, tell(e), via); return g
    LAB.unknown.clear(); HINTS.clear()
    with locked():
        try: g = build(asset, params, open=open)
        except Lacks as e: g = bad(e, "lacks")
        except TooLong as e: g = bad(e, "long")
        except (KeyboardInterrupt, MemoryError): raise
        except BaseException as e: g = bad(e, "error")
    if LAB.unknown: g.lint = g.lint + [f"\0{p}\0{l}\0there is no material {n!r}{pycheck.like(n, pycheck.materials())}" for n, (p, l) in LAB.unknown.items()]
    g.lint = g.lint + [f"\0{p}\0{l}\0note: {t}" for p, l, t in dict.fromkeys(HINTS)]; s["v"][k] = g; s["new"] = True; sweep_up()
    if time.process_time() - c > 0.3: save_store()              # others may be waiting for it
    return g

def report_geo(asset, params, g, rep, where=None):
    """Writes what a dry build found into the report."""
    path = f"{BL}/assets/{asset}.py"; m = pycheck.load(path); p = ", ".join(f"{k}={v!r}" for k, v in params.items()); tag = f"build({p[:90]}): " if p else "build(): "
    if g.error:
        kind, f, l, text, via = g.error; f = f or path
        if kind == "lacks": rep.add(f, l, f"{tag}not checked, {text.split(': ', 1)[-1]}", True)
        elif kind == "long": rep.add(path, 1, f"{tag}takes longer than 90 s even without Blender", True)
        else: rep.add(f, l, (f"{asset}: " if f != path else "") + f"{tag}{text}" + (f"  ({via})" if via else ""))
        return
    line = next((n.lineno for n in ast.walk(m.tree) if isinstance(n, ast.FunctionDef) and n.name == "build"), 1)
    for t in g.lint:
        if t.startswith("\0"): _, f, l, t = t.split("\0"); rep.add(f, int(l), t.replace("note: ", ""), t.startswith("note: ")); continue
        rep.add(path, line, tag + t.replace("collider ", "", 1), bool(re.search("empty mesh|modifiers left|^collider ", t)))
    known = pycheck.behaviours(); seen = " ".join(r[2] for r in rep.rows if r[0] == pycheck.rel(path))
    for n, h in g.hs:
        b = h.get("behavior")
        for x in (b if isinstance(b, list) else [b]) if b else ():
            if isinstance(x, str) and x not in known and repr(x) not in seen: rep.add(path, line, f"{n}: behaviour {x!r} has no file app/src/behaviors/{x}.js" + pycheck.like(x, known))
    for n, gap, at in g.floats[:4]: rep.add(path, line, f"{tag}{n} at {at} touches nothing, {gap * 1000:.0f} mm of air around it", True)
    size = LAB.mods.get(path.lower()); size = getattr(size, "META", {}).get("size") if size else None
    if not params and size and three(size) and g.lo is not None:
        s = (g.hi - g.lo).tolist(); off = [i for i in range(3) if abs(s[i] - size[i]) > max(0.04, 0.3 * size[i])]
        if off: rep.add(path, line, f"META size {tuple(round(float(x), 3) for x in size)} but build() gives about {tuple(round(x, 3) for x in s)}", True)

def try_build(path, rep, seeds=(0, 1)):
    """For pycheck --build: the asset as it is, with another seed, and as the layouts use it."""
    asset = norm(path)[len(BL + "/assets/"):-3]
    if np is None: rep.add(path, 1, "build() was not tried: this Python has no numpy", True); return
    P = [{} if not s else {"seed": s} for s in seeds] + [{"kind": k} for k in list(pycheck.kinds_of(pycheck.load(path)))[:24]]
    for p in P + [v for v in variants().get(asset, []) if v not in P][:6]: report_geo(asset, p, geo_of(asset, p), rep)
_var = None
def variants():
    """{asset: [parameters used in the rooms that were run]}"""
    out = {}
    for I in _room.values():
        for i in I:
            if i.params and i.ok and i.params not in out.setdefault(i.asset, []): out[i.asset].append(i.params)
    return out

# =========================================================================================== the report of a room
OPEN_SPACE = ("f1_kitchen", "f1_dining", "f1_living")          # one space without walls between
FRENCH = {"door_study": "west", "door_office": "south"}        # blender/shell/openings.py FRENCH_SWING
BASE_H, BASE_T = 0.140, 0.015                                  # blender/shell/common_shell.py: skirting board
WAY = 0.75                                                     # a person walks through
NARROW = {("f2_primary_bath", "door_closet", "door_pbath"): 0.62}   # known and accepted: corner of the shower against corner of the vanity, fixed by the plan of the room

class Body:
    """One thing in the room: its pieces in world coordinates."""
    __slots__ = ("it", "g", "M", "I", "up", "pts", "lo", "hi", "plo", "phi", "by", "n", "small", "room", "soft")
    def __init__(s, it, g, room):
        s.it, s.g, s.room = it, g, room; s.M = np.array(it.M.m); lean = (abs(s.M[2, 0]) + abs(s.M[2, 1])) / max(abs(s.M[2, 2]), 1e-9); s.up = bool(s.M[2, 2] > 0 and lean < 0.18 and lean * float(g.hi[2] - g.lo[2]) < 0.006); s.I = np.linalg.inv(s.M); s.by = None
        R, t = s.M[:3, :3], s.M[:3, 3]; s.pts = [q.pts @ R.T + t for q in g.pieces]; s.plo = np.array([p.min(0) for p in s.pts]); s.phi = np.array([p.max(0) for p in s.pts]); s.lo, s.hi = s.plo.min(0), s.phi.max(0); s.small = float((s.hi - s.lo).max()) < 0.5
    name = property(lambda s: s.it.id)
    def cells(s, k):
        """World places of the columns of piece k: x, y, and their solid ranges in world z (n, 3, 2)."""
        q = s.g.pieces[k]
        if q.iv is None or not s.up: return None
        nx, ny = q.iv.shape[:2]; X = q.lo[0] + (np.arange(nx) + .5) / nx * (q.hi[0] - q.lo[0]); Y = q.lo[1] + (np.arange(ny) + .5) / ny * (q.hi[1] - q.lo[1]); X, Y = [a.ravel() for a in np.meshgrid(X, Y, indexing="ij")]; iv = q.iv.reshape(nx * ny, -1, 2); m = ~np.isnan(iv[:, 0, 0])
        if not m.any(): return None
        X, Y, iv = X[m], Y[m], iv[m]; zm = np.nanmean(iv[:, 0], axis=1); W = np.stack([X, Y, zm], 1) @ s.M[:3, :3].T + s.M[:3, 3]; base = s.M[2, 0] * X + s.M[2, 1] * Y + s.M[2, 3]; return W[:, 0], W[:, 1], iv * s.M[2, 2] + base[:, None, None]
    def solid(s, k, x, y, z, side=False):
        """Solid ranges of piece k over the world places x, y (n, ranges, 2), nan where there is nothing. z: about where, for leaning things.
        With side=True also how far each place is from the nearest side of the piece."""
        q = s.g.pieces[k]; out = np.full((len(x), 1 if q.iv is None else q.iv.shape[2], 2), np.nan); far = np.zeros(len(x))
        if q.iv is None or not s.up: return (out, far) if side else out
        L = np.stack([x, y, np.broadcast_to(np.asarray(z, float), x.shape)], 1) @ s.I[:3, :3].T + s.I[:3, 3]; nx, ny = q.iv.shape[:2]; i = np.floor((L[:, 0] - q.lo[0]) / (q.hi[0] - q.lo[0]) * nx).astype(int); j = np.floor((L[:, 1] - q.lo[1]) / (q.hi[1] - q.lo[1]) * ny).astype(int); m = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
        if m.any(): out[m] = q.iv[i[m], j[m]] * s.M[2, 2] + (s.M[2, 0] * L[m, 0] + s.M[2, 1] * L[m, 1] + s.M[2, 3])[:, None, None]
        if side: far = np.minimum(np.minimum(L[:, 0] - q.lo[0], q.hi[0] - L[:, 0]), np.minimum(L[:, 1] - q.lo[1], q.hi[1] - L[:, 1])) * abs(s.M[2, 2]); return out, np.maximum(far, 0)
        return out

class House:
    def __init__(s):
        with builtins.open(ROOT + "/spec/house.json", encoding="utf-8") as h: s.h = json.load(h)
        s.rooms = {r["id"]: r for r in s.h["rooms"]}; s.walls = []
        for w in s.h["walls"]:
            ax = 0 if w["a"][1] == w["b"][1] else 1; lv = s.h["levels"][w["level"]]; O = [o for o in s.h["openings"] if o["wall"] == w["id"]]
            s.walls.append((w["id"], ax, w["a"][1 - ax], min(w["a"][ax], w["b"][ax]), max(w["a"][ax], w["b"][ax]), s.h["thickness"][w["kind"]] / 2, lv["floor"], lv["ceil"], O))
    def level(s, room): r = s.rooms.get(room); return s.h["levels"][r["level"]] if r else None
    def built_in(s, room, ax, line, u0, u1):
        """Stretches where the shell leaves the skirting board out (BUILT_IN in blender/shell/interior.py)."""
        if not hasattr(s, "gap"):
            m = re.search(r"(?m)^BUILT_IN = (\{.*\})", "\n".join(_src(f"{BL}/shell/interior.py"))); s.gap = ast.literal_eval(m.group(1)) if m else {}
        r = s.rooms.get(room); side = {(0, 0): "S", (0, 1): "N", (1, 0): "W", (1, 1): "E"}[(ax, int(r is not None and abs(r["y" if ax == 0 else "x"][1] - line) < 0.2))]
        return any(q == side and a - 0.08 <= u0 and u1 <= b + 0.08 for q, a, b in s.gap.get(room, ()))
    def ceiling(s, room, y):
        lv = s.level(room)
        if room == "f1_foyer": return s.h["levels"]["f2"]["ceil"]
        return min(lv["ceil"], 6.05 + 0.8333 * min(y, 11.8 - y)) if room == "f3_loft" else lv["ceil"]
    def doors(s, room):
        """Openings to walk through that touch the room: (id, axis of the wall, line, from, to, the side of the room +1/-1, opening)."""
        r = s.rooms[room]; out = []
        for w in s.walls:
            for o in w[8]:
                if not o["type"].startswith(("door", "cased", "garage")): continue
                a, b = o.get("door", (o["from"], o["to"])); lo, hi = r["x" if w[1] == 0 else "y"]; c = r["y" if w[1] == 0 else "x"]
                if lo <= (a + b) / 2 <= hi and min(abs(c[0] - w[2]), abs(c[1] - w[2])) < 0.2 and w[6] == s.level(room)["floor"]: out.append((o["id"], w[1], w[2], a, b, 1 if abs(c[0] - w[2]) < 0.2 else -1, o))
        return out
HOUSE = None
def floor_under(room, x, y, z, fl):
    """Height of the floor or the tread under each place (spec/HOUSE.md: stairs; blender/shell/interior.py garage(): landing and step)."""
    F = np.full(len(x), fl); S = []
    if room == "f1_foyer":
        S = [(7.0, 8.15, 4.40 - 0.267 * i, 4.427 - 0.267 * (i - 1), 0.1789 * i) for i in range(1, 10)] + [(7.0, 9.4, 0.0, 2.027, 1.789)] + [(8.25, 9.4, 1.973 + 0.267 * (i - 1), 2.0 + 0.267 * i, 1.789 + 0.179 * i) for i in range(1, 9)] + [(8.15, 9.4, 4.11, 4.8, 3.40), (4.6, 9.4, 4.6, 4.8, 3.40), (8.25, 9.4, 2.02, 2.46, 1.319)]          # flights, landings, the shelf in the cupboard under the stairs (blender/shell/stairs.py)
    if room == "garage": S = [(16.0, 16.96, 3.10, 4.40, -0.02), (16.96, 17.26, 3.10, 4.40, -0.21)]
    for x0, x1, y0, y1, h in S: m = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1) & (h <= z + 0.02); F = np.where(m, np.maximum(F, h), F)
    return F

def bodies(room, rep, dry=True):
    global HOUSE; HOUSE = HOUSE or House(); out, t, missing = [], time.time(), []
    for it in run_room(room, rep):
        if not it.ok or it.asset in SKIP: continue
        g = geo_of(it.asset, it.params, dry, it.open)
        if g is not None and g.error and g.error[0] == "error": report_geo(it.asset, it.params, g, rep)
        if g is None or not g.pieces: missing.append((it.id, it.asset, g.error[3] if g is not None and g.error else "no visible body" if g is not None else "not built yet")); continue
        out.append(Body(it, g, room))
        if time.time() - t > 20: save_store(); t = time.time()
    save_store(); return out, missing
SKIP = {"shell/house_exterior", "test/material_balls"}

def near(b, B, lo, hi, a):
    """(other body, piece numbers) whose pieces lie within `a` of the box lo..hi."""
    for o in B:
        if o is b or (o.lo > hi + a).any() or (o.hi < lo - a).any(): continue
        k = np.nonzero((o.plo <= hi + a).all(1) & (o.phi >= lo - a).all(1))[0]
        if len(k): yield o, k

def feet(b):
    """Where a thing touches what is under it: x, y, z of its lowest places."""
    X, Y, Z = [], [], []; z0 = b.lo[2]
    for k in np.nonzero(b.plo[:, 2] < z0 + 0.004)[0]:
        p = b.pts[k]; m = p[:, 2] < z0 + 0.0025; X.append(p[m, 0]); Y.append(p[m, 1]); Z.append(p[m, 2]); c = b.cells(k)
        if c is not None: m = c[2][:, 0, 0] < z0 + 0.0035; X.append(c[0][m]); Y.append(c[1][m]); Z.append(c[2][m, 0, 0])
    X, Y, Z = np.concatenate(X), np.concatenate(Y), np.concatenate(Z)
    if len(X) > 80: i = np.linspace(0, len(X) - 1, 80).astype(int); X, Y, Z = X[i], Y[i], Z[i]
    return X, Y, Z

def stand(b, B, floor):
    """What b stands on. Returns (body or 'floor' or None, gap, sunk, body it sinks into)."""
    X, Y, Z = feet(b); best = (None, 9.0) if floor is None else ("floor", float((Z - floor_under(b.room, X, Y, Z, floor)).min())); sunk = (0.0, None); lo, hi = np.array([X.min(), Y.min(), Z.min() - 0.6]), np.array([X.max(), Y.max(), Z.max() + 0.3])
    for o, K in near(b, B, lo, hi, 0.0):
        deep = np.zeros(len(X))
        for k in K:
            iv, far = o.solid(k, X, Y, Z, True); s, e = iv[:, :, 0], iv[:, :, 1]; ok = ~np.isnan(s); under = ok & (e <= Z[:, None] + 0.006)
            if under.any():
                g = float(np.where(under, Z[:, None] - e, 9).min())
                if g < best[1]: best = (o, g)
            into = ok & (s < Z[:, None] - 0.001) & (e > Z[:, None] + 0.006); deep = np.maximum(deep, np.minimum(np.where(into, e - Z[:, None], 0).max(1), far))
        if (deep > 0).mean() > 0.4 and np.median(deep[deep > 0]) > sunk[0]: sunk = (float(np.median(deep[deep > 0])), o)
    return (*best, *sunk)

def touches(b, B, room):
    """Does the thing touch anything at all: another thing, a wall, the ceiling?"""
    for k in range(len(b.pts)):
        for o, K in near(b, B, b.plo[k], b.phi[k], 0.005): return o.name
    if room in HOUSE.rooms and b.hi[2] > HOUSE.ceiling(room, (b.lo[1] + b.hi[1]) / 2) - 0.03: return "ceiling"
    for id, ax, line, a, c, t, z0, z1, O in HOUSE.walls:
        d = min(abs(b.lo[1 - ax] - line), abs(b.hi[1 - ax] - line)) if not b.lo[1 - ax] <= line <= b.hi[1 - ax] else 0; by = any(o["from"] - 0.2 < b.hi[ax] and o["to"] + 0.2 > b.lo[ax] for o in O)
        if d < t + (0.05 if by else 0.02) and b.hi[ax] > a and b.lo[ax] < c and b.hi[2] > z0 - 0.4 and b.lo[2] < z1 + 0.4: return id
    return None

def in_walls(b):
    """(wall, depth in m) where the thing goes furthest into a wall, openings left out; and whether only the skirting board is in the way."""
    P = np.concatenate(b.pts); worst, base = (None, 0.0), 0.0
    for id, ax, line, a, c, t, z0, z1, O in HOUSE.walls:
        if b.hi[1 - ax] < line - t or b.lo[1 - ax] > line + t: continue
        u, d, z = P[:, ax], np.abs(P[:, 1 - ax] - line), P[:, 2]; m = (d < t - 0.002) & (u > a) & (u < c) & (z > z0) & (z < z1)
        for o in O: m &= ~((u > o["from"] - 0.06) & (u < o["to"] + 0.06) & (z > o["sill"] - 0.08) & (z < o["head"] + 0.08))
        if m.any() and (t - d[m]).max() > worst[1]: worst = (id, float((t - d[m]).max()))
        # a thing on one side whose far side is on the other side of the wall
        if not m.any() and ((b.plo[:, 1 - ax] < line - t) & (b.phi[:, 1 - ax] > line + t) & (b.phi[:, ax] > a) & (b.plo[:, ax] < c) & (b.phi[:, 2] > z0) & (b.plo[:, 2] < z1)).any() and not any(o["from"] - 0.1 < b.hi[ax] and o["to"] + 0.1 > b.lo[ax] for o in O): worst = (id, 2 * t)
        n = (d > t - 0.002) & (d < t + BASE_T - 0.003) & (z < z0 + BASE_H - 0.01) & (z > z0) & (u > a) & (u < c)
        for o in O: n &= ~((u > o["from"] - 0.12) & (u < o["to"] + 0.12))
        if n.any() and not HOUSE.built_in(b.room, ax, line, b.lo[ax], b.hi[ax]): base = max(base, float((t + BASE_T - d[n]).max()))
    return worst, base

def overlap(a, b):
    """How deep two things are in each other: (metres, share of the columns that meet, place)."""
    best = (0.0, 0, None)
    if (a.lo > b.hi - 0.003).any() or (b.lo > a.hi - 0.003).any(): return best
    for k in np.nonzero((a.plo < b.hi - 0.003).all(1) & (a.phi > b.lo + 0.003).all(1))[0]:
        side = a.g.pieces[k]; side = np.minimum(np.minimum(*_edge(side)), 1)
        K = np.nonzero((b.plo < a.phi[k] - 0.003).all(1) & (b.phi > a.plo[k] + 0.003).all(1))[0]
        if not len(K): continue
        c = a.cells(k)
        if c is None: continue
        X, Y, iv = c
        for j in K:
            jv, far = b.solid(j, X, Y, iv[:, 0, 0], True); d = np.minimum(iv[:, :, None, 1], jv[:, None, :, 1]) - np.maximum(iv[:, :, None, 0], jv[:, None, :, 0]); d = np.where(np.isnan(d), 0, d).reshape(len(X), -1).max(1); d = np.minimum(d, far + side); m = d > 0.004
            if m.sum() > (best[1] if best[0] > 0.02 else 0) or d.max() > best[0] * 1.5:
                i = int(d.argmax())
                if d[i] > 0.004: best = (float(d[i]), int(m.sum()), (float(X[i]), float(Y[i]), float(np.nanmax(iv[i, :, 0]))))
    return best

def _edge(q):
    """Distance of the middles of the filled cells from the sides of the piece, along x and along y."""
    nx, ny = q.iv.shape[:2] if q.iv is not None else (1, 1); s = q.hi - q.lo; m = ~np.isnan(q.iv.reshape(nx * ny, -1, 2)[:, 0, 0]) if q.iv is not None else np.ones(1, bool); i = (np.minimum(np.arange(nx), np.arange(nx)[::-1]) + .5) / nx * s[0]; j = (np.minimum(np.arange(ny), np.arange(ny)[::-1]) + .5) / ny * s[1]; I, J = np.meshgrid(i, j, indexing="ij"); return I.ravel()[m], J.ravel()[m]
def turn(b): return math.degrees(math.atan2(b.M[1, 0], b.M[0, 0])) % 360
def family(b): return b.it.asset + (":" + str(b.it.params.get("kind")) if b.it.params.get("kind") else "")

def swing_areas(room):
    """[(door, hinge x, y, direction closed, direction open, radius)]"""
    out = []; D = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
    for w in HOUSE.walls:
        for o in w[8]:
            sw = o.get("swing") or FRENCH.get(o["id"]) or ("north" if o["id"] == "door_front" else None)
            if not sw or o["type"] in ("cased", "garage_door", "door_slider"): continue
            a, c = o.get("door", (o["from"], o["to"])); d = D[sw]; s = d[1 - w[1]]; L = w[2] + s * w[5] * 0.6; u = (1, 0) if w[1] == 0 else (0, 1)
            leaves = [(a, 1, (c - a) / 2), (c, -1, (c - a) / 2)] if o["type"] == "door_french" else [(a, 1, c - a)] if o.get("hinge", "from") == "from" else [(c, -1, c - a)]
            for h, k, r in leaves: p = (h, L) if w[1] == 0 else (L, h); out.append((o["id"], p, (u[0] * k, u[1] * k), d, r, w[6], w[1], a, c, w[2]))
    return out

def widest(room, B):
    """The narrowest place on the best way between every two doors of a space: [(door, door, width, (x, y))]. Things to step over (small, light, flat) do not count."""
    group = OPEN_SPACE if room in OPEN_SPACE else (room,); R = [HOUSE.rooms[r] for r in group]; x0, x1 = min(r["x"][0] for r in R), max(r["x"][1] for r in R); y0, y1 = min(r["y"][0] for r in R), max(r["y"][1] for r in R); fl = HOUSE.level(room)["floor"]; h = 0.05; nx, ny = int(round((x1 - x0) / h)), int(round((y1 - y0) / h)); full = np.zeros((nx, ny), bool)
    def mark(X, Y): i, j = ((X - x0) / h).astype(int), ((Y - y0) / h).astype(int); m = (i >= 0) & (j >= 0) & (i < nx) & (j < ny); full[i[m], j[m]] = True
    for b in B:
        size = b.hi - b.lo
        if b.lo[2] > fl + 1.9 or b.hi[2] < fl + 0.12 or (b.g.prop and (size[:2].max() < 0.45 or b.hi[2] < fl + 0.3) and b.g.mass < 6): continue
        for k in range(len(b.pts)):
            if b.plo[k, 2] > fl + 1.9 or b.phi[k, 2] < fl + 0.12: continue
            c = b.cells(k)
            if c is None: mark(b.pts[k][:, 0], b.pts[k][:, 1]); continue
            m = ((c[2][:, :, 1] > fl + 0.12) & (c[2][:, :, 0] < fl + 1.9)).any(1); mark(c[0][m], c[1][m]); mark(b.pts[k][:, 0], b.pts[k][:, 1])
    if room == "f1_foyer": full[int((7.0 - x0) / h):, :int(4.35 / h)] = True
    full[0, :] = full[-1, :] = full[:, 0] = full[:, -1] = True; free = np.argwhere(~full)
    if not len(free): return []
    g = np.full((nx, ny), 1e4)                                 # distance to the next obstacle: first along y, then over x
    for back in (False, True):
        run = np.full(nx, 1e4)
        for j in range(ny - 1, -1, -1) if back else range(ny): run = np.where(full[:, j], 0, run + 1); g[:, j] = np.minimum(g[:, j], run)
    k = (np.arange(nx)[:, None] - np.arange(nx)[None]) ** 2; dist = np.sqrt(np.stack([(k + g[:, j][None] ** 2).min(1) for j in range(ny)], 1)) - 0.5
    ends = []
    for r in group:
        for d in HOUSE.doors(r):
            if d[0] in [e[0] for e in ends]: continue
            m, s = (d[3] + d[4]) / 2, d[5]; best = None
            for depth in (0.35, 0.45, 0.55, 0.65):
                for off in (0, -0.1, 0.1, -0.2, 0.2):
                    x, y = (m + off, d[2] + s * depth) if d[1] == 0 else (d[2] + s * depth, m + off); i, j = int((x - x0) / h), int((y - y0) / h)
                    if 0 <= i < nx and 0 <= j < ny and (best is None or dist[i, j] > best[1]): best = ((i, j), dist[i, j])
            if best: ends.append((d[0], best[0]))
    up = {}; order = free[np.argsort(-dist[free[:, 0], free[:, 1]])]; out = []; joined = set()
    def top(c):
        while up[c] != c: up[c] = up[up[c]]; c = up[c]
        return c
    for i, j in order.tolist():
        up[(i, j)] = (i, j)
        for c in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if c in up and top(c) != top((i, j)):
                up[top(c)] = top((i, j))
        A = [e for e in ends if e[1] in up]
        for a in range(len(A)):
            for b in range(a):
                k = (A[b][0], A[a][0])
                if k not in joined and top(A[a][1]) == top(A[b][1]): joined.add(k); out.append((*k, 2 * float(dist[i, j]) * h, (x0 + (i + .5) * h, y0 + (j + .5) * h)))
        if len(joined) == len(ends) * (len(ends) - 1) // 2: break
    return out + [(a[0], b[0], 0.0, None) for i, a in enumerate(ends) for b in ends[:i] if (b[0], a[0]) not in joined and (a[0], b[0]) not in joined]

def examine(room, rep, quick=False, extra=False):
    """All checks of one room. Returns (bodies, figures)."""
    B, missing = bodies(room, rep, not quick); F = {"room": room, "missing": missing}
    if not B: return B, F
    inside = room in HOUSE.rooms; fl = HOUSE.level(room)["floor"] if inside else None; say = lambda b, t, note=False: rep.add(b.it.file, b.it.line, f"{b.name} ({b.it.asset}) {t}", note)
    if inside:
        r = HOUSE.rooms[room]
        for b in B:
            c = (b.lo + b.hi) / 2; ok = r["x"][0] <= c[0] <= r["x"][1] and r["y"][0] <= c[1] <= r["y"][1] or room == "f2_hall" and 4.6 < c[0] < 9.4 and 4.45 < c[1] < 5; lv = HOUSE.level(room)          # over the railing of the stairs
            if not ok:
                o = next((q for q, w in HOUSE.rooms.items() if w["x"][0] <= c[0] <= w["x"][1] and w["y"][0] <= c[1] <= w["y"][1] and w["level"] == r["level"]), None)
                if not (room in OPEN_SPACE and o in OPEN_SPACE): say(b, f"stands at ({c[0]:.2f}, {c[1]:.2f}), outside of {room}" + (f", in {o}" if o else ", outside of the house"))
            top = HOUSE.ceiling(room, c[1])
            if b.lo[2] < fl - 0.01 and b.it.asset.split("/")[0] != "shell": say(b, f"goes {1000 * (fl - b.lo[2]):.0f} mm into the floor", b.g.prop and b.small and not b.up and b.lo[2] > fl - 0.02)          # the end of a thread, a corner of something soft
            if b.hi[2] > top + 0.012: say(b, f"goes {1000 * (b.hi[2] - top):.0f} mm into the ceiling", b.hi[2] < top + 0.025)          # walls of tiles go 20 mm in on purpose, against a line of light
            (w, d), base = in_walls(b)
            if d > 0.006 and ok: say(b, f"is {d * 1000:.0f} mm inside of the wall {w}", d < 0.02)
            elif base > 0.004 and room != "garage": say(b, f"cuts {base * 1000:.0f} mm into the skirting board", True)
    child = {b.name: b.it.on for b in B}
    def family_of(a, b):
        for p, q in ((a, b), (b, a)):
            n = p.name
            for _ in range(6):
                n = child.get(n)
                if n == q.name: return True
        return False
    # ---------------------------------------------------------------- what it stands on
    for b in B: b.soft = b.g.soft or bool(re.search("bedding|throw|rug|runner|curtain|towel|garment|cushion|pillow|cloth|blanket|folded|green/|lawn|leaf|traces|scarf|doormat", b.it.asset))
    for b in B:
        o, gap, sunk, into = stand(b, B, fl); b.by = o if o == "floor" or o is None else o.name if gap < 0.006 else None; leaf = all(q.loose for q in b.g.pieces)
        if into is not None and sunk > (0.05 if b.soft or into.soft else 0.007): say(b, f"is sunk {sunk * 1000:.0f} mm into {into.name}", b.soft or into.soft or leaf); continue
        if gap <= 0.006 or not inside: b.by = b.by or "?"; continue
        t = touches(b, B, room); what = o if o == "floor" else o.name if o is not None else "the floor"
        if t is None: b.by = None; say(b, f"hangs in the air, {gap * 1000:.0f} mm over {what}", gap < 0.02 and b.g.prop)
        else: b.by = f"at {t}"; gap < 0.08 and b.g.prop and (b.hi - b.lo).max() > 0.05 and not lies_in(b, t, B) and say(b, f"stands {gap * 1000:.0f} mm over {what} and only touches {t} from the side", True)
    # ---------------------------------------------------------------- two things in one place
    order = sorted(B, key=lambda b: b.lo[0])
    for i, a in enumerate(order):
        for b in order[i + 1:]:
            if b.lo[0] > a.hi[0]: break
            if (a.lo[1:] > b.hi[1:]).any() or (b.lo[1:] > a.hi[1:]).any(): continue
            p, q = (a, b) if len(a.g.pieces) <= len(b.g.pieces) else (b, a); d, n, at = overlap(p, q); soft = a.soft or b.soft
            if d > 0.006 and n > 1 and at: k = p if p.small or not q.small else q; o = q if k is p else p; say(k, f"and {o.name} ({o.it.asset}) are in one place at ({at[0]:.2f}, {at[1]:.2f}, {at[2]:.2f}), {d * 1000:.0f} mm deep", d < 0.012 or soft or family_of(a, b) and d < 0.025)
    # ---------------------------------------------------------------- doors and ways
    if inside:
        for id, (hx, hy), u, d, r, z0, ax, a, c, line in swing_areas(room):
            if z0 != fl: continue
            low = 0.018 if id == "door_front" else 0.012          # air under the leaf (SWEEP and UNDER in blender/shell/openings.py)
            for b in B:
                if "traces" in b.it.asset or b.lo[2] > fl + 2.0 or b.hi[2] < fl + low or b.hi[0] < hx - r or b.lo[0] > hx + r or b.hi[1] < hy - r or b.lo[1] > hy + r: continue
                for k in range(len(b.pts)):
                    if b.plo[k, 2] > fl + 2.0 or b.phi[k, 2] < fl + low: continue
                    P = b.pts[k][:, :2]; e = b.cells(k); P = np.vstack([P, np.stack(e[:2], 1)]) if e is not None else P; V = P - (hx, hy); s, t = V @ np.array(u), V @ np.array(d); m = (s > 0.0) & (t > 0.05) & (np.hypot(s, t) < r - 0.01)
                    if m.any(): say(b, f"stands in the way of {id} when it opens, {100 * (r - np.hypot(s, t)[m].min()):.0f} cm inside of its swing" + (f", {(b.hi[2] - fl) * 1000:.0f} mm high with {low * 1000:.0f} mm of air under the leaf" if b.hi[2] < fl + low + 0.010 else ""), b.hi[2] < fl + low + 0.010 or b.g.prop and b.small and b.g.mass < 2); break
        for id, ax, line, a, c, s, o in HOUSE.doors(room):
            for b in B:
                if b.it.asset.split("/")[0] == "shell" or "traces" in b.it.asset or max((b.hi - b.lo)[:2]) < 0.25: continue
                p, q = b.plo, b.phi; k = (q[:, 1 - ax] > line + 0.1) & (p[:, 1 - ax] < line + 0.55) if s > 0 else (p[:, 1 - ax] < line - 0.1) & (q[:, 1 - ax] > line - 0.55); k &= (q[:, ax] > a + 0.05) & (p[:, ax] < c - 0.05) & (p[:, 2] < fl + 1.9) & (q[:, 2] > fl + 0.035)
                if k.any():
                    u0, u1 = p[k, ax].min(), q[k, ax].max(); left = max(u0 - a, c - u1)
                    if left < min(WAY, c - a - 0.08): say(b, f"stands in front of {id}, only {max(left, 0) * 100:.0f} cm stay free", b.g.prop and b.small or left > 0.62)
        if not quick:
            Q = list(B)
            for g in OPEN_SPACE if room in OPEN_SPACE else (): Q += bodies(g, pycheck.Report(), False)[0] if g != room else []
            F["ways"] = widest(room, Q)
            for a, c, w, at in F["ways"]:
                if w < NARROW.get((room, *sorted((a, c))), WAY) and (at is None or HOUSE.rooms[room]["x"][0] <= at[0] <= HOUSE.rooms[room]["x"][1] and HOUSE.rooms[room]["y"][0] <= at[1] <= HOUSE.rooms[room]["y"][1]): rep.add(layout_file(room), 1, f"the way from {a} to {c} is " + (f"only {w * 100:.0f} cm wide at ({at[0]:.1f}, {at[1]:.1f})" if at else "blocked"))
    # ---------------------------------------------------------------- looks staged
    loose = [b for b in B if b.g.prop and b.small]; F["loose"] = len(loose); G = {}
    for b in loose: G.setdefault(family(b), []).append(b)
    F["straight"] = sum(1 for b in loose if min(turn(b) % 45, 45 - turn(b) % 45) < 0.02 and b.up)
    for n, m in G.items():
        A = {}
        for b in m: A.setdefault((round(turn(b), 2) % 360, b.it.on or ""), []).append(b)
        for (t, _), q in A.items():
            q = [b for b in q if b.up and round_thing(b) is False]; diff = {(round(float(b.lo[0]), 2), round(float(b.lo[1]), 2)) for b in q}
            if len(diff) > 2 and len(q) > 0.4 * len(m): say(q[0], f"and {len(q) - 1} more {n} are all turned to {t:g} degrees: {', '.join(b.name for b in q[1:4])}", True)
        for q in rows(m): say(q[0], f"and {len(q) - 1} more {n} stand in a row with equal gaps of {np.linalg.norm(q[1].M[:2, 3] - q[0].M[:2, 3]) * 100:.1f} cm", True)
        S = {}
        for b in m: S.setdefault(json.dumps(b.it.params, sort_keys=True, default=str), []).append(b)
        for q in S.values():
            if len(q) > 3: F.setdefault("copies", []).append((len(q), n))
    F["empty"] = empty(B, fl) if inside and not quick else []
    F.update(things=len(B), assets=len({b.it.asset for b in B}), tris=sum(b.g.tris for b in B), mats=len({m for b in B for m in b.g.mats}), top=sorted(((sum(b.g.tris for b in B if b.it.asset == a), sum(1 for b in B if b.it.asset == a), a) for a in {b.it.asset for b in B}), reverse=True)[:6])
    f = {}
    for b in B: f.setdefault((b.it.asset, json.dumps(b.it.params, sort_keys=True, default=str)), b.g)
    F["unique"] = sum(g.tris for g in f.values()); F["draws"] = F["mats"] + sum(len(b.g.mats) for b in B if b.g.prop); return B, F
def lies_in(b, name, B):
    """The middle of b is over the thing it touches: it lies in a bowl, a basket, on a fold."""
    c = (b.lo + b.hi) / 2; return any(o.name == name and (o.lo[:2] < c[:2]).all() and (o.hi[:2] > c[:2]).all() for o in B)
def round_thing(b): s = b.g.hi - b.g.lo; return bool(abs(s[0] - s[1]) < 0.02 * max(s[0], 1e-6))
def rows(m):
    """Runs of three and more things on one line with the same gap (1.5 mm)."""
    P = np.array([b.M[:3, 3] for b in m]); out, used = [], set()
    for i in range(len(m)):
        for j in range(len(m)):
            v = P[j] - P[i]; L = float(np.linalg.norm(v))
            if i == j or not 0.02 < L < 1.5 or float(np.linalg.norm(v[:2])) < 0.015: continue          # things on top of each other are a stack
            run = [i, j]
            while True:
                d = np.linalg.norm(P - (P[run[-1]] + v), axis=1); k = int(np.argmin(d))
                if d[k] > 0.0015 or k in run: break
                run.append(k)
            if len(run) > 2 and not set(run) <= used and not any(np.linalg.norm(P[k] - (P[i] - v)) < 0.0015 for k in range(len(m))): used |= set(run); out.append([m[k] for k in run])
    return out
def empty(B, fl):
    """Tables, shelves and other flat tops above 0.1 square metres with nothing on them."""
    out = []
    for b in B:
        if b.g.soft or b.g.prop and b.small or b.it.asset.split("/")[0] in ("shell", "outside"): continue
        for k in range(len(b.pts)):
            q = b.g.pieces[k]; s = b.phi[k] - b.plo[k]
            if q.joint or q.iv is None or not b.up or not fl + 0.25 < b.phi[k, 2] < fl + 1.95 or (q.hi - q.lo)[0] * (q.hi - q.lo)[1] < 0.10 or min((q.hi - q.lo)[:2]) < 0.18: continue
            c = b.cells(k)
            if c is None: continue
            X, Y, iv = c; z = np.nanmax(iv[:, :, 1], axis=1); t = np.median(z); flat = np.abs(z - t) < 0.002
            if flat.mean() < 0.75 or t < fl + 0.25 or re.search("chair|stool|sofa|bench|bed|tub|toilet|lamp|fan|hood|range|oven|fridge|shower|basket|dishwasher|washer|dryer", b.it.asset): continue
            X, Y = X[flat], Y[flat]; cover = np.zeros(len(X), bool); shut = np.zeros(len(X), bool)
            for o, K in near(b, B, np.array([X.min(), Y.min(), t - 0.01]), np.array([X.max(), Y.max(), t + 0.1]), 0.0):
                cover |= ((X > o.lo[0] - 0.01) & (X < o.hi[0] + 0.01) & (Y > o.lo[1] - 0.01) & (Y < o.hi[1] + 0.01)) & (o.lo[2] < t + 0.05)
            for j in range(len(b.pts)):
                if j != k and b.phi[j, 2] > t + 0.002 and b.plo[j, 2] < t + 0.12: v = b.solid(j, X, Y, t); shut |= ((v[:, :, 1] > t + 0.002) & (v[:, :, 0] < t + 0.12)).any(1)
            if not cover.any() and shut.mean() < 0.4: out.append((float(len(X)) / max(iv.shape[0], 1) * (q.hi - q.lo)[0] * (q.hi - q.lo)[1], b, float(t), (q.hi - q.lo)[:2]))
    return sorted(out, key=lambda e: -e[0])
def layout_file(room): f = f"{BL}/layout/{room}.py"; return f if os.path.exists(f) else f"{BL}/layout/{room}_parts"

def main():
    gc.disable(); pycheck.quiet(); a = sys.argv[1:]; opt = {x for x in a if x.startswith("--")}; words = [x for x in a if not x.startswith("--")]
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if "--help" in opt or "-h" in a: print(__doc__); return 0
    FRESH[0] = "--fresh" in opt
    if np is None: print("This Python has no numpy: only what pycheck.py says about the layouts can be checked."); return 2
    every = sorted({x[:-6] if x.endswith("_parts") else x[:-3] for x in os.listdir(BL + "/layout") if x.endswith(("_parts", ".py")) and not x.startswith("_")}); rooms = []
    for w in words:
        w = os.path.basename(w.replace("\\", "/").rstrip("/")).replace("_parts", "").replace(".py", ""); hit = [r for r in every if r == w] or [r for r in every if w in r]
        if not hit: print(f"there is no layout {w!r}{pycheck.like(w, every)}")
        rooms += [r for r in hit if r not in rooms]
    if words and not rooms: return 2
    if len(rooms or every) > 1:                                 # every room in a process of its own, one after the other: nothing adds up in memory
        out = []; bad = 0
        for r in rooms or every:
            q = subprocess.run([sys.executable, norm(__file__), r, *sorted(opt)], capture_output=True, text=True, encoding="utf-8", errors="replace"); print(q.stdout, end="", flush=True); out.append(q.stdout); bad += q.returncode == 1
            if q.returncode not in (0, 1): print(f"   {r}: the checker itself stopped: {q.stderr.strip()[-600:]}")
        t = "".join(out); n, l, k, m = [sum(float(v) for v in re.findall(x, t)) for x in (r"(?m)^   (\d+) things \(", r"(\d+) small loose", r"about (\d+) k tri", r"(?m)^   (\d+) mistakes")]; print(f"\n{n:.0f} things, {l:.0f} loose, about {k / 1000:.2f} million triangles in {len(out)} rooms, {m:.0f} mistakes in {bad} rooms"); return 1 if bad else 0
    bad = 0
    for r in rooms or every:
        t = time.time(); rep = pycheck.REP = pycheck.Report(); B, F = examine(r, rep, "--quick" in opt); print(f"\n== {r}")
        if B and "--short" not in opt:
            print(f"   {F['things']} things ({F['loose']} small loose ones, {F['assets']} different assets), about {F['tris'] / 1000:.0f} k triangles ({F['unique'] / 1000:.0f} k without copies), {F['mats']} materials, at most {F['draws']} draw calls")
            print("   most triangles: " + ", ".join(f"{a} {n} x = {t_ / 1000:.0f} k" for t_, n, a in F["top"]))
            if F["loose"] > 7: print(f"   turned exactly to a multiple of 45 degrees: {F['straight']} of {F['loose']} loose things" + (" (looks staged)" if F["straight"] > 0.35 * F["loose"] else ""))
            for a, c, w, at in sorted(F.get("ways", []), key=lambda q: q[2])[:3]: print(f"   way {a} to {c}: narrowest {w * 100:.0f} cm" + (f" at ({at[0]:.1f}, {at[1]:.1f})" if at else ""))
            if F.get("copies"): print("   more than three times exactly the same thing: " + ", ".join(f"{n} {k} x" for k, n in sorted(F["copies"], reverse=True)[:12]) + (f" and {len(F['copies']) - 12} more" if len(F["copies"]) > 12 else ""))
            for A, b, z, s in F["empty"][:8]: print(f"   empty: {b.name} ({b.it.asset}), top of {s[0]:.2f} x {s[1]:.2f} m at {z:.2f} m")
        for why in sorted({m[2] for m in F["missing"]}): q = [m for m in F["missing"] if m[2] == why]; print(f"   without a size: {len(q)} things, {why[:140]}: " + ", ".join(f"{n} ({a})" for n, a, _ in q[:4]) + (" ..." if len(q) > 4 else ""))
        if "--list" in opt:
            for b in B: s = b.hi - b.lo; print(f"   {b.name:34s} {b.it.asset:28s} at ({b.M[0, 3]:.3f}, {b.M[1, 3]:.3f}, {b.M[2, 3]:.4f}) turn {turn(b):5.1f}  size {s[0]:.3f} x {s[1]:.3f} x {s[2]:.3f}  on {b.by}")
        n, notes = rep.show("--all" in opt); sys.stdout.flush(); bad += n; print(f"   {n} mistakes, {notes} notes" + (" (--all)" if notes and "--all" not in opt else "") + f", {time.time() - t:.0f} s, {pycheck.memory(True):.0f} MB")
    return 1 if bad else 0
if __name__ == "__main__": sys.exit(main())
