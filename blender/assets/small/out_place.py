"""Where things rest outside: heights and slopes for the three layouts small_out.py (cook/lanes/D/outside_small.md). Plain Python, no bpy. All numbers come from blender/assets/outside/site_common.py.

p = Out(ctx, "yd"): p.put(asset, surface, x, y, yaw, id, seed, dz, **params) lays a thing on the drive, the walk, the patio, the lawn ... and turns it with the slope.
Surfaces: drive, path (front walk), patio, lawn (the plane a body rests on), turf (the visible, slightly uneven ground: for what is fixed), side (sidewalk), strip, gutter, road, mulch (top of a bed), deck (porch).
size_: scale of the whole thing. dz: pictures on concrete 0.0038 (the stains reach 0.0032). Nothing is placed twice with one id: a clash stops the layout."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); _P = os.path.normpath(os.path.join(HERE, "..", "outside"))
if _P not in sys.path: sys.path.insert(0, _P)
import site_common as S                                       # noqa: E402

INK = 0.0038                                                  # chalk and paint over concrete
CURB = -0.755                                                 # top of the curb
def _d(y): return abs(y - S.MID)
def _gutter(y): d = _d(y); return -0.895 + 0.020 * min(1.0, max(0.0, (4.35 - d) / 0.45))          # pan: lowest at the curb (4.35 from the middle), 2 cm higher at the asphalt
SURF = {"drive": lambda x, y: float(S.drive_z(x, y)), "path": lambda x, y: float(S.path_z(x, y)), "patio": lambda x, y: S.PATIO_Z, "deck": lambda x, y: -0.02, "lawn": lambda x, y: float(S.ground(x, y)), "turf": lambda x, y: float(S.ground(x, y) + S.uneven(x, y)), "mulch": lambda x, y: float(S.ground(x, y)) + 0.045,
        "side": lambda x, y: float(S.walk_z(_d(y))), "strip": lambda x, y: float(S.strip_z(_d(y))), "gutter": lambda x, y: _gutter(y), "road": lambda x, y: float(S.road_z(_d(y)))}

def height(surface, x, y): return SURF[surface](x, y)
def tilt(surface, x, y, yaw=0.0, e=0.06):
    """(rx, ry, rz) in degrees for blender (first X, then Y, then Z), so that the Z axis of the thing stands on the slope."""
    f = SURF[surface]; nx, ny = -(f(x + e, y) - f(x - e, y)) / (2 * e), -(f(x, y + e) - f(x, y - e)) / (2 * e); l = math.sqrt(nx * nx + ny * ny + 1); nx, ny, nz = nx / l, ny / l, 1 / l; a = math.radians(yaw); u, v = nx * math.cos(a) + ny * math.sin(a), -nx * math.sin(a) + ny * math.cos(a)
    return (round(math.degrees(-math.asin(v)), 3), round(math.degrees(math.atan2(u, nz)), 3), yaw)

class Out:
    def __init__(self, ctx, key): self.ctx, self.key = ctx, key
    def put(self, asset, surface, x, y, yaw, id, seed=0, dz=0.0, flat=False, size_=None, **p):
        """flat: stands plumb although the ground slopes (posts, things stuck into the soil)."""
        a = asset if "/" in asset else "small/" + asset; z = height(surface, x, y) + dz; r = yaw if flat or surface in ("patio", "deck") else tilt(surface, x, y, yaw); return self.ctx.place(a, at=(round(x, 4), round(y, 4), round(z, 4)), rot=r, id=f"{self.key}_{id}", params=p, seed=seed, scale=size_)
    def at(self, asset, x, y, z, rot, id, seed=0, size_=None, **p):
        """Free place: on something, on a wall, in the air."""
        return self.ctx.place(asset if "/" in asset else "small/" + asset, at=(round(x, 4), round(y, 4), round(z, 4)), rot=rot, id=f"{self.key}_{id}", params=p, seed=seed, scale=size_)

def above(surface, x, y, h):
    """Point h above the slope, measured along its normal: (x, y, z)."""
    rx, ry, _ = tilt(surface, x, y); a, b = math.radians(rx), math.radians(ry); n = (math.sin(b) * math.cos(a), -math.sin(a), math.cos(b) * math.cos(a)); z = height(surface, x, y); return x + n[0] * h, y + n[1] * h, z + n[2] * h
def turn(yaw, x, y): c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); return x * c - y * s, x * s + y * c

def joints(x, y, yaw, w, ys):
    """Expansion joints of the drive (lines y = ys) in the frame of a picture w wide: heights at its left and right border, for out_chalk draw."""
    a = math.radians(yaw); return [[round((v - y - math.sin(a) * s * w / 2) / math.cos(a), 4) for s in (-1, 1)] for v in ys]
