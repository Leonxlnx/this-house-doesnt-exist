// Screen-space reflections: the mug on the stone counter, the chair legs on the oak floor. One ray per pixel, spread by the roughness,
// marched through the half resolution depth of the ambient occlusion pass; the colour comes from the last resolved picture. A ray that
// finds nothing reads the room probe in its own direction. (The blurred probe light of the material would be wrong there: it holds the
// window a second time, and the floor gets a blue sheen far around the mirrored window. Compared with Cycles, shot S05.)
// Noise is left to the temporal pass, so it only runs while the picture can accumulate, or always on ultra.
import * as THREE from 'three';
import { fsMaterial, target, FS_COMMON, FS_REFLECT } from './fullscreen.js';
import { GLSL_OCT, GLSL_PROBE_TEX, GLSL_PROBE_ENV } from './glsl.js';
import { GLSL_OUTSIDE } from './outside.js';

const TRACE = /* glsl */`
${FS_COMMON}
${FS_REFLECT}
${GLSL_OCT}
${GLSL_PROBE_TEX}
${GLSL_PROBE_ENV}
${GLSL_OUTSIDE}
uniform highp sampler2D uZ;            // half resolution view depth, sign = baked
uniform highp sampler2D uDepth;
uniform highp sampler2D uNormal;
uniform highp sampler2D uHistory;
uniform highp sampler2D uOcc;          // baked light of the surface
uniform highp sampler2D uRest;         // a = brightness of the reflection that the material took from the room probe, below zero: it keeps that one
uniform sampler2D uBlue;
uniform highp mat4 uToWorld;
uniform highp mat4 uToPrev;            // view space -> clip space of the previous frame, without jitter
uniform vec4 uProj;                    // tan of the half angles, near, far
uniform vec2 uCenter;                  // jitter of the projection in ndc
uniform vec4 uNoise;
uniform ivec3 uPick;                   // pixel of the block that is traced this frame, size of a block
#define STEPS 26
// Rougher than this the room probe does it alone. One ray per pixel in so wide a lobe is grain, and a floor that shines one way while the picture rests and another way while
// somebody walks leaves the old light standing in the temporal pass wherever a dark joint lies beside a pixel: dotted lines along the boards (glass_floor.md, table of switches)
#define SATIN 0.40
vec3 place( vec2 uv, float z ) { return vec3( ( uv * 2.0 - 1.0 - uCenter ) * uProj.xy * z, -z ); }
vec3 project( vec3 p ) { float z = -p.z; return vec3( ( p.xy / ( uProj.xy * z ) + uCenter ) * 0.5 + 0.5, 1.0 / z ); }   // uv, 1 / depth

/** Light at a point of the last picture that is seen in direction p of this frame's view space; a = 0 at its edges. */
vec4 seen( vec4 p ) {
  vec4 c = uToPrev * p;
  if ( c.w <= 0.0 ) return vec4( 0.0 );
  vec2 b = c.xy / c.w * 0.5 + 0.5, e = smoothstep( vec2( 0.0 ), vec2( 0.06 ), b ) * smoothstep( vec2( 0.0 ), vec2( 0.06 ), 1.0 - b );
  vec3 l = textureLod( uHistory, b, 0.0 ).rgb;
  if ( uIndoors > 0.0 && isOutside( ( uToWorld * p ).xyz ) ) l = letGo( l );            // the picture shows the outdoors darker than it is
  return vec4( min( l, vec3( 40.0 ) ), e.x * e.y );
}

/** Follows the ray through the picture: rgb = light found, a = how sure. a = -1: it surely hit something, but nobody can see what. */
vec4 trace( vec3 P, vec3 R, vec3 N, float z, float n ) {
  // the ray as a line on the screen: 1 / depth is linear along it
  float far = 8.0;
  if ( R.z > 0.0 ) far = min( far, ( -P.z - uProj.z * 1.5 ) / R.z );
  if ( far < 0.01 ) return vec4( 0.0 );
  vec3 A = project( P ), E = project( P + R * far );
  vec2 span = E.xy - A.xy;
  float cut = 1.0;
  if ( span.x > 0.0 ) cut = min( cut, ( 1.0 - A.x ) / span.x ); else if ( span.x < 0.0 ) cut = min( cut, A.x / -span.x );
  if ( span.y > 0.0 ) cut = min( cut, ( 1.0 - A.y ) / span.y ); else if ( span.y < 0.0 ) cut = min( cut, A.y / -span.y );
  E = mix( A, E, cut );
  vec2 size = vec2( textureSize( uZ, 0 ) );
  float len = length( ( E.xy - A.xy ) * size );
  if ( len < 1.5 ) return vec4( 0.0 );
  float t0 = 0.0, hit = -1.0, zLast = z, hidden = 0.0;                                      // hidden: depth of what the ray is behind of
  vec3 through = vec3( 0.0 );
  for ( int i = 0; i < STEPS; i ++ ) {
    float s = ( float( i ) + 0.35 + 0.65 * n ) / float( STEPS ), t = s * s;                 // short steps near the surface
    t = max( t, ( 1.2 + float( i ) * 0.6 ) / len );
    if ( t > 1.0 ) break;
    vec3 q = mix( A, E, t );
    float zr = 1.0 / q.z, zs = abs( texelFetch( uZ, ivec2( q.xy * size ), 0 ).r ), over = zr - zs;
    bool near = over < 0.06 + 0.02 * zr + abs( zr - zLast ) * 1.3;
    if ( over > 0.0 && near ) {
      float lo = t0, hi = t;
      for ( int k = 0; k < 4; k ++ ) { float m = 0.5 * ( lo + hi ); vec3 h = mix( A, E, m ); if ( 1.0 / h.z > abs( texelFetch( uZ, ivec2( h.xy * size ), 0 ).r ) ) hi = m; else lo = m; }
      hit = hi; break;
    }
    // it comes out from behind a stool leg and is already inside the cabinet: it went through the front while nobody could see it
    if ( over > 0.0 && hidden > 0.0 && zs > hidden * 1.02 + 0.05 ) { through = vec3( q.xy, zs ); break; }
    hidden = over > 0.0 ? zs : 0.0;
    t0 = t; zLast = zr;
  }
  // what faces the same way as the surface can not be mirrored in it: the ray of a leaning normal (wood joints) went down into the floor and found the floor itself
  if ( through.z > 0.0 ) {
    vec3 there = octDecodeN( texelFetch( uNormal, ivec2( through.xy * vec2( textureSize( uNormal, 0 ) ) ), 0 ).xy );
    if ( dot( there, N ) > 0.8 ) return vec4( 0.0 );
    if ( dot( there, R ) > -0.04 ) return vec4( -1.0 );
    return seen( vec4( place( through.xy, through.z ), 1.0 ) );
  }
  if ( hit < 0.0 ) {
    if ( hidden > 0.0 ) return vec4( -1.0 );                                                // under the seat of a stool and never seen again
    // nothing in the room: straight out of the window, when the picture shows the outdoors in that direction
    if ( R.z > -0.08 ) return vec4( 0.0 );
    vec2 o = ( R.xy / ( uProj.xy * -R.z ) + uCenter ) * 0.5 + 0.5;
    if ( any( lessThan( o, vec2( 0.01 ) ) ) || any( greaterThan( o, vec2( 0.99 ) ) ) || abs( texelFetch( uZ, ivec2( o * size ), 0 ).r ) < 9.0 ) return vec4( 0.0 );
    return seen( vec4( R * 200.0, 1.0 ) );
  }
  vec3 h = mix( A, E, hit );
  float zh = 1.0 / h.z;
  if ( abs( zh - abs( texelFetch( uZ, ivec2( h.xy * size ), 0 ).r ) ) > 0.05 + 0.03 * zh ) return vec4( 0.0 );
  // narrow strips (window reveals, plinths) would find themselves: only surfaces that face the ray count
  vec3 there = octDecodeN( texelFetch( uNormal, ivec2( h.xy * vec2( textureSize( uNormal, 0 ) ) ), 0 ).xy );
  if ( dot( there, N ) > 0.8 ) return vec4( 0.0 );
  if ( dot( there, R ) > -0.04 ) return vec4( z * 0.02 + 0.05 < distance( place( h.xy, zh ), P ) ? -1.0 : 0.0 );
  vec4 c = seen( vec4( place( h.xy, zh ), 1.0 ) );
  return vec4( c.rgb, c.a * smoothstep( 0.0, 0.25, 1.0 - max( R.z, 0.0 ) ) );     // rays towards the viewer see backs of things
}

void main() {
  o0 = vec4( 0.0 );
  ivec2 p = min( ivec2( gl_FragCoord.xy ) * uPick.z + uPick.xy, textureSize( uDepth, 0 ) - 1 );
  vec4 g = texelFetch( uNormal, p, 0 );
  float rough = g.b, F = mod( floor( g.a * 255.0 + 0.5 ), 128.0 ) / 127.0, d = texelFetch( uDepth, p, 0 ).r;
  vec4 was = texelFetch( uRest, p, 0 );
  if ( d >= 1.0 || rough > SATIN || F < 0.012 || was.a < 0.0 ) return;      // brushed metal and screens: glsl.js, HL_KEEP
  float z = uProj.z * uProj.w / ( uProj.w - d * ( uProj.w - uProj.z ) );
  if ( z > 25.0 ) return;
  vec2 uv = ( vec2( p ) + 0.5 ) / vec2( textureSize( uDepth, 0 ) );
  vec3 P = place( uv, z ), V = normalize( P ), N = octDecodeN( g.xy );
  vec3 bn = fract( texelFetch( uBlue, ( ivec2( gl_FragCoord.xy ) + 11 ) & 63, 0 ).rgb + uNoise.xyz );
  vec3 R = roughReflect( V, N, rough, bn.xy );
  P += N * ( 0.002 + z * 0.0012 );
  vec4 c = trace( P, R, N, z, bn.z );
  bool lost = c.a < 0.0;
  c = max( c, vec4( 0.0 ) );
  float metal = smoothstep( 0.2, 0.5, F - pow( 1.0 - clamp( - dot( V, N ), 0.0, 1.0 ), 5.0 ) );      // at flat angles everything reflects much, but without a colour
  if ( c.a < 1.0 || metal > 0.0 ) {
    mat3 turn = mat3( uToWorld );
    vec3 at = ( uToWorld * vec4( P, 1.0 ) ).xyz;
    hlPrFallback = vec3( was.a / F );
    hlPickProbes( at, at + turn * N * 0.12 );
    vec3 same = hlEnv( turn * reflect( V, N ), rough * sqrt( sqrt( clamp( - dot( V, N ), 0.06, 1.0 ) ) ) );       // what the material took, see glsl.js
    // the material made its probe light darker where the room is hidden from the surface: the same for this ray
    if ( c.a < 1.0 ) {
      vec3 e = min( hlEnv( turn * R, rough * 0.5 ), vec3( 40.0 ) ) * min( was.a / ( F * max( lum( same ), 1e-5 ) ), 1.0 );
      // whatever it is, it stands close by: about as bright as the place itself, and not the window behind it
      if ( lost ) e *= min( 1.0, 1.5 * lum( texelFetch( uOcc, p, 0 ).rgb ) / max( lum( e ), 1e-5 ) );
      c.rgb = mix( e, c.rgb, c.a );
    }
    // metals colour what they reflect: what came out against what went in
    if ( metal > 0.0 ) { vec3 own = max( was.rgb, vec3( 1e-6 ) ) / max( same, vec3( 1e-5 ) ); c.rgb *= mix( vec3( 1.0 ), min( own / max( lum( own ), 1e-6 ), vec3( 2.5 ) ), metal ); }
  }
  o0 = vec4( c.rgb, smoothstep( SATIN, 0.27, rough ) * smoothstep( 25.0, 15.0, z ) );
}
`;

const TURN = [[0, 0], [1, 1], [1, 0], [0, 1]];

export class Reflections {
  /** probeUniforms: of probes.js, outside: outside.js */
  constructor(fs, blue, probeUniforms, outside) {
    this.fs = fs;
    this.target = null;
    this.toPrev = new THREE.Matrix4();
    this.material = fsMaterial('reflections', TRACE, {
      uZ: { value: null }, uDepth: { value: null }, uNormal: { value: null }, uHistory: { value: null }, uBlue: { value: blue }, uToPrev: { value: this.toPrev }, uToWorld: { value: new THREE.Matrix4() }, uRest: { value: null }, uOcc: { value: null }, ...probeUniforms, ...outside.uniforms,
      uProj: { value: new THREE.Vector4() }, uCenter: { value: new THREE.Vector2() }, uPick: { value: new THREE.Vector3(0, 0, 1) }, uNoise: { value: new THREE.Vector4() },
    });
  }

  resize(w, h) { if (this.target) { this.target.dispose(); this.target = null; } this.size = [w, h]; }

  /** Pixel of each block that was traced: x, y, size of a block. */
  get pick() { return this.material.uniforms.uPick.value; }

  /** aoZ: half resolution depth of the occlusion pass. block: 1 = every pixel, 2 = one pixel of four, in turn. Returns the texture: rgb = light found, a = how sure. */
  render(main, aoZ, history, prevVP, camera, jitterNdc, noise, block = 1, frame = 0) {
    const tw = Math.ceil(this.size[0] / block), th = Math.ceil(this.size[1] / block);
    if (this.target && this.target.width !== tw) { this.target.dispose(); this.target = null; }
    if (!this.target) this.target = target(tw, th, { filter: THREE.NearestFilter, name: 'reflections' });
    this.pick.set(...(block > 1 ? TURN[frame & 3] : TURN[0]), block);
    const u = this.material.uniforms, P = camera.projectionMatrix.elements;
    u.uZ.value = aoZ; u.uDepth.value = main.depthTexture; u.uNormal.value = main.textures[2]; u.uHistory.value = history;
    this.toPrev.multiplyMatrices(prevVP, camera.matrixWorld); u.uToWorld.value.copy(camera.matrixWorld); u.uRest.value = main.textures[0]; u.uOcc.value = main.textures[1];
    u.uProj.value.set(1 / P[0], 1 / P[5], camera.near, camera.far); u.uCenter.value.copy(jitterNdc); u.uNoise.value.copy(noise);
    this.fs.render(this.material, this.target);
    return this.target.texture;
  }
}
