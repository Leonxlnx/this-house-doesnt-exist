// Hollow shapes for round, thin-walled things (plate, bowl, mug, tumbler, wine glass, pan), read from the render mesh.
//
// The mesh is cut with a half plane through its axis. Everything below the floor of the hollow becomes a few solid round pieces, the wall
// becomes rings of twelve wedges, straight in section. So fruit lies in a bowl, plates nest, and a glass still stands on one flat foot.
import { bounds } from './shapes.js';
import { drain } from './steps.js';

const SECTORS = 12, LEVELS = 96, SIDES = 12, COLUMNS = 72;
const apart = (a, b, n) => { const d = Math.abs(a - b) % n; return Math.min(d, n - d); };

/** Extent of the vertices between two heights, seen from above. */
function outline(tri, lo, hi) {
  const r = { n: 0, x0: Infinity, x1: -Infinity, z0: Infinity, z1: -Infinity };
  for (let i = 0; i < tri.length; i += 3) if (tri[i + 1] >= lo && tri[i + 1] <= hi) { r.n++; r.x0 = Math.min(r.x0, tri[i]); r.x1 = Math.max(r.x1, tri[i]); r.z0 = Math.min(r.z0, tri[i + 2]); r.z1 = Math.max(r.z1, tri[i + 2]); }
  return r;
}

/** Axis, radius and handle of a round thing; null when it is not round. The axis comes from rim and base, which a handle does not touch. */
function roundness(tri, b, H) {
  const top = outline(tri, b.max[1] - 0.04 * H - 2e-4, Infinity), base = outline(tri, -Infinity, b.min[1] + 0.04 * H + 2e-4); if (top.n < 8 || base.n < 8) return null;
  const cx = (top.x0 + top.x1) / 2, cz = (top.z0 + top.z1) / 2, rim = (top.x1 - top.x0) / 2;
  if (Math.abs(rim - (top.z1 - top.z0) / 2) > 0.04 * rim || Math.hypot((base.x0 + base.x1) / 2 - cx, (base.z0 + base.z1) / 2 - cz) > 0.05 * rim) return null;
  const far = new Float32Array(SECTORS); for (let i = 0; i < tri.length; i += 3) { const x = tri[i] - cx, z = tri[i + 2] - cz, s = Math.floor((Math.atan2(z, x) / (2 * Math.PI) + 1) * SECTORS) % SECTORS; far[s] = Math.max(far[s], Math.hypot(x, z)); }
  const R = [...far].sort((x, y) => x - y)[SECTORS / 3]; if (R < 0.008) return null;
  const bulge = []; for (let s = 0; s < SECTORS; s++) { if (far[s] < 0.86 * R) return null; if (far[s] > 1.1 * R) bulge.push(s); } if (bulge.length > 5) return null;
  return { cx, cz, R, bulge };
}

/** Lines [r0, y0, r1, y1] where the mesh meets a half plane, on the side away from a handle. */
function section(tri, { cx, cz, bulge }) {
  let away = 0; if (bulge.length) for (let s = 0; s < SECTORS; s++) if (!bulge.includes(s) && (bulge.includes(away) || apart(s, bulge[0], SECTORS) > apart(away, bulge[0], SECTORS))) away = s;
  const phi = ((away + 0.4137) / SECTORS) * 2 * Math.PI, c = Math.cos(phi), s = Math.sin(phi), lines = [];
  for (let t = 0; t < tri.length; t += 9) {
    const p = [];
    for (let i = 0; i < 3; i++) {
      const k = t + i * 3, j = t + ((i + 1) % 3) * 3, ax = tri[k] - cx, az = tri[k + 2] - cz, bx = tri[j] - cx, bz = tri[j + 2] - cz, da = az * c - ax * s, db = bz * c - bx * s;
      if (da >= 0 !== db >= 0) { const f = da / (da - db); p.push((ax + (bx - ax) * f) * c + (az + (bz - az) * f) * s, tri[k + 1] + (tri[j + 1] - tri[k + 1]) * f); }
    }
    if (p.length === 4 && (p[0] > 0 || p[2] > 0)) lines.push(p);
  }
  return lines;
}
/** Where the section crosses a vertical (at = radius) or horizontal (at = height) line, sorted. */
function crossings(lines, at, horizontal) {
  const out = []; for (const [r0, y0, r1, y1] of lines) { const a = horizontal ? y0 : r0, b = horizontal ? y1 : r1; if (a > at !== b > at) { const f = (at - a) / (b - a); out.push(horizontal ? r0 + (r1 - r0) * f : y0 + (y1 - y0) * f); } } return out.sort((x, y) => x - y);
}

/** Cuts a list of [height, ...radii] into straight pieces; returns the indices of the corners. */
function straighten(list, tolerance, maxPieces) {
  const corners = [0, list.length - 1];
  while (corners.length <= maxPieces) {
    let worst = tolerance, at = -1;
    for (let c = 0; c + 1 < corners.length; c++) { const a = list[corners[c]], b = list[corners[c + 1]]; for (let i = corners[c] + 1; i < corners[c + 1]; i++) { const f = (list[i][0] - a[0]) / (b[0] - a[0] || 1); for (let k = 1; k < a.length; k++) { const e = Math.abs(a[k] + (b[k] - a[k]) * f - list[i][k]); if (e > worst) { worst = e; at = i; } } } }
    if (at < 0) break; corners.push(at); corners.sort((a, b) => a - b);
  }
  return corners;
}

/**
 * vesselSteps does the same in small pieces; its `hull` is a generator function.
 * @param {(points: Float32Array) => object | null} hull makes a collider part of a point list
 * @param {Float32Array} tri triangle soup, y up, 9 numbers per triangle
 * @returns {object[] | null} parts, or null when the thing is not round or not hollow (then a plain hull is right)
 */
export const vesselParts = (hull, tri) => drain(vesselSteps(function* (pts) { return hull(pts); }, tri));
export function* vesselSteps(hull, tri) {
  const b = bounds(tri), y0 = b.min[1], H = b.max[1] - y0; if (tri.length < 9 * 40 || H < 0.004) return null;
  const round = roundness(tri, b, H); if (!round) return null; yield; const { cx, cz, R, bulge } = round, lines = section(tri, round); if (lines.length < 8) return null; yield;

  // the floor of the hollow, seen from above, and how much of the outline is really filled
  const top = []; let solid = 0, filled = 0, hi = -Infinity, lo = Infinity;
  for (let k = COLUMNS - 1; k >= 0; k--) { const r = (R * (k + 0.5)) / COLUMNS, ys = crossings(lines, r, false); for (let i = 0; i + 1 < ys.length; i += 2) solid += (ys[i + 1] - ys[i]) * r; if (ys.length) { hi = Math.max(hi, ys.at(-1)); lo = Math.min(lo, ys[0]); } filled += (hi - lo) * r; top[k] = ys.length ? ys.at(-1) : Infinity; }
  if (!(solid > 0) || solid > 0.6 * filled) return null;
  const floorY = top[1], flat = Math.max(0.0012, 0.04 * H); let edge = 0; while (edge < COLUMNS && top[edge] < floorY + flat) edge++;
  let open = 0; while (open < COLUMNS && top[open] < b.max[1] - Math.max(0.2 * H, 0.003)) open++; if (open < 0.3 * COLUMNS || !(floorY > y0)) return null; yield;

  const parts = [], add = function* (list) { const p = yield* hull(new Float32Array(list)); if (p) parts.push(p); yield; }, tolerance = Math.max(0.0015, 0.03 * R);
  const ring = (list, r, y, n = 20) => { for (let i = 0; i < n; i++) { const a = (i / n) * 2 * Math.PI; list.push(cx + r * Math.cos(a), y, cz + r * Math.sin(a)); } };
  const outer = (y) => crossings(lines, y, true).at(-1), foothold = Math.max((R * edge) / COLUMNS, outer(y0 + 0.02 * (floorY - y0)) ?? 0);   // solid no further out than floor and foot: stacked plates must not touch there

  // below the floor: solid, usually one piece; a wine glass has foot, stem and the start of its bowl
  const below = []; for (let i = 0; i <= LEVELS / 2; i++) { const y = y0 + ((floorY - y0) * Math.min(Math.max(i, 0.02), LEVELS / 2 - 0.02)) / (LEVELS / 2), r = Math.min(outer(y), foothold); if (r > 0) below.push([y, r]); } if (below.length < 2) return null;
  below[0][0] = y0; below.at(-1)[0] = floorY; const foot = straighten(below, Math.max(tolerance, 0.12 * R), 4);
  for (let i = 0; i + 1 < foot.length; i++) { const list = []; ring(list, below[foot[i]][1], below[foot[i]][0]); ring(list, below[foot[i + 1]][1], below[foot[i + 1]][0]); yield* add(list); }

  // above the floor: the wall, inner and outer radius per height
  const wall = []; for (let i = 0; i <= LEVELS; i++) { const y = floorY + ((b.max[1] - floorY) * Math.min(Math.max(i, 0.05), LEVELS - 0.3)) / LEVELS, r = crossings(lines, y, true); if (r.length < 2) continue; wall.push([y, i ? r.at(-2) : Math.max(r.at(-2), (R * edge) / COLUMNS), r.at(-1)]); } if (wall.length < 2) return null;
  wall[0][0] = floorY; wall.at(-1)[0] = b.max[1]; const first = wall[0], last = wall.at(-1), lying = Math.hypot(1, (last[2] - first[2]) / (last[0] - first[0]));   // a radius off by 3 mm is less than 1 mm on the almost flat rim of a plate
  yield; const bands = straighten(wall, tolerance * lying, 2), half = 1 + 0.5 * (1 / Math.cos(Math.PI / SIDES) - 1);
  for (let i = 0; i + 1 < bands.length; i++) {
    const list = [], end = (2 * Math.PI) / SIDES; for (const [y, inside, outside] of [wall[bands[i]], wall[bands[i + 1]]]) for (const r of [Math.min(inside * half, outside - 0.0008), outside]) list.push(cx + r, y, cz, cx + r * Math.cos(end), y, cz + r * Math.sin(end));
    const wedge = yield* hull(new Float32Array(list)); if (!wedge) continue; const x = wedge.pos.x - cx, z = wedge.pos.z - cz;
    for (let w = 0; w < SIDES; w++) { const c = Math.cos(w * end), s = Math.sin(w * end); parts.push({ ...wedge, pos: { x: cx + x * c - z * s, y: wedge.pos.y, z: cz + x * s + z * c }, rot: { x: 0, y: Math.sin((-w * end) / 2), z: 0, w: Math.cos((w * end) / 2) } }); }          // twelve times the same wedge, turned about the axis
  }
  if (bulge.length) { const list = []; for (let i = 0; i < tri.length; i += 3) if (Math.hypot(tri[i] - cx, tri[i + 2] - cz) > 1.03 * R) list.push(tri[i], tri[i + 1], tri[i + 2]); if (list.length >= 12) yield* add(list); }   // handle or spout, as one piece
  return parts;
}
