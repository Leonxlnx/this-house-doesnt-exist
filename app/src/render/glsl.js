// GLSL that is injected into three.js standard and physical materials.
// Everything here starts with hl / HL_. Works on the source BEFORE three resolves its #includes.
import { ShaderChunk } from 'three';
import { SUN_TAN } from './config.js';

export const PROBE_SLOTS = 6;       // rooms whose reflections can be mixed in one frame

/** Direction <-> octahedral square, y axis up. Shared by the probe array writer and the reader. */
export const GLSL_OCT = /* glsl */`
vec2 hlOctEnc( vec3 d ) {
  d /= abs( d.x ) + abs( d.y ) + abs( d.z );
  vec2 p = d.y >= 0.0 ? d.xz : ( 1.0 - abs( d.zx ) ) * vec2( d.x >= 0.0 ? 1.0 : -1.0, d.z >= 0.0 ? 1.0 : -1.0 );
  return p * 0.5 + 0.5;
}
`;

/** Reading the probe array: every mip level keeps a border of one texel, so it is blended by hand. */
export const GLSL_PROBE_TEX = /* glsl */`
uniform highp sampler2DArray hlProbes;
uniform vec2 hlProbeInfo;                 // size of mip 0, last mip
vec3 hlProbeLevel( vec2 uv, float layer, float l ) {
  float s = hlProbeInfo.x * exp2( -l );
  return textureLod( hlProbes, vec3( ( uv * ( s - 2.0 ) + 1.0 ) / s, layer ), l ).rgb;
}
vec3 hlProbeTex( vec3 d, float layer, float rough ) {
  float lod = hlProbeInfo.y * clamp( rough * ( 2.0 - rough ), 0.0, 1.0 );
  #if defined( HL_HELD ) && defined( HL_GLASS )
    if ( uHeld < 0.4 && uOut.x > 0.005 ) lod = floor( lod + 0.5 );      // so little of it is left on a pane by day that one read does
  #endif
  vec2 uv = hlOctEnc( d );
  float l0 = floor( lod ), f = lod - l0;
  vec3 a = hlProbeLevel( uv, layer, l0 );
  if ( f > 0.004 ) a = mix( a, hlProbeLevel( uv, layer, l0 + 1.0 ), f );
  return a;
}
`;

export const GLSL_PROBE_ENV = /* glsl */`
#define HL_PR_N ${PROBE_SLOTS}
uniform vec4 hlPrMin[ HL_PR_N ];          // influence box, w = layer
uniform vec4 hlPrMax[ HL_PR_N ];          // influence box, w = 0 unused, 1 not captured yet, 2 ready
uniform vec4 hlPrBMin[ HL_PR_N ];         // parallax box, w = 1 when it has one
uniform vec4 hlPrBMax[ HL_PR_N ];
uniform vec4 hlPrPos[ HL_PR_N ];          // capture point
uniform ivec2 hlPrN;                      // rooms in the list | 4: loops with an end that the compiler does not know stay loops, or it writes them out and needs seconds for it
uniform vec4 hlPrExt;                     // outdoors: layer front (street, +z), layer back, z of the house centre, 1/blend width
int hlPi0 = 0, hlPi1 = 0;
float hlPw0 = 0.0, hlPw1 = 0.0;
vec3 hlPrP = vec3( 0.0 );
vec3 hlPrFallback = vec3( 0.0 );

/** at = the surface point, p = a point a little in front of it, which tells the room apart at walls. */
void hlPickProbes( vec3 at, vec3 p ) {
  hlPrP = at;
  float hlNear = 1e5;
  for ( int i = 0; i < hlPrN.x; i ++ ) {
    vec3 a = hlPrMin[ i ].xyz - p, b = p - hlPrMax[ i ].xyz;
    float d = max( max( max( a.x, b.x ), max( a.y, b.y ) ), max( a.z, b.z ) );
    if ( hlPrMax[ i ].w < 0.5 ) continue;
    hlNear = min( hlNear, d );
    float w = clamp( 0.5 - d * 2.0, 0.0, 1.0 );
    if ( w > hlPw0 ) { hlPw1 = hlPw0; hlPi1 = hlPi0; hlPw0 = w; hlPi0 = i; }
    else if ( w > hlPw1 ) { hlPw1 = w; hlPi1 = i; }
  }
  // inside a room the outdoors has no part in it, also right at the wall; it fades in within 25 cm outside
  float s = hlPw0 + hlPw1, k = clamp( 1.0 - 4.0 * hlNear, 0.0, 1.0 ) / max( s, 1e-4 );
  hlPw0 *= k; hlPw1 *= k;
}

/** Direction and roughness to look with into the picture of room i. */
void hlBend( int i, vec3 R, float rough, out vec3 d, out float rr ) {
  d = R; rr = rough;
  if ( hlPrBMin[ i ].w < 0.5 ) return;
  vec3 s = vec3( R.x < 0.0 ? -1.0 : 1.0, R.y < 0.0 ? -1.0 : 1.0, R.z < 0.0 ? -1.0 : 1.0 );
  vec3 inv = s / max( abs( R ), vec3( 1e-5 ) );
  vec3 m = max( ( hlPrBMax[ i ].xyz - hlPrP ) * inv, ( hlPrBMin[ i ].xyz - hlPrP ) * inv );
  float t = max( min( min( m.x, m.y ), m.z ), 0.0 );
  vec3 h = hlPrP + R * t - hlPrPos[ i ].xyz;
  float dc = max( length( h ), 1e-3 );
  rr = mix( min( rough * t / dc, rough ), rough, rough );     // a near wall reflects sharper than the prefiltered lobe
  d = normalize( mix( h / dc, R, rough * rough ) );
}

/** Light that a rough surface with normal n receives from the room: the last mip level, one read per probe. */
vec3 hlAmbient( vec3 n ) {
  vec2 uv = hlOctEnc( n );
  float l = hlProbeInfo.y, rest = 1.0 - hlPw0 - hlPw1;
  vec3 c = vec3( 0.0 );
  for ( int j = 1; j < hlPrN.y; j ++ ) {
    float f = j == 1 ? hlPw0 : j == 2 ? hlPw1 : rest;
    if ( f <= ( j == 3 ? 0.004 : 0.0 ) ) continue;
    float layer = hlPrP.z < hlPrExt.z ? hlPrExt.y : hlPrExt.x;
    if ( j < 3 ) { int i = j == 1 ? hlPi0 : hlPi1; if ( hlPrMax[ i ].w < 1.5 ) { c += f * hlPrFallback; continue; } layer = hlPrMin[ i ].w; }
    c += f * hlProbeLevel( uv, layer, l );
  }
  return c;
}

/** 0 when the point lies in the depth of a wall opening and R leads out of this room, else 1. */
float hlStays( int i, vec3 R ) {
  if ( hlPrBMin[ i ].w < 0.5 ) return 1.0;
  return 1.0 - smoothstep( 0.004, 0.04, dot( hlPrP - clamp( hlPrP, hlPrBMin[ i ].xyz, hlPrBMax[ i ].xyz ), R ) );
}

/** Radiance from direction R as seen from the point given to hlPickProbes. */
vec3 hlEnv( vec3 R, float rough ) {
  float want = hlPw0 + hlPw1, rest = 1.0 - want;
  vec4 share = vec4( 0.0 );                 // two rooms, outdoors in front of the house and behind it
  if ( want > 0.0 ) {
    // window reveals mirror the garden, door frames the next room
    float a = hlPw0 * hlStays( hlPi0, R ), b = hlPw1 > 0.0 ? hlPw1 * hlStays( hlPi1, R ) : 0.0;
    float in_ = smoothstep( 0.0, 0.25, ( a + b ) / want ) * want, k = in_ / max( a + b, 1e-4 );
    rest += want - in_;
    share.xy = vec2( a, b ) * k;
  }
  if ( rest > 0.004 ) {
    float back = clamp( 0.5 + ( hlPrExt.z - hlPrP.z ) * hlPrExt.w, 0.0, 1.0 );
    share.z = back < 0.996 ? rest * ( 1.0 - back ) : 0.0; share.w = back > 0.004 ? rest * back : 0.0;
  }
  vec3 c = vec3( 0.0 );
  for ( int j = 0; j < hlPrN.y; j ++ ) {    // a loop, so that all of this is in the shader once and not four times
    float f = j == 0 ? share.x : j == 1 ? share.y : j == 2 ? share.z : share.w;
    if ( f <= 0.0 ) continue;
    vec3 d = R;
    float rr = rough, layer = j == 2 ? hlPrExt.x : hlPrExt.y;
    if ( j > 1 && rough < 0.3 && max( abs( hlPrP.x - 9.0 ) - 16.0, abs( hlPrP.z + 6.0 ) - 28.0 ) > 0.0 ) layer = 0.0;      // the windows of the neighbours mirror the sky, not the umbrella beside which our garden was photographed
    if ( j < 2 ) {
      int i = j == 0 ? hlPi0 : hlPi1;
      if ( hlPrMax[ i ].w < 1.5 ) { c += f * hlPrFallback; continue; }
      layer = hlPrMin[ i ].w; hlBend( i, R, rough, d, rr );
    }
    c += f * hlProbeTex( d, layer, rr );
  }
  return c;
}
`;

export const GLSL_NOISE = /* glsl */`
uniform vec4 hlFrame;                     // fract(frame * golden ratio family) x3, w = temporal noise on/off
float hlIGN( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
`;

export const GLSL_SUN = /* glsl */`
uniform highp sampler2D hlShNear;
uniform highp sampler2D hlShFar;
uniform mat4 hlShNearM;                   // world -> uv, depth 0..1
uniform mat4 hlShFarM;
uniform vec4 hlShNearP;                   // 1 / metres covered, depth range in metres, texel in uv, valid
uniform vec4 hlShFarP;
uniform vec3 hlSunDir;                    // world, towards the sun
uniform vec3 hlSunColor;                  // irradiance on a facing surface
uniform vec3 hlSunR;                      // light space axes
uniform vec3 hlSunU;
#define HL_SUN_TAN ${SUN_TAN.toFixed(6)}
#define HL_SUN_SEARCH ${(SUN_TAN * 14).toFixed(5)}

/** Depth in the near or the far map. */
float hlShRead( bool near_, vec2 uv ) { float z = 0.0; if ( near_ ) z = textureLod( hlShNear, uv, 0.0 ).r; else z = textureLod( hlShFar, uv, 0.0 ).r; return z; }

float hlPCSS( bool near_, vec3 c, vec2 g, vec4 P, float n1, float n2 ) {
  const mat2 GOLD = mat2( -0.7373688, 0.6754903, -0.6754903, -0.7373688 );
  float zr = c.z - 0.0025 / P.y;
  g /= P.x * P.y;                         // depth 0..1 per uv along the receiver plane
  float a = n1 * 6.2831853;
  vec2 dir = vec2( cos( a ), sin( a ) );
  float search = max( HL_SUN_SEARCH * P.x, P.z * 1.5 );
  float sum = 0.0, cnt = 0.0;
  vec2 v = dir;
  for ( int i = 0; i < hlTaps.x; i ++ ) {
    vec2 o = v * ( search * sqrt( ( float( i ) + n2 ) / float( hlTaps.x ) ) );
    float z = zr + dot( o, g ) - hlShRead( near_, c.xy + o );
    if ( z > 0.0 ) { sum += z; cnt += 1.0; }
    v = GOLD * v;
  }
  if ( cnt < 0.5 ) return 1.0;
  if ( cnt > float( hlTaps.x ) - 0.5 ) return 0.0;
  float r = max( sum / cnt * P.y * HL_SUN_TAN * P.x, P.z * 0.8 );
  float lit = 0.0;
  v = vec2( -dir.y, dir.x );
  for ( int i = 0; i < hlTaps.y; i ++ ) {
    vec2 o = v * ( r * sqrt( ( float( i ) + n2 ) / float( hlTaps.y ) ) );
    lit += step( zr + dot( o, g ), hlShRead( near_, c.xy + o ) );
    v = GOLD * v;
  }
  return lit / float( hlTaps.y );
}

/** Visible share of the sun disc at a world position. n = geometric normal. */
float hlSunShadow( vec3 p, vec3 n ) {
  float nl = dot( n, hlSunDir );
  if ( nl < 0.0 ) { n = -n; nl = -nl; }
  vec2 g = vec2( dot( n, hlSunR ), dot( n, hlSunU ) ) / max( nl, 0.1 );
  g *= min( 1.0, 5.0 / max( length( g ), 1e-4 ) );
  float n1 = fract( hlIGN( gl_FragCoord.xy ) + hlFrame.x );
  float n2 = fract( hlIGN( gl_FragCoord.yx + 31.7 ) + hlFrame.y );
  float slope = sqrt( max( 1.0 - nl * nl, 0.0 ) );
  vec4 P = hlShNearP;
  vec3 c = vec3( 0.0 );
  bool near_ = false, far_ = false;
  if ( hlShNearP.w > 0.5 ) {
    c = ( hlShNearM * vec4( p + n * ( 0.0015 + slope * 1.2 * hlShNearP.z / hlShNearP.x ), 1.0 ) ).xyz;
    vec2 e = min( c.xy, 1.0 - c.xy );
    near_ = min( e.x, e.y ) > 0.008 + 0.03 * n2 && c.z < 1.0 && c.z > 0.0;
  }
  if ( ! near_ && hlShFarP.w > 0.5 ) {
    P = hlShFarP;
    c = ( hlShFarM * vec4( p + n * ( 0.004 + slope * 1.2 * hlShFarP.z / hlShFarP.x ), 1.0 ) ).xyz;
    vec2 e = min( c.xy, 1.0 - c.xy );
    far_ = min( e.x, e.y ) > 0.004 && c.z < 1.0 && c.z > 0.0;
  }
  if ( ! near_ && ! far_ ) return 1.0;
  return hlPCSS( near_, c, g, P, n1, n2 );
}
`;

// ---------------------------------------------------------------- pieces for the material patch

const PARS = /* glsl */`
// ---- render patch
#define HL_STEP 0.0085
// How many pictures a shader writes must fit the target it draws into: Direct3D builds the whole shader once more, in the middle of a picture, when it meets a target with another
// number. So what is seen through writes one, everything else three, and mirrors and room probes have three as well
#if ! defined( HL_GLASS ) && ! defined( HL_BLEND )
layout(location = 1) out highp vec4 hlOut1;
layout(location = 2) out highp vec4 hlOut2;
#endif
uniform float hlMode;                     // 0 = main view (light split for ambient occlusion), 1 = probe and mirror views
uniform vec4 hlRes;                       // size of the main view in pixels, 1 / size
uniform ivec4 hlTaps;                     // looks per pixel: blockers of the sun, its soft edge, across brushed metal. Numbers of the quality level, no other text for another level
uniform ivec2 hlLamps;                    // small lamps to look at: points, spots. 0 by day, when none of them shines
${GLSL_NOISE}
#ifdef HL_HELD
uniform float uHeld;                      // outside.js: the garden behind a window is held back to this share, 1 = not at all
uniform vec2 uOut;
uniform float uIndoors;
#endif
#if defined( HL_PROBES ) || defined( HL_GLASS )
${GLSL_OCT}
${GLSL_PROBE_TEX}
${GLSL_PROBE_ENV}
#endif
#ifdef HL_SUN
${GLSL_SUN}
#endif
#ifdef HL_REFRACT
uniform sampler2D hlSceneTex;             // the picture without transparent things
#endif
#ifdef HL_LM
uniform sampler2D lightMapGroups[ 4 ];
uniform vec4 lightMapWeights;
uniform float lightMapScale[ 5 ];         // sky, then the groups
#endif
#ifdef HL_SH
uniform vec3 probeSH[ 9 ];                // projection of incoming radiance
#endif
uniform vec3 hlDaylight;                  // weight and tint of the baked daylight
#if defined( HL_FOLIAGE ) && defined( HS_FAR )
  #define hlTranslucency vHsFar.w
#elif defined( HL_FOLIAGE )
uniform float hlTranslucency;             // share of the sun that comes through a leaf
#endif
#ifdef HL_CLOTH
uniform float hlCloth;                    // share of the light that goes through instead of coming back, 0..0.6
/** What goes through has met more of the dye than what comes back: the colour of the cloth once more, without its darkness. */
vec3 hlClothTint( vec3 c ) { return mix( vec3( 1.0 ), c / max( max( c.r, max( c.g, c.b ) ), 1e-3 ), 0.7 ); }
#endif
#if defined( USE_MAP ) && ( defined( HL_CLOTH ) || defined( HL_GLOW ) )
/** Threads against the light. A picture of linen varies by 3 to 6 %, the same linen in front of a window by 10 to 20 %: thick threads and slubs hold back far
    more than they show from the front. c = the picture here, compared with its own mean (the last mip level), so the amount of light stays the same. */
float hlWeave( vec3 c ) {
  float m = dot( textureLod( map, vMapUv, 12.0 ).rgb, vec3( 0.2126, 0.7152, 0.0722 ) );
  return clamp( pow( dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ) / max( m, 1e-3 ), 3.0 ), 0.5, 1.6 );
}
#endif
#ifdef HL_GLOW
uniform vec3 hlGlow;                      // lamp shade: middle of the bulb above the lower rim, how far its light spreads (metres), metres per repeat of the picture along V
#endif
#ifdef HL_HELD
/**
 * Share of the reflection that is left on a thin pane. The garden behind a window is held back in the picture (ao.js) before the glass is drawn over it. What the pane mirrors lies in the
 * same part of the picture and is held back as much, by the curve of heldBack() in outside.js, or a reflection of 4 % per face covers the garden like milk.
 * behind = 11 cm behind the pane (a picture on an outer wall is still in the room there, a window is not), c = what it mirrors.
 * By day a sixth of that is left: the room picture is softer than glass, and what is faint and sharp in a photo, so that nobody notices it, was a patch of fog over the hedge here.
 */
#define HL_FAINT 0.16
#define HL_FAINT_ROOM 0.4
/** What is left of a window mirrored in something indoors that is not glass. The garden in the window itself is held back, so its mirror picture comes down too, softly: what is as bright as the room stays, the rest
    keeps its order. After dark everything stays (uOut.x: afternoon 0.048, evening 0.005, night 0.0001). */
float hlHeldRoom( vec3 c ) {
  if ( hlMode > 0.5 || uIndoors < 0.004 || uHeld > 0.99 ) return 1.0;
  return mix( 1.0, pow( max( dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ) / ( 0.2 * uOut.x ), 1.0 ), - 0.78 ), uIndoors * smoothstep( 0.0006, 0.005, uOut.x ) * smoothstep( 0.95, 0.35, uHeld ) );
}
float hlHeld( vec3 behind, vec3 c ) {
  if ( hlMode > 0.5 || uIndoors < 0.004 || uHeld > 0.99 ) return 1.0;
  bool garden = true;
  for ( int i = 0; i < hlPrN.x; i ++ ) if ( hlPrMax[ i ].w > 0.5 && all( greaterThan( behind, hlPrMin[ i ].xyz ) ) && all( lessThan( behind, hlPrMax[ i ].xyz ) ) ) { garden = false; break; }
  float c0 = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ), held = uHeld * pow( max( c0 / uOut.x, 1.0 ), - uOut.y );
  float faint = mix( HL_FAINT, 1.0, smoothstep( 0.35, 0.95, uHeld ) );       // nothing is held back at dusk: then the pane is the mirror it is
  if ( garden ) held *= faint;
  // glass in front of a picture, a cupboard, the next room: the room mirrored in it stays as it is, a window mirrored in it is as faint as the window itself is held back, and fainter still, or it is a cloud over the picture
  // By day the room itself is fainter there too (HL_FAINT_ROOM): it comes from the blurred picture of the room, taken in its middle, and lay torn over the flames in the fireplace, over plates in a cupboard and in a record lid
  else held = mix( 1.0, mix( HL_FAINT_ROOM, 1.0, smoothstep( 0.35, 0.95, uHeld ) ) * max( held * 0.65 * faint, min( 0.3 * uOut.x / max( c0, 1e-6 ), 1.0 ) ), uIndoors );
  // after dark there is no garden to be covered: the pane is the mirror it is. uOut.x: afternoon 0.048, evening 0.005, night 0.0001
  return mix( 1.0, held, smoothstep( 0.0006, 0.005, uOut.x ) );
}
#endif
#ifdef HL_PANE
/** Panes are not flat: the gas between them presses them outwards in the sun, rollers leave waves in tempered glass. Slopes of a third of a degree, a lamp
    or a tree mirrored in a window bends by twice that, and every window does it in its own way. w = place in the house. */
vec3 hlBow( vec3 w ) {
  return 0.006 * vec3( sin( 5.3 * w.x + 0.8 * w.y + 1.1 ), sin( 4.6 * w.y + 0.9 * ( w.x - w.z ) + 4.0 ), sin( 5.0 * w.z + 0.7 * w.y + 2.3 ) )
    + vec3( 0.0, 0.0011 * sin( 21.0 * w.y + 1.9 * ( w.x + w.z ) ), 0.0 );
}
#endif

/**
 * Leather, varnished wood, satin paint in a patch of sun: the wide lobe of the sun put its white over the whole patch, and brown leather was white. Its pores, folds and brush marks scatter that light, and a phone holds it
 * back with its short exposure: in photos such a patch is bright and keeps the colour of the thing. What is smooth (china, glaze, lacquer) and what is metal keeps its highlight.
 */
float hlSatin( float rough, float metal ) { return mix( 1.0, 0.12, smoothstep( 0.25, 0.45, rough ) * ( 1.0 - metal ) ); }
/** Satin floors, tops, painted boards: a few steps away the relief of grain and brush is finer than a pixel. In a mirrored window it made waves, and in the short rays of ao.js frayed stains around every chair leg and
    in the corners of a bookcase. So what mirrors there is nearly flat; the light that falls on it keeps the relief. */
float hlCalm( float rough ) { return 0.75 * smoothstep( 0.2, 0.35, rough ) * smoothstep( 0.5, 1.8, vViewPosition.z ); }
vec3 hlWorldPos() { return ( ( vec4( - vViewPosition, 1.0 ) - viewMatrix[ 3 ] ) * viewMatrix ).xyz; }
float hlLum( vec3 c ) { return dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); }
vec2 hlOctN( vec3 n ) {
  n /= abs( n.x ) + abs( n.y ) + abs( n.z );
  vec2 e = n.z >= 0.0 ? n.xy : ( 1.0 - abs( n.yx ) ) * vec2( n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0 );
  return e * 0.5 + 0.5;
}
#ifdef HL_SH
vec3 hlSH( vec3 n ) {                     // irradiance / pi
  return max( vec3( 0.0 ), probeSH[ 0 ] * 0.282095
    + ( probeSH[ 1 ] * n.y + probeSH[ 2 ] * n.z + probeSH[ 3 ] * n.x ) * 0.325735
    + ( probeSH[ 4 ] * n.x * n.y + probeSH[ 5 ] * n.y * n.z + probeSH[ 7 ] * n.x * n.z ) * 0.273137
    + probeSH[ 6 ] * 0.078848 * ( 3.0 * n.z * n.z - 1.0 ) + probeSH[ 8 ] * 0.136569 * ( n.x * n.x - n.y * n.y ) );
}
#endif
void main() {`;

// A cut-out edge becomes a dithered one that the temporal pass resolves to clean coverage.
const ALPHATEST = /* glsl */`
#ifdef USE_ALPHATEST
{
  float hlA = ( diffuseColor.a - alphaTest ) / max( fwidth( diffuseColor.a ), 1e-3 ) + 0.5;
  float hlT = hlMode < 0.5 ? 0.02 + 0.96 * fract( hlIGN( gl_FragCoord.xy ) + hlFrame.z ) : 0.5;
  if ( hlA < hlT ) discard;
  diffuseColor.a = 1.0;
}
#endif
`;

// Relief is kept in 8 bits and in blocks of 4 x 4 points. A flat place says 127 or 128, a third of a degree to one side or to the other, block by block, and the room mirrored in brushed steel was a mosaic of
// 6 pixel squares (dishwasher in S05). So the first step beside zero counts as flat (quickglsl.js does the same).
const FLAT = /* glsl */`
#ifdef USE_NORMALMAP_TANGENTSPACE
  mapN.xy -= clamp( mapN.xy, - HL_STEP * abs( normalScale ), HL_STEP * abs( normalScale ) );
  normal = normalize( tbn * mapN );
#endif
`;

// Things that shine by themselves, right after their picture was read.
const EMIT = /* glsl */`
#if defined( HL_GLOW ) && defined( USE_MAP )
{
  // The linen of a lamp shade is brightest where the bulb stands behind it and falls off towards both rims. Half of its light has gone to and fro
  // inside the white lining and is even. 1.1: the mean over shades of 13 to 25 cm stays what the material says.
  float hlUp = ( 1.0 - vMapUv.y ) * hlGlow.z - hlGlow.x, hlSp = hlGlow.y * hlGlow.y, hlG = hlSp / ( hlSp + hlUp * hlUp );
  totalEmissiveRadiance *= 1.1 * ( 0.5 + 0.5 * hlG * sqrt( hlG ) ) * hlWeave( sampledDiffuseColor.rgb );
}
#endif
#ifdef HL_LCD
  // a television seen from the side is darker: 0.8 at 45 degrees, half at 60
  totalEmissiveRadiance *= mix( 0.35, 1.0, smoothstep( 0.25, 1.0, abs( dot( normal, normalize( vViewPosition ) ) ) ) );
#endif
`;

const SUN = /* glsl */`
vec3 hlWp = hlWorldPos();
vec3 hlWn = transformNormalByInverseViewMatrix( nonPerturbedNormal, viewMatrix );
#ifdef HL_CLOTH
  #ifdef USE_MAP
    float hlThreads = hlWeave( sampledDiffuseColor.rgb );
  #else
    float hlThreads = 1.0;
  #endif
#endif
#ifdef STANDARD
  material.multiScatteringCompensation = 1.0 + material.specularColorBlended * ( 1.0 / max( material.dfg.x + material.dfg.y, 1e-3 ) - 1.0 );
#endif
#if defined( HL_SUN ) && defined( RE_Direct )
if ( hlSunColor.g > 0.0 ) {
  vec3 hlL = normalize( ( viewMatrix * vec4( hlSunDir, 0.0 ) ).xyz );
  float hlNL = dot( geometryNormal, hlL );
  bool hlFacing = hlNL > 0.0 && dot( nonPerturbedNormal, hlL ) > 0.0;
  #if defined( HL_FOLIAGE ) || defined( HL_CLOTH )
    bool hlNeed = true;
  #else
    bool hlNeed = hlFacing;
  #endif
  if ( hlNeed && receiveShadow ) {
    #ifdef HL_CLOTH
      // from behind: the lining hangs 1 to 8 cm behind the cloth and lets light through too, so it is asked in front of the lining. The
      // shadow map holds the outside of the walls, which still count
      float hlVis = hlSunShadow( hlNL < 0.0 ? hlWp + hlSunDir * 0.1 : hlWp, hlWn );
      vec3 hlDiffBefore = reflectedLight.directDiffuse;
    #else
      float hlVis = hlSunShadow( hlWp, hlWn );
    #endif
    if ( hlVis > 0.0 ) {
      directLight.direction = hlL;
      directLight.color = hlSunColor * hlVis;
      directLight.visible = true;
      vec3 hlSpecBefore = reflectedLight.directSpecular;
      if ( hlFacing ) RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
      reflectedLight.directSpecular = hlSpecBefore + min( ( reflectedLight.directSpecular - hlSpecBefore ) * hlSatin( material.roughness, material.metalness ), vec3( 80.0 ) );
      #ifdef HL_FOLIAGE
        float hlBack = max( - hlNL, 0.0 ) * 0.8 + 0.2 * pow4( saturate( dot( - geometryViewDir, hlL ) ) );
        reflectedLight.directDiffuse += directLight.color * RECIPROCAL_PI * material.diffuseContribution * vec3( 1.05, 1.0, 0.55 ) * ( hlTranslucency * hlBack );
      #endif
      #ifdef HL_CLOTH
        // k goes through, 1 - k comes back. Most of it is scattered evenly, 15 % keeps its direction: cos^4 lobe, 3 = same energy as an even one
        reflectedLight.directDiffuse = hlDiffBefore + ( reflectedLight.directDiffuse - hlDiffBefore ) * ( 1.0 - hlCloth );
        float hlThrough = max( - hlNL, 0.0 ) * ( 0.85 + 0.15 * 3.0 * pow4( saturate( dot( - geometryViewDir, hlL ) ) ) );
        reflectedLight.directDiffuse += directLight.color * RECIPROCAL_PI * material.diffuseContribution * hlClothTint( material.diffuseColor ) * ( hlCloth * hlThrough * hlThreads );
      #endif
    }
  }
}
#endif
#ifdef HL_LM
{
  vec3 hlT0 = texture2D( lightMap, vLightMapUv ).rgb;
  vec3 hlLight = hlT0 * hlT0 * lightMapScale[ 0 ] * hlDaylight;
  #if HL_LM > 0
    vec3 hlT1 = texture2D( lightMapGroups[ 0 ], vLightMapUv ).rgb; hlLight += hlT1 * hlT1 * lightMapScale[ 1 ] * lightMapWeights.x;
  #endif
  #if HL_LM > 1
    vec3 hlT2 = texture2D( lightMapGroups[ 1 ], vLightMapUv ).rgb; hlLight += hlT2 * hlT2 * lightMapScale[ 2 ] * lightMapWeights.y;
  #endif
  #if HL_LM > 2
    vec3 hlT3 = texture2D( lightMapGroups[ 2 ], vLightMapUv ).rgb; hlLight += hlT3 * hlT3 * lightMapScale[ 3 ] * lightMapWeights.z;
  #endif
  #if HL_LM > 3
    vec3 hlT4 = texture2D( lightMapGroups[ 3 ], vLightMapUv ).rgb; hlLight += hlT4 * hlT4 * lightMapScale[ 4 ] * lightMapWeights.w;
  #endif
  irradiance += hlLight * PI;
}
#endif
#ifdef HL_SH
  irradiance += PI * hlSH( transformNormalByInverseViewMatrix( geometryNormal, viewMatrix ) );
#endif
`;

// Runs right before the indirect light is applied.
const SPECULAR = /* glsl */`
#if defined( HL_CLOTH ) && ( defined( HS_LM ) || defined( HS_PROBE ) || defined( HS_ENV ) || defined( HL_SH ) )
{
  // The bake and the probes know only what falls on this side of the cloth. What falls on the other side comes from the same volume, asked
  // in the other direction: towards the window behind a curtain, towards the sky above a parasol.
  #if defined( HS_LM ) || defined( HS_PROBE )
    vec3 hlOther = hsProbe( vHsW, - hsNg );
  #elif defined( HS_ENV )
    vec3 hlOther = hsSky( - hsNg );
  #else
    vec3 hlOther = hlSH( - hlWn );
  #endif
  irradiance = mix( irradiance, PI * hlOther * hlClothTint( material.diffuseColor ) * hlThreads, hlCloth );
}
#endif
#if ( defined( HL_PROBES ) || defined( HL_GLASS ) ) && defined( RE_IndirectSpecular )
{
  vec3 hlV = transformDirectionByInverseViewMatrix( geometryViewDir, viewMatrix );
  vec3 hlN = transformNormalByInverseViewMatrix( radianceNormal, viewMatrix );
  #ifdef HL_GLASS
    hlN = faceforward( hlN, - hlV, hlN );      // rounded edges: the smooth normal may look away from the eye
    #ifdef HL_PANE
      hlN = normalize( hlN + hlBow( hlWp ) );
    #endif
  #endif
  #if defined( HL_STATIC ) && defined( USE_NORMALMAP ) && ! defined( HL_GLASS )
    hlN = normalize( mix( hlN, hlWn, hlCalm( material.roughness ) ) );
  #endif
  hlPrFallback = irradiance * RECIPROCAL_PI;
  hlPickProbes( hlWp + hlWn * 0.004, hlWp + hlWn * 0.12 );
  #if defined( HL_GLASS ) && defined( HL_HELD ) && ! defined( HL_ENV_DIFFUSE )
  float hlK = 1.0;                            // glass: nearly a mirror, the darker reflection of rough things below is not for it
  #else
  vec3 hlNs = transformNormalByInverseViewMatrix( geometryNormal, viewMatrix );
  vec3 hlAmb = hlAmbient( hlNs );
  #ifdef HL_ENV_DIFFUSE
    irradiance += PI * hlAmb;
  #elif defined( HL_STATIC ) && defined( USE_NORMALMAP )
    // the lightmap knows no direction: give normal maps their relief back from the room probe
    irradiance *= clamp( hlLum( hlAmb ) / max( hlLum( hlAmbient( hlWn ) ), 1e-4 ), 0.55, 1.6 );
  #endif
  // The probe was captured in the middle of the room and does not know what hides the room from here. Where less light arrives than
  // there, the reflection is darker too, more for rough surfaces, hardly for mirrors: dark corners stop glowing. Never brighter: light
  // does not grow on its way.
  float hlK = sqrt( clamp( hlLum( irradiance ) * RECIPROCAL_PI / max( hlLum( hlAmb ), 1e-4 ), 0.0, 1.0 ) );
  #endif
  // the probe is blurred as for a view from straight above. At flat angles a real highlight gets narrower sideways
  float hlRg = material.roughness * sqrt( sqrt( clamp( dot( hlV, hlN ), 0.06, 1.0 ) ) );
  #ifdef HL_BRUSHED
  {
    // Fine lines spread the light across them: looks side by side along the T axis, spaced so that each stands for the same share of the
    // GGX lobe (its slopes along one axis are a * u / sqrt( 1 - u^2 ) for even u in -1..1; the last 7 % would only be noise). So the sum is
    // a plain average and keeps the energy. Each look is as wide as the lobe along the lines, or as the gap to its neighbours.
    vec3 hlTw = transformDirectionByInverseViewMatrix( hlBrT, viewMatrix );
    hlTw = normalize( hlTw - hlN * dot( hlN, hlTw ) );
    float hlFlat = hlRg / max( material.roughness, 1e-3 ), hlJit = hlMode < 0.5 ? fract( hlIGN( gl_FragCoord.xy + 5.3 ) + hlFrame.z ) : 0.5;
    vec3 hlSum = vec3( 0.0 );
    for ( int i = 0; i < hlTaps.z; i ++ ) {
      float u = ( ( float( i ) + hlJit ) / float( hlTaps.z ) * 2.0 - 1.0 ) * 0.93, w = 1.0 - u * u;
      float gap = 0.4 * hlBrA.x * 1.86 / ( float( hlTaps.z ) * w * sqrt( w ) );
      vec3 r = reflect( - hlV, normalize( hlN + hlTw * ( hlBrA.x * u / sqrt( w ) ) ) );
      float hz = saturate( 1.0 + dot( r, hlWn ) );
      hlSum += hlEnv( r, hlFlat * sqrt( clamp( gap, hlBrA.y, hlBrA.x ) ) ) * ( hz * hz );
    }
    radiance = hlSum / float( hlTaps.z );
  }
  #else
    vec3 hlR = normalize( mix( reflect( - hlV, hlN ), hlN, pow4( material.roughness ) ) );
    float hlHz = saturate( 1.0 + dot( hlR, hlWn ) );
    radiance = hlEnv( hlR, hlRg ) * hlHz * hlHz;
  #endif
  radiance *= mix( 1.0, hlK, smoothstep( 0.04, 0.65, material.roughness ) * 0.92 );
  #if defined( HL_LCD ) && defined( HL_HELD )
    radiance *= hlHeldRoom( radiance );      // a television that is off: a window in it was a glowing block, brighter than the garden in the window itself
  #endif
  #ifdef USE_CLEARCOAT
    vec3 hlCn = transformNormalByInverseViewMatrix( geometryClearcoatNormal, viewMatrix );
    clearcoatRadiance = hlEnv( reflect( - hlV, hlCn ), material.clearcoatRoughness ) * mix( 1.0, hlK, smoothstep( 0.04, 0.65, material.clearcoatRoughness ) );
  #endif
}
#endif
`;

const OUTPUT = /* glsl */`
#ifdef HL_GLASS
{
  vec3 hlGn = faceforward( geometryNormal, - geometryViewDir, geometryNormal );
  float hlNv = saturate( dot( hlGn, geometryViewDir ) );
  float hlX = 1.0 - hlNv, hlX2 = hlX * hlX;
  float hlF = HL_GLASS + ( 1.0 - HL_GLASS ) * hlX2 * hlX2 * hlX;
  vec3 hlTint = diffuseColor.rgb;
  vec3 hlRefl = radiance;
  #ifdef HL_REFRACT
    float hlStrong = smoothstep( 0.06, 0.3, 1.0 - min( min( hlTint.r, hlTint.g ), hlTint.b ) );
    float hlRim = max( max( smoothstep( 0.35, 0.95, hlX ), hlStrong ), smoothstep( 0.05, 0.2, material.roughness ) );
    #ifdef HL_WATER
      hlRim = 1.0;
    #endif
    hlRim *= hlMode < 0.5 ? 1.0 : 0.0;
    float hlDist = max( length( vViewPosition ), 0.15 );
    // near its outline a glass bends the light far to the side, and what it mirrors there is what stands right behind it
    vec2 hlDir = hlGn.xy * vec2( hlRes.y * hlRes.z, 1.0 ) / hlDist;
    vec2 hlUv = clamp( gl_FragCoord.xy * hlRes.zw - hlDir * ( 0.012 + 0.055 * hlX + 0.11 * hlX2 * hlX2 ), vec2( 0.002 ), vec2( 0.998 ) );
    vec2 hlUr = clamp( gl_FragCoord.xy * hlRes.zw + hlDir * 0.05, vec2( 0.002 ), vec2( 0.998 ) );
    if ( hlMode < 0.5 && hlX > 0.5 ) hlRefl = mix( hlRefl, textureLod( hlSceneTex, hlUr, 1.0 ).rgb, smoothstep( 0.5, 0.9, hlX ) );
    #ifndef HL_WATER
      // downwards a standing glass mirrors what it stands on, not the floor of the room
      if ( hlMode < 0.5 ) hlRefl = mix( hlRefl, 0.6 * textureLod( hlSceneTex, gl_FragCoord.xy * hlRes.zw, 2.0 ).rgb, smoothstep( 0.0, 0.08, - dot( reflect( - geometryViewDir, hlGn ), viewMatrix[ 1 ].xyz ) ) );
      hlRefl *= 1.0 - 0.5 * smoothstep( 0.7, 0.96, hlX );      // the outline of a glass is darker than what stands around it
    #endif
    vec3 hlBg = textureLod( hlSceneTex, hlUv, material.roughness * 7.0 ).rgb;
    // the way through the wall of the glass gets long there: a darker, more coloured edge
    vec3 hlT = pow( max( hlTint, vec3( 1e-3 ) ), vec3( 1.0 + 3.0 * hlX2 ) ) * ( 1.0 - 0.6 * smoothstep( 0.5, 0.95, hlX ) );
    gl_FragColor = vec4( hlRefl * hlF + reflectedLight.directSpecular + totalEmissiveRadiance + hlBg * hlT * ( 1.0 - hlF ) * hlRim, hlF + ( 1.0 - hlF ) * max( hlRim, 1.0 - hlLum( hlTint ) ) );
  #else
    hlF = 2.0 * hlF / ( 1.0 + hlF );      // both faces of a pane
    vec3 hlGlint = hlRefl * hlF + reflectedLight.directSpecular + totalEmissiveRadiance;
    #ifdef HL_HELD
      hlGlint *= hlHeld( hlWp - faceforward( hlWn, - transformDirectionByInverseViewMatrix( geometryViewDir, viewMatrix ), hlWn ) * 0.11, hlRefl );
    #endif
    gl_FragColor = vec4( hlGlint, 1.0 - ( 1.0 - hlF ) * hlLum( hlTint ) );
  #endif
  gl_FragColor.rgb = clamp( gl_FragColor.rgb, 0.0, 2000.0 );
}
#elif defined( HL_BLEND )
  gl_FragColor.rgb = clamp( gl_FragColor.rgb, 0.0, 2000.0 );
#else
{
  vec3 hlTotal = clamp( outgoingLight, 0.0, 2000.0 );
  vec3 hlOcc = reflectedLight.indirectDiffuse;      // the reflection stays in the other target: ao.js finds it there again by its brightness
  #ifdef USE_SHEEN
    hlOcc += sheenSpecularIndirect;
  #endif
  #ifdef USE_CLEARCOAT
    hlOcc *= 1.0 - material.clearcoat * Fcc;
  #endif
  if ( hlMode < 0.5 ) {
    float hlRefl = saturate( hlLum( material.specularColorBlended * material.dfg.x + material.specularF90 * material.dfg.y ) );
    #if defined( HL_STATIC ) && defined( HS_LM )
      float hlFlag = uHsMix > 0.5 ? 128.0 : 0.0;       // a door that stands open is lit by probes
    #elif defined( HL_STATIC )
      float hlFlag = 0.0;
    #else
      float hlFlag = 128.0;
    #endif
    hlOcc = min( max( hlOcc, vec3( 0.0 ) ), hlTotal );
    float hlMirror = hlLum( reflectedLight.indirectSpecular );
    #ifdef HL_KEEP
      hlMirror = - max( hlMirror, 1e-5 );      // below zero: ssr.js and ao.js leave this reflection as it is (brushed metal, screens)
    #endif
    gl_FragColor = vec4( hlTotal - hlOcc, hlMirror );
    hlOut1 = vec4( hlOcc, vViewPosition.z );
    vec3 hlSeen = normal;
    #if defined( HL_STATIC ) && defined( USE_NORMALMAP )
      hlSeen = normalize( mix( normal, nonPerturbedNormal, 1.25 * hlCalm( material.roughness ) ) );      // flatter still for the short rays of ao.js: what was left of the grain frayed the foot of every chair leg
    #endif
    hlOut2 = vec4( hlOctN( hlSeen ), material.roughness, ( hlFlag + floor( hlRefl * 127.0 + 0.5 ) ) / 255.0 );
  } else {
    gl_FragColor = vec4( hlTotal, 1.0 );
    hlOut1 = vec4( 0.0 );
    hlOut2 = vec4( 0.0 );
  }
}
#endif
`;

// Brushed metal, only in the text of materials that have HL_BRUSHED. Axes and widths of the GGX lobe across and along the lines, set in BRUSHED_SET.
const BRUSHED_PARS = /* glsl */`
uniform float hlAniso;                    // 0..1, as in Blender: wide = a / aspect, narrow = a * aspect, aspect = sqrt( 1 - 0.9 * aniso )
vec3 hlBrT = vec3( 1.0, 0.0, 0.0 ), hlBrB = vec3( 0.0, 1.0, 0.0 );      // view space
vec2 hlBrA = vec2( 0.1, 0.1 );
/** Visibility times distribution of the anisotropic GGX lobe (Heitz 2014; the same formula as three's own for its anisotropy). */
float hlBrushedVD( const in vec3 l, const in vec3 v, const in vec3 h, const in float nl, const in float nv, const in float nh ) {
  float a2 = hlBrA.x * hlBrA.y;
  float sv = nl * length( vec3( hlBrA.x * dot( hlBrT, v ), hlBrA.y * dot( hlBrB, v ), nv ) );
  float sl = nv * length( vec3( hlBrA.x * dot( hlBrT, l ), hlBrA.y * dot( hlBrB, l ), nl ) );
  highp vec3 e = vec3( hlBrA.y * dot( hlBrT, h ), hlBrA.x * dot( hlBrB, h ), a2 * nh );
  highp float k = a2 / max( dot( e, e ), 1e-13 );
  return 0.5 / max( sv + sl, EPSILON ) * RECIPROCAL_PI * a2 * k * k;
}
`;
// The lines of the normal map run along V, so the light spreads along U: T is the direction in which U grows, which three has made for the
// normal map already (it follows "rotate" too). Without a usable U the lobe stays round.
const BRUSHED_SET = /* glsl */`
{
  vec3 hlT = vec3( 0.0 );
  #ifdef USE_NORMALMAP_TANGENTSPACE
    hlT = tbn[ 0 ] - normal * dot( normal, tbn[ 0 ] );
  #endif
  float hlT2 = dot( hlT, hlT ), hlA0 = pow2( max( material.roughness, 0.045 ) ), hlAs = 1.0;
  if ( hlT2 > 1e-6 ) hlAs = sqrt( 1.0 - 0.9 * clamp( hlAniso, 0.0, 1.0 ) );
  else { hlT = abs( normal.z ) < 0.9 ? cross( normal, vec3( 0.0, 0.0, 1.0 ) ) : cross( normal, vec3( 1.0, 0.0, 0.0 ) ); hlT2 = dot( hlT, hlT ); }
  hlBrT = hlT * inversesqrt( hlT2 );
  hlBrB = cross( normal, hlBrT );
  hlBrA = vec2( min( hlA0 / hlAs, 1.0 ), hlA0 * hlAs );
}
`;
const LIGHT_PARS = '#include <lights_physical_pars_fragment>', LIGHT_BEGIN = '#include <lights_fragment_begin>', PLAIN = 'return F * ( V * D );';

/** The lamps and the sun get the long highlight too: three's BRDF_GGX with the brushed lobe in its last line. Null when three looks different. */
function brushedChunk() {
  const src = ShaderChunk.lights_physical_pars_fragment, at = src.indexOf('vec3 BRDF_GGX( '), end = src.indexOf('\n}', at), line = src.indexOf(PLAIN, at);
  if (at < 0 || line < 0 || line > end) return null;
  return `${BRUSHED_PARS}\n${src.slice(0, line)}return F * hlBrushedVD( lightDir, viewDir, halfDir, dotNL, dotNV, dotNH );${src.slice(line + PLAIN.length)}`;
}

/**
 * three writes the loop over the small lamps out: four points and two spots are six times the whole BRDF in the text (long to build) and in every pixel, also while none
 * of them shines, which is most of the day. Here they stay loops, end behind the last lamp that shines (hlLamps, set by index.js), and pass over what does not reach.
 */
function lampsChunk() {
  let c = ShaderChunk.lights_fragment_begin; const call = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );';
  for (const [n, k] of [['POINT', 'x'], ['SPOT', 'y']]) {
    const head = new RegExp(`#pragma unroll_loop_start\\s+for \\( int i = 0; i < NUM_${n}_LIGHTS; i \\+\\+ \\) \\{`).exec(c), at = head ? head.index : -1, end = c.indexOf('#pragma unroll_loop_end', at); if (at < 0 || end < 0) return null;
    let body = c.slice(at + head[0].length, end); if (!body.includes(call)) return null;
    body = body.replace(/#if defined\( USE_SHADOWMAP \)[\s\S]*?#endif/g, '').replace(/#if \( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS \)[\s\S]*?#undef SPOT_LIGHT_MAP_INDEX/, '').replace(call, `if ( directLight.visible ) { ${call} }`); if (/UNROLLED|SPOT_LIGHT_MAP/.test(body)) return null;
    c = `${c.slice(0, at)}for ( int i = 0; i < min( hlLamps.${k}, NUM_${n}_LIGHTS ); i ++ ) {${body}${c.slice(end + '#pragma unroll_loop_end'.length)}`;
  }
  return c;
}

const warned = new Set();
function inject(src, anchors, code, after, what) {
  for (const a of anchors) if (src.includes(a)) return src.replace(a, () => (after ? a + '\n' + code : code + '\n' + a));
  if (!warned.has(what)) { warned.add(what); console.warn('[render] shader anchor not found:', what); }
  return src;
}

/**
 * Adds the render patch to a fragment source of ShaderLib.physical (or .standard), before or after the world patch. defines: those of the
 * material (three's program key contains them, so texts may differ by them).
 */
export function patchFragment(src, defines = null) {
  if (src.includes('// ---- render patch')) return src;
  if (defines && defines.HL_BRUSHED !== undefined) {
    const chunk = brushedChunk();
    if (chunk && src.includes(LIGHT_PARS) && src.includes(LIGHT_BEGIN)) src = src.replace(LIGHT_PARS, () => chunk).replace(LIGHT_BEGIN, () => `${BRUSHED_SET}${LIGHT_BEGIN}`);
    else {
      if (!warned.has('brushed')) { warned.add('brushed'); console.warn('[render] shader anchor not found:', 'brushed'); }
      src = `#undef HL_BRUSHED\n${src}`;
    }
  }
  if (!(defines && defines.HL_ALL_LAMPS !== undefined) && src.includes(LIGHT_BEGIN)) {
    const chunk = lampsChunk(); if (chunk) src = src.replace(LIGHT_BEGIN, () => chunk); else if (!warned.has('lamps')) { warned.add('lamps'); console.warn('[render] shader anchor not found:', 'lamps'); }
  }
  src = src.replace('#include <alphatest_fragment>', () => ALPHATEST).replace('#include <normal_fragment_maps>', (x) => `${x}\n${FLAT}`);      // far things have their own text there and are drawn with the short shader
  if (defines && (defines.HL_GLOW !== undefined || defines.HL_LCD !== undefined)) src = inject(src, ['#include <emissivemap_fragment>'], EMIT, true, 'emission');
  src = inject(src, ['#include <lights_fragment_maps>', '// @hs:maps', '#include <lights_fragment_end>'], SUN, false, 'sun');
  src = inject(src, ['#include <lights_fragment_end>'], SPECULAR, false, 'specular');
  src = inject(src, ['#include <opaque_fragment>', '// @hs:out'], OUTPUT, true, 'output');
  return src.replace('void main() {', () => PARS);
}

export function definesText(defines) {
  return Object.entries(defines).map(([k, v]) => `#define ${k} ${v}`).join('\n') + '\n';
}
