// Everything solid writes three pictures (glsl.js, OUTPUT): the light that nothing covers, the light that corners cover with the distance, direction with roughness. Direct3D is given such a shader twice:
// the driver of the browser (ANGLE) builds it beside the page for its FIRST output only, and once more for all three at its first draw, inside the thread that shows the picture. Twice the work, and the picture
// stands still for the second half of it. So on its way to the driver every such text becomes one with ONE output, a picture of four whole numbers that holds all three (128 bits instead of 160), and a small
// pass takes it apart again: nobody else has to know. A shader is written as ever, with gl_FragColor, hlOut1 and hlOut2.
//   install(gl)            from now on every text goes through onePicture()
//   packed(w, h, depth)    the target for what is solid
//   new Apart(fs).run(...) packed -> the three textures; .colour(...) -> only the light of a probe or mirror view (hlMode 1)
// '?no=onepicture' leaves it out. No WebGL call is changed for shaders with one output (glass, passes).
import * as THREE from 'three';
import { fsMaterial, target } from './fullscreen.js';

/** Two colours with 11 bits each and a common power of two (6 bits), the brightness of the mirror picture as half a float, direction, roughness and flag as they were. */
const PACK = /* glsl */`
uvec2 hlPk( vec3 c ) {
  c = clamp( c, 0.0, 60000.0 ); int e = max( int( floatBitsToUint( max( max( c.r, c.g ), c.b ) ) >> 23 ) - 127, - 31 );
  uvec3 u = uvec3( min( c * exp2( float( 10 - e ) ) + 0.5, 2047.0 ) ); return uvec2( u.r | u.g << 11 | u.b << 22, u.b >> 10 | uint( e + 31 ) << 1 );
}
void main() {
  hlSolid(); uvec2 a = hlPk( pc_fragColor.rgb ), b = hlPk( hlOut1.rgb ); uvec4 k = uvec4( clamp( hlOut2, 0.0, 1.0 ) * 255.0 + 0.5 );
  hlPacked = uvec4( a.x, b.x, a.y | b.y << 7 | packHalf2x16( vec2( pc_fragColor.a, 0.0 ) ) << 16, k.x | k.y << 8 | k.z << 16 | k.w << 24 );
}
`;
const UNPACK = /* glsl */`
uniform highp usampler2D uSrc;
vec3 un( uint x, uint y ) { return vec3( x & 2047u, x >> 11 & 2047u, x >> 22 | ( y & 1u ) << 10 ) * exp2( float( int( y >> 1 & 63u ) - 41 ) ); }
`;

const OUT = (n) => new RegExp(`layout\\s*\\(\\s*location\\s*=\\s*${n}\\s*\\)\\s*out\\s+highp\\s+vec4\\s+(\\w+)\\s*;`);
const FIRST = OUT(0), SECOND = OUT(1), THIRD = OUT(2), MAIN = /void\s+main\s*\(\s*(void)?\s*\)\s*\{/;
/** The text of a fragment shader with one output, or the same text when it has one anyway. Pure text, works without three.js (tests, app/shaders.mjs). */
export function onePicture(text) {
  if (typeof text !== 'string' || !text.includes('hlOut1') || text.includes('hlPacked') || /#define HL_(GLASS|BLEND)\b/.test(text)) return text;
  const a = FIRST.exec(text), b = SECOND.exec(text), c = THIRD.exec(text); if (!a || !b || !c || a[1] !== 'pc_fragColor' || b[1] !== 'hlOut1' || c[1] !== 'hlOut2' || !MAIN.test(text)) return text;
  return `${text.replace(FIRST, 'layout(location = 0) out highp uvec4 hlPacked;\nhighp vec4 pc_fragColor = vec4( 0.0 );').replace(SECOND, 'highp vec4 hlOut1 = vec4( 0.0 );').replace(THIRD, 'highp vec4 hlOut2 = vec4( 0.0 );').replace(MAIN, 'void hlSolid() {')}\n${PACK}`;
}
/** Once per context. */
export function install(gl) {
  if (gl.hlOnePicture) return; const before = gl.shaderSource, attach = gl.attachShader, texts = new WeakSet(), large = new WeakSet(); gl.hlOnePicture = true;
  /** Programs that write whole numbers, and those with a long text (latershaders.js draws them once before they are needed). */
  gl.hlWhole = new WeakSet(); gl.hlLarge = new WeakSet();
  gl.shaderSource = function (shader, text) { const t = onePicture(text); if (t !== text) texts.add(shader); if (t?.length > 6000) large.add(shader); return before.call(this, shader, t); };
  gl.attachShader = function (program, shader) { if (texts.has(shader)) this.hlWhole.add(program); if (large.has(shader)) this.hlLarge.add(program); return attach.call(this, program, shader); };
}
/** Four whole numbers of 32 bits per point, with the depth that is handed in. */
export function packed(w, h, depth, name = 'solid') {
  const t = target(w, h, { type: THREE.UnsignedIntType, format: THREE.RGBAIntegerFormat, filter: THREE.NearestFilter, name }); t.texture.internalFormat = 'RGBA32UI'; t.depthBuffer = true; t.depthTexture = depth; return t;
}

const known = new WeakMap();
/** On for everybody since 27 Dec 23:40 (looked at: S05, S08, S09; first visit: two stops of 5.6 and 2.3 s on the page less). '?no=onepicture' = three pictures. Every browser that runs WebGL 2 here can draw into whole numbers of 32 bits. */
export const wanted = (sys) => !/(^|,)onepicture(,|$)/.test(sys?.params?.get?.('no') ?? '');
/** The Apart of this renderer, or null when everything solid writes three pictures as before. */
export const apartOf = (renderer) => known.get(renderer) ?? null;

export class Apart {
  constructor(fs) {
    this.fs = fs; known.set(fs.renderer, this);
    this.three = fsMaterial('one to three', `layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1; layout(location = 2) out vec4 o2; uniform highp sampler2D uDepth; uniform vec2 uProj;${UNPACK}
void main() {
  ivec2 at = ivec2( gl_FragCoord.xy ); uvec4 p = texelFetch( uSrc, at, 0 ); float d = texelFetch( uDepth, at, 0 ).r;
  o0 = vec4( un( p.x, p.z ), unpackHalf2x16( p.z >> 16 ).x ); o1 = vec4( un( p.y, p.z >> 7 ), d < 1.0 ? uProj.y / ( d * 2.0 - 1.0 + uProj.x ) : 0.0 ); o2 = vec4( p.w & 255u, p.w >> 8 & 255u, p.w >> 16 & 255u, p.w >> 24 ) / 255.0;
}`, { uSrc: { value: null }, uDepth: { value: null }, uProj: { value: new THREE.Vector2() } });
    this.one = fsMaterial('one to light', `${UNPACK} void main() { uvec4 p = texelFetch( uSrc, ivec2( gl_FragCoord.xy ), 0 ); o0 = vec4( un( p.x, p.z ), 1.0 ); }`, { uSrc: { value: null } });
  }
  /** from: packed target, depth: its depth texture, to: target with three pictures (without that depth), camera: whose picture it is. */
  run(from, depth, to, camera) { const u = this.three.uniforms, e = camera.projectionMatrix.elements; u.uSrc.value = from.texture; u.uDepth.value = depth; u.uProj.value.set(e[10], e[14]); this.fs.render(this.three, to); }
  colour(from, to, layer = 0) { this.one.uniforms.uSrc.value = from.texture; this.fs.render(this.one, to, layer); }
}

/**
 * The house from another eye (room probe, mirror): what is solid goes into the packed target, and when the first thing that is seen through comes, the light of it is unpacked into the target with one picture (it has the
 * same depth) and the rest is drawn over it. The turn is a triangle without a size at the head of the transparent things, as in oneoutput.js.
 */
export class Whole {
  constructor(renderer, scene) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); g.boundingSphere = new THREE.Sphere();
    const o = (this.first = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ name: 'one output', transparent: true, colorWrite: false, depthWrite: false, depthTest: false }))); o.name = 'one output'; o.frustumCulled = false; o.visible = false; o.renderOrder = -1e9; o.userData.renderInternal = true; o.raycast = () => {};
    this.renderer = renderer; this.scene = scene; this.solid = this.to = null; o.onBeforeRender = () => this.turn(); scene.add(o);
  }
  turn() { const { solid, to } = this; if (!solid) return; this.solid = null; apartOf(this.renderer).colour(solid, to); this.renderer.setRenderTarget(to); }
  /** A picture may come in parts (probes.js): clear only for the first of them, and last() says after each whether it was the last one. Only that one may hold what is seen through, and it alone may have `first` in its list. */
  render(camera, solid, to, clear = true, last = null) { const { first, renderer } = this; this.solid = solid; this.to = to; renderer.setRenderTarget(solid); if (clear) renderer.clear(); first.visible = true; try { renderer.render(this.scene, camera); } finally { first.visible = false; if (last === null || last()) this.turn(); else this.solid = null; } }
}
