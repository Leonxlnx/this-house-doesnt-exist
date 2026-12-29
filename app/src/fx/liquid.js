// Liquid inside a mug, glass, pan, bottle or jug. The container is a body of revolution around its local up axis.
// The surface is a plane that a damped oscillator tilts (sloshing); volume is conserved by finding the plane's height.
import * as THREE from 'three';
import { DOWN, G, GLSL_NOISE3, GLSL_WATER, Loop, bubbleTexture, clamp, ease, isShown, lerp, localBox, noiseTexture } from './util.js';
import { physical } from './short.js';
import { Stream, applyLiquid, liquidUniforms } from './stream.js';

// ------------------------------------------------------------------ what liquids look like

/** sigma: absorption per metre (rgb), scatter: 0 clear .. 1 milk, albedo: colour of the scattered light, nu: viscosity relative to water. */
export const LIQUIDS = {
  water: { sigma: [0.35, 0.07, 0.05], scatter: 0, albedo: [0.9, 0.9, 0.9], nu: 1 },
  soapy: { sigma: [0.4, 0.1, 0.08], scatter: 0.004, albedo: [0.85, 0.87, 0.88], nu: 1.3 },
  coffee: { sigma: [120, 340, 820], scatter: 0.0015, albedo: [0.1, 0.045, 0.018], nu: 1.2 },
  espresso: { sigma: [300, 760, 1500], scatter: 0.008, albedo: [0.12, 0.055, 0.022], nu: 1.6 },
  latte: { sigma: [6, 22, 60], scatter: 0.8, albedo: [0.6, 0.37, 0.2], nu: 1.6 },
  tea: { sigma: [9, 52, 210], scatter: 0.001, albedo: [0.4, 0.16, 0.05], nu: 1 },
  milk: { sigma: [0.4, 0.8, 2.2], scatter: 1, albedo: [0.86, 0.84, 0.77], nu: 2 },
  cream: { sigma: [0.4, 0.9, 3], scatter: 1, albedo: [0.87, 0.83, 0.73], nu: 9 },
  juice: { sigma: [2, 20, 240], scatter: 0.55, albedo: [0.86, 0.42, 0.035], nu: 2.2 },          // orange, with pulp
  apple_juice: { sigma: [3, 16, 95], scatter: 0.002, albedo: [0.7, 0.4, 0.08], nu: 1.3 },
  wine: { sigma: [38, 420, 330], scatter: 0.002, albedo: [0.2, 0.01, 0.02], nu: 1.4 },
  white_wine: { sigma: [1.2, 2.6, 15], scatter: 0, albedo: [0.7, 0.62, 0.3], nu: 1.3 },
  beer: { sigma: [5, 20, 85], scatter: 0.002, albedo: [0.7, 0.42, 0.1], nu: 1.5 },
  cola: { sigma: [70, 210, 520], scatter: 0.002, albedo: [0.12, 0.05, 0.02], nu: 1.2 },
  oil: { sigma: [2.2, 7.5, 40], scatter: 0, albedo: [0.7, 0.55, 0.1], nu: 60 },
  honey: { sigma: [6, 42, 260], scatter: 0.004, albedo: [0.7, 0.35, 0.05], nu: 5000 },
  dish_soap: { sigma: [55, 9, 32], scatter: 0.002, albedo: [0.1, 0.5, 0.25], nu: 500 },
  detergent: { sigma: [60, 24, 3], scatter: 0.004, albedo: [0.1, 0.25, 0.7], nu: 120 },
  soup: { sigma: [3, 26, 160], scatter: 0.7, albedo: [0.72, 0.26, 0.05], nu: 40 },
};
LIQUIDS.orange_juice = LIQUIDS.juice; LIQUIDS.wine_red = LIQUIDS.red_wine = LIQUIDS.wine; LIQUIDS.olive_oil = LIQUIDS.oil;

const cache = new Map(), tmpC = new THREE.Color();
/** Name, a full record, or any CSS colour / 0xrrggbb with opacity 0..1 -> record (always the same object for the same input). */
export function liquidOf(x, opacity, viscosity) {
  if (x == null) return LIQUIDS.water;
  if (typeof x === 'object' && x.sigma) return x;
  const named = typeof x === 'string' ? LIQUIDS[x.toLowerCase().replace(/[ -]/g, '_')] : null;
  if (named && opacity == null && viscosity == null) return named;
  const key = `${x?.isColor ? x.getHex() : x}|${opacity}|${viscosity}`;
  if (cache.has(key)) return cache.get(key);
  let r;
  if (named) r = { ...named, scatter: opacity != null ? opacity ** 3 : named.scatter, nu: viscosity ?? named.nu };
  else {
    try { if (Array.isArray(x)) tmpC.setRGB(...x); else tmpC.set(x); } catch { tmpC.set(0xffffff); }
    const a = [tmpC.r, tmpC.g, tmpC.b].map((v) => clamp(v, 0.004, 0.92)), o = opacity ?? 0.5;
    r = { sigma: a.map((v) => -Math.log(v) * lerp(10, 110, o)), scatter: o ** 3, albedo: a, nu: viscosity ?? 1.2 };   // the colour is what 1 to 10 cm of it look like
  }
  cache.set(key, r); return r;
}
/** Mixture by volume. */
export function mixLiquids(a, va, b, vb) {
  const t = vb / Math.max(va + vb, 1e-12);
  if (t < 1e-4) return a; if (t > 0.9995) return b;
  const sigma = a.sigma.map((v, i) => lerp(v, b.sigma[i], t)), scatter = lerp(a.scatter, b.scatter, t);
  // colour of a thick layer after Kubelka and Munk: it depends on absorption / scattering, so coffee turns a little milk brown and does not stay white
  const own = (l, i) => ((1 - l.albedo[i]) ** 2 / (2 * l.albedo[i])) * l.scatter * 900, S = Math.max(scatter * 900, 0.05);
  const albedo = sigma.map((_, i) => { const k = (lerp(Math.max(own(a, i), a.sigma[i]), Math.max(own(b, i), b.sigma[i]), t)) / S; return clamp(1 + k - Math.sqrt(k * k + 2 * k), 0.004, 0.95); });
  return { sigma, scatter, albedo, nu: Math.exp(lerp(Math.log(a.nu), Math.log(b.nu), t)) };
}

// ------------------------------------------------------------------ shape of the inside

/** Profile of a body of revolution: radius over height, evenly sampled. */
export class Vessel {
  /** points: [[radius, y], ...] bottom to top, metres, in the node's local frame (y up). */
  constructor(points) {
    const p = points.map(([r, y]) => [Math.max(r, 1e-4), y]).sort((a, b) => a[1] - b[1]);
    this.y0 = p[0][1]; this.y1 = p[p.length - 1][1]; this.H = Math.max(this.y1 - this.y0, 1e-3); this.n = 28;
    this.r = new Float32Array(this.n + 1);
    for (let i = 0; i <= this.n; i++) {
      const y = this.y0 + (i / this.n) * this.H; let k = 0; while (k < p.length - 2 && p[k + 1][1] < y) k++;
      const a = p[k], b = p[Math.min(k + 1, p.length - 1)]; this.r[i] = lerp(a[0], b[0], clamp((y - a[1]) / Math.max(b[1] - a[1], 1e-6)));
    }
    this.volume = this.below(1e3, 0, 1); this.rim = this.r[this.n]; this.R = Math.max(...this.r);
  }
  radius(y) { const t = clamp((y - this.y0) / this.H) * this.n, i = Math.min(Math.floor(t), this.n - 1); return lerp(this.r[i], this.r[i + 1], t - i); }
  /** Volume on the lower side of the plane n.p = d, where n = (m, 0, ny) in (horizontal, up), m >= 0. m3 */
  below(d, m, ny) {
    let sum = 0; const { n, r, y0, H } = this, dy = H / n;
    for (let i = 0; i < n; i++) {
      const R = (r[i] + r[i + 1]) / 2, y = y0 + (i + 0.5) * dy, e = d - ny * y;
      if (m < 1e-4) { sum += e >= 0.5 * dy ? Math.PI * R * R : e > -0.5 * dy ? Math.PI * R * R * (e / dy + 0.5) : 0; continue; }
      const c = clamp(e / m / R, -1, 1);                              // share of the circle with x < c R
      sum += R * R * (Math.PI - Math.acos(c) + c * Math.sqrt(1 - c * c));
    }
    return sum * dy;
  }
  /** The plane height d that holds volume v. */
  plane(v, m, ny) {
    const span = Math.abs(m) * this.R + 1e-4; let a = Math.min(ny * this.y0, ny * this.y1) - span, b = Math.max(ny * this.y0, ny * this.y1) + span;
    for (let i = 0; i < 24; i++) { const c = (a + b) / 2; if (this.below(c, m, ny) < v) a = c; else b = c; }
    return (a + b) / 2;
  }
}

/** Colour of the wall of the container, w = 0 when one can look through it. */
function wallOf(node) {
  let m = null; node.traverse?.((o) => { if (!m && o.isMesh && !o.userData.fx && !/^col_/.test(o.name)) m = Array.isArray(o.material) ? o.material[0] : o.material; });
  if (!m || m.transparent || m.transmission > 0 || m.userData?.render?.type === 'glass') return new THREE.Vector4(0, 0, 0, 0);
  const c = m.map || !m.color ? [0.6, 0.6, 0.6] : m.color.toArray(); return new THREE.Vector4(...c, 1);
}

/** Inner profile from whatever the caller knows. */
function vesselFor(node, { shape, profile, radius, height, floor, capacity } = {}) {
  if (profile) return new Vessel(profile);
  const s = shape ?? {}, r = s.r ?? s.radius ?? radius, h = s.h ?? s.height ?? height;
  if (s.profile) return new Vessel(s.profile);
  if (r && h) { const y = s.floor ?? floor ?? 0; return new Vessel([[s.r2 ?? r, y], [r, y + h]]); }
  const box = node ? localBox(node) : null; let R = 0.036, y0 = 0.004, H = 0.085;
  if (box) { const x = box.max.x - box.min.x, z = box.max.z - box.min.z; R = Math.min(x, z) * 0.46; H = (box.max.y - box.min.y) * 0.92; y0 = box.min.y + (box.max.y - box.min.y) * 0.05; }
  if (r) R = r; if (h) H = h; if (floor != null) y0 = floor;
  if (capacity) R = Math.min(R, Math.sqrt((capacity * 1.12) / 1000 / (Math.PI * H)));        // handles and spouts make the box too wide
  return new Vessel([[R * 0.8, y0], [R * 0.96, y0 + H * 0.08], [R, y0 + H * 0.3], [R, y0 + H]]);
}

// ------------------------------------------------------------------ drawing

const SEG = 48, TOP = [0, 0.3, 0.55, 0.75, 0.88, 0.95, 0.985, 1], SIDE = 15;
let index = null;
/** Vertices: TOP rings for the surface, then SIDE rings for the wall from the surface to the bottom, then the bottom centre. */
function bodyIndex() {
  if (index) return index;
  const a = [];
  for (let k = 0; k < TOP.length - 1; k++) for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG, p = k * SEG + i, q = k * SEG + j, r = p + SEG, s = q + SEG; if (k) a.push(p, q, r); a.push(q, s, r); }
  const o = TOP.length * SEG;
  for (let k = 0; k < SIDE - 1; k++) for (let i = 0; i < SEG; i++) { const j = (i + 1) % SEG, p = o + k * SEG + i, q = o + k * SEG + j, r = p + SEG, s = q + SEG; a.push(p, q, r, q, s, r); }
  const e = o + (SIDE - 1) * SEG, c = e + SEG; for (let i = 0; i < SEG; i++) a.push(e + i, e + ((i + 1) % SEG), c);
  return (index = new THREE.Uint16BufferAttribute(a, 1));
}
export const disposeLiquidGeometry = () => { index = null; };
const VERTS = (TOP.length + SIDE) * SEG + 1;

function liquidMaterial(fx, u, liquid) {
  return physical('liquid', {
    params: { color: new THREE.Color(...liquid.albedo), roughness: 0.03, ior: 1.333, side: THREE.FrontSide }, premultiplied: true,
    uniforms: { ...fx.grab.uniforms, ...u, uNoise3: { value: noiseTexture() }, uBubble: { value: bubbleTexture() }, uTime: fx.time },
    vPars: 'attribute float aTop; varying float vFxTop; varying vec3 vFxP;',
    vPos: 'vFxTop = aTop; vFxP = position;',
    fPars: `${GLSL_NOISE3}${GLSL_WATER}
varying float vFxTop; varying vec3 vFxP;
uniform vec3 uSigma; uniform float uScatter, uTime; uniform vec4 uPlane; uniform vec4 uVes; uniform vec4 uState; uniform sampler2D uBubble; uniform mat3 normalMatrix; uniform vec3 uEye; uniform vec4 uWall;
float fxBu = 0.0;`,
    fNormal: `if ( vFxTop > 0.5 ) {
  vec4 n = fxN( vec3( vFxP.xz * 95.0, uTime * 2.2 ) ), m = fxN( vec3( vFxP.zx * 240.0, uTime * 3.7 ) );
  vec3 g = ( vec3( n.x, 0.0, n.y ) * 0.16 + vec3( m.x, 0.0, m.y ) * 0.13 ) * uState.x;
  float toWall = uVes.x - length( vFxP.xz );
  if ( uState.y > 0.01 ) {                                                  // bubbles gather at the wall and vanish one after the other
    vec4 b = texture2D( uBubble, vFxP.xz * 46.0 );
    float zone = uState.y * 1.3 - toWall / ( 0.004 + 0.03 * uState.y ) + n.z * 0.45;
    fxBu = smoothstep( 0.05, 0.3, zone ) * smoothstep( 0.12, 0.35, b.a );
    g += vec3( b.x - 0.5, 0.0, b.y - 0.5 ) * 1.7 * fxBu; fxBu *= 0.18 + 0.7 * b.b;
  }
  normal = normalize( normal + normalMatrix * g );
}`,
    fOut: `{
  vec3 fxV = normalize( vViewPosition ), eye = normalize( uEye - vFxP );       // eye in the frame of the container
  float fxNV = max( dot( normal, fxV ), 0.0 );
  vec3 nl = normalize( normal * normalMatrix );                                // view -> container (rotation only)
  vec3 d = refract( -eye, nl, 0.75 );
  float a = max( dot( d.xz, d.xz ), 1e-5 ), b = dot( vFxP.xz, d.xz ), c = dot( vFxP.xz, vFxP.xz ) - uVes.x * uVes.x;
  float wall = ( -b + sqrt( max( b * b - a * c, 0.0 ) ) ) / a, fl = d.y < -1e-3 ? ( uVes.y - vFxP.y ) / d.y : 1e3;
  float pl = dot( uPlane.xyz, d ), top = vFxTop < 0.5 && pl > 1e-3 ? ( uPlane.w - dot( uPlane.xyz, vFxP ) ) / pl : 1e3;
  float way = clamp( min( min( wall, fl ), top ), 0.0008, 0.4 );
  bool side = wall < fl && wall < top;
  vec3 dv = normalize( normalMatrix * d ), hit = vFxP + d * way;
  vec3 r2 = dv;
  if ( side ) {                                                                // out through the far wall: the glass full of water is a lens
    vec3 nn = normalize( normalMatrix * vec3( hit.x, 0.0, hit.z ) ); r2 = refract( dv, -nn, 1.333 ); if ( dot( r2, r2 ) < 0.01 ) r2 = reflect( dv, -nn );
  }
  vec3 bg = fxBehind( -vViewPosition + dv * way, r2, side ? uVes.w : 0.0005 );
  float sc = 1.0 - exp( -uScatter * way * 900.0 );
  sc = max( sc, fxBu * 0.8 );
  vec3 spec = totalSpecular;
  if ( vFxTop > 0.5 && uWall.a > 0.5 ) {                                       // deep in a cup the surface mirrors the wall of the cup, not the window
    vec3 m = reflect( -eye, nl ); float ma = max( dot( m.xz, m.xz ), 1e-5 ), mb = dot( vFxP.xz, m.xz ), up = vFxP.y + m.y * ( -mb + sqrt( max( mb * mb - ma * c, 0.0 ) ) ) / ma;
    spec = mix( spec, totalDiffuse / max( diffuseColor.rgb, vec3( 0.004 ) ) * uWall.rgb * 0.8 * fxFresnel( fxNV ), smoothstep( uVes.z + 0.004, uVes.z - 0.004, up ) );
  }
  gl_FragColor = fxWater( spec, totalDiffuse, sc, bg, exp( -uSigma * way ), fxFresnel( fxNV ), 1.0 );
}`,
  });
}

const _n = new THREE.Vector3(), _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _v = new THREE.Vector3(), _u = new THREE.Vector3(), _w = new THREE.Vector3(), _s = new THREE.Vector3(), _eye = new THREE.Vector3();

/**
 * capacity, litres: litres up to the rim (default: from the shape). level: 0..1 of it.
 * shape {r, h, r2, floor} or profile [[radius, y], ...] of the INSIDE in the node's local frame, y up, metres. Without them the node's size is used.
 * spout: {dir: 'x' | '-y' (Blender axes), length, drop}   the lip sticks out there and the liquid prefers it
 * lid: true closes the container (nothing pours).
 */
export class Liquid {
  constructor(fx, node, { capacity, level = 0.7, color = 'water', opacity, viscosity, shape, profile, radius, height, floor, spout = null, lid = false, bubbles = 0, order = -1, onPour = null, onFill = null, onEmpty = null, sound = true } = {}) {
    this.fx = fx; this.node = node; this.kind = 'liquid'; this.air = 0; this.liquid = liquidOf(color, opacity, viscosity); this.lid = lid; this.onPour = onPour; this.onFill = onFill; this.onEmpty = onEmpty;
    this.vessel = vesselFor(node, { shape, profile, radius, height, floor, capacity });
    this.capacity = capacity ?? this.vessel.volume * 1000 * 0.97;                  // litres
    this.m3 = (clamp(level) * this.capacity) / 1000; this.m3 = Math.min(this.m3, this.vessel.volume * 0.995);
    const dir = spout ? (typeof spout.dir === 'string' ? fx.sys.axes?.axis?.(spout.dir) ?? { x: 1, z: 0 } : spout.dir ?? { x: 1, z: 0 }) : null;
    this.spout = spout ? { a: Math.atan2(dir.z, dir.x), length: spout.length ?? 0.012, drop: spout.drop ?? 0.004 } : null;
    this.wrist = 1;                                                                 // how much of a push the liquid feels: whoever carries a full glass gives way with the wrist (interact/hand.js)
    this.slope = new THREE.Vector3(); this.rate = new THREE.Vector3(); this.n = new THREE.Vector3(0, 1, 0); this.d = 0; this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.acc = new THREE.Vector3(); this.first = true;
    this.quat = new THREE.Quaternion(); this.scale = 1; this.stir = 0; this.bubbles = bubbles; this.q = 0; this.stream = null; this.still = 0; this.sound = sound; this.lip = new THREE.Vector3(); this.world = this.pos; this.drip = 0; this.extra = 0; this.seen = new THREE.Matrix4(); this.shown = true;
    const g = this.geometry = new THREE.BufferGeometry(), at = (n) => { const a = new THREE.BufferAttribute(new Float32Array(VERTS * n), n); a.setUsage(THREE.DynamicDrawUsage); return a; };
    g.setAttribute('position', at(3)); g.setAttribute('normal', at(3)); g.setAttribute('aTop', new THREE.BufferAttribute(new Float32Array(VERTS).fill(1, 0, TOP.length * SEG), 1)); g.setIndex(bodyIndex());
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, (this.vessel.y0 + this.vessel.y1) / 2, 0), Math.hypot(this.vessel.R, this.vessel.H / 2) + 0.002);
    this.u = { ...liquidUniforms(this.liquid), uPlane: { value: new THREE.Vector4(0, 1, 0, 0) }, uVes: { value: new THREE.Vector4(this.vessel.R, this.vessel.y0, this.vessel.y1, 0.25) }, uWall: { value: wallOf(node) }, uState: { value: new THREE.Vector4() }, uEye: { value: new THREE.Vector3() } };
    this.material = liquidMaterial(fx, this.u, this.liquid);
    this.mesh = new THREE.Mesh(g, this.material); this.mesh.renderOrder = order; this.mesh.castShadow = false; this.mesh.userData.fx = true; this.mesh.raycast = () => {}; this.mesh.name = 'fx_liquid';
    this.mesh.matrixAutoUpdate = false;
    this.mesh.onBeforeRender = (renderer, scene, camera) => {
      fx.grab.begin(renderer, camera);
      this.u.uEye.value.copy(_eye.setFromMatrixPosition(camera.matrixWorld)); this.mesh.worldToLocal(this.u.uEye.value);
    };
    fx.root.add(this.mesh); fx.receivers.add(this); fx.live.add(this);
    this.solve(0); this.build();
  }
  // ---- public
  get litres() { return this.m3 * 1000; }
  set litres(v) { this.m3 = clamp(v / 1000, 0, this.vessel.volume * 0.999); this.extra = 0; this.still = 0; }
  get level() { return this.litres / this.capacity; }
  set level(v) { this.litres = clamp(v) * this.capacity; }
  get empty() { return this.m3 < 2e-7; }
  /** Height of the surface above the container's floor, metres, at the axis. */
  get height() { return Math.max(0, this.d / Math.max(this.n.y, 0.2) - this.vessel.y0); }
  get pouring() { return this.q > 1e-7; }
  set color(c) { this.setLiquid(liquidOf(c)); }
  setLiquid(l) { this.liquid = l; applyLiquid(this.material, l); if (this.stream) this.stream.liquid = l; }
  /** Adds litres; a different liquid mixes. */
  add(litres, liquid) {
    if (litres > 0 && liquid && liquid !== this.liquid) this.setLiquid(this.m3 < 1e-7 ? liquid : mixLiquids(this.liquid, this.m3, liquid, litres / 1000));
    this.m3 = Math.max(0, this.m3 + litres / 1000); this.still = 0;
    const cap = this.vessel.volume * 0.999; if (this.m3 > cap) { this.extra += this.m3 - cap; this.m3 = cap; }          // stands above the rim until it has run over
  }
  /** Moves litres into another liquid or basin without a visible stream. Returns what was moved. */
  pourInto(target, litres) { const v = Math.min(litres, this.litres); if (v > 0 && target) { target.add(v, this.liquid); this.add(-v); } return v; }
  /** A push that makes it slosh, e.g. when the cup is set down. m/s sideways, or a number for stirring. */
  shake(v) { if (typeof v === 'number') { this.stir = Math.min(1, this.stir + v); this.rate.x += v * 2; } else { this.rate.x += v.x; this.rate.z += v.z; } this.still = 0; }
  /** World height of the surface. */
  get surfaceY() { return this.pos.y + _p.set(0, this.vessel.y0 + this.height, 0).applyQuaternion(this.quat).y * this.scale; }
  // ---- used by streams and drops
  catches(p) {
    if (this.lid || !this.shown) return false;
    _p.copy(p).sub(this.pos).applyQuaternion(_q.copy(this.quat).invert()).divideScalar(this.scale);
    const y1 = this.vessel.y1; return _p.y < y1 + 0.5 && _p.y > this.vessel.y0 - 0.01 && this.n.y > 0.5 && Math.hypot(_p.x, _p.z) < (_p.y > y1 - 0.004 ? this.vessel.rim : this.vessel.R) * 1.02;
  }
  accept(m3, p, speed, liquid, r, steady) {
    this.add(m3 * 1000, liquid); this.stir = Math.min(1, this.stir + (steady ? speed * 0.05 : 0.04)); this.bubbles = Math.min(0.75, this.bubbles + m3 * 900 * clamp(speed));
    _p.copy(p).sub(this.pos); this.rate.x += _p.x * speed * (steady ? 0.5 : 0.3); this.rate.z += _p.z * speed * (steady ? 0.5 : 0.3);
    this.onFill?.(this.level);
  }
  // ---- simulation
  /** Slosh: the surface slope follows the apparent gravity like a pendulum of the first mode of a round tank. */
  solve(dt) {
    this.node.updateWorldMatrix(true, false); this.node.matrixWorld.decompose(_p, this.quat, _s); this.scale = _s.x || 1;
    if (this.first) { this.pos.copy(_p); this.first = false; }
    if (dt > 0) {
      _v.copy(_p).sub(this.pos).divideScalar(dt);
      if (_v.lengthSq() > 400) _v.set(0, 0, 0);                                      // teleported
      const k = 1 - Math.exp(-dt / 0.025); _w.copy(this.vel); this.vel.lerp(_v, k); _w.subVectors(this.vel, _w).divideScalar(dt);
      this.acc.lerp(_w, 0.5).clampLength(0, 40);
      const R = this.vessel.radius(this.vessel.y0 + this.height), h = Math.max(this.height, 0.002), w2 = ((G * 1.841) / R) * Math.tanh((1.841 * h) / R);
      const nu = this.liquid.nu, zeta = clamp(0.035 + 0.02 * Math.sqrt(nu) + 8e-5 / h, 0.035, 1.6), geff = Math.max(G + this.acc.y, 1.5), steps = Math.max(1, Math.ceil(dt * 240)), s = dt / steps, w = Math.sqrt(w2);
      for (let i = 0; i < steps; i++) for (const c of ['x', 'z']) {
        this.rate[c] += (((-this.acc[c] * this.wrist) / geff - this.slope[c]) * w2 - 2 * zeta * w * this.rate[c]) * s; this.slope[c] = clamp(this.slope[c] + this.rate[c] * s, -1.2, 1.2);
      }
      this.stir = ease(this.stir, clamp(Math.hypot(this.rate.x, this.rate.z) * 0.12), dt, 0.7 / Math.sqrt(Math.min(nu, 60)));
      this.bubbles *= Math.exp(-dt / (this.liquid.scatter > 0.3 ? 45 : this.liquid.sigma[0] > 20 ? 25 : 2.5));
    }
    this.pos.copy(_p);
    // surface normal in the frame of the container
    this.n.set(-this.slope.x, 1, -this.slope.z).normalize().applyQuaternion(_q.copy(this.quat).invert());
    const m = Math.hypot(this.n.x, this.n.z); this.m = m; this.az = m > 1e-4 ? Math.atan2(this.n.z, this.n.x) : 0;
    this.d = this.vessel.plane(this.m3, m, this.n.y);
  }
  /** Outflow over the lowest point of the lip: a weir. Returns m3/s and sets this.lip (world). */
  outflow() {
    const V = this.vessel, { n, spout } = this; if (this.lid || this.m3 < 1e-8) return 0;
    let best = Infinity, ang = this.az + Math.PI, reach = V.rim;                    // the rim point that lies deepest is opposite to the up-slope side
    if (this.m > 1e-3) best = n.y * V.y1 - this.m * V.rim; else best = n.y * V.y1;
    if (spout) { const r = V.rim + spout.length, d = n.y * (V.y1 - spout.drop) + (n.x * Math.cos(spout.a) + n.z * Math.sin(spout.a)) * r; if (d < best + 0.004) { best = Math.min(d, best + 0.002); ang = spout.a; reach = r; } }
    const head = (this.d - best) * this.scale + this.extra / (Math.PI * V.rim * V.rim); if (head <= 0) return 0;
    const b = spout && reach > V.rim ? 0.012 + head : 2 * Math.sqrt(2 * V.rim * head), h = Math.min(head, V.rim * 1.6);
    let q = 0.42 * Math.sqrt(2 * G) * Math.min(b, V.rim * 2) * h ** 1.5 / (1 + 0.02 * this.liquid.nu);
    if (V.rim < 0.02) q *= 0.55 + 0.45 * Math.max(0, Math.sin(this.fx.time.value * 2 * Math.PI * 3.2));  // a bottle neck glugs
    this.lip.set(Math.cos(ang) * reach, V.y1 - (spout && reach > V.rim ? spout.drop : 0), Math.sin(ang) * reach);
    this.head = head; return q;
  }
  /** At rest, not touched and not moved since the last frame: nothing to compute. */
  asleep() {
    if (this.still < 1.5 || this.q > 0 || this.bubbles > 0.01 || this.built !== this.m3 || this.stream?.tube.visible || this.stream?.drops.visible) return false;
    this.node.updateWorldMatrix(true, false); if (!this.seen.equals(this.node.matrixWorld)) return false;
    this.show(); return true;
  }
  show() { this.shown = isShown(this.node); this.mesh.visible = this.m3 > 1e-7 && this.shown && this.fx.near(this.pos, 12); }
  update(dt) {
    dt = Math.min(dt, 0.05); if (this.asleep()) return; this.solve(dt); this.seen.copy(this.node.matrixWorld);
    const q = this.outflow(), S = this.stream; let run = false;
    if (q > 4e-7) {                                                                    // more than about half a gram per second makes a stream
      const out = Math.min(q * dt, this.m3 + this.extra), top = Math.min(out, this.extra); this.extra -= top; this.m3 -= out - top; this.air += out; run = true; this.q = q;
      _p.copy(this.lip).multiplyScalar(this.scale).applyQuaternion(this.quat); _u.set(_p.x, 0, _p.z); if (_u.lengthSq() < 1e-9) _u.set(1, 0, 0); _u.normalize();
      _p.add(this.pos); const v = Math.max(0.16, 0.75 * Math.sqrt(2 * G * this.head)); _v.copy(_u).multiplyScalar(v).addScaledVector(DOWN, v * 0.35).add(this.vel);
      this.pour(dt, _p, _v, Math.max(out / dt, 1e-7)); this.onPour?.(out * 1000);
      if (this.m3 < 1e-7) { this.m3 = 0; this.onEmpty?.(); }
    } else { this.q = 0; if (q > 0) { this.drip += q * dt; this.m3 -= Math.min(q * dt, this.m3); if (this.drip > 6e-8) { _p.copy(this.lip).multiplyScalar(this.scale).applyQuaternion(this.quat).add(this.pos); this.fx.drop(_p, this.drip, this.liquid); this.drip = 0; } } }
    if (S && !run) this.pour(dt, null);
    // draw only while something moves
    const moving = Math.hypot(this.rate.x, this.rate.z) > 0.008 || Math.hypot(this.slope.x + this.acc.x / G, this.slope.z + this.acc.z / G) > 1e-3 || this.stir > 0.01 || run;
    this.still = moving ? 0 : this.still + dt;
    this.show();
    this.mesh.userData.reactive = this.still < 0.3;
    this.u.uState.value.set(this.stir, this.bubbles, 0, 0);
    _q.copy(this.quat).invert(); _w.set(0, 1, 0).applyQuaternion(_q);                  // rebuild when it turned in the hand, too
    const turned = 1 - Math.abs(this.lastUp ? this.lastUp.dot(_w) : 0) > 1e-7; (this.lastUp ??= new THREE.Vector3()).copy(_w);
    if (this.mesh.visible && (this.still < 0.3 || turned || this.built !== this.m3)) this.build();
    this.mesh.matrix.copy(this.node.matrixWorld); this.mesh.matrixWorldNeedsUpdate = true;
  }
  /** The visible stream and where it goes. */
  pour(dt, p, v, q) {
    const fx = this.fx; let s = this.stream;
    if (p && !s) { s = this.stream = new Stream(fx, this.liquid); s.background = 0.25; this.noise = this.sound ? new Loop(fx.sys, ['pour', 'water_pour', 'water'], new THREE.Vector3()) : null; this.traceT = 0; }
    if (p) {
      this.traceT -= dt;
      if (this.traceT <= 0 || !this.target) { this.target = fx.trace(p, v, { exclude: this.node, skip: this, max: 3 }); this.traceT = 0.05; }
      const t = this.target; s.shape(p, v, q, t.t, { eps: 0.004, rough: clamp(q / 6e-5, 0.1, 0.6), flare: t.receiver ? 1 : 0.6 });
    }
    s.update(dt, !!p);
    // what is in the air arrives as it left, to the last drop: the tail empties it, and whatever is left when the stream is over lands at once
    const land = this.air > 0 && (s.landed ? s.q > 0 : !s.on && s.q === 0);
    if (land && this.target) {
      const t = this.target, speed = Math.hypot(s.v0.x, s.v0.y - G * s.tEnd, s.v0.z), vol = s.landed ? Math.min(this.air, (this.air * dt) / Math.max(s.on ? s.tEnd : s.tEnd - s.tail, dt)) : this.air; this.air -= vol; _w.copy(t.point);
      fx.land(vol, _w, speed, this.liquid, s.r0 * Math.sqrt(s.speed0 / Math.max(speed, 0.01)), t, dt, this);
      if (this.noise) this.noise.at.copy(_w);
    }
    this.noise?.set(land ? clamp(0.12 + (s.q / 6e-5) * 0.5) : 0, lerp(0.9, 1.35, this.target?.receiver?.level ?? 0.2));
  }
  /** Writes the vertices. The surface is a fan around a centre inside the wetted area; a tilted, nearly empty cup has liquid on one side only. */
  build() {
    const V = this.vessel, P = this.geometry.attributes.position.array, N = this.geometry.attributes.normal.array, { n, d, m } = this, ny = Math.max(n.y, 0.03);
    const ca = Math.cos(this.az), sa = Math.sin(this.az), yAt = (x) => (d - m * x) / ny;         // x along the direction in which the surface falls in the container
    // extent of the surface along that direction
    const wallX = (sign) => { let x = sign * V.R; for (let i = 0; i < 6; i++) x = sign * V.radius(clamp(yAt(x), V.y0, V.y1)); return x; };
    let lo = wallX(-1), hi = wallX(1); const cut = m > 1e-4 ? (d - ny * V.y0) / m : Infinity;       // beyond this the plane is under the floor
    if (cut < hi) hi = Math.max(cut, lo + 1e-4);
    const c = (lo + hi) / 2, ux = this.n.x, uz = this.n.z, men = 0.0011 / this.scale; let o = 0;
    this.edge ??= new Float32Array(SEG * 2);
    for (let i = 0; i < SEG; i++) {
      const a = (i / SEG) * Math.PI * 2, ex = Math.cos(a), ey = Math.sin(a); let R = V.radius(clamp(yAt(c), V.y0, V.y1)), t = 0;
      for (let k = 0; k < 5; k++) { const b = c * ex; t = -b + Math.sqrt(Math.max(b * b - c * c + R * R, 0)); R = V.radius(clamp(yAt(c + ex * t), V.y0, V.y1)); }
      if (ex > 1e-4 && c + ex * t > cut) t = (cut - c) / ex;
      t = Math.max(t, 0); this.edge[i * 2] = c + ex * t; this.edge[i * 2 + 1] = ey * t;
    }
    for (let k = 0; k < TOP.length; k++) for (let i = 0; i < SEG; i++, o += 3) {
      const x = lerp(c, this.edge[i * 2], TOP[k]), z = this.edge[i * 2 + 1] * TOP[k], w = k === TOP.length - 1 ? 1 : k === TOP.length - 2 ? 0.3 : 0;
      const y = Math.min(Math.max(yAt(x), V.y0) + men * w, V.y1 + 0.004), ax = x * ca - z * sa, az = x * sa + z * ca, l = Math.hypot(ax, az) || 1, tilt = w * 0.75;
      P[o] = ax; P[o + 1] = y; P[o + 2] = az;
      N[o] = ux - (ax / l) * tilt; N[o + 1] = n.y; N[o + 2] = uz - (az / l) * tilt;
    }
    for (let k = 0; k < SIDE; k++) for (let i = 0; i < SEG; i++, o += 3) {
      const x = this.edge[i * 2], z = this.edge[i * 2 + 1], top = clamp(yAt(x), V.y0, V.y1), y = lerp(top, V.y0, k / (SIDE - 1)), r0 = Math.hypot(x, z) || 1e-6, r = Math.min(V.radius(y), k ? 1 : r0);
      const f = Math.min(1, (r * 0.997) / r0) , x2 = r0 >= V.radius(top) * 0.98 ? (x / r0) * r * 0.997 : x * f, z2 = r0 >= V.radius(top) * 0.98 ? (z / r0) * r * 0.997 : z * f;
      const ax = x2 * ca - z2 * sa, az = x2 * sa + z2 * ca, l = Math.hypot(ax, az) || 1, g = (V.radius(y + 0.002) - V.radius(y - 0.002)) / 0.004;
      P[o] = ax; P[o + 1] = y; P[o + 2] = az; const q = 1 / Math.hypot(1, g); N[o] = (ax / l) * q; N[o + 1] = -g * q; N[o + 2] = (az / l) * q;
    }
    P[o] = 0; P[o + 1] = V.y0; P[o + 2] = 0; N[o] = 0; N[o + 1] = -1; N[o + 2] = 0;
    this.geometry.attributes.position.needsUpdate = true; this.geometry.attributes.normal.needsUpdate = true; this.built = this.m3;
    this.u.uPlane.value.set(n.x, n.y, n.z, d); this.u.uVes.value.x = V.radius(clamp(yAt(0), V.y0, V.y1));
  }
  dispose() {
    this.stream?.dispose(); this.noise?.stop(); this.mesh.removeFromParent(); this.geometry.setIndex(null); this.geometry.dispose(); this.material.dispose();   // the index is shared by all
    this.fx.receivers.delete(this); this.fx.live.delete(this);
  }
}
