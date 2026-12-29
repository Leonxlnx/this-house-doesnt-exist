"""Lightmap layout in plain numpy: triangles -> charts -> one packed atlas per room. No Blender calls, so it can be tested alone.

How charts are made
  * Vertices of a part at the same place are one (0.1 mm), also along hard edges.
  * Every triangle is projected along the main axis of its geometric normal, in the axes of its own object (a turned chair keeps straight charts).
    Connected triangles with the same main axis are one chart.
  * Mouldings, rails and rounded edges: long narrow strips that turn into each other softly become one chart, seen from their middle direction.
    Alone they would be one or two texels wide, and every strip would keep its own noise.
  * Strips thinner than THIN (bevels, board edges) get no chart: they borrow the texels at the edge of the chart they are connected to.
  * Coplanar neighbours (floor boards, tiles, the parts of a shaker front) become one chart, so light runs across the joints without a break.
  * Charts that fill their box badly (frames, handrails, stair skirts) are turned to the angle of their long edges and cut into pieces.
  * Islands smaller than TINY (screws, letters, hinges) share one chart per direction and 8 cm cell. The outermost surface wins.
  * Corner UVs lie on texel centres: bilinear filtering never reads outside of its own chart.
The bake target holds the triangles of every chart sorted from the back to the front: Blender's baker lets the last triangle win a texel.
"""
import math
import numpy as np

TINY, CELL, THIN = 0.060, 0.080, 0.006
COPLANAR, TOUCH, FILL = 0.012, 0.012, 0.55
STRIP, SOFT, SPREAD = 0.080, 0.64, 0.5      # widest strip of a moulding in metres, least cosine between neighbouring strips, least cosine to the middle direction
SHEET = 32                         # texels across the short side of a sheet of paper: with less, light comes in squares
NOWHERE = 1.0                      # texels from the lower left corner: the middle of four texels that no chart uses

def components(n, a, b):
    """Connected components of n things joined by pairs (a, b): label per thing (the smallest member)."""
    lab = np.arange(n)
    while len(a):
        la, lb = lab[a], lab[b]; m = la != lb
        if not m.any(): break
        a, b = a[m], b[m]; hi, lo = np.maximum(la[m], lb[m]), np.minimum(la[m], lb[m]); np.minimum.at(lab, hi, lo)
        while True:
            l2 = lab[lab]
            if np.array_equal(l2, lab): break
            lab = l2
    return lab

def compact(lab):
    u, inv = np.unique(lab, return_inverse=True); return inv.reshape(-1), len(u)

def group_min(v, g, n): o = np.full(n, np.inf); np.minimum.at(o, g, v); return o
def group_max(v, g, n): return -group_min(-v, g, n)

class Layout:
    """Result: uv (T,3,2) in 0..1 with v up, size, order (triangles of the bake target, back to front), uv_bake, stats."""

def _weld(P, part):
    """Vertex numbers by place, for every part of its own. Meshes with hard edges have two vertices there, and a moulding would fall into strips of one or two texels that are all smoothed alone."""
    q = np.rint(P.reshape(-1, 3).astype(np.float64) * 1e4).astype(np.int64) & 0x1FFFFF; _, v = np.unique(q[:, 0] << 42 | q[:, 1] << 21 | q[:, 2], return_inverse=True); _, v = np.unique(v.reshape(-1) * (int(part.max()) + 1) + np.repeat(part, 3), return_inverse=True); return v.reshape(-1, 3)

def _strips(Q, n, area, A, B, EL, ch, nc, skip):
    """Joins the strips of mouldings. Returns (new chart per triangle, number of its frame per triangle or -1, frames): in that frame the strips are seen along +z."""
    lo = np.stack([group_min(Q[..., k].min(1), ch, nc) for k in range(3)], 1); hi = np.stack([group_max(Q[..., k].max(1), ch, nc) for k in range(3)], 1); long = (hi - lo).max(1); ca = np.bincount(ch, weights=area, minlength=nc); wide = ca / np.maximum(long, 1e-9)
    ok = (wide < STRIP) & (long > 4 * wide); ok[ch[skip]] = False; a, b = ch[A], ch[B]; m = (a != b) & ok[a] & ok[b]; turn, frames = np.full(len(ch), -1), []
    if not m.any(): return ch, turn, frames
    a, b, el, dot = np.minimum(a, b)[m], np.maximum(a, b)[m], EL[m], (n[A[m]] * n[B[m]]).sum(1); key, inv = np.unique(a.astype(np.int64) * nc + b, return_inverse=True); inv = inv.reshape(-1); common = np.bincount(inv, weights=el); soft = np.bincount(inv, weights=el * dot) / np.maximum(common, 1e-12); a, b = key // nc, key % nc
    good = np.nonzero((common > 0.6 * np.minimum(long[a], long[b])) & (soft > SOFT))[0]; o = np.argsort(ch, kind="stable"); st = np.searchsorted(ch[o], np.arange(nc + 1)); groups, home = {}, {}
    def group(c):
        if c not in home: t = o[st[c]:st[c + 1]]; home[c] = c; groups[c] = ([c], np.unique(n[t].round(2), axis=0), (n[t] * area[t, None]).sum(0))
        return home[c]
    for i in good[np.argsort(-common[good])]:
        x, y = group(int(a[i])), group(int(b[i]))
        if x == y: continue
        (cx, nx, sx), (cy, ny, sy) = groups[x], groups[y]; mid = sx + sy; mid = mid / max(np.linalg.norm(mid), 1e-12)
        if min((nx @ mid).min(), (ny @ mid).min()) < SPREAD: continue
        groups[x] = (cx + cy, np.concatenate((nx, ny)), sx + sy); del groups[y]
        for c in cy: home[c] = x
    new = ch.copy()
    for x, (cs, _, mid) in groups.items():
        if len(cs) < 2: continue
        t = np.concatenate([o[st[c]:st[c + 1]] for c in cs]); mid = mid / np.linalg.norm(mid); e = (np.roll(Q[t], -1, 1) - Q[t]).reshape(-1, 3); e = e[np.argmax((e * e).sum(1))]; e = e - mid * (e @ mid); e = e / max(np.linalg.norm(e), 1e-12)
        side = np.cross(mid, e) * min(area[t].sum() / max((area[t] * (n[t] @ mid)).sum(), 1e-12), 1.6); new[t] = x; turn[t] = len(frames); frames.append(np.stack((e, side, mid), 1).astype(Q.dtype))          # stretched across, so that slanted strips keep their texels
    return new, turn, frames

def _start(P, part, frames, planar, kind):
    """Triangles -> connected pieces that look the same way."""
    V = _weld(P, part); T = len(P); F = frames.astype(np.float32)[part]; P = P.astype(np.float32); Q = np.einsum("tci,tij->tcj", P, F)            # positions in the axes of the part
    n = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); ln = np.linalg.norm(n, axis=1); area = ln / 2; n /= np.maximum(ln, 1e-20)[:, None]
    ax = np.argmax(np.abs(n) * [1.0, 1.0005, 1.001], axis=1); neg = n[np.arange(T), ax] < 0; isp = planar[part]
    d = ax * 2 + neg; d[isp] = 4                                                    # 0..5 = +x -x +y -y +z -z
    # ---- edges shared by two triangles
    e = np.concatenate([V[:, [0, 1]], V[:, [1, 2]], V[:, [2, 0]]]); et = np.tile(np.arange(T), 3); pe = np.concatenate([P[:, [0, 1]], P[:, [1, 2]], P[:, [2, 0]]])
    key = np.minimum(e[:, 0], e[:, 1]).astype(np.int64) * (int(V.max()) + 1) + np.maximum(e[:, 0], e[:, 1]); o = np.argsort(key, kind="stable"); same = key[o][1:] == key[o][:-1]
    A, B = et[o][:-1][same], et[o][1:][same]; EL = np.linalg.norm(pe[o][:-1][same][:, 1] - pe[o][:-1][same][:, 0], axis=1); del e, pe, key
    if kind is not None: m = kind[A] == kind[B]; A, B, EL = A[m], B[m], EL[m]
    # ---- islands and tiny ones
    isl, ni = compact(components(T, A, B)); lo = np.stack([group_min(Q[..., k].min(1), isl, ni) for k in range(3)], 1); hi = np.stack([group_max(Q[..., k].max(1), isl, ni) for k in range(3)], 1)
    tiny = ((hi - lo).max(1) < TINY)[isl] & ~isp; k = d[A] == d[B]; ch = components(T, A[k], B[k]).astype(np.int64)
    if tiny.any():                                                                  # tiny islands: part + cell + direction
        cell = np.floor((lo + hi) / 2 / CELL).astype(np.int64)[isl]; h = ((cell[:, 0] * 73856093) ^ (cell[:, 1] * 19349663) ^ (cell[:, 2] * 83492791)) & 0xFFFFFFF
        ch[tiny] = -1 - ((part[tiny].astype(np.int64) * 2 ** 31 + h[tiny]) * 8 + d[tiny]) * 2 - (0 if kind is None else kind[tiny])
    if isp.any(): ch[isp] = -(2 ** 62) + part[isp]
    ch, nc = compact(ch); ch, turn, turned = _strips(Q, n, area, A, B, EL, ch, nc, tiny | isp); ch, nc = compact(ch); return P, Q, n, area, d, isp, A, B, EL, tiny, turn, turned, ch, nc

def pieces(P, part, frames, planar):
    """The pieces charts are made of, to judge them before the layout: (piece per triangle, number of pieces, area and world normal per triangle)."""
    _, _, n, area, *_, ch, nc = _start(P, part, frames, planar, None); return ch, nc, area, np.einsum("tij,tj->ti", frames.astype(np.float32)[part], n)

def layout(P, part, frames, density, planar, size, pad=2, grow=0.02, kind=None, thin_density=16.0, least=0.8, sheet=None, flat=None):
    """P (T,3,3) world positions. part (T) part number.
    frames (parts,3,3): columns = projection axes in the world. density (parts): texels per metre. planar (parts): project as one sheet along the third axis.
    size: atlas edge in texels, or a list of allowed sizes (the smallest one that keeps the share `least` of the wanted density is taken).
    kind (T, 0 or 1): 1 = surfaces that only show when something is open. They get charts of their own with thin_density texels per metre.
    sheet (T): number of the sheet of paper a triangle belongs to, -1 = none (thin.py). A chart that is one sheet and nothing else gets at least SHEET texels across.
    The border of `pad` texels at the lower left corner stays free: assemble.py points hidden surfaces there (NOWHERE)."""
    T = len(P); P, Q, n, area, d, isp, A, B, EL, tiny, turn, turned, ch, nc = _start(P, part, frames, planar, kind); turned = np.concatenate((np.identity(3, np.float32)[None], np.array(turned, np.float32).reshape(-1, 3, 3))); straight = Q; m = turn >= 0; d[m] = 4; Q = Q.copy(); Q[m] = np.einsum("tci,tij->tcj", Q[m], turned[turn[m] + 1]); kind = np.zeros(T, np.int8) if kind is None else kind.astype(np.int8); dt = np.where(kind > 0, np.minimum(density[part], thin_density), density[part]); first = np.zeros(nc, np.int64); first[ch] = np.arange(T); cd, cp = d[first], np.where(turn[first] >= 0, len(density) + np.arange(nc), part[first])          # turned charts have a direction of their own: never coplanar with others
    if flat is not None and (~np.isnan(flat[:, 0, 0])).any():                       # cloth that brings its own cut: metres along the cloth, layer n of it lies n * 10 m away in V
        fl = np.nonzero(~np.isnan(flat[:, 0, 0]))[0]; q = np.rint(flat[fl, :, 1] / 10); side = q.max(1).astype(np.int64); own = np.concatenate([flat[fl], np.zeros((len(fl), 3, 1))], 2); own[..., 1] -= q * 10; own[..., 0] += 100.0 * (side - 1)[:, None]; Q[fl] = own; straight = straight.copy(); straight[fl] = own; d[fl] = 4; turn[fl] = -1; tiny[fl] = False; isp = isp.copy(); isp[fl] = True
        ch[fl] = nc + np.unique(part[fl] * 64 - side, return_inverse=True)[1].reshape(-1); ch, nc = compact(ch); dt[fl] = density[part[fl]] * np.where(side < 0, 0.5, 1.0); first = np.zeros(nc, np.int64); first[ch] = np.arange(T); lone = np.zeros(T, bool); lone[fl] = True; cd, cp = d[first], np.where((turn[first] >= 0) | lone[first], len(density) + np.arange(nc), part[first])
    U = np.array([1, 0, 0]); W = np.array([2, 2, 1])                                # the two axes a direction is projected on
    def bounds(tri, c, m):
        a = d_axis[c]; u = np.take_along_axis(Q[tri], U[a][:, None, None], 2)[..., 0]; v = np.take_along_axis(Q[tri], W[a][:, None, None], 2)[..., 0]
        return np.stack([group_min(u.min(1), c, m), group_min(v.min(1), c, m), group_max(u.max(1), c, m), group_max(v.max(1), c, m)], 1)
    d_axis = cd // 2; box = bounds(np.arange(T), ch, nc); depth = Q[np.arange(T), :, d // 2].mean(1) * np.where(d % 2, -1, 1)
    # ---- thin strips borrow from a neighbour
    home = np.arange(nc); thin = np.minimum(box[:, 2] - box[:, 0], box[:, 3] - box[:, 1]) < THIN; thin &= ~np.isin(np.arange(nc), ch[tiny]) if tiny.any() else True
    ca, cb = ch[A], ch[B]; m = ca != cb; ca, cb, el = np.concatenate([ca[m], cb[m]]), np.concatenate([cb[m], ca[m]]), np.concatenate([EL[m], EL[m]])
    solid = ~thin
    for _ in range(4):
        m = ~solid[ca] & solid[cb]
        if not m.any(): break
        k2 = ca[m] * nc + cb[m]; uq, inv = np.unique(k2, return_inverse=True); w = np.bincount(inv.reshape(-1), weights=el[m]); o = np.argsort(w); c, t = uq[o] // nc, uq[o] % nc
        home[c] = home[t]; solid[c] = True                                          # the longest common edge comes last and wins
    guest = home[ch] != ch; Q[guest] = np.einsum("tci,tij->tcj", straight[guest], turned[turn[first[home[ch[guest]]]] + 1])          # in the axes of the chart they borrow from
    # ---- coplanar neighbours
    carea = np.bincount(ch, weights=area, minlength=nc); final = home.copy(); own = np.nonzero(home == np.arange(nc))[0]; cz = np.bincount(ch, weights=depth * area, minlength=nc) / np.maximum(carea, 1e-12)
    merged = _merge(own, cp, cd + 8 * kind[first], box, cz, carea); final[own] = merged; final = final[home]
    ch, nc2 = compact(final[ch]); first = np.zeros(nc2, np.int64); m = np.nonzero(~guest)[0]; first[ch[m]] = m; a = (d[first] // 2)[ch]
    uv = np.stack([np.take_along_axis(Q, ax2[a][:, None, None], 2)[..., 0] for ax2 in (U, W)], 2).astype(np.float64)                # every corner on the plane of its chart
    ch, nc2 = compact(_tighten(uv, ch, nc2, guest, area, dt, isp)); first = np.zeros(nc2, np.int64); first[ch[m]] = m; cpart = part[first]
    box = np.stack([group_min(uv[m, :, 0].min(1), ch[m], nc2), group_min(uv[m, :, 1].min(1), ch[m], nc2), group_max(uv[m, :, 0].max(1), ch[m], nc2), group_max(uv[m, :, 1].max(1), ch[m], nc2)], 1)
    # ---- texels
    dens = dt[first]
    w, h = box[:, 2] - box[:, 0], box[:, 3] - box[:, 1]; sizes = size if isinstance(size, (list, tuple)) else [size]; floor = None
    if sheet is not None: s0, s1 = group_min(sheet[m].astype(float), ch[m], nc2), group_max(sheet[m].astype(float), ch[m], nc2); one = (s0 == s1) & (s0 >= 0) & (kind[first] == 0); floor = np.where(one, (SHEET - 1) / np.maximum(np.minimum(w, h), 1e-6), 0); floor[floor * np.maximum(w, h) > 4 * SHEET] = 0          # tiles joined to a wall are no single sheets
    for S in sizes:
        if floor is not None: need = float((np.ceil(w * floor + 1 + pad) * np.ceil(h * floor + 1 + pad))[floor > 0].sum()); floor_S = floor * min(1.0, math.sqrt(0.06 * S * S / max(need, 1.0)))          # all paper together: 6 % of the map at most
        k, X, Y, rw, rh, rot = _fit(w, h, dens, S, pad, floor_S if floor is not None else None)
        if k >= least or S == sizes[-1]: break
    # ---- uv of every corner
    u, v = uv[..., 0], uv[..., 1]
    u = np.clip((u - box[ch, 0][:, None]) / np.maximum(w[ch], 1e-6)[:, None], 0, 1); v = np.clip((v - box[ch, 1][:, None]) / np.maximum(h[ch], 1e-6)[:, None], 0, 1)
    r = rot[ch]; u, v = np.where(r[:, None], v, u), np.where(r[:, None], u, v)
    def place(g): return np.stack([(X[ch][:, None] + 0.5 + g[0] * (rw[ch] - 1)[:, None]) / S, (Y[ch][:, None] + 0.5 + g[1] * (rh[ch] - 1)[:, None]) / S], 2)
    R = Layout(); R.uv = place((u, v)).astype(np.float32); R.size = S
    gx, gy = grow / np.maximum(rw[ch] - 1, 1)[:, None], grow / np.maximum(rh[ch] - 1, 1)[:, None]
    b = np.nonzero(~guest)[0]; o = b[np.lexsort((depth[b], ch[b]))]; R.order = o; R.uv_bake = place((u + (u - 0.5) * 2 * gx, v + (v - 0.5) * 2 * gy))[o].astype(np.float32)
    R.chart = ch; R.chart_part = cpart; R.chart_kind = kind[first]; R.scale = k; R.rects = np.stack([X, Y, rw, rh], 1).astype(np.int32); used = float((rw * rh).sum()) / S / S
    R.stats = {"triangles": T, "charts": int(nc2), "size": S, "scale": round(float(k), 3), "used": round(used, 3), "tiny": int(tiny.sum()), "borrowed": int(guest.sum()), "mouldings": len(turned) - 1, "sheets": int((floor > 0).sum()) if floor is not None else 0, "area_m2": round(float(area.sum()), 1)}
    return R

def _merge(own, cp, cd, box, cz, carea):
    """Joins coplanar, touching charts of one part and direction. Returns the new representative per chart in `own`."""
    rep = np.arange(len(own)); g = cp[own].astype(np.int64) * 32 + cd[own]; order = np.argsort(g, kind="stable"); gs = g[order]; cut = np.nonzero(np.diff(gs))[0] + 1
    for ix in np.split(order, cut):
        if len(ix) < 2: continue
        c = own[ix]; b, z, ar = box[c], cz[c], carea[c]; o = np.argsort(b[:, 0]); ix, c, b, z, ar = ix[o], c[o], b[o], z[o], ar[o]; pa, pb = [], []; n = len(ix)
        for s in range(0, n, 512):
            q = slice(s, min(s + 512, n)); last = np.searchsorted(b[:, 0], b[q, 2].max() + TOUCH, "right"); t = slice(s, last)
            hit = (b[t, 0][None] <= b[q, 2][:, None] + TOUCH) & (b[t, 2][None] >= b[q, 0][:, None] - TOUCH) & (b[t, 1][None] <= b[q, 3][:, None] + TOUCH) & (b[t, 3][None] >= b[q, 1][:, None] - TOUCH) & (np.abs(z[t][None] - z[q][:, None]) < COPLANAR)
            i, j = np.nonzero(hit); k = j > i; pa.append(i[k] + s); pb.append(j[k] + s)
        pa, pb = np.concatenate(pa), np.concatenate(pb)
        if not len(pa): continue
        lab, nl = compact(components(n, pa, pb)); mb = np.stack([group_min(b[:, 0], lab, nl), group_min(b[:, 1], lab, nl), group_max(b[:, 2], lab, nl), group_max(b[:, 3], lab, nl)], 1)
        cnt = np.bincount(lab, minlength=nl); fill = np.bincount(lab, weights=ar, minlength=nl) / np.maximum((mb[:, 2] - mb[:, 0]) * (mb[:, 3] - mb[:, 1]), 1e-12)
        lead = np.zeros(nl, np.int64); lead[lab[::-1]] = np.arange(n)[::-1]
        for l in np.nonzero(cnt > 1)[0]:
            mem = np.nonzero(lab == l)[0]
            if fill[l] >= FILL: rep[ix[mem]] = ix[lead[l]]
            elif len(mem) <= 1500: _greedy(ix, mem, b, ar, rep)
    return own[rep]

EDGE = 3.0                         # texels every chart costs per axis besides its content
def _tighten(uv, ch, nc, guest, area, dens, skip):
    """Returns new chart numbers and turns uv (T,3,2, metres) in place. guest: triangles that only borrow texels, they follow the piece next to them."""
    own = ~guest; g = ch[own]; p = uv[own]; w = group_max(p[..., 0].max(1), g, nc) - group_min(p[..., 0].min(1), g, nc); h = group_max(p[..., 1].max(1), g, nc) - group_min(p[..., 1].min(1), g, nc)
    k = np.zeros(nc); k[ch] = dens; k[ch[skip]] = 0; cost = (w * k + EDGE) * (h * k + EDGE); fill = np.bincount(g, weights=area[own], minlength=nc) * k * k / cost; bad = np.nonzero((fill < 0.6) & (cost > 120))[0]
    out = ch.copy(); new = nc; o = np.argsort(ch, kind="stable"); st = np.searchsorted(ch[o], np.arange(nc + 1))
    for c in bad:
        t = o[st[c]:st[c + 1]]; mine = own[t]; q = t[mine]
        if len(q) > 1500: continue
        _turn(uv, t, q, k[c]); lab, n = _pieces(uv[q], k[c])
        if n > 1:
            mid = uv[q].mean(1); full = np.empty(len(t), np.int64); full[mine] = lab
            for i in np.nonzero(~mine)[0]: full[i] = lab[np.argmin(((mid - uv[t[i]].mean(0)) ** 2).sum(1))]
            for j in range(n):
                s = t[full == j]; _turn(uv, s, s[own[s]], k[c])
                if j: out[s] = new; new += 1
    return out

def _turn(uv, t, q, k):
    """Turns the triangles t so that the box around q gets smallest. Candidates are the directions of the long edges."""
    p = uv[q]; e = (np.roll(p, -1, 1) - p).reshape(-1, 2); a = np.degrees(np.arctan2(e[:, 1], e[:, 0])) % 90; b = np.bincount(np.rint(a * 2).astype(np.int64) % 180, weights=np.hypot(e[:, 0], e[:, 1]), minlength=180); best = None; pts = p.reshape(-1, 2)
    for i in np.argsort(-b)[:4]:
        near = np.abs((a * 2 - i + 90) % 180 - 90) <= 0.5
        if not near.any(): continue
        r = math.radians(float(a[near][np.argmax(np.hypot(e[near, 0], e[near, 1]))])); M = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]]); s = pts @ M; w, h = np.ptp(s, axis=0) * k + EDGE
        if best is None or w * h < best[0]: best = (w * h, M)
    w, h = np.ptp(pts, axis=0) * k + EDGE
    if best and best[0] < 0.85 * w * h: uv[t] = uv[t] @ best[1]

def _pieces(p, k):
    """Joins triangles to groups as long as that saves texels. Returns a label per triangle and their number."""
    n = len(p); B = np.concatenate([p.min(1), p.max(1)], 1) * k; L = np.arange(n); live = np.ones(n, bool); size = lambda b: (b[..., 2] - b[..., 0] + EDGE) * (b[..., 3] - b[..., 1] + EDGE)
    for _ in range(40):
        i = np.nonzero(live)[0]
        if len(i) < 2: break
        X = B[i]; J = np.concatenate([np.minimum(X[:, None, :2], X[None, :, :2]), np.maximum(X[:, None, 2:], X[None, :, 2:])], 2); C = size(X); s = size(J); win = np.triu((C[:, None] + C[None]) * 1.02 - s, 1) / s; order = np.argsort(-win, axis=None)[:6 * len(i)]; used = np.zeros(len(i), bool); did = False
        for f in order:
            a, b = divmod(int(f), len(i))
            if win[a, b] <= 0: break
            if used[a] or used[b]: continue
            used[a] = used[b] = did = True; B[i[a]] = J[a, b]; live[i[b]] = False; L[L == i[b]] = i[a]
        if not did: break
    return compact(L)

def _greedy(ix, mem, b, ar, rep):
    """Frames and rows with gaps: join pairs as long as their common box stays well filled."""
    B, S, L = b[mem].copy(), ar[mem].copy(), [[m] for m in mem]; live = np.ones(len(mem), bool)
    for _ in range(14):
        i = np.nonzero(live)[0]
        if len(i) < 2: break
        X = B[i]; u0, v0, u1, v1 = [f(X[:, None, k], X[None, :, k]) for f, k in ((np.minimum, 0), (np.minimum, 1), (np.maximum, 2), (np.maximum, 3))]
        near = (np.maximum(X[:, None, 0], X[None, :, 0]) - np.minimum(X[:, None, 2], X[None, :, 2]) < TOUCH) & (np.maximum(X[:, None, 1], X[None, :, 1]) - np.minimum(X[:, None, 3], X[None, :, 3]) < TOUCH)
        f = np.where(near, (S[i][:, None] + S[i][None]) / np.maximum((u1 - u0) * (v1 - v0), 1e-12), 0); np.fill_diagonal(f, 0); f = np.triu(f); best = np.argsort(-f, axis=None)[:4 * len(i)]; used = set(); did = False
        for q in best:
            p, r = divmod(int(q), len(i))
            if f[p, r] < 0.7: break
            if p in used or r in used: continue
            used |= {p, r}; a, c = i[p], i[r]; B[a] = (u0[p, r], v0[p, r], u1[p, r], v1[p, r]); S[a] += S[c]; L[a] += L[c]; live[c] = False; did = True
        if not did: break
    for k in np.nonzero(live)[0]: rep[ix[L[k]]] = ix[L[k][0]]

def _fit(w, h, dens, S, pad, floor=None):
    """Largest common factor (at most 1) on the wanted densities that still packs into S x S. floor: texels per metre that the factor does not touch."""
    lim = S - 2 * pad
    def dims(k):
        q = dens * k if floor is None else np.maximum(dens * k, floor); a, b = np.ceil(w * q - 1e-6) + 1, np.ceil(h * q - 1e-6) + 1; a, b = np.clip(a, 2, lim), np.clip(b, 2, lim); rot = b > a       # lying charts pack best on shelves
        return np.where(rot, b, a).astype(np.int64), np.where(rot, a, b).astype(np.int64), rot
    def attempt(k):
        a, b, rot = dims(k)
        if ((a + pad) * (b + pad)).sum() > lim * lim * 0.995: return None
        r = _pack(a + pad, b + pad, S - pad); return None if r is None else (k, r[0] + pad, r[1] + pad, a, b, rot)
    r = attempt(1.0)
    if r: return r
    lo, hi, good = 0.0, 1.0, None; k = 0.5
    for _ in range(12):
        r = attempt(k)
        if r: good, lo = r, k
        else: hi = k
        if good and hi - lo < 0.02 * lo: break
        k = (lo + hi) / 2 if good else k / 2
    if good is None: raise ValueError(f"{len(w)} charts do not fit into {S} x {S}")
    return good

def _pack(w, h, S):
    """Shelves by falling height, holes on top of lower charts and at the ends of shelves are used again. Returns x, y or None."""
    n = len(w); X, Y = np.zeros(n, np.int64), np.zeros(n, np.int64); order = np.lexsort((-w, -h)).tolist(); W, H = w.tolist(), h.tolist(); holes = []; y = sh = 0; x = S + 1
    for i in order:
        a, b = W[i], H[i]; best = None; waste = 1 << 60
        for j in range(len(holes) - 1, max(-1, len(holes) - 97), -1):
            q = holes[j]
            if q[2] >= a and q[3] >= b and (q[2] - a) * q[3] < waste: waste = (q[2] - a) * q[3]; best = j
        if best is not None:
            hx, hy, hw, hh = holes.pop(best); X[i], Y[i] = hx, hy
            if hw - a >= 3: holes.append((hx + a, hy, hw - a, hh if hw - a > hh - b else b))
            if hh - b >= 3: holes.append((hx, hy + b, hw if hw - a <= hh - b else a, hh - b))
            continue
        if x + a > S:
            if x < S - 2 and sh > 2: holes.append((x, y, S - x, sh))
            y += sh; x = 0; sh = b
            if y + b > S: return None
        X[i], Y[i] = x, y
        if sh - b >= 3: holes.append((x, y + b, a, sh - b))
        x += a
    return X, Y
