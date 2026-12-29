// The lawn. Three draws at most:
//   carpet   one thin sheet over all of the lawn that Blender modelled (blender/assets/outside/lawn.py). It multiplies the light that comes from there: lanes of the mower that are lighter when the blades
//            lean away from the eye and darker when they lean towards it, lush and thin places of several metres, tips in the light at a flat look, a grain that stays as fine as the picture at any distance,
//            shade between the standing blades. It lies there for good, nothing of it is sent again: 8 triangles for every square metre, front and back lawn apart
//   blades   real ones only round the eye: up to 2.9 m 1760 with three triangles on every square metre, to 6.5 m 1300 of one triangle. Farther off they were wider than a pixel had them and looked like
//            clover (26 Dec, seen from the living room), and cost 200,000 to 500,000 triangles
// A blade takes the colour of the lawn picture at its root, so lanes and dry spots go through both. It bends under the feet. There is no wind in it: a resting picture must stay sharp.
// Off by address: ?no=blades, ?no=carpet
// Node: an empty at the origin of the world, hs from blender/layout/ext_yard_parts/site.py, all in Blender metres (x east, y north):
//   area [x0, x1, y0, y1]   rects, polys, discs: no grass there   pressed [[x, y, r], ...]: something lies or stands there, the grass is flat below it   regions [[x0, x1, y0, y1, degrees of the lanes, offset u, offset v], ...]   cuts: lowered curbs
//   cutsS: the lowered curbs of the other side of the street (north of the middle y = -19.1 counts cuts, south of it cutsS; a room file without them has no grass there either)
//   clouds [[x, y, size, degrees, shape, +1 dry | -1 lush], ...] and shapes: 16 x 16 values as hex digits, row 0 = top of tone.png. The same places that lawn.py paints: dry
//   grass is straw, lower and up to 40 % thinner, lush grass is higher and greener
// Where grass grows, the heights and the blades themselves are computed in world/made_lawn.js, once: the page gets them finished from build/made (world/made.js, 27 to 28 Dec: 913 ms in one piece before). ?no=made: here and at once.
import * as THREE from 'three';
import { without } from '../render/config.js';
import { ahead, take } from '../world/made.js';
import { CELL, STAND, makeLawn } from '../world/made_lawn.js';
export { heightAt, makeMask, makePress, makeTone, makeTips } from '../world/made_lawn.js';

const NEAR = 2.9, FAR = 6.5;           // metres: where the dense stand ends, where the thin one ends
const MOST = { near: 44, far: 150 };
const DARK = 0.44;          // the blades throw no shadow (they would cost a third as much again): this share of the light is taken from the picture below them, less with the distance. It reaches 7 cm under the edges, else a bright seam runs round every bed
// The flat picture stands for a million blades that look to all sides. As a smooth sheet it threw the sun back at a grazing angle like a wet road: with F90 = 1 the shine there is 0.040 / sr
// while the green itself gives 0.016, so against the sun the lawn was milk. This share of the shine is left (three.js: specularIntensity, scales F0 and F90)
const SHINE = 0.15;
ahead('lawn');

// Straight lines between the corners alone lay up to 25 mm beside the ground where it ramps down to a lowered curb or behind the garage: half a metre is fine enough
const HIGH = /* glsl */`float lawnHigh( vec2 r ) { vec2 q = r * 2.0, c = min( floor( q ), 1.0 ), t = q - c; vec3 a = c.y < 0.5 ? vec3( aHigh.x, aMid.x, aHigh.y ) : vec3( aMid.y, aTile.w, aMid.z ), b = c.y < 0.5 ? vec3( aMid.y, aTile.w, aMid.z ) : vec3( aHigh.z, aMid.w, aHigh.w ); return mix( c.x < 0.5 ? mix( a.x, a.y, t.x ) : mix( a.y, a.z, t.x ), c.x < 0.5 ? mix( b.x, b.y, t.x ) : mix( b.y, b.z, t.x ), t.y ); }`;
const HEAD = /* glsl */`
attribute vec2 aRoot; attribute vec4 aBlade, aTile, aHigh, aMid, aLane;      // tile: x, z, turn, height of its middle. High: its corners (x0z0, x1z0, x0z1, x1z1). Mid: middle of its edges (z0, x0, x1, z1). Lane: cos, sin, offset
uniform sampler2D uMask, uLawn; uniform mat3 uLawnM; uniform vec4 uField, uFade; uniform vec3 uEye, uFoot; uniform vec2 uSize; uniform vec3 uTint; uniform float uKnown; varying vec3 vGrass;
${HIGH}`;
const NORMAL = /* glsl */`
  vec2 gR = aTile.z < 0.5 ? aRoot : aTile.z < 1.5 ? vec2( 1.0 - aRoot.y, aRoot.x ) : aTile.z < 2.5 ? 1.0 - aRoot : vec2( aRoot.y, 1.0 - aRoot.x );
  vec3 gP = vec3( aTile.x + gR.x, lawnHigh( gR ), aTile.y + gR.y );
  vec3 gM = texture2D( uMask, ( vec2( gP.x, - gP.z ) - uField.xy ) * uField.zw ).rgb; float gDry = max( 0.0, gM.g * 2.0 - 1.01 ), gLush = max( 0.0, 1.0 - gM.g * 2.0 );      // 0 to 1
  float gA = aBlade.x + aTile.z * 1.5708, gGrow = smoothstep( 0.45, 0.95, gM.r ) * step( gDry * 0.42, fract( aBlade.w * 13.7 + 0.31 ) );
  float gD = distance( gP, uEye ) + ( aBlade.w - 0.5 ) * 0.7; gGrow *= smoothstep( uFade.x, uFade.y, gD ) * ( 1.0 - smoothstep( uFade.z, uFade.w, gD ) );
  vec2 gXy = vec2( gP.x, - gP.z ), gUv = vec2( gXy.x * aLane.x - gXy.y * aLane.y + aLane.z, gXy.x * aLane.y + gXy.y * aLane.x + aLane.w );
  float gWay = mod( floor( gUv.x / 0.55 ), 2.0 ) * 2.0 - 1.0;          // the mower went there and back, twelve lanes in the picture
  vec2 gDir = normalize( vec2( cos( gA ), sin( gA ) ) * 1.02 + vec2( aLane.y, - aLane.x ) * gWay * 0.42 ), gOut = gP.xz - uFoot.xz; float gStep = ( 1.0 - smoothstep( 0.07, 0.24, length( gOut ) ) ) * ( 1.0 - smoothstep( 0.05, 0.25, abs( gP.y - uFoot.y ) ) );
  float gTuft = sin( gXy.x * 4.7 + 1.9 * sin( gXy.y * 3.1 + 0.7 ) ) * sin( gXy.y * 5.3 + 1.7 * sin( gXy.x * 3.9 + 2.1 ) );          // it never grows evenly: tufts of 0.3 to 0.7 m, -1 to 1
  gDir = normalize( mix( gDir, gOut / max( length( gOut ), 1e-3 ), gStep * 0.8 ) ); float gBend = mix( mix( aBlade.z, 1.7, gStep ), 1.9, gM.b ), gH = uSize.y * aBlade.y * ( 0.35 + 0.65 * gGrow ) * ( 1.0 - 0.30 * gDry + 0.20 * gLush ) * ( 1.0 + 0.15 * gTuft ) * ( 1.0 - 0.74 * gM.b );
  vec3 objectNormal = normalize( vec3( gDir.x * 0.32, 1.0, gDir.y * 0.32 ) );
`;
const BEGIN = /* glsl */`
  float gT = position.y; vec2 gSide = vec2( - sin( gA * 1.7 ), cos( gA * 1.7 ) );
  vec3 transformed = gP + vec3( gDir.x * gBend * gT * gT, gT * ( 1.0 - 0.34 * min( gBend, 1.9 ) * gT ), gDir.y * gBend * gT * gT ) * gH;
  transformed.xz += gSide * position.x * uSize.x * ( 1.0 + 0.6 * gM.b ) * 0.5; transformed.y -= 0.003; if ( gGrow < 0.02 ) transformed = vec3( 0.0, -50.0, 0.0 );
  vec3 gC = mix( vec3( 0.062, 0.084, 0.022 ), textureLod( uLawn, ( uLawnM * vec3( gUv.x, 1.0 - gUv.y, 1.0 ) ).xy, max( 0.0, log2( float( textureSize( uLawn, 0 ).x ) / 128.0 ) ) ).rgb, uKnown ) * uTint * vec3( 0.98, 1.0, 0.88 ), gTone = ( 0.80 + 0.40 * fract( aBlade.w * 7.31 ) ) * mix( vec3( 0.88, 1.01, 0.92 ), vec3( 1.16, 1.03, 1.02 ), fract( aBlade.w * 23.7 ) );
  gC = mix( gC, vec3( 0.200, 0.162, 0.066 ), gDry * ( 0.30 + 0.45 * fract( aBlade.w * 3.7 ) ) ) * mix( vec3( 1.0 ), vec3( 0.74, 0.90, 0.66 ), gLush );
  if ( aBlade.w > 0.975 ) gC = mix( gC, vec3( 0.24, 0.19, 0.08 ), 0.6 ); vGrass = gC * gTone * ( 1.0 + 0.13 * gTuft * vec3( 1.25, 1.0, 0.7 ) ) * mix( mix( 0.62, 0.95, smoothstep( 1.0, 4.0, gD ) ), mix( 1.18, 1.12, smoothstep( 1.0, 5.0, gD ) ), smoothstep( 0.0, 0.92, gT ) );          // dark down between them, the tips in the light. A root that is darker than the ground it stands on is a black dot, so it never is, least of all from some metres on
`;

const SHEET_V = /* glsl */`
attribute vec4 aTile, aHigh, aMid, aLane; varying vec3 vAt; varying vec4 vLane;
${HIGH}`, SHEET_F = /* glsl */`
uniform sampler2D uMask, uLawn, uTips; uniform vec4 uField; uniform vec3 uEye; uniform vec2 uDark; uniform float uKnown; varying vec3 vAt; varying vec4 vLane;
// Looking down into the grass: four levels from the tips to the ground. What is hit first is seen: a tip in the light, or a gap in the shade. x: light (its mean is taken out below), y: how much straw is in what one sees
vec2 sLook( vec2 p, vec2 back, mat2 m, vec2 dx, vec2 dy ) {
  vec2 sum = vec2( 0.0 ); float left = 1.0; dx = m * dx; dy = m * dy;
  for ( int i = 0; i < 4; i ++ ) { float h = 0.92 - 0.24 * float( i ); vec2 t = textureGrad( uTips, m * ( p + back * h ), dx, dy ).rg; float hit = left * smoothstep( h - 0.10, h + 0.14, t.r ); sum += hit * vec2( 0.42 + 0.90 * h, t.g ); left -= hit; }
  return sum + left * vec2( 0.42, 0.5 );
}
`, SHEET = /* glsl */`
  vec2 sP = vec2( vAt.x, - vAt.z ), sU = ( sP - uField.xy ) * uField.zw, sE = 0.075 * uField.zw; vec3 sM = texture2D( uMask, sU ).rgb;
  float sR = max( max( sM.r, texture2D( uMask, sU + sE ).r ), max( max( texture2D( uMask, sU - sE ).r, texture2D( uMask, sU + vec2( sE.x, - sE.y ) ).r ), texture2D( uMask, sU + vec2( - sE.x, sE.y ) ).r ) );
  vec3 sTo = vAt - uEye; float sD = length( sTo ), sDown = - sTo.y / max( sD, 0.01 ); vec2 sV = normalize( sTo.xz + 1e-4 );
  // lanes of the mower, there and back, never quite straight. The same places as in the blades (gWay)
  float sL = ( sP.x * vLane.x - sP.y * vLane.y + vLane.z ) / 0.55, sAlong = sP.x * vLane.y + sP.y * vLane.x + vLane.w; sL += 0.07 * sin( sAlong * 1.1 ) + 0.04 * sin( sAlong * 3.7 + 1.0 );
  float sWay = - clamp( sin( sL * 3.14159265 ) * 2.4, -1.0, 1.0 ) * ( 1.0 - smoothstep( 0.35, 1.0, fwidth( sL ) ) );
  float sStripe = 1.0 + sWay * ( 0.13 * dot( vec2( vLane.y, - vLane.x ), sV ) + 0.02 );
  // lush and thin places: the lawn picture itself, very large and turned, so that nothing repeats within the garden
  float sLod = max( 0.0, log2( float( textureSize( uLawn, 0 ).x ) / 128.0 ) ), sBig = 1.0;
  if ( uKnown > 0.5 ) sBig = textureLod( uLawn, sP * 0.067 + 0.21, sLod ).g * textureLod( uLawn, mat2( 0.8, -0.6, 0.6, 0.8 ) * sP * 0.027 + 0.43, sLod ).g / ( 0.0836 * 0.0836 );
  vec3 sTone = mix( vec3( 0.93, 0.965, 0.95 ), vec3( 1.07, 1.03, 1.0 ), smoothstep( 0.72, 1.30, sBig ) );
  // blades: a small picture of heights (makeTips), 0.9 to 1.8 points of the finished picture for each of its own whatever the distance. A blade stands: seen from the side it covers what lies behind it, so tips are upright strokes
  float sCell = log2( max( 0.0011 * sD * inversesqrt( max( sDown, 0.08 ) ), 0.0035 ) ), sStep = floor( sCell ), sHigh = 0.042 * min( sqrt( max( 1.0 - sDown * sDown, 0.0 ) ) / max( sDown, 0.05 ), 9.0 );
  float sK = exp2( - sStep ) / 256.0; vec2 sBack = vec2( - sV.x, sV.y ) * sHigh, sDx = dFdx( sP ), sDy = dFdy( sP );
  vec2 sG = mix( sLook( sP * sK, sBack * sK, mat2( 1.0 ), sDx * sK, sDy * sK ), sLook( sP * sK * 0.5 + 0.37, sBack * sK * 0.5, mat2( 0.6, 0.8, -0.8, 0.6 ), sDx * sK * 0.5, sDy * sK * 0.5 ), sCell - sStep );
  float sMuch = smoothstep( 0.5, 2.4, sD ) * ( 1.0 - 0.45 * smoothstep( 18.0, 50.0, sD ) );
  vec3 sFine = mix( vec3( 1.0 ), vec3( sG.x / 0.72 ) * mix( vec3( 0.93, 1.0, 0.96 ), vec3( 1.13, 1.0, 0.94 ), sG.y ), sMuch ) * mix( 1.0, 1.10, smoothstep( 0.6, 0.12, sDown ) );          // at a flat look one sees more tips than gaps
  float sShade = 1.0 - uDark.x * ( 1.0 - 0.45 * sM.b ) * ( 1.0 - 0.35 * max( 0.0, sM.g * 2.0 - 1.01 ) ) * ( 1.0 - smoothstep( 0.30, 0.95, sD / uDark.y ) );
  diffuseColor = vec4( mix( vec3( 1.0 ), sTone * sFine * ( sStripe * sShade ), smoothstep( 0.15, 0.8, sR ) ), 1.0 );
`;

/** The tint of the lawn picture (sRGB, c_site.json, perhaps changed by render/outside.js): blades and picture have the same colour, whoever sets it. */
const tintOf = (sys) => { const M = sys.world?.materials, t = M?.has?.('site_lawn') ? M.def('site_lawn').tint : null; return Array.isArray(t) ? t : [1, 0.96, 0.85]; };

export default {
  name: 'lawn',
  setup(node, hs, sys) {
    this.sys = sys; this.hs = hs; this.sets = null; this.off = []; this.none = without(sys); this.quality(sys.quality); if (!hs.area) return;
    const one = (a) => { const t = new THREE.DataTexture(new Uint8Array(a), 1, 1); t.needsUpdate = true; return t; }, white = one([255, 255, 255, 255]); this.textures = [white];
    this.u = { uMask: { value: null }, uLawn: { value: white }, uTips: { value: null }, uLawnM: { value: new THREE.Matrix3() }, uField: { value: new THREE.Vector4() }, uEye: { value: new THREE.Vector3() }, uFoot: { value: new THREE.Vector3(0, -99, 0) }, uKnown: { value: 0 }, uTint: { value: new THREE.Color().setRGB(...tintOf(sys), THREE.SRGBColorSpace) }, uDark: { value: new THREE.Vector2(DARK, FAR) } };
    sys.world?.materials?.ready?.('site_lawn')?.then?.((s) => { if (this.u && s?.map) { this.u.uLawn.value = s.map; this.u.uLawnM.value.copy(s.map.matrix); this.u.uKnown.value = 1; } }, () => {});
    const calm = sys.world?.materials?.onMaterial?.((m, i) => { if (/^site_lawn(_[bc])?$/.test(i?.name ?? '') && m.isMeshPhysicalMaterial) m.specularIntensity = SHINE; }); if (typeof calm === 'function') this.off.push(calm);
    this.u.uDark.value.x = this.on ? DARK : 0; this.eye = new THREE.Vector3(); this.view = new THREE.Matrix4(); this.pv = new THREE.Matrix4(); this.frustum = new THREE.Frustum(); this.ball = new THREE.Sphere(new THREE.Vector3(), 0.78);
    const off = sys.events?.on?.('quality', (e) => this.quality(e?.level ?? sys.quality)); if (typeof off === 'function') this.off.push(off);
    take('lawn', hs, makeLawn, (r) => { if (this.u) try { this.from = r.from; this.lie(r); } catch (e) { sys.report?.('lawn', e); } });
  },
  /** The finished numbers are there (made_lawn.js). The mask is 2.9 MB: it goes to the card in rows, and grass and sheet come when all of it is there. */
  lie({ info, lists }) {
    const { sys } = this, { w, h, x0, y0 } = info, t = new THREE.DataTexture(lists.all, w, h, THREE.RGBAFormat, THREE.UnsignedByteType); t.magFilter = t.minFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.name = 'lawn mask'; t.needsUpdate = true;
    const tips = new THREE.DataTexture(lists.tips, 256, 256); tips.wrapS = tips.wrapT = THREE.RepeatWrapping; tips.magFilter = THREE.LinearFilter; tips.minFilter = THREE.LinearMipmapLinearFilter; tips.generateMipmaps = true; tips.anisotropy = 4; tips.name = 'lawn tips'; tips.needsUpdate = true; this.textures.push(t, tips);
    this.u.uField.value.set(x0, y0, 1 / (w * CELL), 1 / (h * CELL)); this.u.uMask.value = t; this.u.uTips.value = tips; this.lists = lists; this.info = info;
    const there = () => { if (!this.u) return; Object.assign(this, { mask: { w, h, x0, y0 }, nx: info.nx, ny: info.ny, ox: info.ox, oy: info.oy, tiles: lists.tiles, grows: lists.grows }); if (!this.none.has('carpet')) this.lay(); }, B = sys.shot ? null : sys.budget;
    if (B?.send && sys.renderer) Promise.all([t, tips].map((x) => B.send(x, { name: x.name, rank: () => (B.near?.('ext_yard') ?? 2) + 2 }))).then(there, (e) => { sys.report?.('lawn', e); there(); }); else there();
  },
  quality(level) { this.on = level !== 'low' && !this.none.has('blades'); this.shown = false; if (this.u) this.u.uDark.value.x = this.on ? DARK : 0; if (!this.on) for (const s of this.sets ?? []) s.mesh.visible = false; },
  /** The sheet over all of the lawn, front and back. 6 mm over the ground, and so behind every blade and over the sheets of the dry and lush places (lawn.py); where the ground rises between the nine heights the tile brings the difference along (fraction of its turn, 0.1 = 10 mm). */
  lay() {
    const Q = new Float32Array(27); for (let i = 0; i < 9; i++) { Q[i * 3] = (i % 3) / 2; Q[i * 3 + 2] = Math.floor(i / 3) / 2; }
    const m = new THREE.MeshBasicMaterial({ name: 'lawn_carpet', transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2, fog: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), { uMask, uField, uEye, uDark, uLawn, uTips, uKnown } = this.u;
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, { uMask, uField, uEye, uDark, uLawn, uTips, uKnown }); sh.vertexShader = `${SHEET_V}\n${sh.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = vec3( aTile.x + position.x, lawnHigh( position.xz ) + 0.006 + fract( aTile.z ) * 0.1, aTile.y + position.z ); vAt = transformed; vLane = aLane;')}`;
      sh.fragmentShader = `${SHEET_F}\n${sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>\n${SHEET}`)}`;
    };
    m.customProgramCacheKey = () => 'lawn_carpet'; this.carpet = [];
    for (const back of [0, 1]) {
      const A = back ? this.lists.back : this.lists.front, n = A.length / 16, b = this.info.boxes[back]; if (!n) continue; const g = new THREE.InstancedBufferGeometry(), box = new THREE.Box3(new THREE.Vector3(b[0], b[1], b[2]), new THREE.Vector3(b[3], b[4], b[5]));
      g.setAttribute('position', new THREE.BufferAttribute(Q, 3)); g.setIndex([0, 1, 3, 4].flatMap((k) => [k, k + 3, k + 1, k + 1, k + 3, k + 4])); ['aTile', 'aHigh', 'aMid', 'aLane'].forEach((name, a) => g.setAttribute(name, new THREE.InstancedBufferAttribute(A.subarray(a * n * 4, (a + 1) * n * 4), 4))); g.instanceCount = n; g.boundingBox = box; g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
      const mesh = new THREE.Mesh(g, m); mesh.name = `lawn_carpet_${back ? 'back' : 'front'}`; mesh.matrixAutoUpdate = false; mesh.castShadow = mesh.receiveShadow = false; mesh.renderOrder = 0.05; mesh.raycast = () => {}; mesh.userData.fx = true; this.sys.scene.add(mesh); this.carpet.push(mesh);
    }
  },
  /** The blades. Made when somebody comes near the lawn for the first time. */
  grow() {
    this.sets = Object.entries(STAND).map(([name, s]) => {
      const most = MOST[name], [P, R, B, I, N] = ['P', 'R', 'B', 'I', 'N'].map((k) => this.lists[name + k]), g = new THREE.InstancedBufferGeometry(), at = (n) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(most * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(n, a); return a; };
      g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('aRoot', new THREE.BufferAttribute(R, 2)); g.setAttribute('aBlade', new THREE.BufferAttribute(B, 4)); g.setIndex(new THREE.BufferAttribute(I, 1)); const attrs = [at('aTile'), at('aHigh'), at('aMid'), at('aLane')]; g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4);
      const m = new THREE.MeshStandardMaterial({ name: `lawn_${name}`, roughness: 0.7, side: THREE.DoubleSide }), u = { ...this.u, uSize: { value: new THREE.Vector2(s.w, s.h) }, uFade: { value: new THREE.Vector4() } }; m.userData.render = { type: 'foliage', translucency: 0.06 };          // more of it made every blade darker than the ground: from above black ticks on a bright lawn
      m.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, u); sh.vertexShader = `${HEAD}\n${sh.vertexShader.replace('#include <beginnormal_vertex>', NORMAL).replace('#include <begin_vertex>', BEGIN)}`;
        sh.fragmentShader = `varying vec3 vGrass;\n${sh.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n  diffuseColor.rgb *= vGrass;').replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n  normal = normalize( vNormal ); nonPerturbedNormal = normal;').replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n  material.specularColor *= 0.3; material.specularColorBlended *= 0.3; material.specularF90 = 0.3;')}`;       // both sides of a blade are lit like the lawn. Shine: down there a blade sees a third of the sky, with all of it grass in the shade was blue-grey
      };
      m.customProgramCacheKey = () => 'lawn_blades'; const mesh = new THREE.Mesh(g, m); mesh.name = `lawn_${name}`; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.castShadow = false; mesh.receiveShadow = true; mesh.raycast = () => {}; mesh.userData.fx = true; mesh.visible = false; this.sys.scene.add(mesh); return { name, mesh, attrs, most, fade: u.uFade.value, count: 0 };
    });
  },
  update() {
    const cam = this.sys.camera; if (!this.mask || !cam) return; const e = this.eye, p = cam.matrixWorld.elements, x = p[12], y = p[13], z = p[14], [x0, x1, y0, y1] = this.hs.area, R = FAR, V = this.sys.world?.visibility, out = V?.visibleOutside !== false; this.u.uEye.value.set(x, y, z); if (this.carpet) for (const m of this.carpet) m.visible = out;
    if (!this.on || !out || x < x0 - R || x > x1 + R || -z < y0 - R || -z > y1 + R) { if (this.sets && this.shown) for (const s of this.sets) s.mesh.visible = false; this.shown = false; return; }
    const foot = this.sys.player?.position, f = this.u.uFoot.value; if (foot) f.set(foot.x, foot.y, foot.z);         // position of the player: between the feet
    this.pv.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); if (this.shown && this.pv.equals(this.view)) return; this.view.copy(this.pv); e.set(x, y, z);
    this.frustum.setFromProjectionMatrix(this.pv); for (const s of this.sets ?? []) s.count = 0; const P = V?.cameraRoom ? V.planes?.get('ext_yard') : null;      // from a room only what lies in the windows
    const span = Math.sqrt(Math.max(0, R * R - (y + 0.2) ** 2)), i0 = Math.max(0, Math.floor(x - span) - this.ox), i1 = Math.min(this.nx - 1, Math.floor(x + span) - this.ox), j0 = Math.max(0, Math.floor(-z - span) - this.oy), j1 = Math.min(this.ny - 1, Math.floor(-z + span) - this.oy), c = this.ball.center;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const k = j * this.nx + i; if (!this.grows[k]) continue; const o = k * 16, T = this.tiles; c.set(T[o] + 0.5, T[o + 4] + 0.03, T[o + 1] + 0.5); const dx = c.x - x, dy = c.y - y, dz = c.z - z, d = Math.sqrt(dx * dx + dy * dy + dz * dz); if (d > R + 0.6 || !this.frustum.intersectsSphere(this.ball)) continue;
      if (P) { let gone = false; for (let q = 0; q < 16 && !gone; q += 4) gone = P[q] * c.x + P[q + 1] * c.y + P[q + 2] * c.z + P[q + 3] < -this.ball.radius; if (gone) continue; }
      if (!this.sets) this.grow(); if (d < NEAR + 1.0) this.put(this.sets[0], o); if (d > NEAR - 1.7) this.put(this.sets[1], o);
    }
    if (!this.sets) return; for (const s of this.sets) { s.mesh.geometry.instanceCount = s.count; s.mesh.visible = s.count > 0; if (s.count) for (const a of s.attrs) { a.clearUpdateRanges(); a.addUpdateRange(0, s.count * 4); a.needsUpdate = true; } } this.shown = true;
    this.sets[0].fade.set(-2, -1, NEAR - 0.8, NEAR); this.sets[1].fade.set(NEAR - 0.8, NEAR, R * 0.55, R);
  },
  put(s, o) { if (s.count >= s.most) return; const n = s.count++ * 4, T = this.tiles; for (let a = 0; a < s.attrs.length; a++) { const A = s.attrs[a].array, q = o + a * 4; A[n] = T[q]; A[n + 1] = T[q + 1]; A[n + 2] = T[q + 2]; A[n + 3] = T[q + 3]; } },
  dispose() { for (const f of this.off) f(); for (const m of [...(this.sets ?? []).map((s) => s.mesh), ...(this.carpet ?? [])]) { m.removeFromParent(); m.geometry.dispose(); m.material.dispose(); } for (const t of this.textures ?? []) t.dispose(); this.sets = this.carpet = this.lists = null; this.mask = null; this.u = null; },
};
