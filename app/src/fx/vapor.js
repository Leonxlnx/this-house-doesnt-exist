// Steam, smoke and dust. They are lit by the sun (with its shadows), the lamps and the room, scatter light forward and never glow.
//   Plume: a ribbon that follows the way of the air. Its pattern is tied to the moment at which each part left the source, so it is carried
//          along, stretches and curls instead of scrolling. When the source moves (a mug in the hand) the trail stays behind.
//   Puffs: a pool of soft clouds for short events (dust of a broken plate, a burst of smoke).
import * as THREE from 'three';
import { Anchor, clamp, ease, lerp, noise1, noiseTexture, rng, worldMesh } from './util.js';
import { floating } from './shading.js';

const NODES = 12, ROWS = 26, HISTORY = 72;
const _v = new THREE.Vector3(), _w = new THREE.Vector3();

/** albedo: share of light that goes on, body: what it looks like where it is thick. g: how much it scatters forward. life: seconds until it has dissolved. */
const KINDS = {
  steam: { albedo: [0.96, 0.96, 0.96], g: 0.62, life: 1.3, speed: 0.18, spread: 0.030, density: 0.36, wisps: 0.8 },
  smoke: { albedo: [0.62, 0.65, 0.70], g: 0.35, life: 3.0, speed: 0.24, spread: 0.030, density: 1.1, wisps: 0.7 },
};

const PLUME_PARS = /* glsl */`
uniform vec4 uC[ ${NODES} ];      // middle of the plume, half width, from the source to the end
uniform vec4 uForm;               // layers, life in s, density, seed
uniform vec4 uLook;               // share of thin wisps, forward scattering, start fade (share of the length), 1 = thrown out by a spout
uniform float uTime;
varying vec4 vX;                  // across -1..1, age in s, age 0..1, layer
varying vec3 vSun, vLamp, vP;
`;
const PLUME_V = /* glsl */`
  float f = position.y * float( ${NODES - 1} ), i = min( floor( f ), float( ${NODES - 2} ) ); f -= i; int k = int( i );
  vec4 a = uC[ max( k - 1, 0 ) ], b = uC[ k ], c = uC[ k + 1 ], d = uC[ min( k + 2, ${NODES - 1} ) ];
  vec4 q = 0.5 * ( 2.0 * b + ( c - a ) * f + ( 2.0 * a - 5.0 * b + 4.0 * c - d ) * f * f + ( 3.0 * b - a - 3.0 * c + d ) * f * f * f );
  vec3 T = normalize( mix( c.xyz - a.xyz, d.xyz - b.xyz, f ) + vec3( 0.0, 1e-5, 0.0 ) ), v = normalize( cameraPosition - q.xyz );
  vec3 side = cross( T, v ); float sl = length( side );
  side = normalize( side + 0.05 * vec3( viewMatrix[ 0 ][ 0 ], viewMatrix[ 1 ][ 0 ], viewMatrix[ 2 ][ 0 ] ) );
  float layer = ( aI + 0.5 ) / uForm.x - 0.5;
  vec3 p = q.xyz + side * position.x * q.w * 1.25 + cross( side, T ) * layer * q.w * 1.1 * sl;
  vX = vec4( position.x * 1.25, position.y * uForm.y, position.y, aI ); vP = p;
  vSun = fxSun( p ); vLamp = fxLamps( p );
  vec4 mv = viewMatrix * vec4( p, 1.0 ); vViewPosition = -mv.xyz; gl_Position = projectionMatrix * mv;
`;
/** Light that vapour of this density sends to the eye. Shared by plume and puffs. */
const VAPOR_LIGHT = /* glsl */`
vec3 vaporLight( vec3 p, vec3 albedo, float g, vec3 sun, vec3 toSun, vec3 lamp ) {
  vec3 v = normalize( cameraPosition - p );
  fxPick( p );
  vec3 room = 0.5 * fxRoom( vec3( 0.0, 1.0, 0.0 ) ) + 0.5 * fxRoom( normalize( -v + vec3( 0.0, 0.2, 0.0 ) ) );       // from above, and what shines through from behind
  return albedo * ( room + sun * fxPhase( dot( -toSun, v ), g ) + lamp );
}
`;
const PLUME_F = /* glsl */`
  float x = vX.x, s = vX.z, m = uTime - vX.y, z = uForm.w + vX.w * 5.31;                     // m = when this part left the source
  float sw = s * ( 1.7 - 0.7 * s );                                                           // close to the source the air is still in order
  vec4 w1 = fxN( vec3( m * 1.25 + z, vX.y * 0.9 + z, z * 1.3 ) ), w2 = fxN( vec3( x * 1.0 + z, m * 2.1, vX.y * 0.9 + z ) );
  float X = x + ( w1.x * 0.70 + w2.x * 0.60 ) * sw, M = m + w2.y * 0.30 * sw;                  // the whole veil swings, then it curls
  M *= 1.0 + 2.5 * uLook.w;                                                                    // fast and turbulent: short billows
  vec4 n2 = fxN( vec3( X * 1.25 + z * 1.7, M * 1.7, vX.y * 0.7 + z ) ), n3 = fxN( vec3( X * 2.9 + n2.y * 0.9, M * 3.6 + z, vX.y * 1.0 ) );
  float q = n2.x + 0.16 * n3.x, fold = q > 0.0 ? exp( -q * q * 7.0 ) : exp( -q * q * 60.0 );  // a folded veil: a clear edge on one side, fading out on the other
  float soft = clamp( 0.5 + 0.8 * n2.y + 0.3 * n3.y, 0.0, 1.0 );
  float d = mix( soft, fold * ( 0.25 + 0.75 * soft ), uLook.x );
  d = max( d - 0.55 * s * clamp( 0.5 + n3.z, 0.0, 1.0 ), 0.0 );                                // it dissolves into holes, it does not just fade
  float across = exp( -X * X * 2.0 ) * smoothstep( 1.25, 0.75, abs( x ) );
  float tau = uForm.z * d * across * smoothstep( 0.0, uLook.z, s ) * pow( 1.0 - s, 1.2 + 1.8 * uLook.w ) * ( 0.7 + 0.6 * clamp( 0.5 + w1.w, 0.0, 1.0 ) ) / uForm.x;
  float a = 1.0 - exp( -tau );
  if ( a < 0.0015 ) discard;
  gl_FragColor = vec4( vaporLight( vP, uAlbedo, uLook.y, vSun, FX_SUN_DIR, vLamp ) * a, a );
`;

function ribbon(layers) {
  const pos = [], idx = [], g = new THREE.InstancedBufferGeometry();
  for (let i = 0; i <= ROWS; i++) for (const x of [-1, 0, 1]) pos.push(x, i / ROWS, 0);
  for (let i = 0; i < ROWS; i++) for (let j = 0; j < 2; j++) { const a = i * 3 + j; idx.push(a, a + 1, a + 3, a + 1, a + 4, a + 3); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  g.setAttribute('aI', new THREE.InstancedBufferAttribute(Float32Array.from({ length: layers }, (_, i) => i), 1)); g.instanceCount = layers;
  return g;
}

/**
 * at: node, point or function. size: radius of the source in metres (surface of the coffee). rate 0..1 and more: how dense. height: metres until it is gone.
 * dir: Blender axis or vector with jet: m/s, for a kettle spout. wisps 0..1: thin veils instead of a cloud. curl: metres by which a thin thread is thrown about at its end.
 */
export class Plume {
  constructor(fx, kind, { at, offset = null, size = 0.03, rate = 1, height = null, speed, density = 1, wisps, spread, dir = null, jet = 0, curl = 0, layers = null, wind = 1 } = {}) {
    const K = KINDS[kind] ?? KINDS.steam, big = clamp(size / 0.25); this.fx = fx; this.K = K; this.anchor = new Anchor(at, offset); this.size = size; this.goal = rate; this.shown = 0; this.speed = speed ?? K.speed * lerp(1, 1.6, big);
    this.life = height ? height / (this.speed * 1.25) : K.life * lerp(1, 2.2, big); this.spread = spread ?? K.spread * lerp(1, 2.4, big); this.density = density * K.density * (jet ? 1.5 : 1); this.jet = jet; this.curl = curl; this.dir = fx.direction(dir); this.windK = wind; this.seed = Math.random() * 50;
    const n = layers ?? (fx.sys.quality === 'low' ? 2 : 3); this.past = new Float32Array(HISTORY * 4); this.np = 0; this.head = 0; this.since = 1; this.drift = new THREE.Vector3(); this.way = new THREE.Vector3(0, 1, 0);
    const c = Array.from({ length: NODES }, () => new THREE.Vector4());
    this.u = { uC: { value: c }, uForm: { value: new THREE.Vector4(n, this.life, 0, this.seed) }, uLook: { value: new THREE.Vector4(wisps ?? (jet ? 0.35 : K.wisps * lerp(1, 0.45, big)), K.g, jet ? 0.10 : clamp(size / (this.speed * this.life), 0.03, 0.22), jet ? 1 : 0) }, uAlbedo: { value: new THREE.Vector3(...K.albedo) }, uTime: fx.time, uNoise3: { value: noiseTexture() } };
    this.geometry = ribbon(n);
    this.material = floating('plume', { uniforms: this.u, vPars: `attribute float aI;\n${PLUME_PARS}`, vertex: PLUME_V, fPars: `${PLUME_PARS}uniform vec3 uAlbedo;\n${VAPOR_LIGHT}`, fragment: PLUME_F });
    this.mesh = worldMesh(this.geometry, this.material, 7); fx.root.add(this.mesh); fx.live.add(this);
  }
  get rate() { return this.goal; }
  set rate(v) { this.goal = Math.max(0, +v || 0); }
  get level() { return this.goal; }
  set level(v) { this.rate = v; }
  /** Where the source was `age` seconds ago. */
  was(age, out) {
    const { past } = this, now = this.fx.time.value - age; let k = this.head, last = k;
    for (let i = 0; i < this.np; i++) { if (past[k * 4 + 3] <= now) { const a = k * 4, b = last * 4, span = past[b + 3] - past[a + 3], f = span > 1e-6 ? clamp((now - past[a + 3]) / span) : 0; return out.set(lerp(past[a], past[b], f), lerp(past[a + 1], past[b + 1], f), lerp(past[a + 2], past[b + 2], f)); } last = k; k = (k + HISTORY - 1) % HISTORY; }
    return out.fromArray(past, last * 4);
  }
  update(dt) {
    const a = this.anchor.update(dt), t = this.fx.time.value; this.shown = ease(this.shown, this.goal, dt, this.goal > this.shown ? 0.5 : 0.35);
    if (this.shown < 0.004) { this.mesh.visible = false; this.np = 0; return; }
    if ((this.since += dt) > this.life / (HISTORY - 8) || !this.np) { this.since = 0; this.head = (this.head + 1) % HISTORY; this.np = Math.min(this.np + 1, HISTORY); }
    const h = this.head * 4; this.past[h] = a.position.x; this.past[h + 1] = a.position.y; this.past[h + 2] = a.position.z; this.past[h + 3] = t;
    this.mesh.visible = this.fx.near(a.position, 12); if (!this.mesh.visible) return;
    this.drift.lerp(this.fx.windAt(a.position, _w).multiplyScalar(this.windK), clamp(dt * 1.5)); if (this.dir) this.way.copy(this.dir).applyQuaternion(a.quaternion);
    const c = this.u.uC.value, s = this.mesh.boundingSphere, w0 = this.size * 1.1; let far = 0;
    for (let k = 0; k < NODES; k++) {
      const f = k / (NODES - 1), age = f * this.life, m = t - age, o = this.was(age, _v), wander = (this.spread * 1.1 + this.size * 0.45) * f;
      o.y += this.speed * age * (0.75 + 0.5 * f); o.addScaledVector(this.drift, age * (0.25 + 0.75 * f));
      o.x += noise1(m * 0.8, this.seed) * wander + noise1(t * 0.5 + f * 1.3, this.seed + 3) * wander * 0.6; o.z += noise1(m * 0.7, this.seed + 7) * wander + noise1(t * 0.45 + f * 1.3, this.seed + 11) * wander * 0.6;
      if (this.curl) { const e = this.curl * f * f; o.x += noise1(m * 3.4, this.seed + 17) * e; o.z += noise1(m * 3.1, this.seed + 23) * e; }      // a thread of smoke is straight at first, then it breaks into curls
      const thrown = this.jet * 0.12 * (1 - Math.exp(-age / 0.12)); if (this.jet) o.addScaledVector(this.way, thrown);
      const neck = this.jet ? 1 : lerp(0.55, 1, Math.exp(-((f / 0.16) ** 2))); c[k].set(o.x, o.y, o.z, w0 * neck + this.spread * age + (this.jet ? 0.17 * (thrown + this.speed * age) : 0) + 0.0004);      // a jet widens by its own turbulence
    }
    s.center.set((c[0].x + c[NODES - 1].x) / 2, (c[0].y + c[NODES - 1].y) / 2, (c[0].z + c[NODES - 1].z) / 2); for (const q of c) far = Math.max(far, Math.hypot(q.x - s.center.x, q.y - s.center.y, q.z - s.center.z) + q.w * 1.7); s.radius = far;
    this.u.uForm.value.z = this.shown * this.density;
  }
  dispose() { this.fx.live.delete(this); this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}

// ------------------------------------------------------------------ clouds

const PUFF_PARS = 'varying vec4 vX; varying vec4 vK; varying vec3 vSun, vLamp, vP;\n';
const PUFF_V = /* glsl */`
  vec3 r = vec3( viewMatrix[ 0 ][ 0 ], viewMatrix[ 1 ][ 0 ], viewMatrix[ 2 ][ 0 ] ), u = vec3( viewMatrix[ 0 ][ 1 ], viewMatrix[ 1 ][ 1 ], viewMatrix[ 2 ][ 1 ] );
  float s = sin( aK.w ), c = cos( aK.w ); vec2 q = position.xy;
  vec3 p = aP.xyz + ( r * ( q.x * c - q.y * s ) + u * ( q.x * s + q.y * c ) ) * aP.w;
  vX = vec4( q, aK.xy ); vK = vec4( aK.z, aT.x, aP.w, aT.y ); vP = p; vSun = fxSun( p ); vLamp = fxLamps( p );
  vec4 mv = viewMatrix * vec4( p, 1.0 ); vViewPosition = -mv.xyz; gl_Position = projectionMatrix * mv;
`;
const PUFF_F = /* glsl */`
  float r = length( vX.xy ); if ( r > 1.0 ) discard;
  vec4 n = fxN( vec3( vX.xy * 1.3, vX.w * 9.0 + vK.y * 0.6 ) ), m = fxN( vec3( vX.xy * 3.1 + n.xy * 0.8, vX.w * 5.0 - vK.y * 0.5 ) );
  float d = clamp( 0.6 + 0.8 * n.z + 0.45 * m.x, 0.0, 1.4 ) * smoothstep( 1.0, 0.15, r + 0.25 * n.x ) * smoothstep( 1.0, 0.7, r ) * smoothstep( -0.05, 0.6, ( vP.y - vK.w ) / vK.z );
  float a = 1.0 - exp( -vX.z * d );
  if ( a < 0.0015 ) discard;
  gl_FragColor = vec4( vaporLight( vP, mix( vec3( 0.78, 0.74, 0.68 ), vec3( 0.95 ), vK.x ), 0.4, vSun, FX_SUN_DIR, vLamp ) * a, a );
`;
const PW = 14;       // 0 pos, 3 vel, 6 size, 7 growth, 8 density, 9 age, 10 life, 11 seed, 12 white, 13 height of the ground (it ends softly there)

export class Puffs {
  constructor(fx, max = 40) {
    this.fx = fx; this.max = max; this.n = 0; this.d = new Float32Array(max * PW); this.r = rng(31);
    const g = this.geometry = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    for (const [k, w] of [['aP', 4], ['aK', 4], ['aT', 2]]) { const a = new THREE.InstancedBufferAttribute(new Float32Array(max * w), w); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); } g.instanceCount = 0;
    this.material = floating('puffs', { uniforms: { uNoise3: { value: noiseTexture() } }, vPars: `attribute vec4 aP, aK; attribute vec2 aT;\n${PUFF_PARS}`, vertex: PUFF_V, fPars: PUFF_PARS + VAPOR_LIGHT, fragment: PUFF_F });
    this.mesh = worldMesh(g, this.material, 7); fx.root.add(this.mesh);
  }
  /** at: point, size: first radius m, density: optical depth, seconds: life, white: 0 dust .. 1 steam, count, speed m/s. */
  emit({ at, size = 0.05, density = 0.2, seconds = 1, white = 0, count = 3, speed = 0.25, rise = 0.05 }) {
    const p = this.fx.particles.at(at, _v), r = this.r, ground = this.fx.groundBelow(p, 1.5);
    for (let i = 0; i < count; i++) {
      const k = (this.n < this.max ? this.n++ : Math.floor(r() * this.max)) * PW, a = r() * 6.283, d = this.d;
      d[k] = p.x + Math.cos(a) * size * 0.4; d[k + 1] = p.y + size * 0.3 * r(); d[k + 2] = p.z + Math.sin(a) * size * 0.4; d[k + 3] = Math.cos(a) * speed * r(); d[k + 4] = rise + speed * 0.5 * r(); d[k + 5] = Math.sin(a) * speed * r();
      d[k + 6] = size * (0.7 + 0.6 * r()); d[k + 7] = size * 2.2; d[k + 8] = density * (0.6 + 0.8 * r()); d[k + 9] = 0; d[k + 10] = seconds * (0.7 + 0.6 * r()); d[k + 11] = r(); d[k + 12] = white; d[k + 13] = ground;
    }
  }
  update(dt) {
    const { d, geometry: g } = this;
    for (let i = this.n - 1; i >= 0; i--) {
      const k = i * PW; d[k + 9] += dt; if (d[k + 9] > d[k + 10]) { this.n--; if (i !== this.n) d.copyWithin(k, this.n * PW, (this.n + 1) * PW); continue; }
      const drag = Math.exp(-dt * 3); this.fx.windAt(_v.set(d[k], d[k + 1], d[k + 2]), _w); for (let j = 0; j < 3; j++) { d[k + 3 + j] = d[k + 3 + j] * drag + _w.getComponent(j) * (1 - drag); d[k + j] += d[k + 3 + j] * dt; }
    }
    this.mesh.visible = this.n > 0; g.instanceCount = this.n; if (!this.n) return;
    const P = g.attributes.aP, K = g.attributes.aK, T = g.attributes.aT, s = this.mesh.boundingSphere; s.center.set(d[0], d[1], d[2]); s.radius = 0;
    for (let i = 0; i < this.n; i++) {
      const k = i * PW, a = i * 4, x = d[k + 9] / d[k + 10], size = d[k + 6] + d[k + 7] * (1 - Math.exp(-d[k + 9] * 1.6)), thin = (d[k + 6] / size) ** 1.4;
      P.array[a] = d[k]; P.array[a + 1] = d[k + 1]; P.array[a + 2] = d[k + 2]; P.array[a + 3] = size; K.array[a] = d[k + 8] * thin * Math.min(1, d[k + 9] * 14) * (1 - x) ** 1.2; K.array[a + 1] = d[k + 11]; K.array[a + 2] = d[k + 12]; K.array[a + 3] = d[k + 11] * 6.28 + x * 0.6; T.array[i * 2] = d[k + 9]; T.array[i * 2 + 1] = d[k + 13];
      s.radius = Math.max(s.radius, Math.hypot(d[k] - s.center.x, d[k + 1] - s.center.y, d[k + 2] - s.center.z) + size * 1.5);
    }
    for (const a of [P, K, T]) { a.clearUpdateRanges(); a.addUpdateRange(0, this.n * a.itemSize); a.needsUpdate = true; }
  }
  dispose() { this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}
