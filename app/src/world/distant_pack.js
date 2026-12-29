// The shapes of distant.js: made simpler, cut into pieces, written into one buffer, away from the page (distant_worker.js). Also used by the test in node (app/test/distant.test.mjs).
const FULL = { Int8Array: 127, Uint8Array: 255, Int16Array: 32767, Uint16Array: 65535 }, MAX = 320000;      // corners per buffer (8 to 10 MB). With 65000 every hedge was a call of its own
const TIDY = 40;                                       // triangles: below this there is nothing to save
const PIECES = 48, LEAST = 24;                         // pieces of one thing at most; triangles below which it stays whole
// How hard the light on a surface is held, for every size: matt, small glossy things, large glossy surfaces. Tried on the wall tiles of the kitchen (build/t/draw_calls/hold.mjs): with 120 the light on
// a tile is off by 10.6 degrees on average because that of its rounded edge spills over it, with 600 by 4. One sees that from everywhere: the wall glitters
const MATT = [250, 120, 60, 30], GLOSS = [600, 200, 90, 40], MIRROR = [1500, 1500, 1200, 1200], BROAD = 0.6;      // BROAD: metres from which on a glossy thing is a surface
const LEAVES = [0.005, 0.01, 0.02, 0.04], FEW = 0.12;  // leaves: metres a pixel covers for every coarser size; the share of the pieces that stays at least
const SEAMS = 3, HOLD = 0.35, HARD = 0.7, FACE = 0.8, NEXT = 0.022, PATCH = 8;                          // far away hard edges may be given up too (Permissive): a fence or a house of boards had no coarser size at all, because its corners have a light of their own on every side. HOLD: parts are left alone from this share of their size on.
// Without a light map the direction of the light may be lost altogether (HARD instead of MATT) and is put right afterwards: a corner whose light is off by more than FACE (cosine) gets the one of its face (crisp).
// PATCH: metres of a picture at most: walls that take their colour from one point of a palette have pictures of hundreds of metres, and every rounding of that point held them.
// NEXT: metres one of its sizes is off: with 18 and 60 mm alone a house 60 m away had none that fits
const BLADES = 0.25;                                   // long narrow leaves: the share that stays at least, the others get so much broader
const MADE = 1;                                        // one more whenever the way the coarser sizes are made changes: then everything that was kept is made anew

// Making shapes simpler is 80 to 90 of 100 parts of the work here (minutes for the ground floor on a busy machine), and it comes out the same every time. So which triangles stay is kept: {lists: per
// size the corners of its triangles as the shape itself numbers them, null = as it is, offs: how far it is off}. The name says everything it depends on: a shape or a rule that changes has another name.
/** Two numbers of 32 bits for arrays of any kind. */
function mark(arrays, a = 0x2f0b4c47, b = 0x6d2b79f5) {
  for (const x of arrays) {
    if (!x) { a = Math.imul(a ^ 0x5bd1e995, 0x9e3779b1); continue; } const bytes = new Uint8Array(x.buffer, x.byteOffset, x.byteLength), whole = x.byteOffset % 4 === 0 ? x.byteLength >> 2 : 0, w = whole ? new Uint32Array(x.buffer, x.byteOffset, whole) : bytes, n = whole || bytes.length;
    for (let i = 0; i < n; i++) { const v = w[i]; a = Math.imul(a ^ v, 0x9e3779b1); a = (a << 13) | (a >>> 19); b = Math.imul(b + v, 0x85ebca77); b ^= b >>> 15; } if (whole) for (let i = whole * 4; i < bytes.length; i++) a = Math.imul(a ^ bytes[i], 0x9e3779b1); b = Math.imul(b ^ x.byteLength, 0xc2b2ae3d);
  }
  return [a >>> 0, b >>> 0];
}
// Crowns. The leaves of trees, hedges and shrubs are cards with the picture of a spray each, 45000 of them in the maples alone, two triangles and half a metre wide. Their picture has 16 cells: 0 to 7
// sprays in the sun, 8 and 9 in between, 10 and 11 in the shade, and in the last row boughs, the same leaves smaller and many of them: 12 and 13 light, 14 in between, 15 dark (blender/assets/green/
// green_common.py). So a crown some way off is made of boughs: what nobody can see from anywhere, because other leaves stand all round it, goes, the rest is put together in groups of neighbours, and a group
// is one card with a bough on it, so much larger that its leaves are about as large as they were.
// from: metres a pixel covers for a spray of half a metre (smaller sprays from nearer on), group: cards in a group, grow: how much larger the card of a full group is, part: share of the cards that stayed,
// sink: how far a larger card goes into the crown, against its light, as a share of what it grew by: else the outline would swell
const CROWN = { made: 1, seen: 0.9, from: [0.006, 0.011, 0.02, 0.038], group: [1, 4, 8, 16], grow: [1, 1.65, 2, 2.7], part: [1, 1, 0.85, 0.75], sink: 0.3 };
const LIGHT = [1, 1, 1, 1, 1, 1, 1, 1, 0.68, 0.68, 0.42, 0.42, 0.74, 0.67, 0.55, 0.34];      // brightness of the cells, the middle of eight kinds of trees. A bough is brightened by the rest (shader.js, richer)
const RULES = [MADE, TIDY, MATT, GLOSS, MIRROR, BROAD, LEAVES].join(';');
/** The name of what simpler() makes of this shape, or null when there is nothing to make. */
export function nameOf(g, p, { steps = [1], fine = false } = {}) {
  const n = (g.index ? g.index.length : g.count) / 3; if (p.whole || n <= TIDY || (p.leaf && steps.length < 2)) return null; g.mark ??= mark([g.pos.array, g.nor?.array, g.uv?.array, g.uv1?.array, g.index]);
  const t = `${RULES}|${steps}|${fine ? 1 : 0}|${fine || p.leaf ? '' : `far${SEAMS},${HOLD}|`}${p.leaf ? (p.crown ? `crown|${JSON.stringify(CROWN)}|${BLADES}` : `leaf|${BLADES}`) : `${p.least}|${p.gloss ? 1 : 0}`}|${Math.round(p.texels)}|${p.scale.toFixed(3)}|${p.m.map((x) => (x + 0).toFixed(3))}`.replace(/-(0\.0+\b)/g, '$1'), [a, b] = mark([Uint16Array.from(t, (c) => c.charCodeAt(0))], ...g.mark);
  return `${a.toString(36)}${b.toString(36).padStart(7, '0')}.${n}`;
}

/** An attribute as plain numbers. a: {array, size, norm}. */
function numbers(a, n) { const f = a.norm ? 1 / FULL[a.array.constructor.name] : 1, w = a.size, out = new Float32Array(n * w); for (let i = 0; i < out.length; i++) { const v = a.array[i] * f; out[i] = a.norm && v < -1 ? -1 : v; } return out; }

/** Metres (of the shape itself) per unit of a picture, from the two areas. */
function spread(idx, pos, uv) {
  let A = 0, B = 0;
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i], b = idx[i + 1], c = idx[i + 2], x1 = pos[b * 3] - pos[a * 3], y1 = pos[b * 3 + 1] - pos[a * 3 + 1], z1 = pos[b * 3 + 2] - pos[a * 3 + 2], x2 = pos[c * 3] - pos[a * 3], y2 = pos[c * 3 + 1] - pos[a * 3 + 1], z2 = pos[c * 3 + 2] - pos[a * 3 + 2];
    const cx = y1 * z2 - z1 * y2, cy = z1 * x2 - x1 * z2, cz = x1 * y2 - y1 * x2; A += Math.sqrt(cx * cx + cy * cy + cz * cz); B += Math.abs((uv[b * 2] - uv[a * 2]) * (uv[c * 2 + 1] - uv[a * 2 + 1]) - (uv[c * 2] - uv[a * 2]) * (uv[b * 2 + 1] - uv[a * 2 + 1]));
  }
  return B > 1e-12 ? Math.sqrt(A / B) : 0;
}

/** Separate pieces of a shape: {of: number of the piece of every corner, n, area: per piece, lo, hi: its corners}. */
function islands(S, idx, pos, weld) {
  const n = pos.length / 3, same = weld ? S.generatePositionRemap(pos, 3) : null, up = new Int32Array(n); for (let i = 0; i < n; i++) up[i] = same ? same[i] : i; const top = (i) => { while (up[i] !== i) { up[i] = up[up[i]]; i = up[i]; } return i; };
  for (let i = 0; i < idx.length; i += 3) { const a = top(idx[i]); up[top(idx[i + 1])] = a; up[top(idx[i + 2])] = a; }
  const of = new Int32Array(n).fill(-1), nr = new Map(), area = [], lo = [], hi = [];
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i], b = idx[i + 1], c = idx[i + 2], t = top(a); let k = nr.get(t); if (k === undefined) { nr.set(t, (k = nr.size)); area.push(0); lo.push(1e9, 1e9, 1e9); hi.push(-1e9, -1e9, -1e9); }
    const x1 = pos[b * 3] - pos[a * 3], y1 = pos[b * 3 + 1] - pos[a * 3 + 1], z1 = pos[b * 3 + 2] - pos[a * 3 + 2], x2 = pos[c * 3] - pos[a * 3], y2 = pos[c * 3 + 1] - pos[a * 3 + 1], z2 = pos[c * 3 + 2] - pos[a * 3 + 2], cx = y1 * z2 - z1 * y2, cy = z1 * x2 - x1 * z2, cz = x1 * y2 - y1 * x2; area[k] += Math.sqrt(cx * cx + cy * cy + cz * cz) / 2;
    for (let q = 0; q < 3; q++) { const v = idx[i + q]; if (of[v] === k) continue; of[v] = k; for (let d = 0; d < 3; d++) { const x = pos[v * 3 + d]; if (x < lo[k * 3 + d]) lo[k * 3 + d] = x; if (x > hi[k * 3 + d]) hi[k * 3 + d] = x; } }
  }
  return { of, n: nr.size, area, lo, hi };
}

/** The cards of a crown: {n, nr: number of the card of every piece or -1, at: its four corners, tri: its six corners as they are drawn, cell, mid, area}. Whole ones only, with one cell of the first three rows. */
function cards(idx, A, I) {
  const N = I.n, lo = new Float32Array(N * 2).fill(9), hi = new Float32Array(N * 2).fill(-9), num = new Int32Array(N), tris = new Int32Array(N), corner = new Int32Array(N * 4), draw = new Int32Array(N * 6);
  for (let i = 0; i < idx.length; i++) {
    const v = idx[i], k = I.of[v], t = tris[k]; if (t < 2) draw[k * 6 + t * 3 + (i % 3)] = v; if (i % 3 === 2) tris[k]++; let q = 0; while (q < num[k] && q < 4 && corner[k * 4 + q] !== v) q++; if (q < num[k]) continue; if (num[k] < 4) corner[k * 4 + num[k]] = v; num[k]++;
    for (let c = 0; c < 2; c++) { const x = A.uv[v * 2 + c]; if (x < lo[k * 2 + c]) lo[k * 2 + c] = x; if (x > hi[k * 2 + c]) hi[k * 2 + c] = x; }
  }
  const nr = new Int32Array(N).fill(-1), list = [], one = (a, b) => b - a > 0.2 && b - a < 0.26;
  for (let k = 0; k < N; k++) { if (tris[k] !== 2 || num[k] !== 4 || !one(lo[k * 2], hi[k * 2]) || !one(lo[k * 2 + 1], hi[k * 2 + 1])) continue; const x = Math.floor((lo[k * 2] + hi[k * 2]) * 2), y = Math.floor((lo[k * 2 + 1] + hi[k * 2 + 1]) * 2); if (x < 0 || x > 3 || y < 0 || y > 2) continue; nr[k] = list.length; list.push([k, y * 4 + x]); }
  const n = list.length, at = new Int32Array(n * 4), tri = new Int32Array(n * 6), cell = new Uint8Array(n), mid = new Float32Array(n * 3), area = new Float32Array(n);
  list.forEach(([k, c], i) => { cell[i] = c; area[i] = I.area[k]; tri.set(draw.subarray(k * 6, k * 6 + 6), i * 6); for (let q = 0; q < 4; q++) { const v = (at[i * 4 + q] = corner[k * 4 + q]); for (let d = 0; d < 3; d++) mid[i * 3 + d] += A.pos[v * 3 + d] / 4; } }); return { n, nr, at, tri, cell, mid, area };
}
const VIEWS = []; for (const [n, up, off] of [[8, 0.03, 0], [6, 0.45, 0.3], [4, -0.35, 0.6]]) for (let i = 0; i < n; i++) VIEWS.push([((i + off) / n) * 2 * Math.PI, up]);      // round the tree, and how far one looks down
const noise = (a, b, c) => { let h = Math.imul(a ^ 0x9e3779b9, 0x85ebca6b) ^ Math.imul(b + 77, 0xc2b2ae35) ^ Math.imul(c + 1331, 0x27d4eb2f); h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d); return ((h ^ (h >>> 12)) >>> 0) / 4294967296; };
/** How much one sees of every card from all around, in points of a grid, seven to its edge. Whether there is leaf at a point of a card is thrown, its picture is not here: 42 of 100 points of a cell are leaf. */
function shown(idx, A, I, C) {
  const see = new Float64Array(C.n), n = A.pos.length / 3, S = new Float32Array(n * 3), sizes = Float32Array.from(C.area).sort(), h = Math.sqrt(sizes[sizes.length >> 1] || 1) / 7;
  for (const [az, up] of VIEWS) {
    const f = [Math.cos(az) * Math.cos(up), -Math.sin(up), Math.sin(az) * Math.cos(up)], r = [-Math.sin(az), 0, Math.cos(az)], u = [f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0]]; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let i = 0; i < n; i++) { const x = A.pos[i * 3], y = A.pos[i * 3 + 1], z = A.pos[i * 3 + 2], a = (x * r[0] + z * r[2]) / h, b = (x * u[0] + y * u[1] + z * u[2]) / h; S[i * 3] = a; S[i * 3 + 1] = b; S[i * 3 + 2] = x * f[0] + y * f[1] + z * f[2]; if (a < x0) x0 = a; if (a > x1) x1 = a; if (b < y0) y0 = b; if (b > y1) y1 = b; }
    x0 = Math.floor(x0); y0 = Math.floor(y0); const W = Math.min(Math.ceil(x1) - x0 + 1, 2048), H = Math.min(Math.ceil(y1) - y0 + 1, 2048), Z = new Float32Array(W * H).fill(1e9), K = new Int32Array(W * H).fill(-1);
    for (let t = 0; t < idx.length; t += 3) {
      const k = C.nr[I.of[idx[t]]], a = idx[t] * 3, b = idx[t + 1] * 3, c = idx[t + 2] * 3, ax = S[a] - x0, ay = S[a + 1] - y0, bx = S[b] - x0, by = S[b + 1] - y0, cx = S[c] - x0, cy = S[c + 1] - y0, D = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay); if (Math.abs(D) < 1e-6) continue;
      const X0 = Math.max(0, Math.floor(Math.min(ax, bx, cx))), X1 = Math.min(W - 1, Math.ceil(Math.max(ax, bx, cx))), Y0 = Math.max(0, Math.floor(Math.min(ay, by, cy))), Y1 = Math.min(H - 1, Math.ceil(Math.max(ay, by, cy)));
      for (let y = Y0; y <= Y1; y++) for (let x = X0; x <= X1; x++) { const p = x + 0.5, q = y + 0.5, w1 = ((p - ax) * (cy - ay) - (cx - ax) * (q - ay)) / D, w2 = ((bx - ax) * (q - ay) - (p - ax) * (by - ay)) / D; if (w1 < 0 || w2 < 0 || w1 + w2 > 1) continue; const z = S[a + 2] + (S[b + 2] - S[a + 2]) * w1 + (S[c + 2] - S[a + 2]) * w2, i = y * W + x; if (z < Z[i] && (k < 0 || noise(k, x, y) < 0.42)) { Z[i] = z; K[i] = k; } }
    }
    for (let i = 0; i < K.length; i++) if (K[i] >= 0) see[K[i]]++;
  }
  return see;
}
/** Neighbours together, at most `most` in a group: halved along its longest side again and again. fn( first, end ) of the list, which is put in order for it. */
function groups(mid, list, most, fn) {
  const go = (a, b) => {
    if (b - a <= most) { fn(a, b); return; } let ax = 0, wide = -1; for (let d = 0; d < 3; d++) { let lo = 1e9, hi = -1e9; for (let i = a; i < b; i++) { const x = mid[list[i] * 3 + d]; if (x < lo) lo = x; if (x > hi) hi = x; } if (hi - lo > wide) { wide = hi - lo; ax = d; } }
    list.set(list.slice(a, b).sort((p, q) => mid[p * 3 + ax] - mid[q * 3 + ax] || p - q), a); const parts = Math.ceil((b - a) / most), half = a + Math.round(((parts >> 1) / parts) * (b - a)); go(a, half); go(half, b);
  }; if (list.length) go(0, list.length);
}
/**
 * The coarser sizes of a crown (CROWN above), like thinner(). What is kept of it: the cards that can be seen, the one one sees most of first. dim: brightness of every new corner, pack() writes it beside the number
 * of the member. Null when it is not made of such cards.
 */
function crown(idx, A, I, scale, old, note) {
  const C = cards(idx, A, I); if (C.n < 40 || C.n * 2 < (idx.length / 3) * 0.7) return null; const rest = []; for (let i = 0; i < idx.length; i += 3) if (C.nr[I.of[idx[i]]] < 0) rest.push(idx[i], idx[i + 1], idx[i + 2]);
  let order; if (old) { const l = old.lists[0], first = new Map(); for (let i = 0; i < C.n; i++) first.set(C.tri[i * 6], i); order = Int32Array.from({ length: l.length / 6 }, (_, i) => first.get(l[i * 6])); }
  else { const see = shown(idx, A, I, C), all = Int32Array.from({ length: C.n }, (_, i) => i).sort((a, b) => see[b] - see[a] || a - b), sum = see.reduce((a, b) => a + b, 0); let s = 0, n = 0; while (n < all.length && s < CROWN.seen * sum) s += see[all[n++]]; order = all.subarray(0, n); }
  if (note) { const l = new Uint32Array(order.length * 6); order.forEach((c, i) => l.set(C.tri.subarray(c * 6, c * 6 + 6), i * 6)); note.push(l); }
  const n = A.pos.length / 3, weight = new Float32Array(C.n); order.forEach((c, i) => { weight[c] = Math.exp((-3 * i) / order.length); }); const lists = [], errs = [], P = [], N = [], U = [], L = [], dim = []; let corners = n; const sizes = Float32Array.from(C.area).sort(), side = Math.sqrt(sizes[C.n >> 1]) * scale, near = Math.min(Math.max(side / 0.45, 0.4), 1.2);
  CROWN.from.forEach((e, nr) => {
    const some = order.slice(0, Math.ceil(order.length * CROWN.part[nr])), most = CROWN.group[nr], out = [...rest];
    if (most === 1) for (const c of some) for (let q = 0; q < 6; q++) out.push(C.tri[c * 6 + q]);
    else groups(C.mid, some, most, (a, b) => {
      const m = [0, 0, 0]; let sum = 0, light = 0, area = 0; for (let i = a; i < b; i++) { const c = some[i], w = weight[c]; sum += w; area += C.area[c]; light += w * LIGHT[C.cell[c]]; for (let d = 0; d < 3; d++) m[d] += (C.mid[c * 3 + d] * w); } for (let d = 0; d < 3; d++) m[d] /= sum; light /= sum;
      let best = some[a], least = 1e9; for (let i = a; i < b; i++) { const c = some[i], x = Math.hypot(C.mid[c * 3] - m[0], C.mid[c * 3 + 1] - m[1], C.mid[c * 3 + 2] - m[2]) / Math.sqrt(C.area[c]) - weight[c]; if (x < least) { least = x; best = c; } }
      const r = noise(best, nr, 7), cell = light > 0.7 ? (r < 0.5 ? 12 : 13) : light > 0.52 ? 14 : 15, dx = ((cell % 4) - (C.cell[best] % 4)) / 4, dy = ((cell >> 2) - (C.cell[best] >> 2)) / 4, grow = CROWN.grow[nr] * Math.min(1.15, Math.sqrt(area / (most * C.area[best])) * 1.1), first = corners, o = [0, 0, 0]; for (let i = a; i < b; i++) for (let q = 0; q < 4; q++) for (let d = 0; d < 3; d++) o[d] += A.nor[C.at[some[i] * 4 + q] * 3 + d]; const sink = (Math.sqrt(C.area[best]) * (grow - 1) * CROWN.sink) / (Math.hypot(o[0], o[1], o[2]) || 1); for (let d = 0; d < 3; d++) m[d] -= o[d] * sink;
      for (let q = 0; q < 4; q++) { const v = C.at[best * 4 + q]; for (let d = 0; d < 3; d++) { P.push(m[d] + (A.pos[v * 3 + d] - C.mid[best * 3 + d]) * grow); N.push(A.nor[v * 3 + d]); } U.push(A.uv[v * 2] + dx, A.uv[v * 2 + 1] + dy); if (A.uv1) L.push(A.uv1[v * 2], A.uv1[v * 2 + 1]); dim.push(Math.min(Math.max(light / LIGHT[cell] - 1, 0), 0.9)); corners++; }
      for (let q = 0; q < 6; q++) { const v = C.tri[best * 6 + q]; let k = 0; while (C.at[best * 4 + k] !== v) k++; out.push(first + k); }
    });
    const last = lists.length ? lists[lists.length - 1].length : idx.length; if (out.length < 3 || out.length > last * 0.8) return; lists.push(Uint32Array.from(out)); errs.push(e * near);
  });
  extend(A, P, N, U, L); return { lists, errs, dim };
}
/** Adds corners to a shape. */
function extend(A, P, N, U, L) { const join = (a, b) => { if (!b.length) return a; const o = new Float32Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; }; A.pos = join(A.pos, P); A.nor = join(A.nor, N); A.uv = join(A.uv, U); if (A.uv1) A.uv1 = join(A.uv1, L); }

/**
 * Coarser sizes of leaves, petals, buds, chips and blades: thousands of small pieces. Pieces of many triangles get fewer; of pieces that are smaller than two pixels only some stay, and these
 * are so much larger that they cover what all of them covered. A: {pos, nor, uv, uv1} as plain numbers. Adds corners to them. Returns {lists, errs: metres a pixel has to cover}.
 */
function thinner(S, idx, A, wide, scale, old, note, tree) {
  const n = A.pos.length / 3, I = islands(S, idx, A.pos, false); if (tree) { const c = crown(idx, A, I, scale, old, note); if (c) return c; } const lists = [], errs = [], size = S.getScale(A.pos, 3), P = [], N = [], U = [], L = []; let base = idx, corners = n;
  const breadth = Array.from({ length: I.n }, (_, k) => I.area[k] / Math.max(Math.hypot(I.hi[k * 3] - I.lo[k * 3], I.hi[k * 3 + 1] - I.lo[k * 3 + 1], I.hi[k * 3 + 2] - I.lo[k * 3 + 2]), 1e-9)).sort((a, b) => a - b), slim = breadth[breadth.length >> 1] * scale, many = idx.length / 3 > I.n * 2.4 && size > 0;
  LEAVES.forEach((e, nr) => {
    if (old) base = old.lists[nr] ?? base; else if (many) { const limit = Math.min(e / 3, slim * 0.3) / scale, slide = Math.min((0.5 * wide) / size, 50), [less] = S.simplifyWithAttributes(base, A.pos, 3, A.uv, 2, [slide, slide], null, 0, limit, ['ErrorAbsolute']); if (less.length >= 3) base = less; }
    note?.push(base === idx ? null : base); const out = [], moved = new Map(), pair = new Map();
    const slender = (k) => (I.hi[k * 3] - I.lo[k * 3]) ** 2 + (I.hi[k * 3 + 1] - I.lo[k * 3 + 1]) ** 2 + (I.hi[k * 3 + 2] - I.lo[k * 3 + 2]) ** 2 > 6 * I.area[k];
    // blades: across them runs the shortest edge of every triangle
    for (let i = 0; i < base.length; i += 3) { if (!slender(I.of[base[i]])) continue; let u = 0, v = 0, least = Infinity; for (let c = 0; c < 3; c++) { const a = base[i + c], b = base[i + ((c + 1) % 3)], d = (A.pos[a * 3] - A.pos[b * 3]) ** 2 + (A.pos[a * 3 + 1] - A.pos[b * 3 + 1]) ** 2 + (A.pos[a * 3 + 2] - A.pos[b * 3 + 2]) ** 2; if (d < least) { least = d; u = a; v = b; } } if (!pair.has(u)) pair.set(u, v); if (!pair.has(v)) pair.set(v, u); }
    for (let i = 0; i < base.length; i += 3) {
      const k = I.of[base[i]], a = I.area[k], long = (I.hi[k * 3] - I.lo[k * 3]) ** 2 + (I.hi[k * 3 + 1] - I.lo[k * 3 + 1]) ** 2 + (I.hi[k * 3 + 2] - I.lo[k * 3 + 2]) ** 2, q = (Math.sqrt(a) * scale) / (2 * e), slim_ = long > 6 * a, f = slim_ ? Math.max((a / Math.sqrt(long)) * scale / e, BLADES) : Math.max(q * q, FEW);
      if (f > 0.85) { out.push(base[i], base[i + 1], base[i + 2]); continue; } if ((k * 0.6180339887) % 1 >= f) continue; const grow = slim_ ? 1 / f : 1 / Math.sqrt(f);
      for (let c = 0; c < 3; c++) { const v = base[i + c]; let t = moved.get(v); if (t === undefined) { moved.set(v, (t = corners++)); const w = slim_ ? pair.get(v) ?? v : -1; for (let d = 0; d < 3; d++) { const m = slim_ ? (A.pos[v * 3 + d] + A.pos[w * 3 + d]) / 2 : (I.lo[k * 3 + d] + I.hi[k * 3 + d]) / 2; P.push(m + (A.pos[v * 3 + d] - m) * grow); N.push(A.nor[v * 3 + d]); } U.push(A.uv[v * 2], A.uv[v * 2 + 1]); if (A.uv1) L.push(A.uv1[v * 2], A.uv1[v * 2 + 1]); } out.push(t); }
    }
    const last = lists.length ? lists[lists.length - 1].length : idx.length; if (out.length < 3 || out.length > last * 0.8) return; lists.push(Uint32Array.from(out)); errs.push(e);
  });
  extend(A, P, N, U, L); return { lists, errs };
}

/** Flat faces after hard edges were given up: every corner of a triangle takes the one of the corners at its place whose light fits the face, or a new one is made. A: {pos, nor, uv, uv1}, more: {P, N, U, n} what is added. */
function crisp(S, list, A, more) {
  const { pos, nor, uv } = A, n = nor.length / 3, at = (A.at ??= S.generatePositionRemap(pos.length === n * 3 ? pos : pos.subarray(0, n * 3), 3)), next = (A.next ??= (() => { const o = new Int32Array(n).fill(-1), last = new Map(); for (let i = 0; i < n; i++) { const k = at[i], l = last.get(k); if (l !== undefined) o[l] = i; last.set(k, i); } return o; })()), out = new Uint32Array(list.length), own = (more.own ??= new Map());
  for (let i = 0; i < list.length; i += 3) {
    const a = list[i] * 3, b = list[i + 1] * 3, c = list[i + 2] * 3, x1 = pos[b] - pos[a], y1 = pos[b + 1] - pos[a + 1], z1 = pos[b + 2] - pos[a + 2], x2 = pos[c] - pos[a], y2 = pos[c + 1] - pos[a + 1], z2 = pos[c + 2] - pos[a + 2]; let x = y1 * z2 - z1 * y2, y = z1 * x2 - x1 * z2, z = x1 * y2 - y1 * x2; const l = Math.hypot(x, y, z) || 1; x /= l; y /= l; z /= l;
    const fits = (v) => nor[v * 3] * x + nor[v * 3 + 1] * y + nor[v * 3 + 2] * z;
    for (let e = 0; e < 3; e++) {
      const v = list[i + e]; if (fits(v) > FACE) { out[i + e] = v; continue; } let best = -1, least = Infinity; for (let w = at[v]; w >= 0; w = next[w]) { if (fits(w) <= FACE) continue; const d = (uv[w * 2] - uv[v * 2]) ** 2 + (uv[w * 2 + 1] - uv[v * 2 + 1]) ** 2; if (d < least) { least = d; best = w; } } if (best >= 0) { out[i + e] = best; continue; }
      const key = `${v}|${Math.round(x * 20)}|${Math.round(y * 20)}|${Math.round(z * 20)}`; let q = own.get(key); if (q === undefined) { own.set(key, (q = n + more.n++)); more.P.push(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); more.N.push(x, y, z); more.U.push(uv[v * 2], uv[v * 2 + 1]); } out[i + e] = q;
    }
  }
  return out;
}

/** The same corners by their new numbers. */
function renumber(l, map) { const o = new Uint32Array(l.length); for (let i = 0; i < o.length; i++) o[i] = map[l[i]]; return o; }
/** Cuts the triangles of all sizes by a grid of p.cell metres. Returns [{box: [lowest x y z, highest x y z], lists: [index list per size]}]. */
function pieces(levels, pos, p) {
  const b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], grow = (box, v) => { for (let c = 0; c < 3; c++) { const x = pos[v * 3 + c]; if (x < box[c]) box[c] = x; if (x > box[c + 3]) box[c + 3] = x; } }, all = levels[0]; for (let i = 0; i < all.length; i++) grow(b, all[i]);
  const far = Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) * p.scale; if (!(p.cell > 0) || far < p.cell * 1.6 || all.length / 3 < LEAST) return [{ box: b, lists: levels }];
  const at = levels.map((l) => new Uint8Array(l.length / 3));
  for (let size = p.cell / p.scale; ; size *= 1.5) {
    // first only: which piece is every triangle in? With too many of them the grid gets coarser
    const nr = new Map(); let last = NaN, c = 0, many = false;
    for (let k = 0; k < levels.length && !many; k++) {
      const l = levels[k], to = at[k];
      for (let i = 0, t = 0; i < l.length; i += 3, t++) {
        const u = l[i] * 3, v = l[i + 1] * 3, w = l[i + 2] * 3, key = (Math.floor(((pos[u] + pos[v] + pos[w]) / 3 - b[0]) / size) * 1024 + Math.floor(((pos[u + 1] + pos[v + 1] + pos[w + 1]) / 3 - b[1]) / size)) * 1024 + Math.floor(((pos[u + 2] + pos[v + 2] + pos[w + 2]) / 3 - b[2]) / size);
        if (key !== last) { last = key; c = nr.get(key); if (c === undefined) { if (nr.size === PIECES) { many = true; break; } nr.set(key, (c = nr.size)); } } to[t] = c;
      }
    }
    if (many) continue; const out = Array.from({ length: nr.size }, () => ({ box: [1e9, 1e9, 1e9, -1e9, -1e9, -1e9], lists: [] }));
    levels.forEach((l, k) => {
      const to = at[k], n = new Uint32Array(nr.size); for (let t = 0; t < to.length; t++) n[to[t]] += 3; for (let q = 0; q < out.length; q++) out[q].lists.push(new Uint32Array(n[q])); n.fill(0);
      for (let t = 0; t < to.length; t++) { const q = to[t], o = out[q], m = o.lists[k]; for (let e = 0; e < 3; e++) { const v = l[t * 3 + e]; m[n[q]++] = v; grow(o.box, v); } }
    });
    return out;
  }
}

/**
 * One thing. S: MeshoptSimplifier. g: {pos, nor, uv, uv1, index, count}. p: {m: six numbers that turn uv into picture space, scale: metres per unit of the shape, texels: of the small picture
 * along one unit, 0 = it has none, least: metres it may be off in any case, whole: leave the triangles as they are, leaf: leaves and the like (thinner), gloss: it mirrors, cell: metres, size of the
 * pieces, 0 = in one}.
 * o: {steps: how much more each coarser size may be off, fine: least is all it may be off, old: what was kept of it (see MADE), note( kept ): told what is worth keeping when there was nothing}.
 * Returns {pos, nor, uv, uv1, corners, cells, errs, wide, size}: size = metres that must be smaller than a pixel before this may stand in for the real thing, errs the same for every coarser
 * size, wide = metres per unit of its picture.
 */
export function simpler(S, g, p, { steps = [1], fine = false, old = null, note = null } = {}) {
  const n = g.count; let pos = g.f ??= numbers(g.pos, n), nor = g.nf ??= g.nor ? numbers(g.nor, n) : new Float32Array(n * 3).fill(0), raw = g.uf ??= g.uv ? numbers(g.uv, n) : new Float32Array(n * 2), uv1 = g.u1f ??= g.uv1 ? numbers(g.uv1, n) : null, uv = new Float32Array(n * 2), own = null, total = n, dim = null;
  const idx = (g.i32 ??= g.index ? new Uint32Array(g.index) : Uint32Array.from({ length: n }, (_, i) => i)), m = p.m;
  for (let i = 0; i < n; i++) { const u = raw[i * 2], v = raw[i * 2 + 1]; uv[i * 2] = m[0] * u + m[1] * v + m[2]; uv[i * 2 + 1] = m[3] * u + m[4] * v + m[5]; }
  const wide = spread(idx, pos, uv), texel = p.texels > 0 ? (wide * p.scale) / p.texels : 0, levels = [idx], offs = [0], flat = !fine && !uv1 && !p.leaf && !p.gloss && steps.length > 1 && g.nor; let most = fine ? p.least : Math.min(Math.max(texel * 0.4, p.least), 0.012);
  if (p.leaf && steps.length > 1 && idx.length / 3 > TIDY) { const A = { pos, nor, uv, uv1 }, kept = [], t = thinner(S, idx, A, wide, p.scale, old, kept, p.crown); if (t.dim) dim = t.dim; if (!old) note?.({ lists: kept, offs: [] }); if (t.lists.length) { ({ pos, nor, uv, uv1 } = A); levels.push(...t.lists); own = [0, ...t.errs]; total = pos.length / 3; } }
  else if (!p.whole && !p.leaf && idx.length / 3 > TIDY && old) old.lists.forEach((l, i) => { if (i > 0) { levels.push(l); offs.push(old.offs[i]); } else if (l) { levels[0] = l; offs[0] = old.offs[0]; } });
  else if (!p.whole && !p.leaf && idx.length / 3 > TIDY) {
    const att = new Float32Array(n * 7), size = S.getScale(pos, 3); for (let i = 0; i < n; i++) { att.set(nor.subarray(i * 3, i * 3 + 3), i * 7); att[i * 7 + 3] = uv[i * 2]; att[i * 7 + 4] = uv[i * 2 + 1]; if (uv1) { att[i * 7 + 5] = uv1[i * 2]; att[i * 7 + 6] = uv1[i * 2 + 1]; } }
    // Parts of a shape (a maker's mark below a plate, the slots of a socket, the bars of a grille) stay what they are while they would be off by more than a tenth of their own size, until they are
    // smaller than half a pixel as a whole: their corners are locked, everything else goes on
    const I = (g.isles ??= islands(S, idx, pos, true)), hold = !p.gloss ? MATT : size * p.scale > BROAD ? MIRROR : GLOSS, lock = new Uint8Array(n);
    // size of a part: the smaller one of its breadth and twice its thickness, a cable is as thin as it is
    const dims = (g.dims ??= Float32Array.from(I.area, (a, k) => Math.min(Math.sqrt(a), (0.64 * a) / Math.max(Math.hypot(I.hi[k * 3] - I.lo[k * 3], I.hi[k * 3 + 1] - I.lo[k * 3 + 1], I.hi[k * 3 + 2] - I.lo[k * 3 + 2]), 1e-9))));
    const locked = (e) => { let any = false; for (let i = 0; i < n; i++) { const k = I.of[i], d = k < 0 ? 0 : dims[k] * p.scale; if ((lock[i] = e > d * (fine ? 0.1 : HOLD) && e < d * 2 ? 1 : 0)) any = true; } return any; };
    const offs_ = flat ? [most, Math.min(most * 5, 0.012), NEXT, 0.06].filter((e, i, l) => !i || e > l[i - 1] * 1.4) : steps.map((step) => Math.min(most * step, 0.06));
    if (size > 0 && most > 0) offs_.forEach((e, nr) => {
      // a picture that slides counts half of the way it slides, a light map a quarter
      const last = levels[levels.length - 1]; if (last.length / 3 < TIDY) return; const slide = p.texels > 0 || fine ? Math.min((0.5 * (flat && nr > 0 ? Math.min(wide, PATCH) : wide)) / size, 50) : 0, light = uv1 ? Math.min((0.25 * (g.uv1wide ??= spread(idx, pos, uv1))) / size, 50) : 0;
      // err knows the shape alone. The light on it is as wrong as it may be. Twice: small parts get their share with the first, smaller allowance
      let less = last, err = 0; const some = locked(e); for (const a of some ? [e / 5, e] : [e]) { const bend = ((flat && nr > 0 ? HARD : hold[Math.min(nr, 3)]) * a) / p.scale / size; if (some) locked(a); const [o, x] = S.simplifyWithAttributes(less, pos, 3, att, 7, [bend, bend, bend, slide, slide, light, light], some ? lock : null, 0, a / p.scale, fine || p.gloss ? ['ErrorAbsolute', 'Prune'] : ['ErrorAbsolute', 'Prune', 'Permissive']); if (o.length >= 3) less = o; err = Math.max(err, x); }
      if (less.length < 3 || less.length >= last.length * (nr ? 0.72 : 0.9)) return;
      const off = offs[offs.length - 1] + Math.max(err * p.scale, nr ? 0.4 * e : 0); if (nr === 0) { levels[0] = less; offs[0] = off; } else { levels.push(less); offs.push(off); }
    });
    note?.({ lists: levels.map((l) => (l === idx ? null : l)), offs });
  }
  if (flat && levels.length > 1) { const A = { pos, nor, uv }, more = { P: [], N: [], U: [], n: 0 }; for (let i = 1; i < levels.length; i++) levels[i] = crisp(S, levels[i], A, more); if (more.n) { extend(A, more.P, more.N, more.U, []); ({ pos, nor, uv } = A); total = pos.length / 3; } }
  const map = new Int32Array(total).fill(-1); let k = 0; for (const l of levels) for (let i = 0; i < l.length; i++) if (map[l[i]] < 0) map[l[i]] = k++;
  const out = { pos: new Float32Array(k * 3), nor: new Int16Array(k * 4), uv: new Float32Array(k * 2), uv1: uv1 ? new Float32Array(k * 2) : null, corners: k, cells: pieces(levels, pos, p).map((c) => ({ box: c.box, lists: c.lists.map((l) => renumber(l, map)) })), wide: wide * p.scale, size: Math.max(texel, offs[0] * 2.5, fine ? 0 : 0.0008), errs: own ?? offs.map((x) => x * 2.5), steady: dim !== null, dim: dim === null ? null : new Float32Array(k) };
  for (let i = 0; i < total; i++) { const t = map[i]; if (t < 0) continue; if (dim !== null && i >= n) out.dim[t] = dim[i - n]; for (let c = 0; c < 3; c++) { out.pos[t * 3 + c] = pos[i * 3 + c]; out.nor[t * 4 + c] = Math.round(nor[i * 3 + c] * 32767); } out.uv[t * 2] = uv[i * 2]; out.uv[t * 2 + 1] = uv[i * 2 + 1]; if (uv1) { out.uv1[t * 2] = uv1[i * 2]; out.uv1[t * 2 + 1] = uv1[i * 2 + 1]; } }
  return out;
}

/**
 * job: {shapes: [g], parts: [{g, ...p}], light: with a second uv, most: corners per buffer, steps, fine} in the order they are to lie in. Returns buffers: {pos, nor, uv, uv1, member, index, sizes, list: [{part, size, wide,
 * errs, cells: [{box, from: [per size], count: [per size]}]}]}. known: Map with what was kept, name -> {lists, offs}, fresh: Map that gets what had to be made. The full sizes of all things lie one after the other, behind them the next coarser ones and so on, so that neighbours of one size are one stretch.
 * Every corner carries the number of its member + 2 (batches.js); what comes behind the point is how much brighter its colour is than its picture (crowns, shader.js).
 * steady: its sizes go by the distance alone, whether somebody walks or stands (distant.js).
 */
export function pack(S, { shapes, parts, light, most = MAX, steps, fine }, known = null, fresh = null) {
  const kept = new Map(), out = []; let list = [], corners = 0;
  const flush = () => {
    if (!list.length) return; const deep = Math.max(...list.map(([, s]) => s.errs.length)); let count = 0; for (const [, s] of list) for (const c of s.cells) for (const l of c.lists) count += l.length;
    const b = { pos: new Float32Array(corners * 3), nor: new Int16Array(corners * 4), uv: new Float32Array(corners * 2), uv1: light ? new Float32Array(corners * 2) : null, member: new Float32Array(corners), index: corners > 65535 ? new Uint32Array(count) : new Uint16Array(count), list: [] }; let v = 0, i = 0; const at = [];
    list.forEach(([part, s], nr) => {
      b.pos.set(s.pos, v * 3); b.nor.set(s.nor, v * 4); b.uv.set(s.uv, v * 2); if (light && s.uv1) b.uv1.set(s.uv1, v * 2); b.member.fill(nr + 2, v, v + s.corners); if (s.dim) for (let c = 0; c < s.corners; c++) b.member[v + c] += s.dim[c]; at.push(v); v += s.corners;
      b.list.push({ part, size: s.size, wide: s.wide, errs: s.errs, steady: s.steady, cells: s.cells.map((c) => ({ box: c.box, from: [], count: [] })) });
    });
    for (let nr = 0; nr < deep; nr++) list.forEach(([, s], q) => { if (nr < s.errs.length) s.cells.forEach((c, k) => { const l = c.lists[nr], e = b.list[q].cells[k]; e.from.push(i); e.count.push(l.length); for (let x = 0; x < l.length; x++) b.index[i++] = l[x] + at[q]; }); });
    out.push(b); list = []; corners = 0;
  };
  parts.forEach((p, nr) => {
    const key = `${p.g}|${p.m.join()}|${p.scale.toFixed(4)}|${p.texels}|${p.whole ? 1 : 0}${p.leaf ? 1 : 0}${p.crown ? 1 : 0}${p.gloss ? 1 : 0}|${p.cell ?? 0}`; let s = kept.get(key); if (!s) { const name = known || fresh ? nameOf(shapes[p.g], p, { steps, fine }) : null; kept.set(key, (s = simpler(S, shapes[p.g], p, { steps, fine, old: known?.get(name) ?? null, note: name && fresh ? (x) => fresh.set(name, x) : null }))); } if (s.corners > most) return;
    if (corners + s.corners > most) flush(); list.push([nr, s]); corners += s.corners;
  });
  flush(); return out;
}
/**
 * Several buffers of one kind (pack) as one: every buffer is a call in every picture, and the garden had seven for its leaves alone. list: [[buffers, first]], first: what is added to the numbers of its parts.
 */
export function join(list) {
  const sum = (f) => list.reduce((n, [b]) => n + f(b), 0), corners = sum((b) => b.pos.length / 3), count = sum((b) => b.index.length), out = { pos: new Float32Array(corners * 3), nor: new Int16Array(corners * 4), uv: new Float32Array(corners * 2), uv1: list[0][0].uv1 ? new Float32Array(corners * 2) : null, member: new Float32Array(corners), index: corners > 65535 ? new Uint32Array(count) : new Uint16Array(count), list: [] }; let v = 0, i = 0;
  for (const [b, first] of list) {
    const n = b.pos.length / 3, at = out.list.length, from = i; out.pos.set(b.pos, v * 3); out.nor.set(b.nor, v * 4); out.uv.set(b.uv, v * 2); if (out.uv1) out.uv1.set(b.uv1, v * 2); for (let k = 0; k < n; k++) out.member[v + k] = b.member[k] + at; for (let k = 0; k < b.index.length; k++) out.index[i++] = b.index[k] + v;
    for (const x of b.list) out.list.push({ ...x, part: x.part + first, cells: x.cells.map((c) => ({ box: c.box, from: c.from.map((f) => f + from), count: c.count })) }); v += n;
  }
  return out;
}
export const buffers = (b) => [b.pos, b.nor, b.uv, b.uv1, b.member, b.index].filter(Boolean).map((a) => a.buffer);
