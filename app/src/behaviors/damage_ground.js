// What lies on a floor or a counter as a layer: flour, sugar, soil, coffee (a height field with real volume, that shows footprints and can be swept)
// and spots that dry. Used by physics/damage.js. Volumes in m3 inside, litres outside.
import * as THREE from 'three';
import { noise } from './damage_shape.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0);
/**
 * rgb: sRGB colour. cover: thickness that hides the floor (m): flour hides at about 0.2 mm, sugar crystals of 0.5 mm need almost 1 mm. repose: slope of a heap (tangent of 42, 35, 38 degrees ...).
 * grain: how speckled 0..1. density: kg/m3 as it lies after falling. foot: which prints it leaves (null = too coarse to stick).
 */
export const POWDERS = {
  flour: { rgb: [241, 237, 226], cover: 0.00022, repose: 0.9, grain: 0.05, density: 560, foot: 'foot_pale' }, sugar: { rgb: [246, 245, 241], cover: 0.0009, repose: 0.7, grain: 0.22, density: 850, foot: 'foot_pale' }, salt: { rgb: [246, 246, 244], cover: 0.0008, repose: 0.62, grain: 0.2, density: 1200, foot: null },
  brown_sugar: { rgb: [176, 126, 74], cover: 0.0009, repose: 1.05, grain: 0.4, density: 800, foot: null }, cornmeal: { rgb: [238, 208, 122], cover: 0.0005, repose: 0.75, grain: 0.2, density: 640, foot: 'foot_pale' },
  soil: { rgb: [60, 44, 32], cover: 0.0014, repose: 0.78, grain: 0.75, density: 900, foot: 'foot_dark' }, coffee: { rgb: [54, 34, 23], cover: 0.0008, repose: 0.75, grain: 0.5, density: 400, foot: 'foot_dark' }, cocoa: { rgb: [92, 56, 38], cover: 0.0003, repose: 0.9, grain: 0.1, density: 480, foot: 'foot_dark' },
  herb: { rgb: [98, 106, 60], cover: 0.0012, repose: 0.8, grain: 0.7, density: 180, foot: null }, spice: { rgb: [168, 84, 38], cover: 0.0004, repose: 0.85, grain: 0.25, density: 450, foot: null }, pepper: { rgb: [66, 58, 50], cover: 0.0009, repose: 0.8, grain: 0.75, density: 500, foot: null },
  rice: { rgb: [234, 229, 212], cover: 0.0035, repose: 0.62, grain: 0.5, density: 820, foot: null }, lentil: { rgb: [118, 100, 60], cover: 0.0035, repose: 0.5, grain: 0.7, density: 800, foot: null }, oats: { rgb: [216, 196, 156], cover: 0.0025, repose: 0.75, grain: 0.6, density: 360, foot: null }, plaster: { rgb: [234, 232, 226], cover: 0.00025, repose: 0.9, grain: 0.15, density: 700, foot: 'foot_pale' },
};
const N = 160, CELL = 0.007, SPAN = N * CELL, HALF = SPAN / 2, M = 40, STEP = N / M, MAX_PATCHES = 10, AREA = CELL * CELL;
let grains = null; const grainAt = () => { if (!grains) { grains = new Float32Array(N * N); for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) grains[j * N + i] = noise(i * 0.9 + 3, j * 0.9) * 0.6 + noise(i * 0.31, j * 0.31 + 9) * 0.4; } return grains; };

class Patch {
  constructor(G, kind, at) {
    this.G = G; this.kind = kind; this.row = POWDERS[kind]; this.at = at.clone(); this.H = new Float32Array(N * N); this.color = new Uint8Array(N * N * 4); this.bump = new Uint8Array(N * N * 4); for (let i = 0; i < N * N; i++) { this.bump[i * 4] = this.bump[i * 4 + 1] = 128; this.bump[i * 4 + 2] = this.bump[i * 4 + 3] = 255; }
    this.map = tex(this.color, N, true); this.normal = tex(this.bump, N, false); this.box = [N, N, -1, -1]; this.limit = G.edges(at, HALF); this.total = 0; this.t = 0;
    const g = new THREE.PlaneGeometry(SPAN, SPAN, M, M); g.rotateX(-Math.PI / 2); const U = g.attributes.uv, P = g.attributes.position; for (let i = 0; i < P.count; i++) U.setXY(i, P.getX(i) / SPAN + 0.5, P.getZ(i) / SPAN + 0.5); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), HALF * 1.5);
    this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ name: `dmg_${kind}`, map: this.map, normalMap: this.normal, roughness: 0.93, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); this.mesh.name = 'damage_powder'; this.mesh.position.copy(at); this.mesh.position.y += 0.0005; this.mesh.userData.castShadow = false; this.mesh.castShadow = false; this.mesh.renderOrder = -6; this.mesh.raycast = () => {}; G.D.sys.scene.add(this.mesh); G.D.lit(this.mesh);
  }
  holds(x, z) { return Math.abs(x - this.at.x) < HALF - CELL && Math.abs(z - this.at.z) < HALF - CELL; }
  index(x, z) { return [Math.floor((x - this.at.x + HALF) / CELL), Math.floor((z - this.at.z + HALF) / CELL)]; }
  free(i, j) { const x = (i + 0.5) * CELL - HALF, z = (j + 0.5) * CELL - HALF, l = this.limit; return i > 0 && j > 0 && i < N - 1 && j < N - 1 && x > -l[0] && x < l[1] && z > -l[2] && z < l[3]; }
  touch(i0, j0, i1, j1) { const b = this.box; b[0] = Math.min(b[0], Math.max(0, i0)); b[1] = Math.min(b[1], Math.max(0, j0)); b[2] = Math.max(b[2], Math.min(N - 1, i1)); b[3] = Math.max(b[3], Math.min(N - 1, j1)); }
  heightAt(x, z) { const [i, j] = this.index(x, z); return i < 0 || j < 0 || i >= N || j >= N ? 0 : this.H[j * N + i]; }
  /** A heap comes down: a cone no steeper than the stuff allows, ragged at its edge, with a thin veil around. A generator. */
  *pour(m3, x, z, wide, dir) {
    const { row, H } = this, R = clamp(Math.cbrt((3 * m3) / (Math.PI * row.repose)) * wide, 0.02, HALF * 0.94), ox = x - this.at.x + (dir?.x ?? 0) * R * 0.3, oz = z - this.at.z + (dir?.z ?? 0) * R * 0.3, seed = (this.G.seed += 7.3), w = new Float32Array(N * N); let sum = 0;
    for (let j = 0; j < N; j++) {
      for (let i = 0; i < N; i++) { if (!this.free(i, j)) continue; const dx = (i + 0.5) * CELL - HALF - ox, dz = (j + 0.5) * CELL - HALF - oz, d0 = Math.hypot(dx, dz) / R; if (d0 > 2) continue; const a = Math.atan2(dz, dx), d = d0 * (1 + 0.55 * (noise(Math.cos(a) * 1.7 + seed, Math.sin(a) * 1.7 + 5) - 0.5) + 0.22 * (noise(Math.cos(a) * 6 + seed, Math.sin(a) * 6) - 0.5)), v = Math.max(0, 1 - d) * (0.85 + 0.3 * noise(i * 0.22 + seed, j * 0.22)) + 0.012 * Math.exp(-d * d * 1.4) * step(0.42, 0.7, noise(i * 0.35, j * 0.35 + seed)); w[j * N + i] = v; sum += v; }
      if (j % 24 === 23) yield;
    }
    if (!(sum > 0)) return; const k = m3 / (sum * AREA); let i0 = N, j0 = N, i1 = 0, j1 = 0; for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const q = j * N + i; if (!w[q]) continue; H[q] += w[q] * k; if (i < i0) i0 = i; if (i > i1) i1 = i; if (j < j0) j0 = j; if (j > j1) j1 = j; } this.touch(i0, j0, i1, j1); this.total += m3; yield;
  }
  /** A foot, seen from above. Presses most of it to the rim of the sole, a thin layer sticks. Returns the m3 that stick. */
  print(x, z, yaw, mirror) {
    const { H } = this, c = Math.cos(yaw), s = Math.sin(yaw), [ci, cj] = this.index(x, z), r = Math.ceil(0.15 / CELL), rim = []; let got = 0, moved = 0;
    for (let j = Math.max(1, cj - r); j <= Math.min(N - 2, cj + r); j++) for (let i = Math.max(1, ci - r); i <= Math.min(N - 2, ci + r); i++) {
      const wx = (i + 0.5) * CELL - HALF + this.at.x - x, wz = (j + 0.5) * CELL - HALF + this.at.z - z, lx = (wx * c - wz * s) * (mirror ? -1 : 1), lz = wx * s + wz * c, inside = sole(lx / 0.10, lz / 0.135), q = j * N + i;        // yaw 0 looks along -z: the toes are at lz < 0
      if (inside > 0) { const h = H[q]; if (h <= 0) continue; const stick = Math.min(h, 0.00012), left = (h - stick) * 0.32; H[q] = left; got += stick * AREA; moved += (h - stick - left) * AREA; } else if (inside > -0.16 && this.free(i, j)) rim.push(q);
    }
    if (rim.length && moved > 0) { const add = moved / (rim.length * AREA); for (const q of rim) H[q] += add; } else if (moved > 0) got += moved; this.total -= got; if (got > 0) this.touch(ci - r - 1, cj - r - 1, ci + r + 1, cj + r + 1); return got;
  }
  /** Takes a share of what lies within r. Returns m3. */
  take(x, z, r, share) { const { H } = this, [ci, cj] = this.index(x, z), k = Math.ceil(r / CELL); let got = 0; for (let j = Math.max(0, cj - k); j <= Math.min(N - 1, cj + k); j++) for (let i = Math.max(0, ci - k); i <= Math.min(N - 1, ci + k); i++) { const q = j * N + i; if (!H[q] || (i - ci) ** 2 + (j - cj) ** 2 > k * k) continue; const left = H[q] * (1 - share), v = left < this.row.cover * 0.04 ? 0 : left; got += (H[q] - v) * AREA; H[q] = v; } if (got) { this.total -= got; this.touch(ci - k - 1, cj - k - 1, ci + k + 1, cj + k + 1); } return got; }
  /** Colour, bumps and heights of the changed part. */
  paint() {
    const [i0, j0, i1, j1] = this.box; if (i1 < 0) return false; const { H, color: C, bump: B, row } = this, g = grainAt(), rgb = row.rgb;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const q = j * N + i, o = q * 4, h = H[q], n = g[q]; if (h <= 0) { C[o + 3] = 0; C[o] = rgb[0]; C[o + 1] = rgb[1]; C[o + 2] = rgb[2]; B[o] = B[o + 1] = 128; B[o + 2] = 255; continue; }
      const a = 1 - Math.exp(-h / row.cover), speck = row.grain * (n - 0.5) * 1.5, k = 1 + speck; C[o] = clamp(rgb[0] * k, 0, 255); C[o + 1] = clamp(rgb[1] * k, 0, 255); C[o + 2] = clamp(rgb[2] * k, 0, 255); const thin = a * (1 + row.grain); C[o + 3] = 255 * clamp(row.grain > 0.3 ? step(1 - thin, 1.15 - thin, n) : a * (0.75 + 0.5 * n), 0, 1);
      const L = i > 0 ? H[q - 1] : 0, R = i < N - 1 ? H[q + 1] : 0, T = j > 0 ? H[q - N] : 0, D = j < N - 1 ? H[q + N] : 0, hx = (R - L) / (2 * CELL) + speck * 0.35, hz = (D - T) / (2 * CELL) + (g[(q + 37) % (N * N)] - 0.5) * row.grain * 0.5, l = 1 / Math.hypot(hx, hz, 1); B[o] = 127.5 - 127.5 * hx * l; B[o + 1] = 127.5 + 127.5 * hz * l; B[o + 2] = 127.5 + 127.5 * l;      // the world materials turn the green channel round
    }
    const P = this.mesh.geometry.attributes.position; for (let b = Math.floor(j0 / STEP); b <= Math.min(M, Math.ceil(j1 / STEP) + 1); b++) for (let a = Math.floor(i0 / STEP); a <= Math.min(M, Math.ceil(i1 / STEP) + 1); a++) { let s = 0, n = 0; for (let j = b * STEP - 2; j < b * STEP + 2; j++) for (let i = a * STEP - 2; i < a * STEP + 2; i++) if (i >= 0 && j >= 0 && i < N && j < N) { s += H[j * N + i]; n++; } P.setY(b * (M + 1) + a, n ? s / n : 0); }
    P.needsUpdate = true; this.map.needsUpdate = this.normal.needsUpdate = true; this.box = [N, N, -1, -1]; this.mesh.visible = this.total > 1e-9; return true;
  }
  dispose() { this.G.D.unlit(this.mesh); this.mesh.removeFromParent(); this.mesh.geometry.dispose(); this.map.dispose(); this.normal.dispose(); }
}
function tex(data, n, color) { const t = new THREE.DataTexture(data, n, n, THREE.RGBAFormat); if (color) t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t; }
/** Inside a sole > 0. x: -0.5..0.5 of its box, positive on the inner side, y: -1 toes .. 1 heel. 27 x 10 cm: a man's sock, EU 43. */
function sole(x, y) { const Y = -y, half = Y < -0.45 ? 0.36 * Math.sqrt(clamp(1 - ((Y + 0.52) / 0.44) ** 2, 0, 1)) + 0.02 : Y < 0.1 ? 0.33 + (0.11 * (Y + 0.45)) / 0.55 : 0.5 * Math.sqrt(clamp(1 - ((Y - 0.32) / 0.66) ** 2, 0, 1)); if (Math.abs(Y) > 0.99) return Math.abs(Y) < 1.12 && Math.abs(x) < 0.3 ? -0.1 : -1; return half - Math.abs(x) - (x > 0 ? 0.30 * Math.exp(-(((Y + 0.12) / 0.24) ** 2)) : 0); }

// ------------------------------------------------------------------------------------------------ spots
const SN = 64;
/**
 * A spot of a liquid. On cloth it is there at once, dark while it is wet, then it dries to a paler patch with a darker rim: the liquid moves outwards while it dries and leaves
 * what it carries at the edge (coffee ring). On wood and stone only the thin ring of a dried puddle stays. Water leaves nothing.
 */
class Stain {
  constructor(G, at, m3, liquid, fabric, r = null) {
    this.G = G; this.at = at.clone(); this.m3 = m3; this.fabric = fabric; this.t = 0; this.seed = (G.seed += 3.1); this.r = r ?? spread(m3); this.data = new Uint8Array(SN * SN * 4); this.map = tex(this.data, SN, true); this.last = -1; this.set(liquid); this.dry = fabric ? 120 + 960 * Math.min(m3 * 1000, 0.5) : 1; this.now = fabric ? 0.25 * this.r : this.r;
    const g = new THREE.PlaneGeometry(1, 1); g.rotateX(-Math.PI / 2); const U = g.attributes.uv, P = g.attributes.position; for (let i = 0; i < P.count; i++) U.setXY(i, P.getX(i) + 0.5, P.getZ(i) + 0.5);
    this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ name: 'dmg_stain', map: this.map, roughness: fabric ? 0.95 : 0.4, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); this.mesh.name = 'damage_stain'; this.mesh.position.copy(at); this.mesh.position.y += 0.0007; this.mesh.userData.castShadow = false; this.mesh.castShadow = false; this.mesh.renderOrder = -7; this.mesh.raycast = () => {}; this.size(); G.D.sys.scene.add(this.mesh); G.D.lit(this.mesh); this.paint();
  }
  set(l) { const s = l.sigma, c = _c.setRGB(l.albedo[0], l.albedo[1], l.albedo[2]).convertLinearToSRGB(); this.liquid = l; this.rgb = [c.r * 255, c.g * 255, c.b * 255]; this.power = clamp(Math.max((s[0] + s[1] + s[2]) / 3 / 140, l.scatter * 0.55), 0, 1) ** 0.5; }       // how much colour it leaves: coffee and wine 1, water 0.03
  size() { const k = Math.max(this.now, 0.004) * 2.6; this.mesh.scale.set(k, 1, k); }
  add(m3, liquid) { this.m3 += m3; if (liquid !== this.liquid && m3 > this.m3 * 0.3) this.set(liquid); this.r = spread(this.m3); this.dry = 120 + 960 * Math.min(this.m3 * 1000, 0.5); this.t = Math.max(0, this.t - m3 / this.m3); this.last = -1; }
  update(dt) {
    if (this.now < this.r - 1e-4) { this.now += (this.r - this.now) * (1 - Math.exp(-dt * 1.6)); this.size(); this.G.D.sys.world?.touch?.(this.mesh); } if (this.t >= 1) return this.power > 0.08; this.t = Math.min(1, this.t + dt / this.dry); if (this.t - this.last > 0.03 || this.t === 1) this.paint(); return this.t < 1 || this.power > 0.08;
  }
  paint() {
    this.last = this.t; const { data, rgb, power, seed } = this, wet = this.fabric ? 1 - step(0.15, 0.9, this.t) : 0, dark = 1 - 0.45 * wet;
    for (let j = 0; j < SN; j++) for (let i = 0; i < SN; i++) {
      const x = ((i + 0.5) / SN - 0.5) * 2.6, y = ((j + 0.5) / SN - 0.5) * 2.6, r = Math.hypot(x, y) + 0.34 * (noise(x * 1.6 + seed, y * 1.6) - 0.5) + 0.10 * (noise(x * 6, y * 6 + seed) - 0.5), body = 1 - step(0.90, 1.02, r), ring = Math.exp(-(((r - 0.92) / 0.06) ** 2)), o = (j * SN + i) * 4;
      const a = this.fabric ? body * (0.30 * wet + power * (0.55 * wet + 0.34 * (1 - wet))) + ring * power * 0.34 * (1 - wet) : power * (0.10 * body + 0.42 * ring * (0.6 + 0.4 * noise(x * 3, y * 3 + seed))), k = dark * power + (1 - power) * 0.12; data[o] = rgb[0] * k; data[o + 1] = rgb[1] * k; data[o + 2] = rgb[2] * k; data[o + 3] = i < 1 || j < 1 || i > SN - 2 || j > SN - 2 ? 0 : 255 * clamp(a, 0, 0.92);
    }
    this.map.needsUpdate = true;
  }
  dispose() { this.G.D.unlit(this.mesh); this.mesh.removeFromParent(); this.mesh.geometry.dispose(); this.map.dispose(); }
}
const _c = new THREE.Color();
/** A rug or a cushion takes about 3 litres per square metre before it runs. */
const spread = (m3) => Math.min(0.6, Math.sqrt(m3 / 0.003 / Math.PI));
export const DRINKS_UP = new Set(['fabric', 'foam', 'paper', 'cardboard', 'leather']);

export class Ground {
  constructor(D) { this.D = D; this.patches = []; this.stains = []; this.seed = 1; this.feet = { left: { kind: null, m3: 0, wet: 0, cell: null }, right: { kind: null, m3: 0, wet: 0, cell: null } }; this.puddles = new WeakMap(); this.turn = 0; }
  get litres() { let v = 0; for (const p of this.patches) v += p.total; return v * 1000; }
  litresOf(kind) { let v = 0; for (const p of this.patches) if (p.kind === kind) v += p.total; return v * 1000; }
  /** How far the surface at `at` goes on in the four directions -x, x, -z, z, up to `far`: the edge of a counter, a wall. */
  edges(at, far) {
    const phys = this.D.phys; return [[-1, 0], [1, 0], [0, -1], [0, 1]].map(([x, z]) => { const wall = phys.raycast(_v.copy(at).setY(at.y + 0.035), _w.set(x, 0, z), far, { filter: FIRM }), max = wall ? wall.distance : far; let d = 0; for (let s = 0.08; ; s += 0.08) { const t = Math.min(s, max - 0.003), h = phys.raycast(_v.set(at.x + x * t, at.y + 0.05, at.z + z * t), DOWN, 0.075, { filter: FIRM }); if (!h) return Math.max(0.01, d + 0.02); d = t; if (s >= max) return Math.max(0.01, max); } });
  }
  patchAt(kind, x, y, z) { return this.patches.find((p) => p.kind === kind && p.holds(x, z) && Math.abs(p.at.y - y) < 0.03) ?? null; }
  make(kind, at) { if (this.patches.length >= MAX_PATCHES) { let k = 0; this.patches.forEach((p, i) => { if (p.total < this.patches[k].total) k = i; }); this.patches.splice(k, 1)[0].dispose(); } const p = new Patch(this, kind, at); this.patches.push(p); return p; }
  /**
   * litres of a powder come down at `at` (already on the surface). wide: 1 = a heap as steep as it can stand, 2 = burst apart by the fall. dir: where it was flying to.
   * The work is done in slices; returns the patch.
   */
  pour({ kind = 'flour', at, litres, wide = 1.5, dir = null }) { if (!POWDERS[kind] || !(litres > 0)) return null; let p = this.patchAt(kind, at.x, at.y, at.z); if (p && Math.max(Math.abs(at.x - p.at.x), Math.abs(at.z - p.at.z)) > HALF * 0.6) p = null; p ??= this.make(kind, at); const x = at.x, z = at.z; this.D.job(p.pour(litres / 1000, x, z, wide, dir ? dir.clone() : null)); return p; }
  /** Liquid that a surface drinks. */
  soak(at, m3, liquid) { const s = this.stains.find((x) => x.fabric && Math.hypot(x.at.x - at.x, x.at.z - at.z) < x.r + 0.03 && Math.abs(x.at.y - at.y) < 0.05); if (s) { s.add(m3, liquid); return s; } return this.spot(new Stain(this, at, m3, liquid, true)); }
  ring(at, r, liquid) { return this.spot(new Stain(this, at, 0, liquid, false, r)); }
  spot(s) { this.stains.push(s); if (this.stains.length > 14) this.stains.shift().dispose(); return s; }

  /** A foot comes down. foot: 'left' | 'right'. */
  step(p, yaw, foot) {
    const side = foot === 'right' ? 1 : -1, x = p.x + Math.cos(yaw) * 0.075 * side, z = p.z - Math.sin(yaw) * 0.075 * side, load = this.feet[foot === 'right' ? 'right' : 'left']; let in_ = null;
    for (const q of this.patches) { if (Math.abs(q.at.y - p.y) > 0.05 || !q.holds(x, z)) continue; const got = q.print(x, z, yaw, foot === 'right'); if (got > 0) { if (load.kind !== q.kind) { load.kind = q.kind; load.m3 = 0; } load.m3 = Math.min(load.m3 + got, 2.4e-6); if (q.heightAt(x, z) > q.row.cover * 0.15) in_ = q; } }
    if (in_ || !load.kind) return in_ ? 'in' : null; const row = POWDERS[load.kind], full = 0.0165 * row.cover, k = load.m3 / Math.min(full, 3.6e-6); if (!row.foot || k < 0.05) { load.kind = null; load.m3 = 0; return null; }
    _v.set(x, p.y, z); this.D.decals.add(k > 0.32 ? row.foot : `${row.foot}2`, _v.clone(), UP, _w.set(-Math.sin(yaw), 0, -Math.cos(yaw)).clone(), 0.10, 0.135, foot === 'right'); load.m3 *= 0.68; return 'track';
  }
  /** Is there anything on the floor or on the soles that a step could print? */
  get printable() { const { left: a, right: b } = this.feet; return this.patches.length > 0 || !!a.kind || !!b.kind || a.wet > 0 || b.wet > 0 || !!this.D.sys.fx?.puddles?.list.length; }
  /**
   * A foot in a puddle takes about a millilitre along and leaves five or six prints on a hard floor, each paler than the last. Water dries in under a minute (from the thin places first), milk and coffee
   * stay until somebody wipes. Returns 'in' | 'track' | null.
   */
  wade(p, yaw, foot, mat) {
    const right = foot === 'right', side = right ? 1 : -1, x = p.x + Math.cos(yaw) * 0.075 * side, z = p.z - Math.sin(yaw) * 0.075 * side, load = this.feet[right ? 'right' : 'left'];
    for (const q of this.D.sys.fx?.puddles?.list ?? []) {
      if (q.film || !(q.volume > 3e-6) || Math.abs(q.at.y - p.y) > 0.03 || Math.hypot(q.at.x - x, q.at.z - z) > q.r + 0.05) continue; const s = q.liquid.sigma, a = q.liquid.albedo, dyed = Math.max((s[0] + s[1] + s[2]) / 420, q.liquid.scatter) > 0.3;
      load.wet = 1; load.cell = !dyed ? 'foot_wet' : (a[0] + a[1] + a[2]) / 3 > 0.55 ? 'foot_pale' : 'foot_dark'; return 'in';
    }
    if (!(load.wet > 0) || !load.cell) return null; if (DRINKS_UP.has(mat)) { load.wet = 0; return null; }                          // a rug dries the sole
    const D = this.D, k = load.wet, at = new THREE.Vector3(x, p.y, z), ahead = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw)), put = (name) => { const d = D.decals.add(name, at, UP, ahead, 0.10, 0.135, right); return [d, d.set.at[d.i]]; }; load.wet = k < 0.2 ? 0 : k * 0.72;
    const thin = k < 0.5 || load.cell !== 'foot_wet', first = put(thin ? `${load.cell}2` : load.cell); if (load.cell !== 'foot_wet') return 'track';
    const later = (d, s) => D.after(s, () => D.decals.fade(d[0], d[1])); if (thin) later(first, 9 + 14 * k + 6 * D.rand()); else D.after(16 + 12 * D.rand(), () => { if (D.decals.fade(first[0], first[1])) later(put('foot_wet2'), 12 + 10 * D.rand()); }); return 'track';
  }
  /** A broom head moves with v (m/s) for dt: pushes what lies within r in front of it. Nothing gets lost: what leaves a patch goes on in the next one. */
  push(p, v, r, dt) {
    const sp = Math.hypot(v.x, v.z); if (sp < 0.05) return 0; const reach = Math.max(sp * dt, CELL * 1.01), ux = v.x / sp, uz = v.z / sp; let moved = 0;
    for (const q of [...this.patches]) {
      if (Math.abs(q.at.y - p.y) > 0.06 || Math.abs(p.x - q.at.x) > HALF + r || Math.abs(p.z - q.at.z) > HALF + r) continue; const { H } = q, [ci, cj] = q.index(p.x, p.z), k = Math.ceil(r / CELL), out = [], di = Math.round((ux * reach) / CELL), dj = Math.round((uz * reach) / CELL); let away = 0; if (!di && !dj) continue;
      for (let j = Math.max(0, cj - k); j <= Math.min(N - 1, cj + k); j++) for (let i = Math.max(0, ci - k); i <= Math.min(N - 1, ci + k); i++) { const c = j * N + i; if (!H[c]) continue; const a = (i - ci) * CELL, b = (j - cj) * CELL, along = a * ux + b * uz, across = Math.abs(-a * uz + b * ux); if (across > r || along < -0.03 || along > 0.035) continue; const m = H[c] < q.row.cover * 0.05 ? H[c] : H[c] * 0.86; H[c] -= m; out.push(i + di, j + dj, m); }
      for (let n = 0; n < out.length; n += 3) { const i = out[n], j = out[n + 1], m = out[n + 2]; moved += m * AREA; if (q.free(i, j)) H[j * N + i] += m; else away += m * AREA; }
      if (out.length) q.touch(ci - k - 3, cj - k - 3, ci + k + 3, cj + k + 3);
      if (away > 0) { const x = p.x + ux * (reach + 0.05), z = p.z + uz * (reach + 0.05); let next = this.patches.find((o) => o !== q && o.kind === q.kind && o.holds(x, z) && Math.abs(o.at.y - q.at.y) < 0.02); const edge = !q.holds(x, z) && this.D.phys.raycast(_v.set(x, q.at.y + 0.05, z), DOWN, 0.09, { filter: FIRM }); if (!next && edge && away > 2e-8) next = this.make(q.kind, new THREE.Vector3(p.x + ux * HALF * 0.8, q.at.y, p.z + uz * HALF * 0.8)); q.total -= away; if (next) { const [a, b] = next.index(x, z), w = 5; let n = 0; for (let j = b - w; j <= b + w; j++) for (let i = a - w; i <= a + w; i++) if (next.free(i, j)) n++; if (n) { for (let j = b - w; j <= b + w; j++) for (let i = a - w; i <= a + w; i++) if (next.free(i, j)) next.H[j * N + i] += away / (n * AREA); next.total += away; next.touch(a - w - 1, b - w - 1, a + w + 1, b + w + 1); } } else { const [a, b] = q.index(p.x, p.z), back = []; for (let j = b - 4; j <= b + 4; j++) for (let i = a - 4; i <= a + 4; i++) if (q.free(i, j)) back.push(j * N + i); if (back.length) { for (const c of back) H[c] += away / (back.length * AREA); q.total += away; } } }      // against a wall it stays where it is
    }
    return moved * 1000;
  }
  /** A cloth, a vacuum, a dustpan. Returns litres. */
  wipe(p, r, share = 0.7) { let v = 0; for (const q of this.patches) if (Math.abs(q.at.y - p.y) < 0.08 && Math.abs(p.x - q.at.x) < HALF + r && Math.abs(p.z - q.at.z) < HALF + r) v += q.take(p.x, p.z, r, share); for (const s of [...this.stains]) if (Math.hypot(s.at.x - p.x, s.at.z - p.z) < s.r + r * 0.5 && Math.abs(s.at.y - p.y) < 0.08) { if (!s.fabric || s.t < 0.3) s.power *= s.fabric ? 0.93 : 0.6; s.paint(); if (s.power < 0.06 && !s.fabric) { this.stains.splice(this.stains.indexOf(s), 1); s.dispose(); } } return v * 1000; }
  update(dt) {
    for (let i = this.patches.length - 1; i >= 0; i--) { const p = this.patches[i]; p.t += dt; if (p.total < 1e-9 && p.t > 3) { this.patches.splice(i, 1); p.dispose(); } }
    for (let i = this.stains.length - 1; i >= 0; i--) if (!this.stains[i].update(dt)) this.stains.splice(i, 1)[0].dispose();
    if (this.patches.length) for (let k = 0; k < this.patches.length; k++) { const p = this.patches[(this.turn + k) % this.patches.length]; if (p.box[2] >= 0) { p.paint(); this.turn = (this.turn + k + 1) % this.patches.length; break; } }     // one per picture
  }
  /** Coloured puddles on wood and stone leave a ring when they have dried. Called twice a second. */
  watch(list) { for (const p of list ?? []) { if (p.film) continue; const s = this.puddles.get(p); if (!s) { this.puddles.set(p, { r: p.r, v: p.volume, done: false }); continue; } if (p.volume > s.v) { s.v = p.volume; s.done = false; } s.r = Math.max(s.r, p.r); if (!s.done && p.age > 150 && p.volume < s.v * 0.12) { s.done = true; if (Math.max(...p.liquid.sigma) > 25 || p.liquid.scatter > 0.3) this.ring(p.at, s.r, p.liquid); } } }
  clear() { for (const p of this.patches) p.dispose(); for (const s of this.stains) s.dispose(); this.patches.length = this.stains.length = 0; this.feet.left.kind = this.feet.right.kind = null; this.feet.left.m3 = this.feet.right.m3 = this.feet.left.wet = this.feet.right.wet = 0; }
}
const UP = new THREE.Vector3(0, 1, 0);
const FIRM = (r) => r.kind === 'static' || r.kind === 'joint' || (r.kind === 'prop' && r.mass > 4 && !r.held);
