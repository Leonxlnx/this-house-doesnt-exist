// Soap bubbles: up to 40 thin films that drift with the air (fx.windAt: wind, drafts, somebody who walks past), sink slowly and are gone when they touch something or have dried.
// One mesh for all of them (instances), so one draw: far and near side of a film add up, their order is not to be seen. sys.fx.soap().blow({...}); nothing exists before the first call.
import * as THREE from 'three';
import { clamp, noise1, rng, worldMesh } from './util.js';
import { physical } from './short.js';

const MAX = 40, W = 14;                       // 0 pos, 3 speed of the breath that is left in it, 6 radius, 7 age, 8 life, 9 seed, 10 wobble, 11 pos at the last look for walls
const _p = new THREE.Vector3(), _w = new THREE.Vector3(), _d = new THREE.Vector3(), _q = new THREE.Vector3();
/** How fast it sinks, m/s: a film of 1 to 2 thousandths of a millimetre, so a bubble of 3 cm falls 12 cm in a second and a small one a little slower. */
const sinks = (r, s) => (0.05 + 4.2 * r) * (0.75 + 0.5 * s);

export class Bubbles {
  constructor(fx) {
    this.fx = fx; this.n = 0; this.d = new Float32Array(MAX * W); this.r = rng(77); this.turn = 0; this.made = 0;
    const s = new THREE.SphereGeometry(1, 24, 16), g = this.geometry = new THREE.InstancedBufferGeometry(); g.index = s.index; g.setAttribute('position', s.attributes.position); g.setAttribute('normal', s.attributes.normal);
    this.a = ['aP', 'aK'].map((k) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a; }); g.instanceCount = 0;
    // The film has the same air on both sides, so its two reflections cancel or add up by its thickness: 4 R0 sin2(2 pi n d cos / wavelength). It runs down, is thicker below and drifts in bands.
    this.material = physical('soap', {
      params: { color: 0x000000, roughness: 0.02, ior: 1.333, side: THREE.DoubleSide, depthWrite: false }, premultiplied: true, uniforms: { uTime: fx.time },
      vPars: 'attribute vec4 aP; attribute vec4 aK; varying vec3 vFxDir; varying vec2 vFxK;',
      vPos: 'transformed = aP.xyz + normal * ( aP.w * ( 1.0 + aK.y * ( 1.5 * normal.y * normal.y - 0.5 ) ) ); vFxDir = normal; vFxK = aK.xz;',
      fPars: 'uniform float uTime; varying vec3 vFxDir; varying vec2 vFxK;',
      fOut: `float fxNv = clamp( abs( dot( normal, normalize( vViewPosition ) ) ), 0.0, 1.0 ), fxIn = sqrt( 1.0 - ( 1.0 - fxNv * fxNv ) / 1.777 );
vec3 fxAt = normalize( vFxDir ); float fxT = uTime * 0.5 + vFxK.x * 40.0;
float fxThick = mix( 430.0, 210.0, vFxK.y ) - 150.0 * fxAt.y + 45.0 * sin( 5.0 * fxAt.y + 2.2 * sin( 2.0 * fxAt.x + fxT ) + 1.7 * sin( 2.6 * fxAt.z - 0.8 * fxT ) );
vec3 fxTint = 2.0 - 2.0 * cos( 12.566371 * 1.333 * max( fxThick, 20.0 ) * fxIn / vec3( 610.0, 545.0, 460.0 ) );
float fxEdge = pow( 1.0 - fxNv, 5.0 );
gl_FragColor = vec4( outgoingLight * mix( fxTint, vec3( 1.0 ), fxEdge ), 0.55 * fxEdge );`,
    });
    this.mesh = worldMesh(g, this.material, 6); this.mesh.frustumCulled = true; fx.root.add(this.mesh); fx.live.add(this);
  }
  /** One bubble. at: where it leaves the ring, dir: unit vector of the breath, speed m/s, radius m. */
  blow({ at, dir, speed = 1, radius = 0.014, life = null }) {
    const { d, r } = this; let i = this.n; if (i >= MAX) { i = 0; for (let k = 1; k < MAX; k++) if (d[k * W + 7] > d[i * W + 7]) i = k; } else this.n++; const k = i * W;
    d[k] = at.x; d[k + 1] = at.y; d[k + 2] = at.z; d[k + 3] = dir.x * speed; d[k + 4] = dir.y * speed; d[k + 5] = dir.z * speed; d[k + 6] = radius; d[k + 7] = 0; d[k + 8] = life ?? clamp(-Math.log(1 - r() * 0.98) * 7, 1.6, 24); d[k + 9] = r(); d[k + 10] = 0.16 + 0.1 * r(); d[k + 11] = at.x; d[k + 12] = at.y; d[k + 13] = at.z;
    this.made++; return i;
  }
  pop(i) { this.n--; if (i !== this.n) this.d.copyWithin(i * W, this.n * W, (this.n + 1) * W); }
  update(dt) {
    const { fx, d } = this; if (!this.n) { if (this.mesh.visible) { this.mesh.visible = false; this.geometry.instanceCount = 0; } return; }
    const t = fx.time.value, eye = fx.sys.camera?.position, slow = Math.exp(-dt / 0.8), turn = this.turn = (this.turn + 1) % 3; let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9;
    for (let i = this.n - 1; i >= 0; i--) {
      const k = i * W, r = d[k + 6], s = d[k + 9]; d[k + 7] += dt; if (d[k + 7] > d[k + 8]) { this.pop(i); continue; }
      _p.set(d[k], d[k + 1], d[k + 2]); fx.windAt(_p, _w.set(0, 0, 0)); const in01 = 1 - Math.exp(-d[k + 7] / 0.25);          // it takes a quarter of a second until the air around it has it
      d[k] += dt * (d[k + 3] + in01 * (_w.x + 0.07 * noise1(t * 0.8 + s * 50, 11))); d[k + 1] += dt * (d[k + 4] + in01 * (_w.y - sinks(r, s) + 0.05 * noise1(t * 0.6 + s * 50, 12))); d[k + 2] += dt * (d[k + 5] + in01 * (_w.z + 0.07 * noise1(t * 0.8 + s * 50, 13)));
      d[k + 3] *= slow; d[k + 4] *= slow; d[k + 5] *= slow; _p.set(d[k], d[k + 1], d[k + 2]);
      if (eye && _p.distanceToSquared(eye) < (r + 0.1) ** 2 && d[k + 7] > 0.4) { this.pop(i); continue; }          // on somebody's nose
      if (i % 3 === turn) { _q.set(d[k + 11], d[k + 12], d[k + 13]); const l = _d.subVectors(_p, _q).length(); if (l > 1e-4) { const h = fx.ray(_q, _d.divideScalar(l), l + r); if (h && d[k + 7] > 0.12) { this.pop(i); continue; } } d[k + 11] = _p.x; d[k + 12] = _p.y; d[k + 13] = _p.z; }
      if (_p.x < x0) x0 = _p.x; if (_p.x > x1) x1 = _p.x; if (_p.y < y0) y0 = _p.y; if (_p.y > y1) y1 = _p.y; if (_p.z < z0) z0 = _p.z; if (_p.z > z1) z1 = _p.z;
    }
    const n = this.n, [P, K] = this.a; this.geometry.instanceCount = n; this.mesh.visible = n > 0; if (!n) return;
    for (let i = 0; i < n; i++) {                                 // they shake when they leave the ring: about ten times a second for 3 cm, over after half a second
      const k = i * W, a = i * 4, age = d[k + 7]; P.array[a] = d[k]; P.array[a + 1] = d[k + 1]; P.array[a + 2] = d[k + 2]; P.array[a + 3] = d[k + 6] * Math.min(1, 0.6 + age * 6);
      K.array[a] = d[k + 9]; K.array[a + 1] = d[k + 10] * Math.exp(-age * 5) * Math.cos((age * 0.114) / Math.pow(d[k + 6], 1.5)) + 0.008 * Math.sin(age * 4 + d[k + 9] * 9); K.array[a + 2] = clamp(age / d[k + 8]);
    }
    for (const a of this.a) { a.clearUpdateRanges?.(); a.addUpdateRange?.(0, n * 4); a.needsUpdate = true; }
    this.mesh.boundingSphere.center.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); this.mesh.boundingSphere.radius = Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2 + 0.06;
  }
  dispose() { this.fx.live.delete(this); if (this.fx.films === this) this.fx.films = null; this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}
