// A falling column of liquid: smooth glass-like tube that narrows as it speeds up, grows waves, and breaks into drops.
// Everything visible is placed by the vertex shader from a handful of numbers, so a stream costs two draw calls and no uploads.
import * as THREE from 'three';
import { G, SIGMA, RHO, TAU, GLSL_WATER, GLSL_NOISE3, clamp, noiseTexture, worldMesh } from './util.js';
import { physical } from './short.js';

const GROW = 0.343 * Math.sqrt(SIGMA / RHO);      // fastest growing Rayleigh-Plateau mode: rate = GROW * r^-1.5
const SHUTTER = 1 / 220;                          // s. A phone indoors: drops become short streaks, not pearls

let tubeGeo = null, dropGeo = null;
/** position = (cos, sin, s): the ring and the angle, nothing else. */
function tubeGeometry() {
  if (tubeGeo) return tubeGeo;
  const R = 132, S = 18, pos = new Float32Array((R + 1) * (S + 1) * 3), idx = [];
  let o = 0;
  for (let i = 0; i <= R; i++) for (let j = 0; j <= S; j++) { const a = (j / S) * TAU; pos[o++] = Math.cos(a); pos[o++] = Math.sin(a); pos[o++] = i / R; }
  for (let i = 0; i < R; i++) for (let j = 0; j < S; j++) { const a = i * (S + 1) + j, b = a + S + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  tubeGeo = new THREE.BufferGeometry();
  tubeGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); tubeGeo.setIndex(idx); tubeGeo.setAttribute('normal', tubeGeo.attributes.position);      // nobody reads it (short.js)
  return tubeGeo;
}
export const DROPS = 72;
function dropGeometry() {
  if (dropGeo) return dropGeo;
  const s = new THREE.SphereGeometry(1, 14, 10);
  dropGeo = new THREE.InstancedBufferGeometry();
  dropGeo.index = s.index; dropGeo.setAttribute('position', s.attributes.position); dropGeo.setAttribute('normal', s.attributes.normal);
  const i = new Float32Array(DROPS); for (let k = 0; k < DROPS; k++) i[k] = k;
  dropGeo.setAttribute('aI', new THREE.InstancedBufferAttribute(i, 1)); dropGeo.instanceCount = DROPS;
  return dropGeo;
}

/** Exported because the particle drops use the same look. */
export const GLSL_BODY_PARS = /* glsl */`
varying vec3 vFxAxis;       // view space, zero for a sphere
varying float vFxR;         // radius, m
varying float vFxCover;
varying vec3 vFxS;          // along (m), angle, how disturbed
uniform vec3 uSigma;        // absorption 1/m
uniform float uScatter;     // 0 clear .. 1 milk
uniform float uBg;          // distance of the background, m
uniform float uAer;         // trapped air
uniform float uTime;
`;
export const GLSL_BODY_OUT = /* glsl */`
{
  vec3 fxV = normalize( vViewPosition ), fxNn = normalize( normal );
  if ( dot( fxNn, fxV ) < 0.0 ) fxNn = -fxNn;
  float fxNV = max( dot( fxNn, fxV ), 0.0 );
  vec3 r1 = refract( -fxV, fxNn, 0.75 );
  vec3 ax = vFxAxis;                                                         // a cylinder only bends across its axis
  vec3 rp = r1 - ax * dot( r1, ax ), nc = normalize( fxNn - ax * dot( fxNn, ax ) + fxV * 1e-4 );
  float rl = max( length( rp ), 1e-3 ), chord = max( -2.0 * dot( nc, rp / rl ), 0.02 );
  vec3 n2 = normalize( nc + rp / rl * chord );
  float way = min( chord / rl, 6.0 ) * vFxR;
  vec3 r2 = refract( r1, -n2, 1.333 );
  if ( dot( r2, r2 ) < 0.01 ) r2 = reflect( r1, -n2 );
  vec3 bg = fxBehind( -vViewPosition + r1 * way, r2, uBg );
  float air = 0.0;
  if ( uAer > 0.001 ) {                                                      // fine bubbles, drawn out along the fall
    float s = vFxS.x * 34.0 - uTime * 9.0;
    vec4 n = fxN( vec3( cos( vFxS.y ) * 2.6, sin( vFxS.y ) * 2.6, s * 0.22 ) );
    vec4 m = fxN( vec3( cos( vFxS.y ) * 7.0, sin( vFxS.y ) * 7.0, s * 0.6 + 3.0 ) );
    air = clamp( uAer * ( 0.72 + n.x * 0.55 + m.y * 0.4 ), 0.0, 0.94 );
  }
  float sc = 1.0 - ( 1.0 - air ) * exp( -uScatter * way * 900.0 );
  gl_FragColor = fxWater( totalSpecular, totalDiffuse, sc, bg, exp( -uSigma * way ), fxFresnel( fxNV ), vFxCover );
}
`;

const PARS_V = /* glsl */`
uniform vec3 uP0, uV0, uSide;
uniform vec4 uT;            // tube start, tube end, time of the break-up, end of the drops
uniform vec4 uS;            // r0, v0, phase, frequency
uniform vec4 uW;            // first disturbance, roughness, shutter, flare at the end
uniform vec4 uCap;          // round start, round end, drop radius, seed
uniform vec2 uNeck;         // how much wider it is right at the outlet, length of that neck
varying vec3 vFxAxis; varying float vFxR; varying float vFxCover; varying vec3 vFxS;
vec3 fxP( float t ) { return uP0 + uV0 * t - vec3( 0.0, ${(G / 2).toFixed(4)} * t * t, 0.0 ); }
vec3 fxVel( float t ) { return uV0 - vec3( 0.0, ${G} * t, 0.0 ); }
float fxRad( float t ) { return uS.x * sqrt( uS.y / max( length( fxVel( t ) ), 1e-3 ) ); }
float fxRate( float t ) { float r = fxRad( t ); return ${GROW.toExponential(5)} / ( r * sqrt( r ) ); }
float fxAmp( float t ) { return uW.x * exp( min( t / 6.0 * ( fxRate( 0.0 ) + 4.0 * fxRate( t * 0.5 ) + fxRate( t ) ), 9.0 ) ); }
float fxWarp( float q ) { return 0.17 * sin( q * 1.7 + uCap.w ) + 0.1 * sin( q * 4.1 + uCap.w * 2.0 ); }
`;

const TUBE_V = /* glsl */`
float fxR( float t, float th ) {
  float r = fxRad( t ), A = min( fxAmp( t ), 1.0 ), q = uS.z - uS.w * t, ph = ( q + fxWarp( q ) ) * ${TAU.toFixed(6)};
  float u = abs( fract( ph / ${TAU.toFixed(6)} + 0.5 ) - 0.5 ) * 2.0;                    // 0 in the middle of a coming drop, 1 at the neck
  float wave = 1.0 + 0.9 * A * cos( ph ), bead = sqrt( max( 0.0, 3.57 - 20.25 * u * u ) );
  float k = mix( wave, bead, smoothstep( 0.55, 1.0, A ) );
  float w2 = 0.665 / ( r * sqrt( r ) ) * 0.0316;                                          // rad/s of the oval mode: sqrt(6 sigma / rho r^3)
  k *= 1.0 + 0.07 * exp( -5.0 * t ) * cos( 2.0 * th + 0.8 ) * cos( w2 * t );
  k += uW.y * ( 0.2 + 0.8 * t / max( uT.y, 0.02 ) ) * ( 0.07 * sin( 3.0 * th + q * 4.3 ) + 0.09 * sin( 2.0 * th - q * 2.9 + 1.0 ) + 0.05 * sin( 5.0 * th + q * 9.0 ) );
  float d0 = ( t - uT.x ) * length( fxVel( t ) ), d1 = ( uT.y - t ) * length( fxVel( t ) );
  k *= mix( 1.0, sqrt( clamp( d0 / ( 1.6 * r ), 0.0, 1.0 ) ), uCap.x ) * mix( 1.0, sqrt( clamp( d1 / ( 1.6 * r ), 0.0, 1.0 ) ), uCap.y );
  k += uNeck.x * exp( -( uS.y * t + 4.905 * t * t ) / uNeck.y ) * ( 1.0 - uCap.x );         // clings to the rim of the outlet
  k += uW.w * 1.5 * exp( -d1 / ( 0.9 * r ) );                                            // the foot spreads where it lands
  return r * max( k, 0.0 );
}
`;

const TUBE_N = /* glsl */`
float fxT = mix( uT.x, uT.y, position.z ), fxTh = atan( position.y, position.x );
vec3 fxD = fxVel( fxT ); float fxS = max( length( fxD ), 1e-3 ); fxD /= fxS;
vec3 fxA = uSide, fxB = cross( fxD, fxA );
vec3 fxEr = fxA * position.x + fxB * position.y, fxEt = -fxA * position.y + fxB * position.x;
float fxR0 = fxR( fxT, fxTh ), fxE = 0.0006 / fxS;
float fxDs = clamp( ( fxR( fxT + fxE, fxTh ) - fxR( fxT - fxE, fxTh ) ) / 0.0012, -3.0, 3.0 );
float fxDt = ( fxR( fxT, fxTh + 0.05 ) - fxR( fxT, fxTh - 0.05 ) ) / ( 0.1 * max( fxR0, 1e-5 ) );
objectNormal = normalize( fxEr - fxD * fxDs - fxEt * clamp( fxDt, -2.0, 2.0 ) );
`;
const TUBE_P = /* glsl */`
transformed = fxP( fxT ) + fxEr * fxR0;
vFxAxis = normalize( ( viewMatrix * vec4( fxD, 0.0 ) ).xyz ); vFxR = max( fxR0, 1e-5 ); vFxCover = 1.0;
vFxS = vec3( fxT * uV0.y * -1.0 + 4.905 * fxT * fxT, fxTh, uW.y );
`;

// Drop n left the tube at phase n, so it sits exactly where the last neck pinched off.
const DROP_N = /* glsl */`
float fxSat = mod( aI, 2.0 );                                                             // every second one is a small satellite
float fxNo = floor( uS.z - uS.w * uT.z + 1.0 ) - floor( aI * 0.5 ) + 0.5 * fxSat;
float fxQ = fxNo - fxWarp( fxNo - fxWarp( fxNo ) );
float fxT = ( uS.z - fxQ ) / uS.w;
float fxH = fract( sin( floor( fxNo * 2.0 ) * 12.9898 ) * 43758.547 );
float fxLive = step( max( uT.z, uT.x ), fxT ) * step( fxT, uT.w ) * ( fxSat > 0.5 ? step( 0.45, fxH ) : 1.0 );
float fxRr = uCap.z * ( fxSat > 0.5 ? 0.16 + 0.2 * fxH : 0.9 + 0.2 * fxH ) * fxLive;
vec3 fxD = fxVel( fxT ); float fxS = max( length( fxD ), 1e-3 ); fxD /= fxS;
float fxAge = max( fxT - uT.z, 0.0 );
float fxOsc = 1.0 + 0.28 * exp( -fxAge * 14.0 ) * cos( fxAge * 0.76 / ( fxRr * sqrt( fxRr ) + 1e-7 ) * 0.0316 );
float fxAl = dot( normal, fxD );
vec3 fxAx = vec3( 0.0 );
float fxStr = fxOsc + 0.5 * fxS * uW.z / max( fxRr, 1e-5 );                              // plus half the way it moves while the shutter is open
objectNormal = normalize( normal + fxD * fxAl * ( 1.0 / fxStr - 1.0 ) );
`;
const DROP_P = /* glsl */`
transformed = fxP( max( fxT, 0.0 ) ) + ( normal / sqrt( fxOsc ) + fxD * fxAl * ( fxStr - 1.0 / sqrt( fxOsc ) ) ) * fxRr;
vFxAxis = normalize( ( viewMatrix * vec4( fxD, 0.0 ) ).xyz ) * smoothstep( 1.4, 3.0, fxStr ); vFxR = max( fxRr, 1e-5 );
vFxCover = clamp( 1.6 / ( 1.0 + 0.5 * fxS * uW.z / max( fxRr, 1e-5 ) ), 0.3, 1.0 );
vFxS = vec3( fxT * 2.0, 0.0, 0.0 );
`;

/** Uniforms that describe a liquid. Shared by streams, drops, basins and containers. */
export function liquidUniforms(liquid) {
  return { uSigma: { value: new THREE.Vector3(...liquid.sigma) }, uScatter: { value: liquid.scatter } };
}
export function applyLiquid(material, liquid) {
  const u = material.userData.fxUniforms;
  u.uSigma.value.set(...liquid.sigma); u.uScatter.value = liquid.scatter;
  material.color.setRGB(...liquid.albedo);
}

export function bodyMaterial(fx, name, liquid, extra) {
  return physical(name, {
    params: { color: new THREE.Color(...liquid.albedo), roughness: 0.03, metalness: 0, ior: 1.333, side: THREE.FrontSide, depthWrite: true },
    premultiplied: true,
    uniforms: { ...fx.grab.uniforms, ...liquidUniforms(liquid), uBg: { value: 0.3 }, uAer: { value: 0 }, uTime: fx.time, uNoise3: { value: noiseTexture() }, ...extra.uniforms },
    fPars: GLSL_NOISE3 + GLSL_WATER + GLSL_BODY_PARS, fOut: GLSL_BODY_OUT, ...extra.shader,
  });
}

const _a = new THREE.Vector3(), _b = new THREE.Vector3();

/** Numbers of a jet. All pure functions, used by the shader's twin in JS (tests, hit times, break-up). */
export const jet = {
  radius: (r0, v0, v) => r0 * Math.sqrt(v0 / Math.max(v, 1e-3)),
  speed: (v, t) => Math.hypot(v.x, v.y - G * t, v.z),
  growth(r0, v0, v, t) {
    const w = (x) => { const r = jet.radius(r0, v0, jet.speed(v, x)); return GROW / (r * Math.sqrt(r)); };
    return (t / 6) * (w(0) + 4 * w(t / 2) + w(t));
  },
  /** Time after which the waves have cut the jet, or Infinity within tMax. */
  breakTime(r0, v0, v, eps, tMax) {
    const goal = Math.log(1 / eps);
    if (jet.growth(r0, v0, v, tMax) < goal) return Infinity;
    let a = 0, b = tMax;
    for (let i = 0; i < 18; i++) { const m = (a + b) / 2; if (jet.growth(r0, v0, v, m) < goal) a = m; else b = m; }
    return b;
  },
  /** Time to fall to height y (world), Infinity when it never gets there. */
  timeTo(p, v, y) {
    const d = v.y * v.y + 2 * G * (p.y - y);
    if (d < 0) return Infinity;
    const t = (v.y + Math.sqrt(d)) / G;
    return t >= 0 ? t : Infinity;
  },
};

export class Stream {
  constructor(fx, liquid) {
    this.fx = fx; this.phase = 0; this.head = 0; this.tail = -1; this.on = false; this.freq = 40; this.breakT = Infinity;
    this.p0 = new THREE.Vector3(); this.v0 = new THREE.Vector3(0, -0.5, 0); this.q = 0; this.r0 = 0.004; this.speed0 = 0.5; this.tEnd = 0.3; this.landed = false;
    const u = this.u = { uP0: { value: this.p0 }, uV0: { value: this.v0 }, uSide: { value: new THREE.Vector3(1, 0, 0) }, uT: { value: new THREE.Vector4(0, 0.2, 1, 0) }, uS: { value: new THREE.Vector4(0.004, 0.5, 0, 40) }, uW: { value: new THREE.Vector4(0.002, 0, SHUTTER, 0) }, uCap: { value: new THREE.Vector4(0, 0, 0.004, Math.random() * 6) }, uNeck: { value: new THREE.Vector2(0, 0.004) } };
    this.tubeMat = bodyMaterial(fx, 'stream', liquid, { uniforms: u, shader: { vPars: PARS_V + TUBE_V, vNormal: TUBE_N, vPos: TUBE_P } });
    this.dropMat = bodyMaterial(fx, 'streamdrops', liquid, { uniforms: u, shader: { vPars: 'attribute float aI;\n' + PARS_V, vNormal: DROP_N, vPos: DROP_P } });
    this.tube = worldMesh(tubeGeometry(), this.tubeMat, 3); this.drops = worldMesh(dropGeometry(), this.dropMat, 3);
    this.tube.onBeforeRender = this.drops.onBeforeRender = fx.grab.hook;
    fx.root.add(this.tube, this.drops);
  }
  set liquid(l) { applyLiquid(this.tubeMat, l); applyLiquid(this.dropMat, l); }
  set air(a) { this.tubeMat.userData.fxUniforms.uAer.value = a; this.dropMat.userData.fxUniforms.uAer.value = a * 0.5; }
  set background(d) { this.tubeMat.userData.fxUniforms.uBg.value = d; this.dropMat.userData.fxUniforms.uBg.value = d; }

  /** p, v: outlet and exit velocity (world), q: m3/s, tEnd: time until it lands, eps/rough: how disturbed it leaves, flare: 0..1, outlet: radius of the hole it leaves. */
  shape(p, v, q, tEnd, { eps = 0.002, rough = 0.2, flare = 1, outlet = 0 } = {}) {
    const s = Math.max(v.length(), 0.05);
    this.p0.copy(p); this.v0.copy(v); this.q = q; this.speed0 = s; this.r0 = Math.sqrt(q / (Math.PI * s)); this.tEnd = tEnd; this.eps = eps;
    const tm = tEnd * 0.6, rm = jet.radius(this.r0, s, jet.speed(v, tm)), vm = jet.speed(v, tm);
    this.freq = clamp(vm / (9.02 * Math.max(rm, 2e-4)), 8, 400);
    this.breakT = jet.breakTime(this.r0, s, v, eps, Math.max(tEnd, 0.01));
    this.dropR = Math.cbrt((3 * q) / (4 * Math.PI * this.freq));
    const side = this.u.uSide.value;
    _a.set(v.x, 0, v.z);
    if (_a.lengthSq() > 1e-6) side.set(-v.z, 0, v.x).normalize(); else side.set(1, 0, 0);
    this.u.uW.value.set(eps, rough, SHUTTER, flare); this.u.uCap.value.z = this.dropR; this.u.uNeck.value.set(outlet ? clamp(outlet / this.r0 - 1, 0, 5) : 0, Math.max(outlet * 0.7, 0.002));
  }
  /** running: liquid keeps leaving the outlet. Handles the head falling after the start and the tail falling after the stop. */
  update(dt, running) {
    if (running && !this.on) { this.on = true; this.head = 0; this.tail = 0; }
    if (!running && this.on) { this.on = false; this.tail = 1e-4; }
    this.phase = (this.phase + this.freq * dt) % 4096;
    if (this.on || this.tail < this.tEnd) this.head = Math.min(this.head + dt, 10);
    if (!this.on) this.tail += dt;
    const live = this.q > 0 && (this.on || (this.tail > 0 && this.tail < this.tEnd));
    this.landed = live && this.head >= this.tEnd;
    const t0 = this.on ? 0 : this.tail, t1 = Math.min(this.head, this.tEnd), u = this.u;
    if (!live || t1 <= t0) { this.tube.visible = this.drops.visible = false; if (!this.on) this.q = 0; return; }
    const tb = Math.min(this.breakT, 1e3), tubeEnd = Math.min(t1, tb);
    this.tube.visible = tubeEnd > t0 + 1e-4; this.drops.visible = tb < t1;
    u.uT.value.set(t0, tubeEnd, tb, t1); u.uS.value.set(this.r0, this.speed0, this.phase, this.freq);
    u.uCap.value.x = this.on ? 0 : 1; u.uCap.value.y = this.landed && tb >= t1 ? 0 : 1;
    if (!(this.landed && tb >= t1)) u.uW.value.w = 0;
    this.bounds(t0, t1);
  }
  bounds(t0, t1) {
    const at = (t, o) => o.copy(this.p0).addScaledVector(this.v0, t).setComponent(1, this.p0.y + this.v0.y * t - 0.5 * G * t * t);
    const a = at(t0, _a), b = at(t1, _b), s = this.tube.boundingSphere;
    s.center.addVectors(a, b).multiplyScalar(0.5);
    const mid = at((t0 + t1) / 2, a);
    s.radius = Math.max(s.center.distanceTo(b), s.center.distanceTo(mid)) + this.r0 * 3 + 0.01;
    this.drops.boundingSphere.copy(s);
  }
  dispose() {
    this.tube.removeFromParent(); this.drops.removeFromParent(); this.tubeMat.dispose(); this.dropMat.dispose();
  }
}
export function disposeStreamGeometry() { tubeGeo?.dispose(); dropGeo?.dispose(); tubeGeo = dropGeo = null; }
