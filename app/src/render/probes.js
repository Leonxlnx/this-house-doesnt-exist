// Room reflections. Every room is photographed once from its middle (6 views), prefiltered by three's PMREM generator
// and stored as one layer of an octahedral texture array. Materials read the array with box projection and mix the
// layers at doorways, so no material needs its own environment map. Captures are spread over frames, nearest room first.
import * as THREE from 'three';
import { OneOutput } from './oneoutput.js';
import { apartOf, packed, Whole } from './onepicture.js';
import { fsMaterial, target } from './fullscreen.js';
import { PROBE_SLOTS } from './glsl.js';

const CUBE = 256, MAX_LOD = 5;                    // cube mips 256..8 = array mips 512..16 (or 256..8)
const LAYER_SKY = 0, LAYER_FRONT = 1, LAYER_BACK = 2, FIRST_ROOM = 3, LAYERS = 26;
const EYE = 1.45;
const GAP = 9, WALK = 45, CALM = 240;             // pictures
const FAR = 40;                                    // added to the distance of rooms that cannot be seen
const PART = 85, PARTS = 6;                       // draws of one part of a view (a batch counts as three), and parts at most
const TEXELS = 2, TEXELS_IN_PARTS = 4;            // what is smaller than so many texels of the small picture is left out
const FADE = 0.8;                                  // the daylight has fallen to this share of what it was in a photo: the photo is made darker
const daylight = (v) => v.x * 0.2126 + v.y * 0.7152 + v.z * 0.0722;

// Rooms without a wall between them share the parallax box of the whole space.
export const OPEN = [['f1_kitchen', 'f1_dining', 'f1_living'], ['f1_foyer', 'f2_void']];
// Better capture points than the middle of the box (three.js axes): kitchen beside the island, not inside a lamp.
const POINTS = { f1_kitchen: [4.0, 1.5, -8.6], f1_dining: [7.7, 1.75, -7.4], f1_living: [12.6, 1.5, -8.9], f1_foyer: [5.8, 1.7, -2.6], garage: [19.5, 1.9, -3.2], f3_loft: [7.7, 7.8, -7.6] };      // loft: not under the lamp of the pool table, its shades stood in every reflection as large gold blots

// How high the picture of a room counts (three.js y). The box of the foyer goes up with the stairs to the loft, through the roof: in the evening the shingles above its windows mirrored the hall and were a dark rectangle.
const TOP = { f1_foyer: 6.25 };

const nothing = () => false;
/** Views in parts, one per picture. '?try=viewslices' until it is looked at and measured. */
const inParts = (sys) => !sys.shot && /(^|,)viewslices(,|$)/.test(sys.params?.get?.('try') ?? '');
const SKY_NEEDS = /^(sky$|one to light|PMREM|cubeToOct)/;      // the shaders the picture of the sky is drawn with
const _v = new THREE.Vector3(), _here = new THREE.Vector3(), _near = new THREE.Box3(), nearestFirst = (a, b) => (a.score < b.score ? -1 : a.score > b.score ? 1 : 0);

const LOOK = { all: false };                       // a look of somebody else than the eye that begins a picture, see early()

export class Probes {
  constructor(renderer, sys, fs, sky, shared) {
    this.renderer = renderer; this.sys = sys; this.fs = fs; this.sky = sky; this.shared = shared;
    this.list = [];                               // {id, layer, influence: Box3, box: Box3|null, position, state: 0 new, 1 stale, 2 ready, seen}
    this.free = [];
    for (let i = LAYERS - 1; i >= FIRST_ROOM; i--) this.free.push(i);
    this.job = null;                              // {probe, face}
    this.parts = inParts(sys); this.texels = TEXELS_IN_PARTS;
    this.view = null;                             // a view of which only a part is drawn: {job, face, part, parts, of: thing -> number of its part, lights}
    this.due = null;                              // {job, face}: its next part is drawn before the next picture begins, see early()
    this.captures = 0;
    this.shown = 0;                               // the same, only pictures that can be seen from where the camera is
    this.walked = 0;                              // pictures since the last view that was taken while somebody walked
    this.cost = 0; this.rest = 0;                 // CPU milliseconds of one view (average), frames to wait before the next one
    this.pmrem = new THREE.PMREMGenerator(renderer);
    this.filtered = null;
    this.cube = new THREE.WebGLCubeRenderTarget(CUBE, { type: THREE.HalfFloatType, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true, colorSpace: THREE.LinearSRGBColorSpace });
    // The views are drawn into a flat picture and copied to the cube. It has the three pictures of the main pass (glsl.js, hlOut1): with one alone every material was built a second time
    // (or, with onepicture.js, one packed picture that is taken apart into a second one with the same depth)
    this.apart = apartOf(renderer); this.flat = target(CUBE, CUBE, { count: this.apart ? 1 : 3, filter: THREE.NearestFilter, name: 'probe view' }); this.flat.depthBuffer = true; this.solid = null;
    if (this.apart) { const d = new THREE.DepthTexture(CUBE, CUBE, THREE.UnsignedIntType); d.minFilter = d.magFilter = THREE.NearestFilter; d.name = 'probe depth'; this.flat.depthTexture = d; this.solid = packed(CUBE, CUBE, d, 'probe solid'); } else this.flat.textures[1].type = this.flat.textures[2].type = THREE.UnsignedByteType;
    this.copy = fsMaterial('probe view', 'uniform sampler2D uSrc; void main() { o0 = vec4( texelFetch( uSrc, ivec2( gl_FragCoord.xy ), 0 ).rgb, 1.0 ); }', { uSrc: { value: this.flat.texture } });
    this.rig = new THREE.CubeCamera(0.06, 260, this.cube);
    this.rig.coordinateSystem = renderer.coordinateSystem;
    this.rig.updateCoordinateSystem();
    this.skyScene = new THREE.Scene();
    this.skyScene.matrixWorldAutoUpdate = false;
    this.array = null;
    const vec = () => Array.from({ length: PROBE_SLOTS }, () => new THREE.Vector4());
    this.uniforms = {
      hlProbes: { value: null }, hlProbeInfo: { value: new THREE.Vector2(512, MAX_LOD) },
      hlPrMin: { value: vec() }, hlPrMax: { value: vec() }, hlPrBMin: { value: vec() }, hlPrBMax: { value: vec() }, hlPrPos: { value: vec() },
      hlPrN: { value: new Int32Array([0, 4]) },
      hlPrExt: { value: new THREE.Vector4(LAYER_SKY, LAYER_SKY, -5.9, 0.1) },
    };
    this.toOct = fsMaterial('cubeToOct', /* glsl */`
      uniform samplerCube uCube; uniform float uLod; uniform float uSize;
      vec3 look( vec2 at ) {                                                              // at: in texels
        vec2 p = ( ( at - 1.0 ) / ( uSize - 2.0 ) ) * 2.0 - 1.0;                          // one texel of border
        if ( abs( p.x ) > 1.0 ) p = vec2( sign( p.x ) * ( 2.0 - abs( p.x ) ), -p.y );
        if ( abs( p.y ) > 1.0 ) p = vec2( -p.x, sign( p.y ) * ( 2.0 - abs( p.y ) ) );
        vec3 d = vec3( p.x, 1.0 - abs( p.x ) - abs( p.y ), p.y );
        if ( d.y < 0.0 ) d.xz = ( 1.0 - abs( d.zx ) ) * vec2( p.x >= 0.0 ? 1.0 : -1.0, p.y >= 0.0 ? 1.0 : -1.0 );
        return textureLod( uCube, normalize( d ), uLod ).rgb;
      }
      void main() {
        vec2 at = vUv * uSize;
        // the views have no smoothed edges: in the sharp level four reads turn stairs into slopes, otherwise a window mirrored in glass has teeth
        vec3 c = uLod > 0.5 ? look( at ) : 0.25 * ( look( at + 0.5 ) + look( at - 0.5 ) + look( at + vec2( 0.5, -0.5 ) ) + look( at + vec2( -0.5, 0.5 ) ) );
        o0 = vec4( c, 1.0 );
      }`, { uCube: { value: null }, uLod: { value: 0 }, uSize: { value: 512 } });
    // What a photo shows is as old as the photo. Until the next one is taken it is dimmed as the daylight falls: otherwise the blue sky of the afternoon stands in the panes at night
    this.dimmer = fsMaterial('probe dimmer', 'uniform float uGain; void main() { o0 = vec4( vec3( uGain ), 1.0 ); }', { uGain: { value: 1 } }, {}, { blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    this.skyPhoto = { layer: LAYER_SKY, day: 0 };                            // day: daylight when the photo was taken, 0 = there is none
    this.exterior = [
      { id: 'ext_front', layer: LAYER_FRONT, position: new THREE.Vector3(8, 1.4, 9), influence: null, box: null, state: 0, day: 0 },
      { id: 'ext_back', layer: LAYER_BACK, position: new THREE.Vector3(9, 1.6, -19), influence: null, box: null, state: 0, day: 0 },
    ];
    this.hasExterior = false;
  }

  configure(q) {
    if (this.array && this.array.width === q.probeSize) return;
    if (this.array) this.array.dispose();
    const S = q.probeSize;
    this.array = new THREE.WebGLArrayRenderTarget(S, S, LAYERS, {
      type: THREE.HalfFloatType, minFilter: THREE.LinearMipmapNearestFilter, magFilter: THREE.LinearFilter, generateMipmaps: false,
      depthBuffer: false, wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping, colorSpace: THREE.NoColorSpace,
    });
    this.array.texture.name = 'probes';
    for (let l = 0; l <= MAX_LOD; l++) this.array.texture.mipmaps.push({ width: S >> l, height: S >> l });
    this.renderer.initRenderTarget(this.array);
    this.uniforms.hlProbes.value = this.array.texture;
    this.uniforms.hlProbeInfo.value.set(S, MAX_LOD);
    for (const p of this.list.concat(this.exterior)) { p.state = 0; p.again = false; p.waitUntil = 0; p.day = 0; }
    this.job = this.view = this.due = null;
    this.uniforms.hlPrExt.value.x = this.uniforms.hlPrExt.value.y = LAYER_SKY;
    this.captureSky();
  }

  /** room = {id, aabb: Box3 in three.js axes, exterior} */
  add(room, opts = {}) {
    if (!room || !room.id) return null;
    if (room.exterior || !room.aabb) { this.hasExterior = true; for (const p of this.exterior) p.state = Math.min(p.state, 1); return null; }
    let p = this.list.find((x) => x.id === room.id), aabb = room.aabb;
    if (aabb.isEmpty()) {                          // no box in the manifest: take the things of the room
      aabb = room.group ? new THREE.Box3().setFromObject(room.group) : aabb;
      if (aabb.isEmpty() || aabb.getSize(_v).length() > 60) return null;
    }
    if (!p) {
      if (!this.free.length) return null;
      p = { id: room.id, layer: this.free.pop(), influence: new THREE.Box3(), box: new THREE.Box3(), aabb, position: new THREE.Vector3(), state: 0, seen: 0, day: 0, opts };
      this.list.push(p);
    }
    p.aabb = aabb; p.opts = opts; p.state = Math.min(p.state, 1);
    p.influence.copy(opts.influence || aabb); if (TOP[room.id] < p.influence.max.y) p.influence.max.y = TOP[room.id];
    const c = aabb.getCenter(_v), pt = opts.position || POINTS[room.id];
    if (pt) p.position.set(pt.x ?? pt[0], pt.y ?? pt[1], pt.z ?? pt[2]); else p.position.set(c.x, aabb.min.y + EYE, c.z);
    if (!aabb.containsPoint(p.position)) p.position.set(c.x, aabb.min.y + Math.min(EYE, (aabb.max.y - aabb.min.y) / 2), c.z);
    this.link();
    this.last = this.tick || 0;
    // the rooms next door were photographed with an open sky behind this doorway: once more, when the loading has calmed down
    _near.copy(p.influence).expandByScalar(0.4);
    for (const o of this.list) if (o !== p && o.again && _near.intersectsBox(o.influence)) { o.state = Math.min(o.state, 1); o.stale = !!this.job && this.job.probe === o; o.waitUntil = Math.max(o.waitUntil || 0, (this.tick || 0) + 40); }
    return p;
  }

  link() {                                         // parallax boxes of open spaces
    for (const p of this.list) {
      p.box.copy(p.opts.box || p.aabb);
      if (p.opts.box) continue;
      const set = OPEN.find((s) => s.includes(p.id));
      if (set) for (const o of this.list) if (set.includes(o.id)) p.box.union(o.aabb);
    }
  }

  remove(id) {
    const i = this.list.findIndex((x) => x.id === id);
    if (i < 0) return;
    if (this.job && this.job.probe === this.list[i]) this.job = this.view = null;
    this.free.push(this.list[i].layer);
    this.list.splice(i, 1);
    this.link();
  }

  /** Light changed: photograph again, the old picture stays in use until then. */
  invalidate(ids = null) {
    for (const p of this.list) if (!ids || ids.includes(p.id)) { if (p.state === 2) p.state = 1; p.soon = true; }
    for (const p of this.exterior) if (!ids && p.state === 2) p.state = 1;
    if (this.job && (!ids || ids.includes(this.job.probe.id))) { this.job.face = 0; this.view = null; }      // half of its views show the old light
  }

  /** Photos taken in more daylight than there is now become darker, at most two in one picture, the nearest first. */
  fade() {
    const now = daylight(this.shared.hlDaylight.value); let left = 2;
    for (let i = -1, n = this.list.length; i < n + 2 && left > 0; i++) {
      const p = i < 0 ? this.skyPhoto : i < n ? this.list[i] : this.exterior[i - n];
      if (!(p.day > 0) || !(now < p.day * FADE)) continue;
      this.dimmer.uniforms.uGain.value = (now / p.day) ** 1.25; p.day = now; left--;      // a little more than the light itself: the eye gets used to the dark, and in it the room of the afternoon, only dimmed, looks like the afternoon
      for (let l = 0, S = this.array.width; l <= MAX_LOD; l++) { this.array.viewport.set(0, 0, S >> l, S >> l); this.fs.render(this.dimmer, this.array, p.layer, l); }
      this.array.viewport.set(0, 0, this.array.width, this.array.width);
      p.dark = true;                                                                   // it is to be replaced soon, see update()
    }
    return left < 2;
  }

  /**
   * The sky as things mirror it. At the start its six shaders are fresh: used at once the page stood still for them (four waits, 0.5 to 0.8 s, 28 Dec), for a picture nobody sees yet. There they are only ordered,
   * and the picture is taken by update() as soon as they can be used. Stills take it at once.
   */
  captureSky() {
    const { renderer, sys } = this;
    if (sys.shot || typeof renderer.compile !== 'function' || /(^|,)ahead(,|$)/.test(sys.params?.get?.('no') ?? '')) return this.takeSky();
    if (!this.asked) { this.asked = true; const draw = renderer.render, n = this.captures; renderer.render = (scene, camera) => { renderer.compile(scene, camera); }; try { this.takeSky(); } finally { renderer.render = draw; } this.skyPhoto.day = 0; this.captures = n; }
    if (this.skyReady()) this.takeSky(); else this.owed = true;
  }
  /** Can all shaders of the picture of the sky be used without waiting? */
  skyReady() { return (this.renderer.info.programs ?? []).every((p) => !SKY_NEEDS.test(p.name) || p.isReady()); }

  takeSky() {
    const { rig, renderer } = this, mesh = this.sky.mesh; this.owed = false; this.view = null;      // it is drawn into the same picture as a view: that one begins again
    this.shared.hlMode.value = 1;
    this.skyScene.children.length = 0; this.skyScene.children.push(mesh);
    rig.position.set(0, 0, 0); rig.updateMatrixWorld(true);
    for (let i = 0; i < 6; i++) { renderer.setRenderTarget(this.solid ?? this.cube, this.solid ? 0 : i); renderer.clear(); renderer.render(this.skyScene, rig.children[i]); if (this.solid) this.apart.colour(this.solid, this.cube, i); }
    this.shared.hlMode.value = 0;
    this.skyScene.children.length = 0;
    this.store(LAYER_SKY); this.skyPhoto.day = daylight(this.shared.hlDaylight.value);
  }

  store(layer) {
    this.filtered = this.pmrem.fromCubemap(this.cube.texture, this.filtered);
    const u = this.toOct.uniforms, S = this.array.width;
    u.uCube.value = this.filtered.texture;
    for (let l = 0; l <= MAX_LOD; l++) {
      u.uLod.value = l; u.uSize.value = S >> l;
      this.array.viewport.set(0, 0, S >> l, S >> l);
      this.fs.render(this.toOct, this.array, layer, l);
    }
    this.array.viewport.set(0, 0, S, S);
    this.captures++;
  }

  /** The camera of this view, in its place. */
  stand(probe, i) { const { rig } = this; if (i === 0) probe.light = daylight(this.shared.hlDaylight.value); rig.position.copy(probe.position); rig.updateMatrixWorld(true); return rig.children[i]; }
  /** What it sees, by the rules of the main view. Things smaller than so many texels of the small picture are left out. */
  look(cam, texels) {
    const { sys } = this, vis = sys.world && sys.world.visibility, set = sys.settings, small = set ? set.minPixels : 0; let applied = false;
    if (set) set.minPixels = Math.max(small || 0, texels * (sys.canvas.height || 900) / CUBE);
    const O = sys.world && sys.world.occlusion, hides = O && O.hides; if (hides) O.hides = nothing;      // what stands behind the sofa for the eye of the player may well be seen from here
    if (vis && vis.apply) { try { vis.apply(cam, LOOK); applied = true; } catch (e) { sys.report && sys.report('render.probes', e); } }
    if (hides) O.hides = hides;
    if (set) set.minPixels = small;
    return applied;
  }

  /** One view in one go. */
  face(probe, i, texels = TEXELS) {
    const { renderer, sys } = this, cam = this.stand(probe, i), applied = this.look(cam, texels); this.view = null;
    this.shared.hlMode.value = 1;
    try { if (this.solid) (this.whole ??= new Whole(renderer, sys.scene)).render(cam, this.solid, this.flat); else { renderer.setRenderTarget(this.flat); renderer.clear(); (this.whole ??= new OneOutput(renderer, sys.scene)).render(cam); } } finally { this.shared.hlMode.value = 0; }
    this.fs.render(this.copy, this.cube, i);
    if (applied) sys.world.visibility.apply(sys.camera, LOOK);          // restore() would return to the last cube view
  }

  /**
   * The next part of a view into the same picture. A view draws a whole room once more: up to 320 draws, and the picture it fell into took three times as long as the others (28 Dec). Who is drawn in which part is
   * settled with the first one; what is seen through, and whatever came in the meantime, belongs to the last. The eye does not move between them, so the depth of the parts fits together.
   * True when the view is finished and in the cube.
   */
  slice(probe, i) {
    const { renderer, sys } = this, { scene } = sys, cam = this.stand(probe, i), v = (this.view ??= { job: this.job, face: i, part: 0, parts: 1, of: null, lights: [] }), ask = scene.onBeforeRender, end = scene.onAfterRender, list = (this.some ??= []); let kids = null, n = 0;
    this.look(cam, this.texels);
    const back = () => { if (kids === null) return; for (let k = n; k < list.length; k++) kids.push(list[k]); scene.children = kids; kids = null; list.length = 0; };          // with what was added to the scene while it was drawn
    scene.onBeforeRender = (...a) => {
      ask.apply(scene, a); kids = scene.children; if (v.of === null) this.share(v, kids); list.length = 0; const last = v.part === v.parts - 1;
      if (!last) for (const l of v.lights) list.push(l);          // as many lamps in every part: three.js would build its shaders for another number
      for (let k = 0; k < kids.length; k++) { const o = kids[k], p = v.of.get(o); if (last ? p === undefined || p >= v.part : p === v.part) list.push(o); }
      n = list.length; scene.children = list;
    };
    scene.onAfterRender = (...a) => { back(); end.apply(scene, a); };
    this.shared.hlMode.value = 1;
    try { (this.whole ??= new Whole(renderer, scene)).render(cam, this.solid, this.flat, v.part === 0, () => v.part === v.parts - 1); } finally { back(); scene.onBeforeRender = ask; scene.onAfterRender = end; this.shared.hlMode.value = 0; }
    if (++v.part < v.parts) return false; this.view = null; this.fs.render(this.copy, this.cube, i); return true;
  }
  /** Shares out what this view sees: solid things of the house by the cost of their draws, all else is for the last part. */
  share(v, kids) {
    const of = (v.of = new Map()), solid = [], cost = []; let all = 0;
    for (const o of kids) {
      let c = 0, whole = (o.hsPose !== undefined || o.isBatchedMesh === true) && o.isMesh === true;
      if (whole && o.children.length === 0) { const m = o.material; if (Array.isArray(m)) { c = m.length; for (const x of m) if (x.transparent) whole = false; } else { c = o.isBatchedMesh ? 3 : 1; if (m.transparent) whole = false; } }
      else o.traverseVisible((x) => { if (x.isLight) { v.lights.push(x); whole = false; } if (x.isMesh) { c += x.isBatchedMesh ? 3 : 1; if (Array.isArray(x.material) ? x.material.some((m) => m.transparent) : x.material.transparent) whole = false; } });
      all += c; if (whole) { solid.push(o); cost.push(c); }
    }
    v.parts = Math.min(PARTS, Math.max(1, Math.ceil(all / PART))); const each = all / v.parts; let p = 0, sum = 0;
    for (let k = 0; k < solid.length && p < v.parts - 1; k++) { of.set(solid[k], p); if ((sum += cost[k]) >= each) { sum = 0; p++; } }
  }
  /**
   * A view asks the house what can be seen from its place, and afterwards that has to be right for the eye again: 1 to 2 ms each time. The house asks for the eye once in every picture anyway (world/index.js, late),
   * so a part is drawn just before that, and nothing is asked twice.
   */
  early(vis) {
    this.hooked = true; const ask = vis.apply;
    vis.apply = (camera, o) => { const d = this.due; if (d !== null && o === undefined && camera === this.sys.camera) { this.due = null; try { this.draw(d); } catch (e) { this.sys.report?.('render.probes', e); this.job = this.view = null; this.rest = 60; } } return ask(camera, o); };
  }
  /** One view, or a part of it, and how long to wait after it. */
  draw({ job, face }) {
    if (this.job !== job || job.face !== face) return; const t = performance.now(), { probe } = job; if (this.view !== null && (this.view.job !== job || this.view.face !== face)) this.view = null;
    const done = this.parts && this.solid ? this.slice(probe, face) : (this.face(probe, face), true);
    this.cost += (performance.now() - t - this.cost) * (this.cost ? 0.3 : 1); if (!done) return;
    job.face++; this.rest = this.urgent(probe) ? 1 : this.quiet > 20 ? 3 : GAP;
  }

  finish(probe) {
    this.store(probe.layer); probe.day = probe.light; probe.dark = probe.soon = false;
    if (!(probe.score >= FAR)) this.shown++;
    probe.state = probe.stale ? 1 : 2; probe.stale = false;      // stale: a neighbour arrived while the six views were taken
    if (probe.layer === LAYER_FRONT) this.uniforms.hlPrExt.value.x = LAYER_FRONT;
    if (probe.layer === LAYER_BACK) this.uniforms.hlPrExt.value.y = LAYER_BACK;
    // the first picture was taken without any reflections in it: take a second one later
    if (!probe.again) { probe.again = true; probe.state = 1; probe.waitUntil = this.tick + 50; }
  }

  /**
   * Picks the probes for this frame and does a slice of the work. faces = how many views may be drawn now (0 = none). quiet: pictures since anything moved.
   * One view draws a whole room once more. So a room that is in sight and has no picture yet gets a view every other time, everything else waits for GAP pictures
   * between two views when somebody stands but looks about, for WALK pictures while he walks, and second pictures wait until no room has come in for CALM pictures.
   */
  update(camera, faces = 1, quiet = 0) {
    this.tick = (this.tick || 0) + 1; if (this.owed && this.skyReady()) this.takeSky();
    const c = _here.setFromMatrixPosition(camera.matrixWorld);
    const visible = this.sys.world && this.sys.world.visibility && this.sys.world.visibility.visibleRooms;
    for (const p of this.list) p.score = p.influence.distanceToPoint(c) + (visible && visible.has && !visible.has(p.id) ? FAR : 0);
    this.list.sort(nearestFirst);
    const u = this.uniforms;
    u.hlPrN.value[0] = Math.min(this.list.length, PROBE_SLOTS);
    for (let i = 0; i < PROBE_SLOTS; i++) {
      const p = this.list[i];
      if (!p) { u.hlPrMax.value[i].w = 0; continue; }
      const has = p.again ? 2 : 1;                 // 'again' = at least one picture exists
      u.hlPrMin.value[i].set(p.influence.min.x, p.influence.min.y, p.influence.min.z, p.layer);
      u.hlPrMax.value[i].set(p.influence.max.x, p.influence.max.y, p.influence.max.z, has);
      u.hlPrBMin.value[i].set(p.box.min.x, p.box.min.y, p.box.min.z, 1);
      u.hlPrBMax.value[i].set(p.box.max.x, p.box.max.y, p.box.max.z, 0);
      u.hlPrPos.value[i].set(p.position.x, p.position.y, p.position.z, 0);
    }
    let busy = this.fade();
    const now = this.list.find((p) => p.state < 2 && !(p.waitUntil > this.tick) && this.urgent(p));
    if (now) { this.rest = Math.min(this.rest, 1); if (this.job && !this.urgent(this.job.probe)) this.job = this.view = null; }
    this.quiet = quiet; if (this.due !== null) { if (faces > 0) return true; this.due = null; } const going = this.view !== null && this.view.job === this.job && this.job !== null && this.view.face === this.job.face;          // the parts of a view follow each other without a pause
    if (faces > 0 && !going && this.rest > 0) { this.rest--; return false; }
    // One view costs as much as a small picture of its own and is felt as a jerk while somebody walks: what is not in sight, and second pictures, wait until he stands, or go on at a fifth of the pace
    if (faces > 0 && !going && quiet <= 20 && !now && !this.list.some((p) => p.soon && p.state < 2 && p.score < FAR) && ++this.walked < WALK) return busy;
    this.walked = 0;
    while (faces-- > 0) {
      if (!this.job) {
        const calm = this.tick - (this.last || 0) > CALM, wants = (p) => p.state < 2 && !(p.waitUntil > this.tick) && (calm || !p.again || p.soon || this.urgent(p));
        const p = this.list.find(wants) || (this.hasExterior ? this.exterior.find(wants) : null);
        if (!p) break;
        this.job = { probe: p, face: 0 };
      }
      busy = true;
      const { probe } = this.job, vis = this.sys.world && this.sys.world.visibility;
      if (this.job.face === 6) { this.job = null; this.finish(probe); break; }                 // filtering gets a frame of its own
      const next = { job: this.job, face: this.job.face };
      if (this.parts && vis?.apply) { if (!this.hooked) this.early(vis); this.due = next; break; }
      this.draw(next);
    }
    return busy;
  }

  /** In sight and without a picture, or with one from a brighter time of the day. */
  urgent(p) { return (!p.again || !!p.dark) && p.score < FAR; }

  /** Everything near the camera up to date (stills). */
  flush(camera, count = 3) {
    for (const p of this.list) p.waitUntil = 0;
    for (const p of this.exterior) p.waitUntil = 0;
    this.job = null;
    this.update(camera, 0);
    const outside = !this.list.length || this.list[0].score > 0.5;
    const near = this.list.slice(0, count).concat(this.hasExterior && outside ? this.exterior : []);
    // second round, with reflections in the picture: only the place the camera is in
    for (let round = 0; round < 2; round++) for (const p of !round ? near : outside ? near.filter((x) => !x.influence) : near.slice(0, 1)) {
      if (p.state === 2) continue;
      for (let i = 0; i < 6; i++) this.face(p, i);
      this.finish(p); p.waitUntil = 0;
      this.update(camera, 0);
    }
  }
}
