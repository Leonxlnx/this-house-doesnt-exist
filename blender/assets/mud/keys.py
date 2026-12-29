"""Keys that hang from a hook, every key its own mesh on the split ring. kind: house (front door, back door, letter box, brass tag; the key_front mesh carries "key_front_door", door_lock.js finds it there) | second (garage door and padlock on a webbing loop) | car (Brenner remote with btn_lock, btn_unlock, btn_trunk, btn_horn and one key).
Origin: the point of the ring that rests on the hook, front -Y, wall behind at +Y. The ring lies in XZ, its wire goes through the holes: the keys hang turned by about 56 degrees, side by side.
Put the whole ring on its hook turned by about -25 degrees (rot of the item): then the flat sides look into the room."""
import sys, math, hl
sys.path.insert(0, hl.ROOT + "/blender/assets/mud")
import laundry_mud_kit as mk
from mathutils import Matrix
lm, kc, rc, ac = mk.lm, mk.kc, mk.rc, mk.ac
META = {"id": "keys", "size": [0.040, 0.026, 0.080], "room": "f1_mudhall"}
R, FLAT, AX = 0.0150, 0.0012, 0.0026                # split ring: middle radius, radial and axial thickness of the pair of coils
RC = R - FLAT / 2; HOLE = 0.0039                    # middle of the ring below the hook, radius of the hole in a key

def split_ring(ctx, parent):
    pts = []
    for i in range(81): t = i / 80; a = 2 * math.pi * 2 * t + 0.9; pts.append((R * math.sin(a), 0.00068 * (1 if t > 0.53 else -1 if t < 0.47 else (t - 0.5) / 0.03), -RC + R * math.cos(a)))
    return hl.sweep("ring", pts, hl.rounded_rect(FLAT, 0.0013, 0.0003, 1), (0, 0, 0), ctx.mat("nickel_brushed"), parent, up=(0, 1, 0))

def bow(kind):
    """Outline of the grip, hole at (0, 0), and the height of the shoulder."""
    if kind == "kw": p = [(0.0060, 0.0060), (0.0104, 0.0030), (0.0125, -0.0024), (0.0125, -0.0098), (0.0092, -0.0140), (0.0066, -0.0172)]; top = -0.0172
    elif kind == "sc": p = [(0.0075, 0.0052), (0.0112, 0.0022), (0.0118, -0.0030), (0.0112, -0.0096), (0.0072, -0.0146), (0.0056, -0.0165)]; top = -0.0165
    else: p = [(0.0054, 0.0050), (0.0090, 0.0006), (0.0098, -0.0052), (0.0084, -0.0106), (0.0050, -0.0140), (0.0046, -0.0148)]; top = -0.0148
    half = [(x, z) for x, _, z in hl.catmull([(x, 0, z) for x, z in p], 4)]; return [(-x, z) for x, z in half[::-1]] + half, top          # clockwise from the lower left; extrude does not mind

def key(ctx, name, kind, mat, L, cuts, parent, w=0.0082, t=0.0021):
    """One key, hole at the origin, hanging along -Z, flat side to -Y. cuts: depth in mm of the five bites, the blade is milled on both sides."""
    m = ctx.mat(mat); o, top = bow(kind); head = hl.extrude("key", o, t, (0, t / 2, 0), m, None, 0.00035, 2, plane="xz", holes=[hl.circle(HOLE, 18)]); step = (L - 0.0100) / len(cuts); E = [(0.0, 0.0), (0.0030, 0.0)]
    for i, d in enumerate(cuts): c = 0.0050 + step * (i + 0.5); d = d / 1000; E += [(c - 0.0005 - d * 0.55, 0.0) if not i else None, (c - 0.0005, d), (c + 0.0005, d), (c + step / 2, min(d, (cuts[i + 1] if i + 1 < len(cuts) else 0) / 1000) * 0.45)]
    E = [e for e in E if e]; E += [(L - 0.0045, 0.0004), (L, 0.0046)]; b0 = min(w / 2, 0.0043); S = []
    for i, (s, d) in enumerate(E):                  # section: bitten edge at -x, back at +x, a groove 0.55 deep on each side towards the back
        l, r = -w / 2 + d, w / 2 - (0.0022 if i == len(E) - 1 else 0.0); h = t / 2 * (0.6 if i == len(E) - 1 else 1); g = 0.00055; z = top + 0.0012 - s; u, v = 0.0004, 0.0020; u, v = max(u, l + 0.0004), max(v, l + 0.0009)
        S.append([(l, -h * 0.55, z), (l + 0.0005, -h, z), (u, -h, z), (u + 0.0002, -h + g, z), (v, -h + g, z), (v + 0.0002, -h, z), (r - 0.0002, -h, z), (r, -h + 0.0002, z), (r, h - 0.0002, z), (r - 0.0002, h, z), (0.0032, h, z), (0.0030, h - g, z), (0.0016, h - g, z), (0.0014, h, z), (max(l + 0.0006, 0.0006) if l > 0.0 else l + 0.0005, h, z), (l, h * 0.55, z)][::1])
    P = [head, ac.skin(ctx, "key", S[::-1], mat, angle=35)]
    if kind == "kw": P.append(hl.extrude("key", hl.rounded_rect(0.0150, 0.0062, 0.0014, 3), t + 0.00024, (0, t / 2 + 0.00012, -0.0092), m, None, 0.0001, 1, plane="xz"))
    return ac.one(P, name, parent)

def thread(phi, turn, t):
    """Where the middle of the hole goes, seen from the wire at phi: the flat double wire crosses a plate of thickness t, the plate drops until its hole rests on the wire. (x, z) in the plane of the ring, and the room that is left."""
    a, b = math.radians(phi), math.radians(turn); C, S = math.cos(b), math.sin(b); Q = []
    for i in range(-300, 301):
        s = i * 3e-5; g = a + s / R
        for ra in (-FLAT / 2, FLAT / 2):
            for y in (-AX / 2, AX / 2):
                x, z = (R + ra) * math.sin(g) - R * math.sin(a), -(R + ra) * math.cos(g) + R * math.cos(a)
                if abs(y * C - x * S) <= t / 2 + 0.0001: Q.append((x * C + y * S, z))
    u = (min(q[0] for q in Q) + max(q[0] for q in Q)) / 2; far = lambda z: max(math.hypot(q[0] - u, q[1] - z) for q in Q); z = min((i * 5e-5 for i in range(-80, 80)), key=far); room = HOLE - far(z)
    while far(z - 2e-5) < HOLE - 0.00005: z -= 2e-5
    return u * C, u * S, z, room

def spot(phi, turn, t):
    x, y, z, room = thread(phi, turn, t); a = math.radians(phi); assert room > 0, f"wire does not fit through the hole at {phi}: {room * 1000:.2f} mm"
    return Matrix.Translation((R * math.sin(a) + x, y, -RC - R * math.cos(a) + z))

def hang(o, phi, turn, lean=0.0, t=0.0021):
    """Threads a plate onto the ring: phi degrees from its lowest point, turned about the vertical so that the wire passes through the hole."""
    o.data.transform(spot(phi, turn, t) @ Matrix.Rotation(math.radians(lean), 4, "Y") @ Matrix.Rotation(math.radians(turn), 4, "Z")); o.data.update(); return o

def plate_tag(ctx, name, r, mat, parent):
    """Round brass tag with a raised rim."""
    m = ctx.mat(mat); z = -r + 0.0058; o = hl.extrude("tag", [(x, y + z) for x, y in hl.circle(r, 40)], 0.0013, (0, 0.00065, 0), m, None, 0.0003, 2, plane="xz", holes=[hl.circle(HOLE - 0.0002, 16)]); P = [o]
    for s in (-1, 1): P.append(hl.tube("tag", [((r - 0.0016) * math.cos(a), s * 0.0007, z + (r - 0.0016) * math.sin(a)) for a in [2 * math.pi * i / 40 for i in range(40)]], 0.00042, mat=m, n=5, closed=True))
    return ac.one(P, name, parent)

def webbing(ctx, parent):
    """Key loop of cotton webbing in a steel clamp with an eye."""
    s = ctx.mat("nickel_brushed"); P = [hl.extrude("loop", [(-0.0054, -0.0100), (0.0054, -0.0100), (0.0054, 0.0), (0.0036, 0.0046), (0, 0.0058), (-0.0036, 0.0046), (-0.0054, 0.0)], 0.0016, (0, 0.0008, 0), s, None, 0.0003, 1, plane="xz", holes=[hl.circle(HOLE, 16)]), hl.box("loop", (0.0268, 0.0062, 0.0130), (0, 0, -0.0160), s, None, 0.0013, 2)]
    pts = [(0, -0.0010, -0.0200), (0, -0.0016, -0.0400), (0, -0.0034, -0.0700), (0, -0.0062, -0.0980), (0, -0.0056, -0.1100), (0, 0.0000, -0.1150), (0, 0.0056, -0.1100), (0, 0.0062, -0.0980), (0, 0.0034, -0.0700), (0, 0.0016, -0.0400), (0, 0.0010, -0.0200)]
    P.append(hl.sweep("loop", hl.catmull(pts, 4), hl.rounded_rect(0.0252, 0.0014, 0.0005, 1), (0, 0, 0), ctx.mat("laundry_mud_ticking"), None, up=(1, 0, 0) if False else (0, 1, 0), smooth_angle=hl.RAD(60))); return ac.one(P, "loop", parent)

def pebble(w0, w1, h, inset, z, n=40):
    """Outline of the remote, wider above: superellipse, counter-clockwise."""
    out = []
    for i in range(n): a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); y = (h / 2 - inset) * math.copysign(abs(s) ** (2 / 3.0), s); k = (y / h + 0.5); out.append((((w1 + (w0 - w1) * k) / 2 - inset) * math.copysign(abs(c) ** (2 / 2.7), c), y, z))
    return out

def remote(ctx, parent):
    """Remote of the Brenner: soft black shell in two halves, bright bar with the eye on top, four buttons with signs."""
    W0, W1, H, T = 0.0390, 0.0330, 0.0640, 0.0128; b = "laundry_mud_fob"; P = []; g = -0.0062 - H / 2           # the eye sits 6 mm above the shell
    low = [pebble(W0, W1, H, q, z) for q, z in ((0.0050, 0.0), (0.0020, 0.0008), (0.0005, 0.0028), (0.0, 0.0056), (0.0003, 0.0061))]; up = [pebble(W0, W1, H, q, z) for q, z in ((0.0003, 0.0064), (0.0, 0.0069), (0.0004, 0.0096), (0.0016, 0.0114), (0.0044, 0.0125), (0.0090, T))]
    P += [ac.skin(ctx, "remote", low, b, angle=60), ac.skin(ctx, "remote", [pebble(W0, W1, H, 0.0011, z) for z in (0.0060, 0.0065)], "laundry_mud_void", cap0=False, cap1=False), ac.skin(ctx, "remote", up, b, angle=60)]
    m = Matrix.Translation((0, T / 2, g)) @ Matrix.Rotation(math.radians(90), 4, "X")
    for p in P: p.data.transform(m)
    s = ctx.mat("laundry_mud_ring"); P.append(hl.extrude("remote", [(-0.0058, -0.0090), (0.0058, -0.0090), (0.0058, 0.0010), (0.0038, 0.0050), (0, 0.0062), (-0.0038, 0.0050), (-0.0058, 0.0010)], 0.0040, (0, 0.0020, 0), s, None, 0.0008, 2, plane="xz", holes=[hl.circle(HOLE, 16)])); P.append(hl.box("remote", (0.0200, 0.0052, 0.0046), (0, 0, -0.0080), s, None, 0.0012, 2))
    o = ac.one(P, "remote", parent); lm.prints(ctx, "remote_name", [("brenner", 0, -T / 2 - 0.00012, g - 0.0225)], o); B = []
    for i, (n, cell, label) in enumerate((("btn_lock", "fob_lock", "lock"), ("btn_unlock", "fob_unlock", "unlock"), ("btn_trunk", "fob_trunk", "trunk"), ("btn_horn", "fob_horn", "panic"))):
        z = g + 0.0185 - 0.0112 * i; k = hl.extrude(n, hl.rounded_rect(0.0185 - 0.0010 * i, 0.0090, 0.0040, 5), 0.0014, (0, 0, 0), ctx.mat("laundry_mud_fob" if i < 3 else "k_silicone_red"), None, 0.0005, 2, plane="xz"); B.append((k, n, cell, label, z, -T / 2 + 0.0004))
    return o, B

BITE = ((1.2, 2.6, 0.8, 2.2, 1.6), (0.6, 2.0, 2.8, 1.0, 1.8), (1.0, 0.6, 1.5, 0.7), (2.2, 1.0, 1.8))

def build(ctx, seed=0, kind="house"):
    root = ctx.root("keys_" + kind); split_ring(ctx, root); more = {}
    if kind == "house":
        ctx.hs(hang(key(ctx, "key_front", "kw", "metal_brass_polished", 0.0290, BITE[0], root), -13, 57, 1.0), {"part": "key_front", "key": "key_front_door"}); hang(key(ctx, "key_back", "sc", "nickel_brushed", 0.0300, BITE[1], root), 13, 55, -1.5); hang(key(ctx, "key_mail", "s", "metal_brass_aged", 0.0190, BITE[2], root, 0.0064, 0.0018), 38, 57, -3.0, 0.0018); hang(plate_tag(ctx, "tag", 0.0135, "metal_brass_aged", root), -38, 56, 2.5, 0.0013)
        size, z, mass, name = (0.033, 0.024, 0.076), -0.038, 0.046, "house keys"
    elif kind == "second":
        hang(key(ctx, "key_garage", "sc", "nickel_brushed", 0.0290, BITE[1], root), -30, 57, 2.0); hang(key(ctx, "key_padlock", "s", "metal_brass_aged", 0.0200, BITE[3], root, 0.0070, 0.0020), -8, 55, 0.5, 0.0020); hang(webbing(ctx, root), 22, 56, -1.0, 0.0016)
        size, z, mass, name = (0.036, 0.028, 0.145), -0.0725, 0.038, "spare keys"
    else:
        hang(key(ctx, "key_car", "kw", "nickel_brushed", 0.0300, BITE[3], root), -34, 57, 2.0); o, B = remote(ctx, root); f = 8; hang(o, f, 56, 0.0, 0.0040); Q = spot(f, 56, 0.0040) @ Matrix.Rotation(hl.RAD(56), 4, "Z")
        for c in list(o.children): c.data.transform(Q); c.data.update()
        for k, n, cell, label, zz, yy in B:
            k.parent = root; p = Q @ hl.Vector((0, yy, zz)); k.location = p; k.rotation_euler = (0, 0, hl.RAD(56)); lm.prints(ctx, n + "_sign", [(cell, 0, -0.00152, 0, 0.85)], k); ctx.hs(k, {"joint": "press", "axis": "y", "depth": 0.0006, "name": label, "feel": "button", "part": n}); ctx.col(k, (0.0180, 0.0020, 0.0088), (0, -0.0010, 0))
        size, z, mass, name = (0.032, 0.033, 0.100), -0.050, 0.082, "car keys"; more = {"part": "car_key", "behavior": "car_fob"}
    ctx.col(root, size, (0, 0, z)); kc.prop(ctx, root, mass, "metal", name, "compound", hang=[0, 0, 0], **more); return root
