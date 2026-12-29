// The main loop follows XeGTAO (Intel Corporation, MIT licence, notice in CREDITS.md).
// Ambient occlusion: GTAO (Jimenez 2016, with the falloff of XeGTAO) at half resolution, one edge-aware blur, and the
// composite pass that darkens only the indirect light. The noise changes every frame, the temporal pass averages it.
import * as THREE from 'three';
import { fsMaterial, target, FS_COMMON, FS_REFLECT } from './fullscreen.js';
import { LOOK } from './config.js';
import { STRONG } from './lightfield.js';
import { GLSL_GROUND } from './groundshade.js';
import { GLSL_OUTSIDE } from './outside.js';

const GLASSES = 8;              // drinking glasses that throw a soft shadow at the same time

// Half resolution view depth. The sign tells whether the surface is lit by a lightmap (negative), so that occlusion that is
// already baked is not applied twice.
const DEPTH = /* glsl */`
${FS_COMMON}
uniform highp sampler2D uDepth;
uniform highp sampler2D uNormal;
uniform ivec2 uOffset;
uniform vec2 uNearFar;
void main() {
  ivec2 p = min( ivec2( gl_FragCoord.xy ) * 2 + uOffset, textureSize( uDepth, 0 ) - 1 );
  float d = texelFetch( uDepth, p, 0 ).r;
  float z = d >= 1.0 ? 1e5 : uNearFar.x * uNearFar.y / ( uNearFar.y - d * ( uNearFar.y - uNearFar.x ) );
  bool baked = texelFetch( uNormal, p, 0 ).a < 0.5;
  o0 = vec4( baked ? -z : z, 0.0, 0.0, 1.0 );
}
`;

const GTAO = /* glsl */`
${FS_COMMON}
uniform highp sampler2D uZ;
uniform highp sampler2D uNormal;
uniform sampler2D uBlue;
uniform ivec2 uOffset;
uniform vec4 uProj;            // tan of the half angles (x, y), half resolution pixels per metre at 1 m, radius in metres
uniform vec4 uView;            // size and 1 / size of the half resolution target
uniform vec2 uCenter;          // jitter of the projection in ndc
uniform vec4 uNoise;
uniform float uStatic;
uniform float uPower;
uniform sampler3D uDirTex;     // which way the light comes from, see lightfield.js
uniform vec3 uDirO, uDirI, uDirN;
uniform vec4 uDirOut;
uniform mat4 uToWorld;
uniform vec4 uGlassA[ ${GLASSES} ];     // drinking glasses, bottles: they are not in the depth buffer. End of the axis (view space) and radius
uniform vec4 uGlassB[ ${GLASSES} ];     // other end, share of the light they hold back
uniform int uGlassN;
${GLSL_GROUND}

vec3 place( vec2 uv, float z ) { return vec3( ( uv * 2.0 - 1.0 - uCenter ) * uProj.xy * z, -z ); }

// Light that arrives between the view direction (angle 0) and the horizon at angle a, inside one slice. n = angle of the normal,
// l = light direction along the view vector and across it: radiance = 1 + l.x * cos( angle ) + l.y * sin( angle ).
float arc( float a, float n, float cn, float sn, vec2 l ) {
  float c = cos( a ), s = sin( a ), c3 = c * c * c, s3 = s * s * s;
  return 0.25 * ( cn + 2.0 * a * sn - cos( 2.0 * a - n ) ) + l.x * ( cn * ( 1.0 - c3 ) + sn * s3 ) / 3.0 + l.y * ( cn * s3 / 3.0 + sn * ( 2.0 / 3.0 - c + c3 / 3.0 ) );
}

/** Direction the light comes from at a world position, in view space. Length 0 = from everywhere. */
vec3 lightDir( vec3 w ) {
  vec3 d = uDirOut.xyz;
  if ( uDirOut.w > 0.5 ) {
    vec3 g = ( w - uDirO ) * uDirI, far = max( - g, g - uDirN + 1.0 );
    float in_ = 1.0 - clamp( max( far.x, max( far.y, far.z ) ) - 0.6, 0.0, 1.0 );
    if ( in_ > 0.0 ) d = mix( d, textureLod( uDirTex, ( clamp( g, vec3( 0.0 ), uDirN - 1.0 ) + 0.5 ) / uDirN, 0.0 ).xyz, in_ );
  }
  return d * mat3( uToWorld );
}

/** Soft shadow of the glasses near a point: each is a capsule that lets most of the light through. */
float glassShade( vec3 P, vec3 N, vec3 L ) {
  float lit = 1.0;
  for ( int i = 0; i < uGlassN; i ++ ) {
    vec3 a = uGlassA[ i ].xyz, ab = uGlassB[ i ].xyz - a, q = P - a;
    float r = uGlassA[ i ].w;
    vec3 c = a + ab * clamp( dot( q, ab ) / max( dot( ab, ab ), 1e-8 ), 0.0, 1.0 ) - P;
    float d2 = max( dot( c, c ), r * r * 0.3 );
    if ( d2 > r * r * 60.0 ) continue;
    vec3 d = c / sqrt( d2 );
    lit *= 1.0 - uGlassB[ i ].w * clamp( clamp( dot( N, d ) + 0.15, 0.0, 1.0 ) * r * r / d2 * ( 1.0 + dot( L, d ) ), 0.0, 1.0 );
  }
  return lit;
}

#if AO_CONTACT > 0
uniform vec2 uContact;         // strength, metres
/**
 * The shadow that ties a mug to the counter. The occlusion above looks around in every direction and is wide and soft; here one short ray goes
 * towards the side the light comes from, a little different in every pixel and frame, so that the temporal pass makes a soft shadow of them.
 * zs: signed depth of this pixel. Returns the share of the light that is left.
 */
float contactShade( ivec2 p, vec3 P, vec3 N, vec3 L, float z, float zs ) {
  float len = length( L ), nl = dot( N, L ) / max( len, 1e-4 );
  if ( len < 0.05 || nl < 0.04 || z > 9.0 ) return 1.0;
  // lightfield.js has bent the length towards ${STRONG.toFixed(2)}: back to what it was. A lamp alone would give 3, even light 0. As one lamp in even light of
  // strength 1 that is x = l / ( 3 - l ), and its share of what this surface receives follows from the cosine
  float l = min( -${STRONG.toFixed(3)} * log( max( 1.0 - len / ${STRONG.toFixed(3)}, 0.05 ) ), 2.4 ), x = 4.0 * nl * l / ( 3.0 - l );
  float share = x / ( 1.0 + x );
  vec3 bn = fract( texelFetch( uBlue, ( p + 29 ) & 63, 0 ).xyz + uNoise.yzx );
  vec3 D = L / len, T = normalize( abs( D.z ) < 0.9 ? cross( D, vec3( 0.0, 0.0, 1.0 ) ) : cross( D, vec3( 1.0, 0.0, 0.0 ) ) );
  float a = bn.x * 2.0 * PI, wide = 0.4 * sqrt( bn.y );                        // 0.4 = 22 degrees to each side, a window three metres away
  D = normalize( D + ( T * cos( a ) + cross( D, T ) * sin( a ) ) * wide );
  float up = dot( N, D );
  if ( up < 0.03 ) D = normalize( D + N * ( 0.05 - up ) );
  vec3 S = P + N * ( 0.0015 + 0.0015 * z );
  float reach = D.z > 0.0 ? min( uContact.y, 0.5 * z / D.z ) : uContact.y, px = z / uProj.z, dark = 0.0;
  for ( int i = 0; i < AO_CONTACT; i ++ ) {
    float s = ( float( i ) + bn.z ) / float( AO_CONTACT ), d = max( s * s * reach, px * ( 1.5 + float( i ) ) );
    if ( d > reach ) break;
    vec3 Q = S + D * d;
    vec2 q = ( Q.xy / ( -Q.z * uProj.xy ) + uCenter ) * 0.5 + 0.5;
    if ( q.x <= 0.0 || q.y <= 0.0 || q.x >= 1.0 || q.y >= 1.0 ) break;
    float qs = texelFetch( uZ, ivec2( q * uView.xy ), 0 ).r, over = -Q.z - abs( qs );
    if ( zs < 0.0 && qs < 0.0 ) continue;                                      // both stand still: that shadow is in the light map
    if ( over < 0.001 * z || over > 0.09 + 0.01 * z ) continue;                 // in front of it, or far behind (a mug is 9 cm thick)
    if ( dot( place( q, abs( qs ) ) - P, N ) < 0.002 + 0.002 * z ) continue;   // the counter itself, not something that stands on it
    dark = ( qs < 0.0 ? 0.5 : 1.0 ) * ( 1.0 - smoothstep( 0.45, 1.0, d / reach ) );
    break;
  }
  return 1.0 - uContact.x * share * dark * smoothstep( 9.0, 6.0, z );
}
#endif

void main() {
  ivec2 p = ivec2( gl_FragCoord.xy );
  float zs = texelFetch( uZ, p, 0 ).r, z = abs( zs );
  if ( z > 120.0 ) { o0 = vec4( 1.0, 1e4, 0.0, 1.0 ); return; }
  vec2 uv = gl_FragCoord.xy * uView.zw;
  vec3 P = place( uv, z * 0.9992 ), V = normalize( -P );
  vec3 N = octDecodeN( texelFetch( uNormal, min( p * 2 + uOffset, textureSize( uNormal, 0 ) - 1 ), 0 ).xy );
  if ( dot( N, V ) < 0.02 ) N = normalize( N + V * ( 0.03 - dot( N, V ) ) );
  // close to a surface the radius shrinks with the picture, otherwise the samples would lie too far apart
  float want = uProj.w * uProj.z / z, px = clamp( want, 2.5, uView.y * 0.3 ), radius = uProj.w * px / want;
  vec2 bn = texelFetch( uBlue, p & 63, 0 ).xy;
  float n1 = fract( bn.x + uNoise.x ), n2 = fract( bn.y + uNoise.y );
  float range = 0.6 * radius, mul = -1.0 / range, add = ( radius - range ) / range + 1.0;
  vec3 W = ( uToWorld * vec4( P, 1.0 ) ).xyz, Nw = mat3( uToWorld ) * N, L = lightDir( W + Nw * 0.05 );
  float vis = 0.0, all = 0.0;
  for ( int s = 0; s < AO_SLICES; s ++ ) {
    float phi = ( float( s ) + n1 ) * PI / float( AO_SLICES );
    vec2 w = vec2( cos( phi ), sin( phi ) );
    vec3 dir = vec3( w, 0.0 ), ortho = dir - dot( dir, V ) * V, axis = normalize( cross( ortho, V ) );
    vec3 pn = N - axis * dot( N, axis );
    float len = max( length( pn ), 1e-4 ), cn = clamp( dot( pn, V ) / len, 0.0, 1.0 );
    float n = ( dot( ortho, pn ) < 0.0 ? -1.0 : 1.0 ) * acos( cn );
    float low0 = cos( n + PI * 0.5 ), low1 = cos( n - PI * 0.5 ), h0 = low0, h1 = low1;
    for ( int i = 0; i < AO_STEPS; i ++ ) {
      float t = ( float( i ) + fract( n2 + float( s + i * AO_STEPS ) * 0.6180339 ) ) / float( AO_STEPS );
      vec2 o = round( w * ( px * t * t + 1.2 ) );
      for ( int side = 0; side < 2; side ++ ) {
        vec2 q = gl_FragCoord.xy + ( side == 0 ? o : -o );
        if ( q.x < 0.0 || q.y < 0.0 || q.x >= uView.x || q.y >= uView.y ) continue;
        float qs = texelFetch( uZ, ivec2( q ), 0 ).r;
        vec3 d = place( q * uView.zw, abs( qs ) ) - P;
        float l = length( d ), k = clamp( l * mul + add, 0.0, 1.0 );
        if ( zs < 0.0 && qs < 0.0 ) k *= uStatic;
        float c = dot( d / max( l, 1e-5 ), V );
        if ( side == 0 ) h0 = max( h0, mix( low0, c, k ) ); else h1 = max( h1, mix( low1, c, k ) );
      }
    }
    float sn = sin( n );
    vec2 l = vec2( dot( L, V ), dot( L, normalize( ortho ) ) );
    vis += len * ( arc( -acos( clamp( h1, -1.0, 1.0 ) ), n, cn, sn, l ) + arc( acos( clamp( h0, -1.0, 1.0 ) ), n, cn, sn, l ) );
    all += len * ( cn + n * sn + ( 2.0 * l.x * cn + 4.0 * l.y * sn ) / 3.0 );             // the same with both horizons on the surface itself
  }
  vis = clamp( vis / max( all, 1e-4 ), 0.0, 1.0 );        // against the same slices without anything in the way: open surfaces get exactly 1
  vis = pow( vis, uPower );
  #if AO_CONTACT > 0
    vis *= contactShade( p, P, N, L, z, zs );
  #endif
  float left = groundLeft( W, Nw.y );
  vis = min( vis, left ) * max( left, 1.0 );
  if ( uGlassN > 0 && z < 8.0 ) vis *= glassShade( P, N, L );
  o0 = vec4( mix( 1.0, vis, smoothstep( 120.0, 60.0, z ) ), z, 0.0, 1.0 );
}
`;

const BLUR = /* glsl */`
${FS_COMMON}
uniform highp sampler2D uAo;
uniform ivec2 uStep;
void main() {
  ivec2 p = ivec2( gl_FragCoord.xy ), m = textureSize( uAo, 0 ) - 1;
  vec2 c = texelFetch( uAo, p, 0 ).rg;
  // slope of the surface along the blur direction: neighbours on the same plane count, others do not
  float zl = texelFetch( uAo, clamp( p - uStep, ivec2( 0 ), m ), 0 ).g, zr = texelFetch( uAo, clamp( p + uStep, ivec2( 0 ), m ), 0 ).g;
  float g = abs( zr - c.g ) < abs( c.g - zl ) ? zr - c.g : c.g - zl;
  float sum = c.r, w = 1.0, tol = 1.0 / ( 0.012 * c.g + 0.002 );
  for ( int i = -2; i <= 2; i ++ ) {
    if ( i == 0 ) continue;
    vec2 s = texelFetch( uAo, clamp( p + uStep * i, ivec2( 0 ), m ), 0 ).rg;
    float k = exp( -float( i * i ) * 0.22 ) * max( 0.0, 1.0 - abs( s.g - c.g - g * float( i ) ) * tol );
    sum += s.r * k; w += k;
  }
  o0 = vec4( sum / w, c.g, 0.0, 1.0 );
}
`;

const COMPOSITE = /* glsl */`
${FS_COMMON}
${FS_REFLECT}
uniform highp sampler2D uRest;
uniform highp sampler2D uOcc;
uniform highp sampler2D uAo;
uniform vec4 uView;            // size and 1 / size of the half resolution target
uniform float uOn;
uniform highp sampler2D uFound;        // screen-space reflections: light, how sure
uniform highp sampler2D uNormal;       // z = roughness, w = flag and reflectance
uniform float uFoundOn;                    // share of the long rays, 0..1: in a running picture they come slowly, a few of them alone are a pattern of small squares on every glossy floor
uniform vec4 uLens;                    // tan of the half angles, jitter in ndc
uniform ivec3 uPick;                   // which pixel of a block the reflections were traced for, size of a block
uniform vec4 uNoise;
uniform sampler2D uBlue;
uniform float uTouch;                  // metres that touching things are looked for along the mirrored ray, 0 = off
uniform mat4 uToWorld;                 // from view space
${GLSL_OUTSIDE}

vec3 place( vec2 px, vec2 size, float z ) { return vec3( ( px / size * 2.0 - 1.0 - uLens.zw ) * uLens.xy * z, -z ); }

/**
 * What stands right on a surface hides the room from it: the foot of a mug on the counter, the panel above a ledge. The room probe cannot
 * know that, so a short ray is followed in the full picture, in motion too. Returns the light found there, a = how sure.
 */
vec4 touching( ivec2 p, float z, vec3 N, float rough ) {
  vec2 size = vec2( textureSize( uOcc, 0 ) );
  vec3 P = place( gl_FragCoord.xy, size, z ), V = normalize( P );
  vec3 n = fract( texelFetch( uBlue, ( p + 37 ) & 63, 0 ).xyz + uNoise.xyz );          // blue noise: what is left of it after some pictures is even, a formula leaves a weave around every foot
  vec3 R = roughReflect( V, N, rough, vec2( n.x * mix( 0.5, 1.0, uFoundOn ), n.y ) );        // in motion there is no time to average the wide rays
  P += N * ( 0.0015 + 0.0015 * z );
  float reach = R.z > 0.0 ? min( uTouch, 0.5 * z / R.z ) : uTouch;
  vec3 E = P + R * reach;
  vec2 a = ( P.xy / ( -P.z * uLens.xy ) + uLens.zw ) * 0.5 + 0.5, b = ( E.xy / ( -E.z * uLens.xy ) + uLens.zw ) * 0.5 + 0.5;
  float len = length( ( b - a ) * size ), za = 1.0 / -P.z, zb = 1.0 / -E.z, last = z;
  if ( len < 1.5 ) return vec4( 0.0 );
  for ( int i = 0; i < 8; i ++ ) {
    float s = ( float( i ) + 0.3 + 0.7 * n.z ) / 8.0, t = max( s * s, ( 1.3 + float( i ) ) / len );
    if ( t > 1.0 ) break;
    vec2 q = mix( a, b, t );
    if ( q.x <= 0.0 || q.y <= 0.0 || q.x >= 1.0 || q.y >= 1.0 ) break;
    ivec2 at = ivec2( q * size );
    vec4 o = texelFetch( uOcc, at, 0 );
    float zr = 1.0 / mix( za, zb, t ), over = zr - o.a;
    if ( o.a > 0.0 && over > 0.001 * zr && over < 0.03 + 0.01 * zr + abs( zr - last ) * 1.5 ) {
      vec3 there = octDecodeN( texelFetch( uNormal, at, 0 ).xy );
      // the relief of a wood joint leans so far that the mirrored ray goes down into the floor and finds the floor itself: dark dots along every joint
      if ( dot( there, R ) > -0.04 || dot( there, N ) > 0.8 ) return vec4( 0.0 );
      return vec4( min( texelFetch( uRest, at, 0 ).rgb + o.rgb, vec3( 40.0 ) ), 1.0 - smoothstep( 0.5, 1.0, t ) );
    }
    last = zr;
  }
  return vec4( 0.0 );
}

/** Indoors: what lies behind a window is held back. z = 0: sky. */
vec3 throughWindow( vec3 c, float z ) {
  if ( uIndoors <= 0.0 ) return c;
  return z <= 0.0 || isOutside( ( uToWorld * vec4( place( gl_FragCoord.xy, vec2( textureSize( uRest, 0 ) ), z ), 1.0 ) ).xyz ) ? heldBack( c ) : c;
}

void main() {
  ivec2 p = ivec2( gl_FragCoord.xy );
  vec4 rest = texelFetch( uRest, p, 0 );
  bool keep = rest.a < 0.0;            // brushed metal, screens: their own reflection stays, the long rays are not asked (glsl.js, HL_KEEP)
  rest.a = abs( rest.a );
  vec3 c = rest.rgb;
  vec4 occ = texelFetch( uOcc, p, 0 );
  float ao = 1.0;
  // the reflection of the room probe, with its colour: what is not baked light is nearly always this (or the sun, which outshines it)
  vec3 mirrored = rest.rgb * min( rest.a / max( lum( rest.rgb ), 1e-6 ), 1.0 );
  if ( uOn > 0.5 && occ.a > 0.0 ) {
    vec2 h = gl_FragCoord.xy * 0.5 - 0.5, f = fract( h );
    ivec2 b = ivec2( floor( h ) ), m = ivec2( uView.xy ) - 1;
    float sum = 0.0, w = 0.0, best = 1e9, near = 1.0, tol = 1.0 / ( 0.02 * occ.a + 0.003 );
    for ( int i = 0; i < 4; i ++ ) {
      ivec2 o = ivec2( i & 1, i >> 1 );
      vec2 s = texelFetch( uAo, clamp( b + o, ivec2( 0 ), m ), 0 ).rg;
      float d = abs( s.g - occ.a ), k = ( o.x == 1 ? f.x : 1.0 - f.x ) * ( o.y == 1 ? f.y : 1.0 - f.y );
      k = ( k + 0.02 ) * max( 0.0, 1.0 - d * tol );
      sum += s.r * k; w += k;
      if ( d < best ) { best = d; near = s.r; }
    }
    ao = w > 0.01 ? sum / w : near;
    // light bounces in corners: brighter surfaces lose less (multi-bounce fit for an albedo of 0.3)
    ao = max( ao, ( ( ao * 0.2797 - 0.7968 ) * ao + 1.5169 ) * ao );
  }
  c += occ.rgb * ao;
  if ( rest.a <= 0.0 || occ.a <= 0.0 ) { o0 = vec4( throughWindow( c, occ.a ), 1.0 ); return; }
  vec4 g = texelFetch( uNormal, p, 0 ), f = vec4( 0.0 );
  c -= mirrored;                                                              // comes back below, darker in corners or replaced
  mirrored *= mix( 1.0, ao, smoothstep( 0.08, 0.45, g.b ) );
  vec3 n0 = octDecodeN( g.xy );
  if ( uFoundOn > 0.0 && ! keep ) {
    ivec2 b = p / uPick.z, q = min( b * uPick.z + uPick.xy, textureSize( uOcc, 0 ) - 1 );
    f = texelFetch( uFound, b, 0 );
    if ( q != p && abs( texelFetch( uOcc, q, 0 ).a - occ.a ) > 0.01 * occ.a + 0.002 ) f.a = 0.0;           // that pixel shows something else
    f.rgb *= f.a;
    float reach = floor( smoothstep( 0.1, 0.5, g.b ) * 6.0 / float( uPick.z ) + 0.5 ), taps = 1.0;
    if ( reach > 0.0 ) {
      // satin surfaces: the rays of the neighbours belong to the same soft reflection. Other neighbours in every frame, so that a still
      // averages a whole disc and not the same seven pixels
      ivec2 last = textureSize( uFound, 0 ) - 1;
      for ( int i = 0; i < 6; i ++ ) {
        float a = ( float( i ) + uNoise.x * 6.0 ) * 1.0471976, r = max( reach * sqrt( fract( uNoise.y + float( i ) * 0.618034 ) ), 0.8 );
        ivec2 t = clamp( b + ivec2( round( vec2( cos( a ), sin( a ) ) * r ) ), ivec2( 0 ), last ), at = min( t * uPick.z + uPick.xy, textureSize( uOcc, 0 ) - 1 );
        vec4 gn = texelFetch( uNormal, at, 0 );
        if ( abs( texelFetch( uOcc, at, 0 ).a - occ.a ) > 0.03 * occ.a || dot( octDecodeN( gn.xy ), n0 ) < 0.97 || abs( gn.b - g.b ) > 0.15 ) continue;
        vec4 s = texelFetch( uFound, t, 0 );
        f += vec4( s.rgb * s.a, s.a ); taps += 1.0;
      }
    }
    f.rgb /= max( f.a, 1e-4 ); f.a *= uFoundOn / taps;
  }
  float F = mod( floor( g.a * 255.0 + 0.5 ), 128.0 ) / 127.0;
  vec3 total = c + mirrored;
  if ( uTouch > 0.0 && g.b < 0.6 && occ.a < 12.0 && rest.a > 0.02 * lum( total ) ) {
    vec4 t = touching( p, occ.a, n0, g.b );
    t.a *= smoothstep( 0.6, 0.45, g.b ) * smoothstep( 12.0, 8.0, occ.a );
    // metals colour what they reflect; at flat angles everything reflects much, but without a colour (the long rays bring theirs along)
    vec3 V = normalize( place( gl_FragCoord.xy, vec2( textureSize( uRest, 0 ) ), 1.0 ) );
    t.rgb *= mix( vec3( 1.0 ), total / max( lum( total ), 1e-5 ), smoothstep( 0.2, 0.5, F - pow( 1.0 - clamp( - dot( n0, V ), 0.0, 1.0 ), 5.0 ) ) );
    if ( t.a > 0.0 ) f = vec4( mix( f.rgb, t.rgb, t.a / max( t.a + f.a * ( 1.0 - t.a ), 1e-4 ) ), t.a + f.a * ( 1.0 - t.a ) );
  }
  if ( f.a > 0.0 ) {
    // the ray saw the real thing: it replaces the light of the room probe
    vec3 add = f.rgb * F * f.a;
    // a rare very bright ray on a rough surface would only be a speck
    add *= min( 1.0, mix( 40.0, 8.0, smoothstep( 0.1, 0.35, g.b ) ) * lum( total ) / max( lum( add ), 1e-5 ) );
    mirrored = mirrored * ( 1.0 - f.a ) + add;
  }
  o0 = vec4( throughWindow( max( c, vec3( 0.0 ) ) + mirrored, occ.a ), 1.0 );
}
`;

const _p = new THREE.Vector3();
const vec4s = () => Array.from({ length: GLASSES }, () => new THREE.Vector4());

/** Capsule along the longest side of the box of a geometry (local space): {a, b, mid, radius, round}. round: a vessel and not a pane or a tray. */
function capsule(geometry) {
  if (!geometry.boundingBox) geometry.computeBoundingBox();
  const mid = geometry.boundingBox.getCenter(new THREE.Vector3()), s = geometry.boundingBox.getSize(_p).toArray().map((x) => x / 2);
  const long = s.indexOf(Math.max(...s)), radius = (s[0] + s[1] + s[2] - s[long]) / 2, reach = Math.max(s[long] - radius, 0), a = mid.clone(), b = mid.clone();
  a.setComponent(long, mid.getComponent(long) - reach); b.setComponent(long, mid.getComponent(long) + reach);
  const [thin, wide] = s.filter((_, i) => i !== long).sort((x, y) => x - y);
  return { a, b, mid, radius, round: thin > wide * 0.6 };
}

const OFFSETS = [[0, 0], [1, 1], [1, 0], [0, 1]];

export class AmbientOcclusion {
  /** field: lightfield.js, ground: groundshade.js, outside: outside.js */
  constructor(fs, blue, field, ground, outside) {
    this.fs = fs;
    this.on = true;
    this.noContact = false;          // '?no=contact'
    const offset = { value: new THREE.Vector2() }, view = { value: new THREE.Vector4() }, normal = { value: null };
    this.depth = fsMaterial('aoDepth', DEPTH, { uDepth: { value: null }, uNormal: normal, uOffset: offset, uNearFar: { value: new THREE.Vector2() } });
    this.gtao = fsMaterial('gtao', GTAO, {
      uZ: { value: null }, uNormal: normal, uBlue: { value: blue }, uOffset: offset, uProj: { value: new THREE.Vector4() }, uView: view, uCenter: { value: new THREE.Vector2() },
      uNoise: { value: new THREE.Vector4() }, uStatic: { value: LOOK.aoStatic }, uPower: { value: LOOK.aoPower }, uToWorld: { value: new THREE.Matrix4() }, uGlassA: { value: vec4s() }, uGlassB: { value: vec4s() }, uGlassN: { value: 0 }, uContact: { value: new THREE.Vector2(LOOK.contact, LOOK.contactReach) }, ...field.uniforms, ...ground.uniforms,
    }, { AO_SLICES: 2, AO_STEPS: 3, AO_CONTACT: 0 });
    this.blur = fsMaterial('aoBlur', BLUR, { uAo: { value: null }, uStep: { value: new THREE.Vector2(1, 0) } });
    this.composite = fsMaterial('composite', COMPOSITE, { uRest: { value: null }, uOcc: { value: null }, uAo: { value: null }, uView: view, uOn: { value: 1 }, uFound: { value: null }, uNormal: { value: null }, uFoundOn: { value: 0 }, uLens: { value: new THREE.Vector4() }, uPick: { value: new THREE.Vector3(0, 0, 1) }, uNoise: { value: new THREE.Vector4() }, uBlue: { value: blue }, uTouch: { value: LOOK.touch }, uToWorld: { value: new THREE.Matrix4() }, ...outside.uniforms });
    this.view = view.value; this.offset = offset.value;
    this.z = this.a = this.b = null;
    this.near = []; this.close = []; this.askIn = 0; this.asked = -1; this.askedAt = new THREE.Vector3(1e9, 0, 0); this.kinds = new Map();
  }

  /** Glasses that stand near the camera, as capsules. list: entries of the scene index with a transparent material. */
  glasses(list, camera, shown) {
    const u = this.gtao.uniforms, near = this.near, eye = camera.position, away = (e) => _p.copy(e.capsule.mid).applyMatrix4(e.mesh.matrixWorld).distanceToSquared(eye); let n = 0;
    near.length = 0;
    // nearly a thousand transparent things are in the house, one or two dozen of them glasses near by: which ones is asked every 20 pictures, when one walks or when the list is another one
    if (--this.askIn < 0 || list.length !== this.asked || eye.distanceToSquared(this.askedAt) > 0.25) {
      this.askIn = 20; this.asked = list.length; this.askedAt.copy(eye); this.close.length = 0;
      for (const e of list) {
        const o = e.mesh; if (!e.glassy || !o.isMesh || o.isBatchedMesh || o.isInstancedMesh || !o.geometry.attributes.position) continue;
        const c = e.capsule || (e.capsule = capsule(o.geometry)); if (c.round && c.radius <= 0.14 && c.radius >= 0.012 && away(e) < 36) this.close.push(e);
      }
    }
    for (const e of this.close) { if (!e.capsule) continue; const d = away(e); if (d > 16 || !shown(e.mesh)) continue; e.distance = d; near.push(e); }
    if (near.length > GLASSES) { near.sort((a, b) => a.distance - b.distance); near.length = GLASSES; }
    for (const e of near) {
      const c = e.capsule, m = e.mesh.matrixWorld, A = u.uGlassA.value[n], B = u.uGlassB.value[n++];
      _p.copy(c.a).applyMatrix4(m).applyMatrix4(camera.matrixWorldInverse); A.set(_p.x, _p.y, _p.z, c.radius);
      _p.copy(c.b).applyMatrix4(m).applyMatrix4(camera.matrixWorldInverse); B.set(_p.x, _p.y, _p.z, LOOK.aoGlass);
    }
    u.uGlassN.value = n;
  }

  configure(q) {
    this.gtao = this.kind(q); this.composite.uniforms.uTouch.value = q.touch ?? LOOK.touch;
  }
  /** The shader of a level. Each is kept: going from one level to another and back builds nothing (index.js orders all of them early). They share their uniforms. */
  kind(q) {
    const contact = this.noContact ? 0 : q.contact || 0, d = { AO_SLICES: q.ao[0], AO_STEPS: q.ao[1], AO_CONTACT: contact }, key = Object.values(d).join();
    let m = this.kinds.get(key); if (!m) this.kinds.set(key, (m = fsMaterial('gtao', GTAO, this.gtao.uniforms, d))); return m;
  }

  resize(w, h) {
    for (const t of [this.z, this.a, this.b]) if (t) t.dispose();
    const W = Math.ceil(w / 2), H = Math.ceil(h / 2);
    this.z = target(W, H, { type: THREE.FloatType, format: THREE.RedFormat, filter: THREE.NearestFilter, name: 'aoZ' });
    this.a = target(W, H, { format: THREE.RGFormat, filter: THREE.NearestFilter, name: 'aoA' });
    this.b = target(W, H, { format: THREE.RGFormat, filter: THREE.NearestFilter, name: 'aoB' });
    this.view.set(W, H, 1 / W, 1 / H);
  }

  /** main: render target with [rest, occludable + view z, normal...] and a depth texture. noise: vec4 that changes every frame. */
  render(main, camera, jitterNdc, noise, frame) {
    if (!this.on) return;
    const o = OFFSETS[frame & 3], u = this.gtao.uniforms, P = camera.projectionMatrix.elements;
    this.offset.set(o[0], o[1]);
    this.depth.uniforms.uDepth.value = main.depthTexture; this.depth.uniforms.uNormal.value = main.textures[2];
    this.depth.uniforms.uNearFar.value.set(camera.near, camera.far);
    this.fs.render(this.depth, this.z);
    u.uZ.value = this.z.texture;
    u.uProj.value.set(1 / P[0], 1 / P[5], this.view.y * 0.5 * P[5], LOOK.aoRadius);
    u.uCenter.value.copy(jitterNdc); u.uNoise.value.copy(noise); u.uToWorld.value.copy(camera.matrixWorld);
    this.fs.render(this.gtao, this.a);
    const b = this.blur.uniforms;
    b.uAo.value = this.a.texture; b.uStep.value.set(1, 0); this.fs.render(this.blur, this.b);
    b.uAo.value = this.b.texture; b.uStep.value.set(0, 1); this.fs.render(this.blur, this.a);
  }

  /** Puts the light back together into `out` (which may share the depth buffer of main: depth is not read here). reflections: texture of ssr.js or null, pick: its pixel pattern. */
  combine(main, out, camera, jitterNdc, noise, reflections = null, pick = null, share = 1) {
    const u = this.composite.uniforms, P = camera.projectionMatrix.elements;
    u.uLens.value.set(1 / P[0], 1 / P[5], jitterNdc.x, jitterNdc.y); u.uNoise.value.copy(noise); u.uToWorld.value.copy(camera.matrixWorld);
    u.uRest.value = main.textures[0]; u.uOcc.value = main.textures[1]; u.uAo.value = this.a.texture; u.uOn.value = this.on ? 1 : 0;
    u.uFound.value = reflections; u.uFoundOn.value = reflections ? share : 0; if (pick) u.uPick.value.copy(pick); u.uNormal.value = main.textures[2];
    this.fs.render(this.composite, out);
  }
}
