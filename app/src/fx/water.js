// Running water: the tap (stream, dripping, the last drops after closing) and what it leaves on flat surfaces (puddles, the smooth
// round film under a stream). Volumes are in litres at the outside and m3 inside, flow is litres per second.
import * as THREE from 'three';
import { Anchor, G, GLSL_NOISE3, GLSL_WATER, Loop, RHO, SIGMA, UP, clamp, ease, lerp, noiseTexture, worldMesh } from './util.js';
import { physical } from './short.js';
import { Stream } from './stream.js';

const _p = new THREE.Vector3(), _v = new THREE.Vector3(), _w = new THREE.Vector3();

// ------------------------------------------------------------------ tap

/**
 * from: node or point where the water leaves, straight down unless `dir` (Blender axis of the node, or vector) is given. radius: of the outlet, metres.
 * flow: litres per second (a kitchen tap gives 0.10 to 0.14, a trickle 0.01). `flow` can be changed at any time, 0 closes: the last water drips out.
 * until: nothing or 'sink' = whatever it meets, 'floor' = ignores vessels, number = world height. air 0..1: aerator, white and soft. rough 0..1: disturbed.
 * onHit({point, node, receiver, speed, litres}) about 20 times a second while water lands. hot 0..1: steam rises where it lands.
 */
export class Tap {
  constructor(fx, { from, offset = null, dir = null, radius = 0.006, flow = 0, until = 'sink', onHit = null, liquid = 'water', air = 0.06, rough = null, hot = 0, sound = true, slack = 0.0007, max = 4 } = {}) {
    this.fx = fx; this.anchor = new Anchor(from, offset); this.dir = fx.direction(dir); this.radius = radius; this.goal = Math.max(0, +flow || 0); this.q = 0; this.until = until; this.onHit = onHit; this.liquid = fx.liquidOf(liquid); this.max = max;
    this.air = air; this.rough = rough; this.hot = hot; this.rest = 0; this.slack = slack / 1000; this.hang = 0; this.target = null; this.traceT = 0; this.hitT = 0; this.hitLitres = 0; this.splashT = 0; this.at = new THREE.Vector3(); this.plume = null;
    this.stream = new Stream(fx, this.liquid); this.stream.background = 0.3; this.voice = sound ? new Loop(fx.sys, ['water_stream', 'faucet', 'water'], this.at) : null; this.pipe = sound ? new Loop(fx.sys, ['water_pipe'], this.anchor.position) : null;
    fx.live.add(this);
  }
  get flow() { return this.goal; }
  set flow(v) { this.goal = Math.max(0, +v || 0); }
  get level() { return this.goal; }
  set level(v) { this.flow = v; }
  get running() { return this.stream.on; }
  setLiquid(l) { this.liquid = this.fx.liquidOf(l); this.stream.liquid = this.liquid; }
  /** Closes it; the handle can be used again. */
  stop() { this.goal = 0; }
  update(dt) {
    this.q = ease(this.q, this.goal, dt, this.goal > this.q ? 0.10 : 0.05); if (this.goal <= 0 && this.q < 2e-4) this.q = 0;
    const s = this.stream; if (this.q <= 0 && this.rest < 1e-9 && !s.on && s.q <= 0) { if (s.tube.visible || s.drops.visible) s.update(dt, false); this.voice?.set(0); this.pipe?.set(0); if (this.plume) this.plume.rate = 0; return; }
    const a = this.anchor.update(dt); if (this.goal > 0) this.rest = Math.min(this.slack, this.rest + this.q * 1e-3 * dt * 0.2);
    let Q = this.q / 1000; if (this.goal <= 0) { const r = this.rest * (1 - Math.exp(-dt / 2.4)); this.rest -= r; Q += r / dt; if (this.rest < 4e-9) this.rest = 0; }
    // below this flow surface tension wins: the water gathers at the rim and falls in drops
    const crawl = 2.4e-6 * clamp(this.radius / 0.006, 0.4, 2), jet = s.on ? Q > crawl * 0.7 : Q > crawl; if (this.dir) _v.copy(this.dir).applyQuaternion(a.quaternion); else _v.set(0, -1, 0); const down = _v;
    if (jet) {
      const full = Q / (Math.PI * this.radius ** 2), v = Math.max(full, 0.32); _w.copy(down).multiplyScalar(v).add(a.velocity); this.aim(dt, a.position, _w);
      s.shape(a.position, _w, Q, this.target.t, { eps: lerp(0.004, 0.010, clamp(Q / 2e-4)), rough: this.rough ?? lerp(0.10, 0.65, clamp(Q / 2.2e-4)), flare: this.target.receiver ? 0.7 : 1, outlet: this.radius }); s.air = this.air * clamp(Q / 6e-5);
      this.hang = 0;
    } else if (Q > 0) this.drip(dt, Q, a);
    s.update(dt, jet); const lands = s.landed && s.q > 0; this.land(dt, lands); this.pipe?.set(jet ? clamp(0.05 + Q * 1800) : 0, lerp(1.25, 0.95, clamp(Q / 1.5e-4)));
  }
  aim(dt, p, v) { this.traceT -= dt; if (this.traceT <= 0 || !this.target) { this.traceT = 0.05; this.target = this.fx.trace(p, v, { exclude: this.anchor.node, until: this.until, max: this.max }); } else this.target.t = this.fx.fallTime(p, v, this.target.point.y) || this.target.t; }
  land(dt, lands) {
    const s = this.stream, t = this.target; if (!lands || !t) { this.voice?.set(0); if (this.plume) this.plume.rate = 0; return; }
    const speed = Math.hypot(s.v0.x, s.v0.y - G * s.tEnd, s.v0.z), vol = s.q * dt; this.at.copy(t.point); this.fx.land(vol, t.point, speed, this.liquid, s.r0 * Math.sqrt(s.speed0 / Math.max(speed, 0.01)), t, dt, this);
    const depth = t.receiver ? t.receiver.height ?? 0.05 : 0; this.voice?.set(clamp(0.10 + 0.75 * Math.sqrt(s.q / 1.6e-4) * clamp(speed / 2.2)), lerp(1.18, 0.86, clamp(depth / 0.12)));
    this.hitLitres += vol * 1000; if (this.onHit && (this.hitT -= dt) <= 0) { this.hitT = 0.05; this.onHit({ point: t.point, node: t.node, receiver: t.receiver, speed, litres: this.hitLitres }); this.hitLitres = 0; }
    if (this.hot > 0.05) { this.plume ??= this.fx.steam({ at: this.at, size: 0.05, rate: 0, height: 0.35 }); this.plume.rate = this.hot * clamp(s.q / 8e-5); } else if (this.plume) this.plume.rate = 0;
  }
  /** A drop grows at the rim until its weight wins (Tate's law), then it falls and the neck snaps back. */
  drip(dt, Q, a) {
    const wet = Math.min(this.radius, 0.0032), full = (2 * Math.PI * wet * SIGMA * 0.62) / (RHO * G); this.hang += Q * dt;
    if (this.hang >= full) { const v = full * 0.88; this.hang -= v; const r = Math.cbrt((3 * v) / (4 * Math.PI)); this.fx.drop(_p.copy(a.position).setY(a.position.y - r * 1.6), v, this.liquid, a.velocity); }
    const r = Math.cbrt((3 * this.hang) / (4 * Math.PI)); if (r > 0.0006) this.fx.particles.drops.hang(a.position.x, a.position.y - r * lerp(0.15, 0.95, this.hang / full), a.position.z, r, this.liquid);
  }
  dispose() { this.fx.live.delete(this); this.voice?.stop(); this.pipe?.stop(); this.plume?.dispose(); this.stream.dispose(); }
}

// ------------------------------------------------------------------ puddles

const MAX = 24;
const V_PARS = /* glsl */`
attribute vec4 aAt, aTurn, aLook, aDye; attribute vec3 aAlb;     // centre + radius; quaternion; seed, kind, thickness, strength; absorption + scatter
varying vec2 vXY; varying vec4 vLook; varying vec4 vDye; varying vec3 vAlb; varying float vR; varying vec3 vTx, vTz;
vec3 fxTurn( vec3 v ) { return v + 2.0 * cross( aTurn.xyz, cross( aTurn.xyz, v ) + aTurn.w * v ); }
`;
const V_NORMAL = 'objectNormal = fxTurn( vec3( 0.0, 1.0, 0.0 ) );';
const V_POS = `transformed = aAt.xyz + fxTurn( vec3( position.x, 0.0, position.z ) * aAt.w * 1.45 );
vXY = position.xz * aAt.w * 1.45; vR = aAt.w; vLook = aLook; vDye = aDye; vAlb = aAlb;
vTx = normalize( normalMatrix * fxTurn( vec3( 1.0, 0.0, 0.0 ) ) ); vTz = normalize( normalMatrix * fxTurn( vec3( 0.0, 0.0, 1.0 ) ) );`;
const F_PARS = `varying vec2 vXY; varying vec4 vLook; varying vec4 vDye; varying vec3 vAlb; varying float vR; varying vec3 vTx, vTz; uniform float uTime;
float fxCover = 1.0, fxThick = 0.002, fxAir = 0.0;`;
const F_COLOR = 'diffuseColor.rgb = vAlb;';
const F_NORMAL = /* glsl */`
{
  float r = length( vXY ); vec2 e = vXY / max( r, 1e-5 ); vec2 g = vec2( 0.0 );
  vec4 n = fxN( vec3( e * 1.25 + vLook.x, vLook.x ) ), m = fxN( vec3( vXY * 34.0 + vLook.x, vLook.x * 2.0 ) ), k = fxN( vec3( vXY * 95.0, uTime * 2.0 ) );
  if ( vLook.y < 0.5 ) {                                                       // a puddle: flat, with a rounded rim of about 2 mm
    float R = vR * ( 1.0 + 0.20 * n.x + 0.10 * n.y ) + 0.0035 * m.x, d = R - r;
    fxCover = smoothstep( 0.0, 0.0006, d ); float q = clamp( d / 0.0030, 0.0, 1.0 );
    fxThick = vLook.z * sqrt( max( 1.0 - ( 1.0 - q ) * ( 1.0 - q ), 0.0 ) ); g = -e * 0.85 * ( 1.0 - q ) * ( 1.0 - q ) + k.xy * 0.10 * vLook.w;
  } else {                                                                     // film under a stream: thin and fast, then the hydraulic jump, then a wrinkled sheet
    float R = vR * 0.60 * ( 1.0 + 0.05 * n.x + 0.03 * sin( uTime * 9.0 + n.y * 5.0 ) ), d = r - R, a = atan( e.y, e.x );
    float ring = exp( -d * d / 0.0000105 ), out_ = smoothstep( 0.0, 0.012, d );
    vec4 w = fxN( vec3( e * 3.0, r * 45.0 - uTime * 6.5 ) );
    g = e * ( 0.10 * sin( r * 900.0 - uTime * 40.0 ) * smoothstep( R, R * 0.3, r ) - ( d / 0.0032 ) * ring * 0.85 );
    g += ( w.xy * 0.28 + k.zw * 0.14 ) * out_ + k.xy * 0.05;
    float R2 = vR * ( 1.15 + 0.35 * n.x + 0.16 * fxN( vec3( e * 3.7, uTime * 0.5 ) ).x );
    fxCover = smoothstep( 0.0, 0.010, R2 - r ) * vLook.w; fxThick = mix( 0.0003, 0.0018, smoothstep( -0.001, 0.003, d ) );
    fxAir = ring * 0.10 + 0.10 * out_ * clamp( w.z, 0.0, 1.0 );
  }
  if ( fxCover < 0.004 ) discard;
  normal = normalize( normal - vTx * g.x - vTz * g.y );
}`;
const F_OUT = /* glsl */`
{
  vec3 V = normalize( vViewPosition ); float nv = max( dot( normal, V ), 0.0 ); vec3 r1 = refract( -V, normal, 0.75 );
  float way = 2.0 * fxThick, sc = 1.0 - ( 1.0 - fxAir ) * exp( -vDye.a * way * 900.0 );
  gl_FragColor = fxWater( totalSpecular, totalDiffuse, sc, fxBehind( -vViewPosition, r1, fxThick * 1.5 ), exp( -vDye.rgb * way ), fxFresnel( nv ), fxCover );
}`;

/** Everything wet that lies flat. One draw call for all. */
export class Puddles {
  constructor(fx) {
    this.fx = fx; this.list = []; this.dirty = false;
    const g = this.geometry = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0], 3)); g.setIndex([0, 2, 1, 0, 3, 2]);
    for (const [k, w] of [['aAt', 4], ['aTurn', 4], ['aLook', 4], ['aDye', 4], ['aAlb', 3]]) { const a = new THREE.InstancedBufferAttribute(new Float32Array(MAX * w), w); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); } g.instanceCount = 0;
    this.material = physical('puddles', {
      params: { color: 0xffffff, roughness: 0.03, ior: 1.333, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 }, premultiplied: true,
      uniforms: { ...fx.grab.uniforms, uTime: fx.time, uNoise3: { value: noiseTexture() } }, vPars: V_PARS, vNormal: V_NORMAL, vPos: V_POS, fPars: GLSL_NOISE3 + GLSL_WATER + F_PARS, fColor: F_COLOR, fNormal: F_NORMAL, fOut: F_OUT,
    });
    this.mesh = worldMesh(g, this.material, 0); this.mesh.onBeforeRender = fx.grab.hook; fx.root.add(this.mesh);
  }
  /** Spills m3 at a point. Puddles that touch become one, their colours mix. Returns the puddle. */
  add(point, m3, liquid = this.fx.LIQUIDS.water, normal = UP) {
    let p = null; for (const q of this.list) if (!q.film && q.volume > 0 && Math.abs(q.at.y - point.y) < 0.02 && Math.hypot(q.at.x - point.x, q.at.z - point.z) < q.r * 1.15 + 0.012) { p = q; break; }
    if (!p) { p = this.make(false, point, normal); if (!p) return null; p.liquid = liquid; } else if (liquid !== p.liquid) p.liquid = this.fx.mix(p.liquid, p.volume, liquid, m3);
    if (p.volume > 0) { const k = clamp((m3 / (p.volume + m3)) * 0.8); p.at.x += (point.x - p.at.x) * k; p.at.z += (point.z - p.at.z) * k; }
    p.volume += m3; p.age = 0; p.wet = 1; this.dirty = true; return p;
  }
  /** The film under a stream that lands on something flat. Call it while the water lands; it fades out by itself. */
  film(key, point, normal, m3s, speed) {
    let p = this.list.find((q) => q.film && q.key === key); if (!p) { p = this.make(true, point, normal); if (!p) return; p.key = key; p.r = 0.01; }
    p.at.copy(point); p.at.y += 0.0004; p.goal = clamp(0.052 * (m3s / 1e-4) ** 0.62 * (speed / 1.5) ** 0.3, 0.008, 0.12) / 0.6; p.fed = 0.12; this.dirty = true;
  }
  make(film, point, normal) {
    if (this.list.length >= MAX) { const i = this.list.findIndex((q) => !q.film); if (i < 0) return null; this.list.splice(i, 1); }
    const p = { film, at: point.clone(), turn: new THREE.Quaternion().setFromUnitVectors(UP, normal ?? UP), r: 0.004, goal: 0.004, volume: 0, age: 0, fed: 0, seen: 0, seed: Math.random() * 30, liquid: this.fx.LIQUIDS.water, wet: 1, key: null }; if (!film) p.at.y += 0.0002; this.list.push(p); return p;
  }
  /** Takes up to `m3` away around a point (a cloth). Returns what was taken. */
  wipe(point, radius = 0.06, m3 = 3e-5) { let got = 0; for (const p of this.list) if (!p.film && p.volume > 0 && Math.hypot(p.at.x - point.x, p.at.z - point.z) < p.r + radius && Math.abs(p.at.y - point.y) < 0.08) { const v = Math.min(p.volume, m3); p.volume -= v; got += v; this.dirty = true; } return got; }
  update(dt) {
    if (!this.list.length) { this.mesh.visible = false; return; }
    for (let i = this.list.length - 1; i >= 0; i--) {
      const p = this.list[i]; p.age += dt;
      if (p.film) { p.fed -= dt; p.r = ease(p.r, p.goal, dt, 0.10); p.seen = ease(p.seen, p.fed > 0 ? 1 : 0, dt, p.fed > 0 ? 0.05 : 0.35); this.dirty = true; if (p.fed < -1.8) { this.list.splice(i, 1); continue; } } else {
        if (p.age > 150) { p.volume *= Math.exp(-dt / 40); this.dirty = true; } const thick = clamp(0.0019 * (1 + 0.1 * Math.log(Math.max(p.liquid.nu, 1))), 0.0015, 0.004), goal = Math.min(0.5, Math.sqrt(p.volume / (Math.PI * thick)));
        if (Math.abs(goal - p.r) > 1e-5) { p.r = ease(p.r, goal, dt, 0.25 + 0.02 * p.liquid.nu ** 0.5); this.dirty = true; } p.thick = thick; p.wet = ease(p.wet, 0, dt, 0.8); if (p.wet > 0.02) this.dirty = true; if (p.volume < 4e-9 && p.r < 0.002) { this.list.splice(i, 1); this.dirty = true; }
      }
    }
    const n = this.list.length; this.mesh.visible = n > 0; this.geometry.instanceCount = n; this.mesh.userData.reactive = this.dirty; if (!this.dirty || !n) return; this.dirty = false;
    const { aAt, aTurn, aLook, aDye, aAlb } = this.geometry.attributes, s = this.mesh.boundingSphere; s.center.copy(this.list[0].at); s.radius = 0;
    this.list.forEach((p, i) => {
      aAt.setXYZW(i, p.at.x, p.at.y, p.at.z, p.r); aTurn.setXYZW(i, p.turn.x, p.turn.y, p.turn.z, p.turn.w); aLook.setXYZW(i, p.seed, p.film ? 1 : 0, p.thick ?? 0.002, p.film ? p.seen : p.wet); aDye.setXYZW(i, ...p.liquid.sigma, p.liquid.scatter); aAlb.setXYZ(i, ...p.liquid.albedo);
      s.radius = Math.max(s.radius, s.center.distanceTo(p.at) + p.r * 2.1);
    });
    for (const a of [aAt, aTurn, aLook, aDye, aAlb]) { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; }
  }
  dispose() { this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); this.list.length = 0; }
}
