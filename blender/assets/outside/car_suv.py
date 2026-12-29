"""The family car: Brenner Vale 2021, slate blue, plate GHT 4182. Doors, tailgate, hood, windows, seats, lights: everything moves (behaviour car.js, parts by name in "part").
Outside from cars_common / carbody_common / carfit_common, inside written here. Frame: front -Y, driver at +X, origin on the ground in the middle; 4.83 m long, 1.88 wide, 2.02 with folded mirrors, 1.70 high.
right_max: how far the doors on the right open (in the garage the wall is 80 cm away)."""
import math, os, sys
import hl
_d = os.path.join(hl.ROOT, "blender/assets/cars")
if _d not in sys.path: sys.path.append(_d)
import numpy as np                                                       # noqa: E402
import cars_common as cc                                                 # noqa: E402
from cars_common import Body, line, offset, panel, strip, ring_wall, rail, loft, cap, box, cyl, ball, lathe, tube, sweep, prism, picture, sticker, smooth, unit, rounded, arc, fill, steps, p_normal, sstep, RAD      # noqa: E402
from carbody_common import Shell                                         # noqa: E402
import carfit_common as fit                                              # noqa: E402
import suv_cabin_common as cab                                           # noqa: E402
from suv_cabin_common import Part, mark                                        # noqa: E402

META = {"id": "car_suv", "size": [2.02, 4.84, 1.72], "room": "garage", "names": ["car"]}
PAINT, GLASS, DARK = "cars_paint_slate", "cars_glass", "cars_glass_dark"
FLOOR, SEAT, CARGO = 0.335, 0.665, 0.735                                 # carpet, top of the seats, cargo floor
WHEEL = (0.37, -0.475, 0.965); COL = 25.0                                # middle of the steering wheel, column 25 degrees above level
CABIN = 2                                                                # edition of the inside: the page of today draws this one out of build/car (app/car.py) as long as the car in the room is older
IN = 0.115                                                               # depth of the inner edge of a door opening behind the skin

class Suv:
    def __init__(self, ctx, right_max=38, dirt=True):
        self.ctx, self.right_max, self.dirt = ctx, right_max, dirt; self.b = Body(); self.sh = Shell(self.b, PAINT); self.parts = []; self.main = Part("car_body", seed=1); self.cols = []
    # -- bookkeeping: every moving thing is a Part with its metadata
    def part(self, name, at=(0, 0, 0), hs=None, parent=None, group=None, side=1, rot=(0, 0, 0), pose=0.0):
        p = Part(name, at, side, rot, seed=len(self.parts) + 2, pose=pose); self.parts.append((p, parent, hs, group)); return p
    def col(self, size, at, rot=(0, 0, 0), part=None, side=0):
        for s in ((1, -1) if side == 0 else (side,)): self.cols.append((size, (at[0] * s, at[1], at[2]), (rot[0], rot[1] * s, rot[2] * s), part))
    def build(self):
        ctx = self.ctx; root = ctx.root("car_suv"); ctx.hs(root, {"behavior": "car", "name": "car", "cabin": CABIN}); self.main.obj(ctx, root); ob = {}
        for p, parent, hs, group in self.parts: ob[p] = p.obj(ctx, ob[parent] if parent else root, parent, hs, group)
        for size, at, rot, part in self.cols:
            if part is None: ctx.col(root, size, at, rot)
            else: R, a = part.frame(); ctx.col(ob[part], size, tuple((np.array(at) - a) @ R), rot)
        return root

    # ------------------------------------------------------------------ outside that does not move
    def outside(self):
        p, sh, b, D = self.main, self.sh, self.b, self.sh.D; f = self.flap = rounded([(1.525, 0.862), (1.685, 0.866), (1.683, 1.012), (1.527, 1.008)], 0.030, 6)
        with p.both():
            for k in ("fender", "cant", "bumper_f", "skirt_f", "bumper_r", "skirt_r", "trim_side", "cowl", "roof", "windscreen"): getattr(sh, k)(p)
            sh.quarter_glass(p, DARK); fit.grille(sh, p); fit.rail_roof(sh, p, -0.06, 1.72, 0.590); fit.well(sh, p, 0); fit.well(sh, p, 1, 0.64)
            for (t, c) in ((D["k_r"], 0.012), ): rail(p, b.A, b.A.inv(t)[1:-1:2], c, 0.0012, "k:rubber", r=0.0005)          # black strip in the roof seam
        with p.only(1): sh.quarter(p, holes=[line(("g", f), hole=True, step=0.2)])
        with p.only(-1): sh.quarter(p)
        fit.fin(sh, p, "k:gloss"); fit.underside(sh, p); fit.exhaust(p, 2.37); fit.plate(p, "plate_suv", (0.0, float(b.tail_(0.628)) + 0.006, 0.628), (0, 0, 180))
        for x in (0.12, -0.12): box(p, (0.034, 0.030, 0.014), (x, float(b.tail_(0.712)) - 0.004, 0.722), "k:plastic", 0.003); 
        with p.both():                                                    # reflectors low in the rear bumper
            q = np.stack([np.linspace(2.36, 2.52, 5), np.full(5, 0.452)], 1); rail(p, b.R, q, 0.030, 0.003, "k:red", r=0.001)
        # wheels: rears do not turn, fronts follow the steering wheel (tyre pressed flat on the floor)
        for s in (1, -1):
            for i, nm in ((0, "wheel_f" + "lr"[s < 0]), (1, None)):
                w = self.part(nm, (0.812, b.axles[0], b.hub), {"joint": "hinge", "axis": "z", "min": -28, "max": 28, "name": "front wheel", "feel": "generic", "driven": True, "latch": False, "part": nm}, side=s) if nm else p; self.wheel(w, i, s)
        self.lamps(); self.dirt_on() if self.dirt else None
    def wheel(self, w, i, s):
        with w.only(s), w.fr((0.812, self.b.axles[i], self.b.hub)):
            fit.tyre(w, flat=self.b.hub); fit.brake(w, 0.150 if i == 0 else 0.140, 0.020, a=20 if i else 160)
            with w.fr((0, 0, 0), ((23, -31, 58, 7)[i * 2 + (s < 0)], 0, 0)): fit.rim(w, style="twin5", off=0.0); cyl(w, 0.004, 0.030, (0.088, 0, 0.198), "k:rubber", "x", 6)
    def lamps(self):
        sh = self.sh; L = self.lampgroup = {}
        for k, name in (("low", "low beam"), ("drl", "day lights"), ("tail", "tail lights"), ("brake", "brake lights"), ("rev", "reverse lights"), ("turn_l", "left signal"), ("turn_r", "right signal")): L[k] = self.part("lamp_" + k, (0, 0, 0), {"part": "lamp_" + k}, group="car_suv_" + k)
        both = [L[k].both() for k in ("low", "drl", "tail", "brake", "rev")]; [w.__enter__() for w in both]
        for s, t in ((1, L["turn_l"]), (-1, L["turn_r"])):
            on = [self.main.only(s), *[L[k].only(s) for k in ("low", "drl", "tail", "brake", "rev")], t.only(s)]; [w.__enter__() for w in on]
            fit.headlamp(sh, self.main, L["low"], L["drl"], t); fit.taillamp(sh, self.main, L["tail"], L["brake"], t, L["rev"]); [w.__exit__() for w in reversed(on)]
        [w.__exit__() for w in reversed(both)]
    def dirt_on(self):
        """A week on the road: film low on the sides, bugs on the nose, dried sprinkler drops, one parking scuff."""
        b, p = self.b, self.main; F, S, T, R = b.F, b.S, b.T, b.R
        with p.only(1): sticker(p, F, tuple(F.x((0.20, 0.590))), 0.30, 0.13, "%bugs_a", 4); sticker(p, F, (-2.36, 0.72), 0.34, 0.14, "%bugs_b", -8); sticker(p, S, (1.90, 0.66), 0.32, 0.17, "%dust_arch", 0, n=(4, 3))
        with p.only(-1): sticker(p, F, (-2.52, 0.70), 0.40, 0.17, "%bugs_a", 171); sticker(p, S, (1.92, 0.65), 0.30, 0.17, "%dust_arch", 0, n=(4, 3)); sticker(p, F, (-2.18, 0.50), 0.19, 0.055, "%scuff", 3)
        sticker(p, T, (0.02, -0.60), 1.22, 0.55, "%film_glass", 0, 0.0012, (8, 5)); sticker(p, T, (0.24, -0.52), 0.52, 0.26, "%bugs_glass", 12, 0.0016); sticker(p, T, (-0.30, 0.60), 0.62, 0.37, "%drops", 20, n=(5, 4))

    # ------------------------------------------------------------------ door openings
    def opening(self, k):
        """Painted frame behind a door: wall behind the gap, a step that carries the rubber seal, the inner edge."""
        p, S = self.main, self.b.S; _, L = self.sh.outline("door_" + k, "b"); A = offset(L, -cc.GAP, "g"); B = offset(L, 0.028, "gb"); ring_wall(p, S, A, 0.012, A, 0.050, PAINT, "in", keep="g"); ring_wall(p, S, A, 0.050, B, 0.056, PAINT, "up"); ring_wall(p, S, B, 0.056, B, 0.075, "k:rubber", "in"); ring_wall(p, S, B, 0.075, B, IN, "k:trim_dark", "in")
        q = offset(L, 0.022, "gb").q; keep = np.r_[0:len(q)]; P = S.pos(q[keep], 0.047); tube(p, P, 0.0065, "k:rubber", 6, closed=True); return B
    def openings(self):
        p, S, D = self.main, self.b.S, self.sh.D
        with p.both():
            self.opening("f"); q = self.opening("r").q; q = q[(q[:, 0] > 0.80) & (q[:, 1] < 0.90) & (q[:, 1] > 0.40)]; q = q[np.argsort(q[:, 1])]; C = S.pos(q, IN - 0.002); E = C.copy(); E[:, 0] = 0.660; strip(p, C, E, "k:trim_dark", (0, -1, 0.7), closed=False); lb = D["lb"]; q = S.inv(lb); A, B = S.pos(q + [-0.030, 0], IN), S.pos(q + [0.030, 0], IN); lo = q[:, 1] < 1.02; i = int(lo.sum()); strip(p, A[:i + 1], B[:i + 1], "k:trim_dark", (-1, 0, 0), closed=False); strip(p, A[i:], B[i:], "c:cloth", (-1, 0, 0), closed=False)
            box(p, (0.048, 0.93, 0.006), (0.818, -0.36, 0.4065), "k:satin", 0.002); box(p, (0.048, 0.44, 0.006), (0.818, 0.50, 0.4065), "k:satin", 0.002)          # scuff plates
            for y, z in ((0.208, 0.93), (1.140, 0.93)): O = S.pos(np.array([[y, z]]), 0.050)[0]; box(p, (0.012, 0.030, 0.060), O + [0.004, 0.012, 0], "k:steel", 0.003); tube(p, [O + [0.010, 0.004, 0.018], O + [0.030, 0.004, 0.018], O + [0.030, 0.004, -0.018], O + [0.010, 0.004, -0.018]], 0.0045, "k:steel", 6)      # strikers
    def door(self, k, s):
        """k: "f" | "r", s: +1 left, -1 right."""
        sh, S = self.sh, self.b.S; f = k == "f"; y0 = -0.910 if f else 0.255; mx = (66 if f else 68) if s > 0 else min(self.right_max, 66); nm = f"{'driver' if s > 0 else 'front passenger'} door" if f else f"rear {'left' if s > 0 else 'right'} door"; tag = f"door_{k}{'l' if s > 0 else 'r'}"
        d = self.part(tag, (0.880, y0, 0.70), {"joint": "hinge", "axis": "-z" if s > 0 else "z", "min": 0, "max": mx, "name": nm, "feel": "generic", "mass": 30 if f else 24, "friction": 5, "damping": 9, "hold": 62, "hand": 110, "stop": 0.05, "curve": [[0, -14], [3, -4], [16, 0], [33, 5], [37, 0], [41, -5], [58, 5], [64, 0], [70, -8]], "part": tag}, side=s)
        L0 = sh.door(d, k, glass=False, gp=Part("none")); W = sh.window(k); H = line(("g", W), hole=True, step=0.08); lap = lambda i: offset(L0, i)
        ring_wall(d, S, lap(0.002), 0.014, lap(0.012), 0.018, PAINT, "down"); ring_wall(d, S, lap(0.012), 0.018, lap(0.012), 0.044, PAINT, "out"); ring_wall(d, S, lap(0.012), 0.044, lap(0.022), 0.0457, PAINT, "down"); ring_wall(d, S, lap(0.022), 0.0457, lap(0.036), 0.048, "k:rubber", "down"); I = lap(0.036); lo, up = sh.halves(I)
        ring_wall(d, S, up, 0.048, up, 0.060, "k:plastic", "out", keep="g"); panel(d, S, up, "c:soft", [H], step=(0.12, 0.05), lift=-0.060, inside=True); ring_wall(d, S, H, 0.002, H, 0.060, "k:rubber", "out"); wq = line(("g", W), step=0.06).q; rail(d, S, wq, 0.010, 0.0015, "k:rubber", closed=True, r=0.0006)
        ring_wall(d, S, lo, 0.048, lo, 0.085, "k:trim_dark", "out", keep="g"); cab.door_trim(self, d, lo, S, f, s, sh.sill); e = [q for q in lo.q if abs(q[1] - sh.sill(q[0]) + 0.024) < 0.003]; ys = np.linspace(min(q[0] for q in e), max(q[0] for q in e), 9); z = sh.sill(ys) - 0.024; q = np.stack([ys, z], 1); strip(d, S.pos(q, 0.085), S.pos(q, 0.060), "c:lea_dark", (0, 0, 1), closed=False); strip(d, S.pos(q, 0.060) + [0, 0, -0.002], S.pos(q, 0.012) + [0, 0, -0.002], "k:rubber", (0, 0, 1), closed=False)
        y9 = np.linspace(q[1, 0], q[-2, 0], 19); tube(d, S.pos(np.stack([y9, sh.sill(y9) - 0.024], 1), 0.087) - [0, 0, 0.007], 0.0145, "c:lea_dark", 12)          # soft roll along the window
        # what one touches: arm rest with the pull, inner handle, pocket, speaker
        P = lambda y, z, dep=0.085: S.pos(np.array([[y, z]]), dep)[0]; ya, yb = (-0.62, 0.02) if f else (0.40, 0.88); ym = (ya + yb) / 2; x = P(ym, 0.74)[0]
        cab.armrest(self, d, P, ya, yb, lambda t: 0.790 - 0.045 * t ** 2 + 0.03 * (1 - t), f, s)
        box(d, (0.032, 0.140, 0.006), (x - 0.030, ym + 0.13, 0.7845 if f else 0.780), "k:gap", 0.003, (-4, 0, 0)); box(d, (0.036, 0.146, 0.003), (x - 0.030, ym + 0.13, 0.7838 if f else 0.7793), "k:satin", 0.0014, (-4, 0, 0))
        y = ya - 0.02 if f else ya + 0.01; O = P(y, 0.905); box(d, (0.012, 0.115, 0.050), O + [-0.003, 0, 0], "c:brushed", 0.006, seg=3, rc=0.012); box(d, (0.010, 0.095, 0.034), O + [-0.0085, 0, 0], "k:gap", 0.004, seg=2, rc=0.010); mark(d, "lockrow", 0.036, O + [-0.0068 - (0.004 if f else 0.004), -0.008 if f else 0, -0.036], (0, 0, -90)) if f else None
        ih = self.part(f"handle_in_{tag[-2:]}", tuple(O + [-0.012, -0.034, 0]), {"joint": "hinge", "axis": "-z" if s > 0 else "z", "min": 0, "max": 32, "name": "inner door handle", "feel": "lever_handle", "part": f"handle_in_{tag[-2:]}"}, d, side=s); box(ih, (0.0070, 0.080, 0.0215), O + [-0.0155, 0.004, 0], "c:brushed", 0.0032, seg=3)
        O3 = P(ya - 0.09 if f else ya + 0.05, 0.530); lathe(d, [(0.0, -0.0105), (0.040, -0.0095), (0.0655, -0.0065)], O3, "c:mesh", "x", 30); lathe(d, [(0.0655, -0.0065), (0.0670, -0.0088), (0.0700, -0.0088), (0.0720, -0.0050), (0.0720, 0.0060)], O3, "c:brushed", "x", 36); w0, w1 = (-0.72, -0.10) if f else (0.42, 0.80); R = []
        for yy in np.linspace(w0, w1, 7): t = (yy - w0) / (w1 - w0); w = 0.050 * min(1, 6 * min(t, 1 - t) + 0.15); xx = P(yy, 0.50)[0]; R.append([(xx + 0.004, yy, 0.430), (xx - w * 0.7, yy, 0.432), (xx - w, yy, 0.450), (xx - w * 1.05, yy, 0.560), (xx - w * 0.9, yy, 0.566), (xx - w * 0.82, yy, 0.560), (xx - w * 0.75, yy, 0.455), (xx + 0.004, yy, 0.452)])
        loft(d, np.array(R), "c:soft", caps=(True, True))
        fit.handle(sh, d, *((-0.055, 0.135) if f else (0.86, 1.045)), 0.958, PAINT, 0.03); O = P(0.150 if f else 1.075, 0.930, 0.040); box(d, (0.030, 0.016, 0.085), O + [-0.004, 0, 0], "k:steel", 0.002)
        if f and s > 0: cyl(d, 0.0055, 0.004, S.pos(np.array([[0.158, 0.966]]))[0] + [-0.001, 0, 0], "k:satin", "x", 12)
        g = self.glass_part(d, k, s, W); self.col((0.080, 1.02 if f else 0.72, 0.66), (0.862, -0.36 if f else 0.62, 0.715), part=d, side=s)
        # switches
        if f:
            yy = -0.47; O = np.array([P(yy, 0.74)[0] - 0.036, yy, 0.0]); g = 0.030 if s < 0 else 0.128; box(d, (0.052, g, 0.012), O + [0, 0.0 if s > 0 else 0.0, 0.8135], "k:gloss", 0.0045, (-1.4, 0, 0), seg=3, rc=0.010)
            if s > 0:                                                     # all four windows, lock and mirrors
                for dx in (0.012, -0.016): box(d, (0.018, 0.024, 0.008), O + [dx, 0.008, 0.8225], "k:button", 0.0022); box(d, (0.0016, 0.018, 0.003), O + [dx - 0.007, 0.008, 0.8263], "k:white", 0.0005, seg=1)
                box(d, (0.040, 0.018, 0.0050), O + [-0.002, -0.0205, 0.8220], "k:button", 0.0018); mark(d, "lockrow", 0.036, O + [-0.002, -0.0205, 0.82456], (-90, 0, 180), 0.0144); lathe(d, [(0.0, 0.0085), (0.0070, 0.0085), (0.0085, 0.0070), (0.0092, 0.0)], O + [-0.002, -0.0440, 0.8200], "k:satin", "z", 28, crease=12); box(d, (0.0014, 0.0060, 0.0008), O + [-0.002, -0.0480, 0.8286], "k:gap", 0.0002, seg=1)
        for i, (dy, dx) in enumerate(((0, 0),) if not (f and s > 0) else ((0.038, 0.012), (0.038, -0.016))):
            yy = -0.47 + dy if f else 0.50; O = np.array([P(yy, 0.74)[0] - 0.036 + dx, yy, 0.8215 if f else 0.8165]); nm2 = ("window switch" if i == 0 else "window switch, right side") if f and s > 0 else "window switch"; part = f"win_{'fl' if i == 0 else 'fr'}" if f and s > 0 else f"win_{tag[-2:]}b" if f else f"win_{tag[-2:]}"
            sw = self.part(part, tuple(O), {"joint": "toggle", "axis": "y", "min": -7, "max": 7, "name": nm2, "feel": "switch", "part": part}, d, side=s); box(sw, (0.018, 0.024, 0.008), O + [0, 0, 0.001], "k:button", 0.0022); box(sw, (0.0016, 0.018, 0.003), O + [-0.007, 0, 0.0048], "k:white", 0.0005, seg=1)
        if self.dirt: sticker(d, S, (-0.36, 0.470) if f else (0.50, 0.465), 0.92 if f else 0.60, 0.17, "%dust_low", 0, n=(6, 3)); sticker(d, S, (0.065, 0.900) if f and s > 0 else (0.985, 0.905), 0.10, 0.075, "%fingers", -8, n=(2, 2)) if s > 0 else None
        if f: self.mirror(d, s)
        return d
    def glass_part(self, d, k, s, W):
        """Side window. Real panes are cut from a barrel: it turns about an axis 1.35 m inside of the car, so it goes down between skin and trim."""
        S = self.b.S; f = k == "f"; ym = -0.20 if f else 0.70; zb, zt = float(self.sh.sill(ym)), max(q[1] for q in W); M = S.pos(np.array([[ym, (zb + zt) / 2]]), 0.006)[0]; n = self.b.normal(M[None])[0]; n = unit(np.array([n[0], 0, n[2]])); r = 1.35; C = M - n * r; down = 1.0 if f else 0.66; tag = f"glass_{k}{'l' if s > 0 else 'r'}"
        g = self.part(tag, tuple(C), {"joint": "hinge", "axis": "y" if s > 0 else "-y", "min": 0, "max": round(math.degrees((zt - zb) * down / r), 1), "name": "window", "feel": "generic", "gravity": False, "mass": 4, "friction": 30, "damping": 60, "latch": False, "driven": True, "part": tag}, d, side=s); self.sh.pane(g, W, GLASS if f else DARK); return g
    def mirror(self, d, s):
        S = self.b.S; H = S.pos(np.array([[-0.700, 1.092]]))[0] + [-0.006, 0, 0]; tag = f"mirror_{'l' if s > 0 else 'r'}"
        m = self.part(tag, tuple(H), {"joint": "hinge", "axis": "-z" if s > 0 else "z", "min": 0, "max": 75, "name": "mirror", "feel": "generic", "mass": 0.9, "friction": 14, "damping": 10, "latch": False, "part": tag}, d, side=s, pose=75.0); fit.mirror(m, H, PAINT, look=14.0)
        q = [(-0.800, 1.052), (-0.665, 1.062), (-0.665, 1.078)]; A = S.pos(np.array(q), -0.0015); cap(d, A, (1, 0, 0), "k:gloss"); box(d, (0.030, 0.050, 0.044), H + [-0.010, 0, -0.022], "k:plastic", 0.010, seg=3)

    # ------------------------------------------------------------------ tailgate, hood, fuel door
    def loops(self, chart, segs): return line(*[(t, chart.inv(P)) for t, P in segs], step=1.0)
    def frame3(self, p, chart, L, steps_, mirror=True):
        """Bands round an outline, going in along the normal of the body: steps_ = [((inset, depth), (inset, depth), material, look)]."""
        n = lambda q: p_normal(self.b.S, chart.pos(q)); at = lambda i, d: (lambda q: chart.pos(q) - n(q) * d)(offset(L, i).q); keep = [t == "g" for t in L.tags]; e = np.roll(L.q, -1, 0) - np.roll(L.q, 1, 0); m = np.stack([-e[:, 1], e[:, 0]], 1); m = 0.002 * m / np.linalg.norm(m, axis=1, keepdims=True); inw = unit(chart.pos(L.q + m) - chart.pos(L.q)); N = n(L.q)
        for (i0, d0), (i1, d1), mat, look in steps_: strip(p, at(i0, d0), at(i1, d1), mat, {"in": inw, "out": -inw, "up": N, "down": -N}[look], keep=keep)
        return at
    def gate(self):
        sh, b, D, p = self.sh, self.b, self.sh.D, self.main; r = lambda q: D[q][::-1]; B, R = b.B, b.R
        G = self.loops(B, [("g", D["re"]), ("g", D["gs0"]), ("g", D["gs1"]), ("g", D["gs2"]), ("g", D["gs3"]), ("g", D["gs4"]), ("g", D["gs5"]), ("g", D["gb"]), ("c", np.array([D["gb"][-1], D["re"][0]]))])
        with p.both():
            at = self.frame3(p, B, G, [((-0.002, 0.012), (-0.002, 0.048), PAINT, "in"), ((-0.002, 0.048), (0.030, 0.052), PAINT, "up"), ((0.030, 0.052), (0.030, 0.090), "k:trim_dark", "in")]); q = at(0.024, 0.045); keep = [i for i in range(len(q)) if G.tags[i] == "g"]; j = keep.index(max(keep)); tube(p, q[keep] if j == len(keep) - 1 else q[keep[j + 1:] + keep[:j + 1]], 0.0075, "k:rubber", 6, caps=False)
        t = self.part("tailgate", (0.0, 1.950, 1.555), {"joint": "hinge", "axis": "x", "min": 0, "max": 76, "name": "tailgate", "feel": "generic", "mass": 26, "friction": 14, "damping": 34, "hold": 80, "hand": 150, "stop": 0.04, "curve": [[0, -60], [12, -30], [28, 0], [45, 16], [76, 26]], "part": "tailgate"})
        lampb = self.part("lamp_brake3", (0, 0, 0), {"part": "lamp_brake3"}, t, group="car_suv_brake")
        with t.both(), lampb.both():
            sh.gate_low(t); sh.gate_top(t); sh.gate_glass(t, DARK); fit.spoiler(sh, t, PAINT, lamp=lampb)
            self.frame3(t, B, G, [((0.002, 0.014), (0.012, 0.018), PAINT, "down"), ((0.012, 0.018), (0.012, 0.040), PAINT, "out"), ((0.012, 0.040), (0.040, 0.044), PAINT, "down"), ((0.040, 0.044), (0.040, 0.070), "k:trim_dark", "out")])
            lo = self.loops(R, [("g", D["gl"]), ("c", np.array([D["gl"][-1], D["gb"][-1]])), ("g", r("gb")), ("g", r("gs5")), ("g", r("gs4")), ("g", r("gs3"))]); I = offset(lo, 0.042); panel(t, R, I, "k:trim_dark", step=(0.12, 0.09), lift=-0.068, inside=True); up = self.loops(R, [("g", D["gl"]), ("c", np.array([D["gl"][-1], D["gt"][-1]])), ("g", r("gt")), ("g", D["gs2"])]); a, c = offset(up, 0.036), offset(up, 0.075); strip(t, R.pos(a.q, 0.068), R.pos(c.q, 0.058), "k:trim_dark", (0, -1, -0.2), keep=[x == "g" for x in up.tags]); strip(t, R.pos(c.q, 0.058), R.pos(offset(up, 0.052).q, 0.008), "k:trim_dark", np.array([0, 0.2, 1.24]) - R.pos(c.q), keep=[x == "g" for x in up.tags])
            u = R.mid - np.linspace(0, 0.30, 6); rail(t, R, np.stack([u, np.full(6, 0.985)], 1), 0.020, 0.010, "k:chrome", r=0.004); 
        O = b.R.pos(np.array([[R.mid, 0.955]]))[0]; box(t, (0.130, 0.020, 0.024), O + [0, -0.004, 0], "k:gap", 0.004)
        fit.wiper(sh, t, R, (R.mid - 0.02, 1.085), (R.mid - 0.16, 1.135), [(R.mid - 0.33, 1.125), (R.mid - 0.01, 1.135)]); cyl(t, 0.021, 0.030, R.pos(np.array([[R.mid - 0.02, 1.085]]))[0] + [0, -0.006, -0.002], "k:plastic", "y", 16)
        sticker(t, R, (R.mid - 0.42, 0.945), 0.140, 0.035, "%vale", 0, 0.0012); sticker(t, R, (R.mid + 0.43, 0.940), 0.066, 0.032, "%awd", 0, 0.0012); sticker(t, R, (R.mid - 0.40, 1.128), 0.115, 0.079, "%otters", -3, 0.0014); sticker(t, R, (R.mid + 0.36, 0.800), 0.254, 0.0635, "honk", 1.5, 0.0009)
        if self.dirt: sticker(t, R, (R.mid + 0.02, 1.27), 1.02, 0.36, "%dust_rear", 0, 0.0018, (8, 5)); sticker(t, R, (R.mid, 0.80), 1.0, 0.13, "%dust_low", 0, 0.0008, (6, 2))
        self.col((1.20, 0.07, 0.36), (0, 2.265, 0.92), part=t, side=1); self.col((1.16, 0.06, 0.46), (0, 2.130, 1.27), (25, 0, 0), part=t, side=1)
        # the inner grip one pulls it down with
        O = R.pos(np.array([[R.mid - 0.24, 0.80]]), 0.069)[0]; box(t, (0.13, 0.012, 0.050), O + [0, 0.003, 0], "k:gap", 0.005)
        with p.both():                                                    # gas struts, drawn closed on the body side of the opening
            tube(p, [(0.585, 1.985, 1.395), (0.600, 2.130, 1.115)], 0.0095, "k:gloss", 8); tube(p, [(0.600, 2.130, 1.115), (0.606, 2.180, 1.018)], 0.0045, "k:steel", 6)
    def hood(self):
        sh, b, p = self.sh, self.b, self.main; T, L = sh.outline("hood"); h = self.part("hood", (0.0, -1.075, 1.085), {"joint": "hinge", "axis": "-x", "min": 0, "max": 58, "name": "hood", "feel": "generic", "mass": 17, "friction": 9, "damping": 16, "hold": 90, "hand": 140, "stop": 0.05, "curve": [[0, -70], [20, -45], [36, -8], [44, 10], [58, 22]], "part": "hood"})
        with p.both(): self.frame3(p, T, L, [((-0.002, 0.012), (-0.002, 0.040), PAINT, "in"), ((-0.002, 0.040), (0.034, 0.046), PAINT, "up"), ((0.034, 0.046), (0.034, 0.200), "k:under", "in")])
        with h.both(): sh.hood(h); I = offset(L, 0.014); panel(h, T, I, PAINT, step=(0.14, 0.14), lift=-0.020, inside=True); self.frame3(h, T, L, [((0.002, 0.014), (0.014, 0.020), PAINT, "down")]); panel(h, T, offset(L, 0.10), "k:felt", step=(0.16, 0.16), lift=-0.027, inside=True)
        self.col((1.36, 1.00, 0.03), (0, -1.60, 1.030), (-6, 0, 0), part=h, side=1); O = T.pos(np.array([[0.0, -2.12]]))[0]; tube(p, [(0.0, -2.165, 0.905), (0.0, -2.165, 0.930), (0.0, -2.125, 0.930), (0.0, -2.125, 0.905)], 0.005, "k:steel", 6)
        self.engine()
    def engine(self):
        """What one sees under the hood of a five year old family car. Heights keep 4 cm to the hood."""
        p = self.main; box(p, (0.96, 1.08, 0.02), (0, -1.66, 0.300), "k:under", 0.002); y0, y1 = -2.20, -1.10
        p.add([(-0.80, y1, 0.30), (0.80, y1, 0.30), (0.80, y1, 1.03), (-0.80, y1, 1.03)], np.array([[0, 1, 2, 3]]), [(0, -1, 0)] * 4, [(0, 0), (1.6, 0), (1.6, 0.73), (0, 0.73)], "k:felt"); p.add([(-0.74, y0, 0.30), (0.74, y0, 0.30), (0.74, y0, 0.86), (-0.74, y0, 0.86)], np.array([[0, 1, 2, 3]]), [(0, 1, 0)] * 4, [(0, 0), (1.5, 0), (1.5, 0.56), (0, 0.56)], "k:hose")
        with p.both():
            p.add([(0.48, y0, 0.795), (0.84, y0, 0.795), (0.84, y1, 0.795), (0.48, y1, 0.795)], np.array([[0, 1, 2, 3]]), [(0, 0, 1)] * 4, [(0, 0), (0.36, 0), (0.36, 1.1), (0, 1.1)], "k:under"); p.add([(0.48, y0, 0.30), (0.48, y1, 0.30), (0.48, y1, 0.795), (0.48, y0, 0.795)], np.array([[0, 1, 2, 3]]), [(-1, 0, 0)] * 4, [(0, 0), (1.1, 0), (1.1, 0.5), (0, 0.5)], "k:under")
            cyl(p, 0.085, 0.052, (0.605, -1.42, 0.795), "k:under", "z", 22, bev=0.012); [cyl(p, 0.008, 0.012, (0.605 + 0.052 * math.cos(RAD(a)), -1.42 + 0.052 * math.sin(RAD(a)), 0.846), "k:steel", "z", 6) for a in (30, 150, 270)]
        box(p, (1.18, 0.050, 0.060), (0, -2.155, 0.842), "k:plastic", 0.008); box(p, (0.66, 0.50, 0.50), (0.02, -1.62, 0.600), "k:cast", 0.03); box(p, (0.61, 0.40, 0.050), (0.02, -1.60, 0.915), "k:engine", 0.022, seg=3, rc=0.05); [box(p, (0.012, 0.30, 0.006), (0.02 + x, -1.62, 0.9415), "k:engine", 0.002, seg=1) for x in (-0.21, -0.15, 0.20)]; picture(p, "engine_text", 0.24, 0.0575, (0.02, -1.70, 0.9406), (-90, 0, 0))
        cyl(p, 0.031, 0.020, (0.235, -1.52, 0.936), "k:engine", "z", 20, bev=0.004); picture(p, "oilcap", 0.052, 0.052, (0.235, -1.52, 0.9563), (-90, 0, -12)); tube(p, smooth([(-0.20, -1.835, 0.80), (-0.20, -1.86, 0.93), (-0.195, -1.862, 0.948)], 3), 0.004, "k:yellow", 6); t = np.linspace(0, 2 * math.pi, 13)[:-1]; tube(p, np.stack([-0.195 + 0.013 * np.cos(t), np.full(12, -1.862), 0.960 + 0.013 * np.sin(t)], 1), 0.0032, "k:yellow", 6, closed=True)
        box(p, (0.210, 0.170, 0.180), (0.585, -2.045, 0.795), "k:button", 0.006); picture(p, "battery", 0.205, 0.127, (0.585, -2.045, 0.8856), (-90, 0, -4)); cyl(p, 0.010, 0.016, (0.655, -2.10, 0.884), "k:galv", "z", 10); cyl(p, 0.010, 0.016, (0.515, -2.10, 0.884), "k:galv", "z", 10); tube(p, smooth([(0.655, -2.10, 0.897), (0.70, -2.03, 0.893), (0.74, -1.93, 0.84), (0.74, -1.84, 0.815)], 4), 0.0075, "k:red_cap", 7); tube(p, smooth([(0.515, -2.10, 0.897), (0.455, -2.05, 0.885), (0.440, -1.94, 0.78)], 4), 0.0075, "k:hose", 7)
        box(p, (0.260, 0.300, 0.100), (-0.590, -1.880, 0.846), "k:engine", 0.018, seg=3); [box(p, (0.012, 0.018, 0.030), (x, y, 0.870), "k:steel", 0.002, seg=1) for x, y in ((-0.459, -1.80), (-0.459, -1.97), (-0.60, -1.728))]; tube(p, smooth([(-0.46, -1.90, 0.850), (-0.39, -1.92, 0.852), (-0.31, -1.90, 0.850), (-0.27, -1.845, 0.835)], 5), 0.033, "k:hose", 12, caps=False)
        prism(p, rounded([(-0.09, -0.06), (0.09, -0.06), (0.09, 0.04), (0.02, 0.07), (-0.09, 0.07)], 0.02), 0.120, (-0.660, -1.215, 0.796), "k:milky", r=0.012, seg=2); cyl(p, 0.027, 0.020, (-0.665, -1.215, 0.914), "k:button", "z", 18, bev=0.004); picture(p, "coolcap", 0.044, 0.044, (-0.665, -1.215, 0.9343), (-90, 0, 20))
        cyl(p, 0.026, 0.045, (0.700, -1.68, 0.795), "k:milky", "z", 14); cyl(p, 0.029, 0.014, (0.700, -1.68, 0.838), "k:blue", "z", 18, bev=0.003); box(p, (0.090, 0.075, 0.050), (0.470, -1.180, 0.868), "k:milky", 0.010, seg=2); cyl(p, 0.022, 0.016, (0.470, -1.180, 0.892), "k:button", "z", 16); box(p, (0.150, 0.230, 0.075), (0.735, -1.255, 0.834), "k:button", 0.010, seg=2)
        for a in ([(-0.30, -1.80, 0.72), (-0.42, -2.02, 0.74), (-0.38, -2.14, 0.76)], [(0.30, -1.78, 0.60), (0.34, -1.98, 0.62), (0.28, -2.14, 0.66)], [(-0.30, -1.40, 0.84), (-0.48, -1.27, 0.88), (-0.60, -1.24, 0.90)], [(0.28, -1.42, 0.86), (0.38, -1.30, 0.86), (0.44, -1.20, 0.862)]): tube(p, smooth(a, 5), 0.019 if a[0][2] < 0.8 else 0.009, "k:hose", 8, caps=False)
        tube(p, [(-0.50, -2.150, 0.8775), (0.38, -2.150, 0.8775), (0.40, -2.150, 0.8775)], 0.0035, "k:galv", 6)          # prop rod, lying in its clips
    def fuel(self):
        S, b, p = self.b.S, self.b, self.main; L = line(("g", self.flap), step=0.2); f = self.part("fuel_door", (float(b.half(1.535, 0.93)) - 0.012, 1.530, 0.935), {"joint": "hinge", "axis": "-z", "min": 0, "max": 95, "name": "fuel door", "feel": "generic", "mass": 0.35, "friction": 0.8, "damping": 1.0, "hold": 12, "stop": 0.1, "part": "fuel_door"}); self.sh.sheet(f, S, L, back=False, **self.sh.crease()); panel(f, S, offset(L, 0.006), "k:plastic", step=(0.1, 0.1), lift=-0.012, inside=True)
        A = offset(L, -cc.GAP); ring_wall(p, S, A, 0.012, offset(L, 0.012), 0.055, "k:plastic", "in"); O = S.pos(np.array([[1.605, 0.937]]), 0.056)[0]; fit.lens2(self.sh, p, S, offset(L, 0.010), "k:plastic", 0.055)
        picture(f, "tyre_label", 0.110, 0.070, S.pos(np.array([[1.605, 0.937]]), 0.0126)[0], (0, 0, -90))
        with p.fr(O): cyl(p, 0.034, 0.018, (0, 0, 0), "k:button", "x", 22, bev=0.004); box(p, (0.012, 0.010, 0.060), (0.024, 0, 0), "k:button", 0.003, rot=(24, 0, 0)); tube(p, smooth([(0.014, 0.030, 0.0), (0.020, 0.048, -0.030), (0.006, 0.030, -0.050)], 4), 0.0018, "k:button", 5)

def build(ctx, seed=0, right_max=38, dirt=True):
    from suv_inside_common import inside
    c = Suv(ctx, right_max, dirt); c.outside(); c.openings()
    for s in (1, -1): c.door("f", s); c.door("r", s)
    c.gate(); c.hood(); c.fuel(); inside(c)
    b = c.b                                                               # colliders of what does not move; the openings of the doors stay free
    c.col((1.80, 3.90, 0.13), (0, 0.0, 0.270), side=1); c.col((1.74, 1.28, 0.62), (0, -1.72, 0.63), side=1); c.col((1.60, 0.30, 0.06), (0, -1.16, 1.00), side=1); c.col((0.10, 1.20, 0.80), (0.840, 1.80, 0.75)); c.col((1.50, 0.14, 0.50), (0, 2.33, 0.50), side=1)
    c.col((1.30, 2.10, 0.05), (0, 0.86, 1.615), side=1); c.col((0.05, 0.07, 0.62), (0.795, 0.235, 1.12)); c.col((0.06, 0.85, 0.40), (0.735, 1.70, 1.30))
    for x, w in ((0.0, 0.25), (0.25, 0.25), (-0.25, 0.25), (0.50, 0.25), (-0.50, 0.25)):          # windscreen: five boxes follow its bow within 3 mm (8 mm at the upper edge), so that the parking ball on its string touches the glass one sees
        O = b.T.pos(np.array([[abs(x), -0.66 + 0.10 * abs(x)]])); n = b.normal(O)[0]; O = (O[0] - n * 0.0085) * [1 if x >= 0 else -1, 1, 1]; c.col((w, 0.84, 0.015), tuple(O), (math.degrees(math.asin(-n[1])), math.degrees(math.atan2(n[0], n[2])) * (1 if x >= 0 else -1), 0), side=1)
    return c.build()
