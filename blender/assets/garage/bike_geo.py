"""Numbers of the three bikes and how they stand. Pure Python (no bpy): bike.py builds from it, blender/layout/garage.py takes the poses. python blender/assets/garage/bike_geo.py prints them.
Side view coordinates: f forward, z up, metres; f = 0 is the middle of the wheelbase. In the asset forward is -Y, the left side is +X."""
import math
K = {
    # wheel radius, tyre radius, wheelbase, bottom bracket, chain stay, rake, head tube, seat (height of the top), crank, half width of the bar, rise of the bar, spokes, lean on the stand (degrees)
    "theo": {"R": 0.250, "t": 0.0240, "wb": 0.920, "bb": 0.262, "cs": 0.360, "rake": 0.035, "head": 0.095, "seat": 0.665, "crank": 0.127, "bar": 0.275, "rise": 0.070, "spokes": 20, "lean": 9.0, "ha": 69.0, "sa": 71.0, "stem": (0.060, 0.045)},
    "nora": {"R": 0.300, "t": 0.0240, "wb": 0.985, "bb": 0.278, "cs": 0.405, "rake": 0.040, "head": 0.105, "seat": 0.775, "crank": 0.150, "bar": 0.295, "rise": 0.045, "spokes": 28, "lean": 9.0, "ha": 70.0, "sa": 72.0, "stem": (0.055, 0.060)},
    "jess": {"R": 0.345, "t": 0.0190, "wb": 1.085, "bb": 0.290, "cs": 0.450, "rake": 0.050, "head": 0.150, "seat": 0.935, "crank": 0.170, "bar": 0.290, "rise": 0.090, "spokes": 32, "lean": 8.0, "ha": 69.0, "sa": 70.0, "stem": (0.080, 0.055)},
}
GRIP_R, FOOT_R, FOOT_X = 0.0160, 0.009, 0.150            # handle grip, foot of the kickstand and how far it stands out

def geo(kind):
    """Points of the frame, all (f, z)."""
    p = dict(K[kind]); R, wb = p["R"], p["wb"]; a, s = math.radians(p["ha"]), math.radians(p["sa"]); p["rear"], p["front"] = (-wb / 2, R), (wb / 2, R)
    p["u"], p["n"] = (-math.cos(a), math.sin(a)), (math.sin(a), math.cos(a))                                            # steering axis (up), square to it (forward)
    A = (p["front"][0] - p["n"][0] * p["rake"], p["front"][1] - p["n"][1] * p["rake"]); L = R + 0.050; p["drop"] = L       # drop: lower head bearing to the axle, along the axis
    p["low"] = (A[0] + p["u"][0] * L, A[1] + p["u"][1] * L); p["high"] = (p["low"][0] + p["u"][0] * p["head"], p["low"][1] + p["u"][1] * p["head"])
    p["bbp"] = (-wb / 2 + math.sqrt(p["cs"] ** 2 - (p["bb"] - R) ** 2), p["bb"]); p["st"] = (-math.cos(s), math.sin(s))   # bottom bracket, direction of the seat tube
    n = (p["seat"] - 0.075 - p["bb"]) / p["st"][1]; p["post"] = (p["bbp"][0] + p["st"][0] * n, p["seat"] - 0.075); p["saddle"] = (p["post"][0] - 0.005, p["seat"])          # clamp of the post, middle of the saddle top
    up, fw = p["head"] + p["stem"][0] + p["rise"], p["stem"][1] - 0.035                                                     # grips: along the axis, forward of it (they sweep back 35 mm)
    p["grip_fork"] = (fw, up); p["grip"] = (p["low"][0] + p["u"][0] * up + p["n"][0] * fw, p["low"][1] + p["u"][1] * up + p["n"][1] * fw); return p

def stand_pose(kind):
    """On the kickstand: (rot about Y, lift). The bike leans to its left. Place with rot=(0, lean, yaw), at z = floor + lift."""
    p = K[kind]; return p["lean"], 0.0006 + p["t"] * (1 - math.cos(math.radians(p["lean"])))

def foot(kind):
    """Middle of the ball at the end of the stand, (x, z) in the upright frame, so that it touches the floor when the bike leans."""
    a = math.radians(K[kind]["lean"]); return FOOT_X, (FOOT_R + FOOT_X * math.sin(a)) / math.cos(a)

def turned_pose(kind):
    """Upside down on saddle and grips: rot = (pitch, 180, yaw) and the height of the origin above the floor."""
    p = geo(kind); L = 0.255 if kind == "jess" else 0.225; yg, zg = -p["grip"][0], p["grip"][1]; a = 0.0
    top = [(L * (0.52 - i / 12) - p["saddle"][0], p["saddle"][1] - 0.028 * (i / 12 - 0.5) ** 2) for i in range(1, 12)]          # ridge of the saddle as bike.py draws it: turned over it stands on its raised tail, not on its middle
    for _ in range(40): ys, zs = max(top, key=lambda q: q[1] * math.cos(a) + q[0] * math.sin(a)); a += ((zg * math.cos(a) + yg * math.sin(a) + GRIP_R) - (zs * math.cos(a) + ys * math.sin(a))) / (ys - yg)          # until both contacts are level
    return math.degrees(a), zs * math.cos(a) + ys * math.sin(a) + 0.0006

if __name__ == "__main__":
    for k in K:
        p = geo(k); print(k, "low", [round(v, 3) for v in p["low"]], "high", [round(v, 3) for v in p["high"]], "bb", [round(v, 3) for v in p["bbp"]], "post", [round(v, 3) for v in p["post"]], "grip", [round(v, 3) for v in p["grip"]], "stand", [round(v, 4) for v in stand_pose(k)], "foot", [round(v, 4) for v in foot(k)], "turned", [round(v, 4) for v in turned_pose(k)], "toe gap", round(p["front"][0] - p["R"] - p["bbp"][0] - p["crank"], 3))
