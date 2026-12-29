// Cloth: position based Verlet on a grid at 120 Hz. Towels, curtains, flags, and nets made of cords. Reacts to wind, to the player, to what
// he holds and to anything that moves in the physics world. Sleeps when nothing happens (then it costs one distance test per frame).
import * as THREE from 'three';
import { Anchor, G, clamp, fabricTexture, lerp, localBox, noise1 } from './util.js';
import { short, single } from './short.js';
const WHITE = new THREE.Color(1, 1, 1);

const H = 1 / 120, AIR = 1.2;
const SNUG = 0.95;               // a towel is pushed together a little on its rail, that gives it its soft vertical folds
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4(), _s = new THREE.Vector3(), _x = new THREE.Vector3(), _y = new THREE.Vector3(), _z = new THREE.Vector3();

/** weight kg/m2, bend 0..1 stiffness against folding, shear 0..1, damp 1/s, thick m. */
export const FABRICS = {
  towel: { weight: 0.45, bend: 0.12, shear: 0.35, damp: 2.6, thick: 0.0035, color: '#d8d3c8', rough: 1, sheen: 0.5, pile: true },
  linen: { weight: 0.18, bend: 0.05, shear: 0.25, damp: 1.6, thick: 0, color: '#e9e4d8', rough: 0.95, sheen: 0.2 },
  curtain: { weight: 0.26, bend: 0.06, shear: 0.25, damp: 1.8, thick: 0, color: '#e6e1d6', rough: 0.95, sheen: 0.25 },
  sheer: { weight: 0.07, bend: 0.02, shear: 0.12, damp: 1.2, thick: 0, color: '#f3f1ea', rough: 0.9, sheen: 0.1 },
  shower: { weight: 0.22, bend: 0.10, shear: 0.4, damp: 1.5, thick: 0, color: '#eceeed', rough: 0.45, sheen: 0 },
  flag: { weight: 0.12, bend: 0.02, shear: 0.3, damp: 0.7, thick: 0, color: '#b5483a', rough: 0.8, sheen: 0.2 },
  net: { weight: 0.3, bend: 0, shear: 0, damp: 1.4, thick: 0, color: '#efece4', rough: 0.95, sheen: 0 },
};

/** The grid and its solver, no drawing. Everything in world metres. */
export class Sheet {
  /** nx, ny points; place(i, j, out) = start position; rest(i, j) = flat position [u, v] in metres (default: nx, ny over size). */
  constructor(nx, ny, size, fabric, place) {
    this.nx = nx; this.ny = ny; this.n = nx * ny; this.size = size; this.f = fabric; const n = this.n;
    this.x = new Float32Array(n * 3); this.p = new Float32Array(n * 3); this.w = new Float32Array(n).fill(1); this.pins = []; this.aero = true;
    this.mass = (fabric.weight * size[0] * size[1]) / n; this.cell = (size[0] * size[1]) / ((nx - 1) * (ny - 1));
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { place(i, j, _v); const k = (j * nx + i) * 3; this.x[k] = this.p[k] = _v.x; this.x[k + 1] = this.p[k + 1] = _v.y; this.x[k + 2] = this.p[k + 2] = _v.z; }
    this.links = null; this.tie = null; this.moved = 0;
  }
  /** Threads along and across, diagonals, and every second point against folding. */
  weave() {
    const { nx, ny, size, f } = this, dx = size[0] / (nx - 1), dy = size[1] / (ny - 1), c = [], soft = [], add = (a, b, l, k) => (k === 1 ? c : soft).push([a, b, l, k]), at = (i, j) => j * nx + i;
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      if (i + 1 < nx) add(at(i, j), at(i + 1, j), dx, 1); if (j + 1 < ny) add(at(i, j), at(i, j + 1), dy, 1);
      if (i + 1 < nx && j + 1 < ny) { const l = Math.hypot(dx, dy); add(at(i, j), at(i + 1, j + 1), l, f.shear); add(at(i + 1, j), at(i, j + 1), l, f.shear); }
      if (f.bend > 0) { if (i + 2 < nx) add(at(i, j), at(i + 2, j), dx * 2, f.bend); if (j + 2 < ny) add(at(i, j), at(i, j + 2), dy * 2, f.bend); }
    }
    this.link(c.concat(soft), c.length);
  }
  /** hard: that many at the start of the list are threads, solved in every iteration; the rest only in the last two. */
  link(list, hard = list.length) { this.links = { n: list.length, hard, a: Int32Array.from(list, (c) => c[0] * 3), b: Int32Array.from(list, (c) => c[1] * 3), l: Float32Array.from(list, (c) => c[2]), k: Float32Array.from(list, (c) => c[3]) }; }
  /** Nothing can be further from its nearest fixed point than the cloth is long: keeps heavy cloth from stretching like rubber with few iterations. */
  leash() {
    const { nx, ny, size, n, w } = this, dx = size[0] / (nx - 1), dy = size[1] / (ny - 1), to = new Int32Array(n).fill(-1), len = new Float32Array(n);
    for (let i = 0; i < n; i++) { if (!w[i]) continue; let best = 1e9; for (const q of this.pins) { const k = q.k / 3, l = Math.hypot(((i % nx) - (k % nx)) * dx, (Math.floor(i / nx) - Math.floor(k / nx)) * dy); if (l < best) { best = l; to[i] = q.k; } } len[i] = best * 1.012; }
    this.tie = { to, len };
  }
  /** Fixes point i to a place that fn(out) gives in every step, or to its present place. */
  pin(i, fn = null) { const k = i * 3; this.w[i] = 0; this.pins.push({ k, fn, x: this.x[k], y: this.x[k + 1], z: this.x[k + 2] }); }
  unpin(i) { this.w[i] = 1; this.pins = this.pins.filter((p) => p.k !== i * 3); }
  /** One step of H seconds. gust: {x, y, z, a: strength per column, b: per row, c: sideways per column} or null; bodies: [{x,y,z,r,vx,vy,vz,h}] spheres, h > 0 = upright capsule from y to y + h. */
  step(gust, bodies, iterations) {
    const { x, p, w, n, f, links } = this, damp = Math.exp(-f.damp * H), g = -G * H * H;
    if (this.aero && gust) this.blow(gust);
    let most = 0;
    for (let i = 0, k = 0; i < n; i++, k += 3) {
      if (!w[i]) continue; const a = x[k], b = x[k + 1], c = x[k + 2], dx = (a - p[k]) * damp, dy = (b - p[k + 1]) * damp, dz = (c - p[k + 2]) * damp, d = dx * dx + dy * dy + dz * dz;
      if (d > most) most = d; const lim = d > 0.0016 ? 0.04 / Math.sqrt(d) : 1;                    // 4.8 m/s at most
      p[k] = a; p[k + 1] = b; p[k + 2] = c; x[k] = a + dx * lim; x[k + 1] = b + dy * lim + g; x[k + 2] = c + dz * lim;
    }
    this.moved = Math.sqrt(most) / H;
    for (const q of this.pins) { if (q.fn) { q.fn(_v); q.x = _v.x; q.y = _v.y; q.z = _v.z; } x[q.k] = q.x; x[q.k + 1] = q.y; x[q.k + 2] = q.z; }
    const { a, b, l, k: K, hard } = links;
    for (let it = 0; it < iterations; it++) {
      const m = it < iterations - 2 ? hard : links.n;
      for (let e = 0; e < m; e++) {
        const c = it & 1 ? m - 1 - e : e, i = a[c], j = b[c], wi = w[i / 3], wj = w[j / 3], ws = wi + wj; if (!ws) continue;
        const dx = x[j] - x[i], dy = x[j + 1] - x[i + 1], dz = x[j + 2] - x[i + 2], d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-9, s = ((d - l[c]) / d) * (K[c] / ws), si = s * wi, sj = s * wj;
        x[i] += dx * si; x[i + 1] += dy * si; x[i + 2] += dz * si; x[j] -= dx * sj; x[j + 1] -= dy * sj; x[j + 2] -= dz * sj;
      }
    }
    if (this.tie) {
      const { to, len } = this.tie; for (let i = 0, k = 0; i < n; i++, k += 3) { const q = to[i]; if (q < 0) continue; const dx = x[k] - x[q], dy = x[k + 1] - x[q + 1], dz = x[k + 2] - x[q + 2], d2 = dx * dx + dy * dy + dz * dz; if (d2 <= len[i] * len[i]) continue; const s = 1 - len[i] / Math.sqrt(d2); x[k] -= dx * s; x[k + 1] -= dy * s; x[k + 2] -= dz * s; }
    }
    if (bodies.length) this.collide(bodies);
  }
  /** Pressure of the moving air on every cell. */
  blow(gust) {
    const { x, p, w, nx, ny } = this, k = ((0.5 * AIR * 1.25 * this.cell) / 4 / this.mass) * H * H;
    for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const a = (j * nx + i) * 3, b = a + 3, c = a + nx * 3, d = c + 3, e1x = x[d] - x[a], e1y = x[d + 1] - x[a + 1], e1z = x[d + 2] - x[a + 2], e2x = x[c] - x[b], e2y = x[c + 1] - x[b + 1], e2z = x[c + 2] - x[b + 2];
      let mx = e1y * e2z - e1z * e2y, my = e1z * e2x - e1x * e2z, mz = e1x * e2y - e1y * e2x; const l = Math.sqrt(mx * mx + my * my + mz * mz) || 1e-9; mx /= l; my /= l; mz /= l;
      const gs = gust.a[i] + gust.b[j], gc = gust.c[i], vx = gust.x * gs - gust.z * gc - (x[a] - p[a] + x[d] - p[d]) / (2 * H), vy = gust.y * gs - (x[a + 1] - p[a + 1] + x[d + 1] - p[d + 1]) / (2 * H), vz = gust.z * gs + gust.x * gc - (x[a + 2] - p[a + 2] + x[d + 2] - p[d + 2]) / (2 * H);
      const vn = vx * mx + vy * my + vz * mz, F = clamp(vn * Math.abs(vn) * k, -Math.abs(vn) * H * 0.4, Math.abs(vn) * H * 0.4), fx = mx * F, fy = my * F, fz = mz * F;
      for (const q of [a, b, c, d]) if (w[q / 3]) { x[q] += fx; x[q + 1] += fy; x[q + 2] += fz; }
    }
  }
  collide(bodies) {
    const { x, p, w, n } = this;
    for (const b of bodies) for (let i = 0, k = 0; i < n; i++, k += 3) {
      if (!w[i]) continue; const cy = b.h ? clamp(x[k + 1], b.y, b.y + b.h) : b.y; let dx = x[k] - b.x, dy = x[k + 1] - cy, dz = x[k + 2] - b.z; const d2 = dx * dx + dy * dy + dz * dz; if (d2 >= b.r * b.r) continue;
      const d = Math.sqrt(d2) || 1e-6, s = (b.r - d) / d; x[k] += dx * s; x[k + 1] += dy * s; x[k + 2] += dz * s; b.hit = (b.hit ?? 0) + 1;
      const f = 0.35; p[k] += (x[k] - b.vx * H - p[k]) * f; p[k + 1] += (x[k + 1] - b.vy * H - p[k + 1]) * f; p[k + 2] += (x[k + 2] - b.vz * H - p[k + 2]) * f;           // friction: goes along with what touches it
    }
  }
}

/** Radius of a sphere that stands for a physics body in the cloth. */
const sizes = new WeakMap();
function bodyRadius(b) {
  let r = sizes.get(b); if (r !== undefined) return r; r = 0;
  try { for (let i = 0; i < b.numColliders(); i++) { const c = b.collider(i), s = c.shape, h = s.halfExtents; let q = s.radius ?? (h ? Math.cbrt(h.x * h.y * h.z) * 1.15 : 0); if (!q && s.vertices) { for (let k = 0; k < s.vertices.length; k += 3) q += Math.hypot(s.vertices[k], s.vertices[k + 1], s.vertices[k + 2]); q = (q / (s.vertices.length / 3)) * 0.9; } r = Math.max(r, q); } } catch { r = 0.05; }
  sizes.set(b, r); return r;
}

/** Folds: where point s (metres along the cloth) stands when `cloth` metres hang on `rail` metres with n folds. Returns [along, out]. */
function fold(s, cloth, rail, n, side) {
  const u = (s / cloth) * Math.PI * 2, wave = cloth / n, room = rail / n, uneven = 1 + 0.16 * Math.sin(u * 2.3 + 2) + 0.08 * Math.sin(u * 5.3);              // no two folds are the same
  const amp = Math.min((room / Math.PI) * Math.sqrt(Math.max(wave / room - 1, 0)) * 1.05, wave * 0.24) * uneven, a = (s / wave + 0.07 * Math.sin(u * 1.7 + 1) + 0.022 * Math.sin(u * 4.1)) * Math.PI * 2;
  return [(s / cloth) * rail - Math.sin(a * 2) * room * 0.06, Math.sin(a) * amp * side];
}

const DETAIL = { low: 1, medium: 1, best: 1, still: 2 };

/**
 * at: node (or point) at the middle of the upper edge; its local axes: x = width, y = up, z = towards the room (glTF axes; Blender x, z, -y).
 * kind: 'towel' over a rail | 'hook' | 'curtain' | 'flag' (at = top of the hoist, flies along +x) | 'hang' (upper edge fixed) | 'net' (basketball: at = middle of the ring)
 * size: [width, height] of the flat cloth, metres. fabric: name in FABRICS or a record. material: world material name or THREE.Material.
 * grid: [nx, ny]. rail: radius of the rail (towel). front: share of a towel in front. folds, fullness (cloth / rail width), open 0..1: curtain.
 * skin: a modelled mesh that follows the cloth instead of an own surface (it hangs at rest as modelled).
 */
export class Cloth {
  constructor(fx, { at, offset = null, kind = 'hang', size = [0.5, 0.7], grid = null, fabric = null, material = null, color = null, rail = 0.008, front = 0.5, folds = 7, fullness = 1.8, open = 0, ring = 0.225, wind = 1, settle = null, skin = null, detail = null, radius = 0.0022, shadow = true } = {}) {
    this.fx = fx; this.kind = kind; this.anchor = new Anchor(at, offset); this.size = size; this.windK = wind; this.railR = rail; this.front = front; this.folds = folds; this.ring = ring; this.cord = radius;
    this.fabric = typeof fabric === 'object' && fabric ? { ...FABRICS.linen, ...fabric } : FABRICS[fabric ?? { towel: 'towel', hook: 'towel', curtain: 'curtain', flag: 'flag', net: 'net' }[kind] ?? 'linen'] ?? FABRICS.linen; this.inv = new THREE.Quaternion();
    this._open = clamp(open); this.goalOpen = this._open; this.still = 0; this.asleep = false; this.bodies = []; this.held = null; this.player = { x: 0, y: 0, z: 0, r: 0.21, h: 1.45, vx: 0, vy: 0, vz: 0 }; this.gustV = new THREE.Vector3(); this.acc = 0; this.waits = 0; this.last = { p: new THREE.Vector3(), q: new THREE.Quaternion() }; this.pose();
    this.rod = size[0] / fullness; const low = fx.sys.quality === 'low' ? 0.7 : 1, dense = kind === 'curtain' ? [folds * 6 + 1, clamp(Math.round(size[1] / 0.075), 8, 30)] : [clamp(Math.round(size[0] / 0.028), 8, 34), clamp(Math.round(size[1] / 0.028), 8, 34)];
    const [nx, ny] = grid ?? (kind === 'net' ? [12, 7] : dense.map((v) => Math.max(5, Math.round(v * low)))); this.sheet = kind === 'net' ? this.makeNet(nx, ny) : this.makeSheet(nx, ny); this.iterations = kind === 'net' ? 4 : 5; if (kind !== 'net') this.sheet.leash(); this.gust = { x: 0, y: 0, z: 0, a: new Float32Array(nx), b: new Float32Array(ny), c: new Float32Array(nx) };
    this.origin = this.last.p.clone(); this.detail = detail ?? DETAIL[fx.sys.quality] ?? 2; if (skin?.geometry?.attributes.position) this.wear(skin); else if (kind === 'net') this.knot(material, color); else this.sew(material, color, shadow);
    fx.live.add(this); const n = Math.round((settle ?? { towel: 0.5, hook: 1.6, flag: 1, net: 0.4 }[kind] ?? 0.15) / H); for (let i = 0; i < n; i++) { for (let k = 0; k < this.sheet.x.length; k++) this.sheet.p[k] = lerp(this.sheet.p[k], this.sheet.x[k], 0.04); this.sheet.step(null, this.bodies, this.iterations); } this.write();
  }
  pose() { this.last.p.copy(this.anchor.position); this.last.q.copy(this.anchor.quaternion); }
  /** Local point of the anchor -> world. */
  world(x, y, z, out) { return out.set(x, y, z).applyQuaternion(this.last.q).add(this.last.p); }
  makeSheet(nx, ny) {
    const [w, h] = this.size, { kind, railR: r } = this, drop = (j) => (j / (ny - 1)) * h, mid = Math.round((ny - 1) * (1 - this.front));
    const place = (i, j, out) => {
      const u = (i / (nx - 1) - 0.5) * w;
      if (kind === 'towel') { const back = j < mid, d = Math.abs(j - mid) * (h / (ny - 1)), arc = (Math.PI / 2) * r, a = Math.min(d / Math.max(r, 1e-4), Math.PI / 2), wave = 0.011 * (Math.sin(u * 41 + (back ? 2 : 0.6)) + 0.6 * Math.sin(u * 23 + 4)) * Math.min(d / 0.12, 1); return this.world(u * SNUG, r * Math.cos(a) - Math.max(d - arc, 0), (back ? -1 : 1) * (r * Math.sin(a) + 0.012 * Math.min(d / 0.1, 1) + wave), out); }
      if (kind === 'curtain') { const [x, z] = this.pleat(i, nx, h); return this.world(x, -drop(j), z * (1 - 0.18 * (j / ny)), out); }
      if (kind === 'flag') return this.world((i / (nx - 1)) * w, -drop(j) - (i / (nx - 1)) * w * 0.12, Math.sin((i / nx) * 7) * 0.02, out);
      if (kind === 'hook') { const d = Math.hypot(u, drop(j)), a = Math.atan2(u, Math.max(drop(j), 1e-6)); return this.world(d * Math.sin(a * 0.22), -d * 0.97, d * 0.13 * (1.15 + Math.cos(a * 7 + 0.5)), out); }      // a fan of folds around the hook
      return this.world(u, -drop(j), 0.002 * Math.sin(i * 1.7), out);
    };
    const s = new Sheet(nx, ny, [w, h], this.fabric, place); s.weave(); const at = (i, j) => j * nx + i;
    if (kind === 'towel') for (let i = 0; i < nx; i++) { const u = (i / (nx - 1) - 0.5) * w; s.pin(at(i, mid), (o) => this.world(u * SNUG, r, 0, o)); }
    else if (kind === 'curtain') for (let i = 0; i < nx; i++) s.pin(at(i, 0), (o) => { const [x, z] = this.pleat(i, nx, 0); this.world(x, 0, z, o); });
    else if (kind === 'flag') for (let j = 0; j < ny; j++) s.pin(at(0, j), (o) => this.world(0, -drop(j), 0, o));
    else if (kind === 'hook') { const c = nx >> 1; for (const i of [c, c + 1]) s.pin(at(i, 0), (o) => this.world((i - c - 0.5) * 0.008, 0, 0, o)); }
    else for (let i = 0; i < nx; i++) { const u = (i / (nx - 1) - 0.5) * w; s.pin(at(i, 0), (o) => this.world(u, 0, 0, o)); }
    return s;
  }
  /** Upper edge of a curtain: x along the rod, z out of it. Closed it covers the rod, open it is a pack at the -x end. */
  pleat(i, nx) {
    if (this.row?.open !== this._open || this.row.p.length !== nx) {                       // the points stand at equal distances along the folds
      const w = this.size[0], cover = lerp(this.rod, w * 0.16, this._open), M = nx * 8, q = [], way = [0], p = []; for (let k = 0; k <= M; k++) { q.push(fold((k / M) * w, w, cover, this.folds, 1)); if (k) way.push(way[k - 1] + Math.hypot(q[k][0] - q[k - 1][0], q[k][1] - q[k - 1][1])); }
      for (let j = 0, k = 1; j < nx; j++) { const s = (j / (nx - 1)) * way[M]; while (k < M && way[k] < s) k++; const f = clamp((s - way[k - 1]) / Math.max(way[k] - way[k - 1], 1e-9)); p.push([lerp(q[k - 1][0], q[k][0], f) - this.rod / 2, lerp(q[k - 1][1], q[k][1], f)]); }
      this.row = { open: this._open, p };
    }
    return this.row.p[i];
  }
  /** Twelve loops on a ring, a diamond pattern of cords, narrower below. */
  makeNet(nx, ny) {
    const h = this.size[1], R = this.ring, rad = (t) => R * lerp(1, 0.56, Math.min(1, t * 1.25) ** 0.8), place = (i, j, out) => { const a = ((i + (j & 1) * 0.5) / nx) * Math.PI * 2, t = j / (ny - 1); return this.world(Math.cos(a) * rad(t), -t * h, Math.sin(a) * rad(t), out); };
    const s = new Sheet(nx, ny, [R * 6.28, h], this.fabric, place), c = [], X = s.x, at = (i, j) => j * nx + ((i + nx) % nx); s.aero = false;
    for (let j = 0; j + 1 < ny; j++) for (let i = 0; i < nx; i++) for (const d of j & 1 ? [0, 1] : [-1, 0]) { const a = at(i, j), b = at(i + d, j + 1); c.push([a, b, Math.hypot(X[a * 3] - X[b * 3], X[a * 3 + 1] - X[b * 3 + 1], X[a * 3 + 2] - X[b * 3 + 2]) * 1.02, 1]); }
    this.cords = c.length; for (let j = 1; j < ny; j++) for (let i = 0; i < nx; i++) { const a = at(i, j), b = at(i + 1, j); c.push([a, b, Math.hypot(X[a * 3] - X[b * 3], X[a * 3 + 1] - X[b * 3 + 1], X[a * 3 + 2] - X[b * 3 + 2]), 0.03]); }      // knots keep it a little open
    s.link(c); for (let i = 0; i < nx; i++) { const a = (i / nx) * Math.PI * 2; s.pin(i, (o) => this.world(Math.cos(a) * R, 0, Math.sin(a) * R, o)); } return s;
  }

  // ---------------------------------------------------------------- drawing
  look(material, color, side = THREE.DoubleSide) {
    const sys = this.fx.sys; if (material?.isMaterial) return material; if (typeof material === 'string') { try { const m = sys.world?.materials?.get?.(material, { mode: 'env' }); if (m) return m; } catch (e) { sys.report?.('fx.cloth', e); } }
    const f = this.fabric, net = this.kind === 'net', map = net ? null : fabricTexture(f.pile ? 'terry' : 'weave'); this.own = short(net ? 'net' : 'cloth', { params: { color: new THREE.Color(color ?? f.color), roughness: f.rough, side, normalMap: map, normalScale: f.pile ? 0.9 : 0.45 } }); if (this.own) return this.own;
    this.own = new THREE.MeshPhysicalMaterial({ color: color ?? f.color, roughness: f.rough, sheen: f.sheen, sheenRoughness: 0.6, side, name: `fx_cloth_${this.kind}` }); if (this.kind !== 'net') { this.own.normalMap = fabricTexture(f.pile ? 'terry' : 'weave'); this.own.normalScale.setScalar(f.pile ? 0.9 : 0.45); } return this.own;
  }
  sew(material, color, shadow) {
    const { nx, ny } = this.sheet, k = this.detail, mx = (nx - 1) * k + 1, my = (ny - 1) * k + 1, M = mx * my, t = this.fabric.thick, two = t > 0, n = two ? 2 * M : M, idx = [], uv = new Float32Array(n * 2);
    this.fine = { mx, my, M, two, pos: new Float32Array(M * 3), nor: new Float32Array(M * 3) };
    for (let s = 0; s < (two ? 2 : 1); s++) for (let j = 0; j < my; j++) for (let i = 0; i < mx; i++) { const o = (s * M + j * mx + i) * 2; uv[o] = (i / (mx - 1)) * this.size[0]; uv[o + 1] = (1 - j / (my - 1)) * this.size[1]; }
    for (let j = 0; j + 1 < my; j++) for (let i = 0; i + 1 < mx; i++) { const a = j * mx + i, b = a + 1, c = a + mx, d = c + 1; idx.push(a, c, b, b, c, d); if (two) idx.push(a + M, b + M, c + M, b + M, d + M, c + M); }
    if (two) { const rim = []; for (let i = 0; i < mx; i++) rim.push(i); for (let j = 1; j < my; j++) rim.push(j * mx + mx - 1); for (let i = mx - 2; i >= 0; i--) rim.push((my - 1) * mx + i); for (let j = my - 2; j > 0; j--) rim.push(j * mx); rim.forEach((a, q) => { const b = rim[(q + 1) % rim.length]; idx.push(a, b, a + M, b, b + M, a + M); }); }
    const g = this.geometry = new THREE.BufferGeometry(), dyn = (w) => { const a = new THREE.BufferAttribute(new Float32Array(n * w), w); a.setUsage(THREE.DynamicDrawUsage); return a; };
    g.setAttribute('position', dyn(3)); g.setAttribute('normal', dyn(3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx); g.boundingSphere = new THREE.Sphere();
    const l = this.look(material, color, two ? THREE.FrontSide : THREE.DoubleSide), m = this.mesh = l === this.own && l.isShaderMaterial ? single(g, l) : new THREE.Mesh(g, l); m.name = `fx_cloth_${this.kind}`; m.castShadow = shadow; m.receiveShadow = true; m.raycast = () => {}; m.userData.fx = true; m.position.copy(this.origin); this.fx.root.add(m); m.updateMatrix();
  }
  knot(material, color) {
    const g = new THREE.CylinderGeometry(this.cord, this.cord, 1, 6, 1, true), m = this.mesh = new THREE.InstancedMesh(g, this.look(material, color, THREE.FrontSide), this.cords); if (this.own?.isShaderMaterial) for (let i = 0; i < this.cords; i++) m.setColorAt(i, WHITE); m.castShadow = true; m.receiveShadow = true; m.raycast = () => {}; m.userData.fx = true; m.name = 'fx_net'; m.boundingSphere = new THREE.Sphere(); m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.geometry = g; this.fx.root.add(m);
  }
  /** Ties the vertices of a modelled mesh to the grid: position across and down, and the distance from the flat sheet. */
  wear(mesh) {
    const g = mesh.geometry.clone(), P = g.attributes.position, N = g.attributes.normal, { nx, ny } = this.sheet, k = new Float32Array(P.count * 3), inv = new THREE.Matrix4().compose(this.last.p, this.last.q, _s.set(1, 1, 1)).invert(); mesh.updateWorldMatrix(true, false); _m.multiplyMatrices(inv, mesh.matrixWorld);
    const nor = new Float32Array(P.count * 3), nm = new THREE.Matrix3().getNormalMatrix(_m); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i < P.count; i++) { _v.fromBufferAttribute(P, i).applyMatrix4(_m); k[i * 3] = _v.x; k[i * 3 + 1] = _v.y; k[i * 3 + 2] = _v.z; x0 = Math.min(x0, _v.x); x1 = Math.max(x1, _v.x); y0 = Math.min(y0, _v.y); y1 = Math.max(y1, _v.y); _v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize().toArray(nor, i * 3); }
    for (let i = 0; i < P.count; i++) { k[i * 3] = clamp((k[i * 3] - x0) / Math.max(x1 - x0, 1e-5)) * (nx - 1); k[i * 3 + 1] = clamp((y1 - k[i * 3 + 1]) / Math.max(y1 - y0, 1e-5)) * (ny - 1); }
    P.setUsage(THREE.DynamicDrawUsage); g.boundingSphere = new THREE.Sphere(); this.bind = { k, nor, mesh, old: mesh.geometry }; mesh.geometry = g; this.geometry = g; this.mesh = mesh;
  }
  /** Copies the grid into the drawn mesh: smooth in-between points, normals, second side. */
  write() {
    if (this.bind) return this.writeSkin(); if (this.kind === 'net') return this.writeNet();
    const { x, nx, ny } = this.sheet, { mx, my, M, two, pos, nor } = this.fine, k = this.detail, O = this.origin, P = this.geometry.attributes.position.array, N = this.geometry.attributes.normal.array;
    if (k === 1) for (let i = 0; i < M * 3; i += 3) { pos[i] = x[i] - O.x; pos[i + 1] = x[i + 1] - O.y; pos[i + 2] = x[i + 2] - O.z; }
    else {
      const o = [O.x, O.y, O.z];
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) for (let c = 0; c < 3; c++) {                       // the points, then halves along x with a cubic, then halves along y
        const a = (j * nx + i) * 3 + c, q = (j * 2 * mx + i * 2) * 3 + c; pos[q] = x[a] - o[c];
        if (i + 1 < nx) { const l = i > 0 ? x[a - 3] : 2 * x[a] - x[a + 3], r = i + 2 < nx ? x[a + 6] : 2 * x[a + 3] - x[a]; pos[q + 3] = (9 * (x[a] + x[a + 3]) - l - r) / 16 - o[c]; }
      }
      const S = mx * 3; for (let j = 0; j + 1 < ny; j++) for (let i = 0; i < S; i++) { const a = j * 2 * S + i, u = pos[a], v = pos[a + 2 * S], l = j > 0 ? pos[a - 2 * S] : 2 * u - v, r = j + 2 < ny ? pos[a + 4 * S] : 2 * v - u; pos[a + S] = (9 * (u + v) - l - r) / 16; }
    }
    const S = mx * 3, t = this.fabric.thick / 2; let far = 0, cx = 0, cy = 0, cz = 0;
    for (let j = 0; j < my; j++) for (let i = 0; i < mx; i++) {
      const o = (j * mx + i) * 3, l = i ? o - 3 : o, r = i < mx - 1 ? o + 3 : o, u = j ? o - S : o, d = j < my - 1 ? o + S : o, ax = pos[r] - pos[l], ay = pos[r + 1] - pos[l + 1], az = pos[r + 2] - pos[l + 2], bx = pos[u] - pos[d], by = pos[u + 1] - pos[d + 1], bz = pos[u + 2] - pos[d + 2];
      let X = ay * bz - az * by, Y = az * bx - ax * bz, Z = ax * by - ay * bx; const m = Math.sqrt(X * X + Y * Y + Z * Z) || 1; X /= m; Y /= m; Z /= m; nor[o] = X; nor[o + 1] = Y; nor[o + 2] = Z; cx += pos[o]; cy += pos[o + 1]; cz += pos[o + 2];
      P[o] = pos[o] + X * t; P[o + 1] = pos[o + 1] + Y * t; P[o + 2] = pos[o + 2] + Z * t; N[o] = X; N[o + 1] = Y; N[o + 2] = Z;
      if (two) { const q = o + M * 3; P[q] = pos[o] - X * t; P[q + 1] = pos[o + 1] - Y * t; P[q + 2] = pos[o + 2] - Z * t; N[q] = -X; N[q + 1] = -Y; N[q + 2] = -Z; }
    }
    cx /= M; cy /= M; cz /= M; for (let i = 0; i < M * 3; i += 3) far = Math.max(far, (pos[i] - cx) ** 2 + (pos[i + 1] - cy) ** 2 + (pos[i + 2] - cz) ** 2);
    this.geometry.boundingSphere.center.set(cx, cy, cz); this.geometry.boundingSphere.radius = Math.sqrt(far) + 0.02; this.geometry.attributes.position.needsUpdate = this.geometry.attributes.normal.needsUpdate = true;
  }
  writeNet() {
    const { x, links } = this.sheet, s = this.mesh.boundingSphere; for (let e = 0; e < this.cords; e++) { _a.fromArray(x, links.a[e]); _b.fromArray(x, links.b[e]); _v.subVectors(_b, _a); const l = _v.length() || 1e-6; _q.setFromUnitVectors(_w.set(0, 1, 0), _v.divideScalar(l)); _m.compose(_a.add(_b).multiplyScalar(0.5), _q, _s.set(1, l + this.cord, 1)); this.mesh.setMatrixAt(e, _m); }
    this.mesh.instanceMatrix.needsUpdate = true; s.center.copy(this.last.p).y -= this.size[1] / 2; s.radius = this.size[1] * 0.8 + this.ring;
  }
  writeSkin() {
    const { x, nx, ny } = this.sheet, { k, nor, mesh } = this.bind, g = this.geometry, P = g.attributes.position, N = g.attributes.normal, near = this.inv.copy(mesh.getWorldQuaternion(_q)).invert(); mesh.updateWorldMatrix(true, false); const inv = _m.copy(mesh.matrixWorld).invert(), bs = g.boundingSphere; bs.center.set(0, 0, 0);
    const ax = _x, ay = _y, az = _z;
    for (let i = 0; i < P.count; i++) {
      const u = k[i * 3], v = k[i * 3 + 1], a = Math.min(Math.floor(u), nx - 2), b = Math.min(Math.floor(v), ny - 2), s = u - a, t = v - b, o = (b * nx + a) * 3, r = o + 3, d = o + nx * 3, e = d + 3, at = (c) => (x[o + c] * (1 - s) + x[r + c] * s) * (1 - t) + (x[d + c] * (1 - s) + x[e + c] * s) * t;
      ax.set(x[r] - x[o], x[r + 1] - x[o + 1], x[r + 2] - x[o + 2]).normalize(); ay.set(x[o] - x[d], x[o + 1] - x[d + 1], x[o + 2] - x[d + 2]).normalize(); az.crossVectors(ax, ay).normalize(); ay.crossVectors(az, ax);
      _v.set(at(0), at(1), at(2)).addScaledVector(az, k[i * 3 + 2]).applyMatrix4(inv); P.setXYZ(i, _v.x, _v.y, _v.z); _w.set(0, 0, 0).addScaledVector(ax, nor[i * 3]).addScaledVector(ay, nor[i * 3 + 1]).addScaledVector(az, nor[i * 3 + 2]).applyQuaternion(near); N.setXYZ(i, _w.x, _w.y, _w.z); bs.center.add(_v);
    }
    bs.center.divideScalar(P.count); bs.radius = Math.hypot(...this.size) * 0.7 / (mesh.scale.x || 1); P.needsUpdate = N.needsUpdate = true;
  }

  // ---------------------------------------------------------------- public
  /** Curtain: 0 closed .. 1 pushed aside. */
  get open() { return this.goalOpen; }
  set open(v) { this.goalOpen = clamp(+v || 0); this.wake(); }
  get level() { return this.open; }
  set level(v) { this.open = v; }
  wake() { this.asleep = false; this.still = 0; }
  /** A knock at a world point: speed vector in m/s within a radius. */
  push(point, speed, radius = 0.12) { const { x, p, w, n } = this.sheet; for (let i = 0; i < n; i++) { const k = i * 3, d = Math.hypot(x[k] - point.x, x[k + 1] - point.y, x[k + 2] - point.z); if (d < radius && w[i]) { const f = (1 - d / radius) * H; p[k] -= speed.x * f; p[k + 1] -= speed.y * f; p[k + 2] -= speed.z * f; } } this.wake(); }
  /** Takes the cloth at the point next to `point`. Move it with hold.to(point), let go with hold.drop(). */
  grab(point) { const { x, n, w } = this.sheet; let best = -1, d0 = 1e9; for (let i = 0; i < n; i++) { const k = i * 3, d = (x[k] - point.x) ** 2 + (x[k + 1] - point.y) ** 2 + (x[k + 2] - point.z) ** 2; if (w[i] && d < d0) { d0 = d; best = i; } } if (best < 0) return null; const at = new THREE.Vector3().fromArray(x, best * 3); this.sheet.pin(best, (o) => o.copy(at)); this.wake(); return { distance: Math.sqrt(d0), to: (p) => { at.copy(p); this.wake(); }, drop: () => { this.sheet.unpin(best); this.wake(); } }; }

  // ---------------------------------------------------------------- every frame
  /** What can touch it now: player, held thing, moving bodies. */
  gather(center, reach) {
    const list = this.bodies, sys = this.fx.sys, pl = sys.player; list.length = 0;
    if (pl?.enabled !== false && pl?.position && Math.hypot(pl.position.x - center.x, pl.position.z - center.z) < reach + 0.25 && Math.abs(pl.position.y + 0.9 - center.y) < reach + 0.9) { const b = this.player; b.x = pl.position.x; b.y = pl.position.y + 0.15; b.z = pl.position.z; b.vx = pl.velocity?.x ?? 0; b.vy = 0; b.vz = pl.velocity?.z ?? 0; list.push(b); }
    for (const b of this.fx.movers) if (Math.hypot(b.x - center.x, b.y - center.y, b.z - center.z) < reach + b.r) list.push(b);
    return list;
  }
  update(dt) {
    const a = this.anchor.update(dt), s = this.sheet, reach = (this.reach ??= Math.hypot(this.size[0], this.size[1]) * 0.6), center = this.bind ? _a.copy(a.position).setY(a.position.y - this.size[1] / 2) : this.kind === 'net' ? _a.copy(this.mesh.boundingSphere.center) : _a.copy(this.geometry.boundingSphere.center).add(this.origin);
    const dist = center.distanceTo(this.fx.sys.camera.position); if (dist > 28) return;
    if (a.position.distanceToSquared(this.last.p) > 1e-8 || Math.abs(a.quaternion.dot(this.last.q)) < 1 - 1e-7) { this.pose(); this.wake(); this.led = 1.5; } if (this._open !== this.goalOpen) { this._open += clamp(this.goalOpen - this._open, -dt * 1.4, dt * 1.4); this.wake(); this.led = 1.5; }
    if (this.led > 0) this.led -= dt;          // drawn aside or carried: it follows also unseen, or it would jump (0.6 m) when somebody turns to it
    else if (dist > 2.5 && !this.fx.sees(center, reach * 1.5, this.bind ? this.bind.mesh : this.mesh)) return;          // the net over the driveway swings in the wind all day: only while somebody looks at it
    const bodies = this.gather(center, reach); let near = 0; for (const b of bodies) near = Math.max(near, Math.hypot(b.vx, b.vy, b.vz)); const wind = this.fx.windAt(center, _b).multiplyScalar(this.windK), blow = wind.length();
    if (near > 0.02 || blow > 0.25) this.wake(); if (this.asleep) return;
    // a storm through the whole house: two curtains get the full rate, the others that are not close take turns (slower, but they move)
    if (this.fx.clothWork > 1300 && dist > 3 && ++this.waits < 4) return; this.waits = 0; this.fx.clothWork += s.n;
    // gusts travel with the wind over the cloth
    this.gustV.lerp(wind, clamp(dt * 4)); const t = this.fx.time.value, W = this.gustV, speed = W.length(), [w, h] = this.size, seed = this.last.p.x * 3.1, g = this.gust; g.x = W.x; g.y = W.y; g.z = W.z;
    if (speed > 0.03) { for (let i = 0; i < s.nx; i++) { const u = (i / s.nx) * w; g.a[i] = 1 + 0.45 * noise1(u * 2.3 - t * speed * 1.7, seed); g.c[i] = 0.35 * noise1(t * 2.2 + u * 3, seed + 6); } for (let j = 0; j < s.ny; j++) g.b[j] = 0.3 * noise1((j / s.ny) * h * 2.9 + t * speed * 0.9, seed + 3); }
    this.acc = Math.min(this.acc + dt, 1 / 20); let moved = 0, n = 0; while (this.acc >= H - 1e-6) { this.acc -= H; s.step(g, bodies, this.iterations); if (this.kind === 'towel') this.overRail(); moved = Math.max(moved, s.moved); n++; }
    for (const b of bodies) if (b.hit && b.body) { const v = b.body.linvel(), f = Math.exp(-dt * (this.kind === 'net' ? 5 : 1.5)); try { b.body.setLinvel({ x: v.x * f, y: v.y * (v.y < 0 ? f : 1), z: v.z * f }, true); } catch { /* gone */ } b.hit = 0; }
    if (!n) return; this.still = moved < 0.012 && speed < 0.05 ? this.still + dt : 0; if (this.still > 0.7) { this.asleep = true; s.p.set(s.x); }
    if (dist < 16 && this.mesh.visible) this.write();
  }
  /** The two halves of a towel stay outside of the rail and of each other. */
  overRail() {
    const { x, w, n, nx } = this.sheet, r = this.railR + 0.001, mid = Math.round((this.sheet.ny - 1) * (1 - this.front)), q = _q.copy(this.last.q).invert(), o = this.last.p;
    for (let i = 0, k = 0; i < n; i++, k += 3) { if (!w[i]) continue; _v.set(x[k] - o.x, x[k + 1] - o.y, x[k + 2] - o.z).applyQuaternion(q); const side = Math.floor(i / nx) < mid ? -1 : 1, d = Math.hypot(_v.y, _v.z); let hit = false; if (d < r) { const f = r / (d || 1e-6); _v.y *= f; _v.z *= f; hit = true; } const gap = _v.y < -r ? 0.0022 : 0; if (_v.z * side < gap) { _v.z = side * gap; hit = true; } if (hit) { this.world(_v.x, _v.y, _v.z, _w); x[k] = _w.x; x[k + 1] = _w.y; x[k + 2] = _w.z; } }
  }
  dispose() { this.fx.live.delete(this); if (this.bind) { this.bind.mesh.geometry = this.bind.old; this.geometry.dispose(); return; } this.mesh.removeFromParent(); this.geometry.dispose(); this.own?.dispose(); }
}

/** Moving things near the camera as spheres for the cloths. One list per frame for all. */
export class Movers {
  constructor(fx) { this.fx = fx; this.list = []; this.pool = []; this.held = null; this.heldR = 0; this.last = new THREE.Vector3(); }
  update(dt) {
    const sys = this.fx.sys, cam = sys.camera.position, L = this.list; let n = 0; const next = () => { const b = this.pool[n] ?? (this.pool[n] = { x: 0, y: 0, z: 0, r: 0, vx: 0, vy: 0, vz: 0, body: null, hit: 0 }); n++; b.body = null; b.hit = 0; return b; };
    const held = sys.grab?.held; if (held?.isObject3D) {
      if (held !== this.held) { this.held = held; const s = localBox(held)?.getSize(_v); this.heldR = s ? clamp(Math.cbrt(Math.max(s.x, 0.02) * Math.max(s.y, 0.02) * Math.max(s.z, 0.02)) * 0.62, 0.02, 0.3) : 0.05; held.getWorldPosition(this.last); }
      held.getWorldPosition(_v); const b = next(); b.x = _v.x; b.y = _v.y; b.z = _v.z; b.r = this.heldR; b.vx = (_v.x - this.last.x) / dt; b.vy = (_v.y - this.last.y) / dt; b.vz = (_v.z - this.last.z) / dt; this.last.copy(_v);
    } else this.held = null;
    const world = sys.physics?.world; if (world?.forEachActiveRigidBody && sys.physics.calm !== true) { try { world.forEachActiveRigidBody((r) => { if (n > 24 || !r.isDynamic()) return; const v = r.linvel(), s = Math.hypot(v.x, v.y, v.z); if (s < 0.05) return; const p = r.translation(); if (Math.hypot(p.x - cam.x, p.y - cam.y, p.z - cam.z) > 20) return; const b = next(); b.x = p.x; b.y = p.y; b.z = p.z; b.r = bodyRadius(r); b.vx = v.x; b.vy = v.y; b.vz = v.z; b.body = r; }); } catch { /* a step is running */ } }
    L.length = 0; for (let i = 0; i < n; i++) L.push(this.pool[i]); return L;
  }
}
