"""Portable basketball hoop, 44 inch board, rim at 9 feet (2.74 m, set for Nora and Theo). Behaviour `hoop`: the net (cords, app/src/fx/cloth.js), counts what falls through.
Origin: ground, middle of the base. The board looks to -Y, the middle of the rim is at (0, RIM_Y, RIM_Z); the drive must begin before y = -0.55."""
from yard_kit import *
META = {"id": "yard_hoop", "size": [1.12, 1.88, 3.34], "room": "ext_yard"}
RIM_Z, FACE, RIM_R, ROD = 2.740, -0.660, 0.2366, 0.0080          # height, y of the front of the board, radius to the middle of the rod (18 inches inside), half of the 5/8 inch rod
RIM_Y = FACE - 0.150 - 0.2286
PY = 0.115                                                       # pole

def build(ctx, seed=0):
    root = ctx.root("yard_hoop"); M = Y(); C = lambda *a, **k: S.col(ctx, root, *a, **k); bl = "#black"; g = rng("hoop", seed)
    # base: a tank for 27 gallons of water, blow moulded, with a sunk place for the pole, two wheels in front, a red cap
    pl = lambda w, y0, y1, r: np.array([(x, y + (y0 + y1) / 2) for x, y in S.rounded(w, y1 - y0, r, 5)]) * [1, 1]; rg = lambda w, y0, y1, r, z: np.column_stack([pl(w, y0, y1, r) * [1, 1], np.full(24, z)])
    M.loft(np.array([rg(0.700, -0.460, 0.470, 0.10, 0.002), rg(0.750, -0.490, 0.500, 0.12, 0.014), rg(0.766, -0.505, 0.512, 0.13, 0.060), rg(0.750, -0.492, 0.502, 0.13, 0.118), rg(0.700, -0.455, 0.470, 0.12, 0.152), rg(0.640, -0.420, 0.440, 0.10, 0.162), rg(0.560, -0.370, 0.395, 0.09, 0.160), rg(0.500, -0.330, 0.360, 0.08, 0.148)]), "#poly", closed=True, sharp=50)
    P = pl(0.500, -0.330, 0.360, 0.08); T3 = S.ears(P); M.add(np.column_stack([P, np.full(24, 0.148)]), T3, P[T3], "#poly")
    for y in (-0.20, 0.0, 0.24): M.box((0.40, 0.030, 0.012), (0, y, 0.150), "#poly", 0.005, round_=True)
    for s in (-1, 1): M.box((0.120, 0.200, 0.026), (s * 0.150, 0.330, 0.155), "#poly", 0.010, round_=True); M.lathe([(0.018, -0.022), (0.048, -0.022), (0.053, -0.014), (0.053, 0.014), (0.048, 0.022), (0.018, 0.022)], bl, 20, M=move((s * 0.300, -0.468, 0.0535), ry=90)); M.rod((s * 0.262, -0.468, 0.0535), (s * 0.338, -0.468, 0.0535), 0.0060, "#steel", 8)
    M.lathe([(0.030, 0), (0.030, 0.012), (0.026, 0.016), (0, 0.016)], "#red", 18, M=move((0.230, 0.200, 0.158)), wobble=lambda t: 1 + 0.05 * np.cos(9 * t)); M.lathe([(0.056, 0.140), (0.062, 0.150), (0.062, 0.176), (0.052, 0.186), (0.0460, 0.186)], bl, 28, M=move((0, PY, 0)))
    # pole in three pieces, each a little thinner; two struts to the back corners; the pieces have rust at the joints
    for z0, z1, r in ((0.150, 1.060, 0.0445), (1.040, 1.960, 0.0418), (1.940, 2.840, 0.0392)): M.rod((0, PY, z0), (0, PY, z1), r, "#navy", 24)
    M.lathe([(0.0392, 0), (0.0400, 0.004), (0.030, 0.016), (0, 0.018)], bl, 20, M=move((0, PY, 2.838)))
    for z in (1.060, 1.960): M.lathe([(0.0418 if z < 1.5 else 0.0392, 0.006), (0.0450 if z < 1.5 else 0.0424, 0.0005), (0.0448 if z < 1.5 else 0.0422, -0.012)][::-1], "#soilrust", 24, M=move((0, PY, z)))
    for s in (-1, 1): M.rod((s * 0.030, PY + 0.036, 0.860), (s * 0.255, 0.440, 0.158), 0.0105, "#navy", 10); M.box((0.050, 0.040, 0.010), (s * 0.255, 0.440, 0.166), "#navy", 0.003); M.screw((s * 0.262, 0.452, 0.171), r=0.008, mat="#steel")
    # parallelogram: two pairs of flat bars carry the board, a screw jack at the back sets the height
    bk = FACE + 0.055
    for s in (-1, 1):
        for zp, zb in ((2.430, 2.710), (2.750, 3.030)): M.beam((s * 0.054, PY + 0.055, zp - 0.022), (s * 0.054, bk, zb), 0.008, 0.036, bl, bev=0.0015); M.rod((s * 0.046, PY, zp), (s * 0.064, PY, zp), 0.0085, "#steel", 8); M.rod((s * 0.046, bk + 0.004, zb - 0.002), (s * 0.064, bk + 0.004, zb - 0.002), 0.0085, "#steel", 8)
        M.box((0.006, 0.050, 0.420), (s * 0.044, FACE + 0.046, 2.870), bl, 0.0015)
    M.rod((0, PY + 0.046, 2.100), (0, PY + 0.066, 2.400), 0.0100, "#steel", 10); M.box((0.050, 0.060, 0.090), (0, PY + 0.050, 2.090), bl, 0.008, round_=True); M.pipe([(0, PY + 0.080, 2.075), (0, PY + 0.150, 2.070), (0, PY + 0.150, 1.985)], 0.0065, "#steel", 8, 0.015); M.card("#hoopsticker!", 0.066, 0.043, move((0, PY - 0.0425, 1.50), rx=90), nx=8, fn=lambda x, z: (0.0424 * np.sin(x / 0.0424), z, 0.0424 * (np.cos(x / 0.0424) - 1)))
    # board: tube frame, clear plate (scratched, a little yellow), printed frame and shooter's square 24 x 18 inches
    W, H, zc = 1.118, 0.737, RIM_Z + 0.737 / 2 - 0.150; fy = FACE + 0.014
    for s in (-1, 1): M.box((W, 0.026, 0.026), (0, fy, zc + s * (H / 2 - 0.013)), bl, 0.003); M.box((0.026, 0.026, H - 0.052), (s * (W / 2 - 0.013), fy, zc), bl, 0.003); M.box((0.022, 0.018, H - 0.052), (s * 0.044, fy + 0.006, zc), bl, 0.002)
    M.box((W - 0.004, 0.0032, H - 0.004), (0, FACE - 0.0012, zc), "yard_board", 0.0006); yk = FACE - 0.0033
    def line(x0, x1, z0, z1, c="#white"): M.card(c, x1 - x0, z1 - z0, move(((x0 + x1) / 2, yk, (z0 + z1) / 2), rx=90))
    a, b = W / 2 - 0.004, H / 2 - 0.004; t = 0.045; line(-a, a, zc + b - t, zc + b); line(-a, a, zc - b, zc - b + t); line(-a, -a + t, zc - b + t, zc + b - t); line(a - t, a, zc - b + t, zc + b - t)
    q0 = RIM_Z + 0.030; t = 0.038; line(-0.305, 0.305, q0 + 0.457 - t, q0 + 0.457, "#red"); line(-0.305, 0.305, q0, q0 + t, "#red"); line(-0.305, -0.305 + t, q0 + t, q0 + 0.457 - t, "#red"); line(0.305 - t, 0.305, q0 + t, q0 + 0.457 - t, "#red"); M.card("#hooplogo!", 0.300, 0.087, move((0.340, yk - 0.0002, zc - b + t + 0.075), rx=90))
    # rim: bent down 1.5 degrees by somebody who hung on it, paint gone where the ball hits
    R = np.arange(48) / 48 * TAU; dz = lambda y: (y - FACE) * 0.026; M.tube([(RIM_R * math.sin(k), RIM_Y + RIM_R * math.cos(k), RIM_Z - ROD + dz(RIM_Y + RIM_R * math.cos(k))) for k in R], ROD, "#orange", 10, closed=True)
    M.box((0.130, 0.006, 0.120), (0, FACE - 0.0062, RIM_Z - 0.030), "#orange", 0.0015); M.box((0.110, 0.060, 0.006), (0, FACE - 0.036, RIM_Z - 0.010), "#orange", 0.0012); [M.screw((sx * 0.050, FACE - 0.0092, RIM_Z + sz), (0, -1, 0), 0.0075) for sx in (-1, 1) for sz in (-0.075, 0.015)]
    for s in (-1, 1): M.pipe([(s * 0.050, FACE - 0.012, RIM_Z - 0.078), (s * 0.062, FACE - 0.050, RIM_Z - 0.066), (s * 0.140, RIM_Y + 0.180, RIM_Z - 0.020 + dz(RIM_Y + 0.18))], 0.0050, "#orange", 8, 0.02); M.rod((s * 0.048, FACE - 0.040, RIM_Z - 0.009), (s * 0.075, RIM_Y + 0.225, RIM_Z - ROD + dz(RIM_Y + 0.225)), 0.0070, "#orange", 8)
    for i in range(12): k = (i + 0.5) / 12 * TAU; x, y = RIM_R * math.sin(k), RIM_Y + RIM_R * math.cos(k); z = RIM_Z - 2 * ROD + dz(y); M.pipe([(x, y - 0.006, z + 0.002), (x, y - 0.006, z - 0.012), (x, y + 0.006, z - 0.012), (x, y + 0.006, z + 0.002)], 0.0018, "#orange", 5, 0.005)
    M.done(ctx, "yard_hoop", root); ctx.fx("ring", {"part": "ring", "r": RIM_R - 0.004, "inner": 0.2286}, (0, RIM_Y, RIM_Z - 0.020), root)
    C((0.74, 0.98, 0.150), (0, 0.004, 0.077), mat="plastic"); C((0.082, 0.082, 2.68), (0, PY, 1.50), mat="metal"); C((W, 0.034, H), (0, FACE + 0.013, zc), mat="plastic"); C((0.130, 0.60, 0.040), (0, (PY + bk) / 2, 2.62), (-22.4, 0, 0), mat="metal"); C((0.120, 0.62, 0.040), (0, (PY + bk) / 2, 2.90), (-22.4, 0, 0), mat="metal"); C((0.120, 0.070, 0.014), (0, FACE - 0.038, RIM_Z - 0.010), mat="metal")
    for i in range(18): k = (i + 0.5) / 18 * TAU; y = RIM_Y + RIM_R * math.cos(k); C((2 * RIM_R * math.tan(math.pi / 18) + 0.004, 0.0155, 0.0155), (RIM_R * math.sin(k), y, RIM_Z - ROD + dz(y)), (0, 0, -math.degrees(k)), mat="metal")
    for s in (-1, 1): rail_col(ctx, root, (s * 0.030, PY + 0.036, 0.860), (s * 0.255, 0.440, 0.158), 0.022, mat="metal")
    ctx.hs(root, {"behavior": "hoop", "name": "basketball hoop"}); return root
