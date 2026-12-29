"""Lawn sprinkler with three turning arms on a round base of enamelled steel, small brass valve in the inlet. The rotor is a node of its own, the behaviour `sprinkler` turns it and makes the water.
Origin: ground, centre. The hose arrives from +Y (inlet at INLET). build(ctx, hose="hose_bib_back", seed)."""
import math
import numpy as np
import site_common as S
META = {"id": "sprinkler", "size": [0.26, 0.30, 0.13], "room": "ext_yard"}
INLET = (0.0, 0.200, 0.030); HEAD = 0.118; ARM = 0.110

def build(ctx, hose="hose_bib_back", kind="spin", reach=4.2, seed=0):
    root = ctx.root("sprinkler"); M = S.Mesh(); E, Br = "site_sprinkler_body", "site_brass"
    M.lathe([(0.112, 0.002), (0.120, 0.0), (0.124, 0.003), (0.122, 0.008), (0.112, 0.012), (0.092, 0.014), (0.080, 0.020), (0.058, 0.030), (0.032, 0.040), (0.024, 0.048), (0.021, 0.060), (0.020, 0.086), (0.0175, 0.092), (0.0, 0.092)], E, 56, sharp=50); M.lathe([(0.0, 0.004), (0.112, 0.002)], E, 40)
    M.lathe([(0.0175, 0.090), (0.0175, 0.100), (0.0150, 0.103), (0.0, 0.103)], Br, 24, sharp=40)
    M.tube([(0, 0.040, 0.034), (0, 0.075, 0.031), (0, 0.118, 0.030)], 0.0085, Br, 14); T = S.move((0, 0.112, 0.030), rx=-90)
    M.lathe([(0.0, 0.0), (0.0150, 0.0), (0.0150, 0.007), (0.0125, 0.008), (0.0125, 0.012), (0.0165, 0.018), (0.0165, 0.040), (0.0125, 0.046), (0.0125, 0.052), (0.0135, 0.053), (0.0135, 0.088)], Br, 32, M=T, sharp=35); M.nut((0, 0.112, 0.030), 0.0165, 0.010, Br, 6, axis=(-90, 0, 0)); M.lathe([(0.0135, 0.0), (0.0135, 0.010), (0.0100, 0.013), (0.0, 0.013)], Br, 20, M=S.move((0, 0.141, 0.042)), sharp=40)
    S.obj(ctx, M, "sprinkler_base", root)
    H = S.Mesh(); H.lathe([(0.0068, 0.0), (0.0068, 0.004), (0.0050, 0.007), (0.0, 0.007)], Br, 14, sharp=40); H.box((0.046, 0.0085, 0.0045), (0.016, 0, 0.0055), Br, 0.0018, seed=1, round_=True)
    v = S.obj(ctx, H, "sprinkler_valve", root, at=(0, 0.141, 0.0555), rot=(0, 0, 90)); ctx.hs(v, {"joint": "rotary", "axis": "z", "min": 0, "max": 90, "name": "sprinkler valve", "feel": "knob", "friction": 1.6}); S.col(ctx, v, (0.05, 0.016, 0.012), (0.014, 0, 0.005), mat="metal")
    # rotor: hub with a pin, three bent tubes whose nozzles look 40 degrees up and against the turn
    A = S.Mesh(); A.lathe([(0.0, -0.013), (0.0150, -0.013), (0.0165, -0.011), (0.0165, 0.004), (0.0120, 0.009), (0.0070, 0.011), (0.0055, 0.016), (0.0, 0.017)], Br, 28, sharp=45)
    for k in range(3):
        c, s = math.cos(k * S.TAU / 3), math.sin(k * S.TAU / 3); f = lambda r, t, z: (c * r - s * t, s * r + c * t, z); p = S.catmull([f(0.008, 0, 0), f(0.040, 0, 0.004), f(0.078, 0, 0.004), f(0.100, 0.002, 0.004), f(0.110, 0.012, 0.010), f(0.111, 0.024, 0.019)], 5); A.tube(p, 0.0042, Br, 10); A.tube([p[-1], np.array(p[-1]) + 0.009 * S.unit(np.array(p[-1]) - np.array(p[-2]))], [0.0058, 0.0048], Br, 10); A.lathe([(0.0055, 0), (0.0055, 0.006), (0.0, 0.006)], E, 12, M=S.move(f(0.060, 0, 0.0045)), sharp=40)
    r = S.obj(ctx, A, "sprinkler_rotor", root, at=(0, 0, HEAD)); ctx.hs(r, {"part": "rotor"}); ctx.fx("sprinkler_head", {"part": "head"}, (0, 0, HEAD), root)
    ctx.hs(root, {"behavior": "sprinkler", "hose": hose, "kind": kind, "reach": reach})
    S.col(ctx, root, (0.21, 0.21, 0.035), (0, 0, 0.0175), mat="metal"); S.col(ctx, root, (0.045, 0.045, 0.10), (0, 0, 0.05), mat="metal"); S.col(ctx, root, (0.036, 0.09, 0.036), (0, 0.155, 0.030), mat="metal"); return root
