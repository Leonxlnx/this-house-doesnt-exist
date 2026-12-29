// Single marks with a cause for wear.js: the grey around the handle of the bin, two scuffs on the third riser, crumbs under one stool, a drip
// below a pull, the ring of a glass. Each one lies once, at its own place, with its own angle, size and strength. Nothing here tiles.
//
// They need no texture of their own: behind the last slice of the field (one 3D texture for the house) follow small cells of 25 x 20 x 25 cm.
// A cell holds up to four marks of two texels each: place, picture | angle, half width, half height, strength and side. The pictures are the
// third layer of the detail texture (assets-src/generated/d_wear/atlas.mjs), 16 kinds with 4 variants.

export const MARKS = ['hand', 'grime', 'scuff', 'scrape', 'drip', 'crumbs', 'lint', 'wipe', 'ring', 'scratch', 'run', 'film', 'clean', 'hairs', 'sole', 'spill'];
const ID = Object.fromEntries(MARKS.map((n, i) => [n, i])), MODES = { grease: 0, darken: 1, solid: 2, film: 3, clean: 4 }, GATES = { all: 0, hand: 1, shoe: 2, water: 3 };
export const CELL = [0.125, 0.1, 0.125];
const LAT = 64, DEPTH = { lying: 0.016, upright: 0.030 }, SMALL = 0.005, OCT = 7;          // steps per cell, how far a surface may be from the mark, smallest half width, doublings up to the largest
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);

/** Colours and weights of the kinds (wear.json, "marks"): two times four numbers each. */
export function palette(table) {
  return MARKS.flatMap((n) => { const m = table[n] ?? {}, c = m.color ?? [0.5, 0.5, 0.5]; return [[c[0], c[1], c[2], m.cover ?? 0], [m.rough ?? 0.5, m.amount ?? 0, MODES[m.mode] ?? 0, GATES[m.on] ?? 0]]; });
}

// ================================================================ shader
export const MARK_UNIFORMS = /* glsl */`
uniform vec4 uWeVol;                       // cells of the marks across, first slice of them
uniform vec4 uWeCell;                      // 1 / size of a cell of the marks, end of the field (0 to 1)
uniform int uWeMost;                       // marks in a cell: 4. As a number in the text the compiler writes the loop out four times and needs seconds for it
uniform vec4 uWeKind[ 32 ];                // per kind: colour, cover | roughness, share, way it lies, what it needs
`;
/** p, n: place and direction of the surface at rest. lo: log2 of the size of a pixel on it. gate: how much of [everything, hands, shoes, water] this material takes. */
export const MARK_GLSL = /* glsl */`
void weMarks( vec3 p, vec3 n, float lo, vec4 gate, float on, inout vec3 col, inout float rough, inout float metal, inout vec2 veil, inout float clean ) {
  vec3 g = ( p - uWeMin ) * uWeCell.xyz, an = abs( n ), step_ = 1.0 / ( uWeCell.xyz * ${LAT}.0 );
  ivec3 h = ivec3( uWeVol.xyz ), c = clamp( ivec3( floor( g ) ), ivec3( 0 ), h - 1 );
  int ax = an.y > max( an.x, an.z ) ? 1 : an.x > an.z ? 0 : 2;
  float main_ = max( an.x, max( an.y, an.z ) ), along = ax == 1 ? n.y : ax == 0 ? n.x : n.z, code = float( ax * 2 ) + step( 0.0, along ), face = smoothstep( 0.60, 0.86, main_ ) * on;
  for ( int i = 0; i < uWeMost; i ++ ) {
    ivec3 at = ivec3( c.x, c.y + ( i & 1 ) * h.y, int( uWeVol.w ) + c.z + ( i >> 1 ) * h.z );
    vec4 a = floor( texelFetch( uWeMask, at, 0 ) * 255.0 + 0.5 );
    if ( a.a < 0.5 ) break;
    vec4 b = floor( texelFetch( uWeMask, at + ivec3( h.x, 0, 0 ), 0 ) * 255.0 + 0.5 );
    float pw = floor( b.a / 8.0 );
    if ( abs( b.a - pw * 8.0 - code ) > 0.5 ) continue;
    vec3 d = ( ( g - vec3( c ) - 0.5 ) * ${LAT}.0 - ( a.xyz - 128.0 ) ) * step_;           // metres from the middle of the mark
    if ( abs( ax == 1 ? d.y : ax == 0 ? d.x : d.z ) > ( ax == 1 ? ${DEPTH.lying.toFixed(3)} : ${DEPTH.upright.toFixed(3)} ) ) continue;
    vec2 q = ax == 1 ? d.xz : ax == 0 ? d.zy : d.xy, hs = ${SMALL.toFixed(3)} * exp2( b.gb * ${(OCT / 255).toFixed(8)} );
    float t = b.r * ${(Math.PI * 2 / 256).toFixed(8)}, cs = cos( t ), sn = sin( t );
    q = vec2( cs * q.x + sn * q.y, cs * q.y - sn * q.x ) / hs;
    if ( max( abs( q.x ), abs( q.y ) ) > 0.96 ) continue;
    int id = int( a.a ) - 1, kind = id >> 2, var_ = id & 3;
    vec4 pic = textureLod( uWeTex, vec3( ( vec2( float( kind & 3 ), float( kind >> 2 ) ) + 0.5 + 0.5 * q ) * 0.25, 2.0 ), clamp( lo + 7.0 - log2( min( hs.x, hs.y ) ), 0.0, 4.0 ) );
    float v = var_ == 0 ? pic.r : var_ == 1 ? pic.g : var_ == 2 ? pic.b : pic.a;
    if ( v < 0.004 ) continue;
    vec4 K = uWeKind[ kind * 2 ], R = uWeKind[ kind * 2 + 1 ];
    float s = pw / 31.0 * face * ( R.w < 0.5 ? gate.x : R.w < 1.5 ? gate.y : R.w < 2.5 ? gate.z : gate.w ), w = v * s, body = w;
    if ( R.z < 0.5 ) { col += w * K.a * ( 1.0 - metal ) * ( 1.0 - col ); col *= 1.0 - 0.16 * w * metal; metal *= 1.0 - 0.16 * w; veil += w * vec2( 0.034, 0.26 ); }                       // grease: only the reflection knows
    else if ( R.z < 1.5 ) { col *= mix( vec3( 1.0 ), K.rgb, w * K.a ); veil += w * vec2( 0.02, 0.2 ); }
    else if ( R.z < 2.5 ) { body = smoothstep( 0.46, 0.72, v ) * min( s * 1.6, 1.0 ); col *= 1.0 - 0.75 * v * step( v, 0.5 ) * min( s * 1.6, 1.0 ); col = mix( col, K.rgb * ( 0.45 + 4.2 * max( v - 0.76, 0.0 ) ), body * K.a ); metal *= 1.0 - body; }     // a body and the shade beside it
    else if ( R.z < 3.5 ) { col = mix( col, K.rgb, w * K.a ); metal *= 1.0 - w * K.a; veil += w * vec2( 0.05, 0.3 ); }
    else { clean = max( clean, w ); body = 0.0; }
    rough = mix( rough, R.x, min( body * R.y, 1.0 ) );
  }
}
`;

// ================================================================ the store behind the field
/** Adds the room for the marks to a field: n even, data long enough. Returns {h, z0, depth}. */
export const volume = (n) => { const h = n.map((v) => v / 2); return { h, z0: n[2] + 1, depth: n[2] + 1 + 2 * h[2] }; };
const planeOf = (ax) => (ax === 1 ? [0, 2] : ax === 0 ? [2, 1] : [0, 1]);
const texel = (f, i, j, k) => ((k * f.n[1] + j) * f.n[0] + i) * 4;
/** Cells a mark touches, or null when it does not fit the way places are written. */
function cellsOf(f, m) {
  const size = CELL.map((c) => c * 2), ax = m.code >> 1, [iu, iv] = planeOf(ax), cs = Math.cos(m.a), sn = Math.sin(m.a), eu = Math.abs(cs) * m.hu + Math.abs(sn) * m.hv, ev = Math.abs(sn) * m.hu + Math.abs(cs) * m.hv, ext = [0, 0, 0]; ext[iu] = eu; ext[iv] = ev; ext[ax] = ax === 1 ? DEPTH.lying : DEPTH.upright;
  const p = [m.x, m.y, m.z].map((v, i) => v - f.lo[i]), M = p.map((v, i) => Math.round(v / size[i] * LAT)), a = p.map((v, i) => Math.floor((v - ext[i]) / size[i])), b = p.map((v, i) => Math.floor((v + ext[i]) / size[i])), out = [];
  if (a.some((v) => v < 1) || b.some((v, i) => v > f.vol.h[i] - 2)) return null;
  for (let k = a[2]; k <= b[2]; k++) for (let j = a[1]; j <= b[1]; j++) for (let i = a[0]; i <= b[0]; i++) {
    const c = [i, j, k], du = (c[iu] + 0.5) * size[iu] - p[iu], dv = (c[iv] + 0.5) * size[iv] - p[iv];
    if (Math.abs(cs * du + sn * dv) > m.hu + (Math.abs(cs) * size[iu] + Math.abs(sn) * size[iv]) / 2 || Math.abs(cs * dv - sn * du) > m.hv + (Math.abs(sn) * size[iu] + Math.abs(cs) * size[iv]) / 2) continue;
    const rel = M.map((v, q) => v - LAT * c[q] - LAT / 2 + 128); if (rel.some((v) => v < 0 || v > 255)) return null; out.push([c, rel]);
  }
  return out;
}
/** Writes one mark: {kind, variant, x, y, z, code, a, hu, hv, s}. False when a cell is full: a mark is never cut. */
export function layMark(f, m) {
  const cells = cellsOf(f, m); if (!cells?.length) return false; const { h, z0 } = f.vol, slots = [];
  for (const [c] of cells) { let i = 0; for (; i < 4; i++) if (!f.data[texel(f, c[0], c[1] + (i & 1) * h[1], z0 + c[2] + (i >> 1) * h[2]) + 3]) break; if (i === 4) return false; slots.push(i); }
  const enc = (v) => Math.round(clamp(Math.log2(v / SMALL) / OCT) * 255), id = 1 + ID[m.kind] * 4 + (m.variant & 3), ang = ((Math.round(m.a / (Math.PI * 2) * 256) % 256) + 256) % 256, last = clamp(Math.round(m.s * 31), 1, 31) * 8 + m.code;
  cells.forEach(([c, rel], q) => { const o = texel(f, c[0], c[1] + (slots[q] & 1) * h[1], z0 + c[2] + (slots[q] >> 1) * h[2]), e = o + h[0] * 4; f.data.set([...rel, id], o); f.data.set([ang, enc(m.hu), enc(m.hv), last], e); const t = (f.touched ??= [...c, ...c]); for (let i = 0; i < 3; i++) { t[i] = Math.min(t[i], c[i]); t[i + 3] = Math.max(t[i + 3], c[i]); } });
  return true;
}
/** The same reading as in the shader, for tests and offline pictures: marks at a place with their picture coordinates. */
export function readMarks(f, p, code) {
  const size = CELL.map((c) => c * 2), g = p.map((v, i) => (v - f.lo[i]) / size[i]), c = g.map((v, i) => clamp(Math.floor(v), 0, f.vol.h[i] - 1)), { h, z0 } = f.vol, out = [], ax = code >> 1, [iu, iv] = planeOf(ax);
  for (let i = 0; i < 4; i++) {
    const o = texel(f, c[0], c[1] + (i & 1) * h[1], z0 + c[2] + (i >> 1) * h[2]), e = o + h[0] * 4, D = f.data; if (!D[o + 3]) break; const pw = D[e + 3] >> 3; if ((D[e + 3] & 7) !== code) continue;
    const d = g.map((v, q) => ((v - c[q] - 0.5) * LAT - (D[o + q] - 128)) * size[q] / LAT); if (Math.abs(d[ax]) > (ax === 1 ? DEPTH.lying : DEPTH.upright)) continue;
    const t = D[e] / 256 * Math.PI * 2, hu = SMALL * 2 ** (D[e + 1] / 255 * OCT), hv = SMALL * 2 ** (D[e + 2] / 255 * OCT), x = (Math.cos(t) * d[iu] + Math.sin(t) * d[iv]) / hu, y = (Math.cos(t) * d[iv] - Math.sin(t) * d[iu]) / hv; if (Math.max(Math.abs(x), Math.abs(y)) > 0.96) continue;
    out.push({ id: D[o + 3] - 1, x, y, s: pw / 31, half: Math.min(hu, hv) });
  }
  return out;
}

// ================================================================ where they lie
/** Same room, same marks, every time. */
export function dice(text) { let s = 2166136261; for (const c of text) s = Math.imul(s ^ c.charCodeAt(0), 16777619); const rnd = () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; rnd.in = (a, b) => a + (b - a) * rnd(); rnd.near = (m, d) => m + d * (rnd() + rnd() + rnd() - 1.5) / 1.5; rnd.yes = (p) => rnd() < p; rnd.int = (n) => Math.floor(rnd() * n); return rnd; }

/**
 * Finds the places in a room. A generator, yields between the groups.
 * G: the cells of the room {nx, ny, nz, sx, sy, sz, ox, oy, oz, flags, level, near, face, area, lane, W, R, stairs}, see roomField in wear.js. face[side * n + cell]:
 * where in its cell the largest surface that looks to `side` (0 -x, 1 +x, 2 -y, 3 +y, 4 -z, 5 +z) lies, 212 steps per cell.
 * hot: handles, wet: taps, stuff: [{tag, box, yaw}] things that leave marks around them, doors: [{x, z, nx, nz, ux, uz, half, sill, head, out, glass}] openings seen from this room.
 * lay(mark) -> true when it found room. amount: 1 = an ordinary Saturday. without: kinds that a tidy house does not have (the others lie where they always do).
 */
export function* placeMarks(G, { id = 'room', hot = [], wet = [], stuff = [], doors = [], amount = 1, without = null }, lay) {
  const { nx, ny, nz, sy, ox, oy, oz, flags, level, near, face, area, W, R, stairs } = G, sz = nx, n = nx * ny * nz, org = [ox, oy, oz], dim = [nx, ny, nz], jump = [1, sy, sz], rnd = dice(id), count = {}; let missed = 0;
  const cellAt = (x, y, z) => { const i = Math.floor((x - ox) / CELL[0]), j = Math.floor((y - oy) / CELL[1]), k = Math.floor((z - oz) / CELL[2]); return i < 0 || j < 0 || k < 0 || i >= nx || j >= ny || k >= nz ? -1 : j * sy + k * sz + i; };
  const air = (x, y, z) => { const c = cellAt(x, y, z); return c >= 0 && (flags[c] & 16) > 0; }, centre = (c) => { const p = c % sy, i = p % nx; return [ox + (i + 0.5) * CELL[0], oy + (Math.floor(c / sy) + 0.5) * CELL[1], oz + ((p - i) / nx + 0.5) * CELL[2]]; };
  /** First surface from a point into a direction (0 -x, 1 +x, 2 -y, 3 +y, 4 -z, 5 +z) that looks back. */
  function surf(x, y, z, dir, reach) {
    const ax = dir >> 1, up = dir & 1, side = ax * 2 + (up ? 0 : 1), p = [x, y, z], g = p.map((v, i) => (v - org[i]) / CELL[i]), i = g.map(Math.floor); if (i.some((v, q) => v < 0 || v >= dim[q])) return null; let c = i[1] * sy + i[2] * sz + i[0];
    for (let s = 0, at = i[ax]; s <= reach / CELL[ax] + 1 && at >= 0 && at < dim[ax]; s++, at += up ? 1 : -1, c += up ? jump[ax] : -jump[ax]) {
      if (!(area[side * n + c] > 60)) continue; const w = at + face[side * n + c] / 212 - 0.1, away = (w - g[ax]) * (up ? 1 : -1) * CELL[ax]; if (away < -0.004 || away > reach) continue; const q = [x, y, z]; q[ax] = org[ax] + w * CELL[ax]; return { x: q[0], y: q[1], z: q[2], code: side, away };
    }
    return null;
  }
  const down = (x, y, z, reach = 0.3) => surf(x, y, z, 2, reach);
  const laid = []; let why = '';
  function put(kind, at, { v = rnd.int(4), hu, hv = hu, a = rnd() * Math.PI * 2, s = 0.5, apart = 0 }) {
    if (!at || without?.has(kind)) return false; if (apart && laid.some((m) => m.kind === kind && m.code === at.code && Math.hypot(m.x - at.x, m.y - at.y, m.z - at.z) < apart)) return false;
    const m = { kind, why, variant: v, x: at.x, y: at.y, z: at.z, code: at.code, a, hu, hv, s: clamp(s * amount) }; if (!lay(m)) { missed++; return false; } laid.push(m); count[kind] = (count[kind] ?? 0) + 1; return true;
  }
  const flat = (r) => rnd.near(0, r);                              // an angle close to upright
  const upright = (h) => (h.ax === undefined ? [0, 1, 4, 5] : [h.ax * 2, h.ax * 2 + 1]);
  /** The front a handle sits on: seen from the open side. */
  function front(h) { let best = null; for (const dir of upright(h)) { const ax = dir >> 1, s = dir & 1 ? -1 : 1, o = [h.x, h.y, h.z]; o[ax] += s * 0.17; if (!air(...o)) continue; const f = surf(...o, dir, 0.30); if (f && (!best || Math.abs(f.away - 0.17) < Math.abs(best.away - 0.17))) best = f; } return best; }
  const beside = (f, u, y) => (f.code >> 1 === 0 ? { ...f, z: f.z + u, y: f.y + y } : { ...f, x: f.x + u, y: f.y + y });

  // ---- hands: doors, fronts, drawers, switches, window locks
  for (const h of hot) {
    why = h.tag ?? '';
    const tag = h.tag ?? '', pane = /window|^win_| win_/i.test(tag), often = !pane && /sink|trash|cutlery|snack|mugs|coffee drawer 1|fridge|freezer|dish|patio|mud|front/i.test(tag), busy = (h.k ?? 1) * (often ? rnd.in(0.75, 1.1) : rnd() ** 1.8);
    if (/\blid\b|tray|shelf|rack/i.test(tag)) continue;
    if (h.type === 'door') {
      const both = [h.ax * 2, h.ax * 2 + 1], child = rnd.int(2);
      for (const [i, dir] of both.entries()) { const s = dir & 1 ? -1 : 1, o = [h.x, h.y, h.z]; o[h.ax] += s * 0.10; const f = surf(...o, dir, 0.16); if (!f) continue; const in_ = h.in ?? 0;
        put('grime', beside(f, in_ * rnd.in(0.00, 0.03), rnd.near(0.01, 0.03)), { hu: rnd.in(0.055, 0.075), hv: rnd.in(0.075, 0.105), a: flat(0.25), s: 0.42 + 0.34 * busy * rnd(), apart: 0.1 });
        if (rnd.yes(0.6)) put('hand', beside(f, in_ * rnd.in(0.05, 0.16), rnd.in(0.12, 0.34)), { v: 2, hu: 0.095, a: flat(0.5), s: rnd.in(0.5, 0.9) });
        if (i === child) put('grime', beside(f, in_ * rnd.in(-0.02, 0.05), rnd.in(-0.34, -0.2)), { hu: rnd.in(0.048, 0.062), hv: rnd.in(0.055, 0.08), a: flat(0.6), s: rnd.in(0.25, 0.45) }); }
      continue;
    }
    if (h.type === 'knob') continue; const f = front(h); if (!f) continue;
    if (h.type === 'switch') { put('grime', beside(f, flat(0.012), rnd.near(-0.005, 0.02)), { hu: rnd.in(0.058, 0.08), hv: rnd.in(0.07, 0.095), a: flat(0.2), s: rnd.in(0.34, 0.6), apart: 0.13 }); continue; }
    if (h.type === 'lock') { put('grime', beside(f, flat(0.05), rnd.in(-0.05, -0.01)), { hu: rnd.in(0.035, 0.05), hv: rnd.in(0.03, 0.045), a: flat(0.5), s: rnd.in(0.3, 0.5), apart: 0.12 }); continue; }
    const wide = h.type === 'drawer' || h.type === 'flap', shiny = /fridge|freezer|oven|dish|micro|steel/i.test(h.tag ?? '');
    if (shiny) { if (h.k === undefined || h.k > 0.5) { put('hand', beside(f, (h.in ?? 0) * rnd.in(0.02, 0.06) + flat(0.02), rnd.near(0, 0.05)), { v: 0, hu: 0.085, hv: rnd.in(0.085, 0.11), a: wide ? Math.PI / 2 + flat(0.3) : flat(0.3), s: rnd.in(0.65, 1), apart: 0.12 }); if (rnd.yes(0.55)) put('hand', beside(f, (h.in ?? (rnd.yes(0.5) ? 1 : -1)) * rnd.in(0.10, 0.22), rnd.in(-0.42, -0.12)), { v: rnd.yes(0.5) ? 1 : 3, hu: rnd.in(0.055, 0.07), a: flat(0.7), s: rnd.in(0.55, 0.95) }); } continue; }
    if (pane) { put('grime', beside(f, flat(0.03), flat(0.02)), { hu: 0.05, hv: rnd.in(0.028, 0.04), a: flat(0.3), s: rnd.in(0.25, 0.45), apart: 0.2 }); continue; }
    if (busy > 0.22 || rnd.yes(0.15)) put('grime', beside(f, flat(0.02), rnd.near(-0.012, 0.02)), { hu: wide ? rnd.in(0.065, 0.10) : rnd.in(0.04, 0.055), hv: wide ? rnd.in(0.03, 0.042) : rnd.in(0.055, 0.08), a: flat(0.15), s: 0.16 + 0.60 * busy * rnd.in(0.7, 1), apart: 0.09 });
    if ((count.drip ?? 0) < 3 && rnd.yes(/sink|trash|coffee/i.test(tag) ? 0.6 : 0.03)) put('drip', beside(f, flat(0.05), -rnd.in(0.09, 0.13)), { hu: rnd.in(0.010, 0.014), hv: rnd.in(0.05, 0.085), a: flat(0.02), s: rnd.in(0.45, 0.75), apart: 0.35 });
  }
  yield;

  // ---- stairs: toes against the risers, lint in the corners of the treads
  why = ''; const treads = []; for (let c = sy; c < n; c++) if (flags[c] & 16 && stairs[c % sy] && flags[c - sy] & 4 && level[c] < 0.2) treads.push(c);
  if (treads.length) {
    const want = Math.round(clamp(treads.length / 24, 6, 28)); let toes = 0, wads = 0;
    for (let t = 0; t < want * 14 && toes < want; t++) { const c = treads[rnd.int(treads.length)]; if (near[c] > 6 || rnd() > 0.25 + W[c]) continue; const [x, y, z] = centre(c), base = down(x, y, z, 0.2); if (!base) continue; const dir = [0, 1, 4, 5][rnd.int(4)], f = surf(x + flat(0.05), base.y + 0.06, z + flat(0.05), dir, 0.24); if (!f) continue; if (put('scuff', { ...f, y: base.y + rnd.in(0.035, 0.125) }, { hu: rnd.in(0.034, 0.062), hv: rnd.in(0.040, 0.070), a: flat(0.35), s: 0.35 + 0.65 * rnd() ** 0.7, apart: 0.10 })) toes++; }
    for (let t = 0; t < 400 && wads < Math.max(2, want / 4); t++) { const c = treads[rnd.int(treads.length)], q = corner(c, 0.16); if (q && put('lint', q.at, { hu: rnd.in(0.035, 0.05), hv: rnd.in(0.028, 0.04), a: q.a, s: rnd.in(0.45, 0.8), apart: 0.4 })) wads++; }
  }
  /** The corner next to a cell on the floor: two upright surfaces at a right angle. */
  function corner(c, reach) {
    const [x, y, z] = centre(c), base = down(x, y, z, 0.2); if (!base) return null; const yy = base.y + 0.05, a = [surf(x, yy, z, 0, reach), surf(x, yy, z, 1, reach)].filter(Boolean)[0], b = [surf(x, yy, z, 4, reach), surf(x, yy, z, 5, reach)].filter(Boolean)[0]; if (!a || !b) return null;
    const dx = Math.sign(a.x - x) || 1, dz = Math.sign(b.z - z) || 1; return { at: { ...base, x: a.x - dx * rnd.in(0.022, 0.04), z: b.z - dz * rnd.in(0.022, 0.04) }, x: a.x, z: b.z, base, dx, dz, a: Math.atan2(dz, dx) + Math.PI / 2 + flat(0.4) };
  }
  yield;

  // ---- floor and baseboards
  const floor = [], edge = []; for (let c = sy; c < n; c++) if (flags[c] & 16 && !stairs[c % sy] && level[c] > -0.05 && level[c] < 0.14 && flags[c - sy] & 1) { floor.push(c); if (near[c] <= 4) edge.push(c); }
  if (edge.length) {
    const metres = edge.length * 0.125, want = Math.round(clamp(metres / 2.1, 2, 30)); let hits = 0, wads = 0;
    for (let t = 0; t < want * 12 && hits < want; t++) {
      const c = edge[rnd.int(edge.length)]; if (rnd() > 0.22 + 1.1 * W[c]) continue; const [x, y, z] = centre(c), base = down(x, y, z, 0.2); if (!base) continue; const f = surf(x + flat(0.05), base.y + 0.07, z + flat(0.05), [0, 1, 4, 5][rnd.int(4)], 0.2); if (!f) continue;
      const vac = rnd.yes(0.3); if (put(vac ? 'scrape' : 'scuff', { ...f, y: base.y + (vac ? rnd.in(0.045, 0.075) : rnd.in(0.025, 0.105)) }, vac ? { v: rnd.int(4), hu: rnd.in(0.06, 0.12), hv: rnd.in(0.018, 0.028), a: flat(0.04), s: rnd.in(0.5, 0.9), apart: 0.3 } : { hu: rnd.in(0.030, 0.058), hv: rnd.in(0.034, 0.062), a: flat(0.5), s: 0.35 + 0.65 * rnd(), apart: 0.18 })) hits++;
    }
    for (let t = 0; t < edge.length; t++) { const q = corner(edge[t], 0.15); if (!q || laid.some((m) => m.kind === 'corner' && Math.hypot(m.x - q.x, m.z - q.z) < 0.3)) continue; laid.push({ kind: 'corner', x: q.x, y: q.base.y, z: q.z }); const hidden = R[edge[t]] > 0.3;
      if (rnd.yes(hidden ? 0.8 : 0.45)) put('film', { ...q.base, x: q.x - q.dx * 0.075, z: q.z - q.dz * 0.075 }, { v: 2, hu: 0.085, a: Math.atan2(q.dz, q.dx) - Math.PI * 1.25, s: hidden ? rnd.in(0.45, 0.8) : rnd.in(0.2, 0.45) });
      if (wads < 7 && rnd.yes(hidden ? 0.6 : 0.3) && put('lint', q.at, { hu: rnd.in(0.03, 0.055), hv: rnd.in(0.025, 0.045), a: q.a, s: rnd.in(0.4, 0.8) })) wads++; if ((t & 31) === 31) yield; }
    // hair collects along the walls and under things, a few lie in the open
    const hairs = Math.round(clamp(floor.length * 0.0156 / 4.5, 2, 9)); let k = 0; for (let t = 0; t < 200 && k < hairs; t++) { const from = rnd.yes(0.65) ? edge : floor, c = from[rnd.int(from.length)]; if (W[c] > 0.5 && rnd.yes(0.8)) continue; const [x, y, z] = centre(c); if (put('hairs', down(x + flat(0.06), y, z + flat(0.06), 0.2), { hu: rnd.in(0.055, 0.085), s: rnd.in(0.4, 0.85), apart: 0.5 })) k++; }
  }
  yield;

  // ---- openings: where a shoulder and small hands pass, what came in with the shoes, the inside of the panes
  for (const d of doors) {
    const inside = (u, y, o) => [d.x + d.ux * u + d.nx * o, d.sill + y, d.z + d.uz * u + d.nz * o], into = Math.abs(d.nx) > Math.abs(d.nz) ? (d.nx > 0 ? 0 : 1) : (d.nz > 0 ? 4 : 5);
    if (!d.glass || d.sill < 0.3 + (d.floor ?? 0)) for (const s of [-1, 1]) {
      const at = (y, o = 0.045) => surf(...inside(s * (d.half + o), y, 0.30), into, 0.34);
      if (rnd.yes(0.55)) put('grime', at(rnd.in(0.95, 1.25)), { hu: rnd.in(0.030, 0.042), hv: rnd.in(0.07, 0.12), a: flat(0.08), s: rnd.in(0.25, 0.5) });
      if (rnd.yes(0.35)) put('grime', at(rnd.in(0.55, 0.8)), { hu: rnd.in(0.026, 0.036), hv: rnd.in(0.035, 0.06), a: flat(0.3), s: rnd.in(0.25, 0.45) });
      if (rnd.yes(0.5)) put(rnd.yes(0.5) ? 'scrape' : 'scuff', at(rnd.in(0.06, 0.42)), { v: 2 + rnd.int(2), hu: 0.034, hv: 0.038, a: flat(1.2), s: rnd.in(0.45, 0.85) });
    }
    if (d.out && d.door) { const side = Math.atan2(d.nz, d.nx); let left = rnd.yes(0.5) ? 1 : -1; for (let i = 0, o = rnd.in(0.28, 0.42); i < 4; i++, o += rnd.in(0.34, 0.5), left = -left) if (rnd.yes(0.75)) { const p = inside(left * rnd.in(0.07, 0.13) + flat(0.12), 0.08, o), f = down(p[0], (d.floor ?? d.sill) + 0.09, p[2], 0.2); put('sole', f, { v: i === 3 ? 2 : rnd.int(2), hu: 0.052, hv: 0.145 * (i === 3 ? 0.72 : 1), a: side - Math.PI / 2 + flat(0.35), s: rnd.in(0.35, 0.7) * (1 - 0.13 * i) }); }
      if (/patio|back|mud|garage/i.test(d.id ?? '')) for (let i = 0, o = rnd.in(0.35, 0.6); i < 3; i++, o += rnd.in(0.2, 0.36)) { const p = inside((i & 1 ? 0.07 : -0.05) + d.half * 0.45, 0.08, o); put('sole', down(p[0], (d.floor ?? d.sill) + 0.09, p[2], 0.2), { v: 3, hu: 0.033, a: side - Math.PI / 2 + flat(0.4), s: rnd.in(0.4, 0.7) }); } }
    if (d.glass) {
      const high = d.head - d.sill, low = d.sill - (d.floor ?? 0), at = (u, y) => surf(...inside(u * d.half, y, 0.24), into, 0.45), child = clamp(rnd.in(0.72, 0.98) - low, 0.12, high * 0.8);
      if (rnd.yes(0.7)) put('hand', at(rnd.in(-0.6, 0.6), clamp(high * 0.5 + rnd.in(-0.16, -0.05), 0.12, 1.5)), { v: 1, hu: 0.085, a: flat(0.6), s: rnd.in(0.5, 0.9) });
      if (low < 0.8 && rnd.yes(d.door ? 0.95 : 0.45)) put('hand', at(rnd.in(-0.55, 0.55), child), { v: 2 + rnd.int(2), hu: rnd.in(0.058, 0.07), a: flat(0.8), s: rnd.in(0.55, 1) });
      for (let i = 0; i < 2; i++) if (rnd.yes(0.6)) put('wipe', at(rnd.in(-0.5, 0.5), high * rnd.in(0.3, 0.75)), { hu: rnd.in(0.16, 0.25), hv: rnd.in(0.15, 0.22), a: rnd() * 6.283, s: rnd.in(0.25, 0.6) });
    }
  }
  yield;

  // ---- things that leave something around them
  /** The side of an upright thing that people look at: the one with more free space in front. */
  const facing = (o, dirs) => { let best = null, most = 0; for (const dir of dirs) { const ax = dir >> 1, s = dir & 1 ? -1 : 1; let free = 0; for (const d of [0.2, 0.35, 0.55, 0.8, 1.1, 1.5]) { const p = [...o]; p[ax] += s * d; if (air(...p)) free++; } if (free > most) { most = free; const p = [...o]; p[ax] += s * 0.25; best = [dir, p]; } } return best; };
  const on = (box, u, v, y = 0.08) => { const x = (box.min.x + box.max.x) / 2 + u * (box.max.x - box.min.x) / 2, z = (box.min.z + box.max.z) / 2 + v * (box.max.z - box.min.z) / 2; return surf(x, box.max.y + y, z, 2, y + 0.16); };
  const ground = (x, y, z, reach = 0.35) => surf(x, y, z, 2, reach), eaters = stuff.filter((s) => s.tag === 'eat'), messy = new Set(eaters.length > 2 ? [rnd.int(eaters.length), rnd.int(eaters.length)] : [0]);
  for (const s of stuff) {
    why = s.name ?? s.tag; const b = s.box, cx = (b.min.x + b.max.x) / 2, cz = (b.min.z + b.max.z) / 2, w = b.max.x - b.min.x, dp = b.max.z - b.min.z, long = w > dp;
    if (s.tag === 'toaster') { for (let i = 0; i < 2; i++) { const a = rnd() * 6.283; put('crumbs', ground(cx + Math.cos(a) * (w / 2 + 0.05), b.min.y + 0.07, cz + Math.sin(a) * (dp / 2 + 0.05), 0.16), { v: i ? 3 : 0, hu: rnd.in(0.09, 0.13), s: 1 }); } }
    else if (s.tag === 'eat' && messy.has(eaters.indexOf(s))) { const a = rnd() * 6.283; put('crumbs', ground(cx + Math.cos(a) * 0.16, b.min.y + 0.07, cz + Math.sin(a) * 0.16, 0.2), { v: rnd.yes(0.5) ? 0 : 2, hu: rnd.in(0.13, 0.17), s: 1 }); if (rnd.yes(0.4)) put('spill', ground(cx + flat(0.25), b.min.y + 0.07, cz + flat(0.25), 0.2), { hu: rnd.in(0.03, 0.045), s: rnd.in(0.4, 0.75) }); }
    else if (s.tag === 'low table' || s.tag === 'table') {
      const top = (u, v) => on(b, u, v), rings = s.tag === 'low table' ? 1 + rnd.int(3) : rnd.int(2); for (let i = 0, u = rnd.in(-0.6, 0.6), v = rnd.in(0.25, 0.6) * (rnd.yes(0.5) ? 1 : -1); i < rings; i++) { put('ring', top(u, v), { hu: rnd.in(0.040, 0.050), s: rnd.in(0.35, 0.75) }); if (rnd.yes(0.4)) { u += 0.12; v += 0.1; } else { u = rnd.in(-0.7, 0.7); v = rnd.in(-0.65, 0.65); } }
      for (let i = 0, k = 1 + (Math.max(w, dp) > 1.4 ? 2 : 0); i < k; i++) put('wipe', top(rnd.in(-0.7, 0.7), rnd.in(-0.5, 0.5)), { hu: rnd.in(0.17, 0.25), hv: rnd.in(0.15, 0.22), s: rnd.in(0.4, 0.85) });
      if (rnd.yes(0.6)) put('hand', top(rnd.in(-0.8, 0.8), (rnd.yes(0.5) ? 1 : -1) * rnd.in(0.75, 0.9)), { v: 2, hu: 0.09, s: rnd.in(0.4, 0.8) }); if (s.tag === 'table' && rnd.yes(0.7)) put('crumbs', top(rnd.in(-0.75, 0.75), (rnd.yes(0.5) ? 1 : -1) * rnd.in(0.4, 0.7)), { v: 1, hu: rnd.in(0.08, 0.11), s: 0.9 });
    }
    else if (s.tag === 'screen') {
      const look = facing([cx, (b.min.y + b.max.y) / 2, cz], long ? [4, 5] : [0, 1]); if (!look) continue; const [dir, o] = look, half = (long ? w : dp) / 2, at = (u, y) => { const p = [...o]; p[long ? 0 : 2] += u; p[1] = y; return surf(...p, dir, 0.4); };
      for (let u = -half + 0.2; u < half - 0.1; u += 0.40) put('film', at(u + flat(0.03), b.min.y + 0.026), { v: rnd.int(2), hu: rnd.in(0.21, 0.24), hv: rnd.in(0.012, 0.018), a: 0, s: rnd.in(0.22, 0.42) });
      if (half > 0.35) { const side = rnd.yes(0.5) ? 1 : -1; put('hand', at(side * half * rnd.in(0.55, 0.8), b.min.y + rnd.in(0.10, 0.22)), { v: 3, hu: 0.062, a: flat(0.6), s: rnd.in(0.55, 0.85) }); put('wipe', at(-side * half * rnd.in(0.2, 0.6), (b.min.y + b.max.y) / 2 + flat(0.1)), { v: 2, hu: 0.25, hv: 0.18, a: rnd() * 6.283, s: 0.35 }); }
    }
    else if (s.tag === 'mirror') {
      const look = facing([cx, (b.min.y + b.max.y) / 2, cz], long ? [4, 5] : [0, 1]); if (!look) continue; const [dir, o] = look, half = (long ? w : dp) / 2, tall = (b.max.y - b.min.y) / 2, at = (u, y) => { const p = [...o]; p[long ? 0 : 2] += u; p[1] += y; return surf(...p, dir, 0.4); };
      const side = rnd.yes(0.5) ? 1 : -1, r = 0.80; put('hand', at(side * half * r * 0.72, -tall * r * 0.62), { v: 3, hu: 0.075, a: flat(0.8), s: rnd.in(0.6, 0.9) }); if (rnd.yes(0.6)) put('hand', at(side * half * r * 0.86, -tall * r * 0.18), { v: 1, hu: 0.08, a: -side * rnd.in(0.4, 1.1), s: rnd.in(0.35, 0.55) });
      put('wipe', at(-side * half * 0.25, tall * 0.2), { v: 0, hu: Math.min(0.25, half * 0.7), hv: Math.min(0.22, tall * 0.7), a: rnd() * 6.283, s: 0.4 }); if (half > 0.3) put('wipe', at(side * half * 0.3, -tall * 0.25), { v: 3, hu: 0.18, hv: 0.17, a: rnd() * 6.283, s: 0.3 });
    }
    else if (s.tag === 'lock') for (const dir of long ? [0, 1, 4, 5] : [4, 5, 0, 1]) { const p = [cx, (b.min.y + b.max.y) / 2, cz]; p[dir >> 1] += (dir & 1 ? -1 : 1) * 0.10; const f = surf(...p, dir, 0.16); if (f) { put('scratch', { ...f, y: f.y - 0.01 }, { v: 3, hu: 0.030, a: flat(0.7), s: rnd.in(0.5, 0.75), apart: 0.05 }); } }
    if (s.tag === 'chair' || s.tag === 'eat') if (rnd.yes(0.4)) { const a = s.yaw ?? 0, side = rnd.yes(0.5) ? 1 : -1, back = rnd.in(-0.1, 0.35); put('scratch', ground(cx + Math.sin(a) * back + Math.cos(a) * side * 0.18, b.min.y + 0.07, cz + Math.cos(a) * back - Math.sin(a) * side * 0.18, 0.2), { v: rnd.int(3), hu: rnd.in(0.10, 0.17), a: Math.PI / 2 - a + flat(0.35), s: rnd.in(0.4, 0.8) }); }
    if (s.tag === 'soft' && rnd.yes(0.9)) for (let i = 0; i < 2; i++) { const a = rnd() * 6.283; put('hairs', ground(cx + Math.cos(a) * (w / 2 + 0.12), b.min.y + 0.09, cz + Math.sin(a) * (dp / 2 + 0.12), 0.24), { v: 2, hu: rnd.in(0.07, 0.095), s: rnd.in(0.5, 0.85) }); }
  }
  yield;

  // ---- water: most of it close to the tap, on the wall behind it as short runs
  for (const q of wet) {
    if ((q.r ?? 1) > 0.65 || (q.r ?? 0) < 0.3) continue;
    for (let i = 0; i < 5; i++) { const a = rnd() * 6.283, r = 0.07 + 0.2 * rnd() ** 1.6; put('run', surf(q.x + Math.cos(a) * r, q.y + 0.02, q.z + Math.sin(a) * r, 2, 0.6), { v: 2 + rnd.int(2), hu: rnd.in(0.045, 0.075), s: rnd.in(0.45, 0.95) }); }
    for (const dir of [0, 1, 4, 5]) for (const u of [rnd.in(-0.16, -0.03), rnd.in(0.03, 0.16)]) { const o = [q.x, q.y - rnd.in(-0.04, 0.16), q.z]; o[dir >> 1 ? 0 : 2] += u; const f = surf(...o, dir, 0.42); if (f && rnd.yes(0.85)) put('run', f, { v: rnd.int(2), hu: rnd.in(0.05, 0.07), hv: rnd.in(0.06, 0.09), a: 0, s: rnd.in(0.4, 0.85), apart: 0.08 }); }
  }
  // ---- dusty boards: things were pushed a little, books are pulled out now and then
  const books = [];
  for (const s of stuff) {
    if (s.tag !== 'prop' && s.tag !== 'book') continue; const b = s.box, w = b.max.x - b.min.x, dp = b.max.z - b.min.z, c = cellAt((b.min.x + b.max.x) / 2, b.min.y + 0.05, (b.min.z + b.max.z) / 2); if (c < 0 || R[c] < 0.2 || level[c] < 0.3) { const d = cellAt((b.min.x + b.max.x) / 2, b.min.y + 0.15, (b.min.z + b.max.z) / 2); if (d < 0 || R[d] < 0.2 || level[d] < 0.4) continue; }
    if (s.tag === 'book') { if (b.max.y - b.min.y > 0.13) books.push(b); continue; }
    if (Math.max(w, dp) < 0.045 || Math.max(w, dp) > 0.42 || !rnd.yes(0.5)) continue; const a = rnd() * 6.283, o = rnd.in(0.008, 0.026), round = Math.abs(w - dp) < 0.12 * Math.max(w, dp);
    put('clean', ground((b.min.x + b.max.x) / 2 + Math.cos(a) * o, b.min.y + 0.05, (b.min.z + b.max.z) / 2 + Math.sin(a) * o, 0.1), { v: round ? 0 : 1, hu: w / 1.6, hv: dp / 1.6, a: 0, s: rnd.in(0.6, 0.95) });
  }
  for (const b of books) { const cx = (b.min.x + b.max.x) / 2, cz = (b.min.z + b.max.z) / 2; for (const [dx, dz, half] of [[1, 0, (b.max.x - b.min.x) / 2], [-1, 0, (b.max.x - b.min.x) / 2], [0, 1, (b.max.z - b.min.z) / 2], [0, -1, (b.max.z - b.min.z) / 2]]) { const x = cx + dx * (half + 0.03), z = cz + dz * (half + 0.03); if (!air(cx + dx * (half + 0.16), b.max.y - 0.02, cz + dz * (half + 0.16))) continue; const f = ground(x, b.min.y + 0.05, z, 0.09); if (f && rnd.yes(0.5)) put('clean', f, { v: 2, hu: dz ? 0.10 : 0.06, hv: dz ? 0.06 : 0.10, a: dz ? 0 : Math.PI / 2, s: rnd.in(0.45, 0.85), apart: 0.21 }); break; } }
  return { count, missed, list: laid.filter((m) => m.code !== undefined) };
}
