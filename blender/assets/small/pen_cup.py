"""SET: something with pens in it. kind = mug (chipped blue one that lost its rank), tin (washed food can), jar (glass). n = filling (0 desk, 1 kids' felt pens and coloured pencils, 2 nearly empty). Every pen can be taken out."""
import json, math, os, random
import hl
from desk_common import child, join, move, paint, prop
from pen import loose
META = {"id": "pen_cup", "size": [0.12, 0.085, 0.19], "room": "f2_office"}
POSES = f"{hl.ROOT}/blender/assets/small/desk_cups.json"                  # how the pens really come to rest (cook/lanes/D/desk_tools/settle_cups.mjs)
FILL = [[("click", 0, True), ("pencil", 0, True), ("stick", 0, False), ("highlighter", 0, True), ("permanent", 0, True), ("pencil", 3, True), ("click", 1, True)], [("marker", 0, True), ("crayon_pencil", 0, True), ("marker", 1, True), ("crayon_pencil", 2, True), ("marker", 3, True), ("crayon_pencil", 4, True), ("marker", 2, True), ("crayon_pencil", 6, True)], [("pencil", 1, True), ("stick", 1, True), ("click", 1, True)]]

def build(ctx, seed=0, kind="mug", n=0):
    root = ctx.root("pen_cup"); r = random.Random(seed + n * 11); c = child(ctx, root, "cup")
    if kind == "mug":
        m = ctx.mat("ceramic_glaze_blue"); R, H, t, fl = 0.0405, 0.094, 0.0042, 0.0075; P = [hl.lathe("mug", [(0, 0.0030), (0.026, 0.0030), (0.028, 0.0006), (0.031, 0.0006), (0.0345, 0.0040), (R - 0.0010, 0.0160), (R, 0.030), (R, H - 0.004), (R - 0.0006, H - 0.0010), (R - t / 2, H), (R - t + 0.0006, H - 0.0010), (R - t, H - 0.004), (R - t, 0.020), (R - t - 0.006, fl + 0.001), (0, fl)], mat=m, n=40)]
        P.append(hl.sweep("handle", hl.catmull([(R - 0.002, 0, H - 0.018), (R + 0.012, 0, H - 0.014), (R + 0.026, 0, H - 0.028), (R + 0.027, 0, H - 0.048), (R + 0.015, 0, H - 0.066), (R - 0.0015, 0, H - 0.072)], 5), hl.rounded_rect(0.0110, 0.0072, 0.0034, 4), mat=m, up=(0, 1, 0))); mass, mat, name = 0.33, "ceramic", "mug"; ctx.col(c, (0.012, 0.010, 0.060), (R + 0.020, 0, H - 0.043)); brk = True
    elif kind == "jar":
        m = ctx.mat("glass_drink"); R, H, t, fl = 0.0400, 0.110, 0.0030, 0.0065; P = [hl.lathe("jar", [(0, 0.0020), (0.030, 0.0012), (0.034, 0.0008), (0.038, 0.004), (R, 0.010), (R, 0.082), (R - 0.004, 0.092), (R - 0.0045, 0.094), (R - 0.0030, 0.0965), (R - 0.0045, 0.099), (R - 0.0030, 0.1015), (R - 0.0045, 0.104), (R - 0.0045, H - 0.001), (R - 0.006, H), (R - 0.0075, H - 0.001), (R - 0.0075, 0.094), (R - t, 0.081), (R - t, 0.012), (R - t - 0.005, fl), (0, fl + 0.0010)], mat=m, n=40)]; mass, mat, name = 0.30, "glass", "jar"; brk = True
    else:
        R, H, t, fl = 0.0375, 0.110, 0.0012, 0.0022; p = [(0, 0.0014), (R - 0.004, 0.0014), (R - 0.003, 0), (R + 0.0010, 0.0002), (R + 0.0010, 0.0024), (R - 0.0002, 0.0030), (R, 0.020)]
        for i in range(9): z = 0.026 + i * 0.0068; p += [(R, z), (R - 0.0009, z + 0.0017), (R - 0.0009, z + 0.0034), (R, z + 0.0051)]
        p += [(R, H - 0.004), (R + 0.0010, H - 0.0030), (R + 0.0010, H - 0.0004), (R, H), (R - t, H - 0.0006), (R - t, 0.004), (0, fl)]; o = hl.lathe("tin", p, n=28); paint(ctx, o, "m_steel"); P = [o]; mass, mat, name = 0.055, "metal_thin", "tin can"; brk = False
    o = join(P, "cup_body", c); q = hl.cyl("col_floor", R - 0.001, fl, (0, 0, 0), None, c, 0, 16); ctx.hs(q, {"collider": "cylinder"}); q.hide_render = True
    for ri, z0, z1 in [(R - t, 0, H)] + ([(R - 0.0075, 0.093, H)] if kind == "jar" else []):
        w = max(t, 0.0025)
        for i in range(12): a = math.pi / 6 * i; ctx.col(c, (w, 2 * (ri + w) * math.sin(math.pi / 12) + 0.0005, z1 - z0 - 0.001), ((ri + w / 2) * math.cos(a), (ri + w / 2) * math.sin(a), (z0 + z1) / 2), (0, 0, 30 * i))
    prop(ctx, c, mass, mat, name, **({"breakable": True} if brk else {})); items = FILL[n % 3]; k = len(items); ri = R - t; base = r.uniform(0, 6.28); order = list(range(k)); r.shuffle(order)
    pose = json.load(open(POSES, encoding="utf-8")).get(f"{kind}_{n % 3}") if os.path.exists(POSES) else None
    if pose and len(pose) == k:                                                # turned as a whole by the seed, so two cups never look the same
        turn = hl.Matrix.Rotation(base, 4, "Z")
        for i, (kd, q, cap) in enumerate(items): p = child(ctx, root, f"pen_{i}"); loose(ctx, p, kd, q, seed + i, cap, lying=False); p.matrix_basis = turn @ hl.Matrix.LocRotScale(hl.Vector(pose[i]["at"]) + hl.Vector((0, 0, 0.0002)), hl.Quaternion(pose[i]["q"]), None)
        return root
    if kind == "jar": ri = R - 0.0075
    for i, j in enumerate(order):                                              # all lean the same way round, like the rods of a spun stool: none crosses another
        kd, q, cap = items[j]; p = child(ctx, root, f"pen_{i}"); _, h, rad = loose(ctx, p, kd, q, seed + j, cap, lying=False); a = base + 2 * math.pi * (i + r.uniform(-0.14, 0.14)) / max(k, 5); d = math.radians(r.uniform(36, 46)); rb, rt = R - t - rad - 0.0055, ri - rad - 0.0008; up = kd in ("pencil", "crayon_pencil", "marker")
        A = hl.Vector((rb * math.cos(a - d), rb * math.sin(a - d), fl + 0.0010 + rad * 0.5)); B = hl.Vector((rt * math.cos(a + d), rt * math.sin(a + d), H)); u = (B - A).normalized(); x = -u if up else u; p.location = A + u * (h + 0.0004); p.rotation_euler = x.to_track_quat("X", "Z").to_euler()
    return root
