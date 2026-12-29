// The made neighbourhood that turns our lane into a round of 908 m (plan: town_ground.js, tool: app/town.mjs, data: build/town).
// Nothing of it is fetched before somebody is outside, sits in the car or stands in the garage beside it, and nothing of it is drawn while the eye is in a room.
//   Drawing: two calls. All houses, trees, cars, lamps and the ground share one geometry and one texture of places (as three's BatchedMesh, but the list of what is in view and which form of it
//   is made here: near form to 45 m, a coarse one beyond). Its shader lays the sun and the sky of the house on it (same numbers), so times of day, haze, exposure and night come along by themselves.
//   Shade: one picture of the whole town from the sun, drawn once when the time of day changes. The three slow cars are meshes of their own (one call each), because the picture before is only moved along with
//   things that the renderer knows one by one; their shade on the road is one more call.
// sys.town (only while it can be driven): ground(x, z, out), solids(x, z, r, fn), cars, LOOP, centreAt, metresAt. '?no=town' leaves all of it out.
import * as THREE from 'three';
import { GROUPS } from '../physics/groups.js';
import { LOOP, ROADS, centreAt, edge, groundAt, metresAt, pointOn, realLand, useTown } from './town_ground.js';

const NEAR = 45, TREE = 30, LAST = 105, TILE = 32767, ROW = 256, MOVERS = 3, SUN = [3072, 2048], CELL = 16, asks = (sys, k, n) => (sys.params?.get?.(k) ?? '').split(',').includes(n);
/** The light of the sky in the afternoon, for which the light maps are baked: nine terms as in uSkySh. Read anew from there whenever it is afternoon. */
const DAY_SKY = [[0.29, 0.332, 0.401], [0.0908, 0.122, 0.219], [0.0431, 0.0558, 0.0769], [-0.0859, -0.106, -0.139], [-0.0743, -0.0883, -0.115], [0.0361, 0.0467, 0.0655], [-0.0132, -0.0134, -0.0143], [-0.0234, -0.0312, -0.0461], [-0.00147, 0.00144, 0.0062]];
const FLAGS = { renderInternal: true, hlOutputs: true, fx: true }, UP = new THREE.Vector3(0, 1, 0);

const PLACE = /* glsl */`
#if ! defined( GL_ANGLE_multi_draw )
  #define gl_DrawID _gl_DrawID
  uniform int _gl_DrawID;
#endif
uniform highp sampler2D batchingTexture;      // four texels an instance: place + size, turn, colour + number, then one texel a shape: middle, half size
uniform highp usampler2D batchingIdTexture;   // what is drawn: instance | shape << 16
uniform int uGeoRow;
attribute vec4 aPos;                          // xyz in the box of the shape, w = what it is made of
vec4 cell( int i ) { return texelFetch( batchingTexture, ivec2( i % ${ROW}, i / ${ROW} ), 0 ); }
vec3 turn( vec4 q, vec3 v ) { return v + 2.0 * cross( q.xyz, cross( q.xyz, v ) + q.w * v ); }
`;
const VERT = /* glsl */`
#ifdef CAR
attribute vec4 aPos; attribute float aWheel; uniform vec3 uWheel[ 4 ]; uniform vec2 uTurn; uniform vec3 uPaint; uniform vec4 uBox; uniform float uStops;
#else
${PLACE}
#endif
attribute vec3 aNrm; attribute vec2 aUv; attribute vec4 aCol; attribute vec4 aSet;
varying vec3 vP; varying vec3 vN; varying vec2 vUv; varying vec3 vC; varying vec3 vS; flat varying int vL; flat varying vec2 vPane; varying vec3 vB; flat varying float vMoves;
void main() {
#ifdef CAR
  vec4 t = vec4( uPaint, 0.3 ); vec3 p = aPos.xyz * ( uBox.w / ${TILE}.0 ) + uBox.xyz, n = aNrm; int w = int( aWheel + 0.5 );
  if ( w > 0 ) { vec3 m = uWheel[ w - 1 ]; float c = cos( uTurn.x ), s = sin( uTurn.x ); p -= m; p = vec3( p.x, p.y * c - p.z * s, p.y * s + p.z * c ); n = vec3( n.x, n.y * c - n.z * s, n.y * s + n.z * c ); if ( w < 3 ) { c = cos( uTurn.y ); s = sin( uTurn.y ); p = vec3( p.x * c + p.z * s, p.y, p.z * c - p.x * s ); n = vec3( n.x * c + n.z * s, n.y, n.z * c - n.x * s ); } p += m; }
  vP = ( modelMatrix * vec4( p, 1.0 ) ).xyz; vN = mat3( modelMatrix ) * n; vUv = aUv / 4096.0; vL = int( aPos.w + 0.5 ); vB = p; vMoves = w > 0 ? 0.0 : 1.0 + uStops;
#else
  uint what = texelFetch( batchingIdTexture, ivec2( gl_DrawID % textureSize( batchingIdTexture, 0 ).x, gl_DrawID / textureSize( batchingIdTexture, 0 ).x ), 0 ).r;
  int i = int( what & 0xffffu ) * 4; vec4 a = cell( i ), q = cell( i + 1 ), t = cell( i + 2 ), g = cell( uGeoRow + int( what >> 16 ) );
  vec3 p = aPos.xyz * ( g.w / ${TILE}.0 ) + g.xyz, n = aNrm; float mirror = a.w < 0.0 ? -1.0 : 1.0; p.x *= mirror; n.x *= mirror;
  vP = turn( q, p * abs( a.w ) ) + a.xyz; vN = turn( q, n ); vUv = aUv / 4096.0; vL = int( aPos.w + 0.5 );
  vB = vec3( 0.0 ); vMoves = 0.0;
#endif
  vec3 c = mix( aCol.rgb / 12.92, pow( ( aCol.rgb + 0.055 ) / 1.055, vec3( 2.4 ) ), step( 0.04045, aCol.rgb ) ); vC = aSet.w > 0.5 ? c * t.rgb : c;
  vS = vec3( aSet.x, aSet.z, t.w ); vPane = vec2( floor( aSet.y * 255.0 + 0.5 ), t.w );
  gl_Position = projectionMatrix * viewMatrix * vec4( vP, 1.0 );
}
`;
const FRAG = /* glsl */`
precision highp sampler2DArray; precision highp sampler2DShadow;
layout(location = 1) out highp vec4 hlOut1;
layout(location = 2) out highp vec4 hlOut2;
uniform sampler2DArray uWide, uFine, uLeaf; uniform sampler2DShadow uSunMap; uniform highp sampler2D uSoft; uniform mat4 uSunM; uniform vec4 uSoftAt; uniform float uSunOn;
uniform vec3 uSkySh[ 9 ], uDaySh[ 9 ], uAirK; uniform vec3 hlSunDir, hlSunColor; uniform float hlMode; uniform vec4 hlFrame;
uniform vec3 uLamp; uniform vec2 uAir; uniform vec3 uRoom; uniform float uLit; uniform float uLed; uniform vec4 uBeamP[ ${MOVERS + 1} ]; uniform vec3 uBeamD[ ${MOVERS + 1} ]; uniform vec3 uBeam;
varying vec3 vP; varying vec3 vN; varying vec2 vUv; varying vec3 vC; varying vec3 vS; flat varying int vL; flat varying vec2 vPane; varying vec3 vB; flat varying float vMoves;
vec3 sky( vec3 n ) { return max( vec3( 0.0 ), uSkySh[ 0 ] + uSkySh[ 1 ] * n.y + uSkySh[ 2 ] * n.z + uSkySh[ 3 ] * n.x + uSkySh[ 4 ] * ( n.x * n.y ) + uSkySh[ 5 ] * ( n.y * n.z ) + uSkySh[ 6 ] * ( 3.0 * n.z * n.z - 1.0 ) + uSkySh[ 7 ] * ( n.x * n.z ) + uSkySh[ 8 ] * ( n.x * n.x - n.y * n.y ) ); }
/** What stands and lies there takes its light as the light maps of the real street do: that of the sky they were baked with, times the strength and colour of this hour. */
vec3 baked( vec3 n ) { return uAirK * max( vec3( 0.0 ), uDaySh[ 0 ] + uDaySh[ 1 ] * n.y + uDaySh[ 2 ] * n.z + uDaySh[ 3 ] * n.x + uDaySh[ 4 ] * ( n.x * n.y ) + uDaySh[ 5 ] * ( n.y * n.z ) + uDaySh[ 6 ] * ( 3.0 * n.z * n.z - 1.0 ) + uDaySh[ 7 ] * ( n.x * n.z ) + uDaySh[ 8 ] * ( n.x * n.x - n.y * n.y ) ); }
float hash( vec2 p ) { return fract( sin( dot( p, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ); }
float ign( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
float noise( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f *= f * ( 3.0 - 2.0 * f ); return mix( mix( hash( i ), hash( i + vec2( 1, 0 ) ), f.x ), mix( hash( i + vec2( 0, 1 ) ), hash( i + vec2( 1, 1 ) ), f.x ), f.y ); }
vec3 wide( float layer, vec2 uv, vec2 dx, vec2 dy ) { return textureGrad( uWide, vec3( uv, layer ), dx, dy ).rgb; }
float sunny( vec3 p, vec3 n, float nl ) {
  if ( uSunOn < 0.5 ) return 1.0; vec3 c = ( uSunM * vec4( p + n * ( 0.10 + 0.25 * sqrt( max( 0.0, 1.0 - nl * nl ) ) ), 1.0 ) ).xyz; if ( min( min( c.x, c.y ), min( 1.0 - c.x, 1.0 - c.y ) ) < 0.0 ) return 1.0;
  float a = 6.2832 * fract( ign( gl_FragCoord.xy ) + hlFrame.x ), s = sin( a ), k = cos( a ), v = 0.0; vec2 t = 1.15 / vec2( textureSize( uSunMap, 0 ) );
  for ( int i = 0; i < 4; i ++ ) { vec2 o = vec2( i < 2 ? -0.6 : 0.6, ( i & 1 ) == 0 ? -0.6 : 0.6 ) * ( i == 1 || i == 2 ? 1.5 : 0.7 ); v += textureLod( uSunMap, vec3( c.xy + vec2( o.x * k - o.y * s, o.x * s + o.y * k ) * t, c.z ), 0.0 ); } return v * 0.25;
}
void main() {
  vec3 n = normalize( vN ), eye = normalize( cameraPosition - vP ), base = vC, glow = vec3( 0.0 ); float gloss = vS.y, rough = 0.9, f0 = 0.04, share = vS.x, thin = 0.0, clear = 0.0; int L = vL;
  vec2 g = vec2( vP.x, - vP.z ), gx = dFdx( g ), gy = dFdy( g ), ux = dFdx( vUv ), uy = dFdy( vUv ); vec2 cl = ( g - uSoftAt.xy ) * uSoftAt.zw; vec2 soft = min( cl.x, cl.y ) > 0.0 && max( cl.x, cl.y ) < 1.0 ? textureLod( uSoft, cl, 0.0 ).rg : vec2( 1.0, 0.0 );
#ifdef LEAVES
  if ( ! gl_FrontFacing ) n = - n; vec4 t = texture( uLeaf, vec3( vUv, float( L - 15 ) ) ); if ( t.a < 0.42 ) discard; base = t.rgb * ( L == 17 ? vec3( 0.80, 0.86, 0.72 ) : vec3( 0.92, 0.95, 0.80 ) ); base *= 0.86 + 0.28 * fract( vPane.y * 7.31 ); thin = 1.0; rough = 0.7;
#else
  if ( L == 1 || L == 2 || L == 3 ) {
    float big = noise( g * 0.17 ) * 0.6 + noise( g * 0.61 ) * 0.4;
    if ( L == 1 ) { base = wide( 0.0, g / 2.35, gx / 2.35, gy / 2.35 ) * ( 0.93 + 0.14 * big ) * vC; if ( vPane.x == 7.0 ) { float m = vUv.y * 1.8 + 4.5, w = max( abs( dFdx( m ) ) + abs( dFdy( m ) ), 1e-4 ), d = abs( m - 0.016 * noise( g * 2.1 ) ), k = 0.006 + w * 0.5; base *= 1.0 - 0.62 * ( 1.0 - smoothstep( k * 0.6, k * 1.4 + 0.003, d ) ) * min( 1.0, 0.012 / ( w + 1e-4 ) ); } }
    else if ( L == 3 ) { base = mix( wide( 2.0, g / 6.6, gx / 6.6, gy / 6.6 ), wide( 2.0, g.yx / 4.1 + 0.37, gx.yx / 4.1, gy.yx / 4.1 ), smoothstep( 0.3, 0.7, noise( g * 0.23 + 9.0 ) ) ) * vC; base *= ( 0.90 + 0.2 * big ) * vec3( 1.07, 1.01, 1.22 ); thin = 0.35; }
    else {
      base = wide( 1.0, g / 1.8, gx / 1.8, gy / 1.8 ) * vC * ( 0.95 + 0.1 * big ); vec2 m = vUv * 1.8, w = max( abs( dFdx( m ) ) + abs( dFdy( m ) ), 1e-4 ); int j = int( vPane.x ); float every = j == 1 ? 1.5 : j == 2 ? 2.6 : j == 3 ? 3.0 : j == 4 ? 1.25 : 0.0;
      if ( every > 0.0 ) { float d = abs( fract( m.x / every + 0.5 ) - 0.5 ) * every, k = 0.007 + w.x * 0.5; base *= 1.0 - 0.55 * ( 1.0 - smoothstep( k * 0.6, k * 1.4 + 0.004, d ) ) * min( 1.0, 0.014 / ( w.x + 1e-4 ) ); }
    }
  } else if ( L >= 4 && L <= 11 ) { base = textureGrad( uFine, vec3( vUv, float( L - 4 ) ), ux, uy ).rgb * vC; rough = L == 11 ? 0.55 : 0.85; }
  else if ( L == 12 ) { base = vC * 0.5; rough = 0.05; clear = 1.0; if ( vPane.x > 0.5 ) {       // a window of a house (vUv: 0 to 1 over all its panes): half have a blind, more or less far down, a quarter curtains at the sides
    float r = hash( vPane + 0.13 ), k = hash( vPane.yx + 3.7 ), b = hash( vPane * 1.31 + 7.9 ), end = 1.0 - mix( 0.22, 1.02, fract( b * 9.0 ) ), cloth, fold;
    if ( b < 0.52 ) { float w = fwidth( vUv.y ) + 1e-4, q = vUv.y * 27.0; cloth = smoothstep( end - w, end + w, vUv.y ); fold = 1.0 - 0.34 * smoothstep( 0.25, 0.02, abs( fract( q ) - 0.5 ) ) * clamp( 1.4 - 27.0 * w * 1.6, 0.0, 1.0 ); }
    else { cloth = b < 0.80 ? smoothstep( 0.24, 0.27, abs( vUv.x - 0.5 ) + 0.02 * vUv.y ) : 0.0; fold = 0.86 + 0.14 * sin( vUv.x * 62.0 ) * clamp( 1.5 - 14.0 * fwidth( vUv.x ), 0.0, 1.0 ); }
    base = mix( vec3( 0.017, 0.018, 0.019 ), mix( vec3( 0.36, 0.345, 0.315 ), vec3( 0.27, 0.265, 0.26 ), step( 0.6, k ) ) * fold, cloth );
    if ( r < uLit ) glow = uRoom * ( 0.35 + 0.9 * k ) * mix( vec3( 1.0 ), vec3( 0.86, 1.0, 1.25 ), step( 0.86, k ) ) * mix( 0.45 + 0.65 * smoothstep( 0.1, 0.95, vUv.y ), 0.7 * fold, cloth ); } }
  else if ( L == 13 ) { rough = 0.25; clear = 1.0; }
  else if ( L == 14 ) { glow = vC * uLed * mix( vec3( 1.0 ), vec3( 1.25, 0.90, 0.60 ), clamp( uLed * 2.0 - 0.4, 0.0, 1.0 ) ); }
  else { rough = 1.0 - gloss * 0.75; if ( vPane.x == 9.0 ) { base *= 0.80 + 0.35 * noise( g * 9.0 ); rough = 0.7; } }
  if ( vMoves > 0.5 && ( uBeam.x > 0.0 || vMoves > 1.5 ) && vB.y > 0.45 && vB.y < 1.05 ) {       // lamps of the slow cars: what lies behind the lens is not in the coarse shape
    float x = abs( vB.x ); if ( vB.z > 1.55 ) glow += vec3( 1.0, 0.98, 0.94 ) * uBeam.y * 11.0 * smoothstep( 0.13, 0.07, length( vec2( x - 0.66, ( vB.y - 0.77 ) * 1.5 ) ) ); else if ( vB.z < -1.6 ) glow += vec3( 1.0, 0.05, 0.02 ) * ( uBeam.x > 0.0 ? 0.25 : 0.0 ) * ( vMoves > 1.5 ? 3.0 : 1.0 ) * smoothstep( 0.15, 0.10, abs( x - 0.68 ) ) * smoothstep( 0.10, 0.06, abs( vB.y - 0.82 ) ) + vec3( 0.7, 0.02, 0.01 ) * ( uBeam.x > 0.0 ? 0.0 : vMoves - 1.0 ) * smoothstep( 0.15, 0.10, abs( x - 0.68 ) ) * smoothstep( 0.10, 0.06, abs( vB.y - 0.82 ) );
  }
#endif
  float nl = dot( n, hlSunDir ), day = max( nl, 0.0 ), v = 1.0; if ( nl > 0.0 || thin > 0.5 ) v = sunny( vP, n, abs( nl ) ); float dirs = thin > 0.0 ? mix( day, 0.10 + 0.50 * abs( nl ), thin ) : day;
  float low = 1.0 - smoothstep( 0.3, 2.6, vP.y + 0.6 ); share *= mix( 1.0, soft.x, thin > 0.5 ? 0.0 : low * step( 0.5, n.y ) ); vec3 amb = thin > 0.5 ? sky( n ) : baked( n ); if ( thin > 0.5 ) amb = mix( amb, sky( UPWARD ), 0.35 );
  vec3 occ = base * amb * share * uAir.x, direct = base * hlSunColor * ( dirs * v / 3.14159 );
  if ( clear < 0.5 && thin < 0.5 ) {      // dull things mirror the sky a little as well, as much as the materials of the house do (render/quickglsl.js)
    float nv = max( dot( eye, n ), 0.0 ); vec4 t4 = rough * vec4( - 1.0, - 0.0275, - 0.572, 0.022 ) + vec4( 1.0, 0.0425, 1.04, - 0.04 ); vec2 ab = vec2( - 1.04, 1.04 ) * ( min( t4.x * t4.x, exp2( - 9.28 * nv ) ) * t4.x + t4.y ) + t4.zw;
    float mir = ( L == 3 ? 0.0123 : f0 ) * ab.x + ab.y; vec3 r = normalize( mix( reflect( - eye, n ), n, rough * rough * rough * rough ) ); occ *= 1.0 - mir; direct = direct * ( 1.0 - mir ) + sky( r ) * ( mir * share * uAir.y );
  }
  if ( clear > 0.0 || rough < 0.6 ) {                       // glass and paint: the sky in them, and the sun
    vec3 r = reflect( - eye, n ); float e = pow( 1.0 - max( dot( eye, n ), 0.0 ), 5.0 ), f = f0 + ( 1.0 - f0 ) * e * ( clear > 0.0 ? 1.0 : 0.4 ); if ( L == 12 ) f = max( f, 0.09 );
    vec3 seen = sky( normalize( r + vec3( 0.0, 0.25, 0.0 ) ) ) * ( r.y > 0.0 ? 1.0 : 0.45 ) * share; if ( L == 12 ) { f = 0.13 + 0.87 * e; vec2 q = vec2( atan( r.x, r.z ) * 9.0, vPane.y * 40.0 ); float line = 0.05 + 0.16 * noise( q ) + 0.05 * noise( q * 3.7 ); seen *= mix( 0.30, 1.35, smoothstep( line - 0.012, line + 0.03, r.y ) ); } vec3 h = normalize( eye + hlSunDir ); float al = max( rough * rough, 0.02 ), nh = max( dot( n, h ), 0.0 ), d = nh * nh * ( al * al - 1.0 ) + 1.0; direct += seen * f + hlSunColor * min( al * al / ( 3.14159 * d * d ), 60.0 ) * f0 * 0.25 * day * v;
  }
  if ( uLamp.x > 0.0 ) { float h = max( vP.y + 0.5, 0.0 ); direct += base * uLamp * soft.y * soft.y * ( 0.22 + 0.78 * max( n.y, 0.0 ) ) * ( 1.0 - smoothstep( 2.5, 4.6, h ) ); }
  if ( uBeam.x > 0.0 ) for ( int i = 0; i < ${MOVERS + 1}; i ++ ) {
    if ( uBeamP[ i ].w < 0.5 ) continue; vec3 d = vP - uBeamP[ i ].xyz; float q = dot( d, d ); if ( q > 3600.0 ) continue; float l = sqrt( q ); vec3 u = d / max( l, 0.01 ); float along = dot( u, uBeamD[ i ] ), low = 0.06 / max( - u.y, 0.06 );      // a low beam is strongest right under its edge, so that the road is lit evenly and not only at the bumper
    direct += base * uBeam * ( uBeamP[ i ].w * low * low ) * exp( - ( 1.0 - along ) * 18.0 ) * exp( - max( u.y + 0.01, 0.0 ) * 26.0 ) * smoothstep( 0.2, 0.7, along ) * max( dot( - u, n ), 0.03 ) / ( q + 6.0 ) * ( 1.0 - smoothstep( 45.0, 60.0, l ) );
  }
#ifdef CAR
  if ( vMoves < 0.5 ) { float side = smoothstep( 0.62, 0.72, abs( vB.x ) ); direct *= mix( 0.06, 1.0, side ); occ *= mix( 0.3, 1.0, side ); }       // the inner half of the wheels lies in the shade of the car: rim and brake shone out below it
#endif
  direct += glow; vec3 total = occ + direct;
  if ( hlMode > 0.5 ) { gl_FragColor = vec4( total, 1.0 ); hlOut1 = vec4( 0.0 ); hlOut2 = vec4( 0.0 ); return; }
  vec3 w = normalize( ( viewMatrix * vec4( n, 0.0 ) ).xyz ); w /= abs( w.x ) + abs( w.y ) + abs( w.z ); vec2 o = w.z >= 0.0 ? w.xy : ( 1.0 - abs( w.yx ) ) * vec2( w.x >= 0.0 ? 1.0 : -1.0, w.y >= 0.0 ? 1.0 : -1.0 );
  gl_FragColor = vec4( direct, 0.0 ); hlOut1 = vec4( occ, - ( viewMatrix * vec4( vP, 1.0 ) ).z ); hlOut2 = vec4( o * 0.5 + 0.5, max( rough, 0.3 ), 128.0 / 255.0 );
}
`.replaceAll('UPWARD', 'vec3( 0.0, 1.0, 0.0 )');
// ------------------------------------------------------------------ the same things seen from the sun: only how far away they are
const SUN_VERT = /* glsl */`${PLACE}
attribute vec2 aUv; varying vec2 vUv; flat varying int vL;
void main() {
  uint what = texelFetch( batchingIdTexture, ivec2( gl_DrawID % textureSize( batchingIdTexture, 0 ).x, gl_DrawID / textureSize( batchingIdTexture, 0 ).x ), 0 ).r;
  int i = int( what & 0xffffu ) * 4; vec4 a = cell( i ), q = cell( i + 1 ), g = cell( uGeoRow + int( what >> 16 ) ); vec3 p = aPos.xyz * ( g.w / ${TILE}.0 ) + g.xyz; if ( a.w < 0.0 ) p.x = - p.x;
  vUv = aUv / 4096.0; vL = int( aPos.w + 0.5 ); gl_Position = projectionMatrix * viewMatrix * vec4( turn( q, p * abs( a.w ) ) + a.xyz, 1.0 );
}
`, SUN_FRAG = /* glsl */`
precision highp sampler2DArray; uniform sampler2DArray uLeaf; varying vec2 vUv; flat varying int vL;
void main() {
#ifdef LEAVES
  if ( texture( uLeaf, vec3( vUv, float( vL - 15 ) ), -1.0 ).a < 0.42 ) discard;
#endif
  gl_FragColor = vec4( 1.0 );
}
`;
// ------------------------------------------------------------------ what a slow car takes from the road: the sun behind a rounded box, and most of the sky under it
const VEIL_VERT = /* glsl */`
uniform vec3 hlSunDir; varying vec3 vQ; varying vec3 vD; varying float vOn;
void main() { mat4 m = instanceMatrix; vD = vec3( dot( hlSunDir, m[ 0 ].xyz ), hlSunDir.y, dot( hlSunDir, m[ 2 ].xyz ) ); vQ = vec3( position.x * 9.0, 0.02, position.z * 10.0 ); vOn = m[ 3 ].y < -50.0 ? 0.0 : 1.0; gl_Position = projectionMatrix * viewMatrix * m * vec4( vQ, 1.0 ); }
`, VEIL_FRAG = /* glsl */`
uniform vec2 uShare; uniform float hlMode; varying vec3 vQ; varying vec3 vD; varying float vOn;
float body( vec2 p, vec2 b ) { vec2 d = abs( p ) - b; return length( max( d, 0.0 ) ) + min( max( d.x, d.y ), 0.0 ); }
void main() {
  if ( vOn < 0.5 ) discard; float s = 0.0; for ( int i = 0; i < 5; i ++ ) { float h = 0.22 + 0.28 * float( i ); vec2 p = vQ.xz + vD.xz * min( h / max( vD.y, 0.06 ), 12.0 ); vec2 b = i > 2 ? vec2( 0.62, 1.15 ) : vec2( 0.78, 2.05 ); s = max( s, 1.0 - smoothstep( -0.10 - 0.02 * h, 0.14 + 0.05 * h, body( p, b ) ) ); }
  float under = 1.0 - smoothstep( -0.35, 0.75, body( vQ.xz, vec2( 0.75, 2.05 ) ) ), a = 1.0 - ( 1.0 - s * uShare.x ) * ( 1.0 - under * uShare.y ); if ( a < 0.004 ) discard; gl_FragColor = vec4( 0.0, 0.0, 0.0, a );
}
`;

// ------------------------------------------------------------------ the pools of light under the lamps of our own lane: Blender made that street, so its light is laid over what is there (times 1 + gain: joints and stones stay)
const POOL_VERT = /* glsl */`
attribute float aLight; varying float vLight; varying vec3 vP;
void main() { vLight = aLight; vP = position; gl_Position = projectionMatrix * viewMatrix * vec4( position, 1.0 ); }
`, POOL_FRAG = /* glsl */`
uniform vec3 uGain, uBare, uBeam; uniform vec4 uBeamP[ ${MOVERS + 1} ]; uniform vec3 uBeamD[ ${MOVERS + 1} ]; varying float vLight; varying vec3 vP;
void main() {
  vec3 l = uGain * vLight * vLight; if ( uBeam.x > 0.0 ) for ( int i = 0; i < ${MOVERS}; i ++ ) {       // the slow cars light our lane as they light the made streets (the driven car has a lamp of the house there)
    if ( uBeamP[ i ].w < 0.5 ) continue; vec3 d = vP - uBeamP[ i ].xyz; float q = dot( d, d ); if ( q > 3600.0 ) continue; float a = sqrt( q ); vec3 u = d / max( a, 0.01 ); float along = dot( u, uBeamD[ i ] ), low = 0.06 / max( - u.y, 0.06 );
    l += uBare * uBeam * ( uBeamP[ i ].w * low * low ) * exp( - ( 1.0 - along ) * 18.0 ) * exp( - max( u.y + 0.01, 0.0 ) * 26.0 ) * smoothstep( 0.2, 0.7, along ) * max( - u.y, 0.03 ) / ( q + 6.0 ) * ( 1.0 - smoothstep( 45.0, 60.0, a ) );
  }
  gl_FragColor = vec4( l, 0.0 );
}
`;

/** Two texts about the same place: which member of the mesh is drawn now. three.js draws it like one of its own BatchedMeshes. */
class Sheet {
  constructor(geometry, material, places, most) {
    const m = (this.mesh = new THREE.BatchedMesh(1, 3, 3, material)); m._matricesTexture.dispose(); m._indirectTexture.dispose(); m.geometry.dispose(); m.geometry = geometry; m._matricesTexture = places;
    const w = Math.ceil(Math.sqrt(most) / 4) * 4, h = Math.ceil(most / w); this.list = new Uint32Array(w * h); const t = (m._indirectTexture = new THREE.DataTexture(this.list, w, h, THREE.RedIntegerFormat, THREE.UnsignedIntType)); t.internalFormat = 'R32UI'; t.needsUpdate = true;
    m._multiDrawStarts = new Int32Array(most); m._multiDrawCounts = new Int32Array(most); m._multiDrawCount = 0; m.frustumCulled = false; m.matrixAutoUpdate = false; m.castShadow = m.receiveShadow = false; m.raycast = () => {}; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 600); m.boundingBox = new THREE.Box3(new THREE.Vector3(-400, -5, -300), new THREE.Vector3(300, 20, 200)); m.onBeforeRender = m.onBeforeShadow = () => {}; Object.assign(m.userData, FLAGS); this.n = 0; this.tris = 0;
  }
  clear() { this.n = 0; this.tris = 0; }
  put(what, start, count) { const m = this.mesh, i = this.n++; this.list[i] = what; m._multiDrawStarts[i] = start * 4; m._multiDrawCounts[i] = count; this.tris += count / 3; }
  done() { this.mesh._multiDrawCount = this.n; this.mesh._indirectTexture.needsUpdate = true; }
  dispose() { this.mesh._indirectTexture.dispose(); this.mesh._indirectTexture = this.mesh._matricesTexture = null; }
}
const material = (name, vertexShader, fragmentShader, uniforms, more = {}) => { const m = new THREE.ShaderMaterial({ name, vertexShader, fragmentShader, uniforms, ...more }); Object.assign(m.userData, FLAGS); return m; };

export class Town {
  constructor(sys) {
    this.sys = sys; this.state = 'none'; this.ready = false; this.shown = false; this.group = new THREE.Group(); this.group.name = 'town'; this.group.userData = { fx: true }; this.group.visible = false; this.near = NEAR; this.error = null; this.out = 0; this.stay = 0; this.jobs = []; this.feet = new Map(); this.stats = { near: 0, far: 0, tris: 0 };
    this.LOOP = LOOP; this.centreAt = centreAt; this.metresAt = metresAt; this.cars = []; this.movers = []; this.at = { z: 0, kind: '', e: 0 }; this.sun = new THREE.Vector3(0, -2, 0); this.level = -1;
  }
  // ---------------------------------------------------------------- what the car asks (three axes)
  /** Height and kind of the ground of the made part, also where the real lane is if everywhere = true. */
  ground = (x, z, out, everywhere = false) => { const o = groundAt(x, -z, this.at); if (o.e > 40 || (!everywhere && realLand(x, -z) > 1)) return false; out.y = o.z; out.kind = o.kind; return true; };
  groundEverywhere = (x, z, out) => this.ground(x, z, out, true);
  solids = (x, z, r, fn) => {
    const s = ++this.asked; for (let i = Math.floor((x - r) / CELL); i <= Math.floor((x + r) / CELL); i++) for (let j = Math.floor((z - r) / CELL); j <= Math.floor((z + r) / CELL); j++) { const l = this.grid.get(i * 4096 + j); if (l !== undefined) for (let k = 0; k < l.length; k++) { const b = l[k]; if (b.asked === s) continue; b.asked = s; if (Math.hypot(b.cx - x, b.cz - z) < b.R + r) fn(b); } }
    for (let i = 0; i < this.cars.length; i++) { const b = this.cars[i].solid; if (b && Math.hypot(b.cx - x, b.cz - z) < b.R + r) fn(b); }
  };
  asked = 0; grid = new Map();
  blocks(list) {
    for (const b of list) {
      const o = { p: null, x: b.x, z: -b.y, r: b.r ?? 0, y0: b.z0, y1: b.z1, cx: b.x, cz: -b.y, R: b.r ?? Math.hypot(b.hx, b.hy), what: b.what, asked: 0, m: 0, gone: false, moves: false, rot: b.rot ?? 0, hx: b.hx, hy: b.hy }; if (!b.r) { o.p = new Float64Array(8); outline(o.p, b.x, -b.y, b.rot, b.hx, b.hy); }
      for (let i = Math.floor((o.cx - o.R) / CELL); i <= Math.floor((o.cx + o.R) / CELL); i++) for (let j = Math.floor((o.cz - o.R) / CELL); j <= Math.floor((o.cz + o.R) / CELL); j++) { const k = i * 4096 + j; if (!this.grid.has(k)) this.grid.set(k, []); this.grid.get(k).push(o); }
    }
  }

  // ---------------------------------------------------------------- fetching and building, in pieces of a few milliseconds
  want() { if (this.state !== 'none') return this.coming; this.state = 'comes'; return (this.coming = this.load().catch((e) => { this.state = 'failed'; this.error = e; this.sys.report?.('town', e); console.warn('[town]', e.message); })); }
  async load() {
    const t0 = performance.now(), get = async (f) => { const r = await fetch(`/build/town/${f}`); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r; }, rest = () => new Promise((ok) => this.jobs.push(ok));
    const [plan, raw] = await Promise.all([get('town.json').then((r) => r.json()), get('town.bin').then((r) => new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())]); await rest();
    const size = new DataView(raw).getUint32(4, true), H = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 8, size))), base = 8 + size, part = (n, T) => { const t = H.table[n]; return new T(raw, base + t.o, t.n / T.BYTES_PER_ELEMENT); }; this.data = H; useTown(plan); this.blocks(plan.blocks); await rest();
    await this.shapes(H, part, rest); await rest(); await this.places(H, rest); await rest(); const { renderer } = this.sys, tex = this.pictures(H, part); for (const t of tex) { if (this.sys.budget?.send) await this.sys.budget.send(t, { name: 'town', rank: () => (this.sys.car?.driving ? 0 : 3) }); else renderer.initTexture(t); await rest(); } this.paint(); await rest(); await this.programs(rest); await this.toCard(rest); this.jobs.length = 0; this.ready = true; this.state = 'there'; this.took = Math.round(performance.now() - t0); this.sys.scene.add(this.group); this.sys.events?.emit?.('town', { ready: true });
  }
  /** One geometry for all of it. What stands mirrored is drawn from a second row of the same corners, turned round. */
  async shapes(H, part, rest) {
    const src = part('I', Uint16Array), turned = new Set(); for (const i of H.inst) if (i[7]) for (const l of ['near', 'far']) for (const g of H.models[i[0]][l]) if (g >= 0) turned.add(g); let more = 0; for (const g of turned) more += H.geos[g].c;
    const I = new Uint32Array(H.idx + more); let o = H.idx, n = 0; for (let k = 0; k < H.geos.length; k++) { const g = H.geos[k], c = g.c, v = g.v, from = g.i; for (let i = from; i < from + c; i++) I[i] = src[i] + v; g.back = from; n += c; if (turned.has(k)) { g.back = o; for (let i = from; i < from + c; i += 3) { I[o++] = src[i] + v; I[o++] = src[i + 2] + v; I[o++] = src[i + 1] + v; } n += c; } if (n > 90000) { n = 0; await rest(); } }
    const g = (this.geometry = new THREE.BufferGeometry()), A = (n, k, T, w, norm) => g.setAttribute(n, new THREE.BufferAttribute(part(k, T), w, norm)); A('aPos', 'P', Int16Array, 4, false); A('aNrm', 'N', Int8Array, 4, true); A('aUv', 'U', Int16Array, 2, false); A('aCol', 'C', Uint8Array, 4, true); A('aSet', 'S', Uint8Array, 4, true); g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 600);
  }
  /** Where everything stands: a texture of numbers, and flat lists for the choice of every picture. */
  async places(H, rest) {
    const n = 1 + H.inst.length, all = n, geoRow = all * 4, rows = Math.ceil((geoRow + H.geos.length) / ROW), D = (this.D = new Float32Array(ROW * rows * 4)), put = (i, v) => D.set(v, i * 4); this.geoRow = { value: geoRow };
    put(0, [0, 0, 0, 1]); put(1, [0, 0, 0, 1]); put(2, [1, 1, 1, 0.5]); H.geos.forEach((g, k) => put(geoRow + k, [...g.at, g.ext])); const G = H.geos, L = (this.L = { x: [], y: [], z: [], r: [], a: [], b: [], c: [], d: [], e: [], f: [], i: [], back: [], lim: [] });
    for (const f of H.fields) { const g = G[f]; L.x.push(g.at[0]); L.y.push(g.at[1]); L.z.push(g.at[2]); L.r.push(g.r); L.a.push(f); L.b.push(-1); L.c.push(f); L.d.push(-1); L.e.push(f); L.f.push(-1); L.i.push(0); L.back.push(0); L.lim.push(1e9); }
    const reach = new Map(); for (let k = 0; k < H.inst.length; k++) { const [name, x, y, z, rot, scale, tint, mirror] = H.inst[k]; if (k % 150 === 0) await rest();
      const i = k + 1, m = H.models[name], r = (reach.get(name) ?? (reach.set(name, Math.max(...m.near.map((g) => (g < 0 ? 0 : G[g].r + Math.hypot(...G[g].at))))), reach.get(name))) * scale, h = /maple|oak/.test(name) ? 4 : /house/.test(name) ? 3 : 0.5; put(i * 4, [x, z, -y, mirror ? -scale : scale]); put(i * 4 + 1, [0, Math.sin(rot / 2), 0, Math.cos(rot / 2)]); put(i * 4 + 2, [...(H.tints[tint] ?? H.tints[0]), (k * 0.61803) % 1]);
      L.x.push(x); L.y.push(z + h * scale); L.z.push(-y); L.r.push(r); L.a.push(m.near[0]); L.b.push(m.near[1]); L.c.push(m.far[0]); L.d.push(m.far[1]); L.e.push((m.last ?? m.far)[0]); L.f.push((m.last ?? m.far)[1]); L.i.push(i); L.back.push(mirror ? 1 : 0); L.lim.push(/maple|oak|shrub/.test(name) ? TREE : /house/.test(name) ? NEAR + 6 : NEAR);
    }
    for (const k of ['x', 'y', 'z', 'r', 'lim']) L[k] = Float32Array.from(L[k]); for (const k of ['a', 'b', 'c', 'd', 'e', 'f', 'i', 'back']) L[k] = Int32Array.from(L[k]); this.count = L.x.length; this.key = new Uint8Array(this.count); this.heap = new Int32Array(this.count); this.bins = new Int32Array(65);
    const t = (this.table = new THREE.DataTexture(D, ROW, rows, THREE.RGBAFormat, THREE.FloatType)); t.needsUpdate = true;
  }
  pictures(H, part) {
    const { sys } = this, e = sys.renderer.extensions; if (!e.has('WEBGL_compressed_texture_s3tc') || !e.has('WEBGL_compressed_texture_s3tc_srgb')) throw new Error('no block pictures on this card'); const best = Math.min(8, sys.renderer.capabilities.getMaxAnisotropy());
    const stack = (name, size, layers, format, wrap) => { const mip = []; for (let s = size; s >= 4; s >>= 1) mip.push({ data: part(name + s, Uint8Array), width: s, height: s }); const t = new THREE.CompressedArrayTexture(mip, size, size, layers, format, THREE.UnsignedByteType); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = wrap; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = best; t.needsUpdate = true; return t; };
    const f = H.table.soft, soft = new THREE.DataTexture(part('soft', Uint8Array), f.w, f.h, THREE.RGFormat, THREE.UnsignedByteType); soft.magFilter = soft.minFilter = THREE.LinearFilter; soft.unpackAlignment = 1; soft.needsUpdate = true; this.softAt = new THREE.Vector4(f.x0, f.y0, 1 / (f.w * f.cell), 1 / (f.h * f.cell));
    this.tex = { wide: stack('wide', 1024, 3, THREE.RGB_S3TC_DXT1_Format, THREE.RepeatWrapping), fine: stack('fine', 512, 8, THREE.RGB_S3TC_DXT1_Format, THREE.RepeatWrapping), leaf: stack('leaf', 512, 3, THREE.RGBA_S3TC_DXT5_Format, THREE.ClampToEdgeWrapping), soft }; return Object.values(this.tex);
  }
  paint() {
    const { sys, tex, geoRow } = this, shared = sys.render?.parts?.shared ?? sys.render?.shared ?? {}, skySh = this.skyOf(), v4 = () => new THREE.Vector4(), v3 = () => new THREE.Vector3();
    const depth = new THREE.DepthTexture(SUN[0], SUN[1], THREE.UnsignedShortType); depth.compareFunction = THREE.LessEqualCompare; depth.minFilter = depth.magFilter = THREE.LinearFilter; this.sunMap = new THREE.WebGLRenderTarget(SUN[0], SUN[1], { depthTexture: depth, format: THREE.RedFormat, type: THREE.UnsignedByteType, generateMipmaps: false });
    const u = (this.u = { uGeoRow: geoRow, uWide: { value: tex.wide }, uFine: { value: tex.fine }, uLeaf: { value: tex.leaf }, uSoft: { value: tex.soft }, uSoftAt: { value: this.softAt }, uSunMap: { value: depth }, uSunM: { value: new THREE.Matrix4() }, uSunOn: { value: 0 }, uSkySh: skySh, hlSunDir: shared.hlSunDir, hlSunColor: shared.hlSunColor, hlMode: shared.hlMode, hlFrame: shared.hlFrame, uLamp: { value: v3() }, uAir: { value: new THREE.Vector2(0.86, 1) }, uDaySh: { value: DAY_SKY.map((a) => new THREE.Vector3(...a)) }, uAirK: { value: new THREE.Vector3(1, 1, 1) }, uRoom: { value: v3() }, uLit: { value: 0 }, uLed: { value: 0.2 }, uBeamP: { value: Array.from({ length: MOVERS + 1 }, v4) }, uBeamD: { value: Array.from({ length: MOVERS + 1 }, v3) }, uBeam: { value: v3() } });
    const most = this.count + 8, solid = material('town', VERT, FRAG, u), leaves = material('town, leaves', VERT, FRAG, u, { side: THREE.DoubleSide, forceSinglePass: true, defines: { LEAVES: '' } }), from = { uGeoRow: geoRow, uLeaf: u.uLeaf }, sunSolid = material('town, from the sun', SUN_VERT, SUN_FRAG, from, { side: THREE.DoubleSide }), sunLeaves = material('town, leaves from the sun', SUN_VERT, SUN_FRAG, from, { side: THREE.DoubleSide, defines: { LEAVES: '' } });
    this.solid = new Sheet(this.geometry, solid, this.table, most); this.leaves = new Sheet(this.geometry, leaves, this.table, most); this.sunSheets = [new Sheet(this.geometry, sunSolid, this.table, most), new Sheet(this.geometry, sunLeaves, this.table, most)]; this.solid.mesh.name = 'town'; this.leaves.mesh.name = 'town_leaves'; this.leaves.mesh.renderOrder = 1;
    this.solid.mesh.onBeforeRender = (r, s, camera) => this.choose(camera); this.group.add(this.solid.mesh, this.leaves.mesh); this.sunScene = new THREE.Scene(); this.sunScene.matrixWorldAutoUpdate = false; this.sunCam = new THREE.OrthographicCamera(); this.sunCam.matrixAutoUpdate = true;
    const q = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), veil = material('town, shade of the cars', VEIL_VERT, VEIL_FRAG, { hlSunDir: shared.hlSunDir, hlMode: shared.hlMode, uShare: (this.share = { value: new THREE.Vector2(0.75, 0.6) }) }, { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }); this.veil = new THREE.InstancedMesh(q, veil, MOVERS); this.veil.frustumCulled = false; this.veil.visible = false; this.veil.raycast = () => {}; this.veil.name = 'town_shade'; this.veil.userData = { fx: true };        /* not renderInternal: then the picture would never lay it over the road (render/sceneindex.js, meet) */ this.group.add(this.veil); this.gain = { value: v3() }; this.bare = { value: v3() }; this.poolMat = material('town, lamps of our lane', POOL_VERT, POOL_FRAG, { uGain: this.gain, uBare: this.bare, uBeam: u.uBeam, uBeamP: u.uBeamP, uBeamD: u.uBeamD }, { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); this.group.traverse((o) => { o.matrixAutoUpdate = false; });
  }
  /** The light of the sky, as the lawn of the house reads it: one object that materials.js fills for every time of day. */
  skyOf() { let u = null; for (const m of this.sys.world?.materials?.all?.() ?? []) if ((u = m.userData?.u?.uSkySh)) return u; this.sys.scene.traverse((o) => { if (u) return; const m = Array.isArray(o.material) ? o.material[0] : o.material; u = m?.userData?.u?.uSkySh ?? null; }); if (!u) throw new Error('no sky to read'); return u; }
  /** All programs are ordered at once and waited for, so that no picture stands still when the town is first seen. */
  async programs(rest) {
    const r = this.sys.renderer, tiny = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType }), cam = new THREE.PerspectiveCamera(), list = [], order = (o) => { const before = r.getRenderTarget(); r.setRenderTarget(tiny); try { place(o); } finally { r.setRenderTarget(before); } }, place = (o) => { const s = new THREE.Scene(); s.children = [o]; const seen = o.visible; o.visible = true; r.compile(s, cam); o.visible = seen; const p = r.properties.get(o.material).currentProgram; if (p) list.push(p); };
    { for (const s of [this.solid, this.leaves, ...this.sunSheets]) { order(s.mesh); await rest(); } order(this.veil); await rest(); order(new THREE.Mesh(this.pin().geometry, this.poolMat)); await rest(); this.movers[0] ??= this.car(0, 'sedan', [0.367, 0.38, 0.387]); order(this.movers[0].mesh); this.group.add(this.movers[0].mesh); await rest(); order(this.pin()); } const t0 = performance.now(); while (!list.every((p) => p.isReady()) && performance.now() - t0 < 60000) await new Promise((ok) => setTimeout(ok, 30)); tiny.dispose();
  }

  /** A thing that is drawn without a point: for marks and for sending. */
  pin(geometry = null) { const g = geometry ?? new THREE.BufferGeometry(); g.setAttribute('position', (this.nil ??= new THREE.BufferAttribute(new Float32Array(9), 3))); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 2.95); const o = new THREE.Mesh(g, (this.dot ??= material('town, mark', 'void main() { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); }', 'void main() { gl_FragColor = vec4( 0.0 ); }', {}, { transparent: true, depthWrite: false }))); o.matrixAutoUpdate = false; o.raycast = () => {}; return o; }
  /** Every list of numbers of the large geometry goes to the card by itself, one a step: together it was one picture of 30 ms. Drawn is nothing. */
  async toCard(rest) {
    const r = this.sys.renderer, tiny = new THREE.WebGLRenderTarget(1, 1), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(), A = this.geometry.attributes;
    for (const n of [...Object.keys(A), 'index']) { const g = new THREE.BufferGeometry(); if (n === 'index') { g.setIndex(this.geometry.index); g.setDrawRange(0, 3); } else { g.setAttribute(n, A[n]); g.setDrawRange(0, 3); } const o = this.pin(g); o.frustumCulled = false; scene.children = [o]; const old = r.getRenderTarget(), auto = r.autoClear; r.autoClear = false; r.setRenderTarget(tiny); try { r.render(scene, cam); } finally { r.autoClear = auto; r.setRenderTarget(old); } await rest(); }
    tiny.dispose();
  }

  // ---------------------------------------------------------------- every picture
  /** Who is in view, near or far, front ones first. Called by the drawing itself, so it is right for every camera. */
  choose(camera) {
    _pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); const e = _pv.elements, k = this.seen; let same = k.length === 16 && this.moved === false; if (same) for (let i = 0; i < 16; i++) if (k[i] !== e[i]) { same = false; break; } if (same) return; for (let i = 0; i < 16; i++) k[i] = e[i]; this.moved = false;
    _f.setFromProjectionMatrix(_pv); const P = _f.planes, { x, y, z, r, a, b, c, d, e: e_, f: f_, i: I, back, lim } = this.L, cx = camera.matrixWorld.elements[12], cy = camera.matrixWorld.elements[13], cz = camera.matrixWorld.elements[14], { key, heap, bins, solid: S, leaves: V, data: { geos: G } } = this, n = this.count, st = this.stats; bins.fill(0); st.near = st.far = 0;
    for (let i = 0; i < n; i++) { let ok = true; for (let q = 0; q < 6 && ok; q++) { const p = P[q], m = p.normal; ok = m.x * x[i] + m.y * y[i] + m.z * z[i] + p.constant > -r[i]; } if (!ok) { key[i] = 255; continue; } const D = Math.hypot(x[i] - cx, y[i] - cy, z[i] - cz), s = Math.min(63, Math.sqrt(Math.max(0, D - r[i])) * 3.2) | 0; key[i] = s; bins[s + 1]++; }
    for (let s = 0; s < 64; s++) bins[s + 1] += bins[s]; const total = bins[64]; for (let i = 0; i < n; i++) if (key[i] !== 255) heap[bins[key[i]]++] = i; S.clear(); V.clear();
    for (let h = 0; h < total; h++) { const i = heap[h], D = Math.hypot(x[i] - cx, y[i] - cy, z[i] - cz) - Math.min(r[i], 9), close = D < lim[i] * (this.near / NEAR), last = D > LAST, g = close ? a[i] : last ? e_[i] : c[i], l = close ? b[i] : last ? f_[i] : d[i]; if (close) st.near++; else st.far++; if (g >= 0) S.put(I[i] | (g << 16), back[i] ? G[g].back : G[g].i, G[g].c); if (l >= 0) V.put(I[i] | (l << 16), back[i] ? G[l].back : G[l].i, G[l].c); }
    S.done(); V.done(); st.tris = S.tris + V.tris;
  }
  seen = []; moved = true;
  /** One slow car as a mesh of its own, cut out of the pile. */
  car(k, model, tint) {
    const { data: H, u } = this, G = H.geos[H.models[model].near[0]], W = H.wheels[model], A = this.geometry.attributes, g = new THREE.BufferGeometry(), cut = (n, a) => { const s = a.itemSize; g.setAttribute(n, new THREE.BufferAttribute(a.array.slice(G.v * s, (G.v + G.n) * s), s, a.normalized)); }; for (const n of ['aPos', 'aNrm', 'aUv', 'aCol', 'aSet']) cut(n, A[n]);
    const I = Uint16Array.from(this.geometry.index.array.subarray(G.i, G.i + G.c), (v) => v - G.v), P = g.attributes.aPos.array, V = new Float32Array(G.n * 3), w = new Float32Array(G.n), box = new THREE.Vector4(...G.at, G.ext); for (let i = 0; i < G.n; i++) for (let c = 0; c < 3; c++) V[i * 3 + c] = (P[i * 4 + c] * G.ext) / TILE + G.at[c]; W.wheels.forEach((o, i) => { for (let j = o.start; j < o.start + o.count; j++) w[I[j]] = i + 1; });
    g.setIndex(new THREE.BufferAttribute(I, 1)); g.setAttribute('position', new THREE.BufferAttribute(V, 3)); g.setAttribute('aWheel', new THREE.BufferAttribute(w, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(...G.at), G.r);
    const own = { uWheel: { value: W.wheels.map((o) => new THREE.Vector3(o.at[0], o.at[2], -o.at[1])) }, uTurn: { value: new THREE.Vector2() }, uPaint: { value: new THREE.Vector3(...tint) }, uBox: { value: box }, uStops: { value: 0 } }, mesh = new THREE.Mesh(g, material('town, slow car', VERT, FRAG, { ...u, ...own }, { defines: { CAR: '' } })); mesh.name = `town_car_${k}`; mesh.userData = { fx: true }; mesh.castShadow = mesh.receiveShadow = false; mesh.raycast = () => {}; mesh.matrixAutoUpdate = false; mesh.visible = false; this.group.add(mesh); return { mesh, own, on: false };
  }
  /** A slow car: where it stands, how it leans, the turn of its wheels. k = which one. */
  drive(k, model, tint, x, y, z, yaw, pitch, roll, steer = 0, brakes = false) {
    const m = this.movers[k] ?? (this.movers[k] = this.car(k, model, tint)), o = m.mesh; m.on = o.visible = true; _q.setFromEuler(_e.set(-pitch, yaw, 0, 'YXZ')); o.matrix.compose(_p.set(x, y, z), _q, _one); o.matrixWorld.copy(o.matrix); o.position.copy(_p); o.quaternion.copy(_q); m.own.uTurn.value.set(roll, steer); m.own.uStops.value = brakes ? 1 : 0; this.veil.setMatrixAt(k, o.matrix); this.veil.instanceMatrix.needsUpdate = true; this.veil.visible = true; this.mark(m, x, y, z, yaw);
  }
  /** Tells the picture where the light of car k falls (render/sceneindex.js, reactive). */
  mark(m, x, y, z, yaw) {
    const on = this.u.uBeam.value.x > 0; if (!on && !m.marks) return; if (!m.marks) { m.marks = [5.2, 10.4].map((d) => { const o = this.pin(); o.userData = { fx: true, reactive: true, ahead: d }; o.name = 'town_mark'; this.group.add(o); return o; }); }
    for (const o of m.marks) { o.visible = on; const d = o.userData.ahead; o.position.set(x + Math.sin(yaw) * d, y, z + Math.cos(yaw) * d); o.matrix.makeTranslation(o.position); o.matrixWorld.copy(o.matrix); }
  }
  park(k) { const m = this.movers[k]; if (!m?.on) return; m.on = m.mesh.visible = false; for (const o of m.marks ?? []) o.visible = false; this.u.uBeamP.value[k].w = 0; this.veil.setMatrixAt(k, _m.makeTranslation(0, -99, 0)); this.veil.instanceMatrix.needsUpdate = true; this.veil.visible = this.movers.some((o) => o?.on); }

  /** Called by the street of the house (behaviors/life_street.js) in every step. */
  update(dt) {
    const { sys } = this, cam = sys.camera?.position, W = sys.world; if (!cam || !W?.plan) return; const out = W.roomAt(cam) === null, drives = sys.car?.driving === true;
    if (this.jobs.length) this.jobs.shift()();
    if (this.state === 'none') { this.out = drives || ((out || W.current === 'garage') && !(sys.budget?.waiting > 0)) ? this.out + dt : 0;  /* after the rooms, unless somebody drives */ if (this.out > 1.2 && !sys.shot) this.want(); return; } if (!this.ready) return;
    // behind the house one sees nothing of it but slivers between the neighbours: there it is left out
    const garden = !drives && cam.x > -16 && cam.x < 32 && cam.z < -11 && cam.z > -47, show = (out && !garden) || (drives && out); if (show !== this.group.visible) this.group.visible = show; this.stay = show ? 0 : this.stay + dt; this.light(); if (show && (this.often = (this.often ?? 0) + 1) % 90 === 1) this.bends(); if (this.later?.length && show) this.later.shift()(); else if (out && !(drives && Math.abs(sys.car.speed) > 0.5)) this.walk(cam);
  }
  /** Sun, lamps and windows of this time of day. */
  light() {
    const now = this.sys.world.lights?.sky ?? this.sys.lights?.sky; if (now) { const { level: l, tint: t } = now; this.u.uAirK.value.set(l * t[0], l * t[1], l * t[2]); if (this.sys.timeOfDay === 'afternoon' && l > 0.9999 && t[0] === 1 && t[2] === 1) { const a = this.u.uSkySh.value, b = this.u.uDaySh.value; if (a[0].x > 0.05 && Math.abs(a[1].z - b[1].z) > 1e-6) for (let i = 0; i < 9; i++) b[i].copy(a[i]); } }
    const { sys, u } = this, unit = sys.fx?.unit?.value ?? 0.0004, t = sys.timeOfDay, dark = t === 'night' ? 1 : t === 'evening' ? 0.55 : 0, l = sys.lights?.group?.('ext_street_lamps')?.level ?? (dark > 0 ? 1 : 0), k = dark > 0 || l > 0.01 ? (27 * unit * l) / Math.PI : 0;
    u.uLamp.value.set(k, k * 0.86, k * 0.68); u.uLed.value = 0.1 + 1.2 * l; const g = dark > 0 ? 1.6 * (sys.lights?.group?.('street_homes')?.level ?? 1) : 0; u.uRoom.value.set(g * 0.62, g * 0.44, g * 0.26); u.uLit.value = t === 'night' ? 0.30 : t === 'evening' ? 0.42 : 0;
    const b = dark > 0 ? (32000 * unit) / Math.PI : 0; u.uBeam.value.set(b, b, b * 1.02); const c = sys.car, P = u.uBeamP.value[MOVERS]; P.w = b > 0 && c?.driving && c.beam !== false ? 1 : 0; if (P.w) { const s = Math.sin(c.yaw), q = Math.cos(c.yaw); P.set(c.x + s * 2.2, c.y + 0.75, c.z + q * 2.2, 2.5); u.uBeamD.value[MOVERS].set(s, -0.02, q).normalize(); }
    const S = u.hlSunDir?.value, C = u.hlSunColor?.value; if (S) this.pools(this.group.visible && k > 0); if (!S || !this.group.visible) return; this.share.value.set(C.x + C.y + C.z > 0.004 ? 0.72 : 0.3, 0.62); if (this.half) { this.half = false; this.fromSun(1); u.uSunOn.value = 1; } else if (S.dot(this.sun) < 0.99999) { this.sun.copy(S); this.aim(S); this.fromSun(0); this.half = true; u.uSunOn.value = 0; }
  }
  /**
   * The lamps of our lane have only the small lights of the house, four for everything, and the porch needs them: the lane stayed dark while the made streets have a pool under every lamp. While the town is seen
   * they get the same pools as there (one call, evening and night) and leave the small lights alone. Nothing to do as soon as a light map holds their light: then the group has no small light any more.
   */
  pools(show) {
    const small = this.sys.lights?.group?.('ext_street_lamps')?.small ?? NONE; if (!show || !small.length) { if (this.pool?.visible) { this.pool.visible = false; for (const s of small) s.level = 1; } return; }
    if (this.pooled !== small.length) {
      this.pooled = small.length; const at = small.map((s) => s.node.getWorldPosition(new THREE.Vector3())); for (const i of this.data.inst) if (i[0] === 'lamp' && realLand(i[1], i[2]) > -34) at.push({ x: i[1], z: -i[2] });       // the made ones beside the two ends shine onto it as well
      this.lane(at).then((g) => { if (this.gone) { g.dispose(); return; } if (this.pool) { this.pool.geometry.dispose(); this.pool.geometry = g; return; } const o = (this.pool = new THREE.Mesh(g, this.poolMat)); o.name = 'town_pools'; o.matrixAutoUpdate = false; o.raycast = () => {}; o.renderOrder = -1; o.userData = { fx: true }; o.visible = false; this.group.add(o); });
    }
    if (!this.pool) return;
    this.pool.visible = true; for (const s of small) s.level = 0; const u = this.u, d = u.uDaySh.value, k = u.uAirK.value, c = u.hlSunColor.value, up = Math.max(0, u.hlSunDir.value.y) / Math.PI, G = this.gain.value, B = this.bare.value; for (const a of ['x', 'y', 'z']) { B[a] = 1 / Math.max(1e-5, 0.95 * k[a] * Math.max(0, d[0][a] + d[1][a] - d[6][a] - d[8][a]) + c[a] * up); G[a] = u.uLamp.value[a] * B[a]; }
  }
  /** Our lane from curb to lawn as a net of 1 m, each corner with the light it gets from the lamps (the sum of town.mjs: 3.86 m high, square root), only where that is worth a look. */
  async lane(at) {
    const rest = () => new Promise((ok) => this.jobs.push(ok)), E = [-4.5, -3.4, -2.2, -1.2, -0.6, -0.15, -0.13, 0, 0.5, 1, 1.5, 2, 2.8, 3.5, 5, 7, 9.5, 12.5], P = [], A = [], I = [], p = {}, q = {}; for (const r of ROADS.slice(0, 3)) for (const side of [1, -1]) {
      const n = Math.round(r.len), w = E.length, o = P.length / 3; for (let i = 0; i <= n; i++) { if (i % 12 === 0) await rest(); for (const e of E) { pointOn(r, (r.len * i) / n, p, side * (e + 4.5)); groundAt(p.x, p.y, q); let l = 0; for (const a of at) { const h = 3.86, d2 = (a.x - p.x) ** 2 + (a.z + p.y) ** 2; l += h ** 3 / (d2 + h * h) ** 1.5 * Math.min(1, Math.max(0, (34 - Math.sqrt(d2)) / 8)); } P.push(p.x, q.z + 0.006, -p.y); A.push(Math.sqrt(Math.min(1, l))); } }
      for (let i = 0; i < n; i++) for (let j = 0; j + 1 < w; j++) { const a = o + i * w + j, b = a + w; if (E[j] > 3 && Math.max(A[a], A[a + 1], A[b], A[b + 1]) < 0.06) continue; if (side > 0) I.push(a, b, b + 1, a, b + 1, a + 1); else I.push(a, b + 1, b, a, a + 1, b + 1); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(P), 3)); g.setAttribute('aLight', new THREE.BufferAttribute(Float32Array.from(A), 1)); g.setIndex(I); g.computeBoundingSphere(); return g;
  }
  /** The camera of the sun around all of the town. */
  aim(dir) {
    const c = this.sunCam; c.position.set(-60, 0, -57).addScaledVector(dir, 500); c.up.copy(UP); c.lookAt(-60, 0, -57); c.updateMatrixWorld(true); const V = c.matrixWorldInverse; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9; for (let i = 0; i < 8; i++) { _a.set(i & 1 ? 226 : -346, i & 2 ? 12 : -2, i & 4 ? 114 : -224).applyMatrix4(V); x0 = Math.min(x0, _a.x); x1 = Math.max(x1, _a.x); y0 = Math.min(y0, _a.y); y1 = Math.max(y1, _a.y); z0 = Math.min(z0, _a.z); z1 = Math.max(z1, _a.z); }
    c.left = x0; c.right = x1; c.bottom = y0; c.top = y1; c.near = -z1 - 1; c.far = -z0 + 1; c.updateProjectionMatrix(); this.u.uSunM.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(V);
  }
  /** Everything once in its coarse form: first what is whole, one picture later the leaves. */
  fromSun(k) {
    const r = this.sys.renderer, s = this.sunSheets[k], { c, d, i: I, back } = this.L, G = this.data.geos; if (!s.n) { for (let i = 0; i < this.count; i++) { const g = k ? d[i] : c[i]; if (g >= 0) s.put(I[i] | (g << 16), back[i] ? G[g].back : G[g].i, G[g].c); } s.done(); }
    const old = r.getRenderTarget(), auto = r.autoClear; this.sunScene.children = [s.mesh]; r.autoClear = false; r.setRenderTarget(this.sunMap); if (!k) r.clear(true, true, false); try { r.render(this.sunScene, this.sunCam); } finally { r.autoClear = auto; r.setRenderTarget(old); }
  }

  // ---------------------------------------------------------------- for somebody on foot: the ground and what stands there, near the person, one thing a step
  walk(cam) {
    const phys = this.sys.physics, W = phys?.world, R = phys?.R; if (!W || !R || !phys.ground || sysOff(this.sys)) return; if (realLand(cam.x, -cam.z) > 45) return; this.turn = (this.turn ?? 0) + 1;
    let id = -1, best = 14; for (const f of this.data.fields) { if (this.feet.has(f)) continue; const g = this.data.geos[f], d = Math.hypot(g.at[0] - cam.x, g.at[2] - cam.z) - g.r; if (d < best) { best = d; id = f; } } if (id >= 0) { this.feet.set(id, true); this.field(phys, R, this.data.geos[id]); return; }          // the nearest first: somebody gets out of the car right now
    if (this.turn % 6 === 0) this.solids(cam.x, cam.z, 12, (b) => { if (b.body || !b.what) return; b.body = true; const h = (b.y1 - b.y0) / 2, d = b.p ? R.ColliderDesc.cuboid(b.hx, h, b.hy).setRotation({ x: 0, y: Math.sin(b.rot / 2), z: 0, w: Math.cos(b.rot / 2) }) : R.ColliderDesc.cylinder(h, b.r); this.fix(phys, d.setTranslation(b.cx, (b.y0 + b.y1) / 2, b.cz), b.what === 'car' ? 'metal_thin' : b.what === 'pole' ? 'metal' : 'wood', b.what); });
  }
  /**
   * The lawns of our lane have straight boxes to stand on, also where the street bends (x above 62 and below -52): there they lay across the road, up to 55 cm high, and the car stood in front of them.
   * They are put out, and a net of the true ground (town_ground.js) takes their place. Found by shape and matter (blender/assets/outside/lawn.py): until the room itself is there, the finished physics (physics/image.js) calls everything "house". Looked for again when things came or went: the street may have been loaded anew.
   */
  bends() {
    const phys = this.sys.physics, W = phys?.world, R = phys?.R; if (!W || !R || !phys.ground || sysOff(this.sys) || (phys.recs.size === this.counted && this.often % 1800 !== 1)) return; this.counted = phys.recs.size; let west = -1e9, east = 1e9;
    for (const [h, r] of phys.recs) { if (r.kind !== 'static' || r.room !== 'ext_street' || r.mat !== 'food_soft') continue; const c = W.getCollider(h); if (!c || c.shapeType() !== 1 || !c.isEnabled()) continue; const e = c.halfExtents(), x = c.translation().x, w = e.x; if (e.y > 0.12 || Math.abs(c.rotation().w) < 0.99) continue;          /* they lean with the lawn, up to 2 degrees */ if (x - w < -53) west = Math.max(west, x + w); else if (x + w > 63) east = Math.min(east, x - w); else continue; c.setEnabled(false); }
    if (west > -1e9 && !this.netW) { this.netW = true; this.net(phys, R, -150, west); } if (east < 1e9 && !this.netE) { this.netE = true; this.net(phys, R, east, 162); }
  }
  /** Ground of our lane between two stations (metres along it, 0 = where x is 0), 30 m a step: below 400 corners, and never more than 40 m beside the road, so that the car (physics/vehicle.js, Solids, roads) sees that it is ground and no wall. */
  net(phys, R, from, to) {
    const E = [-4.5, -2.4, -0.6, -0.15, -0.13, 0, 1, 2, 3.5, 6, 9, 12, 14.6, 17.6, 22.6, 30, 39], what = (e) => (e < -0.6 ? 0 : e < 0 || (e >= 2 && e < 3.5) ? 1 : 2), p = {}, q = {};
    for (let a = from; a < to - 0.5; a += 30) (this.later ??= []).push(() => {
      const b = Math.min(to, a + 30), n = Math.max(1, Math.round((b - a) / 2)), V = [], X = [[], [], []]; for (const side of [1, -1]) { const o = V.length / 3, w = E.length; for (let i = 0; i <= n; i++) for (const e of E) { centreAt(a + ((b - a) * i) / n - 19.6, p, side * (e + 4.5)); groundAt(p.x, p.y, q); V.push(p.x, q.z, -p.y); }
        for (let i = 0; i < n; i++) for (let j = 0; j + 1 < w; j++) { const k = o + i * w + j, m = k + w, l = X[what(E[j])]; if (side > 0) l.push(k, m, m + 1, k, m + 1, k + 1); else l.push(k, m + 1, m, k, k + 1, m + 1); } }
      ['asphalt', 'concrete', 'grass'].forEach((name, k) => { const at = new Map(), v = [], x = X[k].map((i) => { let j = at.get(i); if (j === undefined) { at.set(i, (j = at.size)); v.push(V[i * 3], V[i * 3 + 1], V[i * 3 + 2]); } return j; }); this.fix(phys, R.ColliderDesc.trimesh(Float32Array.from(v), Uint32Array.from(x)), k === 2 ? 'fabric' : 'stone', name); });
    });
  }
  field(phys, R, g) {
    const P = this.geometry.attributes.aPos.array, I = this.geometry.index.array, by = [new Map(), new Map(), new Map()], V = [[], [], []], X = [[], [], []]; for (let i = g.i; i < g.i + g.c; i += 3) { const L = P[I[i] * 4 + 3], q = L === 3 ? 2 : L === 1 ? 0 : L === 2 ? 1 : -1; if (q < 0) continue; for (let j = 0; j < 3; j++) { const v = I[i + j]; let w = by[q].get(v); if (w === undefined) { by[q].set(v, (w = by[q].size)); for (let c = 0; c < 3; c++) V[q].push((P[v * 4 + c] * g.ext) / TILE + g.at[c]); } X[q].push(w); } }
    // in pieces of less than 400 corners: a larger one is a wall for the car (physics/vehicle.js, Solids.measure), and it stood in front of the ground it was on
    ['asphalt', 'concrete', 'grass'].forEach((n, q) => { for (let i = 0; i < X[q].length;) { const at = new Map(), v = [], x = []; while (i < X[q].length && at.size < 390) for (let j = 0; j < 3; j++, i++) { const w = X[q][i]; let k = at.get(w); if (k === undefined) { at.set(w, (k = at.size)); v.push(V[q][w * 3], V[q][w * 3 + 1], V[q][w * 3 + 2]); } x.push(k); } (this.later ??= []).push(() => this.fix(phys, R.ColliderDesc.trimesh(Float32Array.from(v), Uint32Array.from(x)), q === 2 ? 'fabric' : 'stone', n)); } });
  }
  fix(phys, desc, mat, name) { let n = this.nodes?.[name]; if (!n) { n = new THREE.Object3D(); n.name = `town_${name}`; n.userData = { fx: true }; (this.nodes ??= {})[name] = n; this.group.add(n); } const c = phys.world.createCollider(desc.setCollisionGroups(GROUPS.static).setFriction(0.6), phys.ground); phys.rec(c, { kind: 'static', node: n, mat, body: null, room: null }); (this.fixed ??= []).push(c); }

  dispose() { this.group.removeFromParent(); for (const m of this.movers) { m?.mesh.geometry.dispose(); m?.mesh.material.dispose(); } for (const s of [this.solid, this.leaves, ...(this.sunSheets ?? [])]) s?.dispose(); this.geometry?.dispose(); this.table?.dispose(); this.sunMap?.dispose(); for (const t of Object.values(this.tex ?? {})) t.dispose(); this.gone = true; if (this.pool) { this.pools(false); this.pool.geometry.dispose(); } this.poolMat?.dispose(); }
}
const NONE = [], sysOff = (sys) => asks(sys, 'no', 'townfeet');
const _pv = new THREE.Matrix4(), _f = new THREE.Frustum(), _q = new THREE.Quaternion(), _r = new THREE.Quaternion(), _s = new THREE.Quaternion(), _e = new THREE.Euler(), _p = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _m = new THREE.Matrix4(), _one = new THREE.Vector3(1, 1, 1);
/** Corners of a turned box from above (three axes). rot as in Blender about the vertical axis. */
export function outline(p, x, z, rot, hx, hz) { const c = Math.cos(rot), s = Math.sin(rot); for (let i = 0; i < 4; i++) { const u = i === 1 || i === 2 ? hx : -hx, v = i > 1 ? hz : -hz; p[i * 2] = x + u * c + v * s; p[i * 2 + 1] = z - u * s + v * c; } return p; }
export { edge };

/** The town of this house, or null when it is switched off. */
export function createTown(sys) { if (asks(sys, 'no', 'town')) return null; return new Town(sys); }
