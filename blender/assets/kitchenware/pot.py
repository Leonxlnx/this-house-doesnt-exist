"""Pots without their lids (kitchenware/pot_lid is a thing of its own). Origin: middle of the base. Long handle to +X, loop handles at +X and -X.
kind: saucepan (2 qt, 16 cm), saucepan_l (3 qt, 20 cm), stock (8 qt, 24 cm), saute (3 qt, 26 cm), dutch (5.5 qt, 26 cm, enamelled iron, enamel "red" or "teal").
level 0..1 and content fill it (drawn and moved by the app, cookpot.js). The lid lies on it with ctx.place("kitchenware/pot_lid", on=<pot id>, at=(0, 0, lid_z(kind)), params={"kind": kind, "pot": <pot id>})."""
import hl
import cookware_common as cw, cookware_sizes_common as S
META = {"id": "pot", "size": [0.39, 0.21, 0.13], "room": "f1_kitchen"}

def long_handle(k, x, z, L, w=1.0):
    """Cast steel handle on a small foot at the wall point (x, z), ends in an eye to hang it up."""
    st = k.steel(); P = [hl.box("handle", (0.0034, 0.030 * w, 0.021), (x + 0.0006, 0, z), st, None, 0.0012)]; e = L - 0.021
    P.append(cw.bar("handle", [(x + 0.0010, 0, z), (x + 0.012, 0, z + 0.0015), (x + 0.035, 0, z + 0.0085), (x + 0.075, 0, z + 0.0170), (x + 0.120, 0, z + 0.0215), (x + e, 0, z + 0.0230)], [0.0170 * w, 0.0135 * w, 0.0125 * w, 0.0175 * w, 0.0205 * w, 0.0170 * w], [0.0095, 0.0075, 0.0070, 0.0085, 0.0090, 0.0070], st, steps=4, n=12, p=2.8, round_ends=(0, 0)))
    P.append(hl.tube("handle", [(x + e + 0.0085 + 0.0100 * c, 0.0092 * w * s, z + 0.0230) for c, s in hl.circle(1.0, 18)], 0.0034, mat=st, n=8, closed=True)); return P

def loop_handle(k, x, z, half, out, w, t, mat, into=0.0008):
    """Two-footed loop at +X, foot points at y = -half and +half. The feet follow the round wall (radius x) and go `into` it."""
    b = x - half * half / (2 * x) - into
    return cw.bar("loop", [(b, -half, z), (x + 0.010, -half, z + 0.0015), (x + out * 0.72, -half * 0.86, z + 0.0035), (x + out, -half * 0.45, z + 0.0045), (x + out, half * 0.45, z + 0.0045), (x + out * 0.72, half * 0.86, z + 0.0035), (x + 0.010, half, z + 0.0015), (b, half, z)], [w * 1.25, w, w, w, w, w, w, w * 1.25], [t * 1.15, t, t, t, t, t, t, t * 1.15], mat, steps=4, n=10, p=3.0, round_ends=(0, 0))

def build(ctx, seed=0, kind="saucepan", enamel="red", level=0.0, content="water"):
    k = cw.Kit(ctx, seed); d = S.POTS[kind]; root = ctx.root("pot_" + kind); h, sh, G = d["h"], d["shell"], cw.GAP; P = []; H = []
    if kind == "dutch":
        en = ctx.mat("cookware_enamel" if enamel == "red" else "cookware_enamel_teal"); P.append(k.vessel("body", sh, en, ctx.mat("k_enamel_white"), 64, rim=ctx.mat("cookware_iron"))); z = 0.0865; x = S.r_at(sh[0], z)
        for s in (0, 180): P.append(cw.rot(loop_handle(k, x, z, 0.045, 0.033, 0.0190, 0.0110, en, 0.0030), z=s))
        H = [((0.036, 0.112, 0.016), (s * (x + 0.017), 0, z + 0.003 + G)) for s in (-1, 1)]
    else:
        P.append(k.vessel("body", sh, k.steel(), k.satin(), 64)); P.append(hl.lathe("base", [(0, 0.0000), (d["rb"] - 0.0105, 0.0000), (d["rb"] - 0.0098, 0.0004), (d["rb"] - 0.0098, 0.0012), (0, 0.0012)], (0, 0, -0.0003), k.satin(), None, 48)); z = h - (0.0300 if kind != "saute" else 0.0240); x = S.r_at(sh[0], z)
        if kind == "stock":
            for s in (0, 180): P.append(cw.rot(loop_handle(k, x, z, 0.040, 0.034, 0.0135, 0.0065, k.steel()), z=s)); P += [cw.rot(o, z=s) for o in cw.rivets(k, [(d["ri"] - 0.0003, y, z) for y in (-0.040, 0.040)], (-1, 0, 0))]
            H = [((0.036, 0.096, 0.012), (s * (x + 0.018), 0, z + 0.003 + G)) for s in (-1, 1)]
        else:
            L = {"saucepan": 0.170, "saucepan_l": 0.185, "saute": 0.200}[kind]; P += long_handle(k, x, z, L, 1.0 if kind == "saucepan" else 1.12); P += cw.rivets(k, [(S.r_at(sh[1], z) + 0.0002, y, z) for y in (-0.0085, 0.0085)], (-1, 0, 0)); H = [((0.060, 0.022, 0.013), (x + 0.030, 0, z + 0.0055 + G), (0, -11, 0)), ((L - 0.058, 0.026, 0.012), (x + 0.058 + (L - 0.058) / 2, 0, z + 0.0212 + G), (0, -3, 0))]
            if kind == "saute": P.append(cw.rot(loop_handle(k, x, z, 0.030, 0.026, 0.0120, 0.0060, k.steel()), z=180)); H.append(((0.028, 0.072, 0.011), (-(x + 0.014), 0, z + 0.003 + G)))
    o = k.body(root, P, "pot"); o.location = (0, 0, G + (0.0003 if kind != "dutch" else 0)); k.cols_round(root, sh, 12, 0.0045 if kind == "dutch" else 0.0035, H)
    return k.done(root, d["mass"], "metal", d["name"], "compound", behavior="cookpot", container={"capacity": d["litres"], "inner": [round(S.r_at(sh[1], d["floor"] + 0.012), 4), round(d["ri"], 4), round(d["depth"], 4)], "base": round(d["floor"] + G, 4), "profile": S.filled(sh[1], d["floor"], G), "content": content, "level": level})
