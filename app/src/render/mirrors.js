// Planar mirrors. The room is drawn from the mirrored camera into a smaller target, only for the mirror that fills
// most of the picture (and for others in the same plane: two mirrors above one vanity). Everything else that is a mirror shows the room probe.
import * as THREE from 'three';
import { OneOutput } from './oneoutput.js';
import { apartOf, packed, Whole } from './onepicture.js';
import { GLSL_OCT, GLSL_PROBE_TEX, GLSL_PROBE_ENV } from './glsl.js';
import { GLSL_OUTSIDE } from './outside.js';
import { without } from './config.js';
import { share } from '../world/uniforms.js';

const VERT = /* glsl */`
varying vec3 vW; varying vec3 vN; varying vec3 vV;
void main() {
  vec4 w = modelMatrix * vec4( position, 1.0 );
  vW = w.xyz; vN = mat3( modelMatrix ) * normal; vV = ( viewMatrix * w ).xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
}
`;
const FRAG = /* glsl */`
layout(location = 1) out highp vec4 hlOut1;
layout(location = 2) out highp vec4 hlOut2;
uniform float hlMode;
uniform sampler2D uTex;
uniform mat4 uTexM;
uniform vec4 uPlane;            // world plane of the glass, set in every frame: it hangs on a door or was pushed
uniform float uFlat;            // metres from that plane within which this is the flat glass, below 0 = curved, use its own normals
uniform float uOn;
uniform vec3 uTint;
#ifdef MIRROR_OUT
uniform highp sampler2D uDepth; // depth of the mirrored picture, its texels lie on those of uTex
uniform mat4 uBack;             // from its clip space back into the world
#endif
varying vec3 vW; varying vec3 vN; varying vec3 vV;
${GLSL_OCT}
${GLSL_PROBE_TEX}
${GLSL_PROBE_ENV}
#ifdef MIRROR_OUT
float lum( vec3 c ) { return dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ); }
${GLSL_OUTSIDE}
#endif
/** The mirrored picture at q (0..1). A window in it is a window too: the garden is held back like in the window itself (outside.js), each texel by itself, so that glazing bars keep soft edges. */
vec3 pictureAt( vec2 q ) {
#ifdef MIRROR_OUT
  if ( uIndoors > 0.004 ) {
    ivec2 size = textureSize( uTex, 0 );
    vec2 t = clamp( q, vec2( 0.0 ), vec2( 1.0 ) ) * vec2( size ) - 0.5, f = fract( t );
    ivec2 at = ivec2( floor( t ) );
    vec3 sum = vec3( 0.0 );
    for ( int i = 0; i < 4; i ++ ) {
      ivec2 o = ivec2( i % 2, i / 2 ), k = clamp( at + o, ivec2( 0 ), size - ivec2( 1 ) );
      vec3 e = texelFetch( uTex, k, 0 ).rgb;
      float d = texelFetch( uDepth, k, 0 ).r;
      vec4 w = uBack * vec4( vec3( ( vec2( k ) + 0.5 ) / vec2( size ), d ) * 2.0 - 1.0, 1.0 );
      if ( d >= 1.0 || isOutside( w.xyz / w.w ) ) e = heldBack( e );
      sum += e * ( o.x > 0 ? f.x : 1.0 - f.x ) * ( o.y > 0 ? f.y : 1.0 - f.y );
    }
    return sum;
  }
#endif
  return texture2D( uTex, q ).rgb;
}
void main() {
  vec3 n = normalize( vN ) * ( gl_FrontFacing ? 1.0 : -1.0 ), v = normalize( cameraPosition - vW );
  // Glass is flat, its corner normals are not: rounded at the rim and packed into few bits they lean up to 18 degrees, and everything seen in
  // it rippled. So the plane decides, for the picture and for the room probe. A cut edge (6 degrees and more) keeps its own direction.
  vec3 g = cross( dFdx( vW ), dFdy( vW ) );
  if ( abs( dot( vW, uPlane.xyz ) + uPlane.w ) < uFlat && dot( n, uPlane.xyz ) > 0.9 && abs( dot( g, uPlane.xyz ) ) > 0.9969 * length( g ) ) n = uPlane.xyz;
  float nv = clamp( dot( n, v ), 0.0, 1.0 );
  vec3 c;
  bool flat_ = uOn > 0.5 && hlMode < 0.5 && dot( n, uPlane.xyz ) > 0.995 && abs( dot( vW, uPlane.xyz ) + uPlane.w ) < 0.012;
  if ( flat_ ) {
    vec4 p = uTexM * vec4( vW, 1.0 );
    c = pictureAt( p.xy / p.w );
  } else {
    hlPickProbes( vW + n * 0.004, vW + n * 0.12 );
    c = hlEnv( reflect( - v, n ), 0.02 );
  }
  // silver behind glass: the glass itself adds a little at flat angles
  c *= mix( uTint, vec3( 0.97 ), pow( 1.0 - nv, 5.0 ) );
  gl_FragColor = vec4( c, 0.0 );
  if ( hlMode < 0.5 ) {
    vec3 vn = normalize( mat3( viewMatrix ) * n ); vn /= abs( vn.x ) + abs( vn.y ) + abs( vn.z );
    vec2 e = vn.z >= 0.0 ? vn.xy : ( 1.0 - abs( vn.yx ) ) * vec2( vn.x >= 0.0 ? 1.0 : -1.0, vn.y >= 0.0 ? 1.0 : -1.0 );
    hlOut1 = vec4( 0.0, 0.0, 0.0, - vV.z ); hlOut2 = vec4( e * 0.5 + 0.5, 0.02, 0.0 );
  } else { hlOut1 = vec4( 0.0 ); hlOut2 = vec4( 0.0 ); }
}
`;

const RESTS = 72;               // pictures
const nothing = () => false;

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _n = new THREE.Vector3(), _p = new THREE.Vector3();
const _whole = new THREE.Matrix4(), _cut = new THREE.Matrix4(), _corner = new THREE.Vector3();
const _q = new THREE.Vector4(), _plane = new THREE.Plane(), _m3 = new THREE.Matrix3(), _f = new THREE.Frustum(), _m = new THREE.Matrix4(), _s = new THREE.Sphere();

/**
 * Largest flat face of a mesh in local space: {normal, center, radius, share}. share: how much of what looks about that way (26 degrees) is this
 * face, 1 for a pane, little for a shaving mirror or a glass ball. A pane has two of them: the one that looks into `room` (Box3 in
 * world space, may be missing) wins, else the front (+Z in three.js, -Y in Blender).
 */
function mirrorPlane(mesh, room) {
  const g = mesh.geometry, pos = g.attributes.position, idx = g.index, n = idx ? idx.count : pos.count, faces = [];
  if (!g.boundingSphere) g.computeBoundingSphere();
  const near = g.boundingSphere.radius * 0.005;                 // triangles this close to one plane are one face, in the units of the mesh
  for (let i = 0; i + 2 < n; i += 3) {
    const at = (k) => (idx ? idx.getX(i + k) : i + k);
    _a.fromBufferAttribute(pos, at(0)); _b.fromBufferAttribute(pos, at(1)); _c.fromBufferAttribute(pos, at(2));
    const m = _p.copy(_a).add(_b).add(_c).divideScalar(3);
    _n.crossVectors(_b.sub(_a), _c.sub(_a));
    const area = _n.length() / 2;
    if (!(area > 0)) continue;
    _n.normalize();
    const d = _n.dot(m);
    let b = faces.find((x) => x.n0.dot(_n) > 0.999 && Math.abs(x.d0 - d) < near);
    if (!b) faces.push((b = { n0: _n.clone(), d0: d, area: 0, normal: new THREE.Vector3(), center: new THREE.Vector3(), box: new THREE.Box3() }));
    b.area += area; b.normal.addScaledVector(_n, area); b.center.addScaledVector(m, area);
    for (let k = 0; k < 3; k++) b.box.expandByPoint(_a.fromBufferAttribute(pos, at(k)));
  }
  if (!faces.length) return null;
  for (const b of faces) { b.normal.normalize(); b.center.divideScalar(b.area); }
  let best = faces[0];
  for (const b of faces) if (b.area * (1 + 0.05 * b.normal.z) > best.area * (1 + 0.05 * best.normal.z)) best = b;
  if (room) {
    mesh.updateWorldMatrix(true, false);
    const looksIn = (b) => room.containsPoint(_b.copy(b.normal).transformDirection(mesh.matrixWorld).multiplyScalar(0.25).add(_a.copy(b.center).applyMatrix4(mesh.matrixWorld)));
    if (!looksIn(best)) best = faces.filter((b) => b.area > best.area * 0.5 && b.normal.dot(best.normal) < -0.99 && looksIn(b)).sort((p, q) => q.area - p.area)[0] || best;
  }
  // packed corners tilt small triangles by a few degrees: up to 5 degrees and as near to the plane as above they are still the pane
  let all = 0, flat = 0, d = best.normal.dot(best.center); for (const b of faces) if (b.normal.dot(best.normal) > 0.9) { all += b.area; if (b.normal.dot(best.normal) > 0.9962 && Math.abs(best.normal.dot(b.center) - d) < near) flat += b.area; }
  return { normal: best.normal, center: best.center, radius: best.box.getSize(new THREE.Vector3()).length() / 2, share: flat / all };
}

export class Mirrors {
  /** outside: outside.js, for the garden seen in a mirror (may be missing: then it is as bright as it is). */
  constructor(renderer, sys, shared, probeUniforms, outside = null) {
    this.renderer = renderer; this.sys = sys; this.shared = shared; this.probeUniforms = probeUniforms;
    const off = without(sys); this.cut = !off.has('mirrorcut'); this.bent = off.has('flatmirror'); this.outside = off.has('mirrorout') ? null : outside;
    if (outside) { const { uHeld, uOut, uIndoors } = outside.uniforms; Object.assign(shared, share({ uHeld, uOut, uIndoors })); }      // window panes hold their reflection back as the garden behind them (glsl.js, HL_HELD). Before the first material is built
    this.list = [];
    this.target = null; this.solid = null; this.owner = null;
    this.width = 1; this.height = 1; this.scale = 0.67; this.every = 1; this.tick = 0;
    this.camera = new THREE.PerspectiveCamera();
    this.camera.matrixAutoUpdate = false;
    this.camera.matrixWorldAutoUpdate = false; this.camera.updateMatrixWorld = () => {};      // draw() places it, nobody else
    this.wide = new THREE.PerspectiveCamera(165, 1, 0.02, 200);              // looks out of the mirror
    this.wide.updateProjectionMatrix(); this.wide.fov = 50;                   // visibility.js reads fov only for sizes in pixels
    this.rendered = 0;
  }

  configure(q) { this.scale = q.mirror; this.every = q.mirrorEvery; this.resize(this.width, this.height); }

  resize(w, h) {
    this.width = w; this.height = h;
    if (this.solid) { this.solid.depthTexture = null; this.solid.dispose(); this.solid = null; } if (this.target) { this.target.depthTexture?.dispose(); this.target.dispose(); this.target = null; }
    this.owner = null;
    for (const m of this.list) this.blank(m, true);
  }

  /** guard.js: the shader does not build with the garden held back in it. */
  leaveOut(name) { if (name !== 'mirrorout' || !this.outside) return; this.outside = null; for (const m of this.list) { delete m.material.defines.MIRROR_OUT; m.material.needsUpdate = true; } }

  /** A mirror without the picture. off: and without its use, until it is drawn again. */
  blank(m, off = false) { const u = m.uniforms; u.uTex.value = null; if (u.uDepth) u.uDepth.value = null; if (off) u.uOn.value = 0; }

  /** Where the glass is now: it hangs on a door or was pushed. Out: middle and direction in the world. */
  place(m, center, normal) {
    const o = m.mesh; center.copy(m.plane.center).applyMatrix4(o.matrixWorld); normal.copy(m.plane.normal).applyMatrix3(_m3.getNormalMatrix(o.matrixWorld)).normalize();
    m.uniforms.uPlane.value.set(normal.x, normal.y, normal.z, -normal.dot(center));
  }

  /** node: a mesh, or anything that contains meshes with a mirror material. room: box of the room they hang in. */
  add(node, room = null) {
    const added = [];
    node.traverse((o) => {
      if (!o.isMesh || this.list.some((m) => m.mesh === o)) return;
      const mat = Array.isArray(o.material) ? o.material[0] : o.material, hs = mat && mat.userData && mat.userData.hs;
      if (o !== node && !(hs && hs.type === 'mirror') && !(mat && mat.userData.render && mat.userData.render.type === 'mirror')) return;
      const plane = mirrorPlane(o, room);
      if (!plane) return;
      const uniforms = {
        ...this.probeUniforms, hlMode: this.shared.hlMode, uTex: { value: null }, uTexM: { value: new THREE.Matrix4() }, uPlane: { value: new THREE.Vector4(0, 1, 0, 1e6) }, uOn: { value: 0 },
        uFlat: { value: !this.bent && plane.share > 0.75 ? 0.012 : -1 },
        uTint: { value: new THREE.Color(0.9, 0.925, 0.915) },
        ...(this.outside ? { ...this.outside.uniforms, uDepth: { value: null }, uBack: { value: new THREE.Matrix4() } } : null),
      };
      const material = new THREE.ShaderMaterial({ name: 'mirror', vertexShader: VERT, fragmentShader: FRAG, uniforms, defines: this.outside ? { MIRROR_OUT: '' } : {} });
      material.userData.renderInternal = material.userData.hlOutputs = true;
      // prints on the glass (wear.js) look at the picture a second time, blurred: they get the garden held back too, or every finger mark in front of a mirrored window would shine
      material.onBeforeCompile = heldEverywhere;
      material.userData.hs = hs;                                   // still recognisable as the world material it replaces
      if (mat.userData.u && !Array.isArray(o.material)) material.userData.standIn = mat;      // shown until the shader of the mirror is there (quick.js)
      const m = { mesh: o, plane, uniforms, material, original: o.material, home: room };
      o.material = material;
      o.updateWorldMatrix(true, false); this.place(m, _a, _n);      // now and not at the first look into it: the room probes are captured before that
      this.list.push(m); added.push(m);
    });
    return added.length;
  }

  remove(mesh) {
    const i = this.list.findIndex((m) => m.mesh === mesh);
    if (i < 0) return;
    if (this.owner === this.list[i]) this.owner = null;
    mesh.material = this.list[i].original;
    this.list[i].material.dispose();
    this.list.splice(i, 1);
  }

  /** A room goes: its mirrors as well. */
  removeBelow(root) { for (const m of this.list.filter((x) => below(x.mesh, root))) this.remove(m.mesh); }

  /**
   * Draws the most visible mirror. jitter = sub-pixel offset of the main view in pixels. quiet: pictures since anything moved (-1 = always draw, stills).
   * In motion every second picture is enough: the glass takes it from its place in the world, only what stands behind glass lags by 16 ms. Once everything rests,
   * RESTS more pictures smooth its edges, then it stays as it is.
   */
  update(camera, jitter, quiet = -1) {
    if (!this.list.length) return false;
    this.tick++;
    _f.setFromProjectionMatrix(_m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const eye = _p.setFromMatrixPosition(camera.matrixWorld).clone();
    let best = null, score = 0.0004;
    for (const m of this.list) {
      const o = m.mesh;
      if (o.layers.mask === 0 || !shown(o)) continue;
      const c = _a, n = _n; this.place(m, c, n);
      const view = _b.subVectors(eye, c), front = view.dot(n);
      if (front < 0.01) continue;
      const r = m.plane.radius * o.matrixWorld.getMaxScaleOnAxis(), d = view.length();
      if (!_f.intersectsSphere(_s.set(c, r))) continue;
      const s = (r * r) / Math.max(d * d, r * r * 0.25) * Math.max(front / d, 0.05) * (m === this.owner ? 1.3 : 1);
      if (s > score) { score = s; best = m; }
    }
    if (this.owner !== best) for (const m of this.list) m.uniforms.uOn.value = 0;
    this.owner = best;
    if (!best) return false;
    if (best.uniforms.uOn.value > 0.5 && quiet >= 0 && (quiet > RESTS || this.tick % Math.max(this.every, 2))) return false;
    this.draw(best, camera, eye, jitter);
    this.share(best);
    return true;
  }

  /** Other mirrors in the plane of this one and in the same room see the same mirrored room: the picture in `from` holds for them too, at no cost.
      Not in another room on the same line of the wall: what can only be seen from there was left out of this picture. */
  share(from) {
    for (const m of this.list) {
      if (m === from) continue;
      const u = m.uniforms, on = this.together(m, from);
      u.uOn.value = on ? 1 : 0; u.uTex.value = on ? this.target.texture : null; if (on) u.uTexM.value.copy(from.uniforms.uTexM.value);
      if (u.uDepth) { u.uDepth.value = on ? this.target.depthTexture : null; if (on) u.uBack.value.copy(from.uniforms.uBack.value); }
    }
  }

  together(m, from) {
    const p = from.uniforms.uPlane.value, u = m.uniforms, q = u.uPlane.value;
    return m === from || (m.home === from.home && u.uFlat.value > 0 && q.x * p.x + q.y * p.y + q.z * p.z > 0.9995 && Math.abs(_c.copy(m.plane.center).applyMatrix4(m.mesh.matrixWorld).dot(_n.set(p.x, p.y, p.z)) + p.w) < 0.005);
  }

  /**
   * The part of the mirrored picture in which the glass lies, in its pixels: [left, bottom, width, height]. Nothing else of it is ever looked at, so nothing else is drawn, and what cannot be seen
   * in the glass is left out before it costs a call. The mirror of the foyer covers 2 % of the picture there and had the whole house drawn for it. null = all of it, [] = nothing to be seen.
   */
  part(m, cam, w, h) {
    if (!this.cut) return null;
    const vp = _cut.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); let x0 = 1, y0 = 1, x1 = -1, y1 = -1;
    for (const o of this.list) {
      if (!this.together(o, m) || !shown(o.mesh)) continue;
      const g = o.mesh.geometry; if (!g.boundingBox) g.computeBoundingBox(); const a = g.boundingBox.min, b = g.boundingBox.max;
      for (let i = 0; i < 8; i++) {
        _corner.set(i & 1 ? b.x : a.x, i & 2 ? b.y : a.y, i & 4 ? b.z : a.z).applyMatrix4(o.mesh.matrixWorld);
        const e = vp.elements, W = e[3] * _corner.x + e[7] * _corner.y + e[11] * _corner.z + e[15]; if (W < 0.05) return null;      // beside or behind the eye
        const X = (e[0] * _corner.x + e[4] * _corner.y + e[8] * _corner.z + e[12]) / W, Y = (e[1] * _corner.x + e[5] * _corner.y + e[9] * _corner.z + e[13]) / W;
        x0 = Math.min(x0, X); x1 = Math.max(x1, X); y0 = Math.min(y0, Y); y1 = Math.max(y1, Y);
      }
    }
    // finger prints on the glass look a hundredth of the picture to the side (wear.js)
    const rim = 0.011, px = (v, n, up) => Math.min(Math.max((up ? Math.ceil : Math.floor)((v * 0.5 + 0.5 + (up ? rim : -rim)) * n) + (up ? 2 : -2), 0), n), l = px(x0, w, false), r = px(x1, w, true), u = px(y0, h, false), o = px(y1, h, true);
    return x1 < -1 || x0 > 1 || y1 < -1 || y0 > 1 || r - l < 1 || o - u < 1 ? [] : [l, u, r - l, o - u];
  }

  /**
   * What is seen in the glass, by the rules of the main view (world/visibility.js): room by room through the doorways, far things in their batches. That needs an eye in the room, and the mirrored one
   * stands behind the wall. So the way through the rooms begins at the glass, while the view, that is the matrices, stays the one of the mirrored eye. Sizes count in pixels of the mirrored picture.
   */
  see(vis, cam, center, normal, h, fov) {
    const { sys } = this, O = sys.world.occlusion, hides = O?.hides, set = sys.settings, small = set?.minPixels, e = cam.matrixWorld.elements, x = e[12], y = e[13], z = e[14];
    e[12] = center.x + normal.x * 0.04; e[13] = center.y + normal.y * 0.04; e[14] = center.z + normal.z * 0.04;
    cam.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(Math.tan(THREE.MathUtils.degToRad(fov) / 2) * (sys.canvas.height || 900) / h));
    if (hides) O.hides = nothing; if (set) set.minPixels = Math.max(small || 0, 2);      // what stands behind the sofa for the eye may well be seen in the mirror
    try { vis.apply(cam); } finally { e[12] = x; e[13] = y; e[14] = z; cam.fov = fov; if (hides) O.hides = hides; if (set) set.minPixels = small; }
  }

  /** Leaves out rooms that cannot be seen from the glass and things smaller than two pixels. The mirrored eye itself stands behind the wall, so portals cannot be followed from there. */
  cull(vis, cam, center, normal, h) {
    const { sys, wide } = this, { records, batches } = sys.world;
    wide.position.copy(center).addScaledVector(normal, 0.04); wide.up.set(0, 1, 0);
    if (Math.abs(normal.y) > 0.9) wide.up.set(0, 0, 1);
    wide.lookAt(_c.copy(wide.position).add(normal)); wide.updateMatrixWorld(true);
    vis.apply(wide);
    const rooms = new Set(vis.visibleRooms);
    vis.apply(cam, { all: true });
    if (!records || !records.byRoom || !rooms.size) return;
    const px = h / Math.tan(THREE.MathUtils.degToRad(cam.fov) / 2);       // pixels across at 1 m for a radius of 1 m
    for (const [room, list] of records.byRoom) {
      const seen = rooms.has(room);
      for (const r of list) if (!seen || (r.radius * px) / Math.max(r.center.distanceTo(cam.position), 0.05) < 2) r.culled = true;
    }
    if (batches && batches.batches) for (const b of batches.batches) if (!rooms.has(b.userData.room)) b.culled = true;
  }

  draw(m, camera, eye, jitter) {
    const { renderer, sys } = this, cam = this.camera;
    const w = Math.max(64, Math.round(this.width * this.scale)), h = Math.max(64, Math.round(this.height * this.scale));
    if (!this.target) {
      const one = apartOf(renderer) !== null; this.target = new THREE.WebGLRenderTarget(w, h, { count: one ? 1 : 3, type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, colorSpace: THREE.NoColorSpace });
      this.target.texture.name = 'mirror'; if (!one) for (const k of [1, 2]) this.target.textures[k].type = THREE.UnsignedByteType;      // nobody reads those two (glsl.js, hlOut1)
      if (this.outside || one) { const d = this.target.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); d.minFilter = d.magFilter = THREE.NearestFilter; d.name = 'mirror depth'; if (one) this.solid = packed(w, h, d, 'mirror solid'); }
    }
    const center = _a, normal = _n; this.place(m, center, normal);
    // mirrored eye, direction and up vector: a proper camera whose picture is flipped by the texture matrix
    const flip = (v) => v.addScaledVector(normal, -2 * v.dot(normal));
    cam.position.copy(flip(_b.subVectors(eye, center))).add(center);
    const e = camera.matrixWorld.elements;
    const look = flip(new THREE.Vector3(-e[8], -e[9], -e[10])).add(cam.position);
    cam.up.copy(flip(new THREE.Vector3(e[4], e[5], e[6])));
    cam.matrixWorld.setPosition(cam.position);      // lookAt() starts from there, and this camera does not update itself: it looked from where it was a picture ago
    cam.lookAt(look);
    cam.updateMatrix(); cam.matrixWorld.copy(cam.matrix); cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
    cam.fov = camera.fov; cam.aspect = camera.aspect; cam.near = camera.near; cam.far = camera.far;
    cam.projectionMatrix.copy(camera.projectionMatrix);
    // mirrored left and right, bias to 0..1
    m.uniforms.uTexM.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
    // oblique near plane on the mirror surface (Lengyel)
    _plane.setFromNormalAndCoplanarPoint(normal, center).applyMatrix4(cam.matrixWorldInverse);
    const P = cam.projectionMatrix, c = _q.set(_plane.normal.x, _plane.normal.y, _plane.normal.z, _plane.constant + 0.002);
    const qx = (Math.sign(c.x) + P.elements[8]) / P.elements[0], qy = (Math.sign(c.y) + P.elements[9]) / P.elements[5], qw = (1 + P.elements[10]) / P.elements[14];
    c.multiplyScalar(2 / (c.x * qx + c.y * qy - c.z + c.w * qw));
    P.elements[2] = c.x; P.elements[6] = c.y; P.elements[10] = c.z + 1; P.elements[14] = c.w;
    P.elements[8] -= 2 * jitter.x / w; P.elements[9] -= 2 * jitter.y / h;      // same sub-pixel pattern as the main view
    cam.projectionMatrixInverse.copy(P).invert();
    if (m.uniforms.uBack) m.uniforms.uBack.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse);

    // only the part with the glass: its own window of the target, and a camera that sees no more than that. Every pixel in it comes out as in the whole picture
    const part = this.part(m, cam, w, h), T = this.target, lens = sys.world?.crowd?.lens, pixels = lens?.pixels; if (part && !part.length) { m.uniforms.uTex.value = null; m.uniforms.uOn.value = 0; return; }
    const [L, B, WW, HH] = part ?? [0, 0, w, h]; this.area = (WW * HH) / (w * h);
    for (const t of this.solid ? [T, this.solid] : [T]) { t.viewport.set(L, B, WW, HH); t.scissor.set(L, B, WW, HH); t.scissorTest = !!part; }
    if (part) {
      _whole.copy(P); const sx = w / WW, sy = h / HH, tx = (w - 2 * L - WW) / WW, ty = (h - 2 * B - HH) / HH, p = P.elements;
      for (let i = 0; i < 16; i += 4) { p[i] = sx * p[i] + tx * p[i + 3]; p[i + 1] = sy * p[i + 1] + ty * p[i + 3]; }
      cam.projectionMatrixInverse.copy(P).invert();
    }
    if (this.cut && lens) lens.pixels = HH;      // crowd.js: a shape has to be as fine as the points of this picture
    const vis = sys.world && sys.world.visibility;
    let applied = false;
    if (vis && vis.apply) { try { applied = true; if (this.cut) this.see(vis, cam, center, normal, h, camera.fov); else this.cull(vis, cam, center, normal, h); } catch (err) { sys.report && sys.report('render.mirrors', err); } }
    for (const x of this.list) this.blank(x);                     // a mirror seen in a mirror must not read the picture that is being drawn
    this.shared.hlMode.value = 1;
    try { if (this.solid) (this.whole ??= new Whole(renderer, sys.scene)).render(cam, this.solid, T); else { renderer.setRenderTarget(T); renderer.clear(); (this.whole ??= new OneOutput(renderer, sys.scene)).render(cam); } } finally { this.shared.hlMode.value = 0; if (part) { P.copy(_whole); cam.projectionMatrixInverse.copy(P).invert(); } if (lens) lens.pixels = pixels; }
    if (applied) vis.apply(sys.camera, AGAIN);
    m.uniforms.uTex.value = this.target.texture; if (m.uniforms.uDepth) m.uniforms.uDepth.value = this.target.depthTexture;
    m.uniforms.uOn.value = 1;
    this.rendered++;
  }
}

const AGAIN = { all: false };      // not the look that begins a picture: probes.js draws before that one
function heldEverywhere(shader) { const f = shader.fragmentShader, at = f.indexOf('void main()'); if (at > 0) shader.fragmentShader = f.slice(0, at) + f.slice(at).replaceAll('texture2D( uTex, ', 'pictureAt( '); }
function below(o, root) { for (let p = o; p; p = p.parent) if (p === root) return true; return false; }
function shown(o) { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; }
