// Dust, smudges and wear: one quiet layer on top of every world material. How much there is of what comes from two places: the table
// wear.json (what a material is) and one coarse field for the whole house (where a place is: does dust settle there, do hands, feet or water
// get there), computed once per room from its geometry. The detail is two tiling textures (assets-src/generated/d_wear). Dust can be wiped
// away, things that are carried off leave a clean print, and in a sun patch a few specks float. What has a cause (the grey around a handle, a
// scuff, crumbs, a drip) is not in the tiles but a single mark at its own place: wear_marks.js.
//
// While somebody walks everything solid has the short shader (quick.js), and that one knows no dust: of all this only the mirrors show something, prints and dried drops (28 Dec: 0 of 81 programs, 0 draws in kitchen and
// living room). So nothing is worked out, fetched or sent before it can be seen: a room with a mirror gets its numbers, all the others only when a program with the layer in it turns up (?no=quick, ?short=0) or in stills.
//
//   createWear(sys) -> {wipe(point, radius), strength(x), debug(n), at(point), look, stats()}      call it once, before the first room is loaded
//
// Nothing else has to be called: it listens to rooms, quality and the loop by itself. Off at quality 'low'. Three texture units.
import * as THREE from 'three';
import HOUSE from '../../../spec/house.json' with { type: 'json' };
import TABLE from './wear.json' with { type: 'json' };
import { without } from './config.js';
import { share } from '../world/uniforms.js';
import { keyOf } from '../world/frozen.js';
import { take } from '../world/made.js';
import { CELL, MARK_GLSL, MARK_UNIFORMS, palette } from './wear_marks.js';
import { createField, createReader, roomWear, tidiness } from './wear_field.js';
export { createField, roomField, tidiness } from './wear_field.js';

const KEYS = ['dust', 'smudge', 'spots', 'scratch', 'wave', 'lane', 'pill', 'touch', 'tone', 'scuff', 'fine'];
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const re = (s) => new RegExp(s, 'i');

// ================================================================ what a material is
const RULES = TABLE.rules.map(([p, v]) => [re(p), v]), OFF = re(TABLE.off), NONE = Object.freeze({}), found = new Map();
/** Numbers of the table for a material name. */
export function traits(name, type = 'standard') {
  const key = `${name}|${type}`; let t = found.get(key); if (t) return t;
  t = OFF.test(name) ? NONE : (RULES.find(([p]) => p.test(name))?.[1] ?? TABLE.types[type] ?? NONE); found.set(key, t); return t;
}

// ================================================================ shader
const VERT_PARS = /* glsl */`
#ifdef HS_WEAR
varying vec3 vWeP;                         // baked things: the place they rest at (a door keeps its smudges when it opens); loose things: their own axes
varying vec3 vWeN;
uniform mat4 uWeRest;                      // pose at rest of a part that has moved, all 0 while it rests
#endif
`;
const VERT_MAIN = /* glsl */`
#ifdef HS_WEAR
#ifdef HS_LM
if ( uWeRest[ 3 ][ 3 ] > 0.5 ) { vWeP = ( uWeRest * vec4( transformed, 1.0 ) ).xyz; vWeN = mat3( uWeRest ) * objectNormal; }
else {
  vWeP = vHsW;
  #ifdef USE_BATCHING
    vWeN = mat3( modelMatrix ) * mat3( batchingMatrix ) * objectNormal;
  #else
    vWeN = mat3( modelMatrix ) * objectNormal;
  #endif
}
#else
  vWeP = transformed; vWeN = objectNormal;
#endif
#endif
`;

/** Reading the field and the two detail layers. Also used by the mirrors. */
const FIELD = /* glsl */`
uniform highp sampler3D uWeMask;           // r dust, g hands, b feet, a water
uniform vec3 uWeMin, uWeInv;
uniform highp sampler2DArray uWeTex;       // 0: clumps, fibres, grains, drops | 1: smears, streaks, scratches as a slope | 2: pictures of single marks
uniform vec4 uWeOn;                        // strength, debug view, height of the wiped window, metres per layer of it
${MARK_UNIFORMS}
vec4 weField( vec3 p ) { vec3 q = ( p - uWeMin ) * uWeInv; return textureLod( uWeMask, vec3( q.xy, min( q.z, uWeCell.w ) ), 0.0 ); }       // the marks lie behind the end of the field
${MARK_GLSL}`;
const FRAG_PARS = /* glsl */`
#ifdef HS_WEAR
varying vec3 vWeP;
varying vec3 vWeN;
${FIELD}
uniform highp sampler2DArray uWeWipe;      // the last places somebody wiped: r way to the edge (0.5 = the edge, 1 = 8 mm inside), g height
uniform vec4 uWeWin;                       // centre x z, 1 / size, -
uniform vec4 uWeA;                         // dust, smudge, spots, scratch
uniform vec4 uWeB;                         // wave, lane, pill, touch
uniform vec4 uWeC;                         // tone, scuff, any of it, fine dust on upright gloss (below 0: a seat, polished in the middle)
uniform vec3 uWeDust;
float weCov = 0.0, weVeil = 0.0, weHaze = 0.0;
vec3 weShow = vec3( 0.0 );
#endif
`;

const FRAG_MAIN = /* glsl */`
#ifdef HS_WEAR
{
vec3 weC3 = cross( dFdx( vWeP ), dFdy( vWeP ) );
if ( uWeOn.x > 0.0 && uWeC.z > 0.0 ) {
  vec3 weNw = transformNormalByInverseViewMatrix( nonPerturbedNormal, viewMatrix ), weA3 = abs( vWeN );
  #ifdef HS_LM
    vec4 weK = weField( vWeP + normalize( vWeN ) * 0.06 );
  #else
    vec4 weK = weField( vHsW + weNw * 0.06 );
  #endif
  int weAx = weA3.y > max( weA3.x, weA3.z ) ? 1 : weA3.x > weA3.z ? 0 : 2;      // the plane the detail lies in
  vec2 weU = weAx == 1 ? vWeP.xz : weAx == 0 ? vWeP.zy : vWeP.xy;
  float weLo = 0.25 * log2( dot( weC3, weC3 ) + 1e-20 );       // size of a pixel on the surface, sharper than needed at a flat view: the picture is averaged over time
  float weOn = uWeOn.x, weBase = roughnessFactor, weGloss = ( 1.0 - weBase ) * ( 1.0 - weBase );

  // no two walls or fronts show the same part of the tiles
  weU += vec2( 0.37, 0.59 ) * floor( ( weAx == 1 ? vWeP.y : weAx == 0 ? vWeP.x : vWeP.z ) * 2.5 + 0.5 );

  // ---- dust: on faces that look up, creeping unevenly over a rounded edge
  float weD = uWeA.x * weK.r * step( 0.2, weNw.y ) * weOn, weZ = weK.a * step( 0.01, uWeA.z ) * weOn;
  vec4 weT = vec4( 0.5, 0.0, 0.0, 0.0 );
  if ( weD > 0.004 || weZ > 0.03 || uWeB.z > 0.0 || uWeC.w > 0.0 ) weT = textureLod( uWeTex, vec3( weU * vec2( 2.0, weAx == 1 || uWeA.z < 0.01 ? 2.0 : 0.9 ), 0.0 ), weLo + 11.0 );      // drops on something upright are long
  float weUp = clamp( ( weNw.y - 0.25 ) * 1.4, 0.0, 1.0 );       // on a slope (the shade of a lamp) only a breath of it stays, its lower edge is uneven
  weD *= weUp * sqrt( weUp ) * smoothstep( 0.05, 0.35, weUp + 0.3 * ( weT.r - 0.5 ) );
  if ( weD > 0.012 ) {
    vec2 weW = ( vHsW.xz - uWeWin.xy ) * uWeWin.z + 0.5;
    if ( uWeWin.z > 0.0 && all( greaterThan( weW, vec2( 0.0 ) ) ) && all( lessThan( weW, vec2( 1.0 ) ) ) ) {
      float weH = ( vHsW.y - uWeOn.z ) / uWeOn.w, weL = step( 1.0, weH );
      vec2 weS = textureLod( uWeWipe, vec3( weW, weL ), 0.0 ).rg;
      if ( weS.r > 0.1 && abs( weS.g - ( weH - weL ) ) * uWeOn.w < 0.03 ) { float weE = weS.r + ( weT.r - 0.5 ) * 0.62 + 0.25 * weT.b; weD *= 1.0 - 0.97 * smoothstep( 0.38, 0.68, weE ) + 0.40 * smoothstep( 0.20, 0.36, weE ) * smoothstep( 0.48, 0.40, weE ); }    // an edge of a few millimetres, never the same, a little pushed up beside it
    }
    float weNv = max( dot( normal, normalize( vViewPosition ) ), 0.14 ), weTh = weD * weD * ( 0.74 + 0.52 * weT.r );       // squared: a little dust is no dust, a lot is a film
    weCov = 1.0 - exp( - weTh * 1.5 / pow( weNv, 0.35 ) );             // thin film: seen flat it covers more
    weCov = max( weCov, min( weT.g * 1.2, 0.85 ) * smoothstep( 0.15, 0.55, weD ) );
    weCov = min( weCov + weT.b * 0.26 * smoothstep( 0.12, 0.7, weD ), 0.93 );
  }

  // ---- hands, cloths, shoes
  float weSm = 0.0;
  vec2 weSc = vec2( 0.0 );
  if ( uWeA.y + uWeA.w + step( 0.04, uWeC.y * weK.b ) > 0.0 ) {        // not for walls above the feet: the largest part of the picture
    vec4 weG = textureLod( uWeTex, vec3( weU * 1.25 + 0.37, 1.0 ), weLo + 10.3 );
    weSm = uWeA.y * weOn * ( weG.r * ( 0.22 + 1.10 * weK.g ) + weG.g * ( 0.26 + 0.40 * weK.g ) + 0.12 * weK.g );
    roughnessFactor += weSm * 0.46 * weGloss;
    weVeil += weSm * 0.030; weHaze += weSm * 0.2;
    weSc = ( weG.ba - 0.50196 ) * uWeA.w * weOn;
    if ( uWeA.w > 0.0 ) {
      vec2 weSl = weSc * ( weAx == 1 ? 0.10 + 0.20 * weK.b : 0.12 );
      vec3 weSw = weAx == 1 ? vec3( weSl.x, 0.0, weSl.y ) : weAx == 0 ? vec3( 0.0, weSl.y, weSl.x ) : vec3( weSl.x, weSl.y, 0.0 );
      normal = normalize( normal + ( viewMatrix * vec4( weSw, 0.0 ) ).xyz );
    }
    #ifndef HL_GLASS
      diffuseColor.rgb += weSm * 0.010 * ( 1.0 - metalnessFactor ) * ( 1.0 - diffuseColor.rgb ); diffuseColor.rgb *= 1.0 - min( weSm, 1.0 ) * 0.20 * metalnessFactor;
      if ( uWeC.y * weK.b > 0.04 && weNw.y < 0.5 ) {        // shoes leave thin dark lines, lying more than standing
        vec2 weV = vec2( 0.55, 1.9 );
        vec4 weF = textureLod( uWeTex, vec3( weU * weV + 0.11, 1.0 ), weLo + 10.1 );
        float weM = smoothstep( 0.10, 0.55, length( weF.ba - 0.50196 ) * 2.0 ) + 0.35 * smoothstep( 0.35, 0.8, weF.r );
        weM *= uWeC.y * weK.b * weOn;
        diffuseColor.rgb *= 1.0 - 0.24 * weM; roughnessFactor = mix( roughnessFactor, 0.62, 0.3 * weM );      // the ground of it, the scuffs one sees are marks
      }
    #endif
  }
  if ( weAx == 1 ) roughnessFactor += uWeB.y * weK.b * weOn * 0.15 * ( 1.0 - weBase );         // where people walk the satin is gone

  // ---- water that dried: near the tap all of it, further away only the strongest drops
  float weDr = 0.0;
  if ( weZ > 0.03 ) { float weTr = 0.80 * ( 1.0 - weZ ); weDr = uWeA.z * smoothstep( weTr, weTr + 0.34, weT.a ) * min( weZ * 2.5, 1.0 ); }
  roughnessFactor += weDr * 0.40 * weGloss; weVeil += weDr * 0.05;

  // ---- marks with a cause, each one once
  float weCl = 0.0;
  {
    vec4 weGt = vec4( 1.0, clamp( max( uWeA.y * 1.6, uWeB.w ), 0.0, 1.0 ), clamp( uWeC.y * 1.5, 0.0, 1.0 ), clamp( uWeA.z * 1.5, 0.0, 1.0 ) );
    vec3 weAt = vHsW, weFa = weNw, weCo = diffuseColor.rgb; float weMe = metalnessFactor, weRo = roughnessFactor; vec2 weVe = vec2( 0.0 );
    #ifdef HS_LM
      weAt = vWeP; weFa = normalize( vWeN );
    #endif
    weMarks( weAt, weFa, weLo, weGt, weOn, weCo, weRo, weMe, weVe, weCl );
    roughnessFactor = weRo; weVeil += weVe.x; weHaze += weVe.y;
    #ifndef HL_GLASS
      diffuseColor.rgb = weCo; metalnessFactor = weMe;
    #endif
  }
  #ifndef HL_GLASS
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.55 ), 0.14 * weDr ); metalnessFactor *= 1.0 - 0.12 * weDr;
    if ( uWeC.w > 0.0 && weNw.y < 0.9 ) {        // a screen that is off: an even breath of dust, seen where a window is mirrored in it
      float weFi = uWeC.w * weOn; diffuseColor.rgb += 0.005 * weFi * ( 0.8 + 0.4 * weT.r + 4.0 * weT.b ); roughnessFactor += weFi * ( 0.012 + 0.010 * weT.r + 0.30 * weT.b );
    }
    #ifndef HS_LM
      if ( uWeC.w < 0.0 ) { float weSe = - uWeC.w * weOn * exp( - dot( vWeP.xz, vWeP.xz ) / 0.017 ) * smoothstep( 0.6, 0.9, vWeN.y ); roughnessFactor *= 1.0 - 0.34 * weSe; diffuseColor.rgb *= 1.0 - 0.06 * weSe; }
    #endif

    // ---- paint, wood, metal, cloth
    if ( uWeB.w != 0.0 && weK.g > 0.25 ) {
      float weTo = smoothstep( 0.25, 0.95, weK.g ) * weOn, weBl = textureLod( uWeTex, vec3( weU * 0.9 + 0.23, 0.0 ), 4.0 ).r;
      if ( uWeB.w > 0.0 ) { weTo *= uWeB.w * smoothstep( 0.40, 0.60, weBl ); diffuseColor.rgb *= 1.0 - weTo * vec3( 0.050, 0.056, 0.068 ); roughnessFactor -= weTo * 0.13 * weBase; }
      else roughnessFactor *= 1.0 + 0.32 * uWeB.w * weTo;                    // polished by thousands of hands
    }
    if ( uWeC.x > 0.0 ) { float weTn = ( textureLod( uWeTex, vec3( weU * 0.37 + 0.61, 0.0 ), 4.6 ).r - 0.5 ) * uWeC.x * weOn; diffuseColor.rgb *= 1.0 + weTn * vec3( 0.36, 0.42, 0.50 ); }
    if ( uWeB.z > 0.0 ) { float weLi = uWeB.z * weOn; diffuseColor.rgb = mix( diffuseColor.rgb, min( diffuseColor.rgb * 1.35 + 0.05, vec3( 0.9 ) ), min( weLi * ( 0.30 * weT.b + 0.35 * weT.g ), 1.0 ) ); }
    if ( uWeB.x > 0.0 ) {     // a hand held trowel: a millimetre up and down over an arm's length
      vec3 weWv = 0.0024 * vec3( 0.48, 0.82, 0.34 ) * cos( dot( vWeP, vec3( 3.1, 5.3, 2.2 ) ) ) + 0.0021 * vec3( -0.76, 0.26, 0.59 ) * cos( dot( vWeP, vec3( -7.9, 2.7, 6.1 ) ) + 1.3 )
        + 0.0015 * vec3( 0.33, -0.72, 0.62 ) * cos( dot( vWeP, vec3( 4.4, -9.6, 8.3 ) ) + 4.0 );
      normal = normalize( normal + ( viewMatrix * vec4( ( weWv - weNw * dot( weWv, weNw ) ) * uWeB.x * weOn, 0.0 ) ).xyz );
    }

    // ---- the dust lies on top of all of it
    weCov *= 1.0 - weCl;
    if ( weCov > 0.0 ) {
      vec3 weDu = uWeDust * ( 0.84 + 0.32 * weT.r );       // hairs and lint are paler than the film they lie in
      diffuseColor.rgb = mix( diffuseColor.rgb, mix( weDu, min( weDu * 1.5 + 0.05, vec3( 0.78 ) ), min( weT.g * 1.6, 1.0 ) ), weCov * 0.92 );
      metalnessFactor *= 1.0 - weCov;
      roughnessFactor = mix( roughnessFactor, 0.97, 1.0 - pow( 1.0 - weCov, 2.6 ) );
    }
  #endif
  roughnessFactor = clamp( roughnessFactor, 0.0, 1.0 );
  if ( uWeOn.y > 0.5 ) weShow = uWeOn.y < 1.5 ? vec3( weK.r * smoothstep( 0.45, 0.92, weNw.y ), weK.g, weK.b ) : uWeOn.y < 2.5 ? vec3( weK.a ) : uWeOn.y < 3.5 ? vec3( weCov ) : uWeOn.y < 4.5 ? vec3( ( roughnessFactor - weBase ) * 3.0 ) : vec3( weK.r );
}
}
#endif
#include <lights_physical_fragment>
#ifdef HS_WEAR
  #ifdef USE_CLEARCOAT
    material.clearcoat *= 1.0 - weCov; material.clearcoatRoughness = min( material.clearcoatRoughness + weHaze, 1.0 );
  #endif
  #ifdef USE_SHEEN
    material.sheenColor *= 1.0 - weCov;
  #endif
#endif
`;
const FRAG_OUT = /* glsl */`
#ifdef HS_WEAR
  #ifdef HL_GLASS
    totalEmissiveRadiance += ( reflectedLight.directDiffuse + reflectedLight.indirectDiffuse ) * weVeil;      // grease and lime light up in the sun
  #endif
  if ( uWeOn.y > 0.5 ) { outgoingLight = weShow * 0.12 + 0.002; reflectedLight.indirectDiffuse = vec3( 0.0 ); reflectedLight.indirectSpecular = vec3( 0.0 ); totalEmissiveRadiance = outgoingLight; }
#endif
`;
function put(src, find, text, before, where) {
  if (!src.includes(find)) { console.warn(`[wear] "${find}" not found (${where})`); return src; }
  return src.replace(find, () => (before ? `${text}\n${find}` : `${find}\n${text}`));
}
export const wearVertex = (src) => put(put(src, 'varying vec3 vHsW;', VERT_PARS, false, 'vertex'), 'vHsW = ( modelMatrix * hsP ).xyz;\n}', VERT_MAIN, false, 'vertex');
export function wearFragment(src) {
  src = put(src, 'void main() {', FRAG_PARS, true, 'fragment');
  if (!src.includes('#include <lights_physical_fragment>')) { console.warn('[wear] no place for the layer'); return src; }
  src = src.replace('#include <lights_physical_fragment>', () => FRAG_MAIN);
  return put(src, '// @hs:out', FRAG_OUT, true, 'fragment');
}

/** Mirrors have a small shader of their own (mirrors.js). Prints blur the picture a little and catch some light. */
/** share: how much of the dried water and the smears on the glass there is (tidiness). */
function mirrorFragment(src, share = 1) {
  const a = 'c *= mix( uTint', b = 'void main() {', uses = [a, b, 'varying vec3 vW;', 'vec3 n =', 'vec3 c;', 'bool flat_', 'uniform mat4 uTexM', 'uniform sampler2D uTex;']; if (src.includes('weField') || uses.some((x) => !src.includes(x))) return null;
  return src.replace(b, () => `${FIELD}\n${b}`).replace(a, () => /* glsl */`
  if ( uWeOn.x > 0.0 ) {
    vec4 weK = weField( vW + n * 0.06 ); vec2 weU = abs( n.y ) > 0.7 ? vW.xz : abs( n.x ) > abs( n.z ) ? vW.zy : vW.xy;
    vec4 weG = texture( uWeTex, vec3( weU * 1.25 + 0.37, 1.0 ) ), weT = texture( uWeTex, vec3( weU * vec2( 2.0, 0.9 ), 0.0 ) );
    vec3 weC0 = vec3( 0.0 ); float weR = 0.0, weM = 0.0, weQ = 0.0; vec2 weV = vec2( 0.0 );
    weMarks( vW, n, log2( max( length( vV ), 0.05 ) * 0.0011 ), vec4( 1.0 ), uWeOn.x, weC0, weR, weM, weV, weQ );         // two or three places where somebody touched it, one pull of a cloth
    float weS = ${share.toFixed(3)} * uWeOn.x * ( 0.10 * weG.r + 0.07 * weG.g + 0.85 * smoothstep( 0.80 * ( 1.0 - weK.a ), 1.14 - 0.80 * weK.a, weT.a ) * min( weK.a * 2.5, 1.0 ) ) + 1.5 * weR;
    if ( weS > 0.004 ) {
      vec3 weB = c;
      if ( flat_ ) { vec4 q = uTexM * vec4( vW, 1.0 ); vec2 w = q.xy / q.w; float r = 0.010; weB = 0.25 * ( texture2D( uTex, w + vec2( r, 0.004 ) ).rgb + texture2D( uTex, w - vec2( r, 0.004 ) ).rgb + texture2D( uTex, w + vec2( 0.004, -r ) ).rgb + texture2D( uTex, w - vec2( 0.004, -r ) ).rgb ); }
      c = mix( c, weB, min( weS * 1.5, 0.85 ) ) + 0.014 * weS;
    }
  }
  ${a}`);
}

// ================================================================ trails and prints
const WIN = 1024, METRES = 4.096, LAYER = 1.5;
class Wipes {
  constructor(on) {
    this.on = on; this.list = []; this.data = null; this.centre = new THREE.Vector3(1e6, 0, 1e6); this.dirty = null;
    const t = this.texture = new THREE.DataArrayTexture(new Uint8Array([0, 0, 0, 0]), 1, 1, 2); this.setup(t); t.needsUpdate = true; this.win = { value: new THREE.Vector4(0, 0, 0, 0) }; this.tex = { value: t };
  }
  setup(t) { t.format = THREE.RGFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.unpackAlignment = 1; }
  /** s: {y, x0, z0, x1, z1, r} a stroke, or {y, points: [[x, z], ...]} the outline of a thing that stood here. */
  add(s) {
    if (s.points) { const p = s.points; s.x0 = Math.min(...p.map((q) => q[0])); s.x1 = Math.max(...p.map((q) => q[0])); s.z0 = Math.min(...p.map((q) => q[1])); s.z1 = Math.max(...p.map((q) => q[1])); s.r = 0; }
    this.list.push(s); if (this.list.length > 900) this.list.shift(); if (this.data && this.covers(s)) this.paint(s);
  }
  covers(s) { const c = this.centre, h = METRES / 2 + s.r; return Math.abs((s.x0 + s.x1) / 2 - c.x) < h + Math.abs(s.x1 - s.x0) / 2 && Math.abs((s.z0 + s.z1) / 2 - c.z) < h + Math.abs(s.z1 - s.z0) / 2 && s.y > c.y - 0.02 && s.y < c.y + 2 * LAYER; }
  paint(s) {
    const { data, centre: c } = this, k = WIN / METRES, layer = s.y - c.y >= LAYER ? 1 : 0, tag = Math.round(clamp((s.y - c.y - layer * LAYER) / LAYER) * 255), m = s.r + 0.018, U = (x) => (x - c.x) * k + WIN / 2, V = (z) => (z - c.z) * k + WIN / 2;
    const u0 = Math.max(0, Math.floor(U(Math.min(s.x0, s.x1) - m))), u1 = Math.min(WIN - 1, Math.ceil(U(Math.max(s.x0, s.x1) + m))), v0 = Math.max(0, Math.floor(V(Math.min(s.z0, s.z1) - m))), v1 = Math.min(WIN - 1, Math.ceil(V(Math.max(s.z0, s.z1) + m))); if (u1 < u0 || v1 < v0) return;
    const dx = s.x1 - s.x0, dz = s.z1 - s.z0, l2 = dx * dx + dz * dz || 1e-9, P = s.points;
    for (let v = v0; v <= v1; v++) for (let u = u0; u <= u1; u++) {
      const x = (u + 0.5 - WIN / 2) / k + c.x, z = (v + 0.5 - WIN / 2) / k + c.z, o = ((layer * WIN + v) * WIN + u) * 2; let d;
      if (P) { d = -1e9; for (let i = 0; i < P.length; i++) { const a = P[i], b = P[(i + 1) % P.length], ex = b[0] - a[0], ez = b[1] - a[1]; d = Math.max(d, ((x - a[0]) * ez - (z - a[1]) * ex) / (Math.hypot(ex, ez) || 1e-9)); } }
      else { const t = clamp(((x - s.x0) * dx + (z - s.z0) * dz) / l2); d = Math.hypot(x - s.x0 - t * dx, z - s.z0 - t * dz) - s.r; }
      if (d > 0.017) continue; const val = Math.round(255 * clamp(0.5 - d / 0.016)), same = Math.abs(data[o + 1] - tag) < 4; data[o] = same ? Math.max(data[o], val) : val; data[o + 1] = tag;
    }
    const b = this.dirty; if (!b) this.dirty = [u0, v0, layer, u1 + 1, v1 + 1, layer + 1]; else { for (const [i, w] of [[0, u0], [1, v0], [2, layer]]) b[i] = Math.min(b[i], w); for (const [i, w] of [[3, u1 + 1], [4, v1 + 1], [5, layer + 1]]) b[i] = Math.max(b[i], w); }
  }
  /** Keeps the window around the person and sends what changed. base: height of the floor there. */
  update(eye, base, renderer) {
    const c = this.centre, far = Math.max(Math.abs(eye.x - c.x), Math.abs(eye.z - c.z)) > 1.0 || Math.abs(base - c.y) > 0.3;
    if (far) {
      c.set(eye.x, base, eye.z); this.on.value.z = base; this.on.value.w = LAYER; const near = this.list.filter((s) => this.covers(s));
      if (!near.length) { this.win.value.set(c.x, c.z, 0, 0); if (this.data) { this.data.fill(0); this.clear = true; } } else {
        if (!this.data) { this.data = new Uint8Array(WIN * WIN * 4); const t = new THREE.DataArrayTexture(this.data, WIN, WIN, 2); this.setup(t); this.texture.dispose(); this.texture = this.tex.value = t; this.source = new THREE.Data3DTexture(this.data, WIN, WIN, 2);      /* three.js takes numbers for a part of a layer only from this kind */ this.setup(this.source); } else this.data.fill(0);
        for (const s of near) this.paint(s); this.dirty = null; this.clear = false; this.texture.needsUpdate = true; this.win.value.set(c.x, c.z, 1 / METRES, 0);
      }
      return near.length > 0;
    }
    if (!this.data && this.list.length && this.list.some((s) => this.covers(s))) { c.x = 1e6; return this.update(eye, base, renderer); }
    if (!this.dirty) return false; const b = this.dirty; this.dirty = null; this.win.value.set(c.x, c.z, 1 / METRES, 0);
    if (this.clear) { this.clear = false; this.texture.needsUpdate = true; return true; }
    if (this.sent !== this.texture) { this.texture.needsUpdate = true; this.sent = this.texture; return true; }
    renderer.copyTextureToTexture(this.source, this.texture, new THREE.Box3(new THREE.Vector3(b[0], b[1], b[2]), new THREE.Vector3(b[3], b[4], b[5])), new THREE.Vector3(b[0], b[1], b[2])); return true;
  }
}

/** Outline of a thing where it touches what it stands on: convex, in world metres. */
export function footprint(node, matrix) {
  const pts = [], inv = new THREE.Matrix4().copy(node.matrixWorld).invert(), m = new THREE.Matrix4(), v = new THREE.Vector3(); let low = Infinity;
  node.traverse((o) => { if (!o.isMesh || /^col_/.test(o.userData.name ?? o.name)) return; const p = o.geometry.attributes.position, step = Math.max(1, Math.floor(p.count / 3000)); m.copy(matrix).multiply(inv).multiply(o.matrixWorld); for (let i = 0; i < p.count; i += step) { v.fromBufferAttribute(p, i).applyMatrix4(m); low = Math.min(low, v.y); pts.push([v.x, v.z, v.y]); } });
  const base = pts.filter((p) => p[2] < low + 0.008).sort((a, b) => a[0] - b[0] || a[1] - b[1]); if (base.length < 3) return null;
  const turn = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]), half = (list) => { const h = []; for (const p of list) { while (h.length > 1 && turn(h[h.length - 2], h[h.length - 1], p) <= 1e-9) h.pop(); h.push(p); } h.pop(); return h; };
  const hull = [...half(base), ...half(base.reverse())]; return hull.length > 2 ? { y: low, points: hull.map((p) => [p[0], p[1]]) } : null;
}

// ================================================================ specks in the sun
const SPECKS = 1500, BURST = 90;
/** Drawn after the picture is finished: they are finer than anything temporal averaging keeps, and they only show against dark. */
class Motes {
  constructor(sys, state) {
    this.sys = sys; this.state = state; this.age = new Float32Array(BURST).fill(1e9); this.speed = new Float32Array(BURST * 3); this.next = 0; this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false; this.ready = false;
  }
  build(P) {
    const s = P.shared, u = { uT: { value: 0 }, uPx: { value: 1000 }, uDpr: { value: 1 }, uDepth: { value: null }, uExpo: { value: null }, uK: { value: 1 }, hlShNear: s.hlShNear, hlShNearM: s.hlShNearM, hlShNearP: s.hlShNearP, hlSunDir: s.hlSunDir, hlSunColor: s.hlSunColor };
    const make = (n, burst) => {
      const g = new THREE.BufferGeometry(), a = new Float32Array(n * 3), b = new Float32Array(n * 4); let k = 7; const r = () => { k = (k * 16807) % 2147483647; return k / 2147483647; };
      for (let i = 0; i < n * 3; i++) a[i] = burst ? 1e4 : r(); for (let i = 0; i < n * 4; i++) b[i] = r(); g.setAttribute('position', new THREE.BufferAttribute(a, 3)); g.setAttribute('aS', new THREE.BufferAttribute(b, 4)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
      const m = new THREE.ShaderMaterial({ name: 'wear specks', defines: burst ? { BURST: '' } : {}, uniforms: u, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneMinusDstColorFactor, blendDst: THREE.OneFactor, vertexShader: SPECK_V, fragmentShader: SPECK_F });
      const p = new THREE.Points(g, m); p.frustumCulled = false; this.scene.add(p); return p;
    };
    this.u = u; this.air = make(SPECKS, false); this.puff = make(BURST, true); this.puff.visible = false; this.ready = true;
  }
  /** Dust comes off a finger or a cloth. */
  burst(at, n = 10) {
    if (!this.ready) { const P = this.sys.render?.parts; if (!P?.shared) return; this.build(P); } const p = this.puff.geometry.attributes.position;
    for (let i = 0; i < n; i++) { const k = this.next = (this.next + 1) % BURST, a = Math.random() * 6.283, s = 0.05 + 0.16 * Math.random(); p.setXYZ(k, at.x + Math.cos(a) * 0.012, at.y + 0.006, at.z + Math.sin(a) * 0.012); this.speed.set([Math.cos(a) * s, 0.05 + 0.18 * Math.random(), Math.sin(a) * s], k * 3); this.age[k] = 0; } this.puff.visible = true;
  }
  update(dt) {
    if (!this.ready || !this.puff.visible) return; const p = this.puff.geometry.attributes.position, wind = this.sys.fx?.windAt ? _w : null, drag = Math.exp(-dt * 4.5); let any = false;
    for (let i = 0; i < BURST; i++) { if (this.age[i] > 7) continue; if ((this.age[i] += dt) > 7) { p.setXYZ(i, 1e4, 1e4, 1e4); continue; } any = true; const s = this.speed, k = i * 3; if (wind) this.sys.fx.windAt(_p.set(p.getX(i), p.getY(i), p.getZ(i)), wind); else _w.set(0, 0, 0); s[k] = s[k] * drag + _w.x * (1 - drag); s[k + 1] = s[k + 1] * drag + (_w.y - 0.006) * (1 - drag); s[k + 2] = s[k + 2] * drag + _w.z * (1 - drag); p.setXYZ(i, p.getX(i) + s[k] * dt, p.getY(i) + s[k + 1] * dt, p.getZ(i) + s[k + 2] * dt); }
    p.needsUpdate = true; this.puff.visible = any;
  }
  draw() {
    const { sys } = this, P = sys.render?.parts, r = sys.renderer; if (!P?.shared || !P.post || this.state.strength <= 0 || !(TABLE.looks.motes > 0) || sys.quality === 'low') return; if (!this.ready) this.build(P);
    const depth = sys.render.compileTarget?.depthTexture, u = this.u; if (!depth || !(u.hlSunColor.value.y > 0.05)) return;
    const h = r.domElement.height; u.uT.value = sys.time; u.uDpr.value = h / Math.max(1, r.domElement.clientHeight || h); u.uPx.value = h / (2 * Math.tan(THREE.MathUtils.degToRad(sys.camera.fov) / 2)); u.uDepth.value = depth; u.uExpo.value = P.post.exposure; u.uK.value = TABLE.looks.motes * this.state.strength;
    r.setRenderTarget(null); r.render(this.scene, sys.camera);
  }
}
const _p = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4();
const SPECK_V = /* glsl */`
attribute vec4 aS;
uniform float uT, uPx, uDpr, uK;
uniform highp sampler2D uDepth, uExpo, hlShNear;
uniform mat4 hlShNearM; uniform vec4 hlShNearP; uniform vec3 hlSunDir, hlSunColor;
varying vec3 vC;
void main() {
  const float B = 3.6;
  #ifdef BURST
    vec3 p = position;
  #else
    vec3 a = aS.xyz * 6.2831853, w = position * B;                             // air in a room is never still: slow, wide loops and a hint of falling
    w += vec3( sin( uT * ( 0.06 + 0.07 * aS.x ) + a.x ), sin( uT * ( 0.05 + 0.06 * aS.y ) + a.y ), sin( uT * ( 0.06 + 0.05 * aS.z ) + a.z ) ) * ( 0.10 + 0.16 * aS.w )
      + 0.03 * sin( uT * ( 0.31 + 0.3 * aS.zxy ) + a.yzx ) + vec3( 0.006, -0.004, 0.004 ) * uT;
    vec3 p = mod( w - cameraPosition + 0.5 * B, B ) - 0.5 * B + cameraPosition;
  #endif
  vec3 toEye = cameraPosition - p; float d = length( toEye );
  gl_Position = projectionMatrix * viewMatrix * vec4( p, 1.0 ); vC = vec3( 0.0 ); gl_PointSize = 1.0;
  vec3 n = gl_Position.xyz / gl_Position.w; vec4 s = hlShNearM * vec4( p, 1.0 );
  bool seen = gl_Position.w > 0.0 && abs( n.x ) < 1.0 && abs( n.y ) < 1.0 && hlShNearP.w > 0.5 && min( min( s.x, s.y ), min( 1.0 - s.x, 1.0 - s.y ) ) > 0.0;
  if ( seen ) seen = n.z * 0.5 + 0.5 < textureLod( uDepth, n.xy * 0.5 + 0.5, 0.0 ).r && s.z - 0.0015 < textureLod( hlShNear, s.xy, 0.0 ).r;
  if ( ! seen ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
  float c = dot( - hlSunDir, toEye / d ), g = 1.49 - 1.40 * c, ph = 0.51 / ( 12.566 * g * sqrt( g ) ) + 0.012;       // mostly forward, a little to all sides
  float size = 4.0e-5 + 1.9e-4 * pow( aS.w, 5.0 ), px = d / uPx, blurred = abs( 1.0 / d - 1.0 / 2.2 ) * 1.1 * uDpr;      // a phone is nearly sharp everywhere, not right in front of the lens
  float side = max( 1.35 * uDpr, blurred ), k = size * size * 0.785 / ( px * px * side * side );
  gl_PointSize = side + 1.0; vC = hlSunColor * ( ph * min( k, 1.0 ) * 1.7 * uK * smoothstep( 0.22, 0.5, d ) * smoothstep( 0.5 * B, 0.36 * B, d ) * 1.35 ) * texelFetch( uExpo, ivec2( 0 ), 0 ).r;
  vC = pow( min( vC, vec3( 0.55 ) ), vec3( 0.4545 ) ) * smoothstep( 0.0006, 0.006, vC.g );
}`;
const SPECK_F = /* glsl */`
varying vec3 vC;
void main() { float r = length( gl_PointCoord - 0.5 ) * 2.0; gl_FragColor = vec4( vC * ( 1.0 - smoothstep( 0.35, 1.0, r ) ), 0.0 ); }`;

const NOTHING = new Uint8Array(0), kinds = () => palette(TABLE.marks).map((v) => new THREE.Vector4(...v));

// ================================================================ the module
// The layer is in the long shaders from the start: nobody waits for them (quick.js). With '?no=quick' it comes later as before (latershaders.js).
export function createWear(sys, { file = '/build/wear/detail.bin' } = {}) {
  const off = without(sys), state = { on: !!sys.shot || off.has('later') || !off.has('quick'), asked: 0, strength: 1, debug: 0, field: null, rooms: new Set(), marks: new Map(), ms: 0, prints: 0, wiped: 0 }, L = TABLE.looks, tidy = tidiness(sys), on = { value: new THREE.Vector4(1, 0, 0, LAYER) };
  const dot3 = (cls, data, d) => { const t = new cls(new Uint8Array(data), 1, 1, d); t.needsUpdate = true; return t; };
  const shared = {
    uWeOn: on, uWeMask: { value: dot3(THREE.Data3DTexture, [0, 0, 0, 0], 1) }, uWeMin: { value: new THREE.Vector3() }, uWeInv: { value: new THREE.Vector3(1, 1, 1) }, uWeTex: { value: dot3(THREE.DataArrayTexture, [128, 0, 0, 0, 0, 0, 128, 128, 0, 0, 0, 0], 3) },
    uWeVol: { value: new THREE.Vector4(1, 0, 0, 0) }, uWeCell: { value: new THREE.Vector4(1, 1, 1, 1) }, uWeKind: { value: kinds() }, uWeMost: { value: 4 }, uWeDust: { value: new THREE.Vector3(...L.dustColor) },
  };
  const wipes = new Wipes(on), motes = new Motes(sys, state); shared.uWeWipe = wipes.tex; shared.uWeWin = wipes.win; share(shared);
  const materials = sys.world.materials, KINDS = new Set(['standard', 'fabric', 'glass', 'screen']), active = (i) => state.on && !state.broken && KINDS.has(i.type) && i.mode !== 'env' && !i.def.far;      // farther away nobody sees dust

  /** The numbers of one material as uniforms. */
  function own(m, info) {
    const u = m.userData.u; if (u.uWeA) return u; const t = traits(info.name, info.type), v = Object.fromEntries(KEYS.map((k) => [k, (t[k] ?? 0) * (L[k] ?? 1) * tidy.share(k)]));
    u.uWeA = { value: new THREE.Vector4(v.dust, v.smudge, v.spots, v.scratch) }; u.uWeB = { value: new THREE.Vector4(v.wave, v.lane, v.pill, v.touch) };
    u.uWeC = { value: new THREE.Vector4(v.tone, v.scuff, KEYS.some((k) => v[k]) ? 1 : 0, v.fine) }; const rest = new THREE.Matrix4(); rest.elements.fill(0); u.uWeRest = { value: rest }; return u;
  }
  materials.addPatch({
    id: 'wear', order: 5, key: (m, i) => (active(i) ? 1 : 0), defines: (m, i) => (active(i) ? { HS_WEAR: '' } : null), uniforms: (m, i) => { own(m, i); return shared; },      // also while the layer is off: the shader that comes later finds them there
    vertex: (s, m, i) => (active(i) ? wearVertex(s) : s), fragment: (s, m, i) => (active(i) ? wearFragment(s) : s),
  });
  // a door or drawer that moves gets a material of its own (records.js): it is told where the part belongs, so its marks move with it
  materials.onMaterial((m, i) => {
    if (!i) return; const u = own(m, i); if (!i.unique || i.mode !== 'lm') return; const before = m.onBeforeRender;
    m.onBeforeRender = function first(r, s, c, g, o, group) { const rec = o.hsRec; if (rec?.chain) { restPose(o, rec.chain, u.uWeRest.value); m.onBeforeRender = before; } before.call(m, r, s, c, g, o, group); };
  });
  function restPose(mesh, chain, out) { out.identity(); for (let n = mesh; n && !n.isScene; n = n.parent) { const j = chain.find((c) => c.node === n); out.premultiply(_m.compose(j ? j.p0 : n.position, j ? j.q0 : n.quaternion, n.scale)); } }

  // ---------------------------------------------------------------- detail textures
  let pictures = null;
  const detail = () => (pictures ??= (async () => {
    const r = await fetch(file, { cache: 'no-cache' }); if (!r.ok) throw new Error(`${file}: ${r.status}`); const b = new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()), n = 1024; if (b.length !== n * n * 12) throw new Error(`${file}: run assets-src/generated/d_wear/make.mjs again`);
    const t = new THREE.DataArrayTexture(b, n, n, 3); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.name = 'wear detail'; t.needsUpdate = true; if (sys.budget?.send && !sys.shot) await sys.budget.send(t, { rank: () => 4 }); shared.uWeTex.value = t; return true;
  })().catch((e) => { sys.report('wear', e); on.value.x = 0; state.strength = 0; return false; }));

  // ---------------------------------------------------------------- rooms
  const known = Object.values(HOUSE.levels), { read } = createReader(sys);
  /** made: the finished numbers, 16 MB, or null: empty. */
  function field(made = null) {
    if (state.field) return state.field; const b = sys.world.plan?.bounds; if (!b || b.isEmpty()) return null; const f = (state.field = createField(b, made));
    const dims = [f.n[0], f.n[1], f.vol.depth], t = new THREE.Data3DTexture(f.data, ...dims); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.name = 'wear field'; t.needsUpdate = true; f.texture = t; if (!sys.budget?.send || sys.shot) shared.uWeMask.value = t; shared.uWeMin.value.set(...f.lo); shared.uWeInv.value.set(...dims.map((n, i) => 1 / (n * CELL[i]))); shared.uWeVol.value.set(...f.vol.h, f.vol.z0); shared.uWeCell.value.set(0.5 / CELL[0], 0.5 / CELL[1], 0.5 / CELL[2], (f.n[2] - 0.5) / f.vol.depth); f.sent = false; return f;
  }
  const things = [];                                        // loose things that have not been moved yet: {node, tick, matrix, room}
  // A room takes 0.3 to 3.5 s of work. Nobody waits for dust: first every room gets its walls, doors and things, this comes when nothing else is to do (work.js, idle). Stills wait for it
  const waiting = new Set(), booked = new Set();            // rooms whose dust nobody can see (yet); rooms whose things are in the list
  /** Is there a shader that draws the whole layer? */
  const drawn = () => sys.shot || state.drawn;
  const seen = (room) => drawn() || (room.records ?? []).some((q) => q.type === 'mirror');
  // All of it lies finished in build/made (app/made.mjs), room by room. A worker puts those together that are what they were then (the same key as for the finished rooms, frozen.js); the others are computed as before
  let order = null; const covered = new Set();
  function finished() {
    if (order) return order.settled; order = { settled: false }; const end = () => { order.settled = true; }, W = sys.world;
    (async () => {
      const b = W.plan?.bounds, list = W.manifest?.rooms; if (!b || b.isEmpty() || !list?.length || W.synthetic || !W.frozen?.on || state.field) return; const { n, lo } = createField(b, NOTHING), rooms = {};
      const [moves, mess] = await Promise.all([sys.moves?.file ?? null, W.tidy?.stats?.off ? null : fetch('/build/tidy.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null))]);
      for (const m of list) { rooms[m.id] = keyOf(m, moves, mess, tidy.level); await sys.breath?.(); }
      const r = await new Promise((ok) => { take('wear', { rooms, level: tidy.level, lo, n }, null, ok); }); state.from = r?.from ?? 'page'; if (!r || state.field) return;
      state.shown = 0; send(field(r.lists.data), null); for (const id of r.info.rooms) { covered.add(id); state.marks.set(id, r.info.marks[id]); }
    })().catch((e) => sys.report('wear.finished', e)).then(end); return order.settled;
  }
  function* roomLoaded(room) { if (room.exterior) return; if (sys.quality === 'low') waiting.add(room); else if (sys.shot || !sys.world.work?.idle) yield* compute(room); else begin(room); }
  function begin(room) { sys.world.work.idle(whileThere(room), () => sys.world.visibility?.rects?.has(room.id), null, 'wear').catch((e) => sys.report('wear.room', e)); }
  function* whileThere(room) {
    while (sys.first || !(sys.loop?.frames > 60)) { if (!room.loaded) return; yield 'wait'; }          // not while the small house of the start stands: the file (0.6 MB) and 16 MB for the card would go ahead of the rooms
    if (!seen(room)) { waiting.add(room); return; } while (!finished()) { if (!room.loaded) return; yield 'wait'; } const g = covered.has(room.id) || state.rooms.has(room.id) ? arrived(room) : compute(room);          // a room that comes back is what it was
    while (room.loaded) { const t = performance.now(), r = g.next(); state.ms += performance.now() - t; if (r.done) return; yield; } g.return();
  }
  /** Rooms that wait: again when more of them can be seen than before (another level, a program with the layer in it). */
  let level = -1, hung = 0;
  function sift() {
    const now = sys.quality === 'low' ? 0 : drawn() ? 2 : 1, more = now > level; level = now; if (!more || !now) return; const l = [...waiting]; waiting.clear(); if (now === 2) for (const id of state.rooms) { const r = sys.world.rooms?.get?.(id); if (r?.loaded && !booked.has(id)) l.push(r); }
    for (const room of l) if (room.loaded) if (sys.world.work?.idle) begin(room); else for (const _ of compute(room));
  }
  /** A room whose numbers are there already. */
  function* arrived(room) { state.rooms.add(room.id); yield* settle(room); }
  function* compute(room) {
    detail(); const f = field(); if (!f) return; const input = yield* read(room); yield; if (!input) return;
    const r = yield* roomWear(f, room.id, input, { amount: (L.marks ?? 1) * tidy.share('marks'), without: tidy.without, marks: !state.marks.has(room.id) }); if (r.failed) sys.report('wear.marks', r.failed); else if (r.marks) state.marks.set(room.id, r.marks);
    state.rooms.add(room.id); send(f, r.box); yield; yield* sendMarks(f); yield; yield* settle(room);
  }
  /** What stands in the room and may be carried away (it leaves a clean place), and its mirrors. */
  function* settle(room) {
    detail(); let k = 0; if (drawn() && !booked.has(room.id)) { booked.add(room.id); for (const e of room.entities) if (e.hs?.prop && e.node.matrixWorld) { things.push({ node: e.node, tick: e.node.hsTick, matrix: e.node.matrixWorld.clone(), room: room.id }); if (++k % 150 === 0) yield; } }
    if (state.on) for (const m of sys.render?.parts?.mirrors?.list ?? []) smear(m);
  }
  /** Only the cells of this room go to the card. */
  function part(f, a, b) { const at = new THREE.Vector3(...a); sys.renderer.copyTextureToTexture(f.source, f.texture, new THREE.Box3(at, new THREE.Vector3(...b)), at); }
  /** box: null = nothing but the whole of it, for the first time. */
  function send(f, box) {
    const [i0, j0, k0, i1, j1, k1] = box ?? [0, 0, 0, 1, 1, 1];
    if (!sys.renderer?.copyTextureToTexture) { f.texture.needsUpdate = true; f.touched = null; return; } if (f.sent === 1) { f.later.push([i0, j0, k0, i1, j1, k1]); return; } if (!f.sent) { f.source = new THREE.Data3DTexture(f.data, f.n[0], f.n[1], f.vol.depth); f.source.unpackAlignment = 1; f.touched = null; if (!sys.budget?.send || sys.shot) { f.sent = true; f.texture.needsUpdate = true; return; } f.sent = 1; f.later = []; sys.budget.send(f.texture, { rank: () => 4 }).then(() => { f.sent = true; for (const b of f.later) part(f, b.slice(0, 3), b.slice(3)); f.later = null; for (const _ of sendMarks(f)); shared.uWeMask.value = f.texture; }, (e) => { f.sent = false; sys.report('wear', e); }); return; }
    part(f, [i0, j0, k0], [i1, j1, k1]);
  }
  /** The marks lie in eight blocks: four places per cell, two texels each. */
  function* sendMarks(f) { const t = f.touched, { h, z0 } = f.vol; if (!t || f.sent !== true) return; f.touched = null; for (let q = 0; q < 8; q++) { const o = [(q & 1) * h[0], ((q >> 1) & 1) * h[1], z0 + (q >> 2) * h[2]]; part(f, [0, 1, 2].map((i) => t[i] + o[i]), [0, 1, 2].map((i) => t[i + 3] + 1 + o[i])); if (q === 3) yield; } }
  function smear(mirror) {
    const m = mirror.material; if (!m?.fragmentShader || m.userData.wear) return; const s = mirrorFragment(m.fragmentShader, tidy.share('spots')), clean = m.fragmentShader; m.userData.wear = true; if (!s) { console.info('[wear] mirrors stay clean: their shader looks different now'); return; }
    Object.assign(m.uniforms, { uWeOn: on, uWeMask: shared.uWeMask, uWeMin: shared.uWeMin, uWeInv: shared.uWeInv, uWeTex: shared.uWeTex, uWeVol: shared.uWeVol, uWeCell: shared.uWeCell, uWeKind: shared.uWeKind, uWeMost: shared.uWeMost });
    const put = () => { m.fragmentShader = s; return () => { m.fragmentShader = clean; }; }, later = sys.render?.parts?.later;
    if (sys.shot || !later) { smeared.set(m, clean); put(); m.needsUpdate = true; } else later.text(mirror.mesh, m, put).then((yes) => { if (yes) smeared.set(m, clean); });
  }

  // ---------------------------------------------------------------- hands
  /** How dusty a surface at this point would be, 0 to 1. */
  function at(p, channel = 0) { const f = state.field; if (!f) return 0; const i = [p.x, p.y, p.z].map((v, k) => Math.floor((v + (k === 1 ? 0.06 : 0) - f.lo[k]) / CELL[k])); if (i.some((v, k) => v < 0 || v >= f.n[k])) return 0; return f.data[((i[2] * f.n[1] + i[1]) * f.n[0] + i[0]) * 4 + channel] / 255; }
  const hand = { from: null, load: 0, path: 0, quiet: 0 }, spot = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, colorWrite: false, depthWrite: false }));
  spot.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 0.16); spot.name = 'wear spot'; spot.userData.reactive = true; spot.castShadow = false; spot.raycast = () => {}; spot.position.set(0, -200, 0); let calm = 0;
  /** The averaging over time lets go of what it knows of this place. */
  function mark(p) { if (sys.scene && !spot.parent) sys.scene.add(spot); spot.position.copy(p); calm = 14; }
  /** A cloth, a finger or a broom at a point (three axes). to: end of the stroke. Returns how much dust came off, 0 to 1. */
  function wipe(point, radius = 0.06, to = null) {
    const p = point.isVector3 ? point : point.isObject3D ? point.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3(...point), q = to ?? p, d = at(p); if (d < 0.03) return 0;
    state.wiped++; if (drawn()) { wipes.add({ y: p.y, x0: p.x, z0: p.z, x1: q.x, z1: q.z, r: radius }); mark(p); } return d;
  }
  const CLOTH = /towel|cloth|sponge|rag|duster|napkin|sock/i;
  function fingers() {
    const it = sys.interact, inp = sys.input, s = sys.grab?.surface; let busy = false;
    if (it?.engaged && inp?.button?.(0) && s?.rec && s.normal.y > 0.8 && s.distance < 1.5) {
      const held = sys.grab.held, cloth = held && CLOTH.test(`${held.userData.asset ?? ''} ${held.userData.id ?? ''} ${held.name}`), mode = it.act?.mode;
      if (cloth || (!held && (mode === 'wait' || mode === 'done'))) {
        busy = true; const p = s.point;
        if (hand.from && Math.abs(hand.from.y - p.y) < 0.02) {
          const step = hand.from.distanceTo(p);
          if (step > 0.004 && step < 0.5) {
            const d = wipe(hand.from, cloth ? 0.055 : 0.0105, p); hand.from.copy(p);
            if (d > 0) { hand.load += d * step * (cloth ? 4 : 1); hand.path += step; hand.quiet = 0; if (cloth && it.act) it.act.mode = 'done'; if (hand.path > 0.09) { hand.path = 0; motes.burst(p, cloth ? 7 : 3); } }
          }
        } else { hand.from = p.clone(); hand.path = 0; }
      }
    }
    if (busy) return; if (hand.from && hand.load > 0.02) { const k = clamp(hand.load * 2.5); motes.burst(hand.from, Math.round(6 + 22 * k)); try { sys.fx?.puff?.({ at: hand.from, size: 0.016, density: 0.035 * k, seconds: 1.5, white: 0, count: 2, speed: 0.10 }); } catch (e) { sys.report('wear puff', e); } }
    hand.from = null; hand.load = 0;
  }
  /** Things that stood long enough to have a clean place under them. */
  let turn = 0;
  function moved() {
    const n = things.length; if (!n) return; const from = Math.floor((turn % 12) * n / 12), end = Math.floor(((turn % 12) + 1) * n / 12); turn++;
    for (let i = end - 1; i >= from; i--) {
      const t = things[i]; if (!t || t.node.hsTick === t.tick) continue; const e = t.node.matrixWorld.elements, o = t.matrix.elements;
      if (t.node.parent && Math.hypot(e[12] - o[12], e[13] - o[13], e[14] - o[14]) < 0.012) { t.tick = t.node.hsTick; continue; }
      things.splice(i, 1); _p.set(o[12], o[13], o[14]); if (at(_p) < 0.1) continue; try { const f = footprint(t.node, t.matrix); if (f) { wipes.add(f); state.prints++; mark(_p); } } catch (err) { sys.report('wear print', err); }
    }
  }

  // ---------------------------------------------------------------- frame
  let hooked = false;
  function hook() {                                         // the specks are drawn after everything else, and wiping counts for all who wipe
    hooked = true; const r = sys.render; if (r?.render) { const inner = r.render; r.render = (dt, a) => { inner(dt, a); try { if (!sys.shot || state.specks) motes.draw(); } catch (e) { sys.report('wear specks', e); state.specks = false; motes.draw = () => {}; } }; }
    if (sys.fx?.wipe) { const inner = sys.fx.wipe.bind(sys.fx); sys.fx.wipe = (p, radius = 0.06) => { const out = inner(p, radius); try { const q = sys.fx.particles?.at ? sys.fx.particles.at(p) : p; out.dust = q?.isVector3 ? wipe(q, radius) : 0; } catch (e) { sys.report('wear.wipe', e); } return out; }; }
  }
  // A graphics card that cannot build a shader with the layer in it would leave the walls black. So every new program is asked once, when it is
  // ready anyway, whether it was linked; if one was not, the house goes on without dust.
  const asked = new WeakSet(), smeared = new Map();
  function guard() {
    const r = sys.renderer, gl = r?.getContext?.(), programs = r?.info?.programs; if (state.broken || !gl || !programs) return;
    const failed = (p) => { asked.add(p); return !gl.isContextLost() && gl.getProgramParameter(p.program, gl.LINK_STATUS) === false; }, ready = (p) => p?.program && !asked.has(p) && (!p.isReady || p.isReady()); let bad = null;
    for (const p of programs) { if (asked.has(p)) continue; if (!String(p.cacheKey).includes('HS_WEAR')) { asked.add(p); continue; } state.drawn = true; if (ready(p)) { if (failed(p)) bad = p; break; } }
    if (!bad) for (const m of smeared.keys()) { const p = r.properties?.get(m)?.currentProgram; if (ready(p)) { if (failed(p)) bad = p; break; } }
    if (!bad) return; state.broken = true; const log = gl.getProgramInfoLog(bad.program); for (const [m, old] of smeared) { m.fragmentShader = old; m.needsUpdate = true; } materials.refresh?.(); sys.report('wear.shader', new Error(`the layer is off, a shader did not link: ${log}`));
  }
  /** The shaders with the layer, as soon as the house is quiet: all rooms in sight are there and somebody has been walking for a moment. Low never asks for them. */
  function come() {
    if (state.on || state.asked || state.broken || sys.quality === 'low' || !sys.render?.parts?.later) return; if (sys.world.work?.waiting || sys.loop.frames < 90) return; state.asked = 1; const t0 = performance.now();
    sys.render.parts.later.run(() => { state.on = true; }, () => { state.on = false; }, () => materials.redefineAll(), () => sys.quality === 'low' || state.broken)
      .then((yes) => { state.asked = yes ? 2 : 0; if (yes) { state.after = Math.round(performance.now() - t0); state.shown = 0; for (const m of sys.render.parts.mirrors?.list ?? []) smear(m); } });
  }
  function update(dt) {
    if (!hooked) hook(); come(); const x = sys.quality === 'low' ? 0 : state.strength * (state.shown ?? 1); if (on.value.x !== x) on.value.x = x; sift(); if (state.shown < 1) state.shown = Math.min(1, state.shown + dt / 2.5);      // it comes softly
    if (sys.quality === 'low' || state.broken) return; guard(); const M = sys.render?.parts?.mirrors?.list; if (M && M.length !== hung && state.on && state.rooms.size) { hung = M.length; for (const m of M) smear(m); }          // one that was hung up after its room had its turn
    if (state.strength <= 0) return; fingers(); motes.update(dt); if (!drawn()) return; moved();
    const eye = sys.camera.position; let base = -10; for (const l of known) if (l.floor < eye.y - 0.35 && l.floor > base) base = l.floor; if (base < -5) base = Math.floor(eye.y - 1.7);
    wipes.update(eye, base - 0.05, sys.renderer); if (calm > 0 && --calm === 0) spot.position.set(0, -200, 0);
  }

  const api = {
    /** For app/made.mjs and the tests: the field, what a room is made of, and the numbers of one room (generators). */
    field, read, compute, covered,
    traits, at, wipe, look: L, get detail() { return detail(); }, state, shared, wipes, motes, update,
    /** Colours and weights of the marks from the table again, after a change of api.marks in the console. */
    marks: TABLE.marks, repaint() { shared.uWeKind.value = kinds(); },
    /** 0 = clean as on the first day, 1 = as designed. For comparing pictures: no shader is built again. */
    strength(x) { state.strength = x; on.value.x = sys.quality === 'low' ? 0 : x; },
    /** 0 off, 1 field (red dust, green hands, blue feet), 2 water, 3 dust as drawn, 4 added roughness, 5 dust anywhere. */
    debug(n = 1) { on.value.y = n; },
    /** Specks also in stills. */
    specks(yes = true) { state.specks = yes; },
    stats: () => ({ rooms: state.rooms.size, marks: [...state.marks.values()].reduce((s, m) => s + Object.values(m.count).reduce((a, b) => a + b, 0), 0), full: [...state.marks.values()].reduce((s, m) => s + m.missed, 0), ms: Math.round(state.ms), from: state.from ?? 'page', covered: covered.size, wiped: state.wiped, prints: state.prints, things: things.length, waiting: waiting.size, cells: state.field ? state.field.n.join('x') : 0 }),
  };
  if (sys.shot) detail(); sys.wear = api; sys.world.onRoom(roomLoaded);
  sys.events.on('room:unload', (r) => { for (const x of waiting) if (x.id === r.id) waiting.delete(x); booked.delete(r.id); for (let i = things.length - 1; i >= 0; i--) if (things[i].room === r.id) things.splice(i, 1); });
  if (sys.loop?.add) sys.loop.add('wear', api); else console.info('[wear] no loop: call wear.update(dt) once per frame');
  return api;
}
export default createWear;
