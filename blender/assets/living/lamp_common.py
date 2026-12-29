"""Shared lamp parts: a linen drum or cone shade with real thickness, rolled edges, wire fitter, bulb and the two light empties.
A shade blocks the bulb (light leaves above and below), a second soft light stands for the glow through the linen."""
import math
import hl
from living_common import join_at
import lean

def shade(ctx, r_low, r_top, h, z0, group, name="shade", fabric="liv_shade", trim="liv_linen_white", n=72, seams=1):
    """Shade standing from z0 to z0+h around the Z axis. Returns the object (materials: linen outside, white inside)."""
    k = 1 if lean._depth[0] else 6; t = 0.0009; out = [(r_low + (r_top - r_low) * i / k, z0 + h * i / k) for i in range(k + 1)]; out_ = [(r + t, z) for r, z in out]; in_ = [(r - t, z) for r, z in out[::-1]]
    s = hl.lathe(name, [*out_, *in_, out_[0]], mat=ctx.mat(fabric), n=n); s.data.materials.append(ctx.mat("liv_shade_in"))
    for f in s.data.polygons:
        c = f.center; f.material_index = 1 if f.normal.x * c.x + f.normal.y * c.y < 0 else 0
    parts = [s]
    for r, z in ((r_low, z0), (r_top, z0 + h)): parts.append(hl.lathe("tape", [(r - 0.0022, z - 0.0012), (r + 0.0022, z - 0.0012), (r + 0.0024, z + 0.0010 if z == z0 else z - 0.0050), (r + 0.0021, z + 0.0055 if z == z0 else z + 0.0012), (r - 0.0022, z + 0.0055 if z == z0 else z + 0.0012), (r - 0.0022, z - 0.0012)], mat=ctx.mat(fabric), n=n))
    for i in range(seams): a = 0.6 + 2 * math.pi * i / max(seams, 1); parts.append(hl.tube("seam", [((r + 0.0012) * math.cos(a), (r + 0.0012) * math.sin(a), z) for r, z in (out[0], out[-1])], 0.0011, mat=ctx.mat(fabric), n=6))
    o = join_at(parts, name); o["group"] = group
    return o

def fitter(ctx, r, z, mat, hub=0.013):
    """Wire spider that carries the shade: ring, three spokes, hub."""
    P = [hl.tube("ring", [(r * math.cos(a), r * math.sin(a), z) for a in [2 * math.pi * i / 40 for i in range(40)]], 0.0013, mat=mat, n=6, closed=True), hl.lathe("hub", [(0.0045, z - 0.0015), (hub, z - 0.0015), (hub, z + 0.0015), (0.0045, z + 0.0015), (0.0045, z - 0.0015)], mat=mat, n=20)]
    for i in range(3): a = 2 * math.pi * i / 3 + 0.4; P.append(hl.tube("spoke", [(hub * 0.8 * math.cos(a), hub * 0.8 * math.sin(a), z), (r * math.cos(a), r * math.sin(a), z)], 0.0013, mat=mat, n=6))
    return P

def bulb(ctx, z, group, parent, s=1.0, at=(0, 0), up=True):
    """Pear-shaped LED bulb, base at z, standing upright."""
    p = [(0, 0), (0.0132, 0), (0.0138, 0.010), (0.0165, 0.020), (0.0225, 0.032), (0.0280, 0.045), (0.0300, 0.058), (0.0288, 0.070), (0.0245, 0.080), (0.0165, 0.0865), (0.0080, 0.0892), (0, 0.0898)]
    b = hl.lathe("bulb", [(r * s, q * s) for r, q in p], (at[0], at[1], z), ctx.mat("liv_bulb"), parent, 28, rot=(0, 0, 0) if up else (180, 0, 0)); b["group"] = group; b.visible_shadow = False
    return b

def lights(ctx, root, z, r, group, watts, at=(0, 0), name="light"):
    """The bulb (0.6 of the power, shaded) and the glow of the linen (0.4, from a sphere a little larger than the shade)."""
    ctx.fx(name, {"light": {"group": group, "type": "point", "size": [0.05, 0.05], "watts": round(watts * 0.6, 2), "kelvin": 2700}}, (*at, z), root)
    ctx.fx(name + "_glow", {"light": {"group": group, "type": "point", "size": [round(2.2 * r, 3)] * 2, "watts": round(watts * 0.4, 2), "kelvin": 2600}}, (*at, z), root)
