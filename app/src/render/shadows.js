// Sun (or moon) shadow maps. Near map: a window of about 18 m around the camera that only jumps when the camera
// leaves its middle. Far map: the whole site. Both are drawn only when something changed. Resting casters live in a
// cached map; moving ones (a door, a thrown ball) are added to a copy of it, so opening a drawer does not redraw the house.
// The cached map holds a few thousand draws and up to three million triangles: in one go that is a jerk of 30 to 90 ms, and while rooms come in it happened
// again and again. So a new one is drawn in slices beside the old one, a few of them per picture, and takes its place when it is finished.
import * as THREE from 'three';
import { without } from './config.js';

const UP = new THREE.Vector3(0, 1, 0);
const SITE = new THREE.Vector3(10, 0, 2);     // three.js axes; middle of lot and street
const SCENE_TOP = 15;                         // metres above the ground where casters end (roof 11.2, trees)

/** Radius in metres from which a moving thing changes the light of the whole picture (doors, people, curtains). */
export const LOUD = 0.6;
/** A toaster that slides a tenth of a millimetre in a second on the counter: nobody sees it, and its shadow is drawn anew when it has gone far enough to be seen. */
function creeps(e, radius, d) {
  const a = e.mesh.matrixWorld.elements, b = (e.laid ??= new Float32Array(16)), least = Math.max(0.001, d * 0.0005); if (apart(a, b, radius) < least * (e.shakes ?? 1)) return true;
  // What trembles on the spot (a toaster that the engine never lets rest) stays within a few millimetres of where it began and is asked less and less; what moves leaves that place behind
  const c = (e.anchor ??= new Float32Array(16)); if (apart(a, c, radius) > least * 8) { c.set(a); e.shakes = 1; } else e.shakes = Math.min((e.shakes ?? 1) * 1.5, 8);
  b.set(a); return false;
}
/** How far the surface of a thing of this radius is away from where it was, metres. */
function apart(a, b, radius) { let turn = 0; for (let i = 0; i < 11; i++) turn += Math.abs(a[i] - b[i]); return Math.abs(a[12] - b[12]) + Math.abs(a[13] - b[13]) + Math.abs(a[14] - b[14]) + turn * radius * 0.6; }
const _eye = new THREE.Vector3(), _c = new THREE.Vector3(), _f = new THREE.Frustum(), _m = new THREE.Matrix4(), _s = new THREE.Sphere(), _p = new THREE.Vector3();
const noop = () => {};
const SLICE = { triangles: 120000, draws: 45 };       // per picture. 220,000 and 90 until 27 Dec: every 3 m of walking that made pictures of 350 calls between others of 190
const PAUSE = 0.7, BUSY = 3;                           // seconds between two maps of resting things: normally, while rooms are still coming in
const ASK = 1;                                         // seconds until it is asked again whether a map still shows what stands there: 7,000 things, about 1 ms. What walks away is seen at once (left)

const always = () => true;

/**
 * A stand-in for a mesh in another pass: no children, maybe another material, never culled by three.js (whoever draws it has tested it
 * already). hooks: keep onBeforeRender and onAfterRender of the original. It is a flat copy on purpose. An object made with
 * Object.create(mesh) turns the mesh into a prototype, V8 keeps those in a slow form, and everything that walks the scene pays for it.
 * Matrices are shared with the original; what can be replaced there is handed over by followMesh() before each use.
 */
export function proxyOf(mesh, material, hooks = false) {
  const p = Object.assign(Object.create(Object.getPrototypeOf(mesh)), mesh);
  p.material = material;
  p.children = [];
  p.parent = null;
  p.layers = new THREE.Layers();
  Object.defineProperties(p, { id: { value: mesh.id }, modelViewMatrix: { value: new THREE.Matrix4() }, normalMatrix: { value: new THREE.Matrix3() } });   // not among what assign() copies
  p.renderOrder = 0;
  p.visible = true;
  p.frustumCulled = false;
  p.intersectsFrustum = always;               // world meshes have one of their own that asks for the room
  if (!hooks) {
    if (!mesh.isBatchedMesh) p.onBeforeRender = noop;
    p.onAfterRender = noop;
  }
  return p;
}

/**
 * three.js notes on the mesh itself that members came or went, and the stand-in would never hear of it: shards of glass that come loose later stayed
 * invisible. Its list is made again when the original says so, or when somebody else has made the list they share.
 */
function followBatch(p, mesh) {
  const t = mesh._indirectTexture; if (!t) return; p._matricesTexture = mesh._matricesTexture; p._indirectTexture = t; p._colorsTexture = mesh._colorsTexture;
  p._multiDrawStarts = mesh._multiDrawStarts; p._multiDrawCounts = mesh._multiDrawCounts; if (mesh._visibilityChanged || p.hlList !== t.version) { p._visibilityChanged = true; p.hlList = t.version + 1; }
}

/** Brings a stand-in up to date with its original. */
export function followMesh(p, mesh, hooks = false) {
  p.geometry = mesh.geometry;
  p.hsRec = mesh.hsRec;                       // the record of the world: rooms, light
  if (mesh.isBatchedMesh) followBatch(p, mesh);
  if (mesh.isInstancedMesh) { p.count = mesh.count; p.instanceMatrix = mesh.instanceMatrix; p.instanceColor = mesh.instanceColor; }
  if (hooks) { p.onBeforeRender = mesh.onBeforeRender; p.onAfterRender = mesh.onAfterRender; }
  return p;
}

function depthTarget(size, name) {
  const rt = new THREE.WebGLRenderTarget(size, size, {
    format: THREE.RedFormat, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter,
    generateMipmaps: false, depthBuffer: true, stencilBuffer: false,
  });
  rt.depthTexture = new THREE.DepthTexture(size, size, THREE.UnsignedShortType);
  rt.depthTexture.minFilter = rt.depthTexture.magFilter = THREE.NearestFilter;
  rt.depthTexture.name = name;
  rt.texture.name = name + 'Color';
  return rt;
}

/**
 * Which things a map shows and where they stood then. The number of the resting things (sceneindex.js, staticVersion) goes up when a lamp blinks, when a packet trembles on its shelf or when
 * things that stand there as before are put into one batch: about once a second, and a map takes 40 pictures. So there was one being drawn in every picture (116 of 116, 27 Dec: 64 of 184 draws).
 */
class Notes {
  constructor() { this.at = new Map(); this.m = new Float64Array(12 * 1024); }
  clear() { this.at.clear(); }
  /** One mark per thing, all 0. */
  marks() { const n = this.m.length / 12; if (!this.marked || this.marked.length < n) this.marked = new Uint8Array(n); else this.marked.fill(0); return this.marked; }
  add(mesh) { const k = this.at.size * 12; if (k + 12 > this.m.length) { const m = new Float64Array(this.m.length * 2); m.set(this.m); this.m = m; } this.at.set(mesh, k); const e = mesh.matrixWorld.elements, { m } = this; for (let i = 0; i < 4; i++) { m[k + i * 3] = e[i * 4]; m[k + i * 3 + 1] = e[i * 4 + 1]; m[k + i * 3 + 2] = e[i * 4 + 2]; } mesh.hsShape = shapeOf(mesh); }
  /** It is in the map and has moved by less than `least` metres since. undefined: it is not in there. */
  holds(mesh, radius, least) {
    const k = this.at.get(mesh); if (k === undefined) return undefined; const e = mesh.matrixWorld.elements, { m } = this; if (mesh.hsShape !== shapeOf(mesh)) return false;
    let turn = 0; for (let i = 0; i < 3; i++) turn += Math.abs(m[k + i * 3] - e[i * 4]) + Math.abs(m[k + i * 3 + 1] - e[i * 4 + 1]) + Math.abs(m[k + i * 3 + 2] - e[i * 4 + 2]);
    return Math.abs(m[k + 9] - e[12]) + Math.abs(m[k + 10] - e[13]) + Math.abs(m[k + 11] - e[14]) + turn * radius * 0.6 < least;
  }
}
/** A number that is another one when the mesh has got another shape. */
function shapeOf(o) { const g = o.geometry, p = g.attributes.position; return g.id * 4096 + ((p?.isInterleavedBufferAttribute ? p.data.version : p?.version ?? 0) & 4095) + (o.isInstancedMesh ? o.instanceMatrix.version * 0.001 + o.count * 1e9 : 0); }

/** One finished or half finished map: the picture and the place it was drawn from. */
class Sheet {
  constructor(name) {
    this.target = null; this.center = new THREE.Vector3(Infinity, 0, 0); this.matrix = new THREE.Matrix4(); this.params = new THREE.Vector4(0, 1, 0, 0);
    this.camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.camera.name = name;
    this.camera.matrixAutoUpdate = false; this.camera.matrixWorldAutoUpdate = false;
  }

  /** Places the light camera. R, U, D = light axes (D towards the sun). */
  place(size, pixels, center, R, U, D, front) {
    const { camera } = this, texel = size / pixels, back = size * 0.75, range = front + back;
    // snap to whole texels so edges never crawl
    const x = Math.round(center.dot(R) / texel) * texel, y = Math.round(center.dot(U) / texel) * texel, z = center.dot(D);
    this.center.copy(center);
    const top = z + front;
    camera.matrixWorld.makeBasis(R, U, D);
    camera.matrixWorld.setPosition(R.x * x + U.x * y + D.x * top, R.y * x + U.y * y + D.y * top, R.z * x + U.z * y + D.z * top);
    camera.matrixWorldInverse.copy(camera.matrixWorld).invert();
    camera.matrix.copy(camera.matrixWorld);
    camera.position.setFromMatrixPosition(camera.matrixWorld);
    camera.quaternion.setFromRotationMatrix(camera.matrixWorld);
    camera.left = -size / 2; camera.right = size / 2; camera.top = size / 2; camera.bottom = -size / 2; camera.near = 0; camera.far = range;
    camera.updateProjectionMatrix();
    const s = 1 / size, r = 1 / range;
    this.matrix.set(
      R.x * s, R.y * s, R.z * s, 0.5 - x * s,
      U.x * s, U.y * s, U.z * s, 0.5 - y * s,
      -D.x * r, -D.y * r, -D.z * r, top * r,
      0, 0, 0, 1);
    this.params.set(s, range, 1 / pixels, 1);
  }

  frustum() { return _f.setFromProjectionMatrix(_m.multiplyMatrices(this.camera.projectionMatrix, this.camera.matrixWorldInverse)); }
}

class ShadowView {
  constructor(name) {
    this.name = name;
    this.front = new Sheet(name); this.back = new Sheet(name);
    this.center = new THREE.Vector3(Infinity, 0, 0);     // where the newest map lies or will lie
    this.size = 0; this.pixels = 0; this.reach = 1;
    this.moving = null;
    this.version = -1; this.dynVersion = -1;
    this.dirty = true;                    // a new map of the resting things is wanted
    this.empty = true;                    // there is no finished one yet
    this.job = null;                      // {list, next, version}: the one that is being drawn
    this.rest = 0;                        // seconds until the next one may begin
    this.notes = new Notes();             // what is in the newest map
    this.force = true;                    // draw it, whatever the notes say
    this.boxed = new Map();               // rooms for which a box stands in this map, because they had not come yet: SunShadows.boxes()
    this.unseen = new Set();              // rooms out of sight in which something small stands elsewhere now: that map is drawn when one of them comes in sight
    this.texture = null;
  }

  configure(pixels, size) {
    if (this.pixels !== pixels) {
      this.dispose();
      this.pixels = pixels;
      this.front.target = depthTarget(pixels, this.name);
      this.texture = this.front.target.depthTexture;
    }
    if (this.size !== size) this.center.x = Infinity;
    this.size = size;
    this.dirty = true; this.empty = true; this.job = null; this.force = true;
  }

  dispose() {
    for (const rt of [this.front.target, this.back.target, this.moving]) if (rt) { rt.depthTexture.dispose(); rt.dispose(); }
    this.front.target = this.back.target = this.moving = null;
  }

  /** The window lies somewhere else from now on. far: so far away that the old map is of no use. */
  place(center, front, far) { this.center.copy(center); this.reach = front; this.dirty = true; this.force = true; this.job = null; this.rest = 0; if (far) this.empty = true; }
  /** Metres that a thing may move before its shadow is drawn anew: half a point of this map. */
  get least() { return (0.5 * this.size) / this.pixels; }
}

export class SunShadows {
  constructor(renderer, sys, index) {
    this.renderer = renderer; this.sys = sys; this.index = index;
    this.near = new ShadowView('sunNear');
    this.far = new ShadowView('sunFar');
    this.R = new THREE.Vector3(1, 0, 0); this.U = new THREE.Vector3(0, 0, -1); this.D = new THREE.Vector3(0, 1, 0);
    this.scene = new THREE.Scene();
    this.scene.matrixWorldAutoUpdate = false;
    // three.js looks for the shader again whenever a material goes from a single mesh to a batch and back, so each kind has its own
    this.opaque = [0, 1, 2].map(() => this.depthMaterial());
    this.cutout = [0, 1, 2].map(() => new WeakMap());
    this.count = 0;                    // maps drawn since start
    this.late = 0;                     // pictures since something far away moved: stirs()
    this.owed = false; this.gap = 9;   // something small close by moved and its shadow has not followed yet; pictures since the last time
    this.whole = without(sys).has('slices');          // '?no=slices': every map in one go, as before
    this.watch = !without(sys).has('samemap'); this.same = 0; this.adds = this.watch && !without(sys).has('mapadd'); this.newcomers = []; this.added = 0;      // '?no=mapadd': every newcomer is a new map of everything, otherwise it is added to the finished one. '?no=samemap': a new map whenever something that rests has changed, as before. same: maps that were not drawn, because they would have shown the same
    this.stand = !without(sys).has('roombox'); this.box = new Map();      // '?no=roombox': the sun shines through rooms that have not come yet, as before
    this.weight = new WeakMap();       // batch -> {n, tris}: triangles of all its members
    this.uniforms = {
      hlShNear: { value: null }, hlShFar: { value: null },
      hlShNearM: { value: this.near.front.matrix }, hlShFarM: { value: this.far.front.matrix },
      hlShNearP: { value: new THREE.Vector4(1, 1, 1, 0) }, hlShFarP: { value: new THREE.Vector4(1, 1, 1, 0) },
      hlSunR: { value: this.R }, hlSunU: { value: this.U },
    };
  }

  depthMaterial() {
    return new THREE.MeshDepthMaterial({ side: THREE.DoubleSide, colorWrite: false, polygonOffset: true, polygonOffsetFactor: 1.4, polygonOffsetUnits: 2, blending: THREE.NoBlending });
  }

  materialFor(m, mesh) {
    const kind = mesh.isBatchedMesh ? 1 : mesh.isInstancedMesh ? 2 : 0;
    if (!(m.alphaTest > 0 && (m.map || m.alphaMap))) return this.opaque[kind];
    let d = this.cutout[kind].get(m);
    if (!d) { d = this.depthMaterial(); this.cutout[kind].set(m, d); }
    if (!d.map !== !m.map || !d.alphaMap !== !m.alphaMap) d.needsUpdate = true;
    d.map = m.map; d.alphaMap = m.alphaMap; d.alphaTest = m.alphaTest;
    return d;
  }

  configure(q) {
    this.near.configure(q.near, q.nearSize);
    this.far.configure(q.far, q.farSize);
  }

  setSun(dir) {
    if (this.D.distanceToSquared(dir) < 1e-10) return;
    this.D.copy(dir).normalize();
    this.R.crossVectors(UP, this.D);
    if (this.R.lengthSq() < 1e-6) this.R.set(1, 0, 0);
    this.R.normalize();
    this.U.crossVectors(this.D, this.R).normalize();
    this.near.center.x = Infinity; this.far.center.x = Infinity;
  }

  /** Metres from a point at floor height towards the sun until nothing can cast a shadow any more. */
  reach(max) { return Math.min(max, SCENE_TOP / Math.max(this.D.y, 0.05) + 3); }

  /** The casters in the view of a sheet as stand-ins, in `out`. notes: those that count as moving, but still are where this map shows them, are among the resting ones. */
  collect(sheet, wantDynamic, minRadius, out, notes = null, least = 0) {
    const f = sheet.frustum();
    out.length = 0;
    for (const e of wantDynamic ? this.index.dynamics : this.index.entries) {          // of 26,000 things 60 count as moving
      if (!e.caster) continue; const mesh = e.mesh;
      if (e.dyn !== wantDynamic && !(notes !== null && e.dyn && notes.at.has(mesh) && notes.holds(mesh, this.index.sphere(e).radius, least))) continue;
      if (!mesh.parent || mesh.layers.mask === 0 || (mesh.hsRec && mesh.hsRec.batched)) continue;        // taken out since the list was made, or drawn by its batch
      const s = this.index.sphere(e);
      if (s.radius < minRadius || !f.intersectsSphere(s) || (wantDynamic && s.radius < s.center.distanceTo(_eye) * 0.004)) continue;      // the shadow of a moving thing that is smaller than a pixel or two
      out.push(this.standIn(e, s.radius));
    }
    return out.length;
  }
  standIn(e, radius) {
    const { mesh } = e; if (!e.proxy) e.proxy = proxyOf(mesh, this.opaque[0]); else followMesh(e.proxy, mesh);
    e.proxy.material = Array.isArray(mesh.material) ? mesh.material.map((m) => this.materialFor(m, mesh)) : this.materialFor(mesh.material, mesh);
    e.proxy.hlOriginal = mesh; e.proxy.hlRadius = radius; return e.proxy;
  }

  /** What a stand-in costs: triangles (a batch: all its members together, some of them may be out of view). */
  trianglesOf(p) {
    const g = p.geometry, n = (g.index ? g.index.count : g.attributes.position?.count ?? 0) / 3; if (!p.isBatchedMesh) return p.isInstancedMesh ? n * p.count : n;
    const inst = p._instanceInfo, geo = p._geometryInfo; if (!inst || !geo) return n; let w = this.weight.get(p.geometry); if (w && w.n === inst.length) return w.tris;
    let t = 0; for (const i of inst) if (i.active) t += (geo[i.geometryIndex]?.count ?? 0) / 3; this.weight.set(p.geometry, (w = { n: inst.length, tris: t })); return w.tris;
  }

  draw(sheet, target, list, clear) {
    const r = this.renderer, kids = this.scene.children;
    r.setRenderTarget(target);
    if (clear) r.clear(false, true, false);
    if (list.length) { this.scene.children = list; r.render(this.scene, sheet.camera); this.scene.children = kids; }
  }

  /** Begins a new map of the resting things. False: it would show the same as the one that is there. */
  begin(view, minRadius) {
    const { back, notes, least } = view, list = [], ask = this.watch && !view.force && !view.empty; view.dirty = false;
    const news = this.newcomers; news.length = 0;
    if (ask && this.shows(view, minRadius, this.adds ? news : null)) {
      if (!news.length) { view.version = this.index.staticVersion; view.rest = view === this.near ? ASK : ASK * 3; this.same++; return false; }
      // nothing in the map is wrong, something is missing: a room that comes in, one shelf after the other, was a new map of everything each time, forty draws in every picture of the first minutes
      for (const e of news) list.push(this.standIn(e, this.index.sphere(e).radius)); this.members(view.front, list, minRadius, (mesh) => { if (!notes.at.has(mesh)) notes.add(mesh); return true; });
      news.length = 0; view.job = { list, next: 0, version: this.index.staticVersion, cleared: true, add: true }; return true;
    }
    if (!back.target) { back.target = depthTarget(view.pixels, view.name); this.renderer.initRenderTarget(back.target); }
    back.place(view.size, view.pixels, view.center, this.R, this.U, this.D, view.reach);
    this.collect(back, false, minRadius, list, ask ? notes : null, least);
    view.force = false; view.unseen.clear(); notes.clear(); if (this.watch) this.members(back, list, minRadius, (mesh) => { notes.add(mesh); return true; }); if (this.stand) this.boxes(view, back, list);
    view.job = { list, next: 0, version: this.index.staticVersion, cleared: false }; return true;
  }
  /**
   * The house opens with one room (28 Dec), the others follow for half a minute and more. Until then the sun fell through where they were to be: through the upper floor onto the dining table, walls burnt white for
   * 22 seconds. A room of the plan that has not come yet is a plain box in the maps of resting things; the boxes meet in the middle of the walls. When it has come, the map is drawn anew (arrived()).
   */
  boxes(view, sheet, list) {
    view.boxed.clear(); const rooms = this.sys.world?.rooms; if (!rooms?.values) return; const f = sheet.frustum();
    for (const r of rooms.values()) {
      if (r.loaded || r.exterior || !r.aabb || r.aabb.isEmpty() || !f.intersectsBox(r.aabb)) continue; let b = this.box.get(r.id);
      if (!b) {
        b = new THREE.Mesh((this.cube ??= new THREE.BoxGeometry(1, 1, 1)), this.opaque[0]); b.name = `roombox:${r.id}`; b.matrixAutoUpdate = b.matrixWorldAutoUpdate = b.frustumCulled = false;
        b.matrixWorld.makeScale(...r.aabb.getSize(_p).toArray()).setPosition(r.aabb.getCenter(_p)); b.hlOriginal = { parent: true }; this.box.set(r.id, b);
      }
      view.boxed.set(r.id, r); list.push(b);
    }
  }
  /** A room has come for which a box stands in a finished map: that map is wrong now. One that is being drawn is finished first, or there would be none while one room follows the other. */
  arrived() { for (const view of VIEWS2(this.near, this.far)) if (view.boxed.size && !view.job) for (const r of view.boxed.values()) if (r.loaded) { view.force = view.dirty = true; break; } }
  /**
   * Every single thing behind a list of stand-ins: a batch has many (world/batches.js, crowd.js), and which of them it draws is asked as it does it itself. Ends when `tell` says false.
   * least: smaller ones in a batch are left out. A batch brings its small things into the coarse map too (6 cm a point): that they come and go there is not to be seen.
   */
  members(sheet, list, least, tell) {
    const f = sheet.frustum();
    for (const p of list) {
      const mesh = p.hlOriginal, { recs } = mesh; if (!mesh.isBatchedMesh || !recs) { if (tell(mesh, p.hlRadius, p.hlOriginal.hsRec?.center ?? _p.setFromMatrixPosition(mesh.matrixWorld)) === false) return false; continue; }
      for (const r of recs) { if (!r || !r.batched || r.radius < least || (r.card && r.card.shut)) continue; _s.center.copy(r.center); _s.radius = r.radius; if (f.intersectsSphere(_s) && tell(r.mesh, r.radius, r.center) === false) return false; }
    }
    return true;
  }
  /**
   * Metres that a thing may stand beside the place where a map shows it: half a point of that map, or what nobody sees from here. Small things in a room that is not in sight: anything. In the first
   * minutes shoes in a closet upstairs and tools in the garage settle by some millimetres, one shelf after the other, and each was a new map.
   */
  slack(view, mesh, radius, center) {
    const V = this.sys.world?.visibility, room = mesh.hsRec?.room; if (radius < LOUD && typeof room === 'string' && !room.startsWith('ext_') && V?.visibleRooms?.size && !V.visibleRooms.has(room)) return Infinity;
    return Math.max(view.least, center.distanceTo(_eye) * 0.002);
  }
  /** Is the newest map of this view right for what stands there now? news: a list for what is not in it yet; that alone does not make it wrong then. */
  shows(view, minRadius, news = null) {
    const { notes, unseen, least } = view, marks = notes.marks(), f = view.front.frustum(); let n = 0;
    const fits = (mesh, radius, center) => {
      const k = notes.at.get(mesh); if (k !== undefined) { marks[k / 12] = 1; n++; if (notes.holds(mesh, radius, least)) return true; }
      const s = this.slack(view, mesh, radius, center); if (s === Infinity) { unseen.add(mesh.hsRec.room); return true; } if (k === undefined && news !== null) { fresh = true; return true; } return k !== undefined && notes.holds(mesh, radius, s);
    }; let fresh = false;
    // the same choice as in collect() and members(), without a stand-in for anything
    for (const e of this.index.entries) {
      if (!e.caster) continue; const mesh = e.mesh, rec = mesh.hsRec; if ((rec && rec.batched) || !mesh.parent || mesh.layers.mask === 0) continue; if (e.dyn && !notes.at.has(mesh)) continue;
      const s = this.index.sphere(e), radius = s.radius; if (radius < minRadius || !f.intersectsSphere(s) || (e.dyn && !notes.holds(mesh, radius, least))) continue;
      if (!mesh.isBatchedMesh || !mesh.recs) { if (!fits(mesh, radius, s.center)) return false; if (fresh) { fresh = false; news.push(e); } continue; }
      for (const r of mesh.recs) { if (!r || !r.batched || r.radius < minRadius || (r.card && r.card.shut)) continue; _s.center.copy(r.center); _s.radius = r.radius; if (f.intersectsSphere(_s) && !fits(r.mesh, r.radius, r.center)) return false; } if (fresh) { fresh = false; news.push(e); }
    }
    if (n < notes.at.size) for (const [mesh, k] of notes.at) { if (marks[k / 12]) continue; const r = mesh.hsRec; if (news !== null && this.stands(mesh, r, notes, view)) continue; if (!r?.center || this.slack(view, mesh, r.radius, r.center) !== Infinity) return false; unseen.add(r.room); }
    return true;
  }
  /** Nobody hands it out as a caster any more (another batch took it over, it lies behind a shut door), but there it stands, where the map shows it: its shadow is right. */
  stands(mesh, r, notes, view) { const e = this.index.byMesh?.get(mesh); return e !== undefined && e.visible && notes.holds(mesh, r?.radius ?? 0.1, r?.center ? this.slack(view, mesh, r.radius, r.center) : view.least); }
  /** What moves away from the place where a map shows it: that map is wrong now, although nothing that rests has changed. The same when a room comes in sight in which something small stands elsewhere. */
  left() {
    const { near, far, index } = this, rooms = this.sys.world?.visibility?.visibleRooms;
    for (const view of VIEWS2(near, far)) {
      if (view.unseen.size && rooms) for (const room of view.unseen) if (rooms.has(room)) { view.force = view.dirty = true; view.unseen.clear(); break; }
      const { notes } = view; if (notes.at.size === 0) continue;
      for (const e of index.moved) {
        if (!e.caster || !notes.at.has(e.mesh)) continue; const s = index.sphere(e); if (notes.holds(e.mesh, s.radius, view.least)) continue; const free = this.slack(view, e.mesh, s.radius, s.center);
        if (free === Infinity) view.unseen.add(e.mesh.hsRec.room); else if (!notes.holds(e.mesh, s.radius, free)) { view.force = view.dirty = true; notes.at.delete(e.mesh); view.job = null; }
      }
    }
  }

  /** Draws the next slice, or all of it. True when the map is finished and in use. */
  goOn(view, all) {
    const { job } = view, back = job.add ? view.front : view.back, part = [], limit = view.empty ? 4 : 1; let tris = 0, draws = 0;
    while (job.next < job.list.length && (all || (tris < SLICE.triangles * limit && draws < SLICE.draws * limit))) {
      const p = job.list[job.next++], mesh = p.hlOriginal; if (!mesh.parent || (mesh.isBatchedMesh && !mesh._matricesTexture)) continue;          // gone in the meantime
      part.push(p); tris += this.trianglesOf(p); draws += p.isBatchedMesh ? Math.min(p.instanceCount ?? 1, 40) * 0.25 + 1 : 1;
    }
    this.draw(back, back.target, part, !job.cleared); job.cleared = true;
    if (job.next < job.list.length) return false; if (job.add) { view.job = null; view.version = job.version; view.dynVersion = -1; view.rest = this.sys.world?.work?.waiting ? BUSY : PAUSE; this.added++; return true; }
    view.back = view.front; view.front = back; view.job = null; if (view.empty) this.loud = true; view.empty = false; view.version = job.version; view.dynVersion = -1; view.texture = view.front.target.depthTexture;
    view.rest = this.sys.world?.work?.waiting ? BUSY : PAUSE; this.count++;
    return true;
  }

  /** Did something move whose shadow one sees? Close by at once; far away every few pictures is enough, and what is smaller than a pixel or two never. The copy of the map alone costs the card 1 to 2 ms. */
  stirs(view) {
    const f = view.front.frustum(), { index } = this; let far = false, near = false;
    for (const list of [index.moved, index.changed]) for (const e of list) {
      if (!e.caster || (e.mesh.hsRec && e.mesh.hsRec.batched)) continue; const s = index.sphere(e), d = s.center.distanceTo(_eye) - s.radius;
      if (s.radius < Math.max(0.008, d * 0.004) || !f.intersectsSphere(s) || (list === index.moved && creeps(e, s.radius, d))) continue; if (d < 5) { this.late = 0; if (s.radius > LOUD) { this.loud = true; return true; } near = true; } else far = true;
    }
    // smaller things: the robot in the living room, a cup, the hand of a clock. Not the whole picture starts again, only where they are and where their shadow falls (sceneindex.js, rects). At once
    // when they begin to move, then every second picture (the copy of the map alone is 19 MB)
    this.gap = Math.min(this.gap + 1, 9); if (near) this.owed = true; if (this.owed && this.gap >= 2) { this.owed = false; this.gap = 0; return true; }
    if (far || this.late > 0) this.late++; if (this.late < 8) return false; this.late = 0; return true;
  }

  /** Moving things over a copy of the finished map. */
  overlay(view, minRadius) {
    const { index } = this, list = (this.movers ??= []); view.dynVersion = index.dynamicVersion;
    if (index.dynamics.length && this.collect(view.front, true, minRadius, list)) {
      if (!view.moving) { view.moving = depthTarget(view.pixels, view.name + 'Moving'); this.renderer.initRenderTarget(view.moving); }
      this.renderer.copyTextureToTexture(view.front.target.depthTexture, view.moving.depthTexture);
      this.draw(view.front, view.moving, list, false); list.length = 0;
      view.texture = view.moving.depthTexture; this.count++; return true;
    }
    if (view.texture === view.front.target.depthTexture) return false;
    view.texture = view.front.target.depthTexture; return true;
  }

  /** dt: seconds since the last picture, now: everything at once (stills). @returns true when the light on what one sees may have changed: something moved close by, or there was no map. A new map with the same things in it does not count */
  update(camera, enabled, dt = 1 / 60, now = false) {
    const { near, far, index, uniforms: u } = this; now ||= this.whole;
    if (!enabled) { u.hlShNearP.value.w = 0; u.hlShFarP.value.w = 0; return false; }
    let drawn = false; this.loud = false;
    // near: re-centre when the camera left the middle. The window looks a little ahead of the viewer.
    _c.setFromMatrixPosition(camera.matrixWorld); _eye.copy(_c);
    const e = camera.matrixWorld.elements;
    _c.x -= e[8] * near.size * 0.16; _c.z -= e[10] * near.size * 0.16;
    const away = near.center.distanceTo(_c);
    if (!(away < near.size * 0.17)) near.place(_c, this.reach(150), !(away < near.size * 0.6));
    if (far.center.x === Infinity) far.place(SITE, this.reach(230), true);
    for (const view of VIEWS2(near, far)) {
      if (view.version !== index.staticVersion && !(view.job && view.job.version === index.staticVersion)) view.dirty = true;
      view.rest = Math.max(0, view.rest - dt);
    }
    if (this.watch) this.left(); if (this.stand) this.arrived();
    // at the very start and after a jump of the sun there is nothing to look at yet: the coarse map at once, or the sun would shine through the walls
    if (near.empty && far.empty && !now) { this.begin(far, 0.3); drawn = this.goOn(far, true); }
    // one slice of one map per picture, the near one first
    const view = near.job ? near : far.job ? far : near.dirty && (now || near.empty || near.rest <= 0) ? near : far.dirty && (now || far.empty || far.rest <= 0) ? far : null;
    if (view) { const small = view === near ? 0.008 : 0.3; const go = view.job || this.begin(view, small); drawn = (go && this.goOn(view, now)) || drawn; if (view === far && drawn) far.rest = Math.max(far.rest, FAR_PAUSE); }
    if (now && (near.dirty || near.job || far.dirty || far.job) && !this.again) { this.again = true; try { drawn = this.update(camera, enabled, dt, true) || drawn; } finally { this.again = false; } }
    if (!near.empty && near.dynVersion !== index.dynamicVersion && (now || near.dynVersion < 0 || this.stirs(near))) drawn = this.overlay(near, 0.008) || drawn;
    if (near.empty) u.hlShNearP.value.w = 0; else { u.hlShNear.value = near.texture; u.hlShNearM.value = near.front.matrix; u.hlShNearP.value.copy(near.front.params); }
    if (far.empty) u.hlShFarP.value.w = 0; else { u.hlShFar.value = far.texture; u.hlShFarM.value = far.front.matrix; u.hlShFarP.value.copy(far.front.params); }
    return drawn && (this.loud || now);
  }

  /** Everything up to date, for stills. */
  flush() { for (const v of [this.near, this.far]) { v.dirty = v.force = true; v.job = null; v.rest = 0; } }
}
const pair = [null, null], VIEWS2 = (a, b) => { pair[0] = a; pair[1] = b; return pair; };
const FAR_PAUSE = 2.5;                 // seconds: small changes do not matter in the far map
