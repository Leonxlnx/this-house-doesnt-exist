"""Builds Blender materials from materials/*.json (same source the web app uses)."""
import bpy, json, glob, os, math, re
ROOT = os.environ.get("HOUSE_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))).replace("\\", "/")
_defs = None

def defs():
    global _defs
    if _defs is None:
        raw = {}
        for f in sorted(glob.glob(f"{ROOT}/materials/*.json")):
            try:
                for k, v in json.load(open(f, encoding="utf-8")).items():
                    if isinstance(v, dict): raw[k] = v
            except Exception as e:
                print("BAD MATERIAL FILE", f, e)
        def res(k, depth=0):
            d = dict(raw[k])
            if "extends" in d and depth < 5:
                b = res(d.pop("extends"), depth + 1); b.update(d); return b
            return d
        _defs = {}
        for k in raw:
            try: _defs[k] = res(k)
            except KeyError as e: print("material", k, "extends unknown", e)
    return _defs

def lin(c): return [((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c[:3]] + [1.0]

def _img(path, color):
    p = path if os.path.isabs(path) else f"{ROOT}/{path}"
    if not os.path.exists(p): print("MISSING TEXTURE", p); return None
    im = bpy.data.images.load(p, check_existing=True)
    im.colorspace_settings.name = "sRGB" if color else "Non-Color"
    return im

THICK = 0.15                       # metres: a face hit from inside of a cloth closer than this is its other side (4 mm of wool, or the lining of a curtain)
def cloth_share(name, d):
    """Share of the light that goes through a cloth, type fabric only: "translucency", and where that is missing the name decides (curtains 0.30, shades 0.35, the rest nothing).
    Same rule as clothOf in app/src/world/materials.js. Leaves (type foliage) have their own rule in get()."""
    if d.get("type") != "fabric": return 0.0
    k = d.get("translucency"); k = k if isinstance(k, (int, float)) and not isinstance(k, bool) else 0.30 if re.search("curtain|drape|sheer|voile", name, re.I) else 0.35 if re.search("shade", name, re.I) else 0.0
    return min(max(float(k), 0.0), 0.6)
def brushed(d):
    """Anisotropy 0 to 1, metals only. Same rule as anisoOf in app/src/world/materials.js."""
    return min(float(d.get("anisotropy") or 0), 1.0) if d.get("type", "standard") == "standard" and (d.get("anisotropy") or 0) > 0 and (d.get("metal", 0) > 0.5 or "metal" in (d.get("maps") or {})) else 0.0

def dyed(c):
    """Colour of the light that has gone through a cloth: it met more of the dye than what comes back. Same formula as hlClothTint in app/src/render/glsl.js."""
    m = max(max(c[:3]), 1e-3); return [x * (0.3 + 0.7 * x / m) for x in c[:3]]

def through_cloth(nt, front, colour, k, out):
    """Lets light through a cloth. front: its shader, already darkened by (1 - k), so that front and back together give back no more than the albedo. colour: a socket or (r, g, b).
    Our cloths are closed shells, light has to get through two faces. The one that is hit from inside is clear, so k counts once and not twice; a single sheet works too."""
    N, L = nt.nodes, nt.links; tl, ad = N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeAddShader")
    if isinstance(colour, bpy.types.NodeSocket):          # dyed() with nodes: k * c * (0.3 + 0.7 * c / largest channel)
        sp, m1, m2, m3 = N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath"); m1.operation = m2.operation = "MAXIMUM"; m3.operation = "DIVIDE"; m3.inputs[0].default_value = 0.7
        L.new(colour, sp.inputs[0]); L.new(sp.outputs[0], m1.inputs[0]); L.new(sp.outputs[1], m1.inputs[1]); L.new(m1.outputs[0], m2.inputs[0]); L.new(sp.outputs[2], m2.inputs[1]); L.new(m2.outputs[0], m3.inputs[1])
        a, b, s = [N.new("ShaderNodeVectorMath") for _ in range(3)]; a.operation = "SCALE"; L.new(colour, a.inputs[0]); L.new(m3.outputs[0], a.inputs["Scale"]); b.operation = "ADD"; b.inputs[1].default_value = (0.3, 0.3, 0.3); L.new(a.outputs[0], b.inputs[0])
        s.operation = "MULTIPLY"; L.new(colour, s.inputs[0]); L.new(b.outputs[0], s.inputs[1]); e = N.new("ShaderNodeVectorMath"); e.operation = "SCALE"; e.inputs["Scale"].default_value = k; L.new(s.outputs[0], e.inputs[0]); L.new(e.outputs[0], tl.inputs["Color"])
    else: tl.inputs["Color"].default_value = (*[c * k for c in dyed(colour)], 1)
    L.new(front, ad.inputs[0]); L.new(tl.outputs[0], ad.inputs[1])
    g, lp, near, both, tr, mx = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeLightPath"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader")
    near.operation = "LESS_THAN"; near.inputs[1].default_value = THICK; both.operation = "MULTIPLY"; L.new(lp.outputs["Ray Length"], near.inputs[0]); L.new(near.outputs[0], both.inputs[0]); L.new(g.outputs["Backfacing"], both.inputs[1])
    L.new(both.outputs[0], mx.inputs[0]); L.new(ad.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])

def get(name):
    m = bpy.data.materials.get(name)
    if m: return m
    d = defs().get(name)
    m = bpy.data.materials.new(name)
    if d is None:
        print("UNKNOWN MATERIAL", name); d = {"color": [1, 0, 1]}
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); t = d.get("type", "standard")
    if t == "glass":
        thin = d.get("thin", True); col = lin(d.get("color", [1, 1, 1]))
        tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = col
        if thin:
            gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = d.get("rough", 0.0) if not isinstance(d.get("rough"), list) else d["rough"][0]
            fr = N.new("ShaderNodeFresnel")          # panes are closed boxes: without this the far face counts as "from glass to air" and blocks everything flatter than 46 degrees, the sun too
            ge = N.new("ShaderNodeNewGeometry"); ma = N.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = 1 / 1.45 - 1.45; ma.inputs[2].default_value = 1.45; L.new(ge.outputs["Backfacing"], ma.inputs[0]); L.new(ma.outputs[0], fr.inputs[0])
            mx = N.new("ShaderNodeMixShader"); L.new(fr.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2])
            L.new(mx.outputs[0], out.inputs[0])
        else:
            g = N.new("ShaderNodeBsdfGlass"); g.inputs["Color"].default_value = col; g.inputs["Roughness"].default_value = d.get("rough", 0.0) if not isinstance(d.get("rough"), list) else d["rough"][0]; g.inputs["IOR"].default_value = d.get("ior", 1.5)
            lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader"); ad = N.new("ShaderNodeMath"); ad.operation = "MAXIMUM"
            L.new(lp.outputs["Is Shadow Ray"], ad.inputs[0]); L.new(lp.outputs["Is Diffuse Ray"], ad.inputs[1]); L.new(ad.outputs[0], mx.inputs[0]); L.new(g.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
        return m
    b = N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs[0])
    maps = d.get("maps", {}); vec = None
    if maps or d.get("procedural"):
        tc = N.new("ShaderNodeUVMap"); tc.uv_map = "UVMap"; mp = N.new("ShaderNodeMapping"); s = d.get("size", [1, 1]); s = s if isinstance(s, list) else [s, s]
        mp.inputs["Scale"].default_value = (1 / s[0], 1 / s[1], 1); mp.inputs["Rotation"].default_value = (0, 0, math.radians(d.get("rotate", 0)))
        # rotate first (in metres), then scale: use two mapping nodes when rotated
        if d.get("rotate"):
            r = N.new("ShaderNodeMapping"); r.inputs["Rotation"].default_value = (0, 0, math.radians(d["rotate"])); mp.inputs["Rotation"].default_value = (0, 0, 0)
            L.new(tc.outputs[0], r.inputs[0]); L.new(r.outputs[0], mp.inputs[0])
        else: L.new(tc.outputs[0], mp.inputs[0])
        vec = mp.outputs[0]
    def tex(key, color):
        if key not in maps: return None
        im = _img(maps[key], color)
        if not im: return None
        n = N.new("ShaderNodeTexImage"); n.image = im; L.new(vec, n.inputs[0]); return n
    c = tex("col", True); tint = d.get("tint", [1, 1, 1])
    if c:
        if tint != [1, 1, 1]:
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
            L.new(c.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = lin(tint); L.new(mx.outputs[2], b.inputs["Base Color"])
        else: L.new(c.outputs[0], b.inputs["Base Color"])
        if t in ("foliage", "decal") or d.get("alpha"): L.new(c.outputs[1], b.inputs["Alpha"])
    else: b.inputs["Base Color"].default_value = lin(d.get("color", [0.8, 0.8, 0.8]))
    r = tex("rough", False); rv = d.get("rough", 0.5)
    if r:
        lo, hi = rv if isinstance(rv, list) else (0, 1)
        mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = lo; mr.inputs["To Max"].default_value = hi
        L.new(r.outputs[0], mr.inputs[0]); L.new(mr.outputs[0], b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = rv if not isinstance(rv, list) else sum(rv) / 2
    me = tex("metal", False)
    if me: L.new(me.outputs[0], b.inputs["Metallic"])
    else: b.inputs["Metallic"].default_value = d.get("metal", 0)
    if brushed(d) and "Anisotropic" in b.inputs:                    # brushed metal: the lines run along V of the picture, so the light spreads along U
        tg = N.new("ShaderNodeTangent"); tg.direction_type = "UV_MAP"; tg.uv_map = "UVMap"; L.new(tg.outputs[0], b.inputs["Tangent"])
        b.inputs["Anisotropic"].default_value = brushed(d); b.inputs["Anisotropic Rotation"].default_value = 0.25 if abs(d.get("rotate") or 0) % 180 == 90 else 0.0
    n = tex("nrm", False)
    if n:
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = d.get("normal", 1.0); nm.uv_map = "UVMap"; L.new(n.outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], b.inputs["Normal"])
    b.inputs["IOR"].default_value = d.get("ior", 1.5)
    b.inputs["Coat Weight"].default_value = d.get("clearcoat", 0); b.inputs["Coat Roughness"].default_value = d.get("clearcoatRough", 0.05)
    b.inputs["Sheen Weight"].default_value = d.get("sheen", 0.25 if t == "fabric" else 0)
    if t == "mirror": b.inputs["Metallic"].default_value = 1; b.inputs["Roughness"].default_value = 0.01; b.inputs["Base Color"].default_value = (0.9, 0.92, 0.91, 1)
    if t == "water": b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.333; b.inputs["Roughness"].default_value = 0.0
    if t == "foliage" and d.get("translucency", 0.35) > 0:                 # sun shines through leaves: same share and colour as in the app (app/src/render/glsl.js, HL_FOLIAGE)
        k = d.get("translucency", 0.35); s, tl, ad = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeBsdfTranslucent"), N.new("ShaderNodeAddShader"); s.operation = "MULTIPLY"; s.inputs[1].default_value = (1.05 * k, k, 0.55 * k); col = s.outputs[0]
        if c:
            L.new(b.inputs["Base Color"].links[0].from_socket, s.inputs[0]); a = N.new("ShaderNodeVectorMath"); a.operation = "SCALE"; L.new(col, a.inputs[0]); L.new(c.outputs[1], a.inputs["Scale"]); col = a.outputs[0]        # nothing where the leaf is cut out
        else: s.inputs[0].default_value = b.inputs["Base Color"].default_value[:3]
        L.new(col, tl.inputs[0]); L.new(b.outputs[0], ad.inputs[0]); L.new(tl.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    k = cloth_share(name, d)
    if k > 0:
        base = b.inputs["Base Color"]; col = base.links[0].from_socket if base.is_linked else tuple(base.default_value[:3])
        if base.is_linked: s = N.new("ShaderNodeVectorMath"); s.operation = "SCALE"; s.inputs["Scale"].default_value = 1 - k; L.new(col, s.inputs[0]); L.new(s.outputs[0], base)
        else: base.default_value = (*[x * (1 - k) for x in col], 1)
        through_cloth(nt, b.outputs[0], col, k, out)
    if t in ("emissive", "screen") or d.get("emissive"):
        e = tex("emit", True)
        if e: L.new(e.outputs[0], b.inputs["Emission Color"])
        else: b.inputs["Emission Color"].default_value = lin(d.get("emissive", d.get("color", [1, 1, 1])) if isinstance(d.get("emissive", 0), list) else d.get("color", [1, 1, 1]))
        b.inputs["Emission Strength"].default_value = d.get("strength", 1.0)
    return m
