"""Outside of a car: the lines between the panels and the panels themselves (cars_common.py explains body, chart and panel). One set of numbers per car; car_suv.py, sedan.py, hatchback.py, minivan.py and
pickup.py only change numbers and say which doors open.

Every line is stored as points in space, sampled every 3 cm, and used by both neighbours. Angles at the corners: phi = 0 looks sideways, 90 straight to the front (rear)."""
import math
import numpy as np
from cars_common import *                                                 # noqa: F401,F403
from cars_common import _cross                                            # noqa: F401
import cars_common as cc

VALE = dict(                                                              # Brenner Vale 2021
    rock=0.375, low=0.235, clad=0.055,                                    # lower door edge; lower edge of the sheet; width of the black wheel arch trim (0 = painted lips)
    la=[(-0.945, 0.375), (-0.952, 0.60), (-0.945, 0.82), (-0.925, 0.985)], lb=[(0.205, 0.375), (0.212, 0.80), (0.225, 1.05)], lb_top=0.262,            # front edge of the front door, line between the doors (y, z)
    lc_arc=(0.50, 178, 118), lc=[(1.165, 0.92), (1.20, 1.06)], lc_top=1.165,                                                                              # rear edge of the rear door: round the arch, then up
    foot=-0.855, belt=(1.058, 0.022), k=0.035, lt=-0.060, win=0.052,     # y where the front door meets the pillar; window sill height and rise; roof edge line, door top line (metres round the roof edge), width of the door frame
    win_f=(-0.655, 0.168), win_r=(0.282, 1.095), win_q=[(1.275, 0.0), (1.80, 0.012), (1.665, None), (1.258, None)],                                        # side windows: y from .. to; corners of the rear quarter glass (y, above the sill; None = up to the frame)
    hs=[(0.800, -0.945), (0.797, -1.20), (0.797, -1.50), (0.800, -1.80)], hood_rear=(-1.085, 0.22), wind=(-1.035, 0.24), header=(-0.235, 0.10),          # hood side line (x, y); y = a + b x^2 for hood, glass foot, roof front edge
    lamp_in=[(0.475, 0.802), (0.455, 0.845), (0.470, 0.893)], lamp_top=[(75, 0.898), (60, 0.905), (45, 0.915), (32, 0.925)], lamp_tip=[(22, 0.918), (10.7, 0.905)], lamp_bot=[(25, 0.862), (45, 0.822), (62, 0.805), (78, 0.797)], lamp_bot_f=[(0.53, 0.795)],
    nose_z=0.898, grille=[(0.0, 0.632), (0.395, 0.640), (0.455, 0.70)], split_f=[(-1.945, 0.74)], arch_f=150,
    skirt_f=(0.33, [(20, 0.355), (45, 0.40)], [(0.70, 0.43), (0.64, 0.525)]), intake=[(0.0, 0.305), (0.50, 0.31), (0.565, 0.40), (0.54, 0.495), (0.0, 0.495)],
    rear="hatch", roof_end=(1.945, 1.93), gs=[(45, 1.40), (58, 1.28), (66, 1.15), (70, 1.07), (72, 1.01), (73, 0.87), (74, 0.80)], gs_lamp=(4, 5), gs_glass=3, gs_top=1, gate=[(0.545, 0.733), (0.0, 0.733)], glass_top=[(0.575, 1.45), (0.50, 1.478), (0.0, 1.485)], glass_low=1.055,
    tail_top=[(50, 1.025), (20, 1.015)], tail_tip=(7.7, 0.985), tail_bot=[(10, 0.93), (30, 0.885), (55, 0.872)],
    split_r=[(40, 0.81), (16.5, 0.76)], arch_r=33, skirt_r=(0.39, [(30, 0.42), (60, 0.48)], [(0.60, 0.50)]),
    seam=1.80,
    lid=None)                                                             # sedan: front edge of the boot lid in the middle and at its corner, where its side line turns round the rear corner (y)

def carry(fy, fz, sx=1.0, **over):
    """The lines of the Vale moved to another car: fy, fz map lengths and heights, sx widths. The lines are only laid onto the body, so the body itself may have any shape."""
    v, o = VALE, {}; yz = lambda P: [(fy(y), fz(z)) for y, z in P]; xz = lambda P: [(x * sx, fz(z)) for x, z in P]; az = lambda P: [(a, fz(z)) for a, z in P]; slope = (fy(1.0) - fy(0.0)); up = fz(1.1) - fz(0.1)
    for k in ("la", "lb", "lc", "split_f"): o[k] = yz(v[k])
    for k in ("lb_top", "lc_top", "foot", "seam"): o[k] = fy(v[k])
    for k in ("win_f", "win_r", "roof_end"): o[k] = tuple(fy(y) for y in v[k])
    for k in ("rock", "low", "nose_z", "glass_low"): o[k] = fz(v[k])
    for k in ("hood_rear", "wind", "header"): o[k] = (fy(v[k][0]), v[k][1])
    for k in ("lamp_in", "lamp_bot_f", "grille", "intake", "gate", "glass_top"): o[k] = xz(v[k])
    for k in ("lamp_top", "lamp_bot", "tail_top", "tail_bot", "split_r", "gs"): o[k] = az(v[k])
    o["lamp_tip"] = az(v["lamp_tip"]); o["tail_tip"] = (v["tail_tip"][0], fz(v["tail_tip"][1])); o["hs"] = [(x * sx, fy(y)) for x, y in v["hs"]]; o["belt"] = (fz(v["belt"][0]), v["belt"][1] * up / slope); o["win_q"] = [(fy(y), s) for y, s in v["win_q"]]
    for k in ("skirt_f", "skirt_r"): z, a, f = v[k]; o[k] = (fz(z), az(a), xz(f))
    o.update(over); return o

class Shell:
    def __init__(self, body, paint, lod=0, skirt="k:plastic", frame="k:gloss", strip="k:satin", **kw):
        bad = set(kw) - set(VALE)
        if bad: raise KeyError(f"unknown line numbers {sorted(bad)}")
        self.b, self.n, self.lod, self.paint, self.clad, self.frame, self.strip = body, {**VALE, **kw}, lod, paint, skirt, frame, strip; self.st = [(0.10, 0.070), (0.14, 0.100), (0.22, 0.16)][lod]; self.lip = (LIP, 0.0015, 0.001)[lod]; self.flange = (0.014, 0.007, 0.005)[lod]; self.sag = (0.055, 0.08, 0.12)[lod]
        self.log = []; self.lines()
    # -- lines
    def ln(self, chart, pts, r=0.0, seg=5):
        """Open line through chart points -> points in space."""
        q = np.asarray(pts, float); q = bend([tuple(p) for p in q], r, seg) if r and len(q) > 2 else q; out = []
        for a, e in zip(q, q[1:]): n = max(1, int(math.ceil(np.hypot(*(e - a)) / self.sag))); out += [a + (e - a) * i / n for i in range(n)]
        return chart.pos(np.array(out + [q[-1]]))
    def phi(self, chart, pts): return np.array([[chart.e * (chart.cy + chart.r * RAD(a)), z] for a, z in pts])
    def edge(self, y0, y1, add):
        y = np.linspace(y0, y1, max(2, int(abs(y1 - y0) / self.sag) + 1)); A = self.b.A; return A.pos(np.stack([y, A.edge(y, add)], 1))
    def ring(self, i, a0, a1, r=None):
        """Arc round a wheel, seen from the side."""
        r = r or self.r; n = max(3, int(abs(a1 - a0) * RAD(1) * r / self.sag * 1.2)); return self.b.S.pos(arc((self.b.axles[i], self.b.hub), r, a0, a1, n))
    def at_z(self, i, z, side):
        """Angle on the arch line at height z, in front of (-1) or behind (+1) the wheel."""
        a = math.degrees(math.asin((z - self.b.hub) / self.r)); return a if side > 0 else 180 - a
    def sill(self, y): return self.n["belt"][0] + self.n["belt"][1] * np.asarray(y, float)
    def lines(self):
        b, n = self.b, self.n; S, T, F, R = b.S, b.T, b.F, b.R; self.r = b.arch + n["clad"]; ln, phi = self.ln, self.phi; D = self.D = {}; j = lambda *a: np.concatenate(a)
        D["la"] = ln(S, n["la"], 0.10); y = n["foot"]; D["lt_f"] = self.edge(y, n["lb_top"], n["lt"]); D["foot"] = ln(S, [n["la"][-1], S.inv(D["lt_f"][0])])
        top = lambda y, add=0.0: S.inv(self.edge(y, y + 0.001, n["lt"] + add))[0]
        D["lb"] = ln(S, [*n["lb"], top(n["lb_top"])], 0.15)
        if n["lc"] and not n["lc_arc"]: D["lc"] = ln(S, [*n["lc"], top(n["lc_top"])], 0.06); D["lt_r"] = self.edge(n["lb_top"], n["lc_top"], n["lt"]); c = n["lc_top"]
        elif n["lc"]:
            q, a0, a1 = n["lc_arc"]; low = arc((b.axles[1], b.hub), q, a0, a1, 14 if self.lod == 0 else 8); low = low[low[:, 1] >= n["rock"]]; low[0, 1] = n["rock"]; D["lc"] = ln(S, [*low, *n["lc"], top(n["lc_top"])], 0.06); D["lt_r"] = self.edge(n["lb_top"], n["lc_top"], n["lt"]); c = n["lc_top"]
        else: c = n["lb_top"]
        D["rock_f"] = ln(S, [n["la"][0], n["lb"][0]]); D["rock_r"] = ln(S, [n["lb"][0], S.inv(D["lc"][0])]) if n["lc"] else None; self.c_top = c
        # front
        D["hs"] = ln(T, n["hs"], 0.2); u = phi(F, n["lamp_top"]); fin = F.x(n["lamp_in"]); D["lh"] = ln(F, [fin[-1], *u], 0.05); D["hs"] = j(D["hs"], ln(T, T.inv(np.array([D["hs"][-1], D["lh"][-1]])))[1:]); D["ln"] = ln(F, [(F.mid, n["nose_z"]), fin[-1]])
        D["tip"] = ln(F, [u[-1], *phi(F, n["lamp_tip"]), phi(F, n["lamp_bot"])[0]], 0.03); D["lbot"] = ln(F, [*phi(F, n["lamp_bot"]), *F.x(n["lamp_bot_f"]), fin[0]], 0.03); D["lin"] = ln(F, fin); D["grille"] = ln(F, [(F.mid, n["grille"][0][1]), *F.x(n["grille"][1:]), fin[0]], 0.03)
        D["split_f"] = ln(F, [F.inv(D["lbot"][0]), *F.inv(S.pos(np.array(n["split_f"]))), F.inv(self.ring(0, n["arch_f"], n["arch_f"] - 1)[0])], 0.05)
        z, a, f = n["skirt_f"]; self.af = self.at_z(0, z, -1); D["skirt_f"] = ln(F, [F.inv(self.ring(0, self.af, self.af - 1)[0]), *phi(F, a), *F.x(f), (F.mid, f[-1][1])], 0.04)
        i = n["intake"]; D["intake"] = ln(F, [(F.mid, i[0][1]), *F.x(i[1:-1]), (F.mid, i[-1][1])], 0.04) if i else None
        X = np.linspace(0, n["hs"][0][0], 14 if self.lod == 0 else 8); a, c2 = n["hood_rear"]; D["hr"] = T.pos(np.stack([X, a + c2 * X * X], 1)); D["hr"][-1] = D["hs"][0]
        a, c2 = n["wind"]; K0 = self.edge(n["foot"] - 0.005, n["foot"] + 0.02, n["k"])[0]; X = np.linspace(0, K0[0], 14 if self.lod == 0 else 8); D["wb"] = T.pos(np.stack([X, a + (K0[1] - a) * (X / K0[0]) ** 2], 1)); a, c2 = n["header"]; yh = a
        for _ in range(12): yh = a + c2 * float(self.edge(yh, yh + 0.001, n["k"])[0, 0]) ** 2
        K1 = self.edge(yh, yh + 0.001, n["k"])[0]; X = np.linspace(0, K1[0], 12 if self.lod == 0 else 7); D["hd"] = T.pos(np.stack([X, a + c2 * X * X], 1)); D["k_w"] = self.edge(n["foot"] - 0.005, yh, n["k"]); D["cowl"] = np.array([D["hs"][0], D["k_w"][0]]); self.yh = yh
        # wheel arches, outer line of the trim
        D["arch_f"] = self.ring(0, self.at_z(0, n["rock"], 1), n["arch_f"]); D["arch_f2"] = self.ring(0, n["arch_f"], self.af); D["arch_f3"] = self.ring(0, self.af, self.at_z(0, n["low"], -1)); 
        if n["rear"] == "cab": self.rear_cab(); return
        D["arch_r"] = self.ring(1, n["arch_r"], self.at_z(1, n["rock"], -1))
        z, a, f = n["skirt_r"]; self.ar = self.at_z(1, z, 1); D["arch_r2"] = self.ring(1, self.ar, n["arch_r"]); D["arch_r3"] = self.ring(1, self.at_z(1, n["low"], 1), self.ar)
        D["skirt_r"] = ln(R, [R.inv(D["arch_r2"][0]), *phi(R, a), *R.x(f), (R.mid, f[-1][1])], 0.04)
        getattr(self, "rear_" + n["rear"])()
    def rear_hatch(self):
        b, n, D = self.b, self.n, self.D; T, R, B = b.T, b.R, b.B; ln, phi = self.ln, self.phi; ye, ys = n["roof_end"]; D["k_r"] = self.edge(self.yh, ys, n["k"]); g = phi(R, n["gs"]); X = np.linspace(0, D["k_r"][-1][0], 12 if self.lod == 0 else 7)
        D["re"] = T.pos(np.stack([X, ye + (ys - ye) * (X / X[-1]) ** 2], 1)); t, (l0, l1), w = n["gs_top"], n["gs_lamp"], n["gs_glass"]
        A = b.A; D["gs0"] = ln(A, [A.inv(D["k_r"][-1]), A.inv(R.pos(g[:1]))[0]]); D["gs1"] = ln(R, g[:t + 1]); D["gs2"] = ln(R, g[t:w + 1], 0.1); D["gs3"] = ln(R, g[w:l0 + 1]); D["gs4"] = ln(R, g[l0:l1 + 1]); D["gs5"] = ln(R, g[l1:])
        D["gb"] = ln(R, [g[-1], *R.x(n["gate"][:-1]), (R.mid, n["gate"][-1][1])], 0.05); D["gt"] = ln(R, [g[t], *R.x(n["glass_top"][:-1]), (R.mid, n["glass_top"][-1][1])], 0.05); D["gl"] = ln(R, [g[w], (R.mid - 0.45, n["glass_low"]), (R.mid, n["glass_low"])], 0.10)
        self.tail_lines(g[l0], g[l1], g[-1]); D["seam"] = self.edge(self.c_top, n["seam"], n["lt"]); D["seam"] = np.concatenate([D["seam"], ln(A, [A.inv(D["seam"][-1]), A.inv(D["gs1"][0])])[1:]])
    def rear_trunk(self):
        """Sedan: the rear window lies between the pillars, the boot lid from its foot over the edge down to the bumper. Reuses the names of the hatch: gs0 pillar edge along the glass, gs1 side of the lid down to the lamp."""
        b, n, D = self.b, self.n, self.D; T, R, A = b.T, b.R, b.A; ln, phi = self.ln, self.phi; ye, ys = n["roof_end"]; D["k_r"] = self.edge(self.yh, ys, n["k"]); g = phi(R, n["gs"]); l0, l1 = n["gs_lamp"]; m = 12 if self.lod == 0 else 7; X = np.linspace(0, D["k_r"][-1][0], m)
        D["re"] = T.pos(np.stack([X, ye + (ys - ye) * (X / X[-1]) ** 2], 1)); yc, yf, y1 = n["lid"]; D["gs0"] = self.edge(ys, yf, n["k"]); y = np.r_[yf, yf + 0.10, np.linspace(yf + 0.18, y1, 4)]; side = ln(A, np.stack([y, A.edge(y, np.r_[n["k"], 0.010, 0, 0, 0, 0])], 1))
        D["gs1"] = np.concatenate([side, ln(R, [R.inv(side[-1]), *g[:l0 + 1]])[1:]]); D["gs2"] = D["gs3"] = D["gs1"][-1:]; D["gs4"] = ln(R, g[l0:l1 + 1]); D["gs5"] = ln(R, g[l1:]); D["gb"] = ln(R, [g[-1], *R.x(n["gate"][:-1]), (R.mid, n["gate"][-1][1])], 0.05)
        X = np.linspace(0, side[0][0], m); D["gf"] = T.pos(np.stack([X, yc + (yf - yc) * (X / X[-1]) ** 2], 1)); D["gf"][-1] = side[0]; self.tail_lines(g[l0], g[l1], g[-1]); D["seam"] = self.edge(self.c_top, yf - 0.07, n["lt"]); D["seam"] = np.concatenate([D["seam"], ln(A, [A.inv(D["seam"][-1]), A.inv(side[0])])[1:]])
    def rear_cab(self):
        """Cab of a pickup: chart R runs round the rear corner of the cab; one sheet from the door to the middle of the rear wall."""
        b, n, D = self.b, self.n, self.D; T, R, A = b.T, b.R, b.A; ye, ys = n["roof_end"]; D["k_r"] = self.edge(self.yh, ys, n["k"]); g = self.phi(R, n["gs"][:1]); X = np.linspace(0, D["k_r"][-1][0], 12 if self.lod == 0 else 7)
        D["re"] = T.pos(np.stack([X, ye + (ys - ye) * (X / X[-1]) ** 2], 1)); D["gs0"] = self.ln(A, [A.inv(D["k_r"][-1]), A.inv(R.pos(g))[0]]); D["gs1"] = D["gs0"][-1:]; D["seam"] = self.edge(self.c_top, n["seam"], n["lt"]); D["seam"] = np.concatenate([D["seam"], self.ln(A, [A.inv(D["seam"][-1]), A.inv(D["gs0"][-1])])[1:]])
        D["cab_low"] = self.ln(R, [R.inv(D["lc"][0]), (R.mid, n["rock"])])
    def cab_rear(self, p, W, glass="cars_glass_dark"):
        """Rear corner and rear wall of the cab with its window. W: edge of the window (x, z) from the middle above, round the side, to the middle below."""
        D, R = self.D, self.b.R; r = lambda q: D[q][::-1]; q = R.x(W); q[[0, -1], 0] = R.mid; w = self.ln(R, q, 0.05); c = lambda a, b: ("c", np.array([a, b]))
        self.sheet(p, R, self.L(R, ("g", D["lc"]), ("s", D["seam"]), ("g", r("gs0")), ("g", r("re")), c(D["re"][0], w[0]), ("g", w), c(w[-1], D["cab_low"][-1]), ("g", r("cab_low")))); self.glass(p, R, self.L(R, ("g", w), c(w[-1], w[0])), glass, 0.04)
    def rear_glass(self, p, mat="cars_glass_dark"):
        D, T = self.D, self.b.T; r = lambda q: D[q][::-1]; self.glass(p, T, self.L(T, ("g", D["re"]), ("g", D["gs0"]), ("g", r("gf")), ("c", np.array([D["gf"][0], D["re"][0]]))), mat, 0.04)
    def trunk_lid(self, p):
        D, B = self.D, self.b.B; r = lambda q: D[q][::-1]; self.sheet(p, B, self.L(B, ("g", D["gf"]), ("g", D["gs1"]), ("g", D["gs4"]), ("g", D["gs5"]), ("g", D["gb"]), ("c", np.array([D["gb"][-1], D["gf"][0]]))))
    def tail_lines(self, a, c, corner):
        n, D, R = self.n, self.D, self.b.R; ln, phi = self.ln, self.phi; D["tt"] = ln(R, [a, *phi(R, n["tail_top"]), *phi(R, [n["tail_tip"]]), *phi(R, n["tail_bot"]), c], 0.02)
        D["split_r"] = ln(R, [corner, *phi(R, n["split_r"]), R.inv(D["arch_r2"][-1])], 0.05)
    # -- outlines
    def L(self, chart, *segs, hole=False): return line(*[(t, chart.inv(p)) for t, p in segs], hole=hole, step=1.0)
    def outline(self, k, pillar="g"):
        D, b = self.D, self.b; r = lambda q: D[q][::-1]
        t = pillar                                                        # tag of the line between the doors: "b" when the body behind the doors is meant
        if k == "door_f": return b.S, self.L(b.S, ("g", D["la"]), ("g", D["foot"]), ("g", D["lt_f"]), (t, r("lb")), ("g", r("rock_f")))
        if k == "door_r": return b.S, self.L(b.S, (t, D["lb"]), ("g", D["lt_r"]), ("g", r("lc")), ("g", r("rock_r")))
        if k == "roof": return b.T, self.L(b.T, ("g", D["hd"]), ("g", D["k_r"]), ("g", r("re")), ("c", np.array([D["re"][0], D["hd"][0]])))
        if k == "hood": return b.T, self.L(b.T, ("g", D["hr"]), ("g", D["hs"]), ("g", r("lh")), ("g", r("ln")), ("c", np.array([D["ln"][0], D["hr"][0]])))
        if k == "cant": return b.A, self.L(b.A, *([("g", D["foot"]), ("g", D["lt_f"])] + ([("g", D["lt_r"])] if "lt_r" in D else []) + [("s", D["seam"]), ("g", r("gs0")), ("g", r("k_r")), ("g", r("k_w")), ("g", np.array([D["k_w"][0], D["hs"][0]])), ("g", np.array([D["hs"][0], D["la"][-1]]))]))
        if k == "quarter": c = "lc" if "lc" in D else "lb"; return b.R, self.L(b.R, ("g", D[c]), ("s", D["seam"]), ("g", D["gs1"]), ("g", D["gs2"]), ("g", D["gs3"]), ("g", D["tt"]), ("g", D["gs5"]), ("g", D["split_r"]), ("g", D["arch_r"]), ("g", np.array([D["arch_r"][-1], D[c][0]])))
        raise KeyError(k)
    def halves(self, L, rise=-0.024):
        """A door outline cut along the window sill: (painted part, frame part)."""
        q = L.q; w = np.array([self.sill(p[0]) + rise - p[1] for p in q]); lo, up = [], []; n = len(q)
        for i in range(n):
            j = (i + 1) % n; (lo if w[i] >= 0 else up).append((L.tags[i], q[i]))
            if (w[i] >= 0) != (w[j] >= 0): t = w[i] / (w[i] - w[j]); m = q[i] + (q[j] - q[i]) * t; down = w[i] >= 0; lo.append(("s" if down else L.tags[i], m)); up.append((L.tags[i] if down else "s", m))
        fix = lambda a: line(*[(t, p[None]) for t, p in a], step=self.sag * 1.5); return fix(lo), fix(up)
    def window(self, k):
        """Edge of the side glass k = "f" | "r" | "q" in the side view."""
        n, b = self.n, self.b; S = b.S; up = lambda y0, y1: S.inv(self.edge(y0, y1, n["lt"] - n["win"]))
        if k in "fr": y0, y1 = n["win_" + k]; ln_ = [(y0, self.sill(y0)), (y1, self.sill(y1))]; t = up(y1 + (0.030 if k == "f" else -0.020), y0 + (0.0 if k == "f" else 0.026)); c = [(y, z, 0.028) for y, z in ln_]; t = t[t[:, 1] > self.sill(t[:, 0]) + 0.012]; pts = c + [(t[0, 0], t[0, 1], 0.030)] + [(y, z, 0) for y, z in t[1:-1]] + [(t[-1, 0], t[-1, 1], 0.012 if k == "f" else 0.030)]
        else:
            a, c, d, e = n["win_q"]
            if d[1] is None: t = up(d[0], e[0]); hi = [(t[0, 0], t[0, 1], 0.05)] + [(y, z, 0) for y, z in t[1:-1]] + [(t[-1, 0], t[-1, 1], 0.03)]
            else: hi = [(d[0], self.sill(d[0]) + d[1], 0.04), (e[0], self.sill(e[0]) + e[1], 0.03)]
            pts = [(a[0], self.sill(a[0]) + a[1], 0.03), (c[0], self.sill(c[0]) + c[1], 0.045), *hi]
        return rounded(pts, 0.03, 5 if self.lod == 0 else 3)
    # -- sheets
    def sheet(self, p, chart, L, mat=None, **kw):
        kw = {"step": self.st, "lip": self.lip, "flange": self.flange, "back": self.lod < 2, **kw}; self.log.append((mat or self.paint, chart, L, kw.get("holes", ()))); panel(p, chart, L, mat or self.paint, **kw)
    def crease(self, *d): z0 = self.b.crease[0]; return dict(skew=self.b.crease[2], gv=[z0 - 0.022, z0 - 0.006, z0 + 0.010, z0 + 0.030] if self.lod == 0 else [z0 - 0.014, z0 + 0.016] if self.lod == 1 else [z0])
    def fender(self, p):
        D, A = self.D, self.b.A; r = lambda q: D[q][::-1]; self.sheet(p, A, self.L(A, ("g", D["la"]), ("g", np.array([D["la"][-1], D["hs"][0]])), ("g", D["hs"]), ("g", D["tip"]), ("g", D["split_f"]), ("g", r("arch_f")), ("g", np.array([D["arch_f"][0], D["la"][0]]))), **self.crease())
    def cant(self, p):
        """A pillar, roof edge and what hangs on it."""
        self.sheet(p, *self.outline("cant"), step=(self.st[0], 0.022 if self.lod == 0 else 0.04))
    def quarter(self, p, glass=True, holes=()):
        h = [line(("g", self.window("q")), hole=True, step=0.2)] if glass and self.n["win_q"] else []
        self.sheet(p, *self.outline("quarter"), holes=[*h, *holes], step=(min(self.st[0], 0.09), min(self.st[1], 0.055)), **self.crease())      # the pillar beside the rear window turns within 10 cm: with the wide steps of a car across the street it had teeth (playtest, 28 Dec)
    def bumper_f(self, p):
        D, F = self.D, self.b.F; r = lambda q: D[q][::-1]; self.sheet(p, F, self.L(F, ("g", D["grille"]), ("g", r("lbot")), ("g", D["split_f"]), ("g", D["arch_f2"]), ("g", D["skirt_f"]), ("c", np.array([D["skirt_f"][-1], D["grille"][0]]))))
    def skirt_f(self, p):
        D, F, n = self.D, self.b.F, self.n; r = lambda q: D[q][::-1]; end = F.pos(np.array([[F.mid, n["low"]]])); low = self.ln(F, [F.inv(D["arch_f3"][-1]), (F.mid, n["low"])]); mid = [("c", np.array([low[-1], D["intake"][0]])), ("g", D["intake"]), ("c", np.array([D["intake"][-1], D["skirt_f"][-1]]))] if D["intake"] is not None else [("c", np.array([end[0], D["skirt_f"][-1]]))]
        self.sheet(p, F, self.L(F, ("g", r("skirt_f")), ("g", D["arch_f3"]), ("g", low), *mid), self.clad)
    def bumper_r(self, p):
        D, R = self.D, self.b.R; r = lambda q: D[q][::-1]; self.sheet(p, R, self.L(R, ("g", D["gb"]), ("c", np.array([D["gb"][-1], D["skirt_r"][-1]])), ("g", r("skirt_r")), ("g", D["arch_r2"]), ("g", r("split_r"))))
    def skirt_r(self, p):
        D, R, n = self.D, self.b.R, self.n; r = lambda q: D[q][::-1]; low = self.ln(R, [R.inv(D["arch_r3"][0]), (R.mid, n["low"])]); self.sheet(p, R, self.L(R, ("g", D["skirt_r"]), ("c", np.array([D["skirt_r"][-1], low[-1]])), ("g", low[::-1]), ("g", D["arch_r3"])), self.clad)
    def trim_side(self, p):
        """Wheel arch trim and sill trim in one piece, or a painted sill when the car has no trim."""
        if self.n["rear"] == "cab":
            b, n, D, R = self.b, self.n, self.D, self.b.R; g = lambda z, r: math.degrees(math.asin((z - b.hub) / r)); a = b.S.pos(arc((b.axles[0], b.hub), b.arch, g(n["rock"], b.arch), g(n["low"], b.arch), 6)); q = [(R.mid, n["low"]), (R.mid, n["rock"])]
            self.sheet(p, R, self.L(R, ("g", a), ("g", np.array([a[-1], R.pos(np.array(q[:1]))[0]])), ("c", R.pos(np.array(q))), ("g", np.array([R.pos(np.array(q[1:]))[0], a[0]]))), self.clad, step=(self.st[0], 0.05)); return
        b, n, D = self.b, self.n, self.D; S = b.S; low, rk = n["low"], n["rock"]; ang = lambda i, z, side, r: (lambda a: a if side > 0 else 180 - a)(math.degrees(math.asin((z - b.hub) / r))); ri, m = b.arch, 26 if self.lod == 0 else 14
        A = lambda i, r, a0, a1: arc((b.axles[i], b.hub), r, a0, a1, m)
        if n["clad"]: q = [A(0, self.r, ang(0, low, -1, self.r), ang(0, rk, 1, self.r)), A(1, self.r, ang(1, rk, -1, self.r), ang(1, low, 1, self.r)), A(1, ri, ang(1, low, 1, ri), ang(1, low, -1, ri)), A(0, ri, ang(0, low, 1, ri), ang(0, low, -1, ri))]
        else: a, c = A(0, ri, ang(0, rk, 1, ri), ang(0, low, 1, ri)), A(1, ri, ang(1, low, -1, ri), ang(1, rk, -1, ri)); q = [a, c]
        self.sheet(p, S, line(("g", np.concatenate(q)), step=self.sag * 1.6), self.clad if n["clad"] else self.paint, lift=0.006 if n["clad"] else 0.0, step=(self.st[0], 0.05), flange=self.flange + (0.006 if n["clad"] else 0))
    def hood(self, p, mat=None):
        self.sheet(p, *self.outline("hood"), mat=mat, gu=(0.36, 0.42, 0.48) if self.lod < 2 else ())
    def cowl(self, p):
        D, T = self.D, self.b.T; r = lambda q: D[q][::-1]; self.sheet(p, T, self.L(T, ("g", D["hr"]), ("g", np.array([D["hr"][-1], D["wb"][-1]])), ("g", r("wb")), ("c", np.array([D["wb"][0], D["hr"][0]]))), "k:plastic", lift=-0.010, back=False, step=(0.09, 0.03), flange=0.03)
    def roof(self, p):
        self.sheet(p, *self.outline("roof"), step=(0.11, 0.09) if self.lod == 0 else self.st)
    def windscreen(self, p, mat="cars_glass", frit=True):
        """Glass flush with the pillars and a black printed rim behind it."""
        D, T = self.D, self.b.T; r = lambda q: D[q][::-1]; L = self.L(T, ("g", D["wb"]), ("g", D["k_w"]), ("g", r("hd")), ("c", np.array([D["hd"][0], D["wb"][0]]))); self.glass(p, T, L, mat, 0.045 if frit else 0)
    def glass(self, p, chart, L, mat, frit=0.0, depth=0.001, grow=0.0, step=None):
        self.log.append((mat, chart, L, ()))
        G = offset(L, -grow) if grow else offset(L, 0.003); V, F, _ = fill(G, [], steps(G.q[:, 0].min(), G.q[:, 0].max(), (step or self.st)[0] * 1.3), steps(G.q[:, 1].min(), G.q[:, 1].max(), (step or self.st)[1] * 1.3)); S = chart.pos(V, depth); p.add(S, F, chart.b.normal(chart.pos(V)), V, mat)
        if frit: a, c = offset(L, 0.002), offset(L, frit); keep = [t == "g" for t in L.tags]; n = p_normal(chart, chart.pos(a.q)); A, C = chart.pos(a.q, 0.0045), chart.pos(c.q, 0.0045); strip(p, A, C, "k:gloss", n, keep=keep); strip(p, A - n * 0.0005, C - n * 0.0005, "k:gloss", -n, keep=keep)
    def door(self, p, k, glass=None, gp=None):
        """Outer skin of a door: painted below the sill, frame round the window above it, sill moulding. gp: part for the pane; glass False: no pane, the car makes its own that opens."""
        S, L = self.outline("door_" + k); lo, up = self.halves(L); W = self.window(k); H = line(("g", W), hole=True, step=self.sag * 1.5); self.sheet(p, S, lo, back=gp is None and self.lod < 2, **self.crease()); self.sheet(p, S, up, self.frame, holes=[H], back=gp is None and self.lod < 2, step=(self.st[0], 0.03 if self.lod == 0 else 0.05))
        y = [q[0] for q in up.q if abs(q[1] - self.sill(q[0]) + 0.024) < 0.004]; ys = np.linspace(min(y) + 0.012, max(y) - 0.006, 12 if self.lod == 0 else 5); rail(p, S, np.stack([ys, self.sill(ys) - 0.018], 1), 0.013, 0.0045, self.strip, r=0.0015); glass is False or self.pane(gp or p, W, glass or "cars_glass")
        return L
    def pane(self, p, W, mat, depth=0.006):
        """Side glass a little behind its frame."""
        self.log.append((mat, self.b.S, line(("g", W), step=0.2), ()))
        S = self.b.S; q = line(("g", W), step=0.12); G = offset(q, -0.006); V, F, _ = fill(G, [], steps(G.q[:, 0].min(), G.q[:, 0].max(), 0.16), steps(G.q[:, 1].min(), G.q[:, 1].max(), 0.10)); p.add(S.pos(V, depth), F, self.b.normal(S.pos(V)), V, mat)
    def quarter_glass(self, p, mat="cars_glass_dark"):
        if not self.n["win_q"]: return
        W = self.window("q"); self.pane(p, W, mat); q = np.concatenate([W, W[:1]]); rail(p, self.b.S, line(("g", W), step=0.05).q, 0.014, 0.003, self.frame, closed=True)
    def gate_low(self, p):
        """Lower, painted part of the tailgate."""
        D, R = self.D, self.b.R; r = lambda q: D[q][::-1]; self.sheet(p, R, self.L(R, ("g", D["gl"]), ("c", np.array([D["gl"][-1], D["gb"][-1]])), ("g", r("gb")), ("g", r("gs5")), ("g", r("gs4")), ("g", r("gs3"))))
    def gate_top(self, p):
        D, B = self.D, self.b.B; r = lambda q: D[q][::-1]; self.sheet(p, B, self.L(B, ("g", D["re"]), ("g", D["gs0"]), ("g", D["gs1"]), ("g", D["gt"]), ("c", np.array([D["gt"][-1], D["re"][0]]))))
    def gate_glass(self, p, mat="cars_glass_dark"):
        D, R = self.D, self.b.R; r = lambda q: D[q][::-1]; self.glass(p, R, self.L(R, ("g", D["gl"]), ("c", np.array([D["gl"][-1], D["gt"][-1]])), ("g", r("gt")), ("g", D["gs2"])), mat, 0.05)
