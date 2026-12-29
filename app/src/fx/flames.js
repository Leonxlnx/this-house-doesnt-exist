// Fire: the blue ring of a gas burner, a candle, a fireplace. Flames only add light. They are thin gas, so nothing behind them gets darker.
// All brightness is in cd/m2 (glowMaterial turns it into scene units), all lengths in metres.
import * as THREE from 'three';
import { Anchor, Loop, TAU, clamp, ease, isShown, lerp, noise1, play, rng, smallLight, smoothstep, worldMesh } from './util.js';
import { glowMaterial } from './shading.js';

const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _s = new THREE.Vector3(1, 1, 1), _q = new THREE.Quaternion();

/** Unit square: x -1..1 across, y 0..1 along, with n rows, and an instance index. */
function strip(rows, instances) {
  const pos = [], idx = [], g = new THREE.InstancedBufferGeometry();
  for (let i = 0; i <= rows; i++) for (const x of [-1, 1]) pos.push(x, i / rows, 0);
  for (let i = 0; i < rows; i++) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  g.setAttribute('aI', new THREE.InstancedBufferAttribute(Float32Array.from({ length: instances }, (_, i) => i), 1)); g.instanceCount = instances;
  return g;
}

// ------------------------------------------------------------------ gas burner

/** One petal: two closed bodies of revolution around the curved way of the gas (inner cone and mantle). position = (cos, sin, 0..1 along). */
function petals(instances) {
  const R = 11, S = 9, pos = [], shell = [], idx = [], g = new THREE.InstancedBufferGeometry();
  for (let k = 0; k < 2; k++) for (let i = 0; i <= R; i++) for (let j = 0; j < S; j++) { const a = (j / S) * TAU, s = 1 - (1 - i / R) ** 1.6; pos.push(Math.cos(a), Math.sin(a), s); shell.push(k); }
  for (let k = 0; k < 2; k++) for (let i = 0; i < R; i++) for (let j = 0; j < S; j++) { const o = k * (R + 1) * S, a = o + i * S + j, b = o + i * S + ((j + 1) % S); idx.push(a, b, a + S, b, b + S, a + S); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('aShell', new THREE.Float32BufferAttribute(shell, 1)); g.setIndex(idx);
  g.setAttribute('aI', new THREE.InstancedBufferAttribute(Float32Array.from({ length: instances }, (_, i) => i), 1)); g.instanceCount = instances; return g;
}
const GAS_V = /* glsl */`
attribute float aI, aShell;
uniform vec4 uRing;        // radius of the ports, number, length at full flow, level
uniform vec4 uLight;       // seconds since lighting, angle of the igniter, height of a pan above the ports or 0, 0
uniform vec3 uLean;        // draught, local
varying vec3 vN, vV; varying vec4 vK;
vec3 way( float s, vec3 o, vec3 t, float L, float n ) {
  // leaves the port sideways, is bent up by its own heat
  vec3 p = o * ( uRing.x + L * ( 0.68 * s - 0.20 * s * s ) ) + vec3( 0.0, L * ( 0.16 * s + 0.62 * s * s ), 0.0 ) + t * ( L * 0.07 * n * s * s ) + uLean * ( s * s * L );
  if ( uLight.z > 0.0 ) { float y = uLight.z * ( 1.0 - exp( -p.y / uLight.z ) ); p += o * ( p.y - y ) * 0.9; p.y = y; }        // spreads under a pan
  return p;
}
float girth( float s ) {   // outline: the mantle is widest at a third, the inner cone has a round tip
  return aShell > 0.5 ? ( 0.42 + 0.50 * smoothstep( 0.0, 0.32, s ) ) * pow( max( 1.0 - s * s * s, 0.0 ), 0.75 ) : ( 0.32 + 0.30 * smoothstep( 0.0, 0.40, s ) ) * sqrt( max( 1.0 - s * s * s, 0.0 ) );
}
void main() {
  float a = aI / uRing.y * TAU, h = fxHash( aI ), h2 = fxHash( aI + 71.0 );
  float da = abs( mod( a - uLight.y + 3.14159265, TAU ) - 3.14159265 ), age = uLight.x - da * 0.07;                              // the flame runs around the ring
  float n = sin( uTime * ( 19.0 + 11.0 * h ) + h * 40.0 ) * 0.6 + sin( uTime * ( 41.0 + 17.0 * h2 ) + h2 * 40.0 ) * 0.4;
  float slow = sin( uTime * ( 2.1 + 1.7 * h2 ) + h * 23.0 );
  float L = uRing.z * ( 0.30 + 0.70 * uRing.w ) * ( 0.93 + 0.14 * h + 0.035 * n + 0.03 * slow ) * smoothstep( 0.0, 0.05, age ) * ( 1.0 + 0.8 * exp( -max( age, 0.0 ) * 13.0 ) );
  vec3 o = vec3( cos( a ), 0.0, sin( a ) ), t = vec3( -o.z, 0.0, o.x );
  float s = position.z, k = aShell > 0.5 ? 1.0 : 0.74, W = 0.0028 + 0.080 * L;                                                   // the inner cone ends at three quarters
  vec3 p = way( s * k, o, t, L, n ), q = way( s * k + 0.03, o, t, L, n ), T = normalize( q - p + vec3( 0.0, 1e-7, 0.0 ) ), B = cross( T, t ), e = t * position.x + B * position.y;
  float r = girth( s ) * W, slope = ( girth( min( s + 0.02, 1.0 ) ) - girth( max( s - 0.02, 0.0 ) ) ) * W / max( 0.04 * k * L, 1e-5 );
  vec4 c = modelViewMatrix * vec4( p + e * r, 1.0 ); vV = -c.xyz; vN = ( modelViewMatrix * vec4( normalize( e - T * clamp( slope, -4.0, 4.0 ) ), 0.0 ) ).xyz;
  float orange = smoothstep( 0.965, 1.0, fxN( vec3( aI * 0.73, uTime * 0.9, 0.5 ) ).x + 0.42 ) + exp( -max( age, 0.0 ) * 9.0 ) * 0.6;       // dust that burns, and the first moment
  vK = vec4( orange, ( 0.88 + 0.24 * h2 + 0.04 * n ) * step( 1e-4, L ), s, aShell );
  gl_Position = projectionMatrix * c;
}`;
const GAS_F = /* glsl */`
varying vec3 vN, vV; varying vec4 vK;
void main() {
  float nv = abs( dot( normalize( vN ), normalize( vV ) ) ), s = vK.z; vec3 light;                   // front and back of each body add up
  if ( vK.w < 0.5 ) light = vec3( 0.03, 0.66, 1.0 ) * 150.0 * ( 0.62 + 0.62 * ( 1.0 - nv ) ) * smoothstep( 0.0, 0.22, nv ) * smoothstep( 0.0, 0.10, s ); // a thin burning skin: brighter where it is seen edge-on
  else light = nv * nv * ( vec3( 0.10, 0.17, 1.0 ) * mix( 52.0, 15.0, smoothstep( 0.35, 0.95, s ) ) + vec3( 1.0, 0.30, 0.03 ) * vK.x * smoothstep( 0.20, 0.70, s ) * 230.0 );
  light *= vK.y;
  // @out
}`;

/** Ring of premixed flames. {level 0..1, pan, spark(), light(angle), on} */
export class GasFlame {
  constructor(fx, { at, ring = 0.045, count = 28, height = 0.022, offset = null, igniter = 0, watts = 0.07, light = true, sound = true, level = 0 } = {}) {
    this.fx = fx; this.anchor = new Anchor(at, offset); this.ring = ring; this.height = height; this.igniter = igniter; this.age = 100; this.shown = 0; this.lean = new THREE.Vector3(); this.pan = 0; this.goal = 0;
    this.u = { uRing: { value: new THREE.Vector4(ring, count, height, 0) }, uLight: { value: new THREE.Vector4(100, igniter, 0, 0) }, uLean: { value: this.lean }, uKnee: { value: 2.5 }, uPeak: { value: 330 } };
    this.geometry = petals(count); this.material = glowMaterial(fx, 'gas', this.u, GAS_V, GAS_F);
    this.mesh = worldMesh(this.geometry, this.material, 5); this.mesh.boundingSphere.set(_v.set(0, height * 0.4, 0), ring + height * 1.6); fx.root.add(this.mesh); fx.live.add(this);
    this.lamp = light && this.anchor.node ? smallLight(fx.sys, this.anchor.node, { watts, color: [0.24, 0.5, 1], range: 1.2, level: 0 }) : null;
    this.hiss = sound ? new Loop(fx.sys, ['gas_flame', 'burner'], this.anchor.position) : null; this.place(); if (level) { this.level = level; this.shown = level; this.age = 100; }
  }
  /** Gas flow, 0..1. From 0 it lights by itself, starting at the igniter. */
  get level() { return this.goal; }
  set level(v) { v = clamp(+v || 0); if (v > 0 && this.goal <= 0) { this.age = 0; this.shown = v; } this.goal = v; }
  get on() { return this.goal > 0; }
  /** One click of the igniter: a spark at the ring. Call it 4 times a second while the knob is held in the lighting position. */
  spark() { _v.set(Math.cos(this.igniter) * this.ring, 0.004, Math.sin(this.igniter) * this.ring).applyQuaternion(this.anchor.quaternion).add(this.anchor.position); this.fx.particles.glow.emit(_v, _w.set(0, 0.02, 0), 0.0011, 0.05, -1e3, 3.4, 1); play(this.fx.sys, 'igniter', _v, 0.6); }
  /** Lights it at a given angle (radians), for a match or a lighter. */
  light(level = 1, angle = this.igniter) { this.u.uLight.value.y = angle; this.level = level; }
  place() { this.mesh.matrix.compose(this.anchor.position, this.anchor.quaternion, _s); this.mesh.matrixWorldNeedsUpdate = true; }
  update(dt) {
    const a = this.anchor; if (this.goal <= 0 && this.shown < 0.004) { if (this.mesh.visible) { this.mesh.visible = false; this.lamp?.set(0); this.hiss?.set(0); } return; }
    a.update(dt); this.place(); this.age += dt; this.shown = this.goal > 0 ? ease(this.shown, this.goal, dt, 0.09) : Math.max(0, this.shown - dt * 9);
    this.fx.windAt(a.position, _v).applyQuaternion(_q.copy(a.quaternion).invert()); _v.multiplyScalar(0.5).clampLength(0, 0.7); this.lean.lerp(_v, clamp(dt * 9));
    this.u.uRing.value.w = this.shown; const l = this.u.uLight.value; l.x = this.age; l.z = this.pan > 0 ? this.pan : 0;
    if (this.goal <= 0) this.u.uRing.value.z = this.height * this.shown; else this.u.uRing.value.z = this.height;
    this.mesh.visible = this.fx.near(a.position, 14);
    this.lamp?.set(this.shown * clamp(this.age * 4) * (0.97 + 0.03 * noise1(this.fx.time.value * 11, 3))); this.hiss?.set(clamp(0.10 + 0.4 * this.shown), 0.9 + 0.2 * this.shown);
  }
  dispose() { this.fx.live.delete(this); this.lamp?.remove(); this.hiss?.stop(); this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}

// ------------------------------------------------------------------ candle

const CANDLE_V = /* glsl */`
uniform vec4 uAt;          // base of the flame, height
uniform vec4 uForm;        // half width, how far the tip leans (x, z), level
varying vec2 vX;
void main() {
  vec3 v = normalize( cameraPosition - uAt.xyz ), camUp = vec3( viewMatrix[ 0 ][ 1 ], viewMatrix[ 1 ][ 1 ], viewMatrix[ 2 ][ 1 ] );
  vec3 up = normalize( mix( vec3( 0.0, 1.0, 0.0 ), camUp, smoothstep( 0.55, 0.95, abs( v.y ) ) ) ), side = normalize( cross( up, v ) );
  float y = position.y * 1.12 - 0.06;                 // the lowest fifth is hardly seen (dark gas, faint blue): it reaches down around the wick, or the flame hangs over it in the air
  vec2 lean = uForm.yz * y * y;
  vX = vec2( position.x * 1.9, y );
  gl_Position = projectionMatrix * viewMatrix * vec4( uAt.xyz + side * position.x * uForm.x * 1.9 + up * ( y - 0.2 ) * uAt.w + vec3( lean.x, 0.0, lean.y ), 1.0 );
}`;
const CANDLE_F = /* glsl */`
uniform vec4 uAt, uForm; varying vec2 vX;
void main() {
  float y = vX.y, x = vX.x; if ( y <= 0.0 || y >= 1.0 ) discard;
  x += 0.05 * sin( uTime * 5.0 - y * 5.0 ) * y * y;
  float R = 1.62 * pow( y + 0.015, 0.42 ) * pow( 1.0 - y, 0.78 );
  float soot = 0.0, blue = 0.0;
  for ( int i = 0; i < 8; i ++ ) {                                          // through the body of revolution, one half is enough
    float z = ( float( i ) + 0.5 ) / 8.0, u = sqrt( x * x + z * z * R * R ) / max( R, 1e-3 );
    if ( u > 1.25 ) break;
    float body = 1.0 - smoothstep( 0.74, 1.02, u );
    float hollow = mix( smoothstep( 0.10, 0.75, u ), 1.0, smoothstep( 0.20, 0.52, y ) );                       // dark around the wick
    soot += body * hollow * smoothstep( 0.10, 0.40, y ) * ( 1.0 - 0.35 * smoothstep( 0.75, 1.0, y ) );
    float d = ( u - 0.94 ) / 0.13; blue += exp( -d * d ) * smoothstep( 0.42, 0.05, y );
  }
  soot *= R / 8.0; blue *= R / 8.0;
  float T = 1960.0 - 130.0 * smoothstep( 0.55, 1.0, y ) - 170.0 * smoothstep( 0.55, 1.0, abs( x ) / max( R, 1e-3 ) );
  vec3 light = fxHot( T ) * 0.028 * soot + vec3( 0.09, 0.17, 1.0 ) * 420.0 * blue;
  light *= uForm.w;
  // @out
}`;
/** Wax lets light through: the first two centimetres below the flame glow from the inside. */
const WAX_V = 'varying vec3 vP;\nvoid main() { vec4 w = modelMatrix * vec4( position, 1.0 ); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
const WAX_F = `uniform vec4 uAt; uniform float uGlow; varying vec3 vP;
void main() {
  float d = length( ( vP - uAt.xyz ) * vec3( 0.8, 1.0, 0.8 ) );
  vec3 light = ( vec3( 1.0, 0.46, 0.13 ) * 520.0 * exp( -d / 0.011 ) + vec3( 1.0, 0.30, 0.05 ) * 60.0 * exp( -d / 0.026 ) ) * uGlow;
  // @out
}`;
const quad = () => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); return g; };

/** One candle or match. {level 0..1, light(), out()} The wick is part of the model; `at` is its middle. wax: the mesh of the candle, it glows from the inside. */
export class CandleFlame {
  constructor(fx, { at, height = 0.030, width = null, offset = null, watts = 0.13, light = true, level = 0, smoke = true, wax = null, seed = Math.random() * 99 } = {}) {
    this.fx = fx; this.anchor = new Anchor(at, offset); this.height = height; this.width = width ?? height * 0.155; this.seed = seed; this.goal = clamp(level); this.shown = this.goal; this.smoke = smoke;
    this.lean = new THREE.Vector2(); this.leanV = new THREE.Vector2(); this.stir = 0; this.wisp = null;
    this.u = { uAt: { value: new THREE.Vector4() }, uForm: { value: new THREE.Vector4(this.width, 0, 0, 0) }, uKnee: { value: 10 }, uPeak: { value: 12000 } };
    this.geometry = quad(); this.material = glowMaterial(fx, 'candle', this.u, CANDLE_V, CANDLE_F); this.mesh = worldMesh(this.geometry, this.material, 5); this.mesh.boundingSphere.radius = height * 1.6;
    fx.root.add(this.mesh); fx.live.add(this); this.lamp = light && this.anchor.node ? smallLight(fx.sys, this.anchor.node, { watts, kelvin: 1900, range: 2.6, level: this.goal }) : null;
    let body = null; wax?.traverse?.((o) => { if (!body && o.isMesh && !o.userData.fx && !/^col_/.test(o.name)) body = o; }); this.body = body;
    if (body) { this.waxU = { uAt: this.u.uAt, uGlow: { value: 0 } }; this.skin = new THREE.Mesh(body.geometry, glowMaterial(fx, 'wax', this.waxU, WAX_V, WAX_F, { side: THREE.FrontSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4 })); this.skin.matrixAutoUpdate = false; this.skin.renderOrder = 2; this.skin.visible = false; this.skin.raycast = () => {}; this.skin.userData.fx = this.skin.userData.reactive = true; fx.root.add(this.skin); }
  }
  get level() { return this.goal; }
  /** 0 blows it out: the wick smokes for a few seconds. */
  set level(v) {
    v = clamp(+v || 0); const out = v <= 0 && this.goal > 0 && this.shown > 0.5; this.goal = v;
    if (out && this.smoke) { this.wisp ??= this.fx.smoke({ at: this.anchor.position, size: 0.0022, rate: 0, height: 0.42, speed: 0.22, wisps: 0.5, spread: 0.010, curl: 0.030, density: 0.8 }); this.wisp.rate = 0.8; this.smokeT = 5; }
    if (v > 0 && this.wisp) this.wisp.rate = 0;
  }
  get on() { return this.goal > 0; }
  light(level = 1) { this.level = level; }
  out() { this.level = 0; }
  update(dt) {
    if (this.wisp) { this.anchor.update(dt); this.smokeT -= dt; if (this.smokeT < 0) this.wisp.rate = 0; if (this.smokeT < -4) { this.wisp.dispose(); this.wisp = null; } }
    if (this.goal <= 0 && this.shown < 0.01) { if (this.mesh.visible) { this.mesh.visible = false; this.lamp?.set(0); if (this.skin) this.skin.visible = false; } return; }
    const a = this.wisp ? this.anchor : this.anchor.update(dt), t = this.fx.time.value, h = this.height, wind = this.fx.windAt(a.position, _v).sub(a.velocity);
    // the tip is a light pendulum in the draught: leans at once, comes back in a tenth of a second, and shivers for a moment
    const pull = clamp(Math.hypot(wind.x, wind.z) * 1.5, 0, 1.4) * h; this.stir = Math.max(ease(this.stir, 0, dt, 0.5), clamp(pull / h - 0.12));
    const len = Math.hypot(wind.x, wind.z) + 1e-5, shake = 0.03 + 0.35 * this.stir, gx = (wind.x / len) * pull + noise1(t * 6.5, this.seed) * h * 0.11 * shake, gz = (wind.z / len) * pull + noise1(t * 6.1, this.seed + 5) * h * 0.11 * shake;
    for (let i = 0; i < 2; i++) { const d = dt / 2; this.leanV.x += ((gx - this.lean.x) * 900 - this.leanV.x * 34) * d; this.leanV.y += ((gz - this.lean.y) * 900 - this.leanV.y * 34) * d; this.lean.addScaledVector(this.leanV, d); }
    this.lean.clampLength(0, h * 1.2); this.shown = ease(this.shown, this.goal, dt, this.goal > this.shown ? 0.35 : 0.05);
    const stretch = 1 + 0.035 * noise1(t * 1.3, this.seed + 9) + 0.10 * shake * noise1(t * 11, this.seed + 2) - 0.35 * clamp(this.lean.length() / h) * 0.6, hh = h * lerp(0.35, 1, this.shown) * stretch;
    this.u.uAt.value.set(a.position.x, a.position.y, a.position.z, hh); this.u.uForm.value.set(this.width * lerp(0.5, 1, this.shown) * (1.04 - 0.05 * (stretch - 1)), this.lean.x, this.lean.y, smoothstep(0, 0.25, this.shown));
    this.mesh.boundingSphere.center.copy(a.position).y += h * 0.5; this.mesh.visible = this.fx.near(a.position, 18); if (this.skin) { this.waxU.uGlow.value = this.shown * stretch; this.skin.visible = this.mesh.visible && isShown(this.body); this.skin.matrix.copy(this.body.matrixWorld); this.skin.matrixWorldNeedsUpdate = true; } this.lamp?.set(this.shown * stretch * (0.96 + 0.25 * shake * noise1(t * 9, this.seed + 3)));
  }
  dispose() { this.fx.live.delete(this); this.wisp?.dispose(); this.lamp?.remove(); if (this.skin) { this.skin.removeFromParent(); this.skin.material.dispose(); } this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}

// ------------------------------------------------------------------ fireplace

const FIRE_V = /* glsl */`
attribute float aI;
uniform vec4 uBox;         // width, depth, height, level
uniform vec4 uSeed;        // seed, layers, blue share, draught
varying vec3 vP; varying float vI;
void main() {
  float k = ( aI + 0.5 ) / uSeed.y - 0.5; vec3 right = vec3( viewMatrix[ 0 ][ 0 ], 0.0, viewMatrix[ 2 ][ 0 ] );
  vec3 ax = normalize( modelMatrix[ 0 ].xyz ), r = dot( right, ax ) < 0.0 ? -right : right;
  vec3 side = normalize( mix( ax, r, 0.55 ) );                                                     // half turned to the eye: never edge-on, never a flat board
  float y = position.y * 1.15;
  vec3 w = ( modelMatrix * vec4( 0.0, y * uBox.z, k * uBox.y, 1.0 ) ).xyz + side * position.x * uBox.x * 0.62;
  vP = vec3( position.x * 0.62, y, k ); vI = aI;
  gl_Position = projectionMatrix * viewMatrix * vec4( w, 1.0 );
}`;
const FIRE_F = /* glsl */`
uniform vec4 uBox, uSeed; varying vec3 vP; varying float vI;
void main() {
  float id = vI + uSeed.x, y = vP.y * uBox.z, x = vP.x * uBox.x, t = uTime;
  // everything rises, faster the higher it is; big slow swings below, curls above
  float rise = t * 1.25, up = vP.y;
  vec4 w1 = fxN( vec3( x * 9.0 + id * 3.1, y * 6.5 - rise * 6.5, id * 1.7 + t * 0.30 ) );
  vec4 w2 = fxN( vec3( x * 23.0 + id * 5.7, y * 15.0 - rise * 19.0, id * 2.3 + t * 0.55 ) );
  float X = x + ( w1.x * 0.060 + w2.x * 0.020 ) * smoothstep( 0.0, 0.55, up ) + uSeed.w * y * y;
  // the wood does not burn evenly: where a tongue stands and how high it gets changes all the time
  float cell = fxN( vec3( X * 13.0 + id * 7.0, t * 0.75 + id, id * 0.9 ) ).y, big = fxN( vec3( X * 4.0 + id * 2.0, t * 0.42, id * 1.3 + 4.0 ) ).z;
  float edge = 1.0 - pow( abs( vP.x ) * 2.0, 3.0 );
  float puff = 0.90 + 0.10 * sin( t * 15.0 + id * 2.0 + X * 9.0 );
  float h = uBox.w * edge * puff * clamp( 0.30 + 1.05 * cell + 0.50 * big, 0.0, 1.0 );             // gaps between the tongues
  float rel = clamp( up / max( h, 0.06 ), 0.0, 1.4 );                                              // 0 at the wood, 1 at the tip
  float v = h - up + ( w1.y * 0.16 + w2.y * 0.11 ) * smoothstep( 0.03, 0.4, up );                  // inside > 0. The noise tears the tips off
  float loose = fxN( vec3( X * 11.0 + id * 4.0, y * 5.0 - rise * 5.5, id * 2.1 + t * 0.2 ) ).x;    // pieces that have come off and burn out above the tip
  v = max( v, 0.30 * ( loose - 0.34 - 3.0 * abs( up - h - 0.09 ) ) * step( 0.12, h ) );
  float body = smoothstep( 0.0, 0.025 + 0.17 * rel, v ), core = smoothstep( 0.0, 0.20, v ) * smoothstep( 1.05, 0.15, rel );
  // a flame is a thin skin around gas: streaks where the skin is seen edge-on, clear in between
  float streak = 0.55 + 0.75 * fxN( vec3( X * 31.0 + 2.0 * w1.x + id * 5.0, y * 4.5 - rise * 5.0, id * 3.3 ) ).w, veil = 0.45 + 0.55 * smoothstep( 0.45, 0.0, abs( cell - 0.1 + 0.3 * w2.w ) );
  float base = smoothstep( 0.0, 0.13 + 0.07 * w1.z, up );                                          // clear just above the wood, where the gas is not burning yet
  float T = 1650.0 + 240.0 * core * ( 0.85 + 0.3 * w2.z ) - 80.0 * rel;                            // nearly white low in the middle, dark orange at the rim and the tips
  vec3 light = fxHot( T ) * 0.017 * body * ( 0.30 + 0.70 * core ) * clamp( streak, 0.12, 1.2 ) * veil * base;
  light += vec3( 0.10, 0.20, 1.0 ) * 90.0 * uSeed.z * smoothstep( 0.0, 0.05, v ) * smoothstep( 0.16, 0.0, up );
  // @out
}`;

/**
 * Wood or gas fire. at: middle of the bed of logs, its local x = width. {level 0..1}
 * coals: meshes that glow (logs, embers), see heat.js. Light flickers with the same noise as the flames.
 */
export class Fire {
  constructor(fx, { at, width = 0.55, depth = 0.22, height = 0.42, offset = null, level = 0, kind = 'wood', watts = 3.2, coals = null, light = true, sound = true, embers = kind === 'wood', layers = null, draught = 0 } = {}) {
    this.fx = fx; this.anchor = new Anchor(at, offset); this.goal = clamp(level); this.shown = this.goal; this.size = [width, depth, height]; this.embers = embers; this.r = rng(17); this.next = 1; this.kind = kind; this.crack = 2;
    const n = layers ?? ({ low: 3, medium: 4, best: 4, still: 5 }[fx.sys.quality] ?? 5);
    this.u = { uBox: { value: new THREE.Vector4(width, depth, height, this.shown) }, uSeed: { value: new THREE.Vector4(this.r() * 40, n, kind === 'gas' ? 1 : 0.25, draught) }, uKnee: { value: 3.8 }, uPeak: { value: 4600 }, uWarm: { value: 0.20 } };
    this.geometry = strip(1, n); this.material = glowMaterial(fx, 'fire', this.u, FIRE_V, FIRE_F); this.mesh = worldMesh(this.geometry, this.material, 5);
    this.mesh.boundingSphere.set(_v.set(0, height * 0.5, 0), Math.hypot(width, height, depth) * 0.62); fx.root.add(this.mesh); fx.live.add(this); this.anchor.update(0); this.place();
    this.lampAt = new THREE.Object3D(); this.lampAt.position.copy(this.anchor.position); this.lampAt.position.y += height * 0.45; fx.root.add(this.lampAt);
    this.lamp = light ? smallLight(fx.sys, this.lampAt, { watts, kelvin: 1950, range: 5, level: 0 }) : null; this.voice = sound ? new Loop(fx.sys, kind === 'gas' ? ['gas_fire', 'fire'] : ['fire', 'fireplace'], this.anchor.position) : null;
    this.coals = coals ? fx.heat(coals, { max: 1240, mode: 'coal', level: this.goal, rise: 60 }) : null;
  }
  get level() { return this.goal; }
  set level(v) { this.goal = clamp(+v || 0); if (this.coals) this.coals.level = this.goal; }
  place() { this.mesh.matrix.compose(this.anchor.position, this.anchor.quaternion, _s); this.mesh.matrixWorldNeedsUpdate = true; }
  update(dt) {
    if (this.goal <= 0 && this.shown < 0.01) { if (this.mesh.visible) { this.mesh.visible = false; this.lamp?.set(0); this.voice?.set(0); } return; }
    const a = this.anchor.update(dt), t = this.fx.time.value; this.place(); this.shown = ease(this.shown, this.goal, dt, this.kind === 'gas' ? 0.4 : 2.2);
    const f = 1 + 0.16 * noise1(t * 2.3, 1) + 0.10 * noise1(t * 6.7, 2) + 0.05 * noise1(t * 15, 3), [w, d, h] = this.size;
    this.u.uBox.value.w = this.shown * lerp(1, f, 0.45); this.mesh.visible = this.fx.near(a.position, 25);
    this.lampAt.position.set(a.position.x + noise1(t * 3.1, 4) * w * 0.06, a.position.y + h * (0.4 + 0.08 * noise1(t * 2.7, 5)), a.position.z); this.lamp?.set(this.shown * f); this.voice?.set(clamp(0.15 + 0.5 * this.shown), 1);
    if (this.embers && this.mesh.visible && (this.next -= dt * this.shown) < 0) { this.next = 0.25 + 1.3 * this.r(); this.fx.particles.ember({ at: _w.copy(a.position).setY(a.position.y + 0.05), area: w * 0.35 }); }
    if (this.kind === 'wood' && (this.crack -= dt * this.shown) < 0) { this.crack = 0.6 + 5 * this.r() ** 2; play(this.fx.sys, 'fire_crackle', a.position, 0.25 + 0.5 * this.r(), 0.8 + 0.5 * this.r()); if (this.r() < 0.3) this.fx.particles.sparks({ at: _w.copy(a.position).setY(a.position.y + 0.06), count: 5, speed: 1.2, heat: 1650, life: 0.7, spread: 0.9 }); }
    if (d > 0 && this.coals) this.coals.level = this.shown;
  }
  dispose() { this.fx.live.delete(this); this.lamp?.remove(); this.voice?.stop(); this.coals?.dispose(); this.lampAt.removeFromParent(); this.mesh.removeFromParent(); this.geometry.dispose(); this.material.dispose(); }
}
