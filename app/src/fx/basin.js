// Standing water in sinks, tubs and toilets: rises, ripples, foams, and turns into a funnel when the plug is pulled.
import * as THREE from 'three';
import { G, GLSL_NOISE3, GLSL_WATER, Loop, bubbleTexture, clamp, ease, lerp, localBox, noise1, noiseTexture, play, rng, smoothstep, worldMesh } from './util.js';
import { liquidUniforms, applyLiquid } from './stream.js';
import { physical } from './short.js';

const half = THREE.DataUtils.toHalfFloat;
const _v = new THREE.Vector3(), _s = new THREE.Vector3(1, 1, 1), _yaw = new THREE.Quaternion(), _e = new THREE.Euler();

// ------------------------------------------------------------------ ripples: a small height field on the CPU

/** Damped wave equation on a grid over the footprint, plus a layer of foam that drifts on it. Sleeps when nothing moves. */
export class WaveField {
  constructor(w, d) {
    const n = 52, s = Math.max(w, d) / n;
    this.w = w; this.d = d; this.nx = Math.max(12, Math.round(w / s)) + 2; this.nz = Math.max(12, Math.round(d / s)) + 2; this.dx = s;
    const N = this.nx * this.nz;
    this.h = new Float32Array(N); this.v = new Float32Array(N); this.foam = new Float32Array(N); this.tmp = new Float32Array(N);
    this.data = new Uint16Array(N * 4); this.energy = 0; this.foamSum = 0; this.r = rng(3); this.acc = 0; this.facc = 0; this.c = 0.3;
    this.texture = new THREE.DataTexture(this.data, this.nx, this.nz, THREE.RGBAFormat, THREE.HalfFloatType);
    this.texture.magFilter = this.texture.minFilter = THREE.LinearFilter; this.texture.needsUpdate = true;
  }
  /** Local metres -> index space. */
  ix(x) { return (x / this.w + 0.5) * this.nx - 0.5; }
  iz(z) { return (z / this.d + 0.5) * this.nz - 0.5; }
  /** Pushes the surface down with a vertical speed (m/s) within a radius (m). */
  push(x, z, speed, radius) {
    const { nx, nz, dx } = this, cx = this.ix(x), cz = this.iz(z), R = Math.max(radius / dx, 1), a = Math.ceil(R * 2);
    for (let j = Math.max(1, Math.floor(cz - a)); j <= Math.min(nz - 2, cz + a); j++) for (let i = Math.max(1, Math.floor(cx - a)); i <= Math.min(nx - 2, cx + a); i++) {
      const q = ((i - cx) ** 2 + (j - cz) ** 2) / (R * R); if (q < 4) this.v[j * nx + i] -= speed * Math.exp(-q * 1.5) * (1 - q * 0.5);
    }
    this.energy = Math.max(this.energy, Math.abs(speed) * 0.01);
  }
  addFoam(x, z, amount, radius) {
    const { nx, nz, dx } = this, cx = this.ix(x), cz = this.iz(z), R = Math.max(radius / dx, 1), a = Math.ceil(R * 1.6);
    for (let j = Math.max(1, Math.floor(cz - a)); j <= Math.min(nz - 2, cz + a); j++) for (let i = Math.max(1, Math.floor(cx - a)); i <= Math.min(nx - 2, cx + a); i++) {
      const q = ((i - cx) ** 2 + (j - cz) ** 2) / (R * R); if (q < 2.5) { const k = j * nx + i; this.foam[k] = Math.min(1.6, this.foam[k] + amount * Math.exp(-q) * (0.5 + this.r())); }
    }
    this.foamSum = 1;
  }
  step(depth) {
    const { nx, nz, h, v, dx } = this, dt = 1 / 120, c = clamp(Math.sqrt(G * Math.max(depth, 0.002)), 0.12, 0.55), k = Math.min((c * c * dt) / (dx * dx), 0.45 / dt);
    const damp = Math.exp(-dt * lerp(7, 1.7, clamp(depth / 0.08))), lim = Math.max(depth * 0.5, 0.0006); let sum = 0, e = 0;
    for (let j = 1; j < nz - 1; j++) for (let i = 1, o = j * nx + 1; i < nx - 1; i++, o++) v[o] = (v[o] + (h[o - 1] + h[o + 1] + h[o - nx] + h[o + nx] - 4 * h[o]) * k) * damp;
    for (let j = 1; j < nz - 1; j++) for (let i = 1, o = j * nx + 1; i < nx - 1; i++, o++) { h[o] = clamp(h[o] + v[o] * dt, -lim, lim * 1.5); sum += h[o]; const a = Math.abs(h[o]); if (a > e) e = a; }
    const mean = sum / ((nx - 2) * (nz - 2));
    for (let o = 0; o < h.length; o++) h[o] -= mean;
    for (let i = 0; i < nx; i++) { h[i] = h[i + nx]; h[(nz - 1) * nx + i] = h[(nz - 2) * nx + i]; }        // walls reflect
    for (let j = 0; j < nz; j++) { h[j * nx] = h[j * nx + 1]; h[j * nx + nx - 1] = h[j * nx + nx - 2]; }
    this.energy = e;
  }
  /** Foam is pushed away by the falling water, pulled into the drain, and slowly dies. push/drain: [x, z, strength] or null. */
  drift(dt, push, drain, life) {
    const { nx, nz, foam, tmp, w, d } = this, keep = Math.exp(-dt / life); let sum = 0;
    for (let j = 1; j < nz - 1; j++) for (let i = 1; i < nx - 1; i++) {
      const x = ((i + 0.5) / nx - 0.5) * w, z = ((j + 0.5) / nz - 0.5) * d; let u = 0, q = 0;
      if (push) { const dx = x - push[0], dz = z - push[1], r = Math.hypot(dx, dz) + 0.004, s = (push[2] * 0.3 * Math.exp(-r / 0.09)) / r; u += dx * s; q += dz * s; }
      if (drain) { const dx = x - drain[0], dz = z - drain[1], r = Math.hypot(dx, dz) + 0.012, s = (drain[2] * 0.012) / (r * r); u += (-dx * 0.7 - dz) * s; q += (-dz * 0.7 + dx) * s; }
      const fx = clamp(i - ((u * dt) / w) * nx, 0.5, nx - 1.5), fz = clamp(j - ((q * dt) / d) * nz, 0.5, nz - 1.5), a = Math.floor(fx), b = Math.floor(fz), s = fx - a, t = fz - b, o = b * nx + a;
      const f = ((foam[o] * (1 - s) + foam[o + 1] * s) * (1 - t) + (foam[o + nx] * (1 - s) + foam[o + nx + 1] * s) * t) * keep;
      tmp[j * nx + i] = f; sum += f;
    }
    for (let i = 0; i < nx; i++) { tmp[i] = tmp[i + nx]; tmp[(nz - 1) * nx + i] = tmp[(nz - 2) * nx + i]; }
    for (let j = 0; j < nz; j++) { tmp[j * nx] = tmp[j * nx + 1]; tmp[j * nx + nx - 1] = tmp[j * nx + nx - 2]; }
    this.foam.set(tmp); this.foamSum = sum / (nx * nz);
  }
  upload() {
    const { nx, nz, h, foam, data, dx } = this, inv = 0.5 / dx;
    for (let j = 0, o = 0; j < nz; j++) for (let i = 0; i < nx; i++, o++) {
      const l = i > 0 ? h[o - 1] : h[o], r = i < nx - 1 ? h[o + 1] : h[o], b = j > 0 ? h[o - nx] : h[o], f = j < nz - 1 ? h[o + nx] : h[o], k = o * 4;
      data[k] = half(h[o]); data[k + 1] = half((r - l) * inv); data[k + 2] = half((f - b) * inv); data[k + 3] = half(foam[o]);
    }
    this.texture.needsUpdate = true;
  }
  calm() { this.h.fill(0); this.v.fill(0); this.energy = 0; }
  dispose() { this.texture.dispose(); }
}

// ------------------------------------------------------------------ footprint

/** Outline of the water at full height, centred, in three axes (x, z). type: 'rect' | 'ellipse'. size: [width along x, depth along z]. */
export function outline(type, w, d, corner, n = 96) {
  const pts = [];
  if (type !== 'rect') { for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; pts.push([(Math.cos(a) * w) / 2, (Math.sin(a) * d) / 2]); } return pts; }
  const c = Math.min(corner, w / 2 - 1e-3, d / 2 - 1e-3), a = w / 2 - c, b = d / 2 - c, arc = (Math.PI / 2) * c, sides = [2 * b, arc, 2 * a, arc, 2 * b, arc, 2 * a, arc], total = sides.reduce((x, y) => x + y);
  for (let i = 0; i < n; i++) {
    let s = (i / n) * total, k = 0; while (s > sides[k]) s -= sides[k++];
    const t = s / Math.max(c, 1e-6);
    pts.push([[a + c, -b + s], [a + c * Math.cos(t), b + c * Math.sin(t)], [a - s, b + c], [-a - c * Math.sin(t), b + c * Math.cos(t)], [-a - c, b - s], [-a - c * Math.cos(t), -b - c * Math.sin(t)], [-a + s, -b - c], [a + c * Math.sin(t), -b - c * Math.cos(t)]][k]);
  }
  return pts;
}
const RINGS = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.58, 0.66, 0.73, 0.79, 0.84, 0.88, 0.915, 0.945, 0.967, 0.983, 0.993, 1];
function surfaceGeometry(pts) {
  const n = pts.length, pos = [], edge = [], idx = [];
  const nor = pts.map((p, i) => { const a = pts[(i + n - 1) % n], b = pts[(i + 1) % n], x = b[1] - a[1], z = -(b[0] - a[0]), l = Math.hypot(x, z) || 1, s = Math.sign(x * p[0] + z * p[1]) || 1; return [(x / l) * s, (z / l) * s]; });
  RINGS.forEach((r) => { for (let i = 0; i < n; i++) { const p = pts[i], m = nor[i]; pos.push(p[0] * r, 0, p[1] * r); edge.push(m[0], m[1], (1 - r) * Math.abs(p[0] * m[0] + p[1] * m[1])); } });
  for (let k = 0; k < RINGS.length - 1; k++) for (let i = 0; i < n; i++) { const j = (i + 1) % n, a = k * n + i, b = k * n + j, c = a + n, e = b + n; if (k > 0) idx.push(a, b, c); idx.push(b, e, c); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('aEdge', new THREE.Float32BufferAttribute(edge, 3)); g.setIndex(idx); g.setAttribute('normal', g.attributes.position);      // nobody reads it (short.js)
  return g;
}
let funnelGeo = null;
function funnelGeometry() {
  if (funnelGeo) return funnelGeo;
  const R = 40, S = 48, pos = [], edge = [], idx = [];
  for (let i = 0; i <= R; i++) for (let j = 0; j < S; j++) { const a = (j / S) * Math.PI * 2, r = (i / R) ** 1.8; pos.push(Math.cos(a) * r, 0, Math.sin(a) * r); edge.push(0, 0, 1); }
  for (let i = 0; i < R; i++) for (let j = 0; j < S; j++) { const k = (j + 1) % S, a = i * S + j, b = i * S + k, c = a + S, d = b + S; idx.push(a, b, c, b, d, c); }
  funnelGeo = new THREE.BufferGeometry();
  funnelGeo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); funnelGeo.setAttribute('aEdge', new THREE.Float32BufferAttribute(edge, 3)); funnelGeo.setIndex(idx); funnelGeo.setAttribute('normal', funnelGeo.attributes.position);
  return funnelGeo;
}
export function disposeBasinGeometry() { funnelGeo?.dispose(); funnelGeo = null; }

// ------------------------------------------------------------------ the look of the surface

const COMMON = /* glsl */`
uniform sampler2D uWave;
uniform vec4 uSize;         // width, depth of the footprint, scale at this level, water depth
uniform vec4 uVor;          // x, z, strength, core radius
uniform vec4 uVor2;         // radius of the fine patch, funnel depth, spin angle, 0
varying vec2 vFxL; varying vec3 vFxE; varying float vFxH;
vec2 fxUv( vec2 l ) { return l / uSize.xy + 0.5; }
/** Height of the heaps of foam (m) for an amount of foam. Lumps of 2 to 5 cm with smaller ones on them. */
float fxHeap( vec2 l, float f ) {
  vec4 a = fxN( vec3( l * 26.0, 1.0 ) ), b = fxN( vec3( l * 74.0, 5.0 ) );
  return smoothstep( 0.30, 1.1, f + 0.35 * a.x ) * min( f, 1.3 ) * ( 0.010 + 0.008 * a.y + 0.0030 * b.x );
}
float fxFunnel( float r ) { float q = r / uVor.w; return -uVor2.y / ( 1.0 + q * q ); }
`;
const V_N = /* glsl */`
vec2 fxLp = position.xz * uSize.z; vec3 fxEd = vec3( aEdge.xy, aEdge.z * uSize.z );
#ifdef FX_FUNNEL
  fxLp = uVor.xy + position.xz * uVor2.x; fxEd = vec3( 0.0, 0.0, 1.0 );
#endif
objectNormal = vec3( 0.0, 1.0, 0.0 );
vec4 fxW = textureLod( uWave, fxUv( fxLp ), 0.0 );
float fxFoam = fxW.a;
`;
const V_P = /* glsl */`
float fxVr = length( fxLp - uVor.xy );
vFxH = fxW.r + fxFunnel( fxVr ) + 0.0021 * exp( -fxEd.z / 0.0024 );
vFxH += fxHeap( fxLp, fxFoam ) * smoothstep( 0.0, 0.01, uSize.w );
transformed = vec3( fxLp.x, vFxH, fxLp.y ); vFxL = fxLp; vFxE = fxEd;
`;
const F_P = COMMON + /* glsl */`
uniform vec4 uImp;          // where water falls in: x, z, strength, radius
uniform vec4 uMood;         // fine ripples, cloudiness 1/m, soap 0..1, swirl of the whole surface
uniform vec3 uSigma; uniform float uScatter; uniform float uTime;
uniform sampler2D uBubble;
uniform mat3 normalMatrix;
float fxAir = 0.0, fxFoamT = 0.0, fxPit = 1.0; vec2 fxGrad = vec2( 0.0 ); vec4 fxBub = vec4( 0.5, 0.5, 0.0, 0.0 );
`;
const F_N = /* glsl */`
{
  float vr = length( vFxL - uVor.xy );
  #ifndef FX_FUNNEL
    if ( uVor.z > 0.02 && vr < uVor2.x * 0.985 ) discard;
  #endif
  if ( vFxH < -uSize.w ) discard;                                                             // the funnel has reached the drain: open hole
  vec4 w = textureLod( uWave, fxUv( vFxL ), 0.0 );
  vec2 g = w.gb;
  vec3 q = vec3( vFxL * 70.0, uTime * 1.6 );
  vec4 n1 = fxN( q ), n2 = fxN( vec3( vFxL.yx * 190.0, uTime * 3.1 ) );
  g += ( n1.xy * 0.09 + n2.xy * 0.10 ) * uMood.x;
  if ( uImp.z > 0.002 ) {                                                                      // rings and boiling water around the stream
    vec2 d = vFxL - uImp.xy; float r = length( d ) + 1e-4; vec2 e = d / r;
    float fall = uImp.z * exp( -r / ( uImp.w * 3.2 ) );
    g += e * fall * ( 0.30 * sin( r * 460.0 - uTime * 62.0 + n1.z * 2.6 ) + 0.18 * sin( r * 900.0 - uTime * 97.0 + n2.z * 3.0 ) );
    g += ( n2.zw * 0.55 + n1.zw * 0.45 ) * uImp.z * smoothstep( uImp.w * 2.0, uImp.w * 0.3, r );
    g -= e * 0.9 * uImp.z * smoothstep( uImp.w, uImp.w * 0.3, r );
    // air that the stream drags along: a milky core that thins out in streaks, single bubbles further out
    float far = ( r + ( 0.7 * n1.w + 0.35 * n2.y ) * uImp.w * 0.8 ) / ( uImp.w * 1.5 ), milk = exp( -far * far );
    vec4 bb = texture2D( uBubble, vFxL * 38.0 - e * fract( uTime * 0.7 ) * 0.02 ); float lone = smoothstep( 0.55, 0.8, bb.a ) * smoothstep( 0.45, 0.1, abs( far - 1.4 ) );
    fxAir = clamp( uImp.z * ( milk * ( 0.62 + 0.45 * n2.x ) + 0.30 * lone ) * smoothstep( 0.002, 0.025, uSize.w ), 0.0, 0.72 );
    g += ( bb.xy - 0.5 ) * 0.9 * uImp.z * ( 0.6 * milk + lone );
  }
  if ( uVor.z > 0.02 ) {
    vec2 d = vFxL - uVor.xy; float r = max( vr, 1e-4 ), c = r / uVor.w, k = 1.0 + c * c; vec2 e = d / r;
    g += e * 2.0 * uVor2.y * r / ( uVor.w * uVor.w * k * k );
    float a = atan( d.y, d.x );
    float arm = sin( 3.0 * a + 7.0 * log( r + 0.004 ) + uVor2.z * 1.4 + n1.x ) + 0.6 * sin( 7.0 * a + 13.0 * log( r + 0.004 ) + uVor2.z * 2.3 );
    g += ( e * 0.8 + vec2( -e.y, e.x ) * 0.5 ) * arm * 0.10 * uVor.z * smoothstep( 0.11, 0.015, r );
  }
  if ( uMood.w > 0.01 ) {                                                                      // the whole bowl turns
    float r = length( vFxL ), a = atan( vFxL.y, vFxL.x ), b = 4.0 * a + 22.0 * r - uTime * 9.0;
    vec4 m = fxN( vec3( cos( a - uTime * 3.0 ) * 3.0, sin( a - uTime * 3.0 ) * 3.0, r * 60.0 ) );
    float mid = smoothstep( 0.0, 0.06, r );
    g += ( normalize( vFxL + 1e-4 ) * sin( b + m.x * 2.0 ) * mid + mix( n1.xy, m.yz, mid ) ) * 0.30 * uMood.w;
    fxAir = max( fxAir, clamp( uMood.w * ( -0.05 + 0.8 * mix( n1.w, m.w, mid ) + 0.35 * n2.w ), 0.0, 0.42 ) );
  }
  g += vFxE.xy * 0.9 * exp( -max( vFxE.z, 0.0 ) / 0.0022 );                                    // water climbs the wall a little
  float f = w.a;
  if ( f > 0.03 ) {                                                                            // foam: many small lenses, white where they pile up
    vec4 b1 = texture2D( uBubble, vFxL * 17.0 ), b2 = texture2D( uBubble, vFxL.yx * 41.0 + 0.37 );
    float clump = f + 0.3 * n1.w + 0.22 * fxN( vec3( vFxL * 24.0, 4.0 ) ).y;
    fxFoamT = smoothstep( 0.22, 0.34, clump );
    float thick = smoothstep( 0.35, 0.95, clump ), big = smoothstep( 0.50, 0.80, b1.a ) * smoothstep( -0.05, 0.45, fxN( vec3( vFxL * 31.0, 9.0 ) ).x );      // large bubbles come in groups
    vec2 bn = mix( ( b1.xy - 0.5 ) * 1.7, ( b2.xy - 0.5 ) * 1.1 + ( b1.xy - 0.5 ) * ( 0.5 + 0.9 * big ), thick );
    fxBub = vec4( bn, mix( b1.b, b2.b, 0.4 ), thick );
    float h0 = fxHeap( vFxL, f ); vec2 lump = vec2( fxHeap( vFxL + vec2( 0.002, 0.0 ), textureLod( uWave, fxUv( vFxL + vec2( 0.002, 0.0 ) ), 0.0 ).a ) - h0, fxHeap( vFxL + vec2( 0.0, 0.002 ), textureLod( uWave, fxUv( vFxL + vec2( 0.0, 0.002 ) ), 0.0 ).a ) - h0 ) / 0.002;
    fxPit = mix( 1.0, ( 0.62 + 0.38 * smoothstep( 0.0, 0.015, h0 ) ) * ( 1.0 - 0.30 * big * ( 1.0 - b1.b ) ), thick );        // valleys get less light, large bubbles are windows into the heap
    g = mix( g, clamp( lump * 0.7, -0.8, 0.8 ) - bn * mix( 1.0, 0.55, thick ), fxFoamT * 0.9 );
  }
  fxGrad = g;
  normal = normalize( normalMatrix * vec3( -g.x, 1.0, -g.y ) );
  if ( !gl_FrontFacing ) normal = -normal;
  nonPerturbedNormal = normalize( normalMatrix * vec3( 0.0, 1.0, 0.0 ) );
}
`;
const F_O = /* glsl */`
{
  vec3 fxV = normalize( vViewPosition ), fxUp = normalize( normalMatrix * vec3( 0.0, 1.0, 0.0 ) );
  bool below = dot( fxV, fxUp ) < 0.0;
  float fxNV = abs( dot( normal, fxV ) );
  vec3 r1 = below ? refract( -fxV, normal, 1.333 ) : refract( -fxV, normal, 0.75 );
  if ( dot( r1, r1 ) < 0.01 ) r1 = reflect( -fxV, normal );
  float deep = max( uSize.w + min( vFxH, 0.0 ), 0.0006 );
  float way = below ? 0.3 : deep / max( dot( r1, -fxUp ), 0.25 );
  vec3 bg = fxBehind( -vViewPosition, r1, way );
  float sc = 1.0 - ( 1.0 - fxAir ) * exp( -( uMood.y + uScatter * 500.0 ) * way );
  float F = fxFresnel( fxNV );
  vec4 water = fxWater( totalSpecular, totalDiffuse, sc, bg, exp( -uSigma * way ), F, 1.0 );
  if ( fxFoamT > 0.001 ) {
    // one layer: clear domes with bright walls. A heap: white with soft shadows between the bubbles
    float body = mix( 0.10 + 0.75 * fxBub.z, 0.95, fxBub.w );
    float shade = fxPit * mix( 1.0, 0.86 + 0.14 * smoothstep( 0.0, 0.5, 1.0 - length( fxBub.xy ) ), fxBub.w );
    vec4 foam = fxWater( totalSpecular * ( 1.0 - 0.5 * fxBub.w ), totalDiffuse * shade, body, bg, vec3( 1.0 ), F, 1.0 );
    water = mix( water, foam, fxFoamT );
  }
  gl_FragColor = water;
}
`;

function surfaceMaterial(fx, uniforms, liquid, funnel) {
  return physical(funnel ? 'basinfunnel' : 'basin', {
    params: { color: new THREE.Color(...liquid.albedo), roughness: 0.03, ior: 1.333, side: THREE.DoubleSide },
    defines: funnel ? { FX_FUNNEL: 1 } : {}, premultiplied: true,
    uniforms: { ...fx.grab.uniforms, ...uniforms, uNoise3: { value: noiseTexture() }, uBubble: { value: bubbleTexture() }, uTime: fx.time },
    vPars: `attribute vec3 aEdge;\n${GLSL_NOISE3}\n${COMMON}`, vNormal: V_N, vPos: V_P,
    fPars: GLSL_NOISE3 + GLSL_WATER + F_P, fNormal: F_N, fOut: F_O,
  });
}

// ------------------------------------------------------------------ the basin

/**
 * node: its origin is the lowest point of the basin (or give shape.floor in metres). Only its yaw is used.
 * shape: 'rect' | 'ellipse' | 'bowl' or {type, size: [w (x), d (Blender y)], depth, corner, taper, floor, center: [x, y] Blender axes}
 * max: litres up to the overflow. drain: litres per second when open, or {rate, at: [x, y] Blender axes, radius}
 */
export class Basin {
  constructor(fx, node, { shape = 'rect', max, drain = 0.4, open = false, level = 0, liquid = 'water', soap = 0, onOverflow = null, sound = true } = {}) {
    this.fx = fx; this.node = node?.isObject3D ? node : null; this.kind = 'basin'; this.liquid = fx.liquidOf(liquid); this.onOverflow = onOverflow;
    const s = typeof shape === 'string' ? { type: shape } : { type: 'rect', ...shape }, box = !s.size && this.node ? localBox(this.node) : null;
    const [w, d] = s.size ?? (box ? [(box.max.x - box.min.x) * 0.94, (box.max.z - box.min.z) * 0.94] : [0.5, 0.4]);
    this.w = w; this.d = d; this.depth = s.depth ?? (box ? (box.max.y - box.min.y) * 0.95 : 0.2); this.floor = s.floor ?? 0; this.type = s.type; this.bowl = s.type === 'bowl';
    this.center = new THREE.Vector3(s.center?.[0] ?? 0, 0, -(s.center?.[1] ?? 0)); this.taper = s.taper ?? 0.9;
    this.shapeArea = this.type === 'rect' ? w * d - (4 - Math.PI) * Math.min(s.corner ?? 0.03, w / 2) ** 2 : (Math.PI * w * d) / 4;
    this.table = new Float32Array(33);                                       // volume (m3) up to each height
    for (let i = 1; i <= 32; i++) { const h = ((i - 0.5) / 32) * this.depth, k = this.scaleAt(h); this.table[i] = this.table[i - 1] + (this.shapeArea * k * k * this.depth) / 32; }
    this.max = max ?? this.table[32] * 1000 * 0.92;
    const dr = typeof drain === 'object' && drain ? drain : { rate: +drain || 0.4 };
    this.rate = dr.rate ?? 0.4; this.drainAt = [dr.at?.[0] ?? 0, -(dr.at?.[1] ?? 0)]; this.drainR = dr.radius ?? 0.022;
    this._open = +open; this.litres = clamp(level) * this.max; this.soap = soap; this.cloud = 0; this.swirl = 0; this.vortex = 0; this.spin = 0;
    this.inflow = 0; this.hitX = 0; this.hitZ = 0; this.hitT = -1; this.hitS = 0; this.hitR = 0.012; this.turb = 0; this.h = 0; this.dirty = true; this.world = new THREE.Vector3();
    this.waves = new WaveField(w, d);
    this.pts = outline(this.type === 'rect' ? 'rect' : 'ellipse', w, d, s.corner ?? 0.03); this.geometry = surfaceGeometry(this.pts);
    const u = this.u = {
      uWave: { value: this.waves.texture }, uSize: { value: new THREE.Vector4(w, d, 1, 0) }, uVor: { value: new THREE.Vector4(this.drainAt[0], this.drainAt[1], 0, 0.012) },
      uVor2: { value: new THREE.Vector4(0.07, 0, 0, 0) }, uImp: { value: new THREE.Vector4() }, uMood: { value: new THREE.Vector4() }, ...liquidUniforms(this.liquid),
    };
    this.mat = surfaceMaterial(fx, u, this.liquid, false); this.fmat = surfaceMaterial(fx, u, this.liquid, true);
    this.mesh = worldMesh(this.geometry, this.mat, 1); this.funnel = worldMesh(funnelGeometry(), this.fmat, 1);
    this.mesh.onBeforeRender = this.funnel.onBeforeRender = fx.grab.hook;
    this.mesh.boundingSphere.radius = Math.hypot(w, d) / 2 + 0.03; this.funnel.boundingSphere.radius = 0.12;
    fx.root.add(this.mesh, this.funnel); fx.receivers.add(this); fx.live.add(this);
    this.gurgle = sound ? new Loop(fx.sys, ['drain', 'drain_gurgle'], this.world) : null;
    this.place(); this.setHeight();
  }
  scaleAt(h) {
    const t = clamp(h / this.depth);
    if (this.bowl) return Math.max(0.12, Math.sqrt(Math.max(0, 1 - (1 - t) ** 2.2)));
    return lerp(this.taper, 1, t) * (1 - 0.12 * Math.exp(-h / 0.012));                 // rounded bottom edge
  }
  heightOf(m3) {
    const T = this.table; let i = 1; while (i < 32 && T[i] < m3) i++;
    return ((i - 1 + clamp((m3 - T[i - 1]) / (T[i] - T[i - 1]), 0, 1.4)) / 32) * this.depth;
  }
  place() {
    const n = this.node; if (n) { n.updateWorldMatrix(true, false); n.matrixWorld.decompose(this.world, _yaw, _v); _e.setFromQuaternion(_yaw, 'YXZ'); this.yaw = _e.y; } else this.yaw = 0;
    this.cos = Math.cos(this.yaw); this.sin = Math.sin(this.yaw);
    this.world.x += this.center.x * this.cos + this.center.z * this.sin; this.world.z += -this.center.x * this.sin + this.center.z * this.cos; this.world.y += this.floor;
  }
  setHeight() {
    this.h = this.heightOf(this.litres / 1000);
    const k = this.scaleAt(this.h) * (this.bowl ? 1.03 : 1); this.u.uSize.value.set(this.w, this.d, k, this.h);      // in a bowl it reaches a little into the china, so that waves leave no gap
    _yaw.setFromAxisAngle(_v.set(0, 1, 0), this.yaw); _v.set(this.world.x, this.world.y + this.h, this.world.z);
    for (const m of [this.mesh, this.funnel]) { m.matrix.compose(_v, _yaw, _s); m.matrixWorldNeedsUpdate = true; }
    this.funnel.boundingSphere.center.set(this.drainAt[0], -this.h * 0.4, this.drainAt[1]);
  }
  // ---- public
  /** 0..1 of max. */
  get level() { return this.litres / this.max; }
  set level(v) { this.litres = clamp(v) * this.max; this.dirty = true; }
  /** Metres of water. */
  get height() { return this.h; }
  get surfaceY() { return this.world.y + this.h; }
  /** Plug: true/false or 0..1. */
  get open() { return this._open > 0; }
  set open(v) { this._open = clamp(+v); }
  add(litres, liquid) {
    if (liquid && litres > 0 && liquid !== this.liquid) this.tint(this.fx.mix(this.liquid, this.litres, liquid, litres));
    this.litres = Math.max(0, this.litres + litres); this.dirty = true;
    if (this.litres > this.max) { const over = this.litres - this.max; this.litres = this.max; this.onOverflow?.(over); }
  }
  tint(l) { this.liquid = l; applyLiquid(this.mat, l); applyLiquid(this.fmat, l); }
  /** Something dips in or moves through the water at a world point. speed m/s, radius m. */
  disturb(point, speed = 0.4, radius = 0.03) { const p = this.local(point); if (this.litres > 0.02 && this.inside(p[0], p[1])) { this.waves.push(p[0], p[1], speed, radius); this.turb = Math.min(1, this.turb + Math.abs(speed) * 0.3); } }
  // ---- used by streams and drops
  local(p) { const x = p.x - this.world.x, z = p.z - this.world.z; return [x * this.cos - z * this.sin, x * this.sin + z * this.cos]; }
  inside(x, z, k = this.scaleAt(this.h) * 1.02) {
    const a = Math.abs(x) / k, b = Math.abs(z) / k;
    return this.type === 'rect' ? a < this.w / 2 && b < this.d / 2 : (a / (this.w / 2)) ** 2 + (b / (this.d / 2)) ** 2 < 1;
  }
  catches(p) { const [x, z] = this.local(p); return this.inside(x, z, 1.02) && p.y > this.world.y - 0.05 && p.y < this.world.y + this.depth + 0.6; }
  accept(m3, p, speed, liquid, r = 0.005, steady = false) {
    this.add(m3 * 1000, liquid); this.inflow += m3;
    const [x, z] = this.local(p);
    if (steady) { this.hitX = x; this.hitZ = z; this.hitT = 0.12; this.hitS = clamp(speed / 2.4) * clamp(r / 0.0035, 0.3, 1.3); this.hitR = clamp(r * 3.4, 0.006, 0.05); } else if (this.h > 0.002) this.waves.push(x, z, clamp(speed, 0, 3) * clamp(r / 0.003, 0.05, 2) * 0.16, Math.max(r * 2, 0.006));
  }
  update(dt) {
    if (this.node) { const y = this.yaw, a = this.world.x, b = this.world.y, c = this.world.z; this.place(); if (Math.abs(a - this.world.x) + Math.abs(b - this.world.y) + Math.abs(c - this.world.z) + Math.abs(y - this.yaw) > 1e-5) this.dirty = true; }
    const flowIn = this.inflow; this.inflow = 0;
    if (this._open > 0 && this.litres > 0) {                              // Torricelli, a bit of film stays and creeps out
      const q = this._open * this.rate * Math.sqrt(clamp(this.h / 0.12, 0.015, 2));
      this.litres = Math.max(0, this.litres - q * dt); this.dirty = true;
    }
    if (this.dirty) { this.setHeight(); this.dirty = false; }
    const wet = this.litres > 0.004 && this.h > 0.0004, { u, waves } = this;
    this.hitT -= dt; const hit = this.hitT > 0 ? this.hitS : 0;
    // funnel: grows when the water gets shallow, a stream that stirs the water breaks it
    const want = wet && this._open > 0.3 && this.h > 0.003 ? smoothstep(0.16, 0.05, this.h) * (1 - 0.7 * clamp(hit * 1.5)) : 0;
    this.vortex = ease(this.vortex, want, dt, want > this.vortex ? 1.3 : 0.5);
    this.spin += dt * (4 + 9 * this.vortex); this.turb *= Math.exp(-dt * 0.9);
    this.cloud = ease(this.cloud, this.soap * 1.6, dt, 6);
    const shown = wet && this.fx.near(this.world, 14);
    this.mesh.visible = shown; this.funnel.visible = shown && this.vortex > 0.02;
    this.gurgle?.set(wet && this._open > 0 ? clamp(0.12 + 0.6 * this.vortex * smoothstep(0.05, 0.006, this.h)) : 0, lerp(0.85, 1.25, 1 - clamp(this.h / 0.1)));
    if (!wet) { if (waves.energy || waves.foamSum > 0) { waves.calm(); waves.foam.fill(0); waves.foamSum = 0; } return; }
    if (hit > 0.01) {
      const t = this.fx.time.value;
      waves.push(this.hitX, this.hitZ, hit * (0.10 + 0.34 * noise1(t * 17, 1)), this.hitR * 1.2);
      waves.push(this.hitX + noise1(t * 11, 2) * this.hitR, this.hitZ + noise1(t * 13, 3) * this.hitR, hit * 0.4 * noise1(t * 23, 4), this.hitR * 0.8);
      if (this.soap > 0.02) waves.addFoam(this.hitX + noise1(t * 5, 6) * 0.04, this.hitZ + noise1(t * 6, 7) * 0.04, dt * 2.6 * this.soap * hit, 0.030);
    }
    if (this.swirl > 0.01) for (let i = 0; i < 2; i++) { const a = this.spin * 1.7 + i * 3.1, r = 0.33; waves.push(Math.cos(a) * this.w * r, Math.sin(a) * this.d * r, this.swirl * 0.10, 0.04); }
    if (this.vortex > 0.05) waves.push(this.drainAt[0], this.drainAt[1], 0.05 * this.vortex * (1 + noise1(this.fx.time.value * 9, 5)), 0.02);
    const active = waves.energy > 1.5e-5 || hit > 0.01 || this.swirl > 0.01, foamy = waves.foamSum > 0.0005;
    if (shown && (active || foamy)) {
      waves.acc = Math.min(waves.acc + dt, 4 / 120); while (waves.acc >= 1 / 120) { waves.step(this.h); waves.acc -= 1 / 120; }
      waves.facc += dt;
      if (foamy && waves.facc > 1 / 30) { waves.drift(waves.facc, hit > 0.01 ? [this.hitX, this.hitZ, hit] : null, this.vortex > 0.05 ? [...this.drainAt, this.vortex] : null, this.soap > 0.02 ? 240 : 40); waves.facc = 0; }
      waves.upload(); this.quiet = false;
    } else if (!this.quiet) { waves.calm(); waves.upload(); this.quiet = true; }
    this.mesh.userData.reactive = active || this.vortex > 0.02 || this.turb > 0.03;
    const f = Math.min(this.h * 1.25, 0.055) * smoothstep(0, 0.6, this.vortex);
    u.uVor.value.set(this.drainAt[0], this.drainAt[1], this.vortex, lerp(0.007, 0.013, clamp(this.h / 0.08)));
    u.uVor2.value.set(Math.min(0.08, Math.min(this.w, this.d) * 0.42), f, this.spin, 0);
    const e = u.uImp.value; e.x = this.hitX; e.y = this.hitZ; e.z = ease(e.z, hit, dt, 0.09); e.w = this.hitR;
    const calmDepth = clamp(this.h / 0.012, 0.25, 1);
    u.uMood.value.set(clamp(this.turb + hit * 0.7 + this.swirl + (flowIn > 0 ? 0.05 : 0)) * calmDepth + 0.004, this.cloud, this.soap, this.swirl);
  }
  dispose() {
    this.gurgle?.stop(); this.fx.receivers.delete(this); this.fx.live.delete(this);
    this.mesh.removeFromParent(); this.funnel.removeFromParent(); this.geometry.dispose(); this.mat.dispose(); this.fmat.dispose(); this.waves.dispose();
  }
}

// ------------------------------------------------------------------ toilet

/** Sheet of water that runs down the inside of the bowl in a spiral. */
function washMaterial(fx, u) {
  return physical('rimwash', {
    params: { color: 0xffffff, roughness: 0.04, ior: 1.333, side: THREE.DoubleSide, depthWrite: false }, premultiplied: true,
    uniforms: { ...fx.grab.uniforms, uTime: fx.time, uNoise3: { value: noiseTexture() }, ...u },
    vPars: 'varying vec3 vFxW; varying vec3 vFxAt; varying vec3 vFxDn;',
    vPos: 'vFxW = position; vFxAt = normalize( normalMatrix * cross( vec3( 0.0, 1.0, 0.0 ), normal ) ); vFxDn = normalize( normalMatrix * cross( normal, cross( vec3( 0.0, 1.0, 0.0 ), normal ) ) );',
    fPars: `${GLSL_NOISE3}${GLSL_WATER} varying vec3 vFxW; varying vec3 vFxAt; varying vec3 vFxDn; uniform float uTime; uniform vec4 uWash; float fxC = 0.0, fxA = 0.0;`,
    fNormal: `{
  float a = atan( vFxW.z, vFxW.x ), dn = ( uWash.y - vFxW.y ) / max( uWash.y - uWash.z, 0.01 );
  float sw = a + 1.5 * dn - uTime * 2.4;                                         // the jets point sideways, so the sheet spirals down
  vec4 n = fxN( vec3( cos( sw ) * 4.0, sin( sw ) * 4.0, dn * 3.0 - uTime * 5.0 ) ), m = fxN( vec3( cos( sw ) * 11.0, sin( sw ) * 11.0, dn * 5.0 - uTime * 9.0 ) );
  fxC = uWash.x * smoothstep( -0.1, 0.5, uWash.x * 1.5 - 0.55 + n.x * 0.7 + m.x * 0.35 ) * smoothstep( 0.0, 0.05, dn );
  fxA = clamp( 0.16 + 0.55 * m.y + 0.3 * n.y, 0.0, 0.8 ) * uWash.x;
  normal = normalize( normal + vFxAt * ( n.z * 0.7 + m.z * 0.6 ) + vFxDn * m.w * 0.35 );
}`,
    fOut: `{ vec3 fxV = normalize( vViewPosition ); vec3 r1 = refract( -fxV, normal, 0.75 );
  gl_FragColor = fxWater( totalSpecular, totalDiffuse, fxA, fxBehind( -vViewPosition, r1, 0.02 ), vec3( 1.0 ), fxFresnel( abs( dot( normal, fxV ) ) ), fxC ); }`,
  });
}

/**
 * Toilet bowl. {flush(), busy, level, basin}. node: lowest point of the water trap. shape like a basin of type 'bowl'.
 * A flush is a fixed sequence of about 9 s: rim jets, rising swirl, siphon pulls everything down, refill.
 */
export class Toilet {
  constructor(fx, node, { shape = {}, max = 9, rest = 0.45, sound = true } = {}) {
    this.fx = fx; this.rest = rest; this.t = -1; this.sound = sound;
    this.basin = new Basin(fx, node, { shape: { type: 'bowl', size: [0.3, 0.38], depth: 0.2, ...shape }, max, drain: { rate: 0 }, level: rest, sound: false });
    const b = this.basin, S = 72, R = 12, pos = [], nor = [], idx = []; this.wash = { uWash: { value: new THREE.Vector4(0, b.depth * 0.97, 0, 0) } };
    for (let i = 0; i <= R; i++) for (let j = 0; j <= S; j++) {
      const h = lerp(b.depth * 0.97, b.depth * 0.1, i / R), k = b.scaleAt(h) * 0.985, p = b.pts[Math.round((j / S) * 96) % 96], k2 = b.scaleAt(h + 0.004) * 0.985;
      pos.push(p[0] * k, h, p[1] * k); const l = Math.hypot(p[0], p[1]); _v.set(-p[0] / l, ((k2 - k) * l) / 0.004, -p[1] / l).normalize(); nor.push(_v.x, _v.y, _v.z);
    }
    for (let i = 0; i < R; i++) for (let j = 0; j < S; j++) { const a = i * (S + 1) + j, c = a + S + 1; idx.push(a, a + 1, c, a + 1, c + 1, c); }
    const g = this.geometry = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(idx);
    this.material = washMaterial(fx, this.wash); this.mesh = worldMesh(g, this.material, 0); this.mesh.onBeforeRender = fx.grab.hook;
    this.mesh.boundingSphere.set(_v.set(0, b.depth / 2, 0), Math.hypot(b.w, b.d, b.depth) / 2 + 0.02); fx.root.add(this.mesh); fx.live.add(this);
  }
  get busy() { return this.t >= 0; }
  get level() { return this.basin.level; }
  set level(v) { this.basin.level = v; }
  flush() { if (this.busy) return false; this.t = 0; if (this.sound) play(this.fx.sys, 'toilet_flush', this.basin.world, 1); return true; }
  update(dt) {
    if (this.t < 0) return;
    const b = this.basin, t = (this.t += dt), r = this.rest;
    const jets = smoothstep(0.1, 0.45, t) * (1 - smoothstep(3.6, 4.8, t)) + 0.22 * smoothstep(5, 5.6, t) * (1 - smoothstep(7.6, 8.8, t));
    const swirl = smoothstep(0.25, 0.9, t) * (1 - smoothstep(3.3, 4.6, t)) + 0.12 * smoothstep(5, 6, t) * (1 - smoothstep(7.4, 8.6, t));
    let level;                                                              // litres follow the script: up, siphon down with a last gulp, refill
    if (t < 1.4) level = lerp(r, Math.min(r * 1.55, 0.95), smoothstep(0.3, 1.4, t));
    else if (t < 4.2) level = lerp(Math.min(r * 1.55, 0.95), 0.05, smoothstep(1.4, 4.0, t));
    else level = lerp(0.05, r, smoothstep(4.8, 8.8, t));
    b.level = level; b.swirl = swirl; this.wash.uWash.value.x = clamp(jets); this.wash.uWash.value.z = b.h;
    if (t > 1.6 && t < 4.2) b.vortex = smoothstep(1.6, 2.6, t);
    this.mesh.matrix.copy(b.mesh.matrix); this.mesh.matrix.elements[13] = b.world.y; this.mesh.matrixWorldNeedsUpdate = true;
    this.mesh.visible = jets > 0.02 && this.fx.near(b.world, 10);
    if (t > 9) { this.t = -1; b.swirl = 0; b.level = r; this.mesh.visible = false; this.wash.uWash.value.x = 0; }
  }
  dispose() { this.basin.dispose(); this.fx.live.delete(this); this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}
