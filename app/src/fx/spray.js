// Many thin jets that break into drops: shower head, garden sprinkler. The vertex shader places every drop from its number and the time,
// the CPU only finds out (a few rays per frame) how long each jet falls before it meets something.
import * as THREE from 'three';
import { Anchor, G, Loop, TAU, clamp, ease, lerp, noiseTexture, rng, worldMesh } from './util.js';
import { floating } from './shading.js';

const MAX_JETS = 96, GOLDEN = 2.39996323, SPLASH = 0.17, SHUTTER = 1 / 220;
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _d = new THREE.Vector3(), _p = new THREE.Vector3(), _v = new THREE.Vector3(), _u = new THREE.Vector3(), _w = new THREE.Vector3();

const PARS = /* glsl */`
uniform vec3 uP, uD, uU, uW;      // head, axis, the two directions across
uniform vec4 uJet;                // jets, drops per jet, seconds of a cycle, speed m/s
uniform vec4 uHead;               // radius of the head, how far the jets spread (tan), drop radius, drag 1/s
uniform vec4 uGate;               // time of opening, time of closing, mode (0 rose, 1 turning arms, 2 swinging bar), turn (rad/s)
uniform vec4 uFall[ ${MAX_JETS / 4} ];
uniform float uTime, uPix;
varying vec3 vP, vSun, vLamp; varying vec4 vX;       // across, along, cover, 0
varying vec3 vSide;
float fxH( float n ) { return fract( sin( n * 12.9898 + 4.1 ) * 43758.5453 ); }
`;
const VERTEX = /* glsl */`
  float jet = mod( aI, uJet.x ), slot = floor( aI / uJet.x ), h0 = fxH( aI ), c = uTime / uJet.z + ( slot + h0 * 0.9 ) / uJet.y + fxH( jet + 0.5 );
  float cycle = floor( c ), age = ( c - cycle ) * uJet.z, born = uTime - age, h1 = fxH( aI + cycle * 1.37 ), h2 = fxH( aI * 1.7 + cycle * 2.11 ), h3 = fxH( aI * 2.3 + cycle * 0.77 );
  float fall = uFall[ int( jet ) / 4 ][ int( jet ) % 4 ], big = uHead.z * ( 0.72 + 0.55 * h3 );
  float live = step( uGate.x, born ) * step( born, uGate.y );
  vec3 o, v;
  if ( uGate.z < 0.5 ) {                                          // rose: sunflower pattern
    float r = sqrt( ( jet + 0.5 ) / uJet.x ), a = jet * ${GOLDEN};
    vec3 e = uU * cos( a ) + uW * sin( a );
    o = uP + e * r * uHead.x; v = normalize( uD + e * r * uHead.y + ( uU * ( h1 - 0.5 ) + uW * ( h2 - 0.5 ) ) * 0.022 ) * uJet.w * ( 0.97 + 0.06 * h2 );
  } else if ( uGate.z < 1.5 ) {                                   // arms turn, the water leaves them backwards in a spiral
    float a = jet / uJet.x * ${TAU} + uGate.w * born; vec3 e = uU * cos( a ) + uW * sin( a ), t = uW * cos( a ) - uU * sin( a );
    float el = uHead.y * ( 0.55 + 0.75 * h1 );
    o = uP + e * uHead.x; v = normalize( e - t * 0.25 - uD * el ) * uJet.w * ( 0.62 + 0.42 * h2 );
  } else {                                                        // bar with a fan of jets, swinging from side to side
    float s = 0.95 * sin( uGate.w * born ), k = ( jet + 0.5 ) / uJet.x - 0.5; vec3 up = normalize( -uD * cos( s ) + uW * sin( s ) );
    o = uP + uU * k * 2.0 * uHead.x; v = normalize( up + uU * k * uHead.y + vec3( h1 - 0.5, h2 - 0.5, h3 - 0.5 ) * 0.03 ) * uJet.w * ( 0.92 + 0.12 * h2 );
  }
  float k = uHead.w, t = min( age, fall ), e = exp( -k * t ); vec3 end = vec3( 0.0, -${G} / k, 0.0 );
  vec3 p = o + end * t + ( v - end ) * ( 1.0 - e ) / k, vel = end + ( v - end ) * e;
  float cover = live, stretch = 1.0;
  if ( age > fall ) {                                             // the drop bursts: a few small ones hop away
    float s = age - fall, a = h1 * ${TAU}; vec3 q = vec3( cos( a ), 0.0, sin( a ) ) * ( 0.25 + 0.75 * h2 ) + vec3( 0.0, 0.5 + 0.9 * h3, 0.0 );
    q *= 0.10 * length( vel ); p += q * s + vec3( 0.0, -${G / 2} * s * s, 0.0 ); vel = q - vec3( 0.0, ${G} * s, 0.0 ); big *= 0.42; cover *= step( s, ${SPLASH} ) * step( 0.35, h0 ) * smoothstep( ${SPLASH}, ${SPLASH * 0.6}, s );
  } else stretch = mix( 6.0, 1.0, smoothstep( 0.0, uGate.z < 0.5 ? 0.09 : 0.30, age ) );      // still a thread close to the head
  vec4 mv = viewMatrix * vec4( p, 1.0 ); vec3 T = ( viewMatrix * vec4( vel, 0.0 ) ).xyz; float sp = max( length( T ), 1e-3 ); T /= sp;
  vec3 V = normalize( -mv.xyz ), S = cross( T, V ); float sl = length( S ); S = sl > 1e-3 ? S / sl : vec3( 1.0, 0.0, 0.0 ); T = normalize( cross( V, S ) );
  float px = uPix * -mv.z, r = max( big, px * 0.62 ), half_ = big + 0.5 * sp * ${SHUTTER.toFixed(6)} * stretch * sl;
  cover *= big / r * clamp( 2.6 * big / half_ + 0.16, 0.0, 1.0 );
  mv.xyz += ( S * position.x * r + T * position.y * max( half_, r ) ) * step( 1e-3, cover );
  vX = vec4( position.x, position.y, cover, 0.0 ); vP = p; vSide = S; vSun = fxSun( p ); vLamp = fxLamps( p );
  vViewPosition = -mv.xyz; gl_Position = projectionMatrix * mv;
`;
const FRAGMENT = /* glsl */`
  float x = vX.x, end = 1.0 - smoothstep( 0.55, 1.0, abs( vX.y ) ), round_ = sqrt( max( 1.0 - x * x, 0.0 ) );
  float a = vX.z * end * smoothstep( 0.0, 0.35, round_ ); if ( a < 0.004 ) discard;
  vec3 v = normalize( cameraPosition - vP ), s = transformDirectionByInverseViewMatrix( vSide, viewMatrix );
  // a drop is a strong lens: its left side shows what is far to the right, its middle what is behind it
  fxPick( vP ); float bend = 1.5 * x * ( 0.45 + 0.55 * x * x ); vec3 through = normalize( -v - s * bend * 1.6 ), n = normalize( s * x + v * round_ );
  float F = 0.02 + 0.98 * pow( 1.0 - round_, 5.0 );
  vec3 c = fxMirror( through ) * ( 1.0 - F ) * 0.96 + fxMirror( reflect( -v, n ) ) * F;
  c += vSun * ( fxPhase( dot( -FX_SUN_DIR, v ), 0.78 ) * 1.6 + 0.09 ) + vLamp;
  gl_FragColor = vec4( min( c, vec3( 60.0 ) ) * a, a );
`;

/**
 * from: node or point, `dir`: Blender axis of the node or vector (default straight down for a rose, ground plane for a sprinkler).
 * mode 'rose' | 'spin' | 'swing'. jets, radius of the head (m), spread (tan of the angle of the outermost jet), speed at full flow (m/s),
 * drop radius (m), max: litres per second at level 1. hot 0..1: steam. until: world height where it ends if no ray meets anything.
 */
export class Spray {
  constructor(fx, { from, offset = null, dir = null, mode = 'rose', jets = 64, radius = 0.05, spread = 0.16, speed = 3.6, drop = 0.0010, drag = 0.55, turn = 5, max = 0.13, level = 0, until = null, life = 1.0, density = 1, hot = 0, liquid = 'water', sound = ['shower', 'rain'] } = {}) {
    this.fx = fx; this.anchor = new Anchor(from, offset); this.dir = fx.direction(dir); this.mode = ['rose', 'spin', 'swing'].indexOf(mode); this.jets = Math.min(jets, MAX_JETS); this.radius = radius; this.spread = spread; this.speed = speed; this.drag = drag; this.turn = turn; this.max = max; this.until = until; this.life = life;
    this.goal = clamp(level); this.shown = 0; this.hot = hot; this.liquid = fx.liquidOf(liquid); this.r = rng(23); this.next = 0; this.plume = null; this.fall = new Float32Array(MAX_JETS).fill(life); this.hits = Array.from({ length: this.jets }, () => ({ point: new THREE.Vector3(), receiver: null, normal: new THREE.Vector3(0, 1, 0), hit: false }));
    const K = Math.max(4, Math.round((mode === 'rose' ? 72 : 2400 / this.jets) * density * ({ low: 0.35, medium: 0.6, best: 0.6, still: 1 }[fx.sys.quality] ?? 1))), n = this.jets * K, falls = Array.from({ length: MAX_JETS / 4 }, () => new THREE.Vector4());
    this.u = { uP: { value: new THREE.Vector3() }, uD: { value: new THREE.Vector3(0, -1, 0) }, uU: { value: new THREE.Vector3(1, 0, 0) }, uW: { value: new THREE.Vector3(0, 0, 1) }, uJet: { value: new THREE.Vector4(this.jets, K, life + SPLASH, speed) }, uHead: { value: new THREE.Vector4(radius, spread, drop, drag) }, uGate: { value: new THREE.Vector4(1e9, 1e9, this.mode, turn) }, uFall: { value: falls }, uTime: fx.time, uPix: fx.pixel, uNoise3: { value: noiseTexture() } };
    const g = this.geometry = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('aI', new THREE.InstancedBufferAttribute(Float32Array.from({ length: n }, (_, i) => i), 1)); g.instanceCount = n;
    this.material = floating('spray', { uniforms: this.u, vPars: `attribute float aI;\n${PARS}`, vertex: VERTEX, fPars: PARS, fragment: FRAGMENT });
    this.mesh = worldMesh(g, this.material, 4); fx.root.add(this.mesh); fx.live.add(this); this.at = new THREE.Vector3(); this.voice = sound ? new Loop(fx.sys, sound, this.at) : null;
  }
  /** Share of the full flow, 0..1. */
  get level() { return this.goal; }
  set level(v) { this.goal = clamp(+v || 0); }
  /** Litres per second. */
  get flow() { return this.goal * this.max; }
  set flow(v) { this.level = (+v || 0) / this.max; }
  stop() { this.goal = 0; }
  frame() {
    const a = this.anchor, { uP, uD, uU, uW } = this.u; uP.value.copy(a.position); if (this.dir) uD.value.copy(this.dir).applyQuaternion(a.quaternion).normalize(); else uD.value.set(0, -1, 0);
    _a.set(1, 0, 0).applyQuaternion(a.quaternion); if (Math.abs(_a.dot(uD.value)) > 0.95) _a.set(0, 0, 1).applyQuaternion(a.quaternion); uW.value.crossVectors(uD.value, _a).normalize(); uU.value.crossVectors(uW.value, uD.value).normalize();
  }
  /** Start and velocity of a jet at a time, the twin of the shader without its small random part. */
  jet(i, born, o, v) {
    const { uP, uD, uU, uW } = this.u, s = this.u.uJet.value.w;
    if (this.mode === 0) { const r = Math.sqrt((i + 0.5) / this.jets), a = i * GOLDEN; _u.copy(uU.value).multiplyScalar(Math.cos(a)).addScaledVector(uW.value, Math.sin(a)); o.copy(uP.value).addScaledVector(_u, r * this.radius); v.copy(uD.value).addScaledVector(_u, r * this.spread).normalize().multiplyScalar(s); return; }
    if (this.mode === 1) { const a = (i / this.jets) * TAU + this.turn * born; _u.copy(uU.value).multiplyScalar(Math.cos(a)).addScaledVector(uW.value, Math.sin(a)); o.copy(uP.value).addScaledVector(_u, this.radius); _w.copy(uW.value).multiplyScalar(Math.cos(a)).addScaledVector(uU.value, -Math.sin(a)); v.copy(_u).addScaledVector(_w, -0.25).addScaledVector(uD.value, -this.spread * 0.92).normalize().multiplyScalar(s * 0.83); return; }
    const a = 0.95 * Math.sin(this.turn * born), k = (i + 0.5) / this.jets - 0.5; o.copy(uP.value).addScaledVector(uU.value, k * 2 * this.radius); v.copy(uD.value).multiplyScalar(-Math.cos(a)).addScaledVector(uW.value, Math.sin(a)).normalize().addScaledVector(uU.value, k * this.spread).normalize().multiplyScalar(s * 0.98);
  }
  /** How long jet i flies: water surfaces, solid things, or the given height. */
  probe(i) {
    const k = this.drag, t = this.fx.time.value, h = this.hits[i], end = -G / k; this.jet(i, t, _p, _v); const at = (s, out) => { const e = (1 - Math.exp(-k * s)) / k; return out.set(_p.x + _v.x * e, _p.y + end * s + (_v.y - end) * e, _p.z + _v.z * e); };
    const steps = this.mode ? 9 : 5; let from = _a.copy(_p), s0 = 0; h.receiver = null; h.hit = false;
    for (let j = 1; j <= steps; j++) {
      const s1 = (this.life * j) / steps, to = at(s1, _b); let f = 2; if (this.until != null && to.y < this.until) { f = (from.y - this.until) / Math.max(from.y - to.y, 1e-5); h.normal.set(0, 1, 0); }
      for (const r of this.fx.receivers) { const y = r.surfaceY; if (from.y > y && to.y <= y) { const q = (from.y - y) / (from.y - to.y); if (q < f && r.catches(_d.lerpVectors(from, to, q))) { f = q; h.receiver = r; h.normal.set(0, 1, 0); } } }
      _d.subVectors(to, from); const len = _d.length(), hit = len > 1e-5 ? this.fx.ray(from, _d, len, this.anchor.node) : null; if (hit && hit.distance / len < f - 1e-4 && !(h.receiver && h.receiver.node === hit.node)) { f = hit.distance / len; h.receiver = null; h.normal.copy(hit.normal); }
      if (f <= 1) { h.hit = true; h.point.lerpVectors(from, to, f); this.fall[i] = lerp(s0, s1, f); break; } from.copy(to); s0 = s1;
    }
    if (!h.hit) { this.fall[i] = this.life; at(this.life, h.point); } this.u.uFall.value[i >> 2].setComponent(i & 3, this.fall[i]);
  }
  update(dt) {
    const t = this.fx.time.value, gate = this.u.uGate.value; if (this.goal > 0 && gate.y < 1e8) { gate.x = t; gate.y = 1e9; this.first = true; } else if (this.goal > 0 && gate.x > 1e8) { gate.x = t; this.first = true; }
    if (this.goal <= 0 && gate.x < 1e8 && gate.y > 1e8) gate.y = t; const flying = gate.x < 1e8 && (this.goal > 0 || t < gate.y + this.life + SPLASH);
    if (this.plume) this.plume.rate = this.goal > 0 ? this.hot * this.shown * 1.4 : 0; if (!flying) { this.mesh.visible = false; this.voice?.set(0); this.shown = 0; return; }
    const a = this.anchor.update(dt); this.frame(); this.shown = this.goal > 0 ? (this.first ? this.goal : ease(this.shown, this.goal, dt, 0.18)) : this.shown; this.u.uJet.value.w = this.speed * (0.22 + 0.78 * this.shown ** 0.8);
    if (this.first) { for (let i = 0; i < this.jets; i++) this.probe(i); this.first = false; } else for (let i = 0; i < 2; i++) { this.probe(this.next); this.next = (this.next + 1) % this.jets; }
    this.mesh.visible = this.fx.near(a.position, this.mode ? 60 : 12); const s = this.mesh.boundingSphere; s.center.copy(a.position); s.radius = 0; this.at.set(0, 0, 0); let lands = 0;
    for (const h of this.hits) { s.radius = Math.max(s.radius, s.center.distanceTo(h.point) + 0.1); if (h.hit) { this.at.add(h.point); lands++; } } if (lands) this.at.divideScalar(lands); else this.at.copy(a.position);
    this.voice?.set(clamp(0.12 + 0.6 * this.shown), lerp(1.1, 0.95, this.shown));
    if (this.goal > 0) {                                           // the water arrives: a few of the jets per frame stand for all
      const vol = (this.shown * this.max * dt) / 1000; for (let i = 0; i < 3; i++) { const h = this.hits[Math.floor(this.r() * this.jets)]; if (h.receiver) h.receiver.accept(vol / 3, h.point, 4, this.liquid, 0.0013, false); }
      if (this.hot > 0.02 && !this.plume) { this.plume = this.fx.steam({ at: (o) => o.copy(this.at), size: 0.28, height: 1.5, rate: 0, density: 0.55 }); }
    }
  }
  dispose() { this.fx.live.delete(this); this.voice?.stop(); this.plume?.dispose(); this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}
