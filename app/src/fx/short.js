// Three short shaders for everything that flows, foams, crumbles and hangs. Before, each kind was three's physical material (130,000 characters) with inserts: 14 of them, 75 to 118 s of building in the driver on a
// first visit. Here the light is written once and short (sun with its shadow, small lamps, the photo of the room as light and as reflection), and what differs between the kinds is a number (uFxKind), never a text.
//   sheet   water that lies or hangs in a surface: basin 0, its funnel 1, the sheet in a toilet bowl 2, puddles 3, what is in a cup 4
//   drop    round things: stream 5, its drops 6, single drops 7, soap bubbles 8, splinters of glass 9
//   solid   crumbs 10, cloth 11, the net 12. Three pictures like everything solid (render/onepicture.js packs them)
// The formulas for the shape of each kind are those of basin.js, water.js, liquid.js, stream.js, particles.js and soap.js, the light is that of three r188 with render/glsl.js: same picture (build/t/fx_shaders).
// Rules that keep them short: no picture is read with the card's own choice of size inside a branch, the photo of the room is read in one loop, no text depends on a material. Every shape has a `normal` (three.js counts
// that into the name of a program) and all are two sided; what has no back leaves it out by a number.
import * as THREE from 'three';
import { physical as long } from './util.js';
import { GLSL_NOISE, GLSL_OCT, GLSL_PROBE_ENV, GLSL_PROBE_TEX, GLSL_SUN } from '../render/glsl.js';

const KIND = { basin: 0, basinfunnel: 1, rimwash: 2, puddles: 3, liquid: 4, stream: 5, streamdrops: 6, droplets: 7, soap: 8, glassdust: 9, crumb: 10, cloth: 11, net: 12 };
const LAMPS = 6, G = 9.81, GROW = 0.343 * Math.sqrt(0.072 / 1000), SHUTTER = 1 / 220, TAU = '6.283185';

const NOISE = /* glsl */`
uniform highp sampler3D uNoise3;
vec4 fxN( vec3 p ) { return textureLod( uNoise3, p * 0.125, 0.0 ); }
`;
const HEAP = /* glsl */`
uniform sampler2D uWave;
uniform vec4 uSize, uVor, uVor2;                            // footprint, scale, depth | whirl: place, strength, core | its patch, how deep, angle
vec2 fxUv( vec2 l ) { return l / uSize.xy + 0.5; }
float fxHeap( vec2 l, float f ) { vec4 a = fxN( vec3( l * 26.0, 1.0 ) ), b = fxN( vec3( l * 74.0, 5.0 ) ); return smoothstep( 0.30, 1.1, f + 0.35 * a.x ) * min( f, 1.3 ) * ( 0.010 + 0.008 * a.y + 0.0030 * b.x ); }
`;

/** The light. n: surface in detail, n0: without it (both towards the eye's space). Leaves fxDif, fxSpe and the picture in direction `far` in fxFar. */
const LIGHT = /* glsl */`
#define saturate( a ) clamp( a, 0.0, 1.0 )
uniform float hlMode;
uniform vec4 hlRes;
uniform ivec4 hlTaps;
uniform ivec2 hlLamps;
uniform vec4 qLampP[ ${LAMPS} ], qLampC[ ${LAMPS} ], qLampD[ ${LAMPS} ];
uniform int uFxKind;
uniform vec3 uFxColor;
uniform vec4 uFxNum;                                        // roughness, how much it mirrors, 1 = only its front, how much of it covers
varying vec3 vV, vN, vW;
${GLSL_NOISE}${GLSL_OCT}${GLSL_PROBE_TEX}${GLSL_PROBE_ENV}${GLSL_SUN}
vec3 fxDif = vec3( 0.0 ), fxSpe = vec3( 0.0 ), fxSoft = vec3( 0.0 ), fxFar = vec3( 0.0 ); float fxRough = 0.0, fxShare = 0.0, fxMirror = 0.0;
void fxLamp( vec3 L, vec3 E, float most, float satin, vec3 N, vec3 V, float nv, vec3 base, float f0, float more ) {
  float nl = saturate( dot( N, L ) ); if ( nl <= 0.0 ) return;
  vec3 h = normalize( L + V ); float a2 = fxRough * fxRough; a2 *= a2; float nh = saturate( dot( N, h ) ), d = nh * nh * ( a2 - 1.0 ) + 1.0, F = f0 + ( 1.0 - f0 ) * exp2( ( - 5.55473 * saturate( dot( V, h ) ) - 6.98316 ) * saturate( dot( V, h ) ) );
  float shine = 0.5 / max( nl * sqrt( a2 + ( 1.0 - a2 ) * nv * nv ) + nv * sqrt( a2 + ( 1.0 - a2 ) * nl * nl ), 1e-6 ) * a2 / ( 3.14159265 * d * d );
  fxSpe += min( E * ( nl * shine * F * more * satin ), vec3( most ) ); fxDif += E * base * ( nl * 0.3183099 * ( 1.0 - F ) );
}
void fxLight( vec3 n, vec3 n0, vec3 base, float rough, float f0, bool twice, vec3 far ) {
  vec3 t = max( abs( dFdx( n0 ) ), abs( dFdy( n0 ) ) ); fxRough = min( max( rough, 0.045 ) + max( max( t.x, t.y ), t.z ), 1.0 );
  vec3 N = n * mat3( viewMatrix ), Ng = n0 * mat3( viewMatrix ), V = normalize( vV ) * mat3( viewMatrix ); float nv = saturate( dot( N, V ) );
  vec4 t4 = fxRough * vec4( - 1.0, - 0.0275, - 0.572, 0.022 ) + vec4( 1.0, 0.0425, 1.04, - 0.04 );
  vec2 ab = vec2( - 1.04, 1.04 ) * ( min( t4.x * t4.x, exp2( - 9.28 * nv ) ) * t4.x + t4.y ) + t4.zw;
  float ess = max( ab.x + ab.y, 1e-3 ), one = f0 * ab.x + ab.y, avg = f0 + ( 1.0 - f0 ) * 0.047619; fxShare = one + one * avg / ( 1.0 - ( 1.0 - ess ) * avg ) * ( 1.0 - ess );
  hlPickProbes( vW + Ng * 0.004, vW + Ng * 0.12 );
  fxSoft = hlAmbient( N ) * base * ( 1.0 - fxShare );
  vec3 R = normalize( mix( reflect( - V, N ), N, fxRough * fxRough * fxRough * fxRough ) ); float hz = saturate( 1.0 + dot( R, Ng ) );
  for ( int j = 2; j < hlPrN.y; j ++ ) {                     // the room in the mirror, and what lies in direction far: one text for both
    if ( j == 3 && ! twice ) break;
    vec3 c = hlEnv( j == 2 ? R : far * mat3( viewMatrix ), j == 2 ? fxRough * sqrt( sqrt( clamp( nv, 0.06, 1.0 ) ) ) : 0.03 );
    if ( j == 2 ) { fxSpe = c * ( hz * hz * fxShare ); fxMirror = dot( fxSpe, vec3( 0.2126, 0.7152, 0.0722 ) ); } else fxFar = min( c, vec3( 60.0 ) );
  }
  float more = 1.0 + f0 * ( 1.0 / ess - 1.0 );
  if ( hlSunColor.g > 0.0 && dot( N, hlSunDir ) > 0.0 && dot( Ng, hlSunDir ) > 0.0 ) fxLamp( hlSunDir, hlSunColor * hlSunShadow( vW, Ng ), 80.0, mix( 1.0, 0.12, smoothstep( 0.25, 0.45, fxRough ) ), N, V, nv, base, f0, more );
  for ( int i = 0; i < hlLamps.x + hlLamps.y; i ++ ) {
    if ( i >= ${LAMPS} || qLampP[ i ].w <= 0.0 ) break;
    vec3 L = qLampP[ i ].xyz - vW; float d2 = dot( L, L ), far_ = qLampP[ i ].w, d = sqrt( d2 ); if ( d >= far_ ) continue;
    L /= d; float e = d2 / ( far_ * far_ ), cut = 1.0 - e * e; e = cut * cut / max( d2, 0.01 );
    if ( qLampC[ i ].w > - 1.5 ) e *= smoothstep( qLampC[ i ].w, qLampD[ i ].w, dot( - L, qLampD[ i ].xyz ) );
    fxLamp( L, qLampC[ i ].rgb * e, 1e5, 1.0, N, V, nv, base, f0, more );
  }
  fxDif += fxSoft;
}
`;

/** What lies behind water: the picture of the solid things, or the photo of the room where there is none. */
const WATER = /* glsl */`
uniform sampler2D uGrab; uniform float uGrabOn; uniform vec4 uGrabRect; uniform mat4 projectionMatrix;
uniform vec3 uSigma; uniform float uScatter, uTime;
/** rgb: what is seen there, a: how much of it is in the picture. */
vec4 fxBehind( vec3 p ) {
  if ( uGrabOn < 0.5 ) return vec4( 0.0 );
  vec4 c = projectionMatrix * vec4( p, 1.0 ); vec2 uv = c.xy / max( c.w, 1e-4 ) * 0.5 + 0.5, e = smoothstep( vec2( 0.0 ), vec2( 0.05 ), uv ) * smoothstep( vec2( 0.0 ), vec2( 0.05 ), 1.0 - uv );
  return vec4( textureLod( uGrab, ( uGrabRect.xy + clamp( uv, 0.003, 0.997 ) * uGrabRect.zw ) / vec2( textureSize( uGrab, 0 ) ), 0.0 ).rgb, c.w > 0.0 ? e.x * e.y : 0.0 );
}
float fxFresnel( float nv ) { float x = 1.0 - saturate( nv ), x2 = x * x; return 0.02 + 0.98 * x2 * x2 * x; }
vec4 fxWater( vec3 spec, vec3 diff, float scatter, vec3 behind, vec3 trans, float F ) {
  float on = step( 0.5, uGrabOn ), pass = ( 1.0 - F ) * ( 1.0 - scatter );
  return vec4( spec + diff * scatter + behind * trans * ( pass * mix( 0.14, 1.0, on ) ), mix( 1.0 - pass * dot( trans, vec3( 0.3, 0.5, 0.2 ) ) * 0.86, 1.0, on ) );
}
`;

const SHEET_V = /* glsl */`
uniform int uFxKind;
attribute vec3 aEdge, aAlb; attribute float aTop; attribute vec4 aAt, aTurn, aLook, aDye;
varying vec3 vV, vN, vW, vT, vS, vD; varying vec4 vA, vB, vC;
${NOISE}${HEAP}
vec3 fxTurn( vec3 v ) { return v + 2.0 * cross( aTurn.xyz, cross( aTurn.xyz, v ) + aTurn.w * v ); }
void main() {
  vec3 p = position, n = normal, up = vec3( 0.0, 1.0, 0.0 ); vT = vS = vD = vec3( 0.0 ); vA = vB = vC = vec4( 0.0 );
  if ( uFxKind < 2 ) {
    vec2 l = position.xz * uSize.z; vec3 e = vec3( aEdge.xy, aEdge.z * uSize.z ); if ( uFxKind == 1 ) { l = uVor.xy + position.xz * uVor2.x; e = vec3( 0.0, 0.0, 1.0 ); }
    vec4 w = textureLod( uWave, fxUv( l ), 0.0 ); float q = length( l - uVor.xy ) / uVor.w;
    float h = w.r - uVor2.y / ( 1.0 + q * q ) + 0.0021 * exp( - e.z / 0.0024 ) + fxHeap( l, w.a ) * smoothstep( 0.0, 0.01, uSize.w );
    p = vec3( l.x, h, l.y ); n = up; vA = vec4( l, h, 0.0 ); vT = e;
  } else if ( uFxKind == 2 ) {
    vA.xyz = position; vT = normalize( normalMatrix * cross( up, normal ) ); vS = normalize( normalMatrix * cross( normal, cross( up, normal ) ) );
  } else if ( uFxKind == 3 ) {
    float r = aAt.w * 1.45; p = aAt.xyz + fxTurn( vec3( position.x, 0.0, position.z ) * r ); n = fxTurn( up );
    vA = vec4( position.xz * r, aAt.w, 0.0 ); vB = aLook; vC = aDye; vD = aAlb; vT = normalize( normalMatrix * fxTurn( vec3( 1.0, 0.0, 0.0 ) ) ); vS = normalize( normalMatrix * fxTurn( vec3( 0.0, 0.0, 1.0 ) ) );
  } else vA = vec4( position, aTop );
  vec4 w = modelMatrix * vec4( p, 1.0 ), v = viewMatrix * w; vW = w.xyz; vV = - v.xyz; vN = normalMatrix * n; gl_Position = projectionMatrix * v;
}`;

const SHEET_F = /* glsl */`
${LIGHT}${NOISE}${HEAP}${WATER}
varying vec3 vT, vS, vD; varying vec4 vA, vB, vC;
uniform vec4 uImp, uMood, uWash, uPlane, uVes, uState, uWall; uniform vec3 uEye; uniform sampler2D uBubble; uniform mat3 normalMatrix;
vec2 fxDx, fxDy;                                            // how the place changes from pixel to pixel: asked before any branch
vec4 fxBubble( vec2 at, float size ) { return textureGrad( uBubble, at, fxDx * size, fxDy * size ); }
void main() {
  if ( uFxNum.z > 0.5 && ! gl_FrontFacing ) discard;
  float side = gl_FrontFacing ? 1.0 : - 1.0; vec3 V = normalize( vV ), n0 = normalize( vN ) * side, n = n0, base = uFxColor, up = normalize( normalMatrix * vec3( 0.0, 1.0, 0.0 ) );
  vec2 q = uFxKind == 4 ? vA.xz : vA.xy; fxDx = dFdx( q ); fxDy = dFdy( q );
  vec3 from = - vV, d = - V, trans = vec3( 1.0 ), nl = vec3( 0.0 ), eye = nl; float way = 0.0, sc = 0.0, F = 0.0, cover = 1.0, foam = 0.0, pit = 1.0, air = 0.0, wall_ = 0.0; vec4 bub = vec4( 0.5, 0.5, 0.0, 0.0 );
  if ( uFxKind < 2 ) {                                        // ---- a basin
    vec2 l = vA.xy, g; float vr = length( l - uVor.xy );
    if ( uFxKind == 0 && uVor.z > 0.02 && vr < uVor2.x * 0.985 ) discard;
    if ( vA.z < - uSize.w ) discard;                          // the funnel has reached the drain: open hole
    vec4 w = textureLod( uWave, fxUv( l ), 0.0 ), n1 = fxN( vec3( l * 70.0, uTime * 1.6 ) ), n2 = fxN( vec3( l.yx * 190.0, uTime * 3.1 ) );
    g = w.gb + ( n1.xy * 0.09 + n2.xy * 0.10 ) * uMood.x;
    if ( uImp.z > 0.002 ) {                                   // rings and boiling water around the stream, the air it drags along, single bubbles farther out
      vec2 o = l - uImp.xy; float r = length( o ) + 1e-4, fall = uImp.z * exp( - r / ( uImp.w * 3.2 ) ); vec2 e = o / r;
      g += e * fall * ( 0.30 * sin( r * 460.0 - uTime * 62.0 + n1.z * 2.6 ) + 0.18 * sin( r * 900.0 - uTime * 97.0 + n2.z * 3.0 ) );
      g += ( n2.zw * 0.55 + n1.zw * 0.45 ) * uImp.z * smoothstep( uImp.w * 2.0, uImp.w * 0.3, r ) - e * 0.9 * uImp.z * smoothstep( uImp.w, uImp.w * 0.3, r );
      float away = ( r + ( 0.7 * n1.w + 0.35 * n2.y ) * uImp.w * 0.8 ) / ( uImp.w * 1.5 ), milk = exp( - away * away );
      vec4 b = fxBubble( l * 38.0 - e * fract( uTime * 0.7 ) * 0.02, 38.0 ); float lone = smoothstep( 0.55, 0.8, b.a ) * smoothstep( 0.45, 0.1, abs( away - 1.4 ) );
      air = clamp( uImp.z * ( milk * ( 0.62 + 0.45 * n2.x ) + 0.30 * lone ) * smoothstep( 0.002, 0.025, uSize.w ), 0.0, 0.72 );
      g += ( b.xy - 0.5 ) * 0.9 * uImp.z * ( 0.6 * milk + lone );
    }
    if ( uVor.z > 0.02 ) {
      vec2 o = l - uVor.xy; float r = max( vr, 1e-4 ), c = r / uVor.w, k = 1.0 + c * c, a = atan( o.y, o.x ), s = log( r + 0.004 ); vec2 e = o / r;
      g += e * 2.0 * uVor2.y * r / ( uVor.w * uVor.w * k * k );
      g += ( e * 0.8 + vec2( - e.y, e.x ) * 0.5 ) * ( sin( 3.0 * a + 7.0 * s + uVor2.z * 1.4 + n1.x ) + 0.6 * sin( 7.0 * a + 13.0 * s + uVor2.z * 2.3 ) ) * 0.10 * uVor.z * smoothstep( 0.11, 0.015, r );
    }
    if ( uMood.w > 0.01 ) {                                   // the whole bowl turns
      float r = length( l ), a = atan( l.y, l.x ), b = 4.0 * a + 22.0 * r - uTime * 9.0, mid = smoothstep( 0.0, 0.06, r ); vec4 m = fxN( vec3( cos( a - uTime * 3.0 ) * 3.0, sin( a - uTime * 3.0 ) * 3.0, r * 60.0 ) );
      g += ( normalize( l + 1e-4 ) * sin( b + m.x * 2.0 ) * mid + mix( n1.xy, m.yz, mid ) ) * 0.30 * uMood.w;
      air = max( air, clamp( uMood.w * ( - 0.05 + 0.8 * mix( n1.w, m.w, mid ) + 0.35 * n2.w ), 0.0, 0.42 ) );
    }
    g += vT.xy * 0.9 * exp( - max( vT.z, 0.0 ) / 0.0022 );    // water climbs the wall a little
    if ( w.a > 0.03 ) {                                       // foam: many small lenses, white where they pile up
      vec4 b1 = fxBubble( l * 17.0, 17.0 ), b2 = textureGrad( uBubble, l.yx * 41.0 + 0.37, fxDx.yx * 41.0, fxDy.yx * 41.0 ); float clump = w.a + 0.3 * n1.w + 0.22 * fxN( vec3( l * 24.0, 4.0 ) ).y;
      foam = smoothstep( 0.22, 0.34, clump ); float thick = smoothstep( 0.35, 0.95, clump ), big = smoothstep( 0.50, 0.80, b1.a ) * smoothstep( - 0.05, 0.45, fxN( vec3( l * 31.0, 9.0 ) ).x );
      vec2 bn = mix( ( b1.xy - 0.5 ) * 1.7, ( b2.xy - 0.5 ) * 1.1 + ( b1.xy - 0.5 ) * ( 0.5 + 0.9 * big ), thick ); bub = vec4( bn, mix( b1.b, b2.b, 0.4 ), thick );
      float h0 = fxHeap( l, w.a ); vec2 lump = vec2( 0.0 ); for ( int i = 0; i < 2; i ++ ) { vec2 s = l + ( i == 0 ? vec2( 0.002, 0.0 ) : vec2( 0.0, 0.002 ) ); float h = ( fxHeap( s, textureLod( uWave, fxUv( s ), 0.0 ).a ) - h0 ) / 0.002; if ( i == 0 ) lump.x = h; else lump.y = h; }
      pit = mix( 1.0, ( 0.62 + 0.38 * smoothstep( 0.0, 0.015, h0 ) ) * ( 1.0 - 0.30 * big * ( 1.0 - b1.b ) ), thick );
      g = mix( g, clamp( lump * 0.7, - 0.8, 0.8 ) - bn * mix( 1.0, 0.55, thick ), foam * 0.9 );
    }
    n = normalize( normalMatrix * vec3( - g.x, 1.0, - g.y ) ) * side; n0 = up;
    bool below = dot( V, up ) < 0.0; float nv = abs( dot( n, V ) ); d = refract( - V, n, below ? 1.333 : 0.75 ); if ( dot( d, d ) < 0.01 ) d = reflect( - V, n );
    way = below ? 0.3 : max( uSize.w + min( vA.z, 0.0 ), 0.0006 ) / max( dot( d, - up ), 0.25 ); from += d * way;
    sc = 1.0 - ( 1.0 - air ) * exp( - ( uMood.y + uScatter * 500.0 ) * way ); trans = exp( - uSigma * way ); F = fxFresnel( nv );
  } else if ( uFxKind == 2 ) {                                // ---- the sheet that runs down a toilet bowl in a spiral
    float a = atan( vA.z, vA.x ), dn = ( uWash.y - vA.y ) / max( uWash.y - uWash.z, 0.01 ), sw = a + 1.5 * dn - uTime * 2.4;
    vec4 k = fxN( vec3( cos( sw ) * 4.0, sin( sw ) * 4.0, dn * 3.0 - uTime * 5.0 ) ), m = fxN( vec3( cos( sw ) * 11.0, sin( sw ) * 11.0, dn * 5.0 - uTime * 9.0 ) );
    cover = uWash.x * smoothstep( - 0.1, 0.5, uWash.x * 1.5 - 0.55 + k.x * 0.7 + m.x * 0.35 ) * smoothstep( 0.0, 0.05, dn ); sc = clamp( 0.16 + 0.55 * m.y + 0.3 * k.y, 0.0, 0.8 ) * uWash.x;
    n = normalize( n + vT * ( k.z * 0.7 + m.z * 0.6 ) + vS * m.w * 0.35 ); d = refract( - V, n, 0.75 ); from += d * 0.02; F = fxFresnel( abs( dot( n, V ) ) );
  } else if ( uFxKind == 3 ) {                                // ---- puddles, and the film under a stream
    base *= vD; float r = length( vA.xy ), R0 = vA.z, thick; vec2 e = vA.xy / max( r, 1e-5 ), g;
    vec4 k = fxN( vec3( e * 1.25 + vB.x, vB.x ) ), m = fxN( vec3( vA.xy * 34.0 + vB.x, vB.x * 2.0 ) ), s = fxN( vec3( vA.xy * 95.0, uTime * 2.0 ) );
    if ( vB.y < 0.5 ) {
      float o = R0 * ( 1.0 + 0.20 * k.x + 0.10 * k.y ) + 0.0035 * m.x - r, h = 1.0 - clamp( o / 0.0030, 0.0, 1.0 ); cover = smoothstep( 0.0, 0.0006, o );
      thick = vB.z * sqrt( max( 1.0 - h * h, 0.0 ) ); g = - e * 0.85 * h * h + s.xy * 0.10 * vB.w;
    } else {
      float R = R0 * 0.60 * ( 1.0 + 0.05 * k.x + 0.03 * sin( uTime * 9.0 + k.y * 5.0 ) ), o = r - R, ring = exp( - o * o / 0.0000105 ), out_ = smoothstep( 0.0, 0.012, o ); vec4 w = fxN( vec3( e * 3.0, r * 45.0 - uTime * 6.5 ) );
      g = e * ( 0.10 * sin( r * 900.0 - uTime * 40.0 ) * smoothstep( R, R * 0.3, r ) - ( o / 0.0032 ) * ring * 0.85 ) + ( w.xy * 0.28 + s.zw * 0.14 ) * out_ + s.xy * 0.05;
      float R2 = R0 * ( 1.15 + 0.35 * k.x + 0.16 * fxN( vec3( e * 3.7, uTime * 0.5 ) ).x ); cover = smoothstep( 0.0, 0.010, R2 - r ) * vB.w; thick = mix( 0.0003, 0.0018, smoothstep( - 0.001, 0.003, o ) ); air = ring * 0.10 + 0.10 * out_ * saturate( w.z );
    }
    if ( cover < 0.004 ) discard;
    n = normalize( n - vT * g.x - vS * g.y ); d = refract( - V, n, 0.75 ); from += d * ( thick * 1.5 ); way = 2.0 * thick;
    sc = 1.0 - ( 1.0 - air ) * exp( - vC.a * way * 900.0 ); trans = exp( - vC.rgb * way ); F = fxFresnel( max( dot( n, V ), 0.0 ) );
  } else {                                                    // ---- what is in a cup or a glass
    vec3 P = vA.xyz; float bu = 0.0; eye = normalize( uEye - P );
    if ( vA.w > 0.5 ) {
      vec4 k = fxN( vec3( P.xz * 95.0, uTime * 2.2 ) ), m = fxN( vec3( P.zx * 240.0, uTime * 3.7 ) ); vec3 g = ( vec3( k.x, 0.0, k.y ) * 0.16 + vec3( m.x, 0.0, m.y ) * 0.13 ) * uState.x;
      if ( uState.y > 0.01 ) {                                // bubbles gather at the wall and vanish one after the other
        vec4 b = fxBubble( P.xz * 46.0, 46.0 ); float zone = uState.y * 1.3 - ( uVes.x - length( P.xz ) ) / ( 0.004 + 0.03 * uState.y ) + k.z * 0.45;
        bu = smoothstep( 0.05, 0.3, zone ) * smoothstep( 0.12, 0.35, b.a ); g += vec3( b.x - 0.5, 0.0, b.y - 0.5 ) * 1.7 * bu; bu *= 0.18 + 0.7 * b.b;
      }
      n = normalize( n + normalMatrix * g );
    }
    float nv = max( dot( n, V ), 0.0 ); nl = normalize( n * normalMatrix ); vec3 r1 = refract( - eye, nl, 0.75 ), m = reflect( - eye, nl );
    float a = max( dot( r1.xz, r1.xz ), 1e-5 ), b = dot( P.xz, r1.xz ), c = dot( P.xz, P.xz ) - uVes.x * uVes.x, wall = ( - b + sqrt( max( b * b - a * c, 0.0 ) ) ) / a, fl = r1.y < - 1e-3 ? ( uVes.y - P.y ) / r1.y : 1e3;
    float pl = dot( uPlane.xyz, r1 ), top = vA.w < 0.5 && pl > 1e-3 ? ( uPlane.w - dot( uPlane.xyz, P ) ) / pl : 1e3; way = clamp( min( min( wall, fl ), top ), 0.0008, 0.4 ); bool through = wall < fl && wall < top;
    vec3 dv = normalize( normalMatrix * r1 ), hit = P + r1 * way; d = dv;
    if ( through ) { vec3 nn = normalize( normalMatrix * vec3( hit.x, 0.0, hit.z ) ); d = refract( dv, - nn, 1.333 ); if ( dot( d, d ) < 0.01 ) d = reflect( dv, - nn ); }      // out through the far wall: the glass full of water is a lens
    from += dv * way + d * ( through ? uVes.w : 0.0005 ); sc = max( 1.0 - exp( - uScatter * way * 900.0 ), bu * 0.8 ); trans = exp( - uSigma * way ); F = fxFresnel( nv );
    if ( vA.w > 0.5 && uWall.a > 0.5 ) { float ma = max( dot( m.xz, m.xz ), 1e-5 ), mb = dot( P.xz, m.xz ); wall_ = smoothstep( uVes.z + 0.004, uVes.z - 0.004, P.y + m.y * ( - mb + sqrt( max( mb * mb - ma * c, 0.0 ) ) ) / ma ); }      // deep in a cup the surface mirrors its wall, not the window
  }
  vec4 bg = fxBehind( from ); fxLight( n, n0, base, uFxNum.x, uFxNum.y, bg.a < 0.995, d );
  bg.rgb = clamp( mix( fxFar, bg.rgb, bg.a < 0.995 ? bg.a : 1.0 ), 0.0, 60.0 );
  vec3 spec = mix( fxSpe, fxDif / max( base, vec3( 0.004 ) ) * uWall.rgb * 0.8 * F, wall_ );
  vec4 c = fxWater( spec, fxDif, sc, bg.rgb, trans, F );
  if ( foam > 0.001 ) c = mix( c, fxWater( spec * ( 1.0 - 0.5 * bub.w ), fxDif * pit * mix( 1.0, 0.86 + 0.14 * smoothstep( 0.0, 0.5, 1.0 - length( bub.xy ) ), bub.w ), mix( 0.10 + 0.75 * bub.z, 0.95, bub.w ), bg.rgb, vec3( 1.0 ), F ), foam );
  gl_FragColor = c * cover;
}`;

const DROP_V = /* glsl */`
uniform int uFxKind;
attribute float aI; attribute vec4 aP, aV, aSg, aK; attribute vec3 aAlb, aTint; attribute mat4 aM;
varying vec3 vV, vN, vW, vT, vD; varying vec4 vA, vB, vC;
uniform vec3 uP0, uV0, uSide; uniform vec4 uT, uS, uW, uCap; uniform vec2 uNeck;      // stream.js: a falling column from a handful of numbers
vec3 fxP( float t ) { return uP0 + uV0 * t - vec3( 0.0, ${(G / 2).toFixed(4)} * t * t, 0.0 ); }
vec3 fxVel( float t ) { return uV0 - vec3( 0.0, ${G} * t, 0.0 ); }
float fxRad( float t ) { return uS.x * sqrt( uS.y / max( length( fxVel( t ) ), 1e-3 ) ); }
float fxRate( float t ) { float r = fxRad( t ); return ${GROW.toExponential(5)} / ( r * sqrt( r ) ); }
float fxWarp( float q ) { return 0.17 * sin( q * 1.7 + uCap.w ) + 0.1 * sin( q * 4.1 + uCap.w * 2.0 ); }
float fxR( float t, float th ) {
  float r = fxRad( t ), A = min( uW.x * exp( min( t / 6.0 * ( fxRate( 0.0 ) + 4.0 * fxRate( t * 0.5 ) + fxRate( t ) ), 9.0 ) ), 1.0 ), q = uS.z - uS.w * t, ph = ( q + fxWarp( q ) ) * ${TAU};
  float u = abs( fract( ph / ${TAU} + 0.5 ) - 0.5 ) * 2.0, k = mix( 1.0 + 0.9 * A * cos( ph ), sqrt( max( 0.0, 3.57 - 20.25 * u * u ) ), smoothstep( 0.55, 1.0, A ) );
  k *= 1.0 + 0.07 * exp( - 5.0 * t ) * cos( 2.0 * th + 0.8 ) * cos( 0.665 / ( r * sqrt( r ) ) * 0.0316 * t );
  k += uW.y * ( 0.2 + 0.8 * t / max( uT.y, 0.02 ) ) * ( 0.07 * sin( 3.0 * th + q * 4.3 ) + 0.09 * sin( 2.0 * th - q * 2.9 + 1.0 ) + 0.05 * sin( 5.0 * th + q * 9.0 ) );
  float v = length( fxVel( t ) ), d0 = ( t - uT.x ) * v, d1 = ( uT.y - t ) * v;
  k *= mix( 1.0, sqrt( clamp( d0 / ( 1.6 * r ), 0.0, 1.0 ) ), uCap.x ) * mix( 1.0, sqrt( clamp( d1 / ( 1.6 * r ), 0.0, 1.0 ) ), uCap.y );
  k += uNeck.x * exp( - ( uS.y * t + 4.905 * t * t ) / uNeck.y ) * ( 1.0 - uCap.x ) + uW.w * 1.5 * exp( - d1 / ( 0.9 * r ) );
  return r * max( k, 0.0 );
}
void main() {
  vec3 p = position, n = normal; vT = vD = vec3( 0.0 ); vA = vec4( 0.0, 0.0, 0.0, 1e-5 ); vB = vec4( 0.0, 0.0, 0.0, 1.0 ); vC = vec4( 0.0 );
  if ( uFxKind == 5 ) {                                       // position: cosine, sine, place along the column
    float t = mix( uT.x, uT.y, position.z ), th = atan( position.y, position.x ); vec3 D = fxVel( t ); float s = max( length( D ), 1e-3 ); D /= s;
    vec3 B = cross( D, uSide ), er = uSide * position.x + B * position.y, et = - uSide * position.y + B * position.x; float g[ 5 ];
    for ( int i = 0; i < 5; i ++ ) g[ i ] = fxR( t + ( i == 1 ? 0.0006 / s : i == 2 ? - 0.0006 / s : 0.0 ), th + ( i == 3 ? 0.05 : i == 4 ? - 0.05 : 0.0 ) );
    n = normalize( er - D * clamp( ( g[ 1 ] - g[ 2 ] ) / 0.0012, - 3.0, 3.0 ) - et * clamp( ( g[ 3 ] - g[ 4 ] ) / ( 0.1 * max( g[ 0 ], 1e-5 ) ), - 2.0, 2.0 ) ); p = fxP( t ) + er * g[ 0 ];
    vA = vec4( normalize( ( viewMatrix * vec4( D, 0.0 ) ).xyz ), max( g[ 0 ], 1e-5 ) ); vB = vec4( t * uV0.y * - 1.0 + 4.905 * t * t, th, uW.y, 1.0 );
  } else if ( uFxKind == 6 ) {                                // drop n left the column at phase n, where the last neck pinched off; every second one is a small satellite
    float sat = mod( aI, 2.0 ), no = floor( uS.z - uS.w * uT.z + 1.0 ) - floor( aI * 0.5 ) + 0.5 * sat, q = no - fxWarp( no - fxWarp( no ) ), t = ( uS.z - q ) / uS.w, h = fract( sin( floor( no * 2.0 ) * 12.9898 ) * 43758.547 );
    float live = step( max( uT.z, uT.x ), t ) * step( t, uT.w ) * ( sat > 0.5 ? step( 0.45, h ) : 1.0 ), r = uCap.z * ( sat > 0.5 ? 0.16 + 0.2 * h : 0.9 + 0.2 * h ) * live; vec3 D = fxVel( t ); float s = max( length( D ), 1e-3 ); D /= s;
    float age = max( t - uT.z, 0.0 ), osc = 1.0 + 0.28 * exp( - age * 14.0 ) * cos( age * 0.76 / ( r * sqrt( r ) + 1e-7 ) * 0.0316 ), al = dot( normal, D ), slow = 0.5 * s * uW.z / max( r, 1e-5 ), str = osc + slow;
    n = normalize( normal + D * al * ( 1.0 / str - 1.0 ) ); p = fxP( max( t, 0.0 ) ) + ( normal / sqrt( osc ) + D * al * ( str - 1.0 / sqrt( osc ) ) ) * r;
    vA = vec4( normalize( ( viewMatrix * vec4( D, 0.0 ) ).xyz ) * smoothstep( 1.4, 3.0, str ), max( r, 1e-5 ) ); vB = vec4( t * 2.0, 0.0, 0.0, clamp( 1.6 / ( 1.0 + slow ), 0.3, 1.0 ) );
  } else if ( uFxKind == 7 ) {
    float s = length( aV.xyz ), str = 1.0 + 0.5 * s * ${SHUTTER.toFixed(6)} / max( aP.w, 1e-5 ), fl = aV.w; vec3 D = s > 1e-3 ? aV.xyz / s : vec3( 0.0, 1.0, 0.0 ); float al = dot( normal, D );
    n = fl > 0.0 ? normalize( normal * vec3( 1.0, 2.6, 1.0 ) ) : normalize( normal + D * al * ( 1.0 / str - 1.0 ) );
    p = aP.xyz + ( fl > 0.0 ? normal * mix( vec3( 1.0 ), vec3( 1.42, 0.5, 1.42 ), fl ) : normal + D * al * ( str - 1.0 ) ) * aP.w;
    vA = vec4( normalize( ( viewMatrix * vec4( D, 0.0 ) ).xyz ) * smoothstep( 1.4, 3.0, str ) * step( fl, 0.0 ), aP.w ); vB.w = clamp( 1.6 / str, 0.3, 1.0 ); vC = aSg; vD = aAlb;
  } else if ( uFxKind == 8 ) { p = aP.xyz + normal * ( aP.w * ( 1.0 + aK.y * ( 1.5 * normal.y * normal.y - 0.5 ) ) ); vT = normal; vC.xy = aK.xz; }
  else { p = ( aM * vec4( position, 1.0 ) ).xyz; vD = aTint; }
  vec4 w = modelMatrix * vec4( p, 1.0 ), v = viewMatrix * w; vW = w.xyz; vV = - v.xyz; vN = normalMatrix * n; gl_Position = projectionMatrix * v;
}`;

const DROP_F = /* glsl */`
${LIGHT}${NOISE}${WATER}
varying vec3 vT, vD; varying vec4 vA, vB, vC; uniform float uBg, uAer;
void main() {
  if ( uFxNum.z > 0.5 && ! gl_FrontFacing ) discard;
  vec3 V = normalize( vV ), flat_ = normalize( cross( dFdx( vV ), dFdy( vV ) ) ), n = normalize( vN ) * ( gl_FrontFacing ? 1.0 : - 1.0 ), base = uFxColor, from = - vV, d = - V, trans = vec3( 1.0 ); float sc = 1.0, F = 0.0; vec4 bg = vec4( 0.0, 0.0, 0.0, 1.0 );
  if ( uFxKind == 9 ) { n = flat_; base *= vD; } else if ( uFxKind == 7 ) base *= vD;
  if ( uFxKind < 8 ) {                                        // the way of the light through a drop, or across a column: a cylinder only bends across its axis
    vec4 dye = uFxKind == 7 ? vC : vec4( uSigma, uScatter ); vec3 m = dot( n, V ) < 0.0 ? - n : n, r1 = refract( - V, m, 0.75 ), ax = vA.xyz, rp = r1 - ax * dot( r1, ax ), nc = normalize( m - ax * dot( m, ax ) + V * 1e-4 );
    float rl = max( length( rp ), 1e-3 ), chord = max( - 2.0 * dot( nc, rp / rl ), 0.02 ), way = min( chord / rl, 6.0 ) * vA.w, air = 0.0; vec3 n2 = normalize( nc + rp / rl * chord );
    d = refract( r1, - n2, 1.333 ); if ( dot( d, d ) < 0.01 ) d = reflect( r1, - n2 ); from += r1 * way + d * uBg;
    if ( uAer > 0.001 ) {                                     // fine bubbles, drawn out along the fall
      float s = vB.x * 34.0 - uTime * 9.0; vec2 o = vec2( cos( vB.y ), sin( vB.y ) );
      air = clamp( uAer * ( 0.72 + fxN( vec3( o * 2.6, s * 0.22 ) ).x * 0.55 + fxN( vec3( o * 7.0, s * 0.6 + 3.0 ) ).y * 0.4 ), 0.0, 0.94 );
    }
    sc = 1.0 - ( 1.0 - air ) * exp( - dye.a * way * 900.0 ); trans = exp( - dye.rgb * way ); F = fxFresnel( max( dot( m, V ), 0.0 ) ); bg = fxBehind( from );
  }
  fxLight( n, n, base, uFxNum.x, uFxNum.y, bg.a < 0.995, d );
  if ( uFxKind < 8 ) gl_FragColor = fxWater( fxSpe, fxDif, sc, clamp( mix( fxFar, bg.rgb, bg.a < 0.995 ? bg.a : 1.0 ), 0.0, 60.0 ), trans, F ) * vB.w;
  else if ( uFxKind == 8 ) {                                  // a film: its two reflections cancel or add up by its thickness (soap.js)
    float nv = saturate( abs( dot( n, V ) ) ), in_ = sqrt( 1.0 - ( 1.0 - nv * nv ) / 1.777 ), t = uTime * 0.5 + vC.x * 40.0, x = 1.0 - nv, edge = x * x * x * x * x; vec3 at = normalize( vT );
    float thick = mix( 430.0, 210.0, vC.y ) - 150.0 * at.y + 45.0 * sin( 5.0 * at.y + 2.2 * sin( 2.0 * at.x + t ) + 1.7 * sin( 2.6 * at.z - 0.8 * t ) );
    gl_FragColor = vec4( ( fxDif + fxSpe ) * mix( 2.0 - 2.0 * cos( 12.566371 * 1.333 * max( thick, 20.0 ) * in_ / vec3( 610.0, 545.0, 460.0 ) ), vec3( 1.0 ), edge ), 0.55 * edge );
  } else gl_FragColor = vec4( min( fxDif + fxSpe, vec3( 2000.0 ) ), 1.0 ) * uFxNum.w;
}`;

const SOLID_V = /* glsl */`
uniform int uFxKind; uniform vec2 uFxCloth;
varying vec3 vV, vN, vW, vD; varying vec2 vU;
void main() {
  vec4 p = vec4( position, 1.0 ); vec3 n = normal; vD = vec3( 1.0 );
  #ifdef USE_INSTANCING
    p = instanceMatrix * p; mat3 m = mat3( instanceMatrix ); n /= vec3( dot( m[ 0 ], m[ 0 ] ), dot( m[ 1 ], m[ 1 ] ), dot( m[ 2 ], m[ 2 ] ) ); n = m * n;
  #endif
  #ifdef USE_INSTANCING_COLOR
    vD = instanceColor.rgb;
  #endif
  vU = uv * uFxCloth.x; vec4 w = modelMatrix * p, v = viewMatrix * w; vW = w.xyz; vV = - v.xyz; vN = normalMatrix * n; gl_Position = projectionMatrix * v;
}`;

const SOLID_F = /* glsl */`
layout(location = 1) out highp vec4 hlOut1;
layout(location = 2) out highp vec4 hlOut2;
${LIGHT}
varying vec3 vD; varying vec2 vU; uniform sampler2D uFxMap; uniform vec2 uFxCloth;      // how often the weave repeats in a metre, how deep it is
void main() {
  if ( uFxNum.z > 0.5 && ! gl_FrontFacing ) discard;
  float side = gl_FrontFacing ? 1.0 : - 1.0; vec3 dx = dFdx( vV ), dy = dFdy( vV ), ng = normalize( vN ), n0 = ng * side, n = n0; vec2 bump = texture( uFxMap, vU ).xy * 2.0 - 1.0, sx = dFdx( vU ), sy = dFdy( vU );
  if ( uFxKind == 10 ) n = n0 = normalize( cross( dx, dy ) );
  else if ( uFxKind == 11 ) {
    vec3 a = cross( - dy, ng ), b = cross( ng, - dx ), T = a * sx.x + b * sy.x, B = a * sx.y + b * sy.y; float d = max( dot( T, T ), dot( B, B ) ), up = sqrt( max( 1.0 - dot( bump, bump ), 0.0 ) );
    if ( d > 0.0 ) n = normalize( ( T * bump.x + B * bump.y ) * ( uFxCloth.y * inversesqrt( d ) * side ) + n0 * up );
  }
  fxLight( n, n0, uFxColor * vD, uFxNum.x, uFxNum.y, false, n );
  vec3 all = clamp( fxDif + fxSpe, 0.0, 2000.0 );
  if ( hlMode < 0.5 ) {
    vec3 soft = min( fxSoft, all ); gl_FragColor = vec4( all - soft, fxMirror ); hlOut1 = vec4( soft, vV.z );
    vec3 o = n / ( abs( n.x ) + abs( n.y ) + abs( n.z ) ); vec2 e = o.z >= 0.0 ? o.xy : ( 1.0 - abs( o.yx ) ) * vec2( o.x >= 0.0 ? 1.0 : - 1.0, o.y >= 0.0 ? 1.0 : - 1.0 );
    hlOut2 = vec4( e * 0.5 + 0.5, fxRough, ( 128.0 + floor( saturate( fxShare ) * 127.0 + 0.5 ) ) / 255.0 );
  } else { gl_FragColor = vec4( all, 1.0 ); hlOut1 = hlOut2 = vec4( 0.0 ); }
}`;

export const TEXTS = { sheet: [SHEET_V, SHEET_F], drop: [DROP_V, DROP_F], solid: [SOLID_V, SOLID_F] };

// ---------------------------------------------------------------- what every text needs, so that no place for a picture ever stays empty
let empty = null;
function nothing() {
  if (empty) return empty; const flat = new THREE.DataTexture(new Uint8Array([128, 128, 0, 0]), 1, 1), deep = new THREE.Data3DTexture(new Uint8Array(4), 1, 1, 1); flat.needsUpdate = deep.needsUpdate = true;
  const v = (n) => ({ value: n === 2 ? new THREE.Vector2(1, 1) : n === 3 ? new THREE.Vector3() : new THREE.Vector4(1, 1, 1, 1) });
  return (empty = { flat, deep, uniforms: {
    sheet: () => ({ uWave: { value: flat }, uBubble: { value: flat }, uGrab: { value: flat }, uNoise3: { value: deep }, uGrabOn: { value: 0 }, uGrabRect: v(4), uSize: v(4), uVor: v(4), uVor2: v(4), uImp: v(4), uMood: v(4), uWash: v(4), uPlane: v(4), uVes: v(4), uState: v(4), uWall: { value: new THREE.Vector4() }, uEye: v(3), uSigma: v(3), uScatter: { value: 0 }, uTime: { value: 0 } }),
    drop: () => ({ uGrab: { value: flat }, uNoise3: { value: deep }, uGrabOn: { value: 0 }, uGrabRect: v(4), uP0: v(3), uV0: v(3), uSide: v(3), uT: v(4), uS: v(4), uW: v(4), uCap: v(4), uNeck: v(2), uSigma: v(3), uScatter: { value: 0 }, uTime: { value: 0 }, uBg: { value: 0.3 }, uAer: { value: 0 } }),
    solid: () => ({ uFxMap: { value: flat }, uFxCloth: { value: new THREE.Vector2(1, 0) } }),
  } });
}

let light = null;
/** Called once by the effects when they are made. '?try=shortfx' until the pictures are compared and the times are measured. Without the render module (tests) everything stays with the long ones. */
export function connect(sys, on = /(^|,)shortfx(,|$)/.test(sys?.params?.get?.('try') ?? '')) {
  const p = sys?.render?.parts; light = on && p?.shared?.hlProbes && p.quick?.lamps ? { ...p.shared, ...p.quick.lamps } : null; return light !== null;
}
export const shortOn = () => light !== null;

/** The short material for one kind, or null when there is none or they are off. o: as for physical() in util.js; what counts of its params: color, roughness, ior, side, depthWrite, polygonOffset, opacity, map (weave). */
export function short(name, { params: p = {}, uniforms = {}, premultiplied = false } = {}) {
  const kind = KIND[name]; if (light === null || kind === undefined) return null; const set = kind < 5 ? 'sheet' : kind < 10 ? 'drop' : 'solid', color = p.color?.isColor ? p.color : new THREE.Color(p.color ?? 0xffffff), ior = p.ior ?? 1.5;
  const u = { ...nothing().uniforms[set](), ...light, ...uniforms, uFxKind: { value: kind }, uFxColor: { value: color }, uFxNum: { value: new THREE.Vector4(p.roughness ?? 1, ((ior - 1) / (ior + 1)) ** 2, (p.side ?? THREE.FrontSide) === THREE.FrontSide ? 1 : 0, p.opacity ?? 1) } };
  if (p.normalMap) { u.uFxMap = { value: p.normalMap }; u.uFxCloth = { value: new THREE.Vector2(p.normalMap.repeat.x, p.normalScale ?? 1) }; }
  // the name stands in the text of the shader: the same for all kinds, or the driver would know none of them again
  const m = new THREE.ShaderMaterial({ name: `fx_${set}`, uniforms: u, vertexShader: TEXTS[set][0], fragmentShader: TEXTS[set][1], side: THREE.DoubleSide, depthWrite: p.depthWrite ?? true }); m.forceSinglePass = true; m.color = color;
  for (const k of ['polygonOffset', 'polygonOffsetFactor', 'polygonOffsetUnits']) if (p[k] !== undefined) m[k] = p[k];
  if (set !== 'solid') { m.transparent = true; m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor; m.blendEquation = THREE.AddEquation; }
  Object.assign(m.userData, { fx: true, fxName: name, fxUniforms: uniforms, hlOutputs: true, render: { type: 'standard' } }); return m;
}

/** As physical() in util.js, short when the short ones are on. */
export const physical = (name, o) => short(name, o) ?? long(name, o);
/** Many copies of one shape in one draw, for the drops' shader: an InstancedMesh would give it another name, and the driver would build it twice. Fills and counts like an InstancedMesh. */
export function splinters(g, material, max) {
  const o = new THREE.InstancedBufferGeometry(), M = new THREE.InstancedBufferAttribute(new Float32Array(max * 16), 16), C = new THREE.InstancedBufferAttribute(new Float32Array(max * 3).fill(1), 3); o.setAttribute('position', g.attributes.position); o.setAttribute('normal', g.attributes.normal); o.setAttribute('aM', M); o.setAttribute('aTint', C); o.instanceCount = 0;
  const m = new THREE.Mesh(o, material); m.instanceMatrix = M; m.instanceColor = C; m.setMatrixAt = (i, x) => { x.toArray(M.array, i * 16); }; m.setColorAt = (i, c) => { c.toArray(C.array, i * 3); };
  Object.defineProperty(m, 'count', { get: () => o.instanceCount, set: (n) => { o.instanceCount = n; } }); return m;
}
/** One cloth as an InstancedMesh with one member: the same program as crumbs and the net. */
export function single(g, material) { const m = new THREE.InstancedMesh(g, material, 1); m.setMatrixAt(0, new THREE.Matrix4()); m.setColorAt(0, new THREE.Color(1, 1, 1)); m.boundingSphere = g.boundingSphere; return m; }
