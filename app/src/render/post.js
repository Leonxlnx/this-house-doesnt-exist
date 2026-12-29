// From HDR radiance to the canvas: exposure, a trace of lens glare, local tone mapping as phones do it (exposure fusion after
// Mertens, evaluated at quarter resolution and applied through a guided filter, so there are no halos), tone curve, dithering.
import * as THREE from 'three';
import { fsMaterial, target, FS_COMMON, FS_CONES } from './fullscreen.js';
import { LOOK } from './config.js';

// The tone curve on one number: a little contrast around middle grey, straight in the middle, soft shoulder up to `white`.
const CURVE = /* glsl */`
uniform vec4 uCurve;                   // contrast, start of the shoulder, white, highlight desaturation
float curve( float x ) {
  x = 0.18 * pow( max( x, 0.0 ) / 0.18, uCurve.x );
  float a = uCurve.y, w = ( uCurve.z - a ) / ( 1.0 - a ), t = ( x - a ) / ( 1.0 - a );
  return x < a ? x : a + ( 1.0 - a ) * min( t * ( 1.0 + t / ( w * w ) ) / ( 1.0 + t ), 1.0 );
}
float uncurve( float y ) {
  float a = uCurve.y, w = ( uCurve.z - a ) / ( 1.0 - a ), x = y;
  if ( y > a ) { float u = min( ( y - a ) / ( 1.0 - a ), 0.9999 ), b = 1.0 - u, w2 = w * w; x = a + ( 1.0 - a ) * 0.5 * w2 * ( sqrt( b * b + 4.0 * u / w2 ) - b ); }
  return 0.18 * pow( max( x, 0.0 ) / 0.18, 1.0 / uCurve.x );
}
`;

const DOWN = /* glsl */`
${FS_COMMON}
uniform sampler2D uSrc;
uniform vec2 uTexel;                   // 1 / size of the source
uniform float uFirst;
void main() {
  vec2 o = uFirst > 0.5 ? uTexel : uTexel * 0.75;
  vec3 a = textureLod( uSrc, vUv + vec2( -o.x, -o.y ), 0.0 ).rgb, b = textureLod( uSrc, vUv + vec2( o.x, -o.y ), 0.0 ).rgb;
  vec3 c = textureLod( uSrc, vUv + vec2( -o.x, o.y ), 0.0 ).rgb, d = textureLod( uSrc, vUv + vec2( o.x, o.y ), 0.0 ).rgb;
  o0 = vec4( ( a + b + c + d ) * 0.25, 1.0 );
}
`;

const UP = /* glsl */`
${FS_COMMON}
uniform sampler2D uSmall;
uniform sampler2D uSame;
uniform vec2 uTexel;                   // 1 / size of the small one
uniform float uWide;
void main() {
  vec3 s = textureLod( uSmall, vUv, 0.0 ).rgb * 4.0;
  s += ( textureLod( uSmall, vUv + vec2( uTexel.x, 0.0 ), 0.0 ).rgb + textureLod( uSmall, vUv - vec2( uTexel.x, 0.0 ), 0.0 ).rgb
    + textureLod( uSmall, vUv + vec2( 0.0, uTexel.y ), 0.0 ).rgb + textureLod( uSmall, vUv - vec2( 0.0, uTexel.y ), 0.0 ).rgb ) * 2.0;
  s += textureLod( uSmall, vUv + uTexel, 0.0 ).rgb + textureLod( uSmall, vUv - uTexel, 0.0 ).rgb
    + textureLod( uSmall, vUv + vec2( uTexel.x, -uTexel.y ), 0.0 ).rgb + textureLod( uSmall, vUv + vec2( -uTexel.x, uTexel.y ), 0.0 ).rgb;
  o0 = vec4( mix( textureLod( uSame, vUv, 0.0 ).rgb, s / 16.0, uWide ), 1.0 );
}
`;

// Average brightness as a phone meters it: the middle counts more, very bright and very dark parts count less.
// White balance: how warm the picture is along the line from candle to blue sky. Colours far off that line (a lawn) hardly count.
const METER = /* glsl */`
${FS_COMMON}
uniform sampler2D uSrc;
uniform sampler2D uLast;
uniform vec4 uKey;                     // key, reference, power, compensation
uniform vec4 uRate;                    // 1 - exp(-dt * speed) into the dark, into the light, fixed multiplier (0 = none), locked
uniform vec3 uLimits;                  // smallest, largest multiplier, power for scenes brighter than the reference
uniform sampler2D uLastWhite;
uniform vec4 uWhite;                   // share for warm light, for cool light, warmth that stays, share for a green cast
uniform vec2 uGoal;                    // blue shade is brought up to this warmth, white paint indoors ends this far towards magenta
uniform ivec2 uN;                      // 20, 12. A number and not a constant: loops whose end the compiler knows are written out, 480 reads, 2.5 s in which the page stood still (27 Dec)
uniform float uShadeOut;               // 1 = outdoors blue shade is balanced on its own, without the sky
uniform vec4 uLight;                   // colour of the light in this room, w = 1 when it is known (lightfield.js)
layout(location = 0) out vec4 o0;
layout(location = 1) out vec4 oWhite;  // gains for the three cone signals (CAT16), a = correction in use
const vec2 WARM = vec2( 0.56, -0.83 ); // log2( r / g ), log2( b / g ) of warm light
const vec2 CAST = vec2( 0.83, 0.56 );  // the same across: magenta is positive, green negative
${FS_CONES}
void main() {
  float sum = 0.0, w = 0.0;
  for ( int y = 0; y < uN.y; y ++ ) for ( int x = 0; x < uN.x; x ++ ) {
    vec2 uv = ( vec2( x, y ) + 0.5 ) / vec2( 20.0, 12.0 ), d = uv - vec2( 0.5, 0.47 );
    float l = log2( max( lum( textureLod( uSrc, uv, 0.0 ).rgb ), 1e-6 ) ), k = 0.35 + exp( -dot( d, d ) * 5.0 );
    sum += l * k; w += k;
  }
  float mean = sum / w, s2 = 0.0, w2 = 0.0, st = 0.0, sc = 0.0, wt = 0.0, sp = 0.0, wp = 0.0;
  for ( int y = 0; y < uN.y; y ++ ) for ( int x = 0; x < uN.x; x ++ ) {
    vec2 uv = ( vec2( x, y ) + 0.5 ) / vec2( 20.0, 12.0 ), d = uv - vec2( 0.5, 0.47 );
    vec3 c = max( textureLod( uSrc, uv, 0.0 ).rgb, vec3( 1e-6 ) );
    float l = log2( lum( c ) ), k = ( 0.35 + exp( -dot( d, d ) * 5.0 ) ) / ( 1.0 + pow( abs( l - mean ) / ( l > mean ? 1.6 : 2.5 ), 4.0 ) );      // windows count less than the room
    s2 += l * k; w2 += k;
    vec2 u = log2( c.rb / c.g );
    float t = dot( u, WARM ), off = dot( u, CAST );
    k *= exp( -2.5 * off * off - 0.5 * t * t ) * exp2( clamp( l - mean, -2.5, 0.3 ) );    // walls: pale, and brighter than wood. What is brighter still is a window or the sun
    st += clamp( t, -2.0, 4.0 ) * k; sc += off * k; wt += k;
    k *= smoothstep( -0.75, -0.4, t ); sp += min( t, 4.0 ) * k; wp += k;                  // the same without the sky: white paint in open shade is at -0.1 to -0.35
  }
  mean = exp2( w2 > 0.0 ? s2 / w2 : mean );
  float want = clamp( uKey.x / uKey.y * pow( uKey.y / mean, mean > uKey.y ? uLimits.z : uKey.z ), uLimits.x, uLimits.y ) * uKey.w;
  vec4 last = texelFetch( uLast, ivec2( 0 ), 0 );
  float e = last.g > 0.0 && last.r > 0.0 && last.r < 1e6 ? last.r : want;
  if ( uRate.w < 0.5 ) e = exp2( mix( log2( max( e, 1e-4 ) ), log2( want ), want > e ? uRate.x : uRate.y ) );
  if ( uRate.z > 0.0 ) e = uRate.z;
  o0 = vec4( e, 1.0, mean, want );
  float warm = wt > 0.002 * w2 ? st / wt : 0.0, shift = wt > 0.002 * w2 ? sc / wt : 0.0;
  // a green wall is not green light: indoors the light itself says how much of a cast there is
  if ( uLight.w > 0.5 ) shift = mix( shift, dot( log2( max( uLight.rb, vec2( 1e-5 ) ) / max( uLight.g, 1e-5 ) ), CAST ), 0.8 );
  float outside = smoothstep( 0.03, 0.1, mean ), shade = mix( warm, wp > 0.05 * wt ? sp / wp : 0.0, outside * uShadeOut );
  float fix = warm > uWhite.z ? min( ( warm - uWhite.z ) * uWhite.x, 1.5 ) :  max( min( shade - uGoal.x, 0.0 ) * uWhite.y, -0.8 );
  fix *= 1.0 - ( fix < 0.0 ? mix( 0.65, 0.3, uShadeOut ) : 0.65 ) * outside;                                                          // outdoors an evening stays golden
  float fixCast = clamp( shift * uWhite.w, -0.35, 0.35 ) * ( 1.0 - 0.8 * outside ) - uGoal.y * ( 1.0 - outside );      // and a lawn green, without pink clouds above it
  vec2 was = exp2( warm * WARM + shift * CAST ), then = exp2( ( warm - fix ) * WARM + ( shift - fixCast ) * CAST );
  vec3 light = vec3( was.x, 1.0, was.y ), goal = vec3( then.x, 1.0, then.y );
  oWhite = vec4( ( CONE * ( goal * lum( light ) / lum( goal ) ) ) / max( CONE * light, vec3( 1e-4 ) ), fix );
  vec4 before = texelFetch( uLastWhite, ivec2( 0 ), 0 );
  if ( last.g > 0.0 && before.r > 0.0 && before.r < 16.0 ) oWhite = uRate.w > 0.5 ? before : mix( before, oWhite, uRate.x );
}
`;

// r: brightness when exposed for the highlights, g: for the middle, b: for the shadows. As the display shows them.
const EXPOSURES = /* glsl */`
${FS_COMMON}
${CURVE}
uniform sampler2D uSrc;
uniform highp sampler2D uExposure;
uniform vec2 uStops;                   // multiplier for the highlight picture, for the shadow picture
layout(location = 0) out vec4 oL;
layout(location = 1) out vec4 oW;
uniform vec2 uSigma;                   // sharpness of the choice, brightness that counts as well exposed
void main() {
  float l = lum( textureLod( uSrc, vUv, 0.0 ).rgb ) * texelFetch( uExposure, ivec2( 0 ), 0 ).r;
  vec3 v = sqrt( vec3( curve( l * uStops.x ), curve( l ), curve( l * uStops.y ) ) );
  vec3 d = v - uSigma.y, w = exp( -0.5 * d * d * uSigma.x );
  oL = vec4( v, log2( max( l, 1e-4 ) ) );
  oW = vec4( w / ( w.r + w.g + w.b + 1e-5 ), 1.0 );
}
`;

const BLEND = /* glsl */`
${FS_COMMON}
uniform sampler2D uL;
uniform sampler2D uW;
uniform sampler2D uSum;
uniform float uLod;
uniform float uCoarsest;
void main() {
  vec3 l = textureLod( uL, vUv, uLod ).rgb, w = textureLod( uW, vUv, uLod ).rgb;
  if ( uCoarsest > 0.5 ) { o0 = vec4( dot( l, w ) / ( w.r + w.g + w.b + 1e-5 ), 0.0, 0.0, 1.0 ); return; }
  vec3 d = l - textureLod( uL, vUv, uLod + 1.0 ).rgb;
  w *= abs( d ) + 0.004;               // the picture that still has detail here wins
  o0 = vec4( textureLod( uSum, vUv, 0.0 ).r + dot( d, w ) / ( w.r + w.g + w.b + 1e-7 ), 0.0, 0.0, 1.0 );
}
`;

// The fused picture as a local change of exposure (in stops), written as a straight line over the brightness (in stops): surfaces with
// little contrast get one smooth value and keep their own detail, only strong edges get a slope and stay sharp without halos.
const GUIDE = /* glsl */`
${FS_COMMON}
${CURVE}
uniform sampler2D uL;
uniform sampler2D uSum;
uniform vec2 uKnee;                    // fused brightness from which it is squeezed, where it ends: the pyramid overshoots in bright places
void main() {
  ivec2 p = ivec2( gl_FragCoord.xy ), m = textureSize( uSum, 0 ) - 1;
  float mx = 0.0, my = 0.0, xx = 0.0, xy = 0.0, ws = 0.0;
  for ( int y = -2; y <= 2; y ++ ) for ( int x = -2; x <= 2; x ++ ) {
    ivec2 q = clamp( p + ivec2( x, y ), ivec2( 0 ), m );
    float a = clamp( texelFetch( uL, q, 0 ).a, -10.0, 8.0 ), f = clamp( texelFetch( uSum, q, 0 ).r, 0.02, 2.0 ), w = exp( -0.22 * float( x * x + y * y ) );
    if ( f > uKnee.x ) f = uKnee.x + ( uKnee.y - uKnee.x ) * ( 1.0 - exp( ( uKnee.x - f ) / ( uKnee.y - uKnee.x ) ) );
    float b = log2( uncurve( f * f ) ) - max( a, -6.6 );
    mx += a * w; my += b * w; xx += a * a * w; xy += a * b * w; ws += w;
  }
  mx /= ws; my /= ws; xx /= ws; xy /= ws;
  float A = clamp( ( xy - mx * my ) / ( max( xx - mx * mx, 0.0 ) + 0.12 ), -0.95, 0.4 );
  o0 = vec4( A, my - A * mx, 0.0, 1.0 );
}
`;

const FINAL = /* glsl */`
${FS_COMMON}
${CURVE}
uniform highp sampler2D uSrc;
uniform sampler2D uBloom;
uniform sampler2D uGuide;
uniform highp sampler2D uExposure;
uniform sampler2D uBlue;
uniform vec4 uMix;                     // bloom, local tone mapping, sharpening, frame offset of the dither
uniform highp sampler2D uWhite;
uniform vec2 uRange;                   // stops the local exposure may take away, may add
uniform float uVibrance;
uniform float uShade;                  // share of the blue that white paint in the shade loses
uniform float uColour;                 // of all colour, 1 = as it is
uniform float uLeafHue;                // leaves and lawn: share of the way from green to yellow
uniform float uWarmHue;                // the same for oak, leather and lamp light: from salmon towards yellow
uniform vec4 uTone;                    // cast that nearly white paint loses, colour that leaves and sky lose (below 0: gain), colour that wood and leather gain, grain
uniform mat4 uWarp, uWarpG;            // from ndc of this picture to ndc of the one that the glare was made from, the local exposure
uniform float uWarpZ;                  // depth in ndc that this counts for, 2 = they are of this picture
${FS_CONES}
void main() {
  ivec2 p = ivec2( gl_FragCoord.xy ), m = textureSize( uSrc, 0 ) - 1;
  float e = texelFetch( uExposure, ivec2( 0 ), 0 ).r;
  vec3 c = texelFetch( uSrc, p, 0 ).rgb;
  if ( uMix.z > 0.0 ) {
    // undo the softness of the temporal filter, never beyond what the neighbours have
    vec4 n = vec4( lum( texelFetch( uSrc, min( p + ivec2( 1, 0 ), m ), 0 ).rgb ), lum( texelFetch( uSrc, max( p - ivec2( 1, 0 ), ivec2( 0 ) ), 0 ).rgb ),
      lum( texelFetch( uSrc, min( p + ivec2( 0, 1 ), m ), 0 ).rgb ), lum( texelFetch( uSrc, max( p - ivec2( 0, 1 ), ivec2( 0 ) ), 0 ).rgb ) ) * e;
    float l = lum( c ) * e, s = l / ( 1.0 + l );
    n = n / ( 1.0 + n );
    float lo = min( s, min( min( n.x, n.y ), min( n.z, n.w ) ) ), hi = max( s, max( max( n.x, n.y ), max( n.z, n.w ) ) );
    float t = clamp( s + ( s - 0.25 * ( n.x + n.y + n.z + n.w ) ) * uMix.z * 4.0, lo, hi );
    c *= l > 1e-6 ? min( t / max( 1.0 - t, 1e-3 ) / l, 4.0 ) : 1.0;
  }
  vec2 at = vUv, ag = vUv;
  if ( uWarpZ < 1.5 ) { vec4 q = vec4( vUv * 2.0 - 1.0, uWarpZ, 1.0 ), n = uWarp * q; at = clamp( n.xy / n.w * 0.5 + 0.5, vec2( 0.0 ), vec2( 1.0 ) ); n = uWarpG * q; ag = clamp( n.xy / n.w * 0.5 + 0.5, vec2( 0.0 ), vec2( 1.0 ) ); }
  if ( uMix.x > 0.0 ) c = mix( c, textureLod( uBloom, at, 0.0 ).rgb, uMix.x );
  c *= e;
  float l = lum( c ), stops = 0.0;
  if ( uMix.y > 0.0 && l > 1e-6 ) {
    // local exposure in stops, smooth over surfaces, sharp at the window frame
    vec2 t = 1.0 / vec2( textureSize( uGuide, 0 ) );
    vec2 g = 0.4 * textureLod( uGuide, ag, 0.0 ).rg + 0.15 * ( textureLod( uGuide, ag + t, 0.0 ).rg + textureLod( uGuide, ag - t, 0.0 ).rg
      + textureLod( uGuide, ag + vec2( t.x, -t.y ), 0.0 ).rg + textureLod( uGuide, ag + vec2( -t.x, t.y ), 0.0 ).rg );
    float s = clamp( log2( l ), -10.0, 8.0 );
    stops = uMix.y * clamp( g.x * s + g.y, uRange.x, uRange.y ) * smoothstep( -9.0, -5.0, s );            // black stays black
    c *= exp2( stops );
  }
  // what is held back a lot and warm is a lamp shade: it burns out to nearly white
  float back = 1.0 - smoothstep( -2.2, -0.7, stops ), lamp = smoothstep( 0.1, 0.35, ( min( c.r, 1.4 * c.r - 0.4 * c.g ) - c.b ) / max( max3( c ), 1e-6 ) );
  c = max( UNCONE * ( ( CONE * c ) * texelFetch( uWhite, ivec2( 0 ), 0 ).rgb ), vec3( 0.0 ) );
  c = mix( c, vec3( lum( c ) ), 0.4 * back * lamp );
  float top = max3( c ), grey = lum( c );
  // pale colours gain most, but not white paint in warm light (red and green nearly equal; oak has much less green). Pale blue loses: that is white paint in the shade, which the eye and a phone see as white. The sky is not pale
  float pale = min( min( c.r, c.g ), c.b ) / max( top, 1e-6 ), blue = smoothstep( 0.0, 0.1, ( c.b - c.r ) / max( top, 1e-6 ) );
  float even = c.g / max( c.r, 1e-6 ), cream = smoothstep( 0.84, 0.92, even ) * ( 1.0 - smoothstep( 1.0, 1.08, even ) );
  // a white wall beside a lawn is a little green, and the eye does not see it: nearly white paint loses a share of such a cast. A photo shows leaves dull, and wood a little warmer than it is
  float sat = 1.0 - pale, red = step( c.b, c.r );
  float tone = ( 1.0 - uTone.x * smoothstep( 0.84, 0.92, even ) * ( 1.0 - smoothstep( 1.06, 1.2, even ) ) * ( 1.0 - smoothstep( 0.22, 0.5, sat ) ) ) * ( 1.0 - uTone.y * smoothstep( 1.02, 1.2, even ) * smoothstep( 0.35, 0.7, sat ) )
    * ( 1.0 + uTone.z * red * ( 1.0 - smoothstep( 0.74, 0.86, even ) ) * smoothstep( 0.22, 0.4, sat ) * ( 1.0 - smoothstep( 0.7, 0.9, sat ) ) );
  c = max( mix( vec3( grey ), c, ( 1.0 + uVibrance * pale * ( 1.0 - 0.8 * max( blue, cream ) ) ) * ( 1.0 - uShade * blue * smoothstep( 0.55, 0.8, pale ) ) * tone * uColour ), vec3( 0.0 ) );
  c.r += ( c.g - c.r ) * uLeafHue * smoothstep( 1.02, 1.2, even ) * smoothstep( 0.35, 0.7, sat ) * step( c.b, c.r );      // a phone shows a lawn at hue 102 to 112, ours is at 119
  // orange (green a third of the way from blue to red) turns, red (no more green than blue) stays: oak had hue 50 to 60 and photos 59 to 70, lamp light on a white ceiling 51 to 60 and 65 to 75. The brightness stays
  c += vec3( -0.77, 0.23, 0.0 ) * ( uWarmHue * max( c.r - c.g, 0.0 ) * smoothstep( 0.08, 0.3, ( c.g - c.b ) / max( c.r - c.b, 1e-6 ) ) );
  // the brightest channel follows the curve and the others mostly keep their ratio; bright light turns white like on film
  top = max3( c );
  float y = curve( top );
  c = mix( c * ( y / max( top, 1e-6 ) ), vec3( curve( c.r ), curve( c.g ), curve( c.b ) ), 0.35 );
  c = mix( c, vec3( y ), 1.0 - 1.0 / ( uCurve.w * max( top - y, 0.0 ) + 1.0 ) );
  c = clamp( c, 0.0, 1.0 );
  c = mix( c * 12.92, 1.055 * pow( max( c, vec3( 0.0031308 ) ), vec3( 1.0 / 2.4 ) ) - 0.055, step( vec3( 0.0031308 ), c ) );
  // triangular noise of one 8-bit step: no bands on walls and sky
  vec3 b = fract( texelFetch( uBlue, ( p + ivec2( uMix.w * 64.0, uMix.w * 37.0 ) ) & 63, 0 ).rgb + uMix.w ), b2 = fract( texelFetch( uBlue, ( p + ivec2( 23, 41 ) + ivec2( uMix.w * 29.0 ) ) & 63, 0 ).gbr + uMix.w );
  // and the grain of a small sensor: mostly brightness, in the dark and the middle, nothing in the lights
  vec3 n = b - b2; float g = uTone.w * ( 1.0 - smoothstep( 0.3, 0.9, lum( c ) ) );
  o0 = vec4( c + ( n + vec3( 0.7 * n.g ) * g + 0.3 * n * g ) / 255.0, 1.0 );
}
`;

/** The camera has jumped or turned very fast: hardly anything of the picture before is still in view. e: ndc of now -> ndc of then. */
const strange = (e, z) => { for (let k = 0; k < 2; k++) { const w = e[3] * k + e[7] * k + e[11] * z + e[15]; if (!(w > 0)) return true; const x = (e[0] * k + e[4] * k + e[8] * z + e[12]) / w - k, y = (e[1] * k + e[5] * k + e[9] * z + e[13]) / w - k; if (Math.abs(x) + Math.abs(y) > 0.5) return true; } return false; };

const LEVELS = 6;                       // glare pyramid: 1/4 .. 1/128

export class Post {
  constructor(fs, renderer, blue) {
    this.fs = fs; this.renderer = renderer;
    const curve = { value: new THREE.Vector4(LOOK.contrast, LOOK.shoulder, LOOK.white, 0.1) }, exposure = { value: null };
    this.exposureUniform = exposure;
    this.light = { value: new THREE.Vector4(1, 1, 1, 0) };          // colour of the light around the camera, set every frame by index.js
    this.down = fsMaterial('down', DOWN, { uSrc: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 1 } });
    this.up = fsMaterial('up', UP, { uSmall: { value: null }, uSame: { value: null }, uTexel: { value: new THREE.Vector2() }, uWide: { value: 0.6 } });
    this.meter = fsMaterial('meter', METER, { uN: { value: new THREE.Vector2(20, 12) },
      uSrc: { value: null }, uLast: { value: null }, uLastWhite: { value: null }, uWhite: { value: new THREE.Vector4(LOOK.whiteWarm, LOOK.whiteCool, LOOK.whiteKeep, LOOK.whiteTint) }, uGoal: { value: new THREE.Vector2(LOOK.whiteGoal, LOOK.whitePink) }, uLight: this.light, uShadeOut: { value: LOOK.shadeOut }, uKey: { value: new THREE.Vector4() }, uRate: { value: new THREE.Vector4() }, uLimits: { value: new THREE.Vector3(LOOK.minExposure, LOOK.maxExposure, LOOK.adaptBright) },
    });
    this.split = fsMaterial('exposures', EXPOSURES, {
      uSrc: { value: null }, uExposure: exposure, uCurve: curve, uSigma: { value: new THREE.Vector2(LOOK.fusionSigma ** 2, LOOK.fusionTarget) }, uStops: { value: new THREE.Vector2(2 ** -LOOK.highlights, 2 ** LOOK.shadows) },
    });
    this.blend = fsMaterial('fusion', BLEND, { uL: { value: null }, uW: { value: null }, uSum: { value: null }, uLod: { value: 0 }, uCoarsest: { value: 0 } });
    this.guide = fsMaterial('guide', GUIDE, { uL: { value: null }, uSum: { value: null }, uCurve: curve, uKnee: { value: new THREE.Vector2(...LOOK.knee) } });
    this.final = fsMaterial('final', FINAL, {
      uSrc: { value: null }, uBloom: { value: null }, uGuide: { value: null }, uExposure: exposure, uBlue: { value: blue }, uCurve: curve, uMix: { value: new THREE.Vector4() },
      uWhite: { value: null }, uRange: { value: new THREE.Vector2(-LOOK.highlights, LOOK.shadows) }, uVibrance: { value: LOOK.vibrance }, uShade: { value: LOOK.shadeBlue }, uColour: { value: 1 }, uLeafHue: { value: LOOK.leafHue ?? 0 }, uWarmHue: { value: 0 }, uTone: { value: new THREE.Vector4(LOOK.paint ?? 0, LOOK.leaf ?? 0, LOOK.wood ?? 0, LOOK.grain ?? 0) }, uWarp: { value: new THREE.Matrix4() }, uWarpG: { value: new THREE.Matrix4() }, uWarpZ: { value: 2 },
    });
    this.meters = [0, 1].map((i) => target(1, 1, { type: THREE.FloatType, filter: THREE.NearestFilter, count: 2, name: `exposure${i}` }));
    this.turn = 0;
    this.settings = { ev: 0, value: 0, locked: false };
    this.presetEv = 0; this.inside = 0;                            // inside: 1 = the camera is in a room, between while it fades
    this.dim = 0;                       // 0 = daylight, 1 = evening and night
    this.pyramid = []; this.wide = []; this.sums = []; this.fused = null; this.coef = null;
    this.bloom = true; this.fusion = true; this.sharp = 1;          // sharp: more than LOOK says while the picture is put together from a smaller one
    this.half = true; this.age = 1e9; this.since = 0; this.made = 0; this.then = new THREE.Matrix4(); this.warp = new THREE.Matrix4(); this.thenG = new THREE.Matrix4(); this.warpG = new THREE.Matrix4(); this.owed = false;      // half: see render(). age: pictures since glare was made, since: seconds, then: where the camera looked, thenG: the same for the local exposure, owed: that comes in this picture
    for (const m of this.meters) { renderer.setRenderTarget(m); renderer.setClearColor(0x000000, 0); renderer.clear(true, false, false); }
    exposure.value = this.meters[0].textures[0];
  }

  configure(q) { this.bloom = q.bloom; this.fusion = q.fusion; this.age = 1e9; }

  resize(W, H) {
    this.age = 1e9;
    for (const t of [...this.pyramid, ...this.wide, ...this.sums, this.fused, this.coef]) if (t) t.dispose();
    this.pyramid = []; this.wide = []; this.sums = [];
    let w = Math.ceil(W / 4), h = Math.ceil(H / 4);
    for (let i = 0; i < LEVELS; i++) {
      this.pyramid.push(target(w, h, { name: `down${i}` }));
      if (i < LEVELS - 1) this.wide.push(target(w, h, { name: `up${i}` }));
      w = Math.max(2, w >> 1); h = Math.max(2, h >> 1);
    }
    const { width, height } = this.pyramid[0];
    this.fused = target(width, height, { count: 2, mips: true, name: 'exposures' });
    this.coef = target(width, height, { format: THREE.RGFormat, name: 'guide' });
    this.levels = Math.max(1, Math.floor(Math.log2(Math.min(width, height))) - 1);     // the coarsest level is about 4 texels high
    for (let i = 0; i <= this.levels; i++) this.sums.push(target(Math.max(1, width >> i), Math.max(1, height >> i), { format: THREE.RedFormat, name: `sum${i}` }));
  }

  dispose() {
    for (const t of [...this.pyramid, ...this.wide, ...this.sums, ...this.meters, this.fused, this.coef]) if (t) t.dispose();
    for (const m of [this.down, this.up, this.meter, this.split, this.blend, this.guide, this.final]) m.dispose();
  }

  /** 1 x 1 texture: r = multiplier in use, b = measured brightness. */
  get exposure() { return this.meters[this.turn].textures[0]; }

  /** 1 x 1 texture: rgb = gains of the white balance for the cone signals. */
  get white() { return this.meters[this.turn].textures[1]; }

  /** Numbers for stats(); waits for the GPU. */
  read() { const p = new Float32Array(4); this.renderer.readRenderTargetPixels(this.meters[this.turn], 0, 0, 1, 1, p); return { exposure: p[0], brightness: p[2] }; }

  /**
   * src: HDR picture at canvas size. dt = 0 or snap: the exposure jumps to its goal.
   * eye: {vp, inverse, z, every}. Glare, metering and local exposure are 22 of the 23 draws in here and change slowly: they are made every `every` pictures (glare and metering in one, the local exposure
   * out of the same small pictures in the next one: so no picture costs more than the one beside it), and in between the last ones are laid where the camera looks now (vp: ndc of this picture, inverse: back,
   * z: depth in ndc for which the shift by walking is right). Without eye always anew.
   */
  render(src, W, H, dt, snap, frame, eye = null) {
    const { fs } = this, f = this.final.uniforms, inside = this.light.value.w > 0.5 ? 1 : 0; this.since += dt;
    this.inside = snap ? inside : this.inside + (inside - this.inside) * (1 - Math.exp(-dt * LOOK.roomFade));
    if (eye) { this.warp.multiplyMatrices(this.then, eye.inverse); this.warpG.multiplyMatrices(this.thenG, eye.inverse); }
    // three scenes, three hands: a room by day, outdoors (hard sun: less contrast, more light in the shadows), evening and night (lamps: the same, and less of their orange). Read in every picture, so LOOK can be tried live
    const at = (k, none = 1) => { const room = LOOK[k] ?? none, out = LOOK[k + 'Out'] ?? room, day = out + (room - out) * this.inside; return day + ((LOOK[k + 'Dim'] ?? day) - day) * this.dim; }, up = at('shadows'), down = at('highlights');
    f.uCurve.value.x = at('contrast'); f.uColour.value = at('colour'); f.uWarmHue.value = at('warmHue', 0); f.uRange.value.set(-down, up); this.split.uniforms.uStops.value.set(2 ** -down, 2 ** up);
    if (snap || !eye || !this.half || this.age > 1e8 || strange(this.warp.elements, eye.z) || strange(this.warpG.elements, eye.z)) {
      this.make(src, W, H, this.since, snap); this.even(); this.owed = false; this.since = 0; this.age = 0; f.uWarpZ.value = 2; if (eye) { this.then.copy(eye.vp); this.thenG.copy(eye.vp); } else this.age = 1e9;
    } else {
      this.age++; if (this.owed) { this.owed = false; this.even(); this.thenG.copy(this.then); this.warpG.copy(this.warp); }
      else if (this.age >= eye.every) { this.make(src, W, H, this.since, false); this.since = 0; this.age = 0; this.owed = true; this.then.copy(eye.vp); this.warp.identity(); }
      f.uWarp.value.copy(this.warp); f.uWarpG.value.copy(this.warpG); f.uWarpZ.value = eye.z;
    }
    f.uSrc.value = src; f.uBloom.value = this.bloom ? this.wide[0].texture : null; f.uGuide.value = this.coef.texture; f.uWhite.value = this.white;
    f.uMix.value.set(this.bloom ? LOOK.bloom : 0, this.fusion ? 1 : 0, LOOK.sharpen * this.sharp, (frame * 0.61803398875) % 1);
    f.uTone.value.y = (LOOK.leaf ?? 0) * this.inside - (LOOK.fresh ?? 0) * (1 - this.inside);
    fs.render(this.final, this.out ?? null);          // out: the target of a film (tools/film.mjs) instead of the canvas
  }

  /** Glare and metering from this picture. */
  make(src, W, H, dt, snap) {
    const { fs, pyramid, wide } = this; this.made++;
    // pyramid
    const d = this.down.uniforms;
    for (let i = 0; i < LEVELS; i++) {
      const from = i ? pyramid[i - 1] : null;
      d.uSrc.value = from ? from.texture : src; d.uTexel.value.set(1 / (from ? from.width : W), 1 / (from ? from.height : H)); d.uFirst.value = i ? 0 : 1;
      fs.render(this.down, pyramid[i]);
    }
    // exposure
    const m = this.meter.uniforms, s = this.settings, next = 1 - this.turn;
    m.uSrc.value = pyramid[3].texture; m.uLast.value = this.exposure; m.uLastWhite.value = this.white;
    m.uKey.value.set(LOOK.key, LOOK.adaptRef, LOOK.adaptPower, 2 ** (s.ev + this.presetEv + (LOOK.outEv ?? 0) * (1 - this.inside)));
    m.uWhite.value.x = LOOK.whiteWarm + (LOOK.whiteWarmOut - LOOK.whiteWarm) * (1 - this.inside) * (1 - this.dim);
    m.uWhite.value.z = LOOK.whiteKeep + (LOOK.whiteKeepDim - LOOK.whiteKeep) * this.dim;
    m.uLimits.value.y = LOOK.maxExposureDay + (LOOK.maxExposure - LOOK.maxExposureDay) * this.dim;
    if (snap) m.uRate.value.set(1, 1, s.value, s.locked ? 1 : 0); else m.uRate.value.set(1 - Math.exp(-dt * LOOK.adaptUp), 1 - Math.exp(-dt * LOOK.adaptDown), s.value, s.locked ? 1 : 0);
    fs.render(this.meter, this.meters[next]);
    this.turn = next; this.exposureUniform.value = this.meters[next].textures[0];
    // glare
    if (this.bloom) {
      const u = this.up.uniforms;
      for (let i = LEVELS - 2; i >= 0; i--) {
        const small = i === LEVELS - 2 ? pyramid[i + 1] : wide[i + 1];
        u.uSmall.value = small.texture; u.uSame.value = pyramid[i].texture; u.uTexel.value.set(1 / small.width, 1 / small.height);
        fs.render(this.up, wide[i]);
      }
    }
  }
  /** Local exposure (exposure fusion) from the small pictures that make() has left. */
  even() {
    const { fs, pyramid } = this;
    if (this.fusion) {
      this.split.uniforms.uSrc.value = pyramid[0].texture;
      fs.render(this.split, this.fused);
      const u = this.blend.uniforms;
      u.uL.value = this.fused.textures[0]; u.uW.value = this.fused.textures[1];
      for (let i = this.levels; i >= 0; i--) {
        u.uLod.value = i; u.uCoarsest.value = i === this.levels ? 1 : 0; u.uSum.value = i === this.levels ? null : this.sums[i + 1].texture;
        fs.render(this.blend, this.sums[i]);
      }
      this.guide.uniforms.uL.value = this.fused.textures[0]; this.guide.uniforms.uSum.value = this.sums[0].texture;
      fs.render(this.guide, this.coef);
    }
  }
}
