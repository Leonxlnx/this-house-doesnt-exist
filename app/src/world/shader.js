// The world patch: baked light (sky + up to 12 light groups), probe volumes and packed ORM textures for every world material.
// Written against the shader chunks of three r188. Texture units used here: orm (shared with roughnessMap), 2 lightmaps, 2 probe volumes.
import * as THREE from 'three';

export const MAX_GROUPS = 12;

// HS_KIN: things of several materials in one BatchedMesh. Its table of colours holds for every member the colour, and in the fourth number roughness for
// texture 0 and 1 and metal, 8 bits each (materials.js, paint()).
// HS_FAR: things of many materials in one BatchedMesh, seen from farther away (distant.js). The first number of its table of colours is the line of the material in uHsFarTab: colour and
// packed numbers as above | layers in the three stacks, sheen or light through a leaf | relief, occlusion, metal from the picture, leaf | how much of a layer is one picture (3 x 2), alpha.
const VERTEX_PARS = /* glsl */`
varying vec3 vHsW;
#ifdef HS_FAR
  uniform highp sampler2D uHsFarTab;
  flat varying vec4 vHsFar;
  flat varying vec4 vHsFarK;
  flat varying float vHsFarA;
#endif
#if defined( HS_KIN ) && defined( USE_BATCHING_COLOR )
  varying vec3 vHsKin;
#endif
#ifdef HS_LM
  #ifndef USE_UV1
    attribute vec2 uv1;
  #endif
  varying vec2 vHsLm;
#endif
`;

const VERTEX_FAR = /* glsl */`
#include <uv_vertex>
#ifdef HS_FAR
  int hsRow = int( getBatchingColor( getIndirectIndex( gl_DrawID ) ).r + 0.5 );
  vec4 hsF0 = texelFetch( uHsFarTab, ivec2( 0, hsRow ), 0 ), hsF3 = texelFetch( uHsFarTab, ivec2( 3, hsRow ), 0 ), hsF4 = texelFetch( uHsFarTab, ivec2( 4, hsRow ), 0 );
  vHsFar = texelFetch( uHsFarTab, ivec2( 1, hsRow ), 0 ); vHsFarK = texelFetch( uHsFarTab, ivec2( 2, hsRow ), 0 ); vHsFarA = hsF4.z;
  vMapUv = uv * hsF3.xy; vNormalMapUv = uv * hsF3.zw; vRoughnessMapUv = uv * hsF4.xy;
#endif
`;

const VERTEX_KIN = /* glsl */`
#ifdef HS_FAR
  vColor = vec4( hsF0.rgb * ( 1.0 + fract( hsMember ) ), hsF0.a );      // richer()
#else
#include <color_vertex>
#endif
#if defined( HS_KIN ) && defined( USE_BATCHING_COLOR )
{
  float hsK = floor( vColor.a + 0.5 );
  vHsKin = vec3( floor( hsK / 65536.0 ), mod( floor( hsK / 256.0 ), 256.0 ), mod( hsK, 256.0 ) ) / 255.0; vColor.a = 1.0;
}
#endif
`;

const VERTEX_MAIN = /* glsl */`
#include <project_vertex>
{
  vec4 hsP = vec4( transformed, 1.0 );
  #ifdef USE_BATCHING
    hsP = batchingMatrix * hsP;
  #endif
  #ifdef USE_INSTANCING
    hsP = instanceMatrix * hsP;
  #endif
  vHsW = ( modelMatrix * hsP ).xyz;
}
#ifdef HS_LM
  vHsLm = uv1;
#endif
`;

const FRAGMENT_PARS = /* glsl */`
varying vec3 vHsW;
#ifdef HS_FAR
  uniform highp sampler2DArray uHsFarCol, uHsFarNrm, uHsFarOrm;
  flat varying vec4 vHsFar;
  flat varying vec4 vHsFarK;
  flat varying float vHsFarA;
#endif
#if defined( HS_KIN ) && defined( USE_COLOR_ALPHA )
  varying vec3 vHsKin;
#endif
uniform vec4 uHsOrm;              // roughness for texture 0 and 1, 1 = metalness comes from the texture, strength of the material occlusion
uniform vec3 uHsTint;             // colour of glass and water (transmitted light)
#if defined( HS_LEAF ) && defined( HS_FAR )
  #define uHsLeaf vHsFarK.w
#elif defined( HS_LEAF )
  uniform float uHsLeaf;          // share of the light that comes through from the back
#endif
#ifdef HS_LM
  varying vec2 vHsLm;
  uniform sampler2D uLmSky;
  uniform vec3 uLmSkyK;           // scale * daylight weight * tint
  uniform highp sampler2DArray uLmGrp;
  uniform vec4 uLmLv;             // scale * level per light group, the first four
  uniform vec4 uLmLw;             // the next four
  uniform vec4 uLmLx;             // and the last
  uniform vec2 uLmLin;            // 1 = the map holds linear values (HDR), 0 = square roots. x: sky, y: groups
  uniform float uHsMix;           // 0 = lightmap (rest pose), 1 = probes (moved away)
#endif
#ifndef HS_ENV
  uniform highp sampler3D uShTex, uShTexB;
  uniform vec3 uShO, uShI, uShN, uShOB, uShIB, uShNB;   // origin, 1 / step, count
  uniform vec4 uShPlane;          // doorway plane, scaled: -1 = fully this room, 1 = fully the next one
  // One texture holds 7 blocks along z: rgb linear parts (3), rgb quadratic parts (3), last quadratic term.
  vec3 hsVolume( highp sampler3D t, vec3 o, vec3 inv, vec3 cnt, vec3 w, vec3 n ) {
    vec3 g = clamp( ( w - o ) * inv, vec3( 0.0 ), cnt - 1.0 ) + 0.5;
    vec2 uv = g.xy / cnt.xy; float z = g.z / ( cnt.z * 7.0 ); const float S = 1.0 / 7.0;
    vec4 n1 = vec4( n, 1.0 ), q = vec4( n.x * n.y, n.y * n.z, 3.0 * n.z * n.z - 1.0, n.x * n.z );
    vec3 r = vec3( dot( textureLod( t, vec3( uv, z ), 0.0 ), n1 ), dot( textureLod( t, vec3( uv, z + S ), 0.0 ), n1 ), dot( textureLod( t, vec3( uv, z + S * 2.0 ), 0.0 ), n1 ) );
    r += vec3( dot( textureLod( t, vec3( uv, z + S * 3.0 ), 0.0 ), q ), dot( textureLod( t, vec3( uv, z + S * 4.0 ), 0.0 ), q ), dot( textureLod( t, vec3( uv, z + S * 5.0 ), 0.0 ), q ) );
    r += textureLod( t, vec3( uv, z + S * 6.0 ), 0.0 ).rgb * ( n.x * n.x - n.y * n.y );
    return max( r, vec3( 0.0 ) );
  }
  // Light from the probes of this room, across a doorway blended into the next one. The point is pushed off the surface,
  // so the two sides of a door take the light of their own room.
  vec3 hsProbe( vec3 w, vec3 n ) {
    vec3 p = w + n * 0.06;
    float t = smoothstep( -1.0, 1.0, dot( uShPlane.xyz, w + n * 0.14 ) + uShPlane.w );
    vec3 r = vec3( 0.0 );
    if ( t < 0.999 ) r = hsVolume( uShTex, uShO, uShI, uShN, p, n ) * ( 1.0 - t );
    if ( t > 0.001 ) r += hsVolume( uShTexB, uShOB, uShIB, uShNB, p, n ) * t;
    return r;
  }
  // How much more light comes from direction a than from b (linear part only): bends the lightmap with the normal map.
  float hsBend( vec3 w, vec3 a, vec3 b ) {
    vec3 g = clamp( ( w + b * 0.1 - uShO ) * uShI, vec3( 0.0 ), uShN - 1.0 ) + 0.5;
    vec2 uv = g.xy / uShN.xy; float z = g.z / ( uShN.z * 7.0 ); const float S = 1.0 / 7.0;
    vec4 c = textureLod( uShTex, vec3( uv, z ), 0.0 ) * 0.2126 + textureLod( uShTex, vec3( uv, z + S ), 0.0 ) * 0.7152 + textureLod( uShTex, vec3( uv, z + S * 2.0 ), 0.0 ) * 0.0722;
    float floorV = c.w * 0.25 + 1e-5;
    return clamp( max( dot( c, vec4( a, 1.0 ) ), floorV ) / max( dot( c, vec4( b, 1.0 ) ), floorV ), 0.45, 1.6 );
  }
#else
  uniform vec3 uSkySh[ 9 ];       // sky light outdoors, already convolved, / pi
  vec3 hsSky( vec3 n ) {
    vec3 r = uSkySh[ 0 ] + uSkySh[ 1 ] * n.y + uSkySh[ 2 ] * n.z + uSkySh[ 3 ] * n.x + uSkySh[ 4 ] * ( n.x * n.y ) + uSkySh[ 5 ] * ( n.y * n.z )
      + uSkySh[ 6 ] * ( 3.0 * n.z * n.z - 1.0 ) + uSkySh[ 7 ] * ( n.x * n.z ) + uSkySh[ 8 ] * ( n.x * n.x - n.y * n.y );
    return max( r, vec3( 0.0 ) );
  }
#endif
float hsAO;
vec3 hsIrr;
`;

const ROUGHNESS = /* glsl */`
float roughnessFactor = roughness;
vec3 hsOrm = vec3( 1.0 );
#ifdef HS_FAR
  hsOrm = texture( uHsFarOrm, vec3( vRoughnessMapUv, vHsFar.z ) ).rgb;
  hsAO = mix( 1.0, hsOrm.r, vHsFarK.y );
#else
#ifdef USE_ROUGHNESSMAP
  hsOrm = texture2D( roughnessMap, vRoughnessMapUv ).rgb;
#endif
hsAO = mix( 1.0, hsOrm.r, uHsOrm.w );
#endif
#if defined( HS_KIN ) && defined( USE_COLOR_ALPHA )
  roughnessFactor *= mix( vHsKin.x, vHsKin.y, hsOrm.g );
#else
  roughnessFactor *= mix( uHsOrm.x, uHsOrm.y, hsOrm.g );
#endif
`;

const METALNESS = /* glsl */`
#ifdef HS_FAR
float metalnessFactor = metalness * mix( 1.0, hsOrm.b, vHsFarK.z );
#else
float metalnessFactor = metalness * mix( 1.0, hsOrm.b, uHsOrm.z );
#endif
#if defined( HS_KIN ) && defined( USE_COLOR_ALPHA )
  metalnessFactor *= vHsKin.z;
#endif
`;

const LIGHT = /* glsl */`
// @hs:maps
vec3 hsN = transformNormalByInverseViewMatrix( geometryNormal, viewMatrix );
vec3 hsNg = transformNormalByInverseViewMatrix( nonPerturbedNormal, viewMatrix );
#ifdef HS_LM
{
  hsIrr = vec3( 0.0 ); float hsK = uHsMix;
  #ifdef HS_GATE                  // a door to the outside: its light map was baked in the dark on the outer side
    hsK = max( hsK, smoothstep( -1.0, 1.0, dot( uShPlane.xyz, vHsW + hsNg * 0.14 ) + uShPlane.w ) );
  #endif
  if ( hsK < 0.999 ) {
    vec3 t = texture2D( uLmSky, vHsLm ).rgb; hsIrr = mix( t * t, t, uLmLin.x ) * uLmSkyK;
    if ( uLmLv.x > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 0.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLv.x; }
    if ( uLmLv.y > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 1.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLv.y; }
    if ( uLmLv.z > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 2.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLv.z; }
    if ( uLmLv.w > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 3.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLv.w; }
    if ( uLmLw.x > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 4.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLw.x; }
    if ( uLmLw.y > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 5.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLw.y; }
    if ( uLmLw.z > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 6.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLw.z; }
    if ( uLmLw.w > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 7.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLw.w; }
    if ( uLmLx.x > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 8.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLx.x; }
    if ( uLmLx.y > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 9.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLx.y; }
    if ( uLmLx.z > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 10.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLx.z; }
    if ( uLmLx.w > 0.0 ) { t = texture( uLmGrp, vec3( vHsLm, 11.0 ) ).rgb; hsIrr += mix( t * t, t, uLmLin.y ) * uLmLx.w; }
    #ifdef HS_DIR
      hsIrr *= hsBend( vHsW, hsN, hsNg );
    #endif
  }
  if ( hsK > 0.001 ) hsIrr = mix( hsIrr, hsProbe( vHsW, hsN ), hsK );
}
#elif defined( HS_ENV )
  hsIrr = hsSky( hsN );
#else
  hsIrr = hsProbe( vHsW, hsN );
#endif
#ifdef HS_LEAF
  #ifdef HS_ENV
    hsIrr = mix( hsIrr, hsSky( - hsN ), uHsLeaf );
  #else
    hsIrr = mix( hsIrr, hsProbe( vHsW, - hsN ), uHsLeaf );
  #endif
#endif
irradiance += hsIrr * PI;
`;

const AO = /* glsl */`
float hsScreenAO = 1.0;
// @hs:ao
{
  float hsOcc = hsAO * hsScreenAO;
  reflectedLight.indirectDiffuse *= computeMultiBounceOcclusion( hsOcc, material.diffuseContribution );
  float hsNoV = saturate( dot( geometryNormal, geometryViewDir ) );
  reflectedLight.indirectSpecular *= computeMultiBounceOcclusion( computeSpecularOcclusion( hsNoV, hsOcc, material.roughness ), material.specularColorBlended );
  #ifdef USE_CLEARCOAT
    clearcoatSpecularIndirect *= computeSpecularOcclusion( saturate( dot( geometryClearcoatNormal, geometryViewDir ) ), hsOcc, material.clearcoatRoughness );
  #endif
  #ifdef USE_SHEEN
    sheenSpecularIndirect *= hsOcc;
  #endif
}
`;

/** Replaces a piece of shader text and complains when it is not there (three.js changed, or another patch ate it). */
export function swap(src, find, put, where = '') {
  if (!src.includes(find)) { console.warn(`[world shader] "${find}" not found ${where}`); return src; }
  return src.replace(find, () => put);
}

/** For HS_FAR: pictures out of the stacks. */
function stacks(src) {
  src = swap(src, '#include <map_fragment>', 'diffuseColor *= texture( uHsFarCol, vec3( vMapUv, vHsFar.x ) );\n#ifdef HS_LEAF\n  diffuseColor.a += vHsFarA;\n#endif', 'fragment');
  const relief = swap(swap(THREE.ShaderChunk.normal_fragment_maps, 'vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz', 'vec3 mapN = texture( uHsFarNrm, vec3( vNormalMapUv, vHsFar.y ) ).xyz', 'relief'), 'mapN.xy *= normalScale;', 'mapN.xy *= vec2( vHsFarK.x, - vHsFarK.x );', 'relief');
  src = swap(src, '#include <normal_fragment_maps>', relief, 'fragment');
  return swap(src, '#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n#ifdef USE_SHEEN\n  material.sheenColor *= vHsFar.w;\n#endif', 'fragment');
}

export function vertex(src, m, info) {
  if (info?.def.far) src = swap(src, '#include <uv_vertex>', VERTEX_FAR, 'vertex');
  src = swap(src, '#include <common>', `#include <common>\n${VERTEX_PARS}`, 'vertex');
  src = swap(src, '#include <color_vertex>', VERTEX_KIN, 'vertex');
  return swap(src, '#include <project_vertex>', VERTEX_MAIN, 'vertex');
}

export function fragment(src, m, info) {
  if (info?.def.far) src = stacks(src);
  src = swap(src, '#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>\n${FRAGMENT_PARS}`, 'fragment');
  src = swap(src, '#include <roughnessmap_fragment>', ROUGHNESS, 'fragment');
  src = swap(src, '#include <metalnessmap_fragment>', METALNESS, 'fragment');
  // environment maps keep their specular part, the diffuse part comes from the bake
  const maps = THREE.ShaderChunk.lights_fragment_maps.replace('irradiance += getIBLIrradiance( geometryNormal );', '');
  src = swap(src, '#include <lights_fragment_maps>', `${LIGHT}\n${maps}\n// @hs:specular\n`, 'fragment');
  src = swap(src, '#include <aomap_fragment>', AO, 'fragment');
  return swap(src, '#include <opaque_fragment>', '// @hs:out\n#include <opaque_fragment>', 'fragment');
}

/**
 * The short shader (render/quickglsl.js) for things of many materials: what it takes from uniforms there (a clear coat, light that comes through, brushed metal, light of its own, the
 * reflectance of glazed things) stands in two more columns of the table: light of its own, reflectance | coat, its roughness, light through it, brushed. print: what lies on other things and
 * is seen through (stains, letters): one output, and the picture decides how much of it is there. Throws when the text is not the one it was written for.
 */
export function richer(vs, fs, print = false) {
  const put = (s, a, b) => { if (!s.includes(a)) throw new Error(`short shader: "${a}" not found`); return s.replace(a, () => b); }, MORE = 'flat varying float vHsFarA;\n  flat varying vec4 vHsFarG, vHsFarH;';
  vs = put(vs, 'flat varying float vHsFarA;', MORE); vs = put(vs, 'vHsFarA = qF4.z;', 'vHsFarA = qF4.z; vHsFarG = texelFetch( uHsFarTab, ivec2( 5, qRow ), 0 ); vHsFarH = texelFetch( uHsFarTab, ivec2( 6, qRow ), 0 );');
  vs = put(vs, 'vQc = vec4( qF0.rgb, 1.0 );', 'vQc = vec4( qF0.rgb * ( 1.0 + fract( hsMember ) ), 1.0 );'); fs = put(fs, 'flat varying float vHsFarA;', MORE); fs = put(fs, '#define saturate( a )', '#ifdef Q_FAR\n#define qGlow vec4( vHsFarG.rgb, 0.0 )\n#define qMore vec4( 1.0, vHsFarH.xyz )\n#define qBrush vHsFarH.w\n#define qBare vHsFarG.w\n#else\n#define qBare qPlace.w\n#endif\n#define saturate( a )');
  fs = put(fs, 'f0 = qPlace.w', 'f0 = qBare'); if (!print) return [vs, fs];
  fs = put(fs, 'layout(location = 1) out highp vec4 hlOut1;', ''); fs = put(fs, 'layout(location = 2) out highp vec4 hlOut2;', ''); fs = put(fs, 'col.a += vHsFarA;', 'col.a *= vHsFarA; if ( col.a < 0.004 ) discard;');
  const at = fs.indexOf('if ( hlMode < 0.5 ) {\n    soft'); if (at < 0) throw new Error('short shader: its outputs were not found'); return [vs, `${fs.slice(0, at)}gl_FragColor = vec4( total, min( col.a, 1.0 ) );\n}\n${fs.slice(fs.indexOf('\n}', at) + 2)}`];
}

/** Factors that turn radiance coefficients into irradiance / pi, in the polynomial form of the shader. */
export const SH_K = {
  radiance: [0.282095, 0.325735, 0.325735, 0.325735, 0.273137, 0.273137, 0.078848, 0.273137, 0.136569],
  irradiance: [0.282095, 0.488603, 0.488603, 0.488603, 1.092548, 1.092548, 0.315392, 1.092548, 0.546274],
};
