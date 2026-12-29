// The ground one drives on: our driveway, Larkspur Lane as Blender built it, and the made neighbourhood (town.js, app/town.mjs) that turns the lane into a round of 908 m.
// Plain numbers without three.js, so that the tool, the car and the tests share one truth. BLENDER metres: x east, y north, z up; three.js is (x, z, -y).
// The roads are lines and arcs. edge(x, y) = metres from the face of the nearest curb, negative on the road; the section of a street hangs on that number alone:
//   asphalt to -0.60 | gutter to -0.15 | curb to 0 | grass strip to 2.0 | sidewalk to 3.5 | lawn. Corners are rounded by fillets, so a crossing has no seam.
const MID = -19.1, BEND = 140, S0 = -52, S1 = 62, W0 = -150, E0 = 162;          // site_common.py: middle of the lane, radius of its bends, straight part, where the real one ends
const HALF = 4.5, UP = 0.6, CIRCLE = 12.5, clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); }, { PI, sin, cos, atan2, hypot, abs, min, max } = Math, TAU = 2 * PI;
export const NORTH = 75, BASE = -0.3;                                            // middle of the street behind the house; soil behind the houses

// ------------------------------------------------------------------ the net
const aE = (E0 - S1) / BEND, aW = (S0 - W0) / BEND, pE = [S1 + BEND * sin(aE), MID + BEND - BEND * cos(aE)], pW = [S0 - BEND * sin(aW), MID - BEND + BEND * cos(aW)];
const R1 = (NORTH - pE[1]) / (cos(aE) + 1), R2 = 32, R3 = 40, c1 = [pE[0] - R1 * sin(aE), NORTH - R1], c3 = [pW[0] - R3 * sin(aW), pW[1] + R3 * cos(aW)], xW = c3[0] - R3, c2 = [xW + R2, NORTH - R2];
/** Arcs run anticlockwise from angle a over `turn` radians, seen from their centre. at = metres from the start of the round (the west end of the real lane), h0 and h1 = how much higher than our street. */
const arc = (id, c, r, a, turn, h0, h1) => ({ id, arc: true, x: c[0], y: c[1], r, a, turn, len: r * abs(turn), h0, h1 }), line = (id, p, q, h) => ({ id, arc: false, x: p[0], y: p[1], dx: (q[0] - p[0]) / hypot(q[0] - p[0], q[1] - p[1]), dy: (q[1] - p[1]) / hypot(q[0] - p[0], q[1] - p[1]), len: hypot(q[0] - p[0], q[1] - p[1]), h0: h, h1: h });
export const SIDE_A = { x: 30, y: NORTH + 78 }, SIDE_B = { x: xW - 76, y: 6 };       // centres of the two turning circles
export const ROADS = [
  arc('lane_w', [S0, MID - BEND], BEND, PI / 2 + aW, -aW, 0, 0), line('lane', [S0, MID], [S1, MID], 0), arc('lane_e', [S1, MID + BEND], BEND, -PI / 2, aE, 0, 0),
  arc('east', c1, R1, aE - PI / 2, PI - aE, 0, UP), line('north', [c1[0], NORTH], [c2[0], NORTH], UP), arc('nw', c2, R2, PI / 2, PI / 2, UP, UP), line('west', [xW, c2[1]], [xW, c3[1]], UP), arc('sw', c3, R3, PI, PI / 2 + aW, UP, 0),
];
export const SIDES = [line('court_a', [SIDE_A.x, NORTH], [SIDE_A.x, SIDE_A.y], UP), line('court_b', [xW, SIDE_B.y], [SIDE_B.x, SIDE_B.y], UP)];
{ let m = 0; for (const r of ROADS) { r.at = m; m += r.len; } }
const HOUSE_AT = ROADS[1].at + 19.6 - S0;
export const LOOP = { length: ROADS.reduce((a, r) => a + r.len, 0), house: HOUSE_AT };
const FILLETS = [];
/** Rounded corner: middle, radius, and the two directions (angles, anticlockwise from a to b) from the middle to the roads that it touches, each valid up to the middle of that road: la, lb. */
const fillet = (x, y, r, a, b, la, lb) => FILLETS.push({ x, y, r, ax: cos(a), ay: sin(a), bx: cos(b), by: sin(b), la, lb, R: hypot(la, lb) });
{
  const k = 7.5, o = HALF + k; for (const s of [-1, 1]) {
    fillet(SIDE_A.x + s * o, NORTH + o, k, s > 0 ? PI : -PI / 2, s > 0 ? 1.5 * PI : 0, o, o);
    fillet(xW - o, SIDE_B.y + s * o, k, s > 0 ? -PI / 2 : 0, s > 0 ? 0 : PI / 2, o, o);
    const q = 9, u = HALF + q, v = Math.sqrt((CIRCLE + q) ** 2 - u * u), w = CIRCLE + q;          // neck of the turning circle
    { const x = SIDE_A.x + s * u, y = SIDE_A.y - v, to = atan2(SIDE_A.y - y, SIDE_A.x - x); if (s > 0) fillet(x, y, q, to, PI, w, u); else fillet(x, y, q, 0, to, u, w); }
    { const x = SIDE_B.x + v, y = SIDE_B.y + s * u, to = atan2(SIDE_B.y - y, SIDE_B.x - x); if (s > 0) fillet(x, y, q, to, 1.5 * PI, w, u); else fillet(x, y, q, PI / 2, to, u, w); }
  }
}
export const CORNERS = FILLETS;

/** Place on one road: q.s = metres along it, q.d = metres to the left of its middle (right is negative). false: beside its ends. */
function along(r, x, y, q) {
  const px = x - r.x, py = y - r.y; if (!r.arc) { q.s = px * r.dx + py * r.dy; q.d = -px * r.dy + py * r.dx; return q.s >= 0 && q.s <= r.len; }
  const k = r.turn < 0 ? -1 : 1; let a = (atan2(py, px) - r.a) * k; a = ((a % TAU) + TAU) % TAU; const t = r.turn * k; if (a > t) a = a - t < TAU - a ? a : a - TAU; q.s = a * r.r; q.d = (r.r - hypot(px, py)) * k; return a >= 0 && a <= t;
}
const _q = { s: 0, d: 0 };
/** The two turning circles as roads: s = metres round the curb, against the clock from the east. */
export const CIRCLES = [['circle_a', SIDE_A], ['circle_b', SIDE_B]].map(([id, c]) => ({ id, circle: true, arc: true, x: c.x, y: c.y, r: CIRCLE, a: 0, turn: -TAU, len: TAU * CIRCLE, h0: UP, h1: UP }));
const REACH = 62, NET = [...ROADS, ...SIDES];
for (const r of NET) { let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i <= 16; i++) { const p = pointOn(r, (r.len * i) / 16, {}); x0 = min(x0, p.x); x1 = max(x1, p.x); y0 = min(y0, p.y); y1 = max(y1, p.y); } r.box = [x0 - REACH, x1 + REACH, y0 - REACH, y1 + REACH]; }
/**
 * The nearest road: out.e = metres from the face of the curb (-4.5 in the middle), out.road, out.s, out.d (left of its middle), out.h = how much higher than our street, out.corner = in a rounded corner or a circle.
 * all = false leaves the real lane out. Beyond 62 m from every road: road null.
 */
export function edge(x, y, out = {}, all = true) {
  let best = 1e9, road = null, s = 0, d = 0; out.corner = false;
  for (let i = all ? 0 : 3; i < NET.length; i++) { const r = NET[i], b = r.box; if (x < b[0] || x > b[1] || y < b[2] || y > b[3] || !along(r, x, y, _q)) continue; const e = abs(_q.d) - HALF; if (e < best) { best = e; road = r; s = _q.s; d = _q.d; } }
  let h = road ? (road.h0 === road.h1 ? road.h0 : road.h0 + (road.h1 - road.h0) * smooth(s / road.len)) : UP;
  for (let i = 0; i < 2; i++) { const c = i ? SIDE_B : SIDE_A, dx = x - c.x, dy = y - c.y; if (abs(dx) > 75 || abs(dy) > 75) continue; const e = hypot(dx, dy) - CIRCLE; if (e < best) { best = e; out.corner = true; h = UP; road = CIRCLES[i]; s = ((atan2(dy, dx) + TAU) % TAU) * CIRCLE; d = 1; } }
  for (let i = 0; i < FILLETS.length; i++) {
    const f = FILLETS[i], dx = x - f.x, dy = y - f.y; if (abs(dx) > f.R || abs(dy) > f.R || f.ax * dy - f.ay * dx < 0 || dx * f.by - dy * f.bx < 0 || dx * f.ax + dy * f.ay > f.la || dx * f.bx + dy * f.by > f.lb) continue;
    const e = f.r - hypot(dx, dy); if (e < best) { best = e; out.corner = true; h = UP; }
  }
  out.e = max(best, -HALF); out.road = road; out.s = s; out.d = d; out.h = h; return out;
}

// ------------------------------------------------------------------ heights, the twins of site_common.py
const crown = (d) => { d = abs(d); const t = min(d, 3.9) / 3.9; return -0.797 - 0.0775 * (0.35 * t + 0.65 * t * t) - 0.0035 * (Math.exp(-(((d - 1.15) / 0.28) ** 2)) + Math.exp(-(((d - 2.75) / 0.28) ** 2))); };
const lot = (y) => (y < 0 ? -0.45 - 0.3 * clamp((-y - 3) / 8) : -0.45 + 0.15 * smooth((y - 5) / 8));
/** Lowered curb: 1 in the middle of a driveway, 0 from 90 cm beside it on. */
const lowered = (s, cuts) => { let k = 0; for (const [a, b] of cuts) if (s > a - 0.9 && s < b + 0.9) k = max(k, smooth(min(s - a + 0.9, b + 0.9 - s) / 0.9)); return k; };
export const DRIVE = [16.8, 22.4], PATH = [5, 6.6];
/** Driveways of the real lane at the sidewalk (blender/layout/ext_street_parts/homes_lots.json), stations along it; 60 cm wider at the curb. */
const REAL = { n: [[-22.6, -17.6], [-33.15, -29.65], [-54.05, -51.15], [-78.3, -72.4], [-100, -96.6], [16.8, 22.4], [43.7, 48.7], [65.8, 70.7], [94.35, 97.45], [119.75, 123.25]], s: [[-27.35, -24.45], [-5.9, 0], [19.6, 24.6], [37.45, 40.55], [60.7, 65.7], [83.5, 88.4], [104.85, 107.75], [-50.7, -47.1], [-69.6, -66.2], [-97.5, -92.5], [-122.75, -119.25]] };
const wide = (l) => l.map(([a, b]) => [a - 0.6, b + 0.6]), CUTN = wide(REAL.n), CUTS = wide(REAL.s);
export const realCuts = (north) => (north ? CUTN : CUTS);
/** Made driveways: {road, side: 1 left | -1 right, a, b} along the road, filled from build/town/town.json. */
const made = new Map(); let things = [], cells = new Map();
const CELL = 24, keyOf = (i, j) => i * 4096 + j;
/** town.js and the tests hand over what the tool wrote: { drives: [[road, side, a, b, length], ...], blocks: [...] }. */
export function useTown(t) {
  made.clear(); for (const [road, side, a, b, len] of t?.drives ?? []) { const k = road + (side > 0 ? '+' : '-'); if (!made.has(k)) made.set(k, []); made.get(k).push([a, b, len]); }
  things = t?.blocks ?? []; cells = new Map(); for (const b of things) { const R = b.r ?? hypot(b.hx, b.hy); for (let i = Math.floor((b.x - R) / CELL); i <= Math.floor((b.x + R) / CELL); i++) for (let j = Math.floor((b.y - R) / CELL); j <= Math.floor((b.y + R) / CELL); j++) { const k = keyOf(i, j); if (!cells.has(k)) cells.set(k, []); cells.get(k).push(b); } }
}
const NONE = [];
export function blockers(x, y, r = 6) {
  if (!things.length) return NONE; const out = []; for (let i = Math.floor((x - r) / CELL); i <= Math.floor((x + r) / CELL); i++) for (let j = Math.floor((y - r) / CELL); j <= Math.floor((y + r) / CELL); j++) for (const b of cells.get(keyOf(i, j)) ?? NONE) if (hypot(b.x - x, b.y - y) < r + (b.r ?? hypot(b.hx, b.hy)) && !out.includes(b)) out.push(b); return out;
}
const isReal = (r) => r.id === 'lane' || r.id === 'lane_w' || r.id === 'lane_e';
/** Station of the real lane (site_common.bend) from metres along its three pieces. */
const station = (r, s) => (r.id === 'lane_w' ? W0 + s : r.id === 'lane' ? S0 + s : S1 + s);
const _in = {};
export const inTown = (x, y) => { const q = edge(x, y, _in); return !!q.road && !isReal(q.road); };
/** Height of a street section at e (metres outwards from the face of the curb), without its rise. k: how far the curb is lowered. */
export function section(e, k = 0) {
  if (e <= -0.6) return crown(e + HALF); if (e <= -0.15) return -0.8745 - 0.0205 * (e + 0.6) / 0.45; const d = e + HALF;
  if (e <= 0) return e < -0.13 ? -0.895 + (e + 0.15) / 0.02 * (0.133 - 0.106 * k) : -0.762 - 0.106 * k; if (e <= 2) return -0.766 + 0.024 * clamp(1 - (d - 5.5) ** 2) - 0.106 * k * clamp((6.5 - d) / 2);
  if (e <= 3.5) return -0.765 + 0.03 * (e - 2) / 1.5; return -0.75;
}
const _e = {};
/** What is under a place. out.z height, out.kind 'asphalt' | 'concrete' | 'grass', out.e metres from the curb. */
export function groundAt(x, y, out = {}) {
  const q = edge(x, y, _e), e = (out.e = q.e); if (!q.road) { out.z = y > -11 ? lot(max(y, 0)) : BASE; out.kind = 'grass'; return out; }
  const real = isReal(q.road) && !q.corner, north = q.d > 0, s = real ? station(q.road, q.s) : q.s, cuts = real ? (north ? CUTN : CUTS) : q.corner && !q.road.circle ? NONE : made.get(q.road.id + (north ? '+' : '-')) ?? NONE;
  if (e <= 3.5) { const k = e > -0.6 ? lowered(s, cuts) : 0; out.z = q.h + section(e, k); out.kind = e <= -0.6 ? 'asphalt' : e <= 0 || e > 2 ? 'concrete' : lowered(s, cuts) > 0.99 ? 'concrete' : 'grass'; return out; }
  if (real) {
    // our own lot and those of the neighbours: y counts from the front of the houses, 8 m behind the kerb line
    const Y = north ? MID + abs(q.d) : -19.1 + abs(q.d); let z = lot(Y), kind = 'grass'; if (north && q.road.id === 'lane' && s > DRIVE[0] && s < DRIVE[1] && y < 1.09) { kind = 'concrete'; const t = -y; z = t < 2.4 ? -0.4315 + 0.019 * (2.4 - t) / 3.488 : t < 3.4 ? -0.4315 - 0.016 * (t - 2.4) : -0.4475 - 0.2875 * (t - 3.4) / 7.7; z -= (0.006 * (x - 19.6) ** 2) / 7.84; }
    else if (north && q.road.id === 'lane' && s > PATH[0] && s < PATH[1] && y < -2.995) { kind = 'concrete'; z = -y < 3.2 ? -0.438 : -0.44 - 0.295 * (-y - 3.2) / 7.9; }
    else for (const [a, b] of north ? REAL.n : REAL.s) if (s > a && s < b && Y < 2) { kind = 'concrete'; z += 0.02; break; }
    out.z = z; out.kind = kind; return out;
  }
  const list = cuts; let kind = 'grass', lift = 0; for (const [a, b, len] of list) if (s > a + 0.6 && s < b - 0.6 && e < 3.5 + len) { kind = 'concrete'; lift = 0.02; break; }
  out.z = lawnAt(q) + lift; out.kind = kind; return out;
}
/** Lawn beside a made street: from the sidewalk to the soil at the houses within 11 m. Where it leaves the real lane it has the slope of the real lots. */
export function lawnAt(q) { const a = UP - 0.75, k = q.h / UP, l = lot(q.e - 14.6); return l + (a + (BASE - a) * smooth((q.e - 3.5) / 11) - l) * k; }
/** Metres inside the land that Blender made (negative outside): stations -150 to 162 along the lane, up to 95 m north and 118 m south of the house front. */
export function realLand(x, y) {
  let s = x, v = y; if (x < S0) { const dx = x - S0, dy = y - (MID - BEND), a = atan2(-dx, dy); s = S0 - a * BEND; v = MID + hypot(dx, dy) - BEND; } else if (x > S1) { const dx = x - S1, dy = MID + BEND - y, a = atan2(dx, dy); s = S1 + a * BEND; v = MID + BEND - hypot(dx, dy); }
  return min(s - W0, E0 - s, 95 - v, v + 118);
}
const _a = {}, _b = {}, _c = {}, _d = {};
export function slopeAt(x, y, out = {}, w = 0.3) {
  const l = groundAt(x - w, y, _a).z, r = groundAt(x + w, y, _b).z, n = groundAt(x, y + w, _c).z, s = groundAt(x, y - w, _d).z, nx = (l - r) / (2 * w), ny = (s - n) / (2 * w), k = 1 / hypot(nx, ny, 1);
  groundAt(x, y, out); out.nx = nx * k; out.ny = ny * k; out.nz = k; return out;
}
/** A point of the round, m metres from our driveway anticlockwise (first to the east): x, y, heading in radians (0 = east, against the clock). off = metres to the left of the middle: -1.95 is the right lane. */
export function centreAt(m, out = {}, off = 0) {
  const L = LOOP.length; let t = (((m + HOUSE_AT) % L) + L) % L, r = ROADS[ROADS.length - 1]; for (const k of ROADS) if (t < k.at + k.len) { r = k; break; } return pointOn(r, t - r.at, out, off);
}
/** Metres of the round (as in centreAt) of the nearest point, or null beside the round. */
export function metresAt(x, y) { let best = 1e9, m = null; for (const r of ROADS) if (along(r, x, y, _q) && abs(_q.d) < best) { best = abs(_q.d); m = r.at + _q.s - HOUSE_AT; } return m === null || best > 60 ? null : ((m % LOOP.length) + LOOP.length) % LOOP.length; }
/** Point of one road at s metres along it, off metres to its left. */
export function pointOn(r, s, out = {}, off = 0) {
  if (!r.arc) { out.x = r.x + r.dx * s - r.dy * off; out.y = r.y + r.dy * s + r.dx * off; out.heading = atan2(r.dy, r.dx); return out; }
  const k = r.turn < 0 ? -1 : 1, a = r.a + (k * s) / r.r, R = r.r - k * off; out.x = r.x + R * cos(a); out.y = r.y + R * sin(a); out.heading = a + (k * PI) / 2; return out;
}
