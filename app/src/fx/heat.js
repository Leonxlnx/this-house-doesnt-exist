// Hot metal and embers: heating wires of a toaster, the bars of an oven or a grill, a glass-ceramic zone, the coals of a wood fire.
// The colour is that of a black body at the simulated temperature. A skin with the same geometry adds the light, so the material below stays as it is.
import * as THREE from 'three';
import { clamp, isShown, noise1, smallLight } from './util.js';
import { blackbody, glowMaterial } from './shading.js';

const ROOM = 295, _c = new THREE.Color(), _v = new THREE.Vector3();

const VERTEX = /* glsl */`
varying vec3 vP, vN; varying vec2 vF;
#ifdef FX_BAND
uniform vec4 uBand;       // centre of a round zone (world x, z), inner and outer radius
#endif
void main() {
  vec4 w = modelMatrix * vec4( position, 1.0 ); vP = w.xyz; vN = normalize( mat3( modelMatrix ) * normal );
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
const FRAGMENT = /* glsl */`
uniform vec4 uHot;        // temperature in K, unevenness, coal 0 / 1, seed
varying vec3 vP, vN;
#ifdef FX_BAND
uniform vec4 uBand;
#endif
void main() {
  float T = uHot.x, e = 0.85;
  if ( uHot.z > 0.5 ) {
    // embers: hottest in the cracks and where air gets in, ash on top, every spot breathes
    vec4 a = fxN( vP * 26.0 + uHot.w ), b = fxN( vP * 71.0 + a.xyz * 0.7 + vec3( 0.0, uTime * 0.05, 0.0 ) );
    float breath = fxN( vec3( vP.xz * 11.0, uTime * 0.35 + uHot.w ) ).x, crack = exp( -9.0 * abs( a.x + 0.35 * b.x ) ), under = 0.5 - 0.5 * vN.y;
    float alive = smoothstep( -0.15, 0.55, fxN( vP * 8.0 + uHot.w * 1.7 ).y + 0.5 * under + 0.3 * breath );                       // only some places burn
    T *= 0.58 + alive * ( 0.13 * crack + 0.12 * under + 0.12 * clamp( b.y + 0.3, 0.0, 1.0 ) ) + 0.05 * breath; e = 0.35 + 0.5 * alive;
  } else T *= 1.0 + uHot.y * fxN( vP * 14.0 + uHot.w ).x;
  #ifdef FX_BAND
    float r = length( vP.xz - uBand.xy ), wire = 0.72 + 0.28 * sin( r * 900.0 + 2.5 * fxN( vec3( vP.xz * 30.0, 2.0 ) ).x );      // the coiled ribbon under the glass
    e *= smoothstep( uBand.w, uBand.w - 0.004, r ) * smoothstep( uBand.z, uBand.z + 0.004, r ) * wire * 0.55;
  #endif
  if ( T < 720.0 ) discard;                                                     // the first dull red
  vec3 light = fxHot( T ) * e;
  // @out
}`;

/**
 * what: mesh, group or array of them. level 0..1 = electrical power; the temperature follows by itself (radiation and convection).
 * max: temperature in K at full power (toaster wire 1150, oven bar 950, grill 1100, embers 1240). rise: seconds, about 63 % of the way.
 * uneven: 0.03 = 3 % hotter and colder places. mode: 'metal' | 'coal'. watts: light it throws into the room at full power (0 = none).
 * band: {center: node or point, inner, outer} metres, only this ring glows (zone of a glass cooktop).
 */
export class Heat {
  constructor(fx, what, { max = 1150, level = 0, rise = 6, uneven = 0.03, mode = 'metal', watts = 0, band = null } = {}) {
    this.fx = fx; this.max = max; this.rise = rise; this.goal = clamp(level); this.T = ROOM + (max - ROOM) * (level > 0 ? level ** 0.35 : 0); this.skins = [];
    this.u = { uHot: { value: new THREE.Vector4(this.T, uneven, mode === 'coal' ? 1 : 0, Math.random() * 20) }, uBand: { value: new THREE.Vector4() }, uKnee: { value: 3 }, uPeak: { value: 0 } };
    if (band) { const p = fx.particles.at(band.center, _v); this.u.uBand.value.set(p.x, p.z, band.inner ?? 0, band.outer ?? 0.09); }
    this.material = glowMaterial(fx, 'heat', this.u, VERTEX, FRAGMENT, { side: THREE.FrontSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4, defines: band ? { FX_BAND: 1 } : {} });
    const meshes = []; for (const n of Array.isArray(what) ? what : [what]) n?.traverse?.((o) => { if (o.isMesh && !o.userData.fx && !/^col_/.test(o.name)) meshes.push(o); });
    for (const m of meshes) {
      const s = new THREE.Mesh(m.geometry, this.material); s.matrixAutoUpdate = false; s.renderOrder = 2; s.castShadow = false; s.visible = false; s.raycast = () => {}; s.userData.fx = true; s.userData.reactive = true; s.name = 'fx_heat'; s.userData.over = m;
      fx.root.add(s); this.skins.push(s);
    }
    this.lamp = watts > 0 && meshes[0] ? smallLight(fx.sys, meshes[0], { watts, color: blackbody(max).toArray().map((v, i, a) => v / a[0]), range: 1, level: 0 }) : null; fx.live.add(this);
  }
  get level() { return this.goal; }
  set level(v) { this.goal = clamp(+v || 0); }
  /** Kelvin. */
  get temperature() { return this.T; }
  set temperature(v) { this.T = Math.max(ROOM, v); }
  update(dt) {
    const span = this.max - ROOM, n = Math.max(1, Math.ceil((dt / this.rise) * 12)), h = dt / n;
    if (this.goal > 0 || this.T > ROOM + 1) for (let i = 0; i < n; i++) this.T += (this.goal - (0.72 * (this.T ** 4 - ROOM ** 4)) / (this.max ** 4 - ROOM ** 4) - (0.28 * (this.T - ROOM)) / span) * (span / this.rise) * h * 1.6;
    const hot = this.T > 725; this.u.uHot.value.x = this.T; this.u.uPeak.value = blackbody(this.T, _c).r * 0.85;
    for (const s of this.skins) { const m = s.userData.over; s.visible = hot && !!m.parent && isShown(m); if (s.visible) { s.matrix.copy(m.matrixWorld); s.matrixWorldNeedsUpdate = true; } }
    if (this.lamp) { const a = blackbody(this.T, _c).r, b = blackbody(this.max, _c).r; this.lamp.set(hot ? (a / b) * (this.u.uHot.value.z ? 1 + 0.1 * noise1(this.fx.time.value * 2, 8) : 1) : 0); }
  }
  dispose() { this.fx.live.delete(this); this.lamp?.remove(); for (const s of this.skins) s.removeFromParent(); this.skins.length = 0; this.material.dispose(); }
}
