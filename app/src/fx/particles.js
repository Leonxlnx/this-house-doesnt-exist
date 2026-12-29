// Small loose things that are simulated on the CPU: flying drops, crumbs, glass dust, sparks, embers.
import * as THREE from 'three';
import { G, GLSL_NOISE3, GLSL_WATER, UP, clamp, lerp, noiseTexture, play, rng, worldMesh } from './util.js';
import { physical, short, splinters } from './short.js';
import { glowMaterial } from './shading.js';
import { GLSL_BODY_OUT, GLSL_BODY_PARS } from './stream.js';

const _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _m = new THREE.Matrix4(), _e = new THREE.Vector3(), _t = new THREE.Vector3(), _u = new THREE.Vector3();
const SHUTTER = 1 / 220;

/** Any unit vector in a cone around n. */
function cone(n, spread, r, out) {
  const a = r() * Math.PI * 2, c = lerp(1, Math.cos(spread), r()), s = Math.sqrt(1 - c * c);
  _t.set(Math.abs(n.y) > 0.9 ? 1 : 0, Math.abs(n.y) > 0.9 ? 0 : 1, 0).cross(n).normalize(); _u.crossVectors(n, _t);
  return out.copy(n).multiplyScalar(c).addScaledVector(_t, Math.cos(a) * s).addScaledVector(_u, Math.sin(a) * s);
}

/** Pool with arrays of numbers; dead entries are replaced by the last one, so the first `n` are always the living ones. */
class Pool {
  constructor(max, stride) { this.max = max; this.w = stride; this.d = new Float32Array(max * stride); this.n = 0; this.oldest = 0; }
  add() { if (this.n < this.max) return this.n++ * this.w; this.oldest = (this.oldest + 1) % this.max; return this.oldest * this.w; }
  kill(i) { this.n--; if (i !== this.n) this.d.copyWithin(i * this.w, this.n * this.w, (this.n + 1) * this.w); }
  bounds(sphere, pad) {
    const { d, w, n } = this; let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9;
    for (let i = 0, k = 0; i < n; i++, k += w) {
      const x = d[k], y = d[k + 1], z = d[k + 2];
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z;
    }
    sphere.center.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); sphere.radius = Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2 + pad;
  }
}

// ------------------------------------------------------------------ drops of liquid

// 0 pos, 3 vel, 6 radius, 7 floor y, 8 rest time left (-1 flying), 9 rest seconds, 10 sigma, 13 scatter, 14 albedo, 17 index of the liquid
const DW = 18, HANG = 48;
export class Droplets {
  constructor(fx, max) {
    this.fx = fx; this.pool = new Pool(max, DW); this.r = rng(5); this.hung = new Float32Array(HANG * 4); this.hungOf = new Array(HANG).fill(null); this.nh = 0; max += HANG;
    const s = new THREE.SphereGeometry(1, 10, 7), g = this.geometry = new THREE.InstancedBufferGeometry();
    g.index = s.index; g.setAttribute('position', s.attributes.position); g.setAttribute('normal', s.attributes.normal);
    this.attrs = { aP: 4, aV: 4, aSg: 4, aAlb: 3 };
    this.sent = [];                                                   // the attributes with the part of them that is sent, the same objects in every picture
    for (const [k, w] of Object.entries(this.attrs)) { const a = new THREE.InstancedBufferAttribute(new Float32Array(max * w), w); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); this.sent.push({ a, w, range: { start: 0, count: 0 } }); }
    g.instanceCount = 0;
    this.material = physical('droplets', {
      params: { color: 0xffffff, roughness: 0.03, ior: 1.333 }, premultiplied: true,
      uniforms: { ...fx.grab.uniforms, uBg: { value: 0.25 }, uAer: { value: 0 }, uTime: fx.time, uNoise3: { value: noiseTexture() } },
      vPars: `attribute vec4 aP; attribute vec4 aV; attribute vec4 aSg; attribute vec3 aAlb;
varying vec3 vFxAxis; varying float vFxR; varying float vFxCover; varying vec3 vFxS; varying vec4 vFxSg; varying vec3 vFxAlb;`,
      vNormal: `float fxS = length( aV.xyz ); vec3 fxD = fxS > 1e-3 ? aV.xyz / fxS : vec3( 0.0, 1.0, 0.0 );
float fxStr = 1.0 + 0.5 * fxS * ${SHUTTER.toFixed(6)} / max( aP.w, 1e-5 ), fxAl = dot( normal, fxD ), fxFl = aV.w;
objectNormal = fxFl > 0.0 ? normalize( normal * vec3( 1.0, 2.6, 1.0 ) ) : normalize( normal + fxD * fxAl * ( 1.0 / fxStr - 1.0 ) );`,
      vPos: `vec3 fxO = fxFl > 0.0 ? normal * mix( vec3( 1.0 ), vec3( 1.42, 0.5, 1.42 ), fxFl ) : normal + fxD * fxAl * ( fxStr - 1.0 );
transformed = aP.xyz + fxO * aP.w;
vFxAxis = normalize( ( viewMatrix * vec4( fxD, 0.0 ) ).xyz ) * smoothstep( 1.4, 3.0, fxStr ) * step( fxFl, 0.0 );
vFxR = aP.w; vFxCover = clamp( 1.6 / fxStr, 0.3, 1.0 ); vFxS = vec3( 0.0 ); vFxSg = aSg; vFxAlb = aAlb;`,
      fPars: GLSL_NOISE3 + GLSL_WATER + GLSL_BODY_PARS.replace('uniform vec3 uSigma;', 'varying vec4 vFxSg; varying vec3 vFxAlb;').replace('uniform float uScatter;', '').replace(/\/\/.*$/gm, ''),
      fColor: 'diffuseColor.rgb = vFxAlb;',
      fOut: GLSL_BODY_OUT.replace(/uSigma/g, 'vFxSg.rgb').replace(/uScatter/g, 'vFxSg.a'),
    });
    this.mesh = worldMesh(g, this.material, 4); this.mesh.onBeforeRender = fx.grab.hook;
    fx.root.add(this.mesh);
  }
  /** floor: world height where it lands. rest: seconds it stays there as a flat bead (0 = gone, e.g. falls into water). */
  emit(x, y, z, vx, vy, vz, radius, { floor = -1e3, rest = 0, liquid = this.fx.LIQUIDS.water } = {}) {
    const { d } = this.pool, k = this.pool.add();
    d[k] = x; d[k + 1] = y; d[k + 2] = z; d[k + 3] = vx; d[k + 4] = vy; d[k + 5] = vz; d[k + 6] = radius; d[k + 7] = floor; d[k + 8] = -1; d[k + 9] = rest;
    d[k + 10] = liquid.sigma[0]; d[k + 11] = liquid.sigma[1]; d[k + 12] = liquid.sigma[2]; d[k + 13] = liquid.scatter;
    d[k + 14] = liquid.albedo[0]; d[k + 15] = liquid.albedo[1]; d[k + 16] = liquid.albedo[2]; d[k + 17] = this.fx.indexOf(liquid);
    return k;
  }
  /** A drop that hangs from an outlet or a lip in this frame. Call it again in every frame in which it is still there. */
  hang(x, y, z, radius, liquid) { if (this.nh < HANG) { const a = this.nh * 4; this.hung[a] = x; this.hung[a + 1] = y; this.hung[a + 2] = z; this.hung[a + 3] = radius; this.hungOf[this.nh++] = liquid; } }
  update(dt) {
    const { pool } = this, { d } = pool;
    for (let i = pool.n - 1; i >= 0; i--) {
      const k = i * DW;
      if (d[k + 8] >= 0) {                                            // lies on a surface and dries
        d[k + 8] -= dt; if (d[k + 8] < 1) d[k + 6] *= Math.exp(-dt * 2.2);
        if (d[k + 8] < 0) pool.kill(i);
        continue;
      }
      d[k + 4] -= G * dt;
      const drag = Math.exp(-dt * 0.0006 / Math.max(d[k + 6], 1e-4));
      d[k + 3] *= drag; d[k + 5] *= drag;
      d[k] += d[k + 3] * dt; d[k + 1] += d[k + 4] * dt; d[k + 2] += d[k + 5] * dt;
      if (d[k + 1] < d[k + 7]) {
        const v = -d[k + 4];
        this.fx.receive(_p.set(d[k], d[k + 7], d[k + 2]), (4 / 3) * Math.PI * d[k + 6] ** 3, v, this.fx.liquids[d[k + 17]], d[k + 6]);
        if (d[k + 9] > 0) { d[k + 1] = d[k + 7] + d[k + 6] * 0.18; d[k + 3] = d[k + 4] = d[k + 5] = 0; d[k + 8] = d[k + 9] * (0.6 + 0.8 * this.r()); } else pool.kill(i);
      }
    }
  }
  /** After all effects have run: writes the living drops and the hanging ones. */
  upload() {
    const n = this.pool.n + this.nh; this.mesh.visible = n > 0; if (!n) return;
    const { pool, geometry: g } = this, { d } = pool, P = g.attributes.aP.array, V = g.attributes.aV.array, S = g.attributes.aSg.array, A = g.attributes.aAlb.array;
    for (let i = 0; i < pool.n; i++) {
      const k = i * DW, a = i * 4, b = i * 3;
      P[a] = d[k]; P[a + 1] = d[k + 1]; P[a + 2] = d[k + 2]; P[a + 3] = d[k + 6];
      V[a] = d[k + 3]; V[a + 1] = d[k + 4]; V[a + 2] = d[k + 5]; V[a + 3] = d[k + 8] >= 0 ? 1 : 0;
      S[a] = d[k + 10]; S[a + 1] = d[k + 11]; S[a + 2] = d[k + 12]; S[a + 3] = d[k + 13];
      A[b] = d[k + 14]; A[b + 1] = d[k + 15]; A[b + 2] = d[k + 16];
    }
    const s = this.mesh.boundingSphere; if (pool.n) pool.bounds(s, 0.02);
    for (let j = 0, i = pool.n; j < this.nh; j++, i++) {
      const a = i * 4, b = i * 3, h = j * 4, l = this.hungOf[j];
      for (let c = 0; c < 4; c++) P[a + c] = this.hung[h + c]; V[a] = 0; V[a + 1] = -0.01; V[a + 2] = 0; V[a + 3] = 0;
      S[a] = l.sigma[0]; S[a + 1] = l.sigma[1]; S[a + 2] = l.sigma[2]; S[a + 3] = l.scatter; A[b] = l.albedo[0]; A[b + 1] = l.albedo[1]; A[b + 2] = l.albedo[2];
      _p.set(P[a], P[a + 1], P[a + 2]); if (i === 0) { s.center.copy(_p); s.radius = 0.02; } else s.radius = Math.max(s.radius, s.center.distanceTo(_p) + 0.02);
    }
    for (const s of this.sent) { s.range.start = 0; s.range.count = n * s.w; s.a.clearUpdateRanges(); s.a.updateRanges.push(s.range); s.a.needsUpdate = true; }
    g.instanceCount = n; this.nh = 0;
  }
  dispose() { this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}

// ------------------------------------------------------------------ solid chips

// 0 pos, 3 vel, 6 size, 7 floor, 8 life, 9 quat, 13 spin, 16 asleep, 17 restitution, 18 shrink
const CW = 19;
class Chips {
  constructor(fx, max, material, seed) {
    this.fx = fx; this.pool = new Pool(max, CW); this.r = rng(seed); this.dirty = false;
    const g = new THREE.IcosahedronGeometry(1, 0), p = g.attributes.position, r = rng(seed + 1), warp = new Map();
    for (let i = 0; i < p.count; i++) {                               // broken, not round
      const key = [p.getX(i), p.getY(i), p.getZ(i)].map((v) => v.toFixed(3)).join();
      if (!warp.has(key)) warp.set(key, 0.5 + 0.7 * r());
      const w = warp.get(key); p.setXYZ(i, p.getX(i) * w, p.getY(i) * w * 0.7, p.getZ(i) * w);
    }
    g.computeVertexNormals();
    this.mesh = material.userData.fxName === 'glassdust' ? splinters(g, material, max) : new THREE.InstancedMesh(g, material, max);
    this.mesh.count = 0; this.mesh.castShadow = false; this.mesh.receiveShadow = true; this.mesh.visible = false; this.mesh.userData.fx = true; this.mesh.raycast = () => {};
    this.mesh.boundingSphere = new THREE.Sphere(); this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.setColorAt(0, new THREE.Color(1, 1, 1));
    fx.root.add(this.mesh);
  }
  emit(p, v, size, floor, life, bounce, color) {
    const { d } = this.pool, k = this.pool.add(), r = this.r;
    d[k] = p.x; d[k + 1] = p.y; d[k + 2] = p.z; d[k + 3] = v.x; d[k + 4] = v.y; d[k + 5] = v.z; d[k + 6] = size; d[k + 7] = floor; d[k + 8] = life;
    _q.set(r() - 0.5, r() - 0.5, r() - 0.5, r() - 0.5).normalize(); d[k + 9] = _q.x; d[k + 10] = _q.y; d[k + 11] = _q.z; d[k + 12] = _q.w;
    for (let i = 13; i < 16; i++) d[k + i] = (r() - 0.5) * 50;
    d[k + 16] = 0; d[k + 17] = bounce; d[k + 18] = 1;
    this.mesh.setColorAt(k / CW, color); this.mesh.instanceColor.needsUpdate = true; this.dirty = true;
  }
  update(dt) {
    const { pool } = this, { d } = pool; let moved = this.dirty;
    for (let i = pool.n - 1; i >= 0; i--) {
      const k = i * CW; d[k + 8] -= dt;
      if (d[k + 8] < 1) {
        moved = true; d[k + 18] = Math.max(d[k + 8], 0);
        if (d[k + 8] <= 0) {
          const last = pool.n - 1, C = this.mesh.instanceColor.array; if (i !== last) { C.copyWithin(i * 3, last * 3, last * 3 + 3); this.mesh.instanceColor.needsUpdate = true; }
          pool.kill(i); continue;
        }
      }
      if (d[k + 16]) continue;
      moved = true;
      d[k + 4] -= G * dt;
      const drag = Math.exp(-dt * 0.0011 / Math.max(d[k + 6], 1e-4));      // a crumb of 1 mm is slowed by the air, a 3 mm chip hardly
      for (let j = 3; j < 6; j++) d[k + j] *= drag;
      for (let j = 0; j < 3; j++) d[k + j] += d[k + 3 + j] * dt;
      _e.set(d[k + 13], d[k + 14], d[k + 15]); const w = _e.length();
      if (w > 0.1) { _q.setFromAxisAngle(_e.divideScalar(w), w * dt).multiply(_quat(d, k + 9)); d[k + 9] = _q.x; d[k + 10] = _q.y; d[k + 11] = _q.z; d[k + 12] = _q.w; }
      const lie = d[k + 7] + d[k + 6] * 0.45;
      if (d[k + 1] < lie) {
        d[k + 1] = lie; d[k + 4] = Math.abs(d[k + 4]) * d[k + 17];
        d[k + 3] *= 0.6; d[k + 5] *= 0.6; for (let j = 13; j < 16; j++) d[k + j] *= 0.5;
        if (d[k + 4] < 0.12 && Math.hypot(d[k + 3], d[k + 5]) < 0.05) d[k + 16] = 1;
      }
    }
    this.dirty = false; this.mesh.visible = pool.n > 0; this.mesh.count = pool.n;
    if (!moved || !pool.n) return;
    for (let i = 0; i < pool.n; i++) { const k = i * CW; this.mesh.setMatrixAt(i, _m.compose(_p.set(d[k], d[k + 1], d[k + 2]), _quat(d, k + 9), _s.setScalar(d[k + 6] * d[k + 18]))); }
    this.mesh.instanceMatrix.needsUpdate = true; pool.bounds(this.mesh.boundingSphere, 0.02);
  }
  /** Takes away what lies within r of p (a cloth or a broom). Returns the number. */
  wipe(p, r) {
    const { pool } = this, { d } = pool; let n = 0;
    for (let i = 0; i < pool.n; i++) { const k = i * CW; if (d[k + 8] > 1 && Math.hypot(d[k] - p.x, d[k + 1] - p.y, d[k + 2] - p.z) < r) { d[k + 8] = 0.25; n++; } }
    return n;
  }
  dispose() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); this.mesh.dispose(); this.mesh.material.dispose(); }
}
const _q2 = new THREE.Quaternion();
const _quat = (d, k) => _q2.set(d[k], d[k + 1], d[k + 2], d[k + 3]);

// ------------------------------------------------------------------ sparks and embers

// 0 pos, 3 vel, 6 radius, 7 life left, 8 life, 9 floor, 10 heat (K / 1000), 11 kind: 0 spark (falls), 1 ember (rises)
const SW = 12;
class Sparks {
  constructor(fx, max) {
    this.fx = fx; this.pool = new Pool(max, SW); this.r = rng(9);
    const g = this.geometry = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    for (const n of ['aP', 'aV']) { const a = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(n, a); }
    g.instanceCount = 0;
    this.material = glowMaterial(fx, 'sparks', {}, /* glsl */`
attribute vec4 aP; attribute vec4 aV; varying vec2 vC; varying float vK, vHeat;
void main() {
  vec4 c = viewMatrix * vec4( aP.xyz, 1.0 ); vec3 v = ( viewMatrix * vec4( aV.xyz, 0.0 ) ).xyz * 0.008;
  float px = uPix * -c.z, r = max( aP.w, px * 0.75 );                      // never thinner than a pixel, only fainter
  float l = length( v.xy ); vec2 d = l > 1e-6 ? v.xy / l : vec2( 1.0, 0.0 );
  float h = 0.5 * l + r;
  c.xy += d * position.x * h + vec2( -d.y, d.x ) * position.y * r;
  vC = vec2( abs( position.x ) * h / r, position.y ); vK = ( aP.w * aP.w ) / ( r * r ) / ( 1.0 + 0.35 * l / r ); vHeat = aV.w; vC.x = max( vC.x - ( h / r - 1.0 ), 0.0 );
  gl_Position = projectionMatrix * c;
}`, /* glsl */`
varying vec2 vC; varying float vK, vHeat;
void main() {
  vec3 light = fxHot( vHeat * 1000.0 ) * exp( -2.2 * dot( vC, vC ) ) * vK;
  // @out
}`);
    this.mesh = worldMesh(g, this.material, 6); fx.root.add(this.mesh);
  }
  emit(p, v, radius, life, floor, heat, kind) {
    const { d } = this.pool, k = this.pool.add();
    d[k] = p.x; d[k + 1] = p.y; d[k + 2] = p.z; d[k + 3] = v.x; d[k + 4] = v.y; d[k + 5] = v.z; d[k + 6] = radius; d[k + 7] = d[k + 8] = life; d[k + 9] = floor; d[k + 10] = heat; d[k + 11] = kind;
  }
  update(dt) {
    const { pool, r } = this, { d } = pool;
    for (let i = pool.n - 1; i >= 0; i--) {
      const k = i * SW; d[k + 7] -= dt; if (d[k + 7] <= 0) { pool.kill(i); continue; }
      if (d[k + 11] < 0.5) {
        d[k + 4] -= G * dt; const f = Math.exp(-dt * 1.8); for (let j = 3; j < 6; j++) d[k + j] *= f;
      } else {                                                           // carried by the hot air, zigzagging
        d[k + 4] += (0.9 - d[k + 4]) * dt * 2; d[k + 3] += (r() - 0.5) * dt * 26; d[k + 5] += (r() - 0.5) * dt * 26;
        const f = Math.exp(-dt * 1.5); d[k + 3] *= f; d[k + 5] *= f;
      }
      for (let j = 0; j < 3; j++) d[k + j] += d[k + 3 + j] * dt;
      if (d[k + 11] < 0.5 && d[k + 1] < d[k + 9]) { d[k + 1] = d[k + 9]; d[k + 4] = Math.abs(d[k + 4]) * 0.35; d[k + 3] *= 0.7; d[k + 5] *= 0.7; }
    }
    this.mesh.visible = pool.n > 0; this.geometry.instanceCount = pool.n; if (!pool.n) return;
    const P = this.geometry.attributes.aP, V = this.geometry.attributes.aV;
    for (let i = 0; i < pool.n; i++) {
      const k = i * SW, a = i * 4, x = d[k + 7] / d[k + 8];
      P.array[a] = d[k]; P.array[a + 1] = d[k + 1]; P.array[a + 2] = d[k + 2]; P.array[a + 3] = d[k + 6];
      V.array[a] = d[k + 3]; V.array[a + 1] = d[k + 4]; V.array[a + 2] = d[k + 5]; V.array[a + 3] = d[k + 10] * (0.55 + 0.45 * Math.sqrt(x));
    }
    for (const a of [P, V]) { a.clearUpdateRanges(); a.addUpdateRange(0, pool.n * 4); a.needsUpdate = true; }
    pool.bounds(this.mesh.boundingSphere, 0.05);
  }
  dispose() { this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}

// ------------------------------------------------------------------ the public functions

const CRUMB = { ceramic: '#e9e6df', stone: '#bdb8ae', wood: '#a67c4e', plastic: '#d8d8d6', food_hard: '#c79a5e' };
const COUNT = { low: 0.4, medium: 0.7, best: 0.7, still: 1 };

export class Particles {
  constructor(fx) {
    this.fx = fx; this.r = rng(77);
    this.drops = new Droplets(fx, 520);
    this.crumb = new Chips(fx, 360, short('crumb', { params: { roughness: 0.92 } }) ?? new THREE.MeshStandardMaterial({ roughness: 0.92, flatShading: true, name: 'fx_crumb' }), 3);
    this.glass = new Chips(fx, 420, short('glassdust', { params: { roughness: 0.06, ior: 1.5, opacity: 0.55 } }) ?? new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.06, ior: 1.5, transparent: true, opacity: 0.55, flatShading: true, name: 'fx_glassdust' }), 11);
    this.glow = new Sparks(fx, 260);
  }
  at(v, out = new THREE.Vector3()) { return v?.isObject3D ? v.getWorldPosition(out) : Array.isArray(v) ? out.fromArray(v) : v ? out.set(v.x, v.y, v.z) : out.set(0, 0, 0); }
  many(n) { return Math.max(1, Math.round(n * (COUNT[this.fx.sys.quality] ?? 1))); }

  /**
   * Drops thrown up where liquid or an object hits. speed: impact speed m/s. strength 0..1 scales count and size.
   * floor: height where they land again (default: just below `at`). into: 'pool' = they vanish in the water, otherwise they stay as beads for `rest` seconds.
   */
  splash({ at, normal = UP, speed = 1.5, strength = 0.5, count, liquid, floor, rest = 14, into = 'dry', spread = 1.15 } = {}) {
    const p = this.at(at), n = this.many(count ?? 4 + strength * 18), r = this.r, fl = floor ?? p.y - 0.0005;
    const liq = this.fx.liquidOf(liquid);
    for (let i = 0; i < n; i++) {
      const k = r(), v = cone(normal, spread, r, _e).multiplyScalar(speed * (0.18 + 0.5 * k * k) * (0.6 + 0.6 * strength));
      const rad = lerp(0.00035, 0.0016, r() * r()) * (0.7 + 0.8 * strength);
      this.drops.emit(p.x + v.x * 0.004, p.y + 0.001, p.z + v.z * 0.004, v.x, v.y, v.z, rad, { floor: fl, rest: into === 'pool' ? 0 : rest, liquid: liq });
    }
  }
  /** Breadcrumbs, toast, chips of china. size in metres (mean diameter). They stay where they fall for `life` seconds. kind: physics material of the thing that broke. */
  crumbs({ at, count = 14, color, size = 0.0022, speed = 0.35, dir = UP, spread = 1.4, life = 90, floor, area = 0.01, kind, material } = {}) {
    if (kind === 'glass') { this.glassDust({ at, count: count * 4, speed: Math.max(speed, 1), dir, spread, size: size * 0.7, life, floor }); return; }
    color ??= material?.color?.isColor && !material.map ? material.color : CRUMB[kind] ?? '#b98a52';
    const p = this.at(at), r = this.r, c = new THREE.Color(), base = new THREE.Color(color), n = this.many(count), fl = floor ?? this.fx.groundBelow(p);
    for (let i = 0; i < n; i++) {
      const v = cone(dir, spread, r, _e).multiplyScalar(speed * (0.3 + 0.9 * r())), a = r() * 6.28, q = Math.sqrt(r()) * area;
      c.copy(base).multiplyScalar(0.7 + 0.5 * r());
      this.crumb.emit(_p.set(p.x + Math.cos(a) * q, p.y, p.z + Math.sin(a) * q), v, size * 0.5 * (0.35 + 1.3 * r() * r() + 0.2), fl, life * (0.7 + 0.6 * r()), 0.22, c);
    }
  }
  /** The fine splinters that fly when glass or china breaks. The big pieces are the physics module's job. */
  glassDust({ at, count = 60, speed = 1.6, dir = UP, spread = 1.5, size = 0.0016, color = '#eef4f2', life = 60, floor } = {}) {
    const p = this.at(at), r = this.r, c = new THREE.Color(), base = new THREE.Color(color), n = this.many(count), fl = floor ?? this.fx.groundBelow(p);
    for (let i = 0; i < n; i++) {
      const k = r(), v = cone(dir, spread, r, _e).multiplyScalar(speed * (0.15 + 1.1 * k * k));
      this.glass.emit(_p.copy(p).addScaledVector(v, 0.004), v, size * 0.5 * (0.25 + 1.7 * r() ** 3 + 0.15), fl, life * (0.7 + 0.6 * r()), 0.38, c.copy(base).multiplyScalar(0.75 + 0.25 * r()));
    }
    if (count >= 30) this.fx.puff({ at: p, size: 0.06, density: 0.12, seconds: 0.9 });
  }
  /** Grinder, short circuit, igniter. heat in kelvin. */
  sparks({ at, count = 24, speed = 3, dir = UP, spread = 0.7, heat = 2300, life = 0.5, radius = 0.00035, floor } = {}) {
    const p = this.at(at), r = this.r, n = this.many(count), fl = floor ?? this.fx.groundBelow(p);
    for (let i = 0; i < n; i++) this.glow.emit(p, cone(dir, spread, r, _e).multiplyScalar(speed * (0.35 + 0.8 * r())), radius * (0.6 + 0.8 * r()), life * (0.35 + 0.9 * r()), fl, (heat / 1000) * (0.85 + 0.25 * r()), 0);
  }
  /** One glowing flake that rises from a wood fire. */
  ember({ at, area = 0.1 }) {
    const p = this.at(at, _p), r = this.r;
    p.x += (r() - 0.5) * area * 2; p.z += (r() - 0.5) * area;
    this.glow.emit(p, _e.set((r() - 0.5) * 0.5, 0.5 + 0.8 * r(), (r() - 0.5) * 0.4), 0.0004 + 0.0004 * r(), 0.6 + 1.4 * r(), -1e3, 1.35 + 0.3 * r(), 1);
  }
  /** Takes crumbs, splinters and drops away around a point (wiping, sweeping). */
  wipe(p, radius = 0.06) {
    const w = this.at(p, new THREE.Vector3()); let n = this.crumb.wipe(w, radius) + this.glass.wipe(w, radius);
    const { pool } = this.drops, { d } = pool;
    for (let i = 0; i < pool.n; i++) { const k = i * DW; if (d[k + 8] > 0.3 && Math.hypot(d[k] - w.x, d[k + 1] - w.y, d[k + 2] - w.z) < radius) { d[k + 8] = 0.2; n++; } }
    return n;
  }
  update(dt) {
    const h = clamp(dt, 0, 1 / 30);
    this.drops.update(h); this.crumb.update(h); this.glass.update(h); this.glow.update(h);
  }
  dispose() { this.drops.dispose(); this.crumb.dispose(); this.glass.dispose(); this.glow.dispose(); }
}
