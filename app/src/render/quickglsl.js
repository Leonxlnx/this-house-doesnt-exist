// One short shader for (nearly) everything in the house: the same light as the long one (world/shader.js in glsl.js in three's physical material), without what is only seen close by:
// dust and scratches, sheen, the long highlight of a lamp on brushed metal, two layers of light at a doorway.
// The long ones are 140,000 characters each, there are about 55 of them, and Direct3D needs 1 to 5 seconds of processor time for each. This one is 14,000 characters and there are at
// most ten (mesh, batch, batch with colours, instances, far batch; each with and without a cut-out picture). What differs between materials is a number here and never a text.
//   while a long one is being built its things are drawn with this one (quick.js), so the house opens at once and never stops for a shader
//   low and medium keep it for all plain materials: fewer pictures, fewer numbers, fewer changes of shader per frame
// Names: q... is ours, uHs/uLm/uSh are those of world/shader.js, hl those of glsl.js. Written against three r188.
import { GLSL_OCT, GLSL_NOISE, GLSL_SUN, PROBE_SLOTS } from './glsl.js';

export const LAMPS = 6;              // small lamps: four points and two spots (world/light.js)

/**
 * Defines: Q_CUT the picture has an alpha (leaves, lace), Q_FAR many materials in one batch (world/distant.js).
 * A single mesh, a batch and a batch with a table of colours share ONE program: qKind says which of them is being drawn (0, 1, 2). Direct3D builds the long half of a program, the one for points, anew for every program,
 * also when only the short half for corners differs. What a mesh has no tables for gets empty ones (quick.js, EMPTY). Instances (qKind 3) have a program of their own.
 */
export const QUICK_VERTEX = /* glsl */`
#include <batching_pars_vertex>
uniform int qKind;
#ifndef USE_UV1
  attribute vec2 uv1;
#endif
uniform mat3 qUv;
varying vec2 vQu, vQl;
varying vec3 vQw, vQn, vQv;
flat varying vec4 vQc;                      // colour of the member, w: 1 = the next one counts
flat varying vec3 vQk;                      // its roughness for texture 0 and 1, its metal
#ifdef Q_FAR
  uniform highp sampler2D uHsFarTab;
  flat varying vec4 vHsFar, vHsFarK;
  flat varying float vHsFarA;
  varying vec2 vQun, vQuo;
#endif
#ifdef USE_BATCHING_COLOR
  uniform float qKin;
  vec3 qUnpack( float k ) { k = floor( k + 0.5 ); return vec3( floor( k / 65536.0 ), mod( floor( k / 256.0 ), 256.0 ), mod( k, 256.0 ) ) / 255.0; }
#endif
void main() {
  vec3 transformed = position, qN = normal;
  vQc = vec4( 1.0, 1.0, 1.0, 0.0 ); vQk = vec3( 1.0 ); vQl = uv1;
  #ifdef USE_BATCHING
    float qId = 0.0; mat4 batchingMatrix = mat4( 1.0 );
    if ( qKind > 0 ) { qId = getIndirectIndex( gl_DrawID ); batchingMatrix = getBatchingMatrix( qId ); }
    mat3 qB = mat3( batchingMatrix ); qN = qB * ( qN / vec3( dot( qB[ 0 ], qB[ 0 ] ), dot( qB[ 1 ], qB[ 1 ] ), dot( qB[ 2 ], qB[ 2 ] ) ) );
  #endif
  #ifdef USE_INSTANCING
    mat3 qB = mat3( instanceMatrix ); qN = qB * ( qN / vec3( dot( qB[ 0 ], qB[ 0 ] ), dot( qB[ 1 ], qB[ 1 ] ), dot( qB[ 2 ], qB[ 2 ] ) ) );
  #endif
  #ifdef Q_FAR
    int qRow = int( getBatchingColor( qId ).r + 0.5 );
    vec4 qF0 = texelFetch( uHsFarTab, ivec2( 0, qRow ), 0 ), qF3 = texelFetch( uHsFarTab, ivec2( 3, qRow ), 0 ), qF4 = texelFetch( uHsFarTab, ivec2( 4, qRow ), 0 );
    vHsFar = texelFetch( uHsFarTab, ivec2( 1, qRow ), 0 ); vHsFarK = texelFetch( uHsFarTab, ivec2( 2, qRow ), 0 ); vHsFarA = qF4.z;
    vQu = uv * qF3.xy; vQun = uv * qF3.zw; vQuo = uv * qF4.xy; vQc = vec4( qF0.rgb, 1.0 ); vQk = qUnpack( qF0.a );
  #else
    vQu = ( qUv * vec3( uv, 1.0 ) ).xy;
    #ifdef USE_BATCHING_COLOR
      if ( qKind > 1 ) { vec4 qC = getBatchingColor( qId ); vQc = vec4( qC.rgb, qKin ); if ( qKin > 0.5 ) vQk = qUnpack( qC.a ); }
    #endif
  #endif
  #include <project_vertex>
  vec4 qP = vec4( transformed, 1.0 );
  #ifdef USE_BATCHING
    qP = batchingMatrix * qP;
  #endif
  #ifdef USE_INSTANCING
    qP = instanceMatrix * qP;
  #endif
  vQw = ( modelMatrix * qP ).xyz; vQn = normalMatrix * qN; vQv = - mvPosition.xyz;
}
`;

/** Nothing but the depth of the same corners (quick.js, lay). Three outputs, because the main pass has three pictures. */
export const DEPTH_VERTEX = /* glsl */`
#include <batching_pars_vertex>
uniform int qKind;
void main() {
  vec3 transformed = position;
  #ifdef USE_BATCHING
    mat4 batchingMatrix = mat4( 1.0 ); if ( qKind > 0 ) batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID ) );
  #endif
  #include <project_vertex>
}
`;
export const DEPTH_FRAGMENT = 'layout(location = 1) out highp vec4 hlOut1; layout(location = 2) out highp vec4 hlOut2; void main() { gl_FragColor = hlOut1 = hlOut2 = vec4( 0.0 ); }';

const PARS = /* glsl */`
layout(location = 1) out highp vec4 hlOut1;
layout(location = 2) out highp vec4 hlOut2;
varying vec2 vQu, vQl;
varying vec3 vQw, vQn, vQv;
flat varying vec4 vQc;
flat varying vec3 vQk;
uniform vec4 qTint;                       // colour, metal
uniform vec4 uHsOrm;                      // roughness for texture 0 and 1, 1 = metal comes from the texture, strength of the occlusion of the material
uniform vec4 qGlow;                       // light of its own, 1 = with a picture
uniform vec4 qMore;                       // strength of the relief | clear coat, its roughness | share of the light that comes through from behind
uniform vec4 qPlace;                      // 0 light map, 1 probes, 2 sky | 1 = resting (its light is baked) | cut-out: alpha from which it is there | reflectance of a surface that is no metal
#ifdef Q_FAR
  uniform highp sampler2DArray uHsFarCol, uHsFarNrm, uHsFarOrm;
  flat varying vec4 vHsFar, vHsFarK;
  flat varying float vHsFarA;
  varying vec2 vQun, vQuo;
#else
  uniform sampler2D qMap, qNrm, qOrm, qEmi;
#endif
uniform sampler2D uLmSky;
uniform highp sampler2DArray uLmGrp;
uniform vec3 uLmSkyK;
uniform vec4 uLmLv;
uniform vec2 uLmLin;
uniform float uHsMix, qGate, qBrush;             // qBrush: brushed metal, 0..1 as hlAniso
uniform highp sampler3D uShTex, uShTexB;
uniform vec3 uShO, uShI, uShN, uShOB, uShIB, uShNB;
uniform vec4 uShPlane;
uniform vec3 uSkySh[ 9 ];
uniform float hlMode;
uniform vec4 hlRes;
uniform ivec4 hlTaps;                     // w: how much sharper pictures are read than this size of the drawing asks for, 1/32 of a size (index.js, buffers)
uniform ivec2 hlLamps;
uniform vec4 qLampP[ ${LAMPS} ];          // place, how far it reaches (0 = the end of the list)
uniform vec4 qLampC[ ${LAMPS} ];          // light, cosine of the outer edge of a spot (-2 = shines everywhere)
uniform vec4 qLampD[ ${LAMPS} ];          // direction of a spot, cosine of its inner edge
#define saturate( a ) clamp( a, 0.0, 1.0 )
${GLSL_NOISE}
${GLSL_OCT}
${GLSL_SUN}
uniform highp sampler2DArray hlProbes;
uniform vec2 hlProbeInfo;
uniform vec4 hlPrMin[ ${PROBE_SLOTS} ], hlPrMax[ ${PROBE_SLOTS} ], hlPrBMin[ ${PROBE_SLOTS} ], hlPrBMax[ ${PROBE_SLOTS} ], hlPrPos[ ${PROBE_SLOTS} ];
uniform ivec2 hlPrN;
uniform vec4 hlPrExt;
float qLum( vec3 c ) { return dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); }
vec3 qRoom( float layer, vec3 d, float l ) { float s = hlProbeInfo.x * exp2( - l ); return textureLod( hlProbes, vec3( ( hlOctEnc( d ) * ( s - 2.0 ) + 1.0 ) / s, layer ), l ).rgb; }
vec3 qVolume( highp sampler3D t, vec3 o, vec3 inv, vec3 cnt, vec3 w, vec3 n ) {
  vec3 g = clamp( ( w - o ) * inv, vec3( 0.0 ), cnt - 1.0 ) + 0.5;
  vec2 uv = g.xy / cnt.xy; float z = g.z / ( cnt.z * 7.0 ); const float S = 1.0 / 7.0;
  vec4 n1 = vec4( n, 1.0 ), q = vec4( n.x * n.y, n.y * n.z, 3.0 * n.z * n.z - 1.0, n.x * n.z );
  return max( vec3( 0.0 ), vec3( dot( textureLod( t, vec3( uv, z ), 0.0 ), n1 ), dot( textureLod( t, vec3( uv, z + S ), 0.0 ), n1 ), dot( textureLod( t, vec3( uv, z + S * 2.0 ), 0.0 ), n1 ) )
    + vec3( dot( textureLod( t, vec3( uv, z + S * 3.0 ), 0.0 ), q ), dot( textureLod( t, vec3( uv, z + S * 4.0 ), 0.0 ), q ), dot( textureLod( t, vec3( uv, z + S * 5.0 ), 0.0 ), q ) )
    + textureLod( t, vec3( uv, z + S * 6.0 ), 0.0 ).rgb * ( n.x * n.x - n.y * n.y ) );
}
/** Light of the room at a point. In a doorway of this room and the next one, by chance per pixel and picture. */
vec3 qProbe( vec3 w, vec3 n, float by ) {
  if ( qPlace.x > 1.5 ) return max( vec3( 0.0 ), uSkySh[ 0 ] + uSkySh[ 1 ] * n.y + uSkySh[ 2 ] * n.z + uSkySh[ 3 ] * n.x + uSkySh[ 4 ] * ( n.x * n.y ) + uSkySh[ 5 ] * ( n.y * n.z ) + uSkySh[ 6 ] * ( 3.0 * n.z * n.z - 1.0 ) + uSkySh[ 7 ] * ( n.x * n.z ) + uSkySh[ 8 ] * ( n.x * n.x - n.y * n.y ) );
  if ( smoothstep( -1.0, 1.0, dot( uShPlane.xyz, w + n * 0.14 ) + uShPlane.w ) > by ) return qVolume( uShTexB, uShOB, uShIB, uShNB, w + n * 0.06, n );
  return qVolume( uShTex, uShO, uShI, uShN, w + n * 0.06, n );
}
/** Highlight of a lamp or the sun: visibility times distribution (GGX), without its colour. */
float qShine( float a, vec3 n, vec3 v, vec3 l, float nl, float nv ) {
  vec3 h = normalize( l + v ); float nh = saturate( dot( n, h ) ), a2 = a * a, d = nh * nh * ( a2 - 1.0 ) + 1.0;
  return 0.5 / max( nl * sqrt( a2 + ( 1.0 - a2 ) * nv * nv ) + nv * sqrt( a2 + ( 1.0 - a2 ) * nl * nl ), 1e-5 ) * a2 / ( 3.14159265 * d * d );
}
`;

const MAIN = /* glsl */`
uniform vec2 qKeep;                       // 1 = brushed metal or a screen: the rays of ssr.js leave its reflection alone | 1 = a flat screen (television)
uniform vec3 hlGlow;                      // lamp shade (glsl.js, HL_GLOW), z 0 = none
uniform float uHeld, uIndoors;            // outside.js, as for the panes below
uniform vec2 uOut;
void main() {
  // ---- the surface. Drawn at two thirds of the canvas and put together from many pictures, each a little to the side: the detail of the canvas has to be in the pictures that are read
  float lod = hlMode < 0.5 ? float( hlTaps.w ) * - 0.03125 : 0.0;
  #ifdef Q_FAR
    vec4 col = texture( uHsFarCol, vec3( vQu, vHsFar.x ), lod ); vec3 orm = texture( uHsFarOrm, vec3( vQuo, vHsFar.z ), lod ).rgb; col.a += vHsFarA;
  #else
    vec4 col = texture( qMap, vQu, lod ); vec3 orm = texture( qOrm, vQu, lod ).rgb;
  #endif
  float by = fract( hlIGN( gl_FragCoord.xy + 17.3 ) + hlFrame.z );
  #ifdef Q_CUT
  {
    float a = ( col.a - qPlace.z ) / max( fwidth( col.a ), 1e-3 ) + 0.5;
    if ( a < ( hlMode < 0.5 ? 0.02 + 0.96 * by : 0.5 ) ) discard;
  }
  #endif
  float side = gl_FrontFacing ? 1.0 : - 1.0, metal, rough, occ;
  vec3 ng = normalize( vQn ), nv0 = ng * side, base;
  #ifdef Q_FAR
    base = col.rgb * vQc.rgb; rough = mix( vQk.x, vQk.y, orm.g ); metal = vQk.z * mix( 1.0, orm.b, vHsFarK.z ); occ = mix( 1.0, orm.r, vHsFarK.y );
    vec2 bump = texture( uHsFarNrm, vec3( vQun, vHsFar.y ), lod * 0.6 ).xy * 2.0 - 1.0, st = vQun; float deep = vHsFarK.x;
  #else
    base = col.rgb * qTint.rgb * vQc.rgb; vec2 r2 = vQc.w > 0.5 ? vQk.xy : uHsOrm.xy;
    rough = mix( r2.x, r2.y, orm.g ); metal = ( vQc.w > 0.5 ? vQk.z : qTint.w ) * mix( 1.0, orm.b, uHsOrm.z ); occ = mix( 1.0, orm.r, uHsOrm.w );
    vec2 bump = texture( qNrm, vQu, lod * 0.6 ).xy * 2.0 - 1.0, st = vQu; float deep = qMore.x;
  #endif
  bump -= clamp( bump, - 0.0085, 0.0085 );      // one step of 8 bits is flat (glsl.js, FLAT)
  // relief: the frame of the picture from its derivatives, as three.js does it
  vec3 n = nv0, along = vec3( 0.0 );
  {
    vec3 q0 = dFdx( - vQv ), q1 = dFdy( - vQv ); vec2 s0 = dFdx( st ), s1 = dFdy( st );
    vec3 p1 = cross( q1, ng ), p0 = cross( ng, q0 ), T = p1 * s0.x + p0 * s1.x, B = p1 * s0.y + p0 * s1.y;
    float d = max( dot( T, T ), dot( B, B ) ), up = sqrt( max( 1.0 - dot( bump, bump ), 0.0 ) ); bump *= deep;
    if ( d > 0.0 ) along = T * inversesqrt( d );
    if ( d > 0.0 && deep != 0.0 ) n = normalize( ( T * bump.x - B * bump.y ) * ( inversesqrt( d ) * side ) + nv0 * up );
    vec3 dn = max( abs( dFdx( ng ) ), abs( dFdy( ng ) ) ); float turn = max( max( dn.x, dn.y ), dn.z ), flatten = 0.0;
    // the joints of floor boards and tiles (2 mm, their edges tilted by up to 42 degrees): narrower than a pixel they broke the sheen of the floor into black dashes. The normal turns too far within one pixel there: mirror as the board does
    if ( side > 0.0 ) flatten = smoothstep( 0.12, 0.45, turn ) * smoothstep( 0.6, 0.72, dot( ng, viewMatrix[ 1 ].xyz ) );
    n = normalize( mix( n, viewMatrix[ 1 ].xyz, flatten ) ); nv0 = normalize( mix( nv0, viewMatrix[ 1 ].xyz, flatten ) );
    rough = min( max( rough, 0.0525 ) + turn * ( 1.0 - flatten ), 1.0 );
  }
  vec3 V = normalize( vQv ), Vw = V * mat3( viewMatrix ), N = n * mat3( viewMatrix ), Ng = nv0 * mat3( viewMatrix );
  float nv = saturate( dot( n, V ) );
  // ---- how much it mirrors (fit of the table that three.js reads)
  vec4 t4 = rough * vec4( - 1.0, - 0.0275, - 0.572, 0.022 ) + vec4( 1.0, 0.0425, 1.04, - 0.04 );
  vec2 ab = vec2( - 1.04, 1.04 ) * ( min( t4.x * t4.x, exp2( - 9.28 * nv ) ) * t4.x + t4.y ) + t4.zw;
  float ess = max( ab.x + ab.y, 1e-3 ), f0 = qPlace.w;
  vec3 F0 = mix( vec3( f0 ), base, metal ), more = 1.0 + F0 * ( 1.0 / ess - 1.0 ), mirror = ( F0 * ab.x + ab.y ) * more;
  vec3 diff = base * ( ( 1.0 - metal ) * ( 1.0 - ( f0 * ab.x + ab.y ) * ( 1.0 + f0 * ( 1.0 / ess - 1.0 ) ) ) );

  // ---- light that comes from everywhere
  vec3 irr = vec3( 0.0 ); float k = qPlace.x > 0.5 ? 1.0 : uHsMix;
  if ( qGate > 0.5 ) k = max( k, smoothstep( - 1.0, 1.0, dot( uShPlane.xyz, vQw + Ng * 0.14 ) + uShPlane.w ) );
  if ( k < 0.999 ) {
    vec3 t = textureLod( uLmSky, vQl, 0.0 ).rgb; irr = mix( t * t, t, uLmLin.x ) * uLmSkyK;
    for ( int i = 0; i < 4; i ++ ) { float lv = uLmLv[ i ]; if ( lv > 0.0 ) { t = textureLod( uLmGrp, vec3( vQl, float( i ) ), 0.0 ).rgb; irr += mix( t * t, t, uLmLin.y ) * lv; } }
  }
  if ( k > 0.001 ) irr = mix( irr, qProbe( vQw, N, by ), k );
  if ( qMore.w > 0.0 ) irr = mix( irr, qProbe( vQw, - N, by ), qMore.w );

  // ---- the room mirrored in it, in a doorway both
  float layer = qPick( by );
  vec3 amb = qBlank ? irr : qRoom( layer, N, hlProbeInfo.y );
  if ( ! qBlank && qPlace.x < 0.5 && dot( bump, bump ) > 1e-4 ) irr *= clamp( qLum( amb ) / max( qLum( qRoom( layer, Ng, hlProbeInfo.y ) ), 1e-4 ), 0.55, 1.6 );      // light maps know no direction
  if ( qNext >= 0 && ! qBlank ) amb = mix( amb, qRoom( hlPrMin[ qNext ].w, N, hlProbeInfo.y ), qShare );
  float dim = sqrt( saturate( qLum( irr ) / max( qLum( amb ), 1e-4 ) ) );
  vec3 Nm = N, nm = n; if ( qPlace.y > 0.5 ) { float calm = 0.75 * smoothstep( 0.2, 0.35, rough ) * smoothstep( 0.5, 1.8, vQv.z ); Nm = normalize( mix( N, Ng, calm ) ); nm = normalize( mix( n, nv0, 1.25 * calm ) ); }      // satin things at rest mirror nearly flat from a few steps away (glsl.js, hlCalm)
  vec3 R = normalize( mix( reflect( - Vw, Nm ), Nm, rough * rough * rough * rough ) ); float hz = saturate( 1.0 + dot( R, Ng ) );
  float rg = rough * sqrt( sqrt( clamp( nv, 0.06, 1.0 ) ) );
  vec3 seen = vec3( 0.0 ); along -= n * dot( n, along );
  if ( qBrush > 0.0 && ! qBlank && dot( along, along ) > 1e-6 ) {
    // fine lines spread the light across them: looks side by side (glsl.js, HL_BRUSHED), or steel mirrors the one dark thing in front of it
    vec3 Tw = normalize( along ) * mat3( viewMatrix ); float as = sqrt( 1.0 - 0.9 * qBrush ), wide = min( rough * rough / as, 1.0 ), thin = rough * rough * as;
    for ( int i = 0; i < 6; i ++ ) {
      float u = ( ( float( i ) + by ) / 3.0 - 1.0 ) * 0.93, w = 1.0 - u * u; vec3 r = reflect( - Vw, normalize( N + Tw * ( wide * u / sqrt( w ) ) ) ); float h = saturate( 1.0 + dot( r, Ng ) );
      seen += qMirror( layer, r, rg / rough * sqrt( clamp( 0.124 * wide / ( w * sqrt( w ) ), thin, wide ) ) ) * ( h * h / 6.0 );
    }
  } else {
    seen = qBlank ? irr : qMirror( layer, R, rg );
    if ( qNext >= 0 && ! qBlank ) { int first = qSlot; qSlot = qNext; seen = mix( seen, qMirror( hlPrMin[ qNext ].w, R, rg ), qShare ); qSlot = first; }
    seen *= hz * hz;
  }
  seen *= mix( 1.0, dim, smoothstep( 0.04, 0.65, rough ) * 0.92 );
  // a television that is off: a window in it would be a glowing block, brighter than the garden in the window itself (glsl.js, hlHeldRoom)
  if ( qKeep.y > 0.5 && hlMode < 0.5 && uIndoors >= 0.004 && uHeld <= 0.99 ) seen *= mix( 1.0, pow( max( qLum( seen ) / ( 0.2 * uOut.x ), 1.0 ), - 0.78 ), uIndoors * smoothstep( 0.0006, 0.005, uOut.x ) * smoothstep( 0.95, 0.35, uHeld ) );
  vec3 spec = seen * mirror;

  // ---- sun and small lamps
  vec3 sun = vec3( 0.0 ); float a = rough * rough;
  if ( hlSunColor.g > 0.0 ) {
    float nl = dot( N, hlSunDir ); bool front = nl > 0.0 && dot( Ng, hlSunDir ) > 0.0;
    if ( front || qMore.w > 0.0 ) {
      float vis = hlSunShadow( vQw, Ng );
      if ( vis > 0.0 ) {
        if ( front ) sun = hlSunColor * ( vis * nl ) * ( diff * 0.31831 * ( 1.0 - qMore.w ) + min( F0 * ( qShine( a, N, Vw, hlSunDir, nl, nv ) * mix( 1.0, 0.12, smoothstep( 0.25, 0.45, rough ) * ( 1.0 - metal ) ) ), vec3( 25.0 ) ) );
        else sun = hlSunColor * ( vis * - nl * qMore.w * 0.31831 ) * diff;
      }
    }
  }
  for ( int i = 0; i < hlLamps.x + hlLamps.y; i ++ ) {
    if ( i >= ${LAMPS} || qLampP[ i ].w <= 0.0 ) break;
    vec3 L = qLampP[ i ].xyz - vQw; float d2 = dot( L, L ), far = qLampP[ i ].w, d = sqrt( d2 ); if ( d >= far ) continue;
    L /= d; float nl = dot( N, L ); if ( nl <= 0.0 ) continue;
    float e = d2 / ( far * far ), cut = 1.0 - e * e; e = cut * cut / max( d2, 0.01 );
    if ( qLampC[ i ].w > - 1.5 ) e *= smoothstep( qLampC[ i ].w, qLampD[ i ].w, dot( - L, qLampD[ i ].xyz ) );
    sun += qLampC[ i ].rgb * ( e * nl ) * ( diff * 0.31831 + F0 * qShine( a, N, Vw, L, nl, nv ) );
  }

  // ---- what covers itself, a clear coat, light of its own
  vec3 A = 2.0404 * diff - 0.3324, Bb = - 4.7951 * diff + 0.6417, C = 2.7552 * diff + 0.6903;
  vec3 soft = irr * diff * max( vec3( occ ), ( ( occ * A + Bb ) * occ + C ) * occ );
  float so = saturate( pow( nv + occ, exp2( - 16.0 * rough - 1.0 ) ) - 1.0 + occ );      // a mirror loses little of its light in its own corners, a bright metal gives part of it back (shader.js, AO)
  A = 2.0404 * F0 - 0.3324; Bb = - 4.7951 * F0 + 0.6417; C = 2.7552 * F0 + 0.6903;
  spec *= max( vec3( so ), ( ( so * A + Bb ) * so + C ) * so );
  if ( qMore.y > 0.0 ) {
    float cv = saturate( dot( nv0, V ) ), x = 1.0 - cv, f = ( 0.04 + 0.96 * x * x * x * x * x ) * qMore.y; vec3 Rc = reflect( - Vw, Ng );
    soft *= 1.0 - f; sun *= 1.0 - f; spec = spec * ( 1.0 - f ) + ( qBlank ? irr : qMirror( layer, Rc, qMore.z ) ) * ( f * saturate( pow( cv + occ, exp2( - 16.0 * qMore.z - 1.0 ) ) - 1.0 + occ ) );
  }
  vec3 own = qGlow.rgb;
  #ifndef Q_FAR
    if ( qGlow.w > 0.5 ) own *= texture( qEmi, vQu, lod ).rgb;
    if ( hlGlow.z > 0.0 ) {      // the linen of a lamp shade: brightest where the bulb stands behind it, its threads against the light (glsl.js, HL_GLOW and hlWeave, the same numbers)
      float up = ( 1.0 - vQu.y ) * hlGlow.z - hlGlow.x, wide = hlGlow.y * hlGlow.y, g = wide / ( wide + up * up );
      own *= 1.1 * ( 0.5 + 0.5 * g * sqrt( g ) ) * clamp( pow( qLum( col.rgb ) / max( qLum( textureLod( qMap, vQu, 12.0 ).rgb ), 1e-3 ), 3.0 ), 0.5, 1.6 );
    }
    if ( qKeep.y > 0.5 ) own *= mix( 0.35, 1.0, smoothstep( 0.25, 1.0, nv ) );      // a television seen from the side is darker
  #endif

  // ---- the three pictures of the main pass (glsl.js, OUTPUT)
  vec3 total = clamp( soft + spec + sun + own, 0.0, 2000.0 );
  if ( hlMode < 0.5 ) {
    soft = min( max( soft, vec3( 0.0 ) ), total );
    gl_FragColor = vec4( total - soft, qBrush > 0.0 || qKeep.x > 0.5 ? - max( qLum( spec ), 1e-5 ) : qLum( spec ) );      // below zero: ssr.js and ao.js leave this reflection as it is (glsl.js, HL_KEEP). Without it brushed steel went black: rays find a round lobe
    hlOut1 = vec4( soft, vQv.z );
    vec3 o = nm / ( abs( nm.x ) + abs( nm.y ) + abs( nm.z ) ); vec2 e = o.z >= 0.0 ? o.xy : ( 1.0 - abs( o.yx ) ) * vec2( o.x >= 0.0 ? 1.0 : - 1.0, o.y >= 0.0 ? 1.0 : - 1.0 );
    float flag = qPlace.y > 0.5 && uHsMix <= 0.5 ? 0.0 : 128.0;
    hlOut2 = vec4( e * 0.5 + 0.5, rough, ( flag + floor( saturate( qLum( F0 * ab.x + ab.y ) ) * 127.0 + 0.5 ) ) / 255.0 );
  } else { gl_FragColor = vec4( total, 1.0 ); hlOut1 = hlOut2 = vec4( 0.0 ); }
}
`;

/** Which room is mirrored here: the one the point lies in, in a doorway the second one too, or by chance the open air. */
const ROOM = /* glsl */`
int qSlot = -1, qNext = -1; float qShare = 0.0;      // qNext: the second room in a doorway and its share. Both are read there: by chance per pixel the edge of a bright sheen became a weave
bool qBlank = false;          // blank: this room has not been photographed yet, then the light that falls on the thing takes the place of its picture
float qPick( float by ) {
  vec3 p = vQw + normalize( vQn ) * mat3( viewMatrix ) * ( gl_FrontFacing ? 0.12 : -0.12 ); float w0 = 0.0, w1 = 0.0, near_ = 1e5; int i0 = -1, i1 = -1;
  for ( int i = 0; i < hlPrN.x; i ++ ) {
    if ( hlPrMax[ i ].w < 0.5 ) continue;
    vec3 a = hlPrMin[ i ].xyz - p, b = p - hlPrMax[ i ].xyz; float d = max( max( max( a.x, b.x ), max( a.y, b.y ) ), max( a.z, b.z ) ), w = clamp( 0.5 - d * 2.0, 0.0, 1.0 ); near_ = min( near_, d );
    if ( w > w0 ) { w1 = w0; i1 = i0; w0 = w; i0 = i; } else if ( w > w1 ) { w1 = w; i1 = i; }
  }
  if ( by < clamp( 1.0 - 4.0 * near_, 0.0, 1.0 ) ) { qSlot = i0; if ( w1 > 0.01 * w0 && hlPrMax[ i1 ].w > 1.5 ) { qNext = i1; qShare = w1 / ( w0 + w1 ); } }
  if ( qSlot >= 0 ) qBlank = hlPrMax[ qSlot ].w < 1.5;
  return qSlot >= 0 ? hlPrMin[ qSlot ].w : vQw.z < hlPrExt.z ? hlPrExt.y : hlPrExt.x;
}
vec3 qMirror( float layer, vec3 R, float rough ) {
  vec3 d = R; float rr = rough;
  if ( qSlot < 0 && rough < 0.3 && max( abs( vQw.x - 9.0 ) - 16.0, abs( vQw.z + 6.0 ) - 28.0 ) > 0.0 ) layer = 0.0;
  if ( qSlot >= 0 ) if ( hlPrBMin[ qSlot ].w >= 0.5 ) {
    vec3 s = vec3( R.x < 0.0 ? -1.0 : 1.0, R.y < 0.0 ? -1.0 : 1.0, R.z < 0.0 ? -1.0 : 1.0 ), inv = s / max( abs( R ), vec3( 1e-5 ) ), m = max( ( hlPrBMax[ qSlot ].xyz - vQw ) * inv, ( hlPrBMin[ qSlot ].xyz - vQw ) * inv );
    float t = max( min( min( m.x, m.y ), m.z ), 0.0 ); vec3 h = vQw + R * t - hlPrPos[ qSlot ].xyz; float dc = max( length( h ), 1e-3 );
    rr = mix( min( rough * t / dc, rough ), rough, rough ); d = normalize( mix( h / dc, R, rough * rough ) );
  }
  float lod = hlProbeInfo.y * clamp( rr * ( 2.0 - rr ), 0.0, 1.0 ), l0 = floor( lod ), f = lod - l0;
  vec3 c = qRoom( layer, d, l0 ); return f > 0.004 ? mix( c, qRoom( layer, d, l0 + 1.0 ), f ) : c;
}
`;

export const QUICK_FRAGMENT = `${PARS}${ROOM}${MAIN}`;

// ---------------------------------------------------------------- what one sees through
/** It writes one picture. A change above that takes these places away is told at once: the text would not be built. */
const only = (text) => {
  const cut = (a, b, by) => { const i = text.indexOf(a), k = i < 0 ? -1 : text.indexOf(b, i); if (k < 0) throw new Error(`quickglsl: "${a}" is gone`); text = text.slice(0, i) + by + text.slice(k + b.length); };
  cut('layout(location = 1)', 'hlOut2;', ''); return { get text() { return text; }, cut };
};
const NEEDED = /* glsl */`
uniform vec4 qPane;                       // 0 a sheet, 1 solid glass that bends what stands behind it, 2 water | what it mirrors from straight ahead | share of a print that covers
`;
/** Prints, stains, dust on other things: the short shader as it is, with one output and how much of it covers. */
export const PRINT_FRAGMENT = (() => {
  const t = only(QUICK_FRAGMENT); t.cut('if ( hlMode < 0.5 ) {\n    soft = min(', 'hlOut1 = hlOut2 = vec4( 0.0 ); }', 'gl_FragColor = vec4( total, clamp( col.a * qPane.z, 0.0, 1.0 ) );'); return NEEDED + t.text;
})();
/**
 * Window panes, bottles, drinking glasses, water: the same picture as the long shader (glsl.js, HL_GLASS), whose text three.js makes from 140,000 characters and which exists seven to twelve times. Here all of
 * them have one. Left out: grease and lime on the glass (wear.js). The shadow is only asked for where the sun would really glint: before, every window asked twelve times a point for nothing.
 */
export const PANE_FRAGMENT = `${NEEDED}${only(PARS).text}${ROOM}` + /* glsl */`
uniform sampler2D hlSceneTex;             // the picture without transparent things
uniform float uHeld, uIndoors;            // outside.js: the garden behind a window is held back to this share, 1 = not at all
uniform vec2 uOut;
/** Panes are not flat (glsl.js, hlBow). */
vec3 gBow( vec3 w ) {
  return 0.006 * vec3( sin( 5.3 * w.x + 0.8 * w.y + 1.1 ), sin( 4.6 * w.y + 0.9 * ( w.x - w.z ) + 4.0 ), sin( 5.0 * w.z + 0.7 * w.y + 2.3 ) ) + vec3( 0.0, 0.0011 * sin( 21.0 * w.y + 1.9 * ( w.x + w.z ) ), 0.0 );
}
/** Share of the reflection that is left on a pane (glsl.js, hlHeld: the same numbers). */
float gHeld( vec3 behind, vec3 c ) {
  if ( hlMode > 0.5 || uIndoors < 0.004 || uHeld > 0.99 ) return 1.0;
  float c0 = qLum( c ), held = uHeld * pow( max( c0 / uOut.x, 1.0 ), - uOut.y ), faint = mix( 0.16, 1.0, smoothstep( 0.35, 0.95, uHeld ) ); bool garden = true;
  for ( int i = 0; i < hlPrN.x; i ++ ) if ( hlPrMax[ i ].w > 0.5 && all( greaterThan( behind, hlPrMin[ i ].xyz ) ) && all( lessThan( behind, hlPrMax[ i ].xyz ) ) ) { garden = false; break; }
  held = garden ? held * faint : mix( 1.0, max( held * 0.65 * faint, min( 0.3 * uOut.x / max( c0, 1e-6 ), 1.0 ) ), uIndoors );
  return mix( 1.0, held, smoothstep( 0.0006, 0.005, uOut.x ) );
}
/** What it mirrors: the room, both rooms in a doorway, or the open air when the pane hangs in an opening and R leads out of it. */
vec3 gSeen( vec3 R, vec3 N, float rough, float by ) {
  float layer = qPick( by );
  if ( qSlot >= 0 && hlPrBMin[ qSlot ].w > 0.5 && dot( vQw - clamp( vQw, hlPrBMin[ qSlot ].xyz, hlPrBMax[ qSlot ].xyz ), R ) > 0.004 + 0.036 * by ) { qSlot = qNext = -1; qBlank = false; layer = vQw.z < hlPrExt.z ? hlPrExt.y : hlPrExt.x; }
  if ( qBlank ) return qProbe( vQw, N, by );
  vec3 c = qMirror( layer, R, rough );
  if ( qNext >= 0 ) { qSlot = qNext; c = mix( c, qMirror( hlPrMin[ qNext ].w, R, rough ), qShare ); }
  return c;
}
void main() {
  float lod = hlMode < 0.5 ? float( hlTaps.w ) * - 0.03125 : 0.0, by = fract( hlIGN( gl_FragCoord.xy + 17.3 ) + hlFrame.z ), side = gl_FrontFacing ? 1.0 : - 1.0;
  vec3 tint = texture( qMap, vQu, lod ).rgb * qTint.rgb * vQc.rgb; vec2 r2 = vQc.w > 0.5 ? vQk.xy : uHsOrm.xy; float rough = mix( r2.x, r2.y, texture( qOrm, vQu, lod ).g );
  vec3 ng = normalize( vQn ), nv0 = ng * side, n = nv0;
  {
    vec2 bump = texture( qNrm, vQu, lod * 0.6 ).xy * 2.0 - 1.0; bump -= clamp( bump, - 0.0085, 0.0085 ); vec3 dn = max( abs( dFdx( ng ) ), abs( dFdy( ng ) ) );
    vec3 q0 = dFdx( - vQv ), q1 = dFdy( - vQv ); vec2 s0 = dFdx( vQu ), s1 = dFdy( vQu ); vec3 p1 = cross( q1, ng ), p0 = cross( ng, q0 ), T = p1 * s0.x + p0 * s1.x, B = p1 * s0.y + p0 * s1.y; float d = max( dot( T, T ), dot( B, B ) );
    if ( d > 0.0 && dot( bump, bump ) > 0.0 ) { float up = sqrt( max( 1.0 - dot( bump, bump ), 0.0 ) ); bump *= qMore.x; n = normalize( ( T * bump.x - B * bump.y ) * ( inversesqrt( d ) * side ) + nv0 * up ); }
    rough = min( max( rough, 0.0525 ) + max( max( dn.x, dn.y ), dn.z ), 1.0 );
  }
  vec3 V = normalize( vQv ), Vw = V * mat3( viewMatrix ), Ng = nv0 * mat3( viewMatrix ), Nw = n * mat3( viewMatrix ), N = faceforward( Nw, - Vw, Nw );      // rounded edges: the smooth normal may look away from the eye
  if ( qPane.x < 0.5 ) N = normalize( N + gBow( vQw ) );
  vec3 gn = faceforward( n, - V, n ); float nv = saturate( dot( gn, V ) ), x = 1.0 - nv, x2 = x * x, F = qPane.y + ( 1.0 - qPane.y ) * x2 * x2 * x;
  vec3 R = normalize( mix( reflect( - Vw, N ), N, rough * rough * rough * rough ) ); float hz = saturate( 1.0 + dot( R, Ng ) );
  vec3 seen = gSeen( R, N, rough * sqrt( sqrt( clamp( dot( Vw, N ), 0.06, 1.0 ) ) ), by ) * ( hz * hz );

  // ---- glints of the sun and the small lamps
  vec3 shine = qGlow.rgb; float a = rough * rough; if ( qGlow.w > 0.5 ) shine *= texture( qEmi, vQu, lod ).rgb;
  if ( hlSunColor.g > 0.0 ) {
    float nl = dot( Nw, hlSunDir );
    if ( nl > 0.0 && dot( Ng, hlSunDir ) > 0.0 ) { vec3 s = hlSunColor * ( nl * 0.04 * qShine( a, Nw, Vw, hlSunDir, nl, nv ) * mix( 1.0, 0.12, smoothstep( 0.25, 0.45, rough ) ) ); if ( s.g > 0.0004 ) shine += min( s, vec3( 80.0 ) ) * hlSunShadow( vQw, Ng ); }
  }
  for ( int i = 0; i < hlLamps.x + hlLamps.y; i ++ ) {
    if ( i >= ${LAMPS} || qLampP[ i ].w <= 0.0 ) break;
    vec3 L = qLampP[ i ].xyz - vQw; float d2 = dot( L, L ), far = qLampP[ i ].w, d = sqrt( d2 ); if ( d >= far ) continue;
    L /= d; float nl = dot( Nw, L ); if ( nl <= 0.0 ) continue;
    float e = d2 / ( far * far ), cut = 1.0 - e * e; e = cut * cut / max( d2, 0.01 );
    if ( qLampC[ i ].w > - 1.5 ) e *= smoothstep( qLampC[ i ].w, qLampD[ i ].w, dot( - L, qLampD[ i ].xyz ) );
    shine += qLampC[ i ].rgb * ( e * nl * 0.04 * qShine( a, Nw, Vw, L, nl, nv ) );
  }

  if ( qPane.x < 0.5 ) {
    F = 2.0 * F / ( 1.0 + F );            // both faces of a pane
    gl_FragColor = vec4( ( seen * F + shine ) * gHeld( vQw - Ng * 0.11, seen ), 1.0 - ( 1.0 - F ) * qLum( tint ) );
  } else {
    // solid glass and water (glsl.js, HL_REFRACT)
    bool here = hlMode < 0.5, water = qPane.x > 1.5; vec2 at = gl_FragCoord.xy * hlRes.zw;
    float strong = smoothstep( 0.06, 0.3, 1.0 - min( min( tint.r, tint.g ), tint.b ) ), rim = water ? 1.0 : max( max( smoothstep( 0.35, 0.95, x ), strong ), smoothstep( 0.05, 0.2, rough ) ); if ( ! here ) rim = 0.0;
    vec2 way = gn.xy * vec2( hlRes.y * hlRes.z, 1.0 ) / max( length( vQv ), 0.15 );
    if ( here && x > 0.5 ) seen = mix( seen, textureLod( hlSceneTex, clamp( at + way * 0.05, vec2( 0.002 ), vec2( 0.998 ) ), 1.0 ).rgb, smoothstep( 0.5, 0.9, x ) );
    if ( ! water ) { if ( here ) seen = mix( seen, 0.6 * textureLod( hlSceneTex, at, 2.0 ).rgb, smoothstep( 0.0, 0.08, - dot( reflect( - V, gn ), viewMatrix[ 1 ].xyz ) ) ); seen *= 1.0 - 0.5 * smoothstep( 0.7, 0.96, x ); }
    vec3 bg = here ? textureLod( hlSceneTex, clamp( at - way * ( 0.012 + 0.055 * x + 0.11 * x2 * x2 ), vec2( 0.002 ), vec2( 0.998 ) ), rough * 7.0 ).rgb : vec3( 0.0 );
    vec3 t = pow( max( tint, vec3( 1e-3 ) ), vec3( 1.0 + 3.0 * x2 ) ) * ( 1.0 - 0.6 * smoothstep( 0.5, 0.95, x ) );
    gl_FragColor = vec4( seen * F + shine + bg * t * ( ( 1.0 - F ) * rim ), F + ( 1.0 - F ) * max( rim, 1.0 - qLum( tint ) ) );
  }
  gl_FragColor.rgb = clamp( gl_FragColor.rgb, 0.0, 2000.0 );
}
`;
