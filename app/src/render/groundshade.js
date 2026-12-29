// The soft shadow that chairs, stools and side tables leave on the floor. They can be carried away, so the lightmap does not know them,
// and what screen-space occlusion finds under them ends after a hand's breadth: they seemed to float. Every kind of thing gets a small
// picture of how much of the light from above it takes away from the floor around it (made once, 128 directions, a few in each frame).
// All of these are laid into one map of the floor around the camera, again only when something moved. ao.js reads that map.
// Heavy things (chairs, stools) are in the lightmap after all, at the place where they stood during the bake. As long as they stand there
// nothing is done. Once they were moved, the same picture takes the old shadow away and puts one down at the new place.
import * as THREE from 'three';
import HOUSE from '../../../spec/house.json';
import { target, fsMaterial } from './fullscreen.js';
import { proxyOf } from './shadows.js';

const DIRECTIONS = 128, PER_FRAME = 2;          // rays per texel of a picture, how many of them are drawn in one frame
const SLICE = 8;                                 // things at rest are looked at once in so many pictures, what the physics moves in every one
const NEW = 12;                                 // things that are looked at for the first time in one frame
const PIXELS = 256, MARGIN = 0.75;              // size of a picture, metres it reaches beyond the thing
const MAP = 1024, SPAN = 16, STEP = 2;          // floor map: texels, metres, metres between two places of its middle
const LARGEST = 1.6, SMALLEST = 0.12;           // metres of radius: bigger things are furniture that is baked, smaller ones get enough from ao.js
const LIFTED = 0.25;                            // metres above the floor at which the shadow is gone
const BAKED = 3;                                // kg from which the shadow of a thing is in the lightmap (HEAVY in blender/scene/assemble.py)
const FLOORS = Object.values(HOUSE.levels).map((l) => l.floor).sort((a, b) => a - b);

// everything above the plane is pushed along the light onto it
const FLAT_VERT = /* glsl */`
precision highp float;
in vec3 position;
uniform mat4 modelMatrix;
uniform mat4 uToLocal;
uniform vec3 uDir;
uniform vec4 uPlane;           // middle x, z, 1 / half width, height
out float vUp;
void main() {
  vec3 p = ( uToLocal * modelMatrix * vec4( position, 1.0 ) ).xyz;
  vUp = p.y - uPlane.w;
  gl_Position = vec4( ( p.xz - uDir.xz * ( vUp / uDir.y ) - uPlane.xy ) * uPlane.z, 0.0, 1.0 );
}`;
const FLAT_FRAG = /* glsl */`
precision mediump float;
in float vUp;
layout(location = 0) out vec4 o0;
void main() { if ( vUp < 0.0 ) discard; o0 = vec4( 1.0 ); }`;

// a picture is laid on the floor. Its texels: share of the light that is blocked, the same times the direction it came from
const LAY_VERT = /* glsl */`
precision highp float;
in vec3 position;
uniform mat4 modelMatrix;
uniform vec4 uPlane;
uniform vec3 uBox;             // corner of the map x, z, 1 / size
out vec2 vAt;
void main() {
  vAt = position.xy;
  vec3 w = ( modelMatrix * vec4( uPlane.x + position.x / uPlane.z, uPlane.w, uPlane.y + position.y / uPlane.z, 1.0 ) ).xyz;
  gl_Position = vec4( ( w.xz - uBox.xy ) * uBox.z * 2.0 - 1.0, 0.0, 1.0 );
}`;
const LAY_FRAG = /* glsl */`
precision highp float;
in vec2 vAt;
uniform sampler2D uPicture;
uniform vec4 uLight;           // where the light comes from in the axes of the thing, see lightfield.js; w = strength
uniform float uBack;           // 1 = give the light back that the lightmap lost here
layout(location = 0) out vec4 o0;
void main() {
  vec4 t = texture( uPicture, vAt * 0.5 + 0.5, uBack * 2.0 );       // the baked shadow is softer than the real one
  float blocked = clamp( ( t.x + dot( t.yzw, uLight.xyz ) ) / ( 1.0 + 0.6667 * uLight.y ), 0.0, 1.0 );
  vec2 e = 1.0 - smoothstep( vec2( 0.72 ), vec2( 1.0 ), abs( vAt ) );
  blocked *= uLight.w * e.x * e.y;
  o0 = vec4( uBack > 0.5 ? 1.0 / ( 1.0 - min( blocked, 0.6 ) ) : 1.0 - blocked );
}`;

const raw = (name, vertexShader, fragmentShader, uniforms, extra) => {
  const m = new THREE.RawShaderMaterial({ name, glslVersion: THREE.GLSL3, vertexShader, fragmentShader, uniforms, depthTest: false, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, ...extra });
  m.userData.renderInternal = m.userData.hlOutputs = true;
  return m;
};
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _v = new THREE.Vector3(), _d = new THREE.Vector3(), _at = new THREE.Vector3(), _scale = new THREE.Vector3(), _box = new THREE.Box3();

/** Direction i of n, spread evenly with the weight of a level floor (more from above). */
function direction(i, n, out) {
  const r = Math.sqrt((i + 0.5) / n), a = i * 2.39996323;
  return out.set(r * Math.cos(a), Math.sqrt(Math.max(1 - r * r, 0.004)), r * Math.sin(a));
}
/** How far two places are from each other: metres, a turn counts as well. */
function apart(a, b) { let d = 0; for (let i = 0; i < 11; i++) d += Math.abs(a[i] - b[i]) * 0.12; return d + Math.hypot(a[12] - b[12], a[13] - b[13], a[14] - b[14]); }
/** The floor below a height, or -Infinity. */
export const floorBelow = (y) => { let f = -Infinity; for (const l of FLOORS) if (l <= y) f = l; return f; };

export class GroundShade {
  /** field: lightfield.js */
  constructor(renderer, fs, sys, field) {
    this.renderer = renderer; this.fs = fs; this.sys = sys; this.field = field;
    this.props = [];                    // {node, parts, key, plane, home, tick, was, shown, picture, mesh, trace}: everything that can be carried. home: place during the bake, or null
    this.unfit = new WeakSet();         // nodes that never need one
    this.pictures = new Map();          // key -> {target, node, parts, plane, done}: only of what stands on a floor or stood on one
    this.queue = []; this.byNode = new Map(); this.turn = 0;
    this.stale = true; this.dirty = true; this.floor = NaN;
    this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false;
    this.camera = new THREE.Camera(); this.camera.matrixWorldAutoUpdate = false;
    this.flat = raw('ground flat', FLAT_VERT, FLAT_FRAG, { uToLocal: { value: null }, uDir: { value: new THREE.Vector3() }, uPlane: { value: null } }, { blending: THREE.NoBlending });
    this.mask = null;
    this.add = fsMaterial('ground add', 'uniform sampler2D uMask; uniform vec4 uAdd; void main() { o0 = texelFetch( uMask, ivec2( gl_FragCoord.xy ), 0 ).r * uAdd; }', { uMask: { value: null }, uAdd: { value: new THREE.Vector4() } },
      {}, { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true });
    this.quad = new THREE.PlaneGeometry(2, 2);
    this.box = new THREE.Vector3(0, 0, 1 / SPAN);
    this.map = null;
    this.drawn = 0;                     // maps drawn since start
    this.uniforms = { uGround: { value: null }, uGroundBox: { value: new THREE.Vector4(0, 0, 0, 0) } };       // corner x, z, 1 / size (0 = no map), height of the floor
  }

  /** Rooms came or went. */
  invalidate() { this.stale = true; }

  /** Looks for things that can be carried and stand on a floor or could. */
  collect(all) {
    this.stale = false; this.dirty = true;
    const old = new Map(this.props.map((p) => [p.node, p])), used = new Set(); let fresh = 0;
    this.props = [];
    for (const room of this.sys.world.rooms.values()) for (const { node, hs } of room.loaded === false ? [] : room.entities) {
      if (!hs.prop || this.unfit.has(node)) continue;
      let p = old.get(node);
      if (!p) {
        if (!all && ++fresh > NEW) { this.stale = true; continue; }          // the rest comes in the next frames
        p = this.take(node, (hs.mass ?? 1) >= BAKED);
        if (!p) { this.unfit.add(node); continue; }
      }
      old.delete(node);
      this.props.push(p); if (p.picture) used.add(p.picture);
    }
    for (const p of old.values()) for (const m of [p.mesh, p.trace]) if (m) m.material.dispose();
    for (const [key, pic] of this.pictures) if (!used.has(pic)) { pic.target.dispose(); this.pictures.delete(key); }
    this.queue = this.queue.filter((pic) => used.has(pic)); this.byNode.clear(); for (const p of this.props) this.byNode.set(p.node, p);
  }

  take(node, baked) {
    node.updateWorldMatrix(true, true);            // a room that just came may not have its places yet
    const inverse = node.matrixWorld.clone().invert(), parts = [], box = new THREE.Box3();
    let key = '';
    const visit = (o) => {
      if (!o.visible) return;
      if (o.isMesh && !o.isSkinnedMesh && !o.isBatchedMesh && o.geometry.attributes.position && !(Array.isArray(o.material) ? o.material[0] : o.material).transparent) {
        _m.multiplyMatrices(inverse, o.matrixWorld);
        if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
        box.union(_box.copy(o.geometry.boundingBox).applyMatrix4(_m));
        parts.push(o); key += `${o.geometry.id}:${_m.elements.map((x) => Math.round(x * 500)).join()};`;
      }
      for (const c of o.children) visit(c);
    };
    visit(node);
    if (!parts.length) return null;
    const size = box.getSize(new THREE.Vector3()), wide = Math.hypot(size.x, size.z) / 2;
    if (wide > LARGEST || Math.hypot(wide, size.y / 2) < SMALLEST) return null;
    if (size.y < 0.05) return null;      // lies flat (paper, a book): it covers only the floor below itself, and its own top would get that shadow
    const plane = new THREE.Vector4((box.min.x + box.max.x) / 2, (box.min.z + box.max.z) / 2, 1 / (Math.max(size.x, size.z) / 2 + MARGIN), box.min.y + 0.0015);
    return { node, parts, key, plane, home: baked ? node.matrixWorld.clone() : null, tick: undefined, was: new Float64Array(16).fill(NaN), shown: false, laid: false, gone: false, picture: null, mesh: null, trace: null };
  }

  /** The thing needs a shadow for the first time: it gets the picture of its kind. */
  order(p) {
    let pic = this.pictures.get(p.key);
    if (!pic) {
      pic = { target: target(PIXELS, PIXELS, { mips: true, name: 'ground picture' }), node: p.node, parts: p.parts, plane: p.plane, inverse: new THREE.Matrix4(), proxies: null, done: 0 };
      this.pictures.set(p.key, pic); this.queue.push(pic);
    }
    p.picture = pic;
    p.mesh = this.sheet(p, 0); if (p.home) p.trace = this.sheet(p, 1);
  }

  sheet(p, back) {
    const uniforms = { uPicture: { value: p.picture.target.texture }, uPlane: { value: p.plane }, uBox: { value: this.box }, uLight: { value: new THREE.Vector4() }, uBack: { value: back } };
    const m = new THREE.Mesh(this.quad, raw('ground lay', LAY_VERT, LAY_FRAG, uniforms, { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, transparent: true }));
    m.frustumCulled = false; m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false;
    return m;
  }

  /** Draws some directions of a picture. */
  paint(pic, count) {
    const { renderer, scene, flat, add } = this, u = flat.uniforms;
    if (!this.mask) this.mask = target(PIXELS, PIXELS, { type: THREE.UnsignedByteType, format: THREE.RedFormat, filter: THREE.NearestFilter, name: 'ground mask' });
    if (pic.done === 0) {
      // as it stands now: it may be carried away before the picture is done
      pic.inverse.copy(pic.node.matrixWorld).invert();
      pic.proxies = pic.parts.map((o) => { const p = proxyOf(o, flat); p.matrixWorld = o.matrixWorld.clone(); return p; });
      renderer.setRenderTarget(pic.target); renderer.clear(true, false, false);
    }
    u.uToLocal.value = pic.inverse; u.uPlane.value = pic.plane; add.uniforms.uMask.value = this.mask.texture;
    for (let i = 0; i < count && pic.done < DIRECTIONS; i++, pic.done++) {
      direction(pic.done, DIRECTIONS, u.uDir.value);
      renderer.setRenderTarget(this.mask); renderer.clear(true, false, false);
      scene.children = pic.proxies; renderer.render(scene, this.camera);
      add.uniforms.uAdd.value.set(1, u.uDir.value.x, u.uDir.value.y, u.uDir.value.z).divideScalar(DIRECTIONS);
      this.fs.render(add, pic.target);
    }
    scene.children = [];
    if (pic.done >= DIRECTIONS) { pic.proxies = pic.parts = null; this.dirty = true; }
  }

  /** relit: the light changed its direction. all: finish every picture now (stills). */
  update(camera, relit = false, all = false) {
    if (this.stale) this.collect(all);
    if (!this.props.length) { this.uniforms.uGroundBox.value.z = 0; return; }
    // the storey the camera looks at, and the window of the map: it only jumps when the camera left its middle
    const floor = floorBelow(camera.position.y - 0.7), box = this.box, x = Math.round(camera.position.x / STEP) * STEP - SPAN / 2, z = Math.round(camera.position.z / STEP) * STEP - SPAN / 2;
    if (floor !== this.floor || Math.abs(camera.position.x - box.x - SPAN / 2) > STEP * 0.75 || Math.abs(camera.position.z - box.y - SPAN / 2) > STEP * 0.75) { this.floor = floor; box.x = x; box.y = z; this.dirty = true; }
    const { props } = this, moving = all ? null : this.sys.physics?.active, step = moving ? SLICE : 1;
    for (let i = step > 1 ? this.turn++ % step : 0; i < props.length; i += step) this.check(props[i], all);
    if (moving) for (const r of moving) { const p = this.byNode.get(r.node); if (p !== undefined) this.check(p, false); }
    if (this.dirty || relit) this.lay();
    while (this.queue.length && (all || !this.sys.world?.work?.waiting)) {          // rooms on their way go first
      const pic = this.queue[0];
      this.paint(pic, all ? DIRECTIONS : PER_FRAME);
      if (pic.done >= DIRECTIONS) this.queue.shift();
      if (!all) break;
    }
    if (all && this.dirty) this.lay();
  }

  /** Did it move, come or go? */
  check(p, all) {
    const n = p.node, shown = n.visible && n.parent !== null;
    if (shown !== p.shown) { p.shown = shown; if (p.laid || this.reaches(p)) this.dirty = true; }
    if (n.hsTick !== undefined && n.hsTick === p.tick) return;
    p.tick = n.hsTick;
    const e = n.matrixWorld.elements, w = p.was; let d = 0;
    for (let i = 0; i < 16; i++) d += Math.abs(e[i] - w[i]);
    if (!(d < (all ? 1e-4 : 2e-3))) { w.set(e); if (p.laid || this.reaches(p)) this.dirty = true; }      // boats in the pool, a clock on the wall: nothing of that is in this map
  }

  /** Does it stand on this floor and in the window now, or did its place in the baked light just become free? */
  reaches(p) {
    const { box } = this, e = p.node.matrixWorld.elements; _v.set(p.plane.x, p.plane.w, p.plane.y).applyMatrix4(p.node.matrixWorld); const lift = _v.y - this.floor, r = 2;
    if (lift > -0.05 && lift < LIFTED && _v.x + r > box.x && _v.z + r > box.y && _v.x - r < box.x + SPAN && _v.z - r < box.y + SPAN) return true;
    if (!p.home) return false; const h = p.home.elements, away = apart(h, e) > 0.01; if (away === p.gone) return false; p.gone = away; return Math.abs(h[13] - this.floor) < 3;
  }

  /** Lays one picture at a place, if that is on this floor and in the window. */
  put(list, p, sheet, m, strength) {
    const { plane } = p, { box } = this, e = m.elements, scale = Math.hypot(e[4], e[5], e[6]);
    _v.set(plane.x, plane.w, plane.y).applyMatrix4(m);
    const lift = _v.y - this.floor, reach = scale / plane.z * 1.42;
    strength *= THREE.MathUtils.smoothstep(e[5] / scale, 0.93, 0.99) * (1 - THREE.MathUtils.smoothstep(lift, 0.02, LIFTED));       // lying on its side or lifted: not this picture
    if (lift < -0.05 || strength <= 0 || _v.x + reach < box.x || _v.z + reach < box.y || _v.x - reach > box.x + SPAN || _v.z - reach > box.y + SPAN) return;
    if (!p.picture) this.order(p);
    if (p.picture.done < DIRECTIONS) return;
    const s = p[sheet];
    m.decompose(_at, _q, _scale); this.field.direction(_v, _d).applyQuaternion(_q.invert());
    s.material.uniforms.uLight.value.set(_d.x, _d.y, _d.z, strength);
    s.matrixWorld.copy(m); list.push(s);
  }

  lay() {
    const { renderer, scene, box, uniforms: u } = this, list = [];
    this.dirty = false;
    if (Number.isFinite(this.floor)) for (const p of this.props) {
      const away = p.home ? (p.shown ? THREE.MathUtils.smoothstep(apart(p.home.elements, p.node.matrixWorld.elements), 0.01, 0.06) : 1) : 1;
      p.laid = false; if (away <= 0) continue; const before = list.length;
      if (p.shown) this.put(list, p, 'mesh', p.node.matrixWorld, away);
      if (p.home) this.put(list, p, 'trace', p.home, away); p.laid = list.length > before;
    }
    if (!list.length) { u.uGroundBox.value.z = 0; return; }
    if (!this.map) { this.map = target(MAP, MAP, { format: THREE.RedFormat, name: 'ground map' }); u.uGround.value = this.map.texture; }
    renderer.setRenderTarget(this.map); renderer.setClearColor(0xffffff, 1); renderer.clear(true, false, false); renderer.setClearColor(0x000000, 0);
    scene.children = list; renderer.render(scene, this.camera); scene.children = [];
    u.uGroundBox.value.set(box.x, box.y, box.z, this.floor);
    this.drawn++;
  }
}

/** For the occlusion pass: light that is left on a level surface at world position w (1 = all, above 1 = a baked shadow is taken away). up: y of its normal. */
export const GLSL_GROUND = /* glsl */`
uniform sampler2D uGround;
uniform vec4 uGroundBox;
float groundLeft( vec3 w, float up ) {
  float h = w.y - uGroundBox.w;
  if ( uGroundBox.z <= 0.0 || up < 0.8 || h < -0.05 || h > 0.1 ) return 1.0;
  vec2 g = ( w.xz - uGroundBox.xy ) * uGroundBox.z, e = smoothstep( vec2( 0.0 ), vec2( 0.06 ), g ) * smoothstep( vec2( 0.0 ), vec2( 0.06 ), 1.0 - g );
  if ( e.x * e.y <= 0.0 ) return 1.0;
  return mix( 1.0, textureLod( uGround, g, 0.0 ).r, e.x * e.y * ( 1.0 - smoothstep( 0.02, 0.045, abs( h ) ) ) );
}
`;
