// What broken and spilled things look like, drawn by code: one atlas (512 x 512) for crumbs, splinters, filling, pages, bruises, cracks and prints, and the
// few meshes that wear it. All small bits of a room are ONE mesh without physics bodies: they fly on simple ballistics, come to rest and cost nothing then.
import * as THREE from 'three';
import { rng } from '../physics/fracture.js';
import { SIDE, cell } from '../fx/paint.js';
import { paint } from '../fx/painted.js';
export { cell };

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), mix = (a, b, t) => a + (b - a) * t, step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _e = new THREE.Quaternion(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0), UP = new THREE.Vector3(0, 1, 0);

// ------------------------------------------------------------------------------------------------ atlas
let texture = null;
/** One picture for all of it, computed beside the page (fx/paint.js): until it is there a mark is not to be seen and a crumb is black. */
export function atlas() {
  if (texture) return texture; const t = (texture = new THREE.DataTexture(null, SIDE, SIDE, THREE.RGBAFormat)); t.name = 'damage_atlas'; t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; return paint(t, 'atlas');
}
/** physics/damage.js orders it ten seconds after the start: there is nothing left to do in slices. */
export function* paintAtlas() { return atlas(); }

const MATS = {
  bits: () => new THREE.MeshStandardMaterial({ name: 'dmg_bits', map: atlas(), roughness: 0.82 }), sheets: () => new THREE.MeshStandardMaterial({ name: 'dmg_sheets', map: atlas(), roughness: 0.75, side: THREE.DoubleSide }),
  marks: () => new THREE.MeshStandardMaterial({ name: 'dmg_marks', map: atlas(), roughness: 0.7, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }),
  yolk: () => new THREE.MeshStandardMaterial({ name: 'dmg_yolk', color: new THREE.Color().setRGB(0.96, 0.56, 0.04, THREE.SRGBColorSpace), roughness: 0.12 }),
};
const mats = new Map();
/** Shared material of this part. The world translates it to one that is lit by the probes of the room (materials.adopt). */
export const look = (name) => mats.get(name) ?? mats.set(name, MATS[name]()).get(name);

// ------------------------------------------------------------------------------------------------ bits
/**
 * Kinds of bits: cell of the atlas, form, size range (largest edge, m), fall (highest speed in air, m/s: sqrt(2 m g / (rho A cd))), bounce 0..1, crisp: breaks under a foot.
 *   chip: broken lump, sliver: long and pointed, flake: thin, round: smooth, saddle: a crisp, tuft: soft
 */
export const BITS = {
  plaster: { cell: 'plaster', form: 'chip', size: [0.003, 0.014], fall: 12, bounce: 0.12, crisp: 1 }, paperbit: { cell: 'gypsum_paper', form: 'flake', size: [0.008, 0.022], fall: 1.4, bounce: 0 },
  splinter: { cell: 'wood_pale', form: 'sliver', size: [0.012, 0.055], fall: 7, bounce: 0.25 }, splinter_dark: { cell: 'wood_dark', form: 'sliver', size: [0.012, 0.05], fall: 7, bounce: 0.25 },
  shell: { cell: 'shell', form: 'flake', size: [0.004, 0.013], fall: 2.6, bounce: 0.1, crisp: 1 }, shell_white: { cell: 'shell_white', form: 'flake', size: [0.004, 0.013], fall: 2.6, bounce: 0.1, crisp: 1 },
  crisp: { cell: 'crisp', form: 'saddle', size: [0.018, 0.052], fall: 2.4, bounce: 0.1, crisp: 1 }, cereal: { cell: 'cereal', form: 'round', size: [0.009, 0.013], fall: 5, bounce: 0.3, crisp: 1 },
  pasta: { cell: 'pasta', form: 'sliver', size: [0.03, 0.045], fall: 9, bounce: 0.35, crisp: 1 }, bean_black: { cell: 'bean_black', form: 'round', size: [0.008, 0.011], fall: 14, bounce: 0.35 }, chickpea: { cell: 'bean_pale', form: 'round', size: [0.008, 0.010], fall: 14, bounce: 0.35 },
  lentil: { cell: 'lentil', form: 'round', size: [0.004, 0.006], fall: 9, bounce: 0.3 }, rice: { cell: 'rice', form: 'round', size: [0.004, 0.007], fall: 7, bounce: 0.3 }, coffeebean: { cell: 'coffee', form: 'round', size: [0.008, 0.011], fall: 9, bounce: 0.3 },
  clod: { cell: 'soil', form: 'chip', size: [0.005, 0.024], fall: 12, bounce: 0.05 }, terracotta: { cell: 'terracotta', form: 'chip', size: [0.004, 0.018], fall: 13, bounce: 0.2 }, clay: { cell: 'clay', form: 'chip', size: [0.0015, 0.006], fall: 9, bounce: 0.3 },
  pea: { cell: 'flesh_green', form: 'round', size: [0.007, 0.009], fall: 13, bounce: 0.3 }, kernel: { cell: 'pasta', form: 'round', size: [0.005, 0.008], fall: 12, bounce: 0.35 }, teabag: { cell: 'paper', form: 'flake', size: [0.045, 0.058], fall: 2.2, bounce: 0 },
  tuft: { cell: 'filling', form: 'tuft', size: [0.012, 0.040], fall: 0.75, bounce: 0 }, crumb: { cell: 'bread', form: 'chip', size: [0.002, 0.008], fall: 4, bounce: 0.05 }, crust: { cell: 'crust', form: 'flake', size: [0.004, 0.014], fall: 3, bounce: 0.05, crisp: 1 },
  cake: { cell: 'cake', form: 'chip', size: [0.003, 0.018], fall: 5, bounce: 0.02 }, brownie: { cell: 'chocolate', form: 'chip', size: [0.003, 0.018], fall: 6, bounce: 0.02 },
  pulp_pale: { cell: 'flesh_pale', form: 'chip', size: [0.004, 0.020], fall: 12, bounce: 0.02 }, pulp_red: { cell: 'flesh_red', form: 'chip', size: [0.004, 0.018], fall: 12, bounce: 0 }, pulp_orange: { cell: 'flesh_orange', form: 'chip', size: [0.004, 0.018], fall: 12, bounce: 0 }, pulp_green: { cell: 'flesh_green', form: 'chip', size: [0.004, 0.018], fall: 12, bounce: 0 },
};
const FORMS = {      // eight corners of a box -1..1, moved; [x, y, z] with y the thin side, largest edge 1
  chip: (r) => [0.5, 0.26 + 0.14 * r(), 0.34 + 0.16 * r(), 0.30], sliver: (r) => [0.5, 0.035 + 0.03 * r(), 0.05 + 0.04 * r(), 0.16], flake: (r) => [0.5, 0.028, 0.34 + 0.16 * r(), 0.24], round: (r) => [0.5, 0.36 + 0.06 * r(), 0.40, 0.06], saddle: (r) => [0.5, 0.022, 0.36 + 0.1 * r(), 0.12], tuft: (r) => [0.5, 0.26 + 0.14 * r(), 0.36, 0.34],
};
const FACES = [[4, 6, 7, 5], [0, 1, 3, 2], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]];                 // corner i: x = bit 0, z = bit 1, y = bit 2; counter-clockwise from outside
const VERTS = 24, MAX = 480, ROOM = 5;
const _corners = new Float32Array(24);

/** The bits of one room: a mesh with MAX places. */
class Heap {
  constructor(D, key, at) {
    this.D = D; this.key = key; this.n = 0; this.next = 0; this.origin = at.clone(); const m = MAX, I = new Uint16Array(m * 36); for (let i = 0; i < m * 6; i++) { const v = i * 4; I.set([v, v + 1, v + 2, v, v + 2, v + 3], i * 6); }
    const g = new THREE.BufferGeometry(); for (const [k, s] of [['position', 3], ['normal', 3], ['uv', 2]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(m * VERTS * s), s).setUsage(THREE.DynamicDrawUsage)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.setDrawRange(0, 0); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), ROOM); g.boundingBox = new THREE.Box3(new THREE.Vector3(-ROOM, -ROOM, -ROOM), new THREE.Vector3(ROOM, ROOM, ROOM));
    this.mesh = new THREE.Mesh(g, look('bits')); this.mesh.name = 'damage_bits'; this.mesh.position.copy(at); this.mesh.userData.castShadow = false; this.mesh.castShadow = false; this.mesh.receiveShadow = true; this.mesh.raycast = () => {}; D.sys.scene.add(this.mesh); D.lit(this.mesh);
    this.pos = new Float32Array(m * 3); this.vel = new Float32Array(m * 3); this.rot = new Float32Array(m * 4); this.spin = new Float32Array(m * 3); this.shape = new Float32Array(m * 24); this.half = new Float32Array(m); this.floor = new Float32Array(m); this.wall = new Float32Array(m); this.fall = new Float32Array(m); this.bounce = new Float32Array(m); this.scale = new Float32Array(m); this.state = new Uint8Array(m); this.kind = new Array(m).fill(null); this.fly = []; this.lo = Infinity; this.hi = -1;
  }
  place() { if (this.n < MAX) return this.n++; for (let k = 0; k < MAX; k++) { const i = this.next; this.next = (i + 1) % MAX; if (this.state[i] !== 1) return i; } return -1; }
  /** Writes the corners of bit i into the buffers. */
  write(i) {
    const { rot, pos, shape, scale } = this, r = i * 4, p = i * 3, x = rot[r], y = rot[r + 1], z = rot[r + 2], w = rot[r + 3], s = scale[i], c = _corners, o = this.origin, P = this.mesh.geometry.attributes.position.array, N = this.mesh.geometry.attributes.normal.array, px = pos[p] - o.x, py = pos[p + 1] - o.y, pz = pos[p + 2] - o.z, soft = this.kind[i]?.form === 'round' || this.kind[i]?.form === 'tuft';
    for (let k = 0; k < 8; k++) { const a = i * 24 + k * 3, vx = shape[a] * s, vy = shape[a + 1] * s, vz = shape[a + 2] * s, tx = 2 * (y * vz - z * vy), ty = 2 * (z * vx - x * vz), tz = 2 * (x * vy - y * vx); c[k * 3] = vx + w * tx + y * tz - z * ty; c[k * 3 + 1] = vy + w * ty + z * tx - x * tz; c[k * 3 + 2] = vz + w * tz + x * ty - y * tx; }
    let v = i * VERTS * 3;
    for (const f of FACES) {
      const a = f[0] * 3, b = f[1] * 3, d = f[2] * 3, e = f[3] * 3, ux = c[d] - c[a], uy = c[d + 1] - c[a + 1], uz = c[d + 2] - c[a + 2], wx = c[e] - c[b], wy = c[e + 1] - c[b + 1], wz = c[e + 2] - c[b + 2]; let nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx; const l = 1 / (Math.hypot(nx, ny, nz) || 1); nx *= l; ny *= l; nz *= l;
      for (const k of f) { const h = k * 3; P[v] = c[h] + px; P[v + 1] = c[h + 1] + py; P[v + 2] = c[h + 2] + pz; if (soft) { const q = 1 / (Math.hypot(c[h], c[h + 1], c[h + 2]) || 1); N[v] = c[h] * q; N[v + 1] = c[h + 1] * q; N[v + 2] = c[h + 2] * q; } else { N[v] = nx; N[v + 1] = ny; N[v + 2] = nz; } v += 3; }
    }
    if (i < this.lo) this.lo = i; if (i > this.hi) this.hi = i;
  }
  flush() {
    if (this.hi < 0) return; const g = this.mesh.geometry; for (const k of ['position', 'normal']) { const a = g.attributes[k]; a.clearUpdateRanges(); a.addUpdateRange(this.lo * VERTS * 3, (this.hi - this.lo + 1) * VERTS * 3); a.needsUpdate = true; } g.setDrawRange(0, this.n * 36); this.lo = Infinity; this.hi = -1; this.mesh.visible = this.n > 0;
  }
  drop(i) { this.state[i] = 0; this.scale[i] = 0; this.write(i); }
  dispose() { this.D.unlit(this.mesh); this.mesh.removeFromParent(); this.mesh.geometry.dispose(); }
}

export class Debris {
  constructor(D) { this.D = D; this.heaps = []; this.flying = 0; this.rand = rng(77); }
  get count() { let n = 0; for (const h of this.heaps) for (let i = 0; i < h.n; i++) if (h.state[i]) n++; return n; }
  heap(at) { const room = this.D.sys.world?.roomAt?.(at)?.id ?? this.D.sys.world?.roomAt?.(at) ?? 'out'; let last = null; for (const h of this.heaps) if (h.key === room && h.origin.distanceToSquared(at) < (ROOM - 1.4) ** 2) { last = h; if (h.n < MAX) return h; } if (last && this.heaps.filter((h) => h.key === room).length >= 3) return last; const h = new Heap(this.D, room, at); this.heaps.push(h); return h; }
  /**
   * Throws bits. kind: name in BITS. n: how many. at: point, area: they start this far around it (m). dir + spread: main direction (unit) and how much of the speed is random. scale: of their size.
   * Rays are shared: four directions are asked where the next wall and the floor below are, the bits of a quarter fly inside of that.
   */
  emit({ kind, n = 10, at, area = 0.01, speed = 0.8, dir = UP, spread = 0.8, scale = 1 }) {
    const K = BITS[kind]; if (!K || !(n > 0)) return 0; const h = this.heap(at), r = this.rand, phys = this.D.phys, groups = Math.min(4, Math.ceil(n / 3)), way = [];
    for (let g = 0; g < groups; g++) {
      const a = (g + r()) * ((Math.PI * 2) / groups), f = _v.set(Math.cos(a), 0, Math.sin(a)).multiplyScalar(spread).add(_w.set(dir.x, 0, dir.z)), l = f.length() || 1; f.multiplyScalar(1 / l); const reach = 0.25 + speed * 0.55, hit = phys.raycast(_b.copy(at).addScaledVector(dir, 0.004), _a.copy(f), reach, { filter: SOLID_ONLY }), far = hit ? Math.max(0, hit.distance - 0.012) : reach;
      const down = phys.raycast(_b.copy(at).addScaledVector(dir, 0.004).addScaledVector(f, Math.min(far, speed * 0.2)), DOWN, 5, { filter: SOLID_ONLY }); way.push({ x: f.x, z: f.z, far, floor: down ? down.point.y : at.y - 5 });
    }
    let made = 0;
    for (let j = 0; j < n; j++) {
      const i = h.place(); if (i < 0) break; const w = way[j % groups], p = i * 3, sz = mix(K.size[0], K.size[1], r() ** 1.8) * scale, F = FORMS[K.form](r), up = 0.35 + 0.9 * r(), v = speed * (0.35 + 0.85 * r()), side = (r() - 0.5) * 0.9; made++;
      h.pos[p] = at.x + (r() - 0.5) * 2 * area; h.pos[p + 1] = at.y + (r() - 0.3) * area; h.pos[p + 2] = at.z + (r() - 0.5) * 2 * area; h.vel[p] = (w.x - w.z * side) * v; h.vel[p + 1] = dir.y * v * up + (r() - 0.5) * 0.4 * speed; h.vel[p + 2] = (w.z + w.x * side) * v; for (let c = 0; c < 3; c++) h.spin[p + c] = (r() - 0.5) * 30; _q.set(r() - 0.5, r() - 0.5, r() - 0.5, r() - 0.5).normalize(); h.rot.set([_q.x, _q.y, _q.z, _q.w], i * 4);
      h.floor[i] = w.floor; h.wall[i] = w.far / Math.max(v, 0.05); h.fall[i] = K.fall; h.bounce[i] = K.bounce; h.scale[i] = 1; h.state[i] = 1; h.kind[i] = K; h.half[i] = 0;
      for (let c = 0; c < 8; c++) { const a = i * 24 + c * 3, sx = c & 1 ? 1 : -1, sy = c & 4 ? 1 : -1, sw = c & 2 ? 1 : -1, wob = () => 1 - F[3] * r(); let x = sx * F[0] * wob(), y = sy * F[1] * wob(), z = sw * F[2] * wob(); if (K.form === 'sliver' && sx > 0) { y *= 0.25; z *= 0.25; } if (K.form === 'saddle') y += sx * sw * 0.10; if (K.form === 'flake') y += (sx * sx + 0) * 0.02 * sw; h.shape[a] = x * sz; h.shape[a + 1] = y * sz; h.shape[a + 2] = z * sz; h.half[i] = Math.max(h.half[i], Math.abs(y * sz)); }
      const uv = cell(K.cell), U = h.mesh.geometry.attributes.uv, k = 0.5, u0 = mix(uv[0], uv[2], r() * k), v0 = mix(uv[1], uv[3], r() * k), du = (uv[2] - uv[0]) * (1 - k), dv = (uv[3] - uv[1]) * (1 - k); for (let f = 0; f < 6; f++) for (let c = 0; c < 4; c++) U.setXY(i * VERTS + f * 4 + c, u0 + (c === 1 || c === 2 ? du : 0), v0 + (c > 1 ? dv : 0)); U.addUpdateRange(i * VERTS * 2, VERTS * 2); U.needsUpdate = true;
      if (!h.fly.includes(i)) h.fly.push(i); h.write(i);
    }
    h.flush(); this.flying += made; return made;
  }
  update(dt) {
    if (!this.flying || !(dt > 0)) return; dt = Math.min(dt, 0.05); this.flying = 0;
    for (const h of this.heaps) {
      if (!h.fly.length) continue; const { pos, vel, rot, spin } = h; let k = 0;
      for (const i of h.fly) {
        if (h.state[i] !== 1) continue; const p = i * 3, r = i * 4, T = h.fall[i], v = Math.hypot(vel[p], vel[p + 1], vel[p + 2]), drag = Math.exp((-9.81 * v * dt) / (T * T)); vel[p] *= drag; vel[p + 1] = vel[p + 1] * drag - 9.81 * dt; vel[p + 2] *= drag; if (T < 1.6) { vel[p] += (this.rand() - 0.5) * 1.6 * dt; vel[p + 2] += (this.rand() - 0.5) * 1.6 * dt; }
        if ((h.wall[i] -= dt) < 0) { h.wall[i] = 1e9; vel[p] *= -0.22; vel[p + 2] *= -0.22; }
        for (let c = 0; c < 3; c++) pos[p + c] += vel[p + c] * dt; const hx = spin[p] * dt * 0.5, hy = spin[p + 1] * dt * 0.5, hz = spin[p + 2] * dt * 0.5, x = rot[r], y = rot[r + 1], z = rot[r + 2], w = rot[r + 3]; _q.set(x + hx * w + hy * z - hz * y, y + hy * w + hz * x - hx * z, z + hz * w + hx * y - hy * x, w - hx * x - hy * y - hz * z).normalize(); rot[r] = _q.x; rot[r + 1] = _q.y; rot[r + 2] = _q.z; rot[r + 3] = _q.w;
        if (vel[p + 1] < 0 && pos[p + 1] - h.half[i] <= h.floor[i]) {
          const g = this.D.phys.raycast(_b.set(pos[p], h.floor[i] + 0.06, pos[p + 2]), DOWN, 5, { filter: SOLID_ONLY }), y0 = g ? g.point.y : -99;          // the place it really came down on: past the edge of a table it falls on
          if (y0 < h.floor[i] - 0.015 && y0 > -50) { h.floor[i] = y0; h.fly[k++] = i; h.write(i); continue; }
          if (y0 <= -50) { h.drop(i); continue; } h.floor[i] = y0; const hit = -vel[p + 1]; pos[p + 1] = y0 + h.half[i];
          if (hit > 0.7 && h.bounce[i] > 0.04) { vel[p + 1] = hit * h.bounce[i]; vel[p] *= 0.6; vel[p + 2] *= 0.6; } else { h.state[i] = 2; vel[p] = vel[p + 1] = vel[p + 2] = 0; _q.setFromAxisAngle(UP, this.rand() * 6.283); _e.setFromAxisAngle(_a.set(1, 0, 0), (this.rand() - 0.5) * 0.12); _q.multiply(_e); rot[r] = _q.x; rot[r + 1] = _q.y; rot[r + 2] = _q.z; rot[r + 3] = _q.w; h.write(i); continue; }
        }
        h.fly[k++] = i; h.write(i);
      }
      h.fly.length = k; this.flying += k; h.flush();
    }
  }
  /** Calls fn(heap, i, dx, dz, distance) for every bit that lies within r of a point (height within `tall`). */
  around(p, r, fn, tall = 0.08) { for (const h of this.heaps) { if (h.origin.distanceTo(p) > ROOM + r) continue; for (let i = 0; i < h.n; i++) { if (h.state[i] !== 2) continue; const k = i * 3, dx = h.pos[k] - p.x, dz = h.pos[k + 2] - p.z; if (dx * dx + dz * dz < r * r && Math.abs(h.pos[k + 1] - p.y) < tall) fn(h, i, dx, dz, Math.hypot(dx, dz)); } } }
  /** Takes the bits around a point away. Returns how many. */
  wipe(p, r) { let n = 0; this.around(p, r, (h, i) => { h.drop(i); n++; }); if (n) for (const h of this.heaps) h.flush(); return n; }
  /** Something moves over the floor with speed v (m/s): the bits in its way go along, a few stay behind. */
  push(p, v, r) { let n = 0; this.around(p, r, (h, i) => { if (this.rand() < 0.10) return; const k = i * 3; h.vel[k] = v.x * (0.9 + 0.3 * this.rand()); h.vel[k + 1] = 0.12 * Math.hypot(v.x, v.z); h.vel[k + 2] = v.z * (0.9 + 0.3 * this.rand()); h.spin[k] = (this.rand() - 0.5) * 8; h.wall[i] = 1e9; h.state[i] = 1; h.fly.push(i); n++; }); this.flying += n; return n; }
  /** A foot: brittle ones break and crunch, others are kicked away. Returns {broken, kicked}. */
  step(p) { let broken = 0, kicked = 0; this.around(p, 0.12, (h, i, dx, dz, d) => { const K = h.kind[i]; if (K?.crisp && h.scale[i] > 0.45) { h.scale[i] *= 0.62; h.write(i); broken++; } else if (d > 0.04 && this.rand() < 0.4) { const k = i * 3, s = (0.25 + 0.5 * this.rand()) / d; h.vel[k] = dx * s; h.vel[k + 1] = 0.25; h.vel[k + 2] = dz * s; h.wall[i] = 0.3; h.state[i] = 1; h.fly.push(i); kicked++; } }); this.flying += kicked; if (broken) for (const h of this.heaps) h.flush(); return { broken, kicked }; }
  clear() { for (const h of this.heaps) h.dispose(); this.heaps.length = 0; this.flying = 0; }
}
/** Bits rest on the house and on what stands firmly, not on other small things. */
const SOLID_ONLY = (r) => r.kind === 'static' || r.kind === 'joint' || (r.kind === 'prop' && r.mass > 1.2 && !r.held);

// ------------------------------------------------------------------------------------------------ sheets of paper
const NX = 5, NY = 4, SHEET = NX * NY, MAX_SHEETS = 36;
/** Loose pages: they flutter down on a glide that swings from side to side (measured: 1.0 to 1.4 m/s for a book page) and lie bent. One mesh. */
export class Sheets {
  constructor(D) { this.D = D; this.list = []; this.mesh = null; this.next = 0; this.busy = 0; this.rand = rng(31); }
  make(at) {
    const I = []; for (let s = 0; s < MAX_SHEETS; s++) for (let j = 0; j + 1 < NY; j++) for (let i = 0; i + 1 < NX; i++) { const a = s * SHEET + j * NX + i; I.push(a, a + NX, a + 1, a + 1, a + NX, a + NX + 1); }
    const g = new THREE.BufferGeometry(); for (const [k, s] of [['position', 3], ['normal', 3], ['uv', 2]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(MAX_SHEETS * SHEET * s), s)); g.setIndex(I); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), ROOM); g.boundingBox = new THREE.Box3(new THREE.Vector3(-ROOM, -ROOM, -ROOM), new THREE.Vector3(ROOM, ROOM, ROOM));
    this.mesh = new THREE.Mesh(g, look('sheets')); this.mesh.name = 'damage_pages'; this.mesh.position.copy(at); this.mesh.userData.castShadow = false; this.mesh.castShadow = false; this.mesh.raycast = () => {}; this.D.sys.scene.add(this.mesh); this.D.lit(this.mesh);
  }
  /** One sheet leaves: size [w, h] metres, v: speed, cell: picture. */
  emit({ at, size = [0.14, 0.21], v = null, cell: name = 'page' }) {
    if (!this.mesh) this.make(at); else if (this.mesh.position.distanceTo(at) > ROOM - 1) { this.clear(); this.make(at); } const r = this.rand, i = this.list.length < MAX_SHEETS ? this.list.length : (this.next = (this.next + 1) % MAX_SHEETS), g = this.D.phys.raycast(_v.copy(at).setY(at.y + 0.02), DOWN, 5, { filter: SOLID_ONLY });
    const s = (this.list[i] = { i, at: at.clone(), v: v ? v.clone() : new THREE.Vector3((r() - 0.5) * 0.8, 0.5 + 0.5 * r(), (r() - 0.5) * 0.8), size, yaw: r() * 6.283, tilt: 0, phase: r() * 6.283, rate: 5.5 + 3 * r(), floor: g ? g.point.y : at.y - 3, bend: 0.15 + 0.35 * r(), rest: false, t: 0 }), uv = cell(name), U = this.mesh.geometry.attributes.uv;
    for (let y = 0; y < NY; y++) for (let x = 0; x < NX; x++) U.setXY(i * SHEET + y * NX + x, mix(uv[0], uv[2], x / (NX - 1)), mix(uv[1], uv[3], y / (NY - 1))); U.needsUpdate = true; this.busy++; this.write(s); return s;
  }
  update(dt) {
    if (!this.busy) return; dt = Math.min(dt, 0.05); this.busy = 0;
    for (const s of this.list) {
      if (!s || s.rest) continue; s.t += dt; s.phase += s.rate * dt; const swing = Math.sin(s.phase), air = Math.min(1, s.t * 2.5); s.tilt = 0.75 * swing * air; const c = Math.cos(s.yaw), n = Math.sin(s.yaw), glide = 0.85 * Math.cos(s.phase) * air, sink = -(0.75 + 0.75 * swing * swing); s.v.x += (glide * c - s.v.x) * Math.min(1, dt * 4); s.v.z += (-glide * n - s.v.z) * Math.min(1, dt * 4); s.v.y += (sink - s.v.y) * Math.min(1, dt * 5); s.at.addScaledVector(s.v, dt); s.yaw += 0.7 * dt * swing;
      if (s.at.y < s.floor + 0.006) { const g = this.D.phys.raycast(_v.copy(s.at).setY(s.floor + 0.06), DOWN, 5, { filter: SOLID_ONLY }), y = g ? g.point.y : s.floor; if (y < s.floor - 0.02) s.floor = y; else { s.at.y = y + 0.0012 + 0.0003 * (s.i % 7); s.tilt = 0; s.rest = true; } } if (!s.rest) this.busy++; this.write(s);
    }
    this.mesh.geometry.attributes.position.needsUpdate = this.mesh.geometry.attributes.normal.needsUpdate = true;
  }
  write(s) {
    const g = this.mesh.geometry, P = g.attributes.position, N = g.attributes.normal, o = this.mesh.position, c = Math.cos(s.yaw), n = Math.sin(s.yaw), ct = Math.cos(s.tilt), st = Math.sin(s.tilt), k = s.rest ? 1 : 0.6;
    for (let y = 0; y < NY; y++) for (let x = 0; x < NX; x++) {
      const u = x / (NX - 1) - 0.5, w = y / (NY - 1) - 0.5, lift = s.bend * k * s.size[0] * (s.rest ? Math.max(0, u + w * 0.5 - 0.1) ** 2 * 1.1 : u * u), slope = s.bend * k * (s.rest ? 2.2 * Math.max(0, u + w * 0.5 - 0.1) : 2 * u), X = u * s.size[0], Y = lift, Z = w * s.size[1], xr = X * ct - Y * st, yr = X * st + Y * ct, i = s.i * SHEET + y * NX + x;
      P.setXYZ(i, s.at.x - o.x + xr * c + Z * n, s.at.y - o.y + yr, s.at.z - o.z - xr * n + Z * c); const nx = -slope * ct - st, ny = ct - slope * st, l = 1 / Math.hypot(nx, ny); N.setXYZ(i, nx * c * l, ny * l, -nx * n * l);
    }
    P.needsUpdate = N.needsUpdate = true;
  }
  /** Air of a passing person or a broom moves them a little; wipe takes them away. */
  wipe(p, r) { let n = 0; for (const s of this.list) if (s?.rest && Math.hypot(s.at.x - p.x, s.at.z - p.z) < r + 0.05 && Math.abs(s.at.y - p.y) < 0.1) { s.size = [0, 0]; s.at.y = -50; this.write(s); n++; } return n; }
  push(p, v, r) { for (const s of this.list) if (s?.rest && s.at.y > -40 && Math.hypot(s.at.x - p.x, s.at.z - p.z) < r + 0.08 && Math.abs(s.at.y - p.y) < 0.1) { s.at.x += v.x * 0.016; s.at.z += v.z * 0.016; this.write(s); } }
  clear() { if (this.mesh) { this.D.unlit(this.mesh); this.mesh.removeFromParent(); this.mesh.geometry.dispose(); } this.mesh = null; this.list.length = 0; this.busy = 0; this.next = 0; }
}

// ------------------------------------------------------------------------------------------------ flat marks
const MAX_MARKS = 96;
/** Flat pictures on the house: chipped tile, prints of a floury sock. One mesh per 5 m of house, the oldest place is used again. */
export class Decals {
  constructor(D) { this.D = D; this.sets = []; }
  set(at) { let s = this.sets.find((x) => x.mesh.position.distanceToSquared(at) < 12); if (s) return s; const g = new THREE.BufferGeometry(), I = []; for (let i = 0; i < MAX_MARKS; i++) I.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3); for (const [k, n] of [['position', 3], ['normal', 3], ['uv', 2]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(MAX_MARKS * 4 * n), n)); g.setIndex(I); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 4.2); g.boundingBox = new THREE.Box3(new THREE.Vector3(-4.2, -4.2, -4.2), new THREE.Vector3(4.2, 4.2, 4.2));
    const mesh = new THREE.Mesh(g, look('marks')); mesh.name = 'damage_marks'; mesh.position.copy(at); mesh.userData.castShadow = false; mesh.castShadow = false; mesh.renderOrder = -4; mesh.raycast = () => {}; this.D.sys.scene.add(mesh); this.D.lit(mesh); s = { mesh, n: 0, at: [] }; this.sets.push(s); return s; }
  /** at: point on the surface, n: its normal, up: where the top of the picture points, w, h: half sizes. */
  add(name, at, n, up, w, h = w, mirror = false) {
    const s = this.set(at), i = s.n++ % MAX_MARKS, uv = cell(name), P = s.mesh.geometry.attributes.position, N = s.mesh.geometry.attributes.normal, U = s.mesh.geometry.attributes.uv, y = _v.copy(up).addScaledVector(n, -up.dot(n)); if (y.lengthSq() < 1e-6) y.set(1, 0, 0).addScaledVector(n, -n.x); y.normalize(); const x = _w.crossVectors(y, n), o = s.mesh.position, lift = 0.0004 + i * 5e-6; s.at[i] = { p: at.clone(), r: Math.max(w, h), name };
    [[-1, -1, 0, 1], [1, -1, 1, 1], [1, 1, 1, 0], [-1, 1, 0, 0]].forEach(([a, b, u, v], k) => { P.setXYZ(i * 4 + k, at.x - o.x + x.x * a * w + y.x * b * h + n.x * lift, at.y - o.y + x.y * a * w + y.y * b * h + n.y * lift, at.z - o.z + x.z * a * w + y.z * b * h + n.z * lift); N.setXYZ(i * 4 + k, n.x, n.y, n.z); U.setXY(i * 4 + k, mix(uv[0], uv[2], mirror ? 1 - u : u), mix(uv[1], uv[3], v)); });
    P.needsUpdate = N.needsUpdate = U.needsUpdate = true; return { set: s, i };
  }
  /** Takes one away again if it is still the same one (the places are used in turn). */
  fade(d, mark) { if (this.sets.includes(d.set) && d.set.at[d.i] === mark) { this.hide(d); return true; } return false; }
  hide({ set, i }) { const P = set.mesh.geometry.attributes.position; for (let k = 0; k < 4; k++) P.setXYZ(i * 4 + k, 0, -99, 0); P.needsUpdate = true; set.at[i] = null; }
  /** Prints and spatters go with a cloth, a chip in a tile does not. */
  wipe(p, r) { let n = 0; for (const s of this.sets) s.at.forEach((m, i) => { if (m && /foot|spatter/.test(m.name) && m.p.distanceTo(p) < r + m.r * 0.5) { this.hide({ set: s, i }); n++; } }); return n; }
  get count() { let n = 0; for (const s of this.sets) for (const m of s.at) if (m) n++; return n; }
  clear() { for (const s of this.sets) { this.D.unlit(s.mesh); s.mesh.removeFromParent(); s.mesh.geometry.dispose(); } this.sets.length = 0; }
}

// ------------------------------------------------------------------------------------------------ settled pieces
/** Shards and broken parts that have slept for a while, all of one material in one mesh, without bodies. */
export class Settled {
  constructor(D) { this.D = D; this.sets = []; }
  /**
   * Job: copies the drawing of things that lie still into one mesh per material and room, one thing per slice (0.2 to 1 ms), then hands them over at once.
   * lies(r): still there and still asleep. gone(r): takes the body away.
   */
  *take(records, lies, gone) {
    const by = new Map(), room = (r) => this.D.sys.world?.roomAt?.(r.p1) ?? 'out';
    for (const r of records) { const at = room(r); r.node.updateWorldMatrix(true, true); r.node.traverse((m) => { if (!m.isMesh || m.name.startsWith('col_') || !m.visible) return; const mat = m.material, key = `${mat?.userData?.hs?.name ?? mat?.uuid}|${at?.id ?? at}`; (by.get(key) ?? by.set(key, { key, mat, list: [] }).get(key)).list.push({ m, r }); }); }
    const made = [], nm = new THREE.Matrix3();
    for (const { key, mat, list } of by.values()) {
      const old = this.sets.find((x) => x.key === key && x.mesh.geometry.attributes.position.count < 60000), base = old ? old.mesh.geometry.attributes.position.count : 0; let nv = base; for (const { m } of list) nv += m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count; const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), U = new Float32Array(nv * 2), at = old ? old.mesh.position.clone() : list[0].r.p1.clone(), pieces = []; let k = base;
      for (const { m, r } of list) {
        const { attributes: A, index: ix } = m.geometry, c = ix ? ix.count : A.position.count, e = m.matrixWorld.elements, f = nm.getNormalMatrix(m.matrixWorld).elements, p = A.position, n = A.normal, u = A.uv; pieces.push({ from: k, n: c, p: r.p1.clone(), r: r.radius, rec: r });
        for (let i = 0; i < c; i++, k++) {
          const a = ix ? ix.getX(i) : i, x = p.getX(a), y = p.getY(a), z = p.getZ(a), o = k * 3; P[o] = e[0] * x + e[4] * y + e[8] * z + e[12] - at.x; P[o + 1] = e[1] * x + e[5] * y + e[9] * z + e[13] - at.y; P[o + 2] = e[2] * x + e[6] * y + e[10] * z + e[14] - at.z;
          if (n) { const nx = n.getX(a), ny = n.getY(a), nz = n.getZ(a), X = f[0] * nx + f[3] * ny + f[6] * nz, Y = f[1] * nx + f[4] * ny + f[7] * nz, Z = f[2] * nx + f[5] * ny + f[8] * nz, l = 1 / (Math.hypot(X, Y, Z) || 1); N[o] = X * l; N[o + 1] = Y * l; N[o + 2] = Z * l; } if (u) { U[k * 2] = u.getX(a); U[k * 2 + 1] = u.getY(a); }
        }
        yield;
      }
      made.push({ key, mat, at, P, N, U, pieces, old });
    }
    const left = new Set(records.filter((r) => lies(r)));                                          // what was kicked or picked up meanwhile stays a thing
    for (const x of made) {
      for (const q of x.pieces) if (!left.has(q.rec)) x.P.fill(0, q.from * 3, (q.from + q.n) * 3); x.pieces = x.pieces.filter((q) => left.has(q.rec)); if (!x.pieces.length) continue; for (const q of x.pieces) q.rec = null;
      if (x.old && this.sets.includes(x.old)) { const A = x.old.mesh.geometry.attributes; x.P.set(A.position.array); x.N.set(A.normal.array); x.U.set(A.uv.array); x.pieces.unshift(...x.old.pieces); this.end(x.old); this.sets.splice(this.sets.indexOf(x.old), 1); }                    // one mesh for all of this material in this room
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(x.P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(x.N, 3)); g.setAttribute('uv', new THREE.BufferAttribute(x.U, 2)); g.computeBoundingSphere(); const mesh = new THREE.Mesh(g, x.mat); mesh.name = 'damage_settled'; mesh.position.copy(x.at); mesh.receiveShadow = true; mesh.raycast = () => {}; this.D.sys.scene.add(mesh); this.D.lit(mesh); this.sets.push({ key: x.key, mesh, pieces: x.pieces });
    }
    for (const r of left) gone(r);
  }
  get count() { let n = 0; for (const s of this.sets) n += s.pieces.length; return n; }
  wipe(p, r) { let n = 0; for (const s of this.sets) { const P = s.mesh.geometry.attributes.position; s.pieces = s.pieces.filter((x) => { if (Math.hypot(x.p.x - p.x, x.p.z - p.z) > r + x.r * 0.5 || Math.abs(x.p.y - p.y) > 0.1) return true; P.array.fill(0, x.from * 3, (x.from + x.n) * 3); P.needsUpdate = true; n++; return false; }); } this.sets = this.sets.filter((s) => { if (s.pieces.length) return true; this.end(s); return false; }); return n; }
  end(s) { this.D.unlit(s.mesh); s.mesh.removeFromParent(); s.mesh.geometry.dispose(); }
  clear() { for (const s of this.sets) this.end(s); this.sets.length = 0; }
}
