"""Paper towel. kind: holder (steel stand with a started roll; behaviour paper_towel: a pull turns the roll, a click tears a sheet off), spare (new roll in its wrap), lone (a roll without a stand, nearly used up).
Origin: middle of the base. left = 0..1 share of the paper that is left. Parts: roll (endless rotary joint around Z), flap (the loose end), sheet (child of the flap: empty in the middle of the free edge)."""
import hl
import cookware_common as cw, cookware_sizes_common as S
META = {"id": "paper_towel", "size": [0.15, 0.16, 0.33], "room": "f1_kitchen"}
np, G, math = cw.np, cw.GAP, cw.math
H, CORE = S.TOWEL_ROLL["h"], S.TOWEL_ROLL["core"]

def roll(k, r, seed=0):
    """The roll upright, underside at z = 0: a wound cylinder that is not quite round, soft edges, cardboard core with a hole."""
    p = k.m("cookware_paper"); o = hl.lathe("paper", [(CORE, 0.0004), (r - 0.0022, 0.0), (r - 0.0006, 0.0007), (r, 0.0026), (r, H * 0.33), (r, H * 0.66), (r, H - 0.0026), (r - 0.0006, H - 0.0007), (r - 0.0022, H), (CORE, H - 0.0004), (CORE, 0.0004)], mat=p, n=56)
    def soft(P): a = np.arctan2(P[:, 1], P[:, 0]); g = np.clip((np.hypot(P[:, 0], P[:, 1]) - CORE) / (r - CORE), 0, 1); f = 1 + g * (0.0060 * np.sin(2 * a + 0.6) + 0.0045 * cw.noise(np.stack([np.cos(a) * 2, np.sin(a) * 2, P[:, 2] * 9], 1), 1.0, seed + 5)); q = P.copy(); q[:, 0] *= f; q[:, 1] *= f; return q
    cw.bend(o, soft); c = k.c(hl.lathe("core", [(CORE - 0.0012, 0.0008), (CORE + 0.0003, 0.0002), (CORE + 0.0003, H - 0.0002), (CORE - 0.0012, H - 0.0008), (CORE - 0.0012, 0.0008)], n=28), "core"); return [o, c]

def flap(k, r, seed=0, free=0.075):
    """The loose end: lies on the roll for a quarter turn, then hangs off along a tangent and curls a little. At angle -90 (to the front) it leaves the roll, its edge points to -X. Returns mesh and the middle of the edge."""
    nx, nz = 16, 9; rr = r * 1.0085 + 0.0006; V = []; L = rr * cw.RAD(80); s = np.linspace(0, L + free, nx)
    for j in range(nz):
        row = []; z = H * j / (nz - 1)
        for q in s:
            if q <= L: a = cw.RAD(-10) - q / rr; x, y = rr * math.cos(a), rr * math.sin(a)
            else: d = q - L; a0 = cw.RAD(-90); x, y = -d, -rr - 0.10 * d - 1.7 * d * d + 0.0035 * math.sin(d / free * 3.0 + j * 0.7) * (d / free) + 0.004 * (d / free) ** 2 * (j / (nz - 1))
            row.append((x, y, z + (0.0004 if j == 0 else -0.0004 if j == nz - 1 else 0)))
        V.append(row)
    o = cw.sheet("flap", V, k.m("cookware_paper"), t=0.0005, angle=80); return o, tuple(float(v) for v in np.array(V)[nz // 2, -1])

def build(ctx, seed=0, kind="holder", left=0.6):
    k = cw.Kit(ctx, seed); root = ctx.root("paper_towel" if kind == "holder" else "paper_roll"); r = math.sqrt(CORE ** 2 + left * (0.0640 ** 2 - CORE ** 2))
    if kind != "holder":
        P = roll(k, r if kind == "lone" else 0.0640, seed); rr = r if kind == "lone" else 0.0640
        if kind == "spare":
            q = rr * 1.011 + 0.0006; w = hl.lathe("wrap", [(CORE + 0.004, 0.0002), (q - 0.0040, -0.0004), (q - 0.0006, 0.0012), (q, 0.0050), (q, H * 0.5), (q, H - 0.0050), (q - 0.0006, H - 0.0012), (q - 0.0040, H + 0.0004), (CORE + 0.004, H - 0.0002)], n=48); cw.bend(w, lambda P: P * np.stack([1 + 0.006 * cw.noise(P, 26, 9), 1 + 0.006 * cw.noise(P, 26, 9), np.ones(len(P))], 1)); two = lambda sg: (lambda n, c: (np.abs(n[:, 2]) < 0.7) & (c[:, 1] * sg < 0)); k.c(w, "white"); k.wrap(w, "towel_wrap", -0.02, H + 0.02, arc=180, faces=two(1)); k.wrap(w, "towel_wrap", -0.02, H + 0.02, arc=180, mid=180, faces=two(-1)); P.append(w)
        o = k.body(root, P, "roll"); o.location = (0, 0, G + 0.0006); return k.done(root, 0.06 + 0.22 * (1.0 if kind == "spare" else left), "paper", "paper towels", "cylinder", rolls=True)
    st = k.satin(); base = hl.lathe("base", [(0, 0.0014), (0.0640, 0.0014), (0.0660, 0), (0.0740, 0), (0.0755, 0.0016), (0.0750, 0.0086), (0.0730, 0.0102), (0.0100, 0.0112), (0, 0.0112)], mat=st, n=56); rod = hl.lathe("rod", [(0, 0.0100), (0.0085, 0.0100), (0.0085, 0.0128), (0.0060, 0.0140), (0.0060, 0.3120), (0.0072, 0.3135), (0.0110, 0.3180), (0.0122, 0.3240), (0.0108, 0.3300), (0.0060, 0.3345), (0, 0.3355)], mat=st, n=28); pad = k.c(hl.lathe("pad", [(0.0660, -0.0004), (0.0735, -0.0004), (0.0735, 0.0008), (0.0660, 0.0008), (0.0660, -0.0004)], n=40), "black")
    o = k.body(root, [base, rod, pad], "stand"); o.location = (0, 0, G + 0.0004); z = G + 0.0004 + 0.0106
    j = hl.empty("roll", (0, 0, z), root); k.body(j, roll(k, r, seed), "paper_roll"); f, edge = flap(k, r, seed); e = hl.empty("flap", (0, 0, 0), j); k.body(e, [f], "flap_paper"); ctx.hs(e, {"part": "flap"}); ctx.fx("sheet", {"part": "sheet"}, edge, e)          # hangs on the flap: the app turns that back to the front, whatever the roll does
    ctx.hs(j, {"joint": "rotary", "axis": "z", "min": -360, "max": 360, "endless": True, "name": "paper towels", "feel": "generic", "part": "roll", "mat": "paper", "r": round(r, 4), "core": CORE, "h": H})
    for i in range(4): ctx.col(j, (r * 0.92 * 2 * math.sin(math.pi / 8), r * 0.985 * 2, H), (0, 0, H / 2), (0, 0, 45 * i))
    c = hl.cyl("col_base", 0.0750, 0.0105, (0, 0, G), None, root, 0, 20); c.display_type = "WIRE"; c.hide_render = True; ctx.hs(c, {"collider": "cylinder"}); ctx.col(root, (0.016, 0.016, 0.030), (0, 0, 0.321 + G)); return k.done(root, 0.92 + 0.22 * left, "metal", "paper towel holder", "compound", behavior="paper_towel", left=left, com=[0, 0, 0.085])
