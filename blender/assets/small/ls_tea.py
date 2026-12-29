"""Jess's tea of this morning, cold: a thin porcelain cup with a band of blue sprigs on a plain saucer (the matching one broke years ago), half full, string of the bag over
the rim with the green Pennycress tag. Handle of the cup to +X at turn = 0. Two props: saucer, cup (with the tea, the string and the tag). Origin: middle of the foot of the saucer, z = 0.

  cup  84 mm wide, 58 mm high, foot 43 mm, wall 2.2 mm; it stands in the well of the saucer (z = 5.0 mm), a little beside the middle
  saucer  146 mm wide, 20 mm high, foot ring 73 mm: fits into the coaster of living/small (well of 87 mm)"""
from ls_common import RAD, Matrix, child, dk, hl, join, math, np, paint, slab, surface, wrap
META = {"id": "ls_tea", "size": [0.146, 0.146, 0.064], "room": "f1_study"}
WELL = 0.0050
CUP = [(0, 0.0030), (0.0170, 0.0030), (0.0180, 0), (0.0205, 0), (0.0215, 0.0040), (0.0300, 0.0120), (0.0350, 0.0205), (0.0375, 0.0290), (0.0400, 0.0400), (0.0412, 0.0500), (0.0420, 0.0572), (0.0414, 0.0580), (0.0404, 0.0576),
       (0.0390, 0.0480), (0.0377, 0.0390), (0.0352, 0.0290), (0.0326, 0.0215), (0.0275, 0.0135), (0.0185, 0.0068), (0, 0.0060)]
SAUCER = [(0, 0.0030), (0.0330, 0.0030), (0.0340, 0), (0.0365, 0), (0.0378, 0.0034), (0.0550, 0.0085), (0.0722, 0.0183), (0.0730, 0.0194), (0.0724, 0.0202), (0.0545, 0.0114), (0.0390, 0.0067), (0.0275, 0.0059), (0.0258, WELL), (0, WELL)]

def build(ctx, seed=0, turn=0, **_):
    root = ctx.root("ls_tea")
    # saucer: its collider is a low middle and eight tilted plates, so that the cup stands in the well
    s = child(ctx, root, "saucer"); o = paint(ctx, hl.lathe("dish", SAUCER, n=36), "porcelain"); ring = paint(ctx, hl.lathe("ring", [(0.0206, WELL - 0.0002), (0.0217, WELL - 0.0002), (0.0216, WELL + 0.0001), (0.0207, WELL + 0.0001), (0.0206, WELL - 0.0002)], (0.0040, -0.0020, 0), n=28), "tea_ring")      # where the cup stood before
    join([o, ring], "saucer_body", s)
    foot = hl.lathe("foot", [(0, 0.0002), (0.0365, 0.0002), (0.0365, WELL), (0, WELL)], n=12, parent=s); hl.update(); ctx.col_hull(foot, s); hl.delete(foot)
    for i in range(8): a = RAD(22.5 + 45 * i); ctx.col(s, (0.022, 0.050, 0.0034), (0.0625 * math.cos(a), 0.0625 * math.sin(a), 0.0130), (0, -21, math.degrees(a)))          # 7 mm above the foot: with a step of 2 mm the solver let it sink in on one side
    ctx.hs(s, {"prop": True, "mass": 0.16, "mat": "ceramic", "collider": "compound", "breakable": True, "name": "saucer"})
    # cup
    c = child(ctx, root, "cup", (-0.0016, 0.0012, WELL + 0.0004), (0, 0, turn)); b = wrap(ctx, hl.lathe("wall", CUP, n=36), "cupband", "z", 0.0185, 0.0560, rest="porcelain", start=0.13)
    p, n, fl = dk._arrays(b.data); mid = np.stack([np.bincount(fl, p[:, i]) / np.bincount(fl) for i in (0, 1)], 1); paint(ctx, b, "porcelain", mask=((n[:, 0] * mid[:, 0] + n[:, 1] * mid[:, 1]) < 0)[fl])                     # no sprigs on the inside
    ear = paint(ctx, hl.tube("ear", hl.catmull([(0.0398, 0, 0.0465), (0.0490, 0, 0.0500), (0.0575, 0, 0.0440), (0.0560, 0, 0.0330), (0.0465, 0, 0.0245), (0.0346, 0, 0.0218)], 3), 0.0027, n=7), "porcelain")
    lv, r = 0.0330, 0.0360; tea = paint(ctx, hl.lathe("tea", [(0, lv - 0.0030), (r - 0.0014, lv - 0.0030), (r + 0.0002, lv), (0, lv)], n=28), "tea")                                                                              # inner wall at 33 mm: r = 36.1 mm
    line = paint(ctx, hl.lathe("line", [(0.0374, 0.0386), (0.0377, 0.0386), (0.0379, 0.0394), (0.0376, 0.0394), (0.0374, 0.0386)], n=30), "tea_ring")                                                                          # it was fuller once
    g = RAD(-62 - turn); d = (math.cos(g), math.sin(g)); w = [(0.0345, 0.0328), (0.0370, 0.0400), (0.0400, 0.0560), (0.0413, 0.0586), (0.0426, 0.0565), (0.0424, 0.0480), (0.0428, 0.0385)]
    st = paint(ctx, hl.tube("string", hl.catmull([(q * d[0], q * d[1], z) for q, z in w], 2), 0.00035, n=4), "string")
    # the tag hangs from the string: 23 x 28 mm, its upper edge at z = 40 mm, in front of the wall; it is a little bent from being wet once
    tag = slab(ctx, "tag", 0.023, 0.028, "teatag", "paper", fn=lambda x, y: (x, -(0.0430 + 0.0020 * np.sin((0.014 - y) / 0.028 * 2.2) * 0.8 - 6.0 * x * x), y + 0.0262), nx=4, ny=4, t=0.0003)
    tag.data.transform(Matrix.Rotation(g + math.pi / 2 + 0.06, 4, "Z")); tag.data.update()
    body = join([b, ear, tea, line, st, tag], "cup_body", c)
    hull = hl.lathe("h", [(0, 0), (0.0205, 0), (0.0350, 0.0205), (0.0420, 0.0580), (0, 0.0580)], n=16, parent=c); hl.update(); ctx.col_hull(hull, c); hl.delete(hull); ctx.col(c, (0.018, 0.006, 0.026), (0.0490, 0, 0.0365)); del body
    ctx.hs(c, {"prop": True, "mass": 0.23, "mat": "ceramic", "collider": "compound", "breakable": True, "name": "cup of cold tea"})
    return root
