// Soft shadow in corners and under things, for the small house of the first second. The engine finds it in every picture (render/ao.js: 0.42 m around a point, light between and beside the things); here it is
// worked out once when the files are made (app/instant.mjs) and lies in the baked light, so the page does nothing for it. Like there: what is baked already knows the shadow of what is baked (that lies in the
// light map), so walls and floors only get the shadow of loose things, loose things that of everything. Only what turns its face to the point counts: the inside of a jar is not dark because it lies in the jar.
export const REACH = 0.42, FULL = 0.4, POWER = 1.15;       // metres, share of it with full strength: numbers of render/ao.js and LOOK.aoRadius, aoPower
const N = 32, DIRS = Float32Array.from({ length: N * 3 }, (_, i) => { const k = Math.floor(i / 3), u = (k + 0.5) / N, a = k * 2.399963, r = Math.sqrt(u); return [r * Math.cos(a), r * Math.sin(a), Math.sqrt(1 - u)][i % 3]; });      // even over the light that arrives on a surface
/** Short rays into triangles. pos: corners, idx: triangles, how: per triangle 0 = not there, up to 1 = lets nothing through. */
export function caster(pos, idx, how) {
  const all = []; for (let t = 0; t < how.length; t++) if (how[t] > 0) all.push(t); const n = all.length, ord = Uint32Array.from(all), mid = new Float32Array(how.length * 3), lo = new Float32Array(how.length * 3), hi = new Float32Array(how.length * 3);
  for (const t of all) for (let q = 0; q < 3; q++) { const a = pos[idx[t * 3] * 3 + q], b = pos[idx[t * 3 + 1] * 3 + q], c = pos[idx[t * 3 + 2] * 3 + q]; lo[t * 3 + q] = Math.min(a, b, c); hi[t * 3 + q] = Math.max(a, b, c); mid[t * 3 + q] = (lo[t * 3 + q] + hi[t * 3 + q]) / 2; }
  const most = Math.max(2 * n, 2), box = new Float32Array(most * 6), kid = new Int32Array(most), many = new Int32Array(most); let nodes = 0;
  const build = (from, to) => {
    const me = nodes++, o = me * 6; for (let q = 0; q < 3; q++) { box[o + q] = 1e9; box[o + 3 + q] = -1e9; } const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9];
    for (let i = from; i < to; i++) { const t = ord[i] * 3; for (let q = 0; q < 3; q++) { if (lo[t + q] < box[o + q]) box[o + q] = lo[t + q]; if (hi[t + q] > box[o + 3 + q]) box[o + 3 + q] = hi[t + q]; const m = mid[t + q]; if (m < a[q]) a[q] = m; if (m > b[q]) b[q] = m; } }
    if (to - from <= 4) { kid[me] = from; many[me] = to - from; return me; } const w = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], x = w[0] > w[1] ? (w[0] > w[2] ? 0 : 2) : w[1] > w[2] ? 1 : 2, cut = (a[x] + b[x]) / 2; let i = from, j = to - 1; while (i <= j) { if (mid[ord[i] * 3 + x] < cut) i++; else { const s = ord[i]; ord[i] = ord[j]; ord[j--] = s; } }
    if (i === from || i === to) i = (from + to) >> 1; build(from, i); kid[me] = build(i, to); many[me] = 0; return me;
  };
  if (n) build(0, n); const stack = new Int32Array(256); let hit = -1, back = false;
  /** Nearest triangle along a ray, or `far` when there is none. */
  const ray = (ox, oy, oz, dx, dy, dz, far) => {
    hit = -1; if (!n) return far; const ix = 1 / (dx || 1e-9), iy = 1 / (dy || 1e-9), iz = 1 / (dz || 1e-9); let s = 0, best = far; stack[s++] = 0;
    while (s) {
      const k = stack[--s], o = k * 6, x0 = (box[o] - ox) * ix, x1 = (box[o + 3] - ox) * ix, y0 = (box[o + 1] - oy) * iy, y1 = (box[o + 4] - oy) * iy, z0 = (box[o + 2] - oz) * iz, z1 = (box[o + 5] - oz) * iz; if (Math.max(Math.min(x0, x1), Math.min(y0, y1), Math.min(z0, z1), 0) > Math.min(Math.max(x0, x1), Math.max(y0, y1), Math.max(z0, z1), best)) continue;
      if (!many[k]) { stack[s++] = kid[k]; stack[s++] = k + 1; continue; }
      for (let i = kid[k]; i < kid[k] + many[k]; i++) {
        const t = ord[i], a = idx[t * 3] * 3, b = idx[t * 3 + 1] * 3, c = idx[t * 3 + 2] * 3, ax = pos[a], ay = pos[a + 1], az = pos[a + 2], ex = pos[b] - ax, ey = pos[b + 1] - ay, ez = pos[b + 2] - az, fx = pos[c] - ax, fy = pos[c + 1] - ay, fz = pos[c + 2] - az, px = dy * fz - dz * fy, py = dz * fx - dx * fz, pz = dx * fy - dy * fx, det = ex * px + ey * py + ez * pz; if (det > -1e-12 && det < 1e-12) continue;
        const inv = 1 / det, tx = ox - ax, ty = oy - ay, tz = oz - az, u = (tx * px + ty * py + tz * pz) * inv; if (u < 0 || u > 1) continue; const qx = ty * ez - tz * ey, qy = tz * ex - tx * ez, qz = tx * ey - ty * ex, v = (dx * qx + dy * qy + dz * qz) * inv; if (v < 0 || u + v > 1) continue; const d = (fx * qx + fy * qy + fz * qz) * inv; if (d > 0.0015 && d < best) { best = d; hit = t; back = det < 0; }
      }
    }
    return best;
  };
  /** Does anything lie in this box? */
  const near = (a, b) => { if (!n) return false; let s = 0; stack[s++] = 0; while (s) { const k = stack[--s], o = k * 6; if (box[o] > b[0] || box[o + 3] < a[0] || box[o + 1] > b[1] || box[o + 4] < a[1] || box[o + 2] > b[2] || box[o + 5] < a[2]) continue; if (many[k]) return true; stack[s++] = kid[k]; stack[s++] = k + 1; } return false; };
  /** Share of the light that still arrives at a place with this normal: 1 = nothing around it. */
  const open = (x, y, z, nx, ny, nz) => {
    if (!n) return 1; const s = nz >= 0 ? 1 : -1, a = -1 / (s + nz), b = nx * ny * a, ux = 1 + s * nx * nx * a, uy = s * b, uz = -s * nx, vx = b, vy = s + ny * ny * a, vz = -ny; x += nx * 0.004; y += ny * 0.004; z += nz * 0.004; let sum = 0, inside = 0;
    for (let i = 0; i < DIRS.length; i += 3) { const p = DIRS[i], q = DIRS[i + 1], r = DIRS[i + 2], d = ray(x, y, z, ux * p + vx * q + nx * r, uy * p + vy * q + ny * r, uz * p + vz * q + nz * r, REACH); if (hit < 0) continue; if (back) { if (d < 0.1) inside++; continue; } sum += Math.min(1, (1 - d / REACH) / (1 - FULL)) * how[hit]; }
    if (inside > N * 0.45) return 0.85;      // a corner that is stuck in another thing (the end of a leg in its seat) or stands in a glass: what one sees of it lies just outside
    const v = Math.max(1 - sum / N, 0) ** POWER; return Math.max(v, ((v * 0.2797 - 0.7968) * v + 1.5169) * v);      // light bounces in corners: the fit of render/ao.js
  };
  return { ray, near, open, count: n, get hit() { return hit; } };
}
