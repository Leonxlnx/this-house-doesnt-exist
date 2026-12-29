// Two kinds of small shaders next to the physical one in util.js: things that glow (add light) and things that float (steam, spray).
import * as THREE from 'three';
import { GLSL_NOISE3, noiseTexture } from './util.js';

/** Radiance of a black body in cd/m2 per linear sRGB channel (Wien at 610, 550 and 465 nm; platinum at 2042 K = 600000 cd/m2). */
export function blackbody(T, out = new THREE.Color()) {
  const k = 1 / Math.max(T, 300) - 1 / 6500;
  return out.setRGB(3.18e9 * Math.exp(-23587 * k), 3.18e9 * Math.exp(-26160 * k), 3.18e9 * Math.exp(-30942 * k));
}

/** uUnit: scene units per cd/m2, so that a candle and a lamp of the house keep their real ratio. */
const GLSL_HOT = /* glsl */`
uniform float uUnit, uTime, uPix;
#define TAU 6.283185307
vec3 fxHot( float T ) { return 3.18e9 * exp( vec3( -23587.0, -26160.0, -30942.0 ) * ( 1.0 / max( T, 300.0 ) - 1.0 / 6500.0 ) ); }
float fxHash( float n ) { return fract( sin( n * 12.9898 + 4.1 ) * 43758.5453 ); }
`;

const GLOW_OUT = /* glsl */`light = max( light * uUnit, vec3( 0.0 ) );
  float fxOver = ( uPeak > 0.0 ? uPeak * uUnit : max( light.r, max( light.g, light.b ) ) ) * texelFetch( uExpo, ivec2( 0 ), 0 ).r / uKnee;
  light /= 1.0 + fxOver; light.g *= 1.0 - uWarm * fxOver / ( 1.0 + fxOver );
  gl_FragColor = vec4( min( light, vec3( 60.0 ) ), 0.0 );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>`;

/**
 * Adds light to the picture behind it: flames, sparks, hot metal. The fragment code ends with `// @out` and leaves cd/m2 in `light`.
 * A flame is hundreds of times brighter than a dim room. A phone keeps its colour by exposing that spot less, so `light` rolls off towards uKnee
 * (in units of what the current exposure shows as a white wall). In daylight nothing changes, the flame stays as weak as it is.
 * uPeak: the brightest value of the effect in cd/m2. With it the whole effect is darkened by one factor and keeps its inner contrast.
 * uWarm: share of green taken from a flame that lights the room alone. The white balance of the picture then follows the flame and would turn it lemon yellow.
 */
export function glowMaterial(fx, name, uniforms, vertex, fragment, extra = {}) {
  return new THREE.ShaderMaterial({
    name: `fx_${name}`, uniforms: { uTime: fx.time, uUnit: fx.unit, uPix: fx.pixel, uNoise3: { value: noiseTexture() }, uExpo: fx.expo, uKnee: { value: 5 }, uPeak: { value: 0 }, uWarm: { value: 0 }, ...uniforms },
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, side: THREE.DoubleSide,
    vertexShader: `${GLSL_HOT}${GLSL_NOISE3}\n${vertex}`,
    fragmentShader: `${GLSL_HOT}${GLSL_NOISE3}\nuniform highp sampler2D uExpo; uniform float uKnee, uPeak, uWarm;\n${fragment.replace('// @out', GLOW_OUT)}`,
    ...extra,
  });
}

// The render module looks for these places in the source. They stay in it, switched off, so that it finds them and adds its uniforms.
const ANCHORS = ['alphatest_fragment', 'lights_fragment_maps', 'lights_fragment_end', 'opaque_fragment'].map((a) => `#include <${a}>`).join('\n');

const VERTEX_LIGHT = /* glsl */`
#ifdef HL_SUN
uniform highp sampler2D hlShNear, hlShFar; uniform mat4 hlShNearM, hlShFarM; uniform vec4 hlShNearP, hlShFarP; uniform vec3 hlSunColor;
#endif
/** Irradiance of the sun at a world point, four taps of the shadow map. */
vec3 fxSun( vec3 p ) {
  #ifdef HL_SUN
    if ( hlSunColor.g <= 0.0 ) return vec3( 0.0 );
    bool near = hlShNearP.w > 0.5;
    vec3 c = ( hlShNearM * vec4( p, 1.0 ) ).xyz;
    if ( ! near || min( min( c.x, c.y ), min( 1.0 - c.x, 1.0 - c.y ) ) < 0.01 ) {
      if ( hlShFarP.w < 0.5 ) return hlSunColor;
      near = false; c = ( hlShFarM * vec4( p, 1.0 ) ).xyz;
    }
    float lit = 0.0, z = c.z - 0.002, r = near ? hlShNearP.z * 2.5 : hlShFarP.z;
    for ( int i = 0; i < 4; i ++ ) {
      vec2 o = c.xy + r * vec2( i < 2 ? -1.0 : 1.0, i == 0 || i == 2 ? -1.0 : 1.0 );
      lit += step( z, near ? textureLod( hlShNear, o, 0.0 ).r : textureLod( hlShFar, o, 0.0 ).r );
    }
    return hlSunColor * lit * 0.25;
  #else
    return vec3( 0.0 );
  #endif
}
/** Light of the small lamps at a world point, scattered evenly (divided by 4 pi). */
vec3 fxLamps( vec3 p ) {
  vec3 sum = vec3( 0.0 ), v = ( viewMatrix * vec4( p, 1.0 ) ).xyz; IncidentLight l;
  #if NUM_POINT_LIGHTS > 0
    for ( int i = 0; i < NUM_POINT_LIGHTS; i ++ ) { getPointLightInfo( pointLights[ i ], v, l ); sum += l.color; }
  #endif
  #if NUM_SPOT_LIGHTS > 0
    for ( int i = 0; i < NUM_SPOT_LIGHTS; i ++ ) { getSpotLightInfo( spotLights[ i ], v, l ); sum += l.color; }
  #endif
  return sum * 0.0796;
}
`;

const FRAGMENT_LIGHT = /* glsl */`
#ifdef HL_SUN
#define FX_SUN_DIR hlSunDir
#else
#define FX_SUN_DIR vec3( 0.0, 1.0, 0.0 )
#endif
#if defined( HL_PROBES )
void hlPickProbes( vec3 at, vec3 p ); vec3 hlAmbient( vec3 n ); vec3 hlEnv( vec3 R, float rough );
void fxPick( vec3 p ) { hlPickProbes( p, p ); }                                  // call once, before the next two
vec3 fxRoom( vec3 n ) { return hlAmbient( n ); }                                 // light / pi that arrives from around n
vec3 fxMirror( vec3 r ) { return min( hlEnv( r, 0.05 ), vec3( 60.0 ) ); }        // what is seen in direction r
#else
void fxPick( vec3 p ) {}
vec3 fxRoom( vec3 n ) { return vec3( 0.2 ); }
vec3 fxMirror( vec3 r ) { return vec3( 0.2 ); }
#endif
/** Share of light that goes on in this direction: Henyey-Greenstein. c = cosine between the way of the light and the way to the eye. */
float fxPhase( float c, float g ) { float d = 1.0 + g * g - 2.0 * g * c; return ( 1.0 - g * g ) / ( 12.566 * d * sqrt( d ) ); }
`;

/**
 * A short shader that still gets the sun with its shadow map, the probes of the room and the small lamps: a MeshStandardMaterial whose source
 * is replaced before the render module adds its uniforms and functions. Vertex code: fxSun(p), fxLamps(p) (world points).
 * Fragment code: fxPick(p) once, then fxRoom(n), fxMirror(r), and (only inside of main) FX_SUN_DIR. Output is premultiplied.
 */
export function floating(name, { uniforms = {}, vertex, fragment, vPars = '', fPars = '' }) {
  const m = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, depthWrite: false });
  m.name = `fx_${name}`; m.transparent = true; m.forceSinglePass = true; m.userData.fxUniforms = uniforms; m.userData.fx = true; m.userData.render = { type: 'standard' };
  m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = `#include <common>\n#include <lights_pars_begin>\nvarying vec3 vViewPosition;\n${GLSL_NOISE3}${VERTEX_LIGHT}${vPars}\nvoid main() {\n${vertex}\n}`;
    s.fragmentShader = `#include <common>\nvarying vec3 vViewPosition;\n${GLSL_NOISE3}${FRAGMENT_LIGHT}${fPars}\nvoid main() {\n#if 0\n${ANCHORS}\n#endif\n${fragment}\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}`;
  };
  m.customProgramCacheKey = () => `fx-floating:${name}`;
  return m;
}
