// history() follows the Catmull-Rom filtering of Matt Pettineo (MIT licence, notice in CREDITS.md).
// Temporal resolve. One pass does anti-aliasing, upsampling from the render size to the canvas size, and accumulation: while the
// camera and the scene rest every pixel becomes the plain average of up to MAX_STILL jittered frames, which also cleans the noise of
// soft shadows and ambient occlusion. In motion the history is clipped to the colours around the pixel.
import * as THREE from 'three';
import { fsMaterial, target, FS_COMMON } from './fullscreen.js';
import { proxyOf, followMesh } from './shadows.js';
import { halton } from './noise.js';

export const RECTS = 8;
const MAX_STILL = 256, MAX_MOVING = 16, MAX_RECT = 9;

const RESOLVE = /* glsl */`
${FS_COMMON}
uniform highp sampler2D uColor;        // this frame, render size, jittered
uniform highp sampler2D uDepth;
uniform highp sampler2D uVelocity;     // previous uv - this uv, 9 = nothing moved here
uniform highp sampler2D uHistory;      // canvas size, rgb + weight of the samples so far
uniform highp sampler2D uExposure;
uniform highp mat4 uReproject;         // ndc of this frame -> ndc of the previous frame, both without jitter
uniform vec4 uIn;                      // render size, 1 / render size
uniform vec4 uOut;                     // canvas size, 1 / canvas size
uniform vec2 uJitter;                  // in render pixels
uniform vec4 uMode;                    // history valid, camera moved, scene light changed, highest weight
uniform vec4 uRects[ ${RECTS} ];
uniform int uRectCount;
uniform float uHasVelocity;
uniform float uDither;

vec3 toYcc( vec3 c ) { return vec3( dot( c, vec3( 0.25, 0.5, 0.25 ) ), dot( c, vec3( 0.5, 0.0, -0.5 ) ), dot( c, vec3( -0.25, 0.5, -0.25 ) ) ); }
vec3 toRgb( vec3 c ) { float t = c.x - c.z; return vec3( t + c.y, c.x + c.z, t - c.y ); }
vec3 squash( vec3 c, float e ) { return c / ( 1.0 + max3( c ) * e ); }          // bright pixels must not win every average
vec3 unsquash( vec3 c, float e ) { return c / max( 1.0 - max3( c ) * e, 1e-3 ); }

vec4 history( vec2 uv ) {                                                       // Catmull-Rom in 5 reads
  vec2 p = uv * uOut.xy, c = floor( p - 0.5 ) + 0.5, f = p - c;
  vec2 w0 = f * ( -0.5 + f * ( 1.0 - 0.5 * f ) ), w1 = 1.0 + f * f * ( -2.5 + 1.5 * f ), w2 = f * ( 0.5 + f * ( 2.0 - 1.5 * f ) ), w3 = f * f * ( -0.5 + 0.5 * f );
  vec2 w12 = w1 + w2, t0 = ( c - 1.0 ) * uOut.zw, t3 = ( c + 2.0 ) * uOut.zw, t12 = ( c + w2 / w12 ) * uOut.zw;
  vec4 mid = textureLod( uHistory, t12, 0.0 );
  vec3 s = textureLod( uHistory, vec2( t12.x, t0.y ), 0.0 ).rgb * ( w12.x * w0.y ) + textureLod( uHistory, vec2( t0.x, t12.y ), 0.0 ).rgb * ( w0.x * w12.y )
    + mid.rgb * ( w12.x * w12.y ) + textureLod( uHistory, vec2( t3.x, t12.y ), 0.0 ).rgb * ( w3.x * w12.y ) + textureLod( uHistory, vec2( t12.x, t3.y ), 0.0 ).rgb * ( w12.x * w3.y );
  float w = w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y;
  return vec4( max( s / w, vec3( 0.0 ) ), mid.a );
}

void main() {
  float e = texelFetch( uExposure, ivec2( 0 ), 0 ).r;
  vec2 p = vUv * uIn.xy;                                                        // this pixel in render pixels, without jitter
  ivec2 c = ivec2( floor( p + uJitter ) ), top = ivec2( uIn.xy ) - 1;
  float ratio = uOut.x * uIn.z, k = 2.29 * ratio * ratio, sum = 0.0, best = 1e9;
  vec3 col = vec3( 0.0 ), m1 = vec3( 0.0 ), m2 = vec3( 0.0 ), lo = vec3( 1e9 ), hi = vec3( -1e9 );
  ivec2 front = clamp( c, ivec2( 0 ), top );
  float near = 2.0, peak = 0.0;
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) {
    ivec2 q = clamp( c + ivec2( x, y ), ivec2( 0 ), top );
    vec3 t = squash( texelFetch( uColor, q, 0 ).rgb, e ), s = toYcc( t );
    peak = max( peak, max3( t ) );
    vec2 d = vec2( c + ivec2( x, y ) ) + 0.5 - uJitter - p;
    float w = exp( -k * dot( d, d ) );
    col += s * w; sum += w;
    m1 += s; m2 += s * s; lo = min( lo, s ); hi = max( hi, s );
    if ( ( x == 0 || y == 0 ) ) { float z = texelFetch( uDepth, q, 0 ).r; if ( z < near ) { near = z; front = q; } }
  }
  col /= max( sum, 1e-5 );
  if ( ! ( abs( col.x ) + abs( col.y ) + abs( col.z ) < 1e6 ) ) col = vec3( 0.0 );       // a broken pixel must not spread
  float trust = clamp( sum / 1.15, 0.02, 1.0 );                                 // a sample far from the pixel centre says little

  // where was this surface in the last frame?
  vec2 back = vUv;
  if ( uMode.y > 0.5 ) { vec4 n = uReproject * vec4( vUv * 2.0 - 1.0, near * 2.0 - 1.0, 1.0 ); back = n.xy / n.w * 0.5 + 0.5; }
  bool moved = false;
  if ( uHasVelocity > 0.5 ) { vec2 v = texelFetch( uVelocity, front, 0 ).rg; if ( v.x < 4.0 ) { back = vUv + v; moved = true; } }
  vec2 step_ = ( back - vUv ) * uOut.xy;
  bool still = !moved && dot( step_, step_ ) < 1e-6;
  bool inside = back.x > 0.0 && back.y > 0.0 && back.x < 1.0 && back.y < 1.0 && uMode.x > 0.5;

  bool busy = uMode.z > 0.5 || !still;
  float most = busy ? min( uMode.w, ${MAX_MOVING.toFixed(1)} ) : uMode.w;
  if ( uRectCount < 0 ) { busy = true; most = min( most, ${MAX_RECT.toFixed(1)} ); }
  for ( int i = 0; i < uRectCount; i ++ ) if ( all( greaterThan( vUv, uRects[ i ].xy ) ) && all( lessThan( vUv, uRects[ i ].zw ) ) ) { busy = true; most = min( most, ${MAX_RECT.toFixed(1)} ); }

  vec4 h = still ? texelFetch( uHistory, ivec2( gl_FragCoord.xy ), 0 ) : inside ? history( back ) : vec4( 0.0 );
  vec3 old = toYcc( squash( h.rgb, e ) );
  float n = inside ? min( h.a, most ) : 0.0;
  if ( busy && n > 0.0 ) {
    vec3 mean = m1 / 9.0, dev = sqrt( max( m2 / 9.0 - mean * mean, vec3( 0.0 ) ) ) * ( still ? 1.7 : 1.15 ) + vec3( 0.0015, 0.0008, 0.0008 );
    vec3 a = max( mean - dev, min( lo, mean ) ), b = min( mean + dev, max( hi, mean ) );
    vec3 r = old - mean, ext = max( ( b - a ) * 0.5, 1e-5 ), mid = ( a + b ) * 0.5, u = abs( ( old - mid ) / ext );
    float far = max( u.x, max( u.y, u.z ) );
    if ( far > 1.0 ) { old = mid + ( old - mid ) / far; n = min( n, mix( n, 4.0, clamp( ( far - 1.0 ) * 0.5, 0.0, 1.0 ) ) ); }
    float speed = length( step_ );
    n = min( n, mix( ${MAX_MOVING.toFixed(1)}, 7.0, clamp( speed / 24.0, 0.0, 1.0 ) ) );
  }
  vec3 was = max( toRgb( old ), vec3( 0.0 ) );
  if ( busy ) was *= min( 1.0, peak / max( max3( was ), 1e-5 ) );                // a clipped colour may leave the range of its neighbours
  vec3 sum3 = ( was * n + toRgb( col ) * trust ) / ( n + trust );
  // half floats round: a little noise keeps a long average moving towards the true value
  float g = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) + uDither ) - 0.5;
  o0 = vec4( max( unsquash( max( sum3, vec3( 0.0 ) ), e ), vec3( 0.0 ) ) * ( 1.0 + g / 1024.0 ), n + trust );
}
`;

const VELOCITY_VERT = /* glsl */`
uniform mat4 uPrevModel;
uniform mat4 uPrevVP;
uniform mat4 uThisVP;
varying vec4 vA; varying vec4 vB;
#include <common>
#include <uv_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
void main() {
  #include <uv_vertex>
  #include <beginnormal_vertex>
  #include <skinbase_vertex>
  #include <begin_vertex>
  #include <morphtarget_vertex>
  #include <skinning_vertex>
  vec4 p = vec4( transformed, 1.0 );
  #ifdef USE_INSTANCING
    p = instanceMatrix * p;
  #endif
  vec4 w = modelMatrix * p;
  vA = uThisVP * w; vB = uPrevVP * ( uPrevModel * p );
  gl_Position = projectionMatrix * viewMatrix * w;
}
`;
const VELOCITY_FRAG = /* glsl */`
varying vec4 vA; varying vec4 vB;
void main() { gl_FragColor = vec4( vB.w > 0.0 ? ( vB.xy / vB.w - vA.xy / vA.w ) * 0.5 : vec2( 3.0 ), 0.0, 1.0 ); }
`;

export class Temporal {
  constructor(fs, renderer) {
    this.fs = fs; this.renderer = renderer;
    this.jitter = new THREE.Vector2(); this.jitterNdc = new THREE.Vector2();
    this.index = 0;
    this.valid = false;
    this.still = 0;                       // frames since camera and light last changed
    this.history = []; this.turn = 0;
    this.velocity = null;
    this.thisVP = new THREE.Matrix4(); this.prevVP = new THREE.Matrix4(); this.inverse = new THREE.Matrix4();
    const u = (this.u = {
      uColor: { value: null }, uDepth: { value: null }, uVelocity: { value: null }, uHistory: { value: null }, uExposure: { value: null }, uReproject: { value: new THREE.Matrix4() },
      uIn: { value: new THREE.Vector4() }, uOut: { value: new THREE.Vector4() }, uJitter: { value: this.jitter }, uMode: { value: new THREE.Vector4() },
      uRects: { value: Array.from({ length: RECTS }, () => new THREE.Vector4()) }, uRectCount: { value: 0 }, uHasVelocity: { value: 0 }, uDither: { value: 0 },
    });
    this.resolve = fsMaterial('temporal', RESOLVE, u);
    this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false;
    this.mover = new THREE.ShaderMaterial({
      name: 'velocity', vertexShader: VELOCITY_VERT, fragmentShader: VELOCITY_FRAG, side: THREE.DoubleSide, depthWrite: false, blending: THREE.NoBlending,
      polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2, uniforms: { uPrevModel: { value: new THREE.Matrix4() }, uPrevVP: { value: this.prevVP }, uThisVP: { value: this.thisVP } },
    });
    this.mover.userData.renderInternal = true;
  }

  resize(w, h, W, H) {
    this.u.uIn.value.set(w, h, 1 / w, 1 / h); this.u.uOut.value.set(W, H, 1 / W, 1 / H);
    if (!this.history[0] || this.history[0].width !== W || this.history[0].height !== H) {
      for (const t of this.history) t.dispose();
      this.history = [0, 1].map((i) => target(W, H, { name: `history${i}` }));
      this.valid = false;
    }
    if (this.velocity) { this.velocity.depthTexture = null; this.velocity.dispose(); this.velocity = null; }     // the depth texture belongs to the main target
    this.size = [w, h];
  }

  /** Average of everything so far (HDR, canvas size). */
  get texture() { return this.history[this.turn].texture; }
  get samples() { return this.still; }

  reset() { this.valid = false; this.still = 0; this.index = 0; }

  /** Starts a frame: picks the sub-pixel offset and finds out whether the camera moved. Call with the clean projection matrix. */
  begin(camera) {
    this.prevVP.copy(this.thisVP);
    this.thisVP.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    let d = 0; const a = this.thisVP.elements, b = this.prevVP.elements;
    for (let i = 0; i < 16; i++) d = Math.max(d, Math.abs(a[i] - b[i]));
    this.moved = d > 1e-7;
    this.inverse.copy(this.thisVP).invert();
    this.u.uReproject.value.multiplyMatrices(this.prevVP, this.inverse);
    // moving: a short pattern that repeats while the history is young; still: a long one that never repeats
    this.index++;
    const [w, h] = this.size, long = Math.round(8 * (this.u.uOut.value.x / w) ** 2 / 4) * 4 + 8, i = (this.still > 2 ? this.index % 1024 : this.index % long) + 1;
    this.jitter.set(halton(i, 2) - 0.5, halton(i, 3) - 0.5);
    this.jitterNdc.set((2 * this.jitter.x) / w, (2 * this.jitter.y) / h);
  }

  /** Draws how the moved things moved, against the finished depth buffer. moved: entries of the scene index. */
  drawVelocity(moved, camera, depthTexture) {
    const list = this.scene.children; list.length = 0;
    for (const e of moved) {
      const o = e.mesh;
      if (!e.visible || !o.isMesh || o.isBatchedMesh || e.transparent || (o.hsRec && o.hsRec.batched)) continue;
      if (!e.velocity) {
        e.velocity = proxyOf(o, this.mover);
        const mover = this.mover;
        e.velocity.onBeforeRender = () => { mover.uniforms.uPrevModel.value.copy(e.prevMatrix); mover.uniformsNeedUpdate = true; };
      } else followMesh(e.velocity, o);
      list.push(e.velocity);
    }
    this.u.uHasVelocity.value = list.length ? 1 : 0;
    if (!list.length) return;
    if (!this.velocity) {
      this.velocity = target(this.size[0], this.size[1], { format: THREE.RGFormat, filter: THREE.NearestFilter, name: 'velocity' });
      this.velocity.depthBuffer = true; this.velocity.depthTexture = depthTexture;
    }
    const r = this.renderer;
    r.setRenderTarget(this.velocity);
    r.setClearColor(CLEAR, 1); r.clear(true, false, false); r.setClearColor(BLACK, 0);
    r.render(this.scene, camera);
    list.length = 0;
  }

  /**
   * color: lit picture of this frame; lightChanged: shadows, lamps or time of day changed; rects/rectCount: areas with
   * moving content (-1 = everywhere); exposure: 1 x 1 texture.
   */
  render({ color, depth, lightChanged, rects, rectCount, exposure }) {
    const u = this.u, next = 1 - this.turn;
    if (this.moved || lightChanged) this.still = 0; else this.still++;
    for (let i = 0; i < rectCount; i++) u.uRects.value[i].copy(rects[i]);
    u.uRectCount.value = rectCount;
    u.uColor.value = color; u.uDepth.value = depth; u.uVelocity.value = this.velocity ? this.velocity.texture : color;
    u.uHistory.value = this.history[this.turn].texture; u.uExposure.value = exposure;
    // after a stop the blurred history of the motion must fade: its weight starts low and grows
    u.uMode.value.set(this.valid ? 1 : 0, this.moved ? 1 : 0, lightChanged ? 1 : 0, Math.min(MAX_STILL, 6 + this.still));
    u.uDither.value = (this.index * 0.61803398875) % 1;
    this.fs.render(this.resolve, this.history[next]);
    this.turn = next; this.valid = true;
    return this.texture;
  }
}

const CLEAR = new THREE.Color(9, 9, 9), BLACK = new THREE.Color(0, 0, 0);
