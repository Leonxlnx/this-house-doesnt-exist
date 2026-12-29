// Shared by all effects: constants, anchors, procedural noise, the copy of the picture behind water, material patching.
import * as THREE from 'three';
import { paint } from './painted.js';

export const G = 9.81;                 // m/s2
export const SIGMA = 0.072;            // surface tension of water, N/m
export const RHO = 1000;               // kg/m3
export const TAU = Math.PI * 2;
export const DOWN = new THREE.Vector3(0, -1, 0);
export const UP = new THREE.Vector3(0, 1, 0);

export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
export const smoothstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
/** Moves a towards b with time constant tau (seconds), frame rate independent. */
export const ease = (a, b, dt, tau) => b + (a - b) * Math.exp(-dt / Math.max(tau, 1e-4));

/** Small seeded random generator (mulberry32). */
export function rng(seed = 1) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Smooth 1D noise, -1..1, for flicker and gusts. */
export function noise1(x, seed = 0) {
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  const h = (n) => { const s = Math.sin((n + seed * 57.31) * 127.1) * 43758.5453; return (s - Math.floor(s)) * 2 - 1; };
  return lerp(h(i), h(i + 1), u);
}

const _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _m = new THREE.Matrix4();

/**
 * Where an effect sits. `src` is an Object3D (followed every frame), a Vector3, [x, y, z] in three axes, or a function (out) => out.
 * `offset` is in the node's local three axes. After update(): position, quaternion, velocity (world, smoothed).
 */
export class Anchor {
  constructor(src, offset = null) {
    this.src = src ?? null;
    this.offset = offset ? new THREE.Vector3(...(Array.isArray(offset) ? offset : [offset.x, offset.y, offset.z])) : null;
    this.position = new THREE.Vector3(); this.quaternion = new THREE.Quaternion(); this.velocity = new THREE.Vector3();
    this.last = new THREE.Vector3(); this.fresh = true;
    this.node = src?.isObject3D ? src : null;
    this.update(0);
  }
  update(dt) {
    const s = this.src;
    if (this.node) {
      this.node.updateWorldMatrix(true, false);
      this.node.matrixWorld.decompose(this.position, this.quaternion, _s);
      if (this.offset) this.position.add(_v0.copy(this.offset).applyQuaternion(this.quaternion));
    } else if (typeof s === 'function') s(this.position);
    else if (Array.isArray(s)) this.position.fromArray(s);
    else if (s) this.position.set(s.x, s.y, s.z);
    if (this.fresh || dt <= 0) { if (this.fresh) this.last.copy(this.position); this.fresh = false; return this; }
    const k = 1 - Math.exp(-dt / 0.03);
    this.velocity.x += ((this.position.x - this.last.x) / dt - this.velocity.x) * k;
    this.velocity.y += ((this.position.y - this.last.y) / dt - this.velocity.y) * k;
    this.velocity.z += ((this.position.z - this.last.z) / dt - this.velocity.z) * k;
    this.last.copy(this.position);
    return this;
  }
}
const _v0 = new THREE.Vector3();

/** 'x' | '-y' ... in the node's BLENDER axes, a Vector3 or [x,y,z] in three axes, or null for world down. Result in local three axes. */
export function direction(sys, d) {
  if (!d) return null;
  if (typeof d === 'string') { const a = sys.axes?.axis?.(d); return a ? new THREE.Vector3().copy(a) : null; }
  return Array.isArray(d) ? new THREE.Vector3(...d).normalize() : new THREE.Vector3(d.x, d.y, d.z).normalize();
}

/** Is the node drawn? A broken or hidden mug takes its coffee with it, an effect lives next to the node and has to ask. */
export const isShown = (node) => { for (let o = node; o; o = o.parent) if (!o.visible) return false; return true; };

/** Local size of a node and its children, in the node's own frame: Box3 or null. */
export function localBox(node) {
  const box = new THREE.Box3(), b = new THREE.Box3();
  node.updateWorldMatrix(true, true);
  const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
  node.traverse((o) => {
    if (!o.isMesh || !o.geometry?.attributes?.position || o.userData.fx || /^col_/.test(o.name)) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    b.copy(o.geometry.boundingBox).applyMatrix4(_m.multiplyMatrices(inv, o.matrixWorld));
    box.union(b);
  });
  return box.isEmpty() ? null : box;
}

// ------------------------------------------------------------------ noise textures

let noise3 = null;
/** Tileable 3D gradient noise, four independent channels, 8 cells per tile, values about -1..1. One texture for everything. */
export function noiseTexture() {
  if (noise3) return noise3;
  const N = 32, P = 8, C = N / P, data = new Uint16Array(N * N * N * 4), r = rng(7), half = THREE.DataUtils.toHalfFloat;
  const grads = [];
  for (let c = 0; c < 4; c++) {
    const g = new Float32Array(P * P * P * 3);
    for (let i = 0; i < P * P * P; i++) {
      const z = r() * 2 - 1, a = r() * TAU, s = Math.sqrt(1 - z * z);
      g[i * 3] = s * Math.cos(a); g[i * 3 + 1] = s * Math.sin(a); g[i * 3 + 2] = z;
    }
    grads.push(g);
  }
  const fade = (t) => t * t * t * (t * (t * 6 - 15) + 10);
  let o = 0;
  for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const fx = (x + 0.5) / C, fy = (y + 0.5) / C, fz = (z + 0.5) / C;
    const ix = Math.floor(fx), iy = Math.floor(fy), iz = Math.floor(fz);
    const dx = fx - ix, dy = fy - iy, dz = fz - iz, u = fade(dx), v = fade(dy), w = fade(dz);
    for (let c = 0; c < 4; c++) {
      const g = grads[c]; let sum = 0;
      for (let k = 0; k < 8; k++) {
        const a = k & 1, b = (k >> 1) & 1, d = k >> 2;
        const i = (((iz + d) % P) * P * P + ((iy + b) % P) * P + ((ix + a) % P)) * 3;
        sum += (a ? u : 1 - u) * (b ? v : 1 - v) * (d ? w : 1 - w) * (g[i] * (dx - a) + g[i + 1] * (dy - b) + g[i + 2] * (dz - d));
      }
      data[o++] = half(clamp(sum * 1.6, -1.5, 1.5));
    }
  }
  const t = noise3 = new THREE.Data3DTexture(null, 32, 32, 32);
  t.format = THREE.RGBAFormat; t.type = THREE.HalfFloatType;
  t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping;
  t.unpackAlignment = 1; return paint(t, 'noise3');
}
export const GLSL_NOISE3 = /* glsl */`
uniform highp sampler3D uNoise3;
vec4 fxN( vec3 p ) { return textureLod( uNoise3, p * 0.125, 0.0 ); }   // p in cells, about -1..1
float fxIGN( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
`;

let bubbles = null;
/** Tileable foam: rg = normal, b = wall of the cell (thin bright lines), a = height. Two sizes of bubbles packed into each other. */
export function bubbleTexture() {
  if (bubbles) return bubbles;
  const t = bubbles = new THREE.DataTexture(null, 256, 256, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; return paint(t, 'bubbles');
}

const fabrics = {};
/** Tileable normal map of a cloth, uv in metres. 'terry': loops of 1.6 mm on a tile of 4 cm. 'weave': threads of 0.6 mm on a tile of 2.4 cm. */
export function fabricTexture(kind) {
  if (fabrics[kind]) return fabrics[kind];
  const t = fabrics[kind] = new THREE.DataTexture(null, 256, 256, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.setScalar(1 / (kind === 'terry' ? 0.04 : 0.024)); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; return paint(t, kind);
}

export function disposeTextures() { noise3?.dispose(); bubbles?.dispose(); noise3 = bubbles = null; for (const k of Object.keys(fabrics)) { fabrics[k].dispose(); delete fabrics[k]; } }

// ------------------------------------------------------------------ the picture behind water

/**
 * Refraction without a second render of the scene: when the first refracting effect of a frame is drawn, everything opaque
 * is already in the target, so one framebuffer blit gives the background. No blit when nothing refracting is on screen.
 * Works for half-float targets, with or without MSAA and with several attachments. When the scene is drawn straight to the
 * canvas (8 bit, tone mapped) or for mirrors and probes the materials fall back to normal alpha blending.
 */
export class SceneGrab {
  constructor(sys) {
    this.sys = sys; this.pool = []; this.off = false; this.copies = 0;
    this.uniforms = { uGrab: { value: null }, uGrabOn: { value: 0 }, uGrabRect: { value: new THREE.Vector4(0, 0, 1, 1) } };
    this.hook = (renderer, scene, camera) => this.begin(renderer, camera);
    this.black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); this.black.needsUpdate = true;
    this.uniforms.uGrab.value = this.black;
  }
  begin(renderer, camera) {
    const u = this.uniforms, rt = renderer.getRenderTarget();
    u.uGrabOn.value = 0;
    if (this.off || !rt || !rt.texture || rt.isWebGLCubeRenderTarget || rt.isWebGLArrayRenderTarget || camera !== this.sys.camera) return;
    const src = rt.texture;
    if (src.type !== THREE.HalfFloatType && src.type !== THREE.FloatType && src.type !== THREE.UnsignedInt5999Type && src.type !== THREE.UnsignedInt101111Type) return;
    const frame = renderer.info.render.frame;
    let t = this.pool.find((p) => p.w === rt.width && p.h === rt.height && p.type === src.type && p.format === src.format);
    if (!t) {
      if (this.pool.length > 1) this.pool.shift().rt.dispose();
      const target = new THREE.WebGLRenderTarget(rt.width, rt.height, { type: src.type, format: src.format, internalFormat: src.internalFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false });
      target.texture.name = 'fx.grab'; target.texture.colorSpace = src.colorSpace;
      t = { rt: target, w: rt.width, h: rt.height, type: src.type, format: src.format, frame: -1, src: null };
      this.pool.push(t);
    }
    if (t.frame !== frame || t.src !== rt) {
      if (!this.blit(renderer, rt, t.rt)) { this.off = true; return; }
      t.frame = frame; t.src = rt; this.copies++;
    }
    u.uGrab.value = t.rt.texture; u.uGrabOn.value = 1;
    renderer.getCurrentViewport(u.uGrabRect.value);
  }
  blit(renderer, from, to) {
    try {
      const gl = renderer.getContext(), st = renderer.state, props = renderer.properties;
      const a = props.get(from), pick = (f) => (Array.isArray(f) ? f[0] : f);
      const bound = pick(from.samples > 0 && a.__webglMultisampledFramebuffer ? a.__webglMultisampledFramebuffer : a.__webglFramebuffer);
      if (!bound) return false;
      renderer.initRenderTarget(to);
      const scissor = gl.isEnabled(gl.SCISSOR_TEST); if (scissor) gl.disable(gl.SCISSOR_TEST);
      st.bindFramebuffer(gl.READ_FRAMEBUFFER, bound);
      st.bindFramebuffer(gl.DRAW_FRAMEBUFFER, pick(props.get(to).__webglFramebuffer));
      gl.blitFramebuffer(0, 0, from.width, from.height, 0, 0, to.width, to.height, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      st.bindFramebuffer(gl.FRAMEBUFFER, bound);
      if (scissor) gl.enable(gl.SCISSOR_TEST);
      return true;
    } catch (e) { this.sys.report?.('fx.grab', e); return false; }
  }
  dispose() { this.pool.forEach((p) => p.rt.dispose()); this.pool.length = 0; this.black.dispose(); }
}

/** Fragment helpers for everything made of water. Needs three's physical shader; uses the room probes of the render module when they exist. */
export const GLSL_WATER = /* glsl */`
uniform sampler2D uGrab; uniform float uGrabOn; uniform vec4 uGrabRect;
uniform mat4 projectionMatrix;
#if defined( HL_PROBES )
vec3 hlEnv( vec3 R, float rough );                          // defined further down by the render patch
#endif
vec3 fxEnv( vec3 dv ) {                                   // room seen in a view space direction
  #if defined( HL_PROBES )
    return min( hlEnv( transformDirectionByInverseViewMatrix( dv, viewMatrix ), 0.03 ), vec3( 60.0 ) );
  #elif defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )
    return min( getIBLRadiance( dv, dv, 0.03 ), vec3( 60.0 ) );
  #else
    return vec3( 0.2 );
  #endif
}
vec3 fxBehind( vec3 p, vec3 d, float dist ) {               // what a refracted ray sees: p, d in view space
  if ( uGrabOn < 0.5 ) return fxEnv( d );
  vec4 c = projectionMatrix * vec4( p + d * dist, 1.0 );
  vec2 uv = c.xy / max( c.w, 1e-4 ) * 0.5 + 0.5;
  vec2 e = smoothstep( vec2( 0.0 ), vec2( 0.05 ), uv ) * smoothstep( vec2( 0.0 ), vec2( 0.05 ), 1.0 - uv );
  float on = c.w > 0.0 ? e.x * e.y : 0.0;
  vec3 s = textureLod( uGrab, ( uGrabRect.xy + clamp( uv, 0.003, 0.997 ) * uGrabRect.zw ) / vec2( textureSize( uGrab, 0 ) ), 0.0 ).rgb;
  if ( on < 0.995 ) s = mix( fxEnv( d ), s, on );
  return clamp( s, 0.0, 60.0 );
}
float fxFresnel( float nv ) { float x = 1.0 - clamp( nv, 0.0, 1.0 ), x2 = x * x; return 0.02 + 0.98 * x2 * x2 * x; }
/** spec: reflected light, diff: light scattered back by the body, scatter: 0 clear .. 1 opaque, trans: colour of the way through. */
vec4 fxWater( vec3 spec, vec3 diff, float scatter, vec3 behind, vec3 trans, float F, float cover ) {
  vec4 c;
  if ( uGrabOn > 0.5 ) c = vec4( spec + diff * scatter + behind * trans * ( ( 1.0 - F ) * ( 1.0 - scatter ) ), 1.0 );
  else {
    float pass = ( 1.0 - F ) * ( 1.0 - scatter ) * dot( trans, vec3( 0.3, 0.5, 0.2 ) );
    c = vec4( spec + diff * scatter + behind * trans * ( ( 1.0 - F ) * ( 1.0 - scatter ) * 0.14 ), 1.0 - pass * 0.86 );
  }
  return c * cover;
}
`;

// ------------------------------------------------------------------ materials

const missing = new Set();
function put(src, anchor, code, name) {
  if (!code) return src;
  if (!src.includes(anchor)) { if (!missing.has(anchor)) { missing.add(anchor); console.warn(`[fx] shader anchor ${anchor} not found for ${name}`); } return src; }
  return src.replace(anchor, () => `${anchor}\n${code}`);
}

/**
 * A MeshPhysicalMaterial with inserts, so that every effect gets the same sun, lamps, probes and tone as the rest of the house.
 * vNormal may change `objectNormal`, vPos may change `transformed`, fColor `diffuseColor`, fNormal `normal` (view space),
 * fOut may overwrite gl_FragColor (premultiplied, linear). `name` is the program cache key: same name = same source.
 */
export function physical(name, { params = {}, uniforms = {}, defines = {}, vPars = '', vNormal = '', vPos = '', fPars = '', fColor = '', fNormal = '', fOut = '', premultiplied = false, render = { type: 'standard' } }) {
  const m = new THREE.MeshPhysicalMaterial(params);
  m.name = `fx_${name}`;
  Object.assign(m.defines, defines);
  // Seen through and two sided: three.js draws such a thing twice (far side, near side), which is two large programs instead of one, and it looks for both of them anew in every picture
  m.forceSinglePass = true;
  if (premultiplied) { m.transparent = true; m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor; m.blendEquation = THREE.AddEquation; }
  m.userData.fxUniforms = uniforms; m.userData.render = render; m.userData.fx = true;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    let v = s.vertexShader, f = s.fragmentShader;
    v = put(v, '#include <common>', vPars, name);
    v = put(v, '#include <beginnormal_vertex>', vNormal, name);
    v = put(v, '#include <begin_vertex>', vPos, name);
    f = put(f, '#include <clipping_planes_pars_fragment>', fPars, name);
    f = put(f, '#include <color_fragment>', fColor, name);
    f = put(f, '#include <normal_fragment_maps>', fNormal, name);
    f = put(f, '#include <opaque_fragment>', fOut, name);
    s.vertexShader = v; s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => `fx:${name}:${JSON.stringify(defines)}`;
  return m;
}

/** World-space mesh (identity matrix) for shapes that a shader places. The caller keeps mesh.boundingSphere up to date. */
export function worldMesh(geometry, material, order = 0) {
  const m = new THREE.Mesh(geometry, material);
  m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = true;
  m.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 0.1);
  m.castShadow = false; m.receiveShadow = true; m.renderOrder = order; m.visible = false;
  m.userData.fx = true; m.userData.reactive = true;
  m.raycast = () => {};                    // effects never catch the aim ray
  return m;
}

// ------------------------------------------------------------------ sound

/** Loop that only exists while it is audible. Unknown names and a missing audio module are fine; it asks again now and then, sound may start later. */
export class Loop {
  constructor(sys, names, at) { this.sys = sys; this.names = Array.isArray(names) ? names : [names]; this.at = at; this.h = null; this.wait = 0; this.gain = 0; }
  set(gain, rate = 1) {
    this.gain = gain;
    if (gain < 0.004) { if (this.h) { try { this.h.stop?.(); } catch { /* gone */ } this.h = null; } return; }
    if (!this.h && --this.wait < 0) {
      for (const n of this.names) { try { this.h = this.sys.audio?.loop?.(n, { at: this.at, gain, rate }) ?? null; } catch { this.h = null; } if (this.h) break; }
      if (!this.h) this.wait = 200;
    }
    if (this.h) { this.h.gain = gain; this.h.rate = rate; }
  }
  stop() { this.set(0); }
}
export function play(sys, name, at, gain = 1, rate = 1) { try { sys.audio?.play?.(name, { at, gain, rate }); } catch { /* no sound */ } }

/** Small light through the engine's pool. Never fails: without the engine it is a silent object. */
export function smallLight(sys, node, o) {
  let h = null;
  try { h = sys.lights?.small?.(node, { type: 'point', ...o }) ?? null; } catch { h = null; }
  return { set(v) { try { h?.set?.(v); } catch { /* gone */ } }, remove() { try { h?.set?.(0); h?.remove?.(); } catch { /* gone */ } h = null; } };
}
