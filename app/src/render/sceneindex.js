// Flat list of everything drawable in the scene. Finds out what moved since the last frame (shadows, motion
// vectors, accumulation) without any help from the other modules, and patches materials nobody patched.
// The tree has 20,000 nodes. It is walked as a whole only when a room comes or goes and for stills; otherwise a small part of it in every picture (roll), and at once what was added, shown,
// hidden, moved or touched (world/pose.js says so).
import * as THREE from 'three';
import { flipped, stirred } from '../world/pose.js';
import { LOUD } from './shadows.js';
import { floorBelow } from './groundshade.js';

const ROUND = 240;              // pictures in which the whole tree is walked once, a part of it in each
const DYNAMIC_FRAMES = 60;      // a caster counts as moving for this long after its last change
const EPS = 1.5e-5;             // smaller matrix changes are physics jitter
const SLICE = 64;               // things that are not expected to change are looked at every so many frames, a part of them each time
const IDLE = 3;                 // a batch that shows nothing is asked in one of so many pictures + 1 whether that is still so (a power of two less one)
const MOST = 4096;              // more new objects than this in one picture: the whole tree is walked
const STEADY = 90;              // pictures after which a material whose picture has only got sharper is asked in turn again and not every time
const RESTLESS = 3, LONGER = 1500;      // a thing that came to rest and moved again so often (the hand of a clock) counts as moving for this many frames: every change of sides costs a new shadow map

const _box = new THREE.Box3(), _v = new THREE.Vector3(), _a = new THREE.Vector3(), _s = new THREE.Sphere();

const firstMaterial = (m) => (Array.isArray(m) ? m[0] : m);

export class SceneIndex {
  /** @param patch (material) => void, called once for every material that is new in the scene */
  constructor(sys, patch) {
    this.sys = sys;
    this.patch = patch;
    this.entries = [];
    this.meshes = []; this.raws = [];      // the mesh of every entry and the material it had, side by side: read in every picture
    this.hot = [];              // entries to look at in every picture
    this.stack = []; this.nodes = 0; this.known = 6000; this.nextLights = [];      // the walk of now: nodes that wait, nodes met in this round and in the last one
    this.news = new Set();
    this.byMesh = new Map();
    this.prev = new Float64Array(12 * 1024);   // the matrix every entry had when somebody last looked, each at a place of its own (e.stamp) that it keeps
    this.places = [];           // places that are free again
    this.used = 0;
    this.turn = 0;              // number of the scan that saw an entry or a material last
    this.moved = [];            // entries whose matrix changed this frame (visible ones)
    this.seen = [];             // those of them that can be seen: see()
    this.stirs = [];            // small ones nearer than 12 m whose shadow moves with them
    this.stirring = false;      // something moved or changed that can be seen
    this.changed = [];          // entries whose content changed this frame (screens, water, batches)
    this.staticVersion = 0;     // goes up when the set or place of resting casters changed
    this.dynamicVersion = 0;    // goes up when a moving caster changed
    this.dynamics = [];         // casters that count as moving
    this.glass = [];            // entries with a transparent material
    this.veils = [];            // the record of each of them, side by side: clear()
    this.through = [];          // those that are in the picture
    this.transparent = new Set();   // their transparent materials
    this.lights = [];           // visible lights
    this.allLights = [];
    this.frame = 0;
    this.whole = true;          // the next update walks the whole tree
    this.patched = new WeakSet();
    this.materials = new Map(); // material -> {m, now: number that changes with its picture or glow, turn}
    this.painted = [];          // the same as a list
    this.glowing = [];          // those of them that did change once: asked in every picture
    this.repainted = new Set(); // materials for which it changed in this frame
    this.added = []; this.gone = [];
    // New objects must be patched before they are drawn for the first time, so every add() anywhere is noted.
    const proto = THREE.Object3D.prototype, add = proto.add, remove = proto.remove, { added, gone } = this;
    proto.add = function addAndNote(...list) { for (const o of list) if (o && o.isObject3D && added.length <= MOST) added.push(o); return add.apply(this, list); };
    proto.remove = function removeAndNote(...list) { for (const o of list) if (o && o.parent === this && gone.length <= MOST) gone.push(o); return remove.apply(this, list); };
    this.dispose = () => { proto.add = add; proto.remove = remove; };
  }

  invalidate() { this.whole = true; }

  patchAll(material) {
    if (Array.isArray(material)) { for (const x of material) if (x) this.patchOne(x); } else if (material) this.patchOne(material);
  }
  patchOne(x) { if (!this.patched.has(x)) { this.patched.add(x); this.patch(x); } }

  /** Walks the whole tree at once and brings the list up to date. */
  scan() { this.whole = false; this.stack.length = 0; this.turn++; this.nodes = 0; this.nextLights = []; this.visit(this.sys.scene, true); this.finish(); }
  visit(o, visible) { const vis = visible && o.visible; this.meet(o, vis); const c = o.children; for (let i = 0; i < c.length; i++) this.visit(c[i], vis); }
  /** The part of the walk for this picture. */
  roll() {
    const { stack } = this; if (!stack.length) { this.turn++; this.nodes = 0; this.nextLights = []; stack.push(this.sys.scene); }
    for (let n = Math.ceil(this.known / ROUND); n > 0 && stack.length; n--) {
      const o = stack.pop(); if (o.parent === null && o !== this.sys.scene) continue;          // taken out meanwhile
      this.meet(o, this.drawn(o)); const c = o.children; for (let i = c.length - 1; i >= 0; i--) stack.push(c[i]);
    }
    if (!stack.length) this.finish();
  }
  /** Every node was met once: what was not is gone. */
  finish() {
    const { entries, painted, turn } = this; this.known = Math.max(this.nodes, 1000); this.allLights = this.nextLights.slice();
    for (let i = entries.length - 1; i >= 0; i--) if (entries[i].turn !== turn) this.drop(entries[i]);
    let n = 0; for (let i = 0; i < painted.length; i++) { const p = painted[i]; if (p.users.length) painted[n++] = p; else this.materials.delete(p.m); } painted.length = n;
    this.group(); this.resort = true;
  }
  /** Brings one node up to date. vis: it and everything above it is visible. */
  meet(o, vis) {
    this.nodes++;
    if (o.isLight) { if (!this.nextLights.includes(o)) this.nextLights.push(o); if (!this.allLights.includes(o)) this.allLights.push(o); return; }
    if (!((o.isMesh || o.isPoints || o.isLine || o.isSprite) && o.geometry !== undefined && o.material)) return;
    this.patchAll(o.material); const m = firstMaterial(o.material); if (!m || o.userData.renderInternal) return;
    let e = this.byMesh.get(o);
    if (e === undefined) {
      if (!this.inScene(o)) return;
      e = { mesh: o, proxy: null, clear: null, velocity: null, prevMatrix: o.matrixWorld.clone(), stamp: this.place(), at: this.entries.length, turn: 0, tick: -1, seen: -1, hot: false, last: -1e9, flips: 0, dyn: false, caster: false, visible: false, shown: false, sig: 0, live: false, pile: o.isBatchedMesh === true, idle: false, reactive: false, material: null, paint: null, user: 0, raw: null, transparent: false, pane: -1, refract: false, glassy: false };
      this.byMesh.set(o, e); store(this.prev, e.stamp, o.matrixWorld.elements); this.entries.push(e); this.meshes.push(o); this.raws.push(o.material); this.dress(e); e.sig = version(e);
    } else { if (this.raws[e.at] !== o.material) this.raws[e.at] = o.material; this.dress(e); }
    e.turn = this.turn; e.visible = vis; e.shown = shown(o); const caster = !!(o.castShadow && o.isMesh && vis && !m.transparent && m.visible !== false);
    if (caster !== e.caster) { e.caster = caster; this.staticVersion++; if (e.dyn) this.dynChanged = true; }
    if (!e.hot && warm(e)) { e.hot = true; this.hot.push(e); }      // update() takes it out of the list
  }
  /** Takes an entry out of all lists. */
  drop(e) {
    if (this.byMesh.get(e.mesh) !== e) return; const { entries, meshes, raws } = this, last = entries.length - 1, x = entries[last];
    this.byMesh.delete(e.mesh); this.places.push(e.stamp); entries[e.at] = x; meshes[e.at] = meshes[last]; raws[e.at] = raws[last]; x.at = e.at; entries.length = meshes.length = raws.length = last;
    this.unpaint(e); if (e.pane >= 0) this.unpane(e); if (e.caster) { e.caster = false; this.staticVersion++; if (e.dyn) this.dynChanged = true; } e.visible = false; e.at = -1;
  }
  inScene(o) { for (; o.parent !== null; o = o.parent); return o === this.sys.scene; }
  /** It and everything above it is visible, up to the scene. */
  drawn(o) { for (; o.visible; o = o.parent) if (o.parent === null) return o === this.sys.scene; return false; }
  /** This node was shown or hidden, or came into the scene: everything below it is met now. */
  again(o) { if (this.inScene(o)) this.visit(o, o.parent === null || this.drawn(o.parent)); }
  /** The same for what was taken out. */
  lose(o) { const e = this.byMesh.get(o); if (e !== undefined) this.drop(e); const c = o.children; for (let i = 0; i < c.length; i++) this.lose(c[i]); }
  place() {
    if (this.places.length) return this.places.pop();
    const k = this.used; this.used += 12;
    if (this.used > this.prev.length) { const p = new Float64Array(this.prev.length * 2); p.set(this.prev); this.prev = p; }
    return k;
  }

  /** Reads the material (or materials) of an entry. */
  dress(e) {
    const o = e.mesh, raw = o.material, m = firstMaterial(raw);
    this.patchAll(raw);
    e.raw = raw; const was = e.transparent;
    if (Array.isArray(raw)) {
      e.transparent = raw.some((x) => x && x.transparent);
      e.refract = raw.some((x) => x && x.userData.renderRefract);
      e.glassy = raw.some((x) => x && x.userData.renderGlass);
    } else { e.transparent = !!m.transparent; e.refract = !!m.userData.renderRefract; e.glassy = !!m.userData.renderGlass; }
    e.reactive = !!(o.userData.reactive || o.isPoints || o.isSprite || (m.isShaderMaterial && !m.userData.renderInternal && m.transparent));
    e.live = !!(e.reactive || o.isBatchedMesh || o.isInstancedMesh || o.isSkinnedMesh);
    if (e.material !== m) {
      if (e.paint !== null) this.unpaint(e); e.material = m; let p = this.materials.get(m); if (!p) { this.materials.set(m, (p = { m, now: NaN, live: false, users: [], since: 0 })); this.painted.push(p); repaint(p); this.number(p); }
      e.paint = p; e.user = p.users.length; p.users.push(e); if (e.transparent) this.resort = true;
    }
    if (e.transparent) { if (e.pane < 0) { e.pane = this.glass.length; this.glass.push(e); this.veils.push(null); this.resort = true; } } else if (e.pane >= 0) this.unpane(e); if (was !== e.transparent) this.resort = true;
  }
  unpaint(e) { const p = e.paint, l = p?.users; if (!l) return; const x = l[l.length - 1]; l[e.user] = x; x.user = e.user; l.length--; e.paint = null; }
  unpane(e) { const l = this.glass, v = this.veils, x = l[l.length - 1]; l[e.pane] = x; v[e.pane] = v[v.length - 1]; x.pane = e.pane; l.length--; v.length--; e.pane = -1; this.resort = true; }
  /** What is seen through and is not left out by visibility.js or its batch: 40 of 1200. For all others one look at the record is enough, and not five at things that lie all over the memory. */
  clear() {
    const { glass, veils, through } = this, turn = this.frame & 15; through.length = 0;
    for (let i = 0; i < glass.length; i++) { const r = veils[i]; if (r !== null && r.culled && (i & 15) !== turn) continue; const e = glass[i], o = e.mesh, q = o.hsRec ?? null; veils[i] = q; if (o.layers.mask !== 0 && !(q !== null && q.culled)) through.push(e); }
    return through;
  }

  /** Notes at every material which shader it has: what shares one is drawn together (shellLast in index.js). */
  group() { for (const p of this.painted) this.number(p); }
  number(p) { const P = this.sys.renderer?.properties; if (P) p.m.hsProg = this.quick ? this.quick.number(p.m) : P.get(p.m).currentProgram?.id ?? 0; }
  /** The transparent materials of all that is glass. */
  sort() {
    const { transparent } = this; this.resort = false; transparent.clear();
    for (const e of this.glass) { if (Array.isArray(e.raw)) { for (const m of e.raw) if (m.transparent) transparent.add(m); } else transparent.add(e.raw); }
  }

  update() {
    this.frame++; this.dynChanged = false; const { added, gone, news } = this;
    if (this.whole || added.length > MOST || gone.length > MOST) { this.scan(); added.length = gone.length = 0; flipped.clear(); }
    if (gone.length) { for (let i = 0; i < gone.length; i++) if (!this.inScene(gone[i])) this.lose(gone[i]); gone.length = 0; }
    if (added.length) {
      // of a thing that came with everything below it only the top one counts
      for (let i = 0; i < added.length; i++) news.add(added[i]);
      for (const o of news) { let p = o.parent; while (p !== null && !news.has(p)) p = p.parent; if (p === null) this.again(o); }
      added.length = 0; news.clear();
    }
    if (flipped.size) { for (const o of flipped) this.again(o); flipped.clear(); }
    this.roll();
    this.lights.length = 0;
    for (const l of this.allLights) { let p = l, top = l; while (p !== null && p.visible) { top = p; p = p.parent; } if (p === null && top === this.sys.scene) this.lights.push(l); }
    this.moved.length = 0; this.changed.length = 0;
    const { entries, frame, painted, repainted } = this;
    if (repainted.size) repainted.clear();
    // what glows or shows a picture that a behaviour paints is compared every time, all others in turn
    const { glowing } = this; for (let i = glowing.length - 1; i >= 0; i--) { const p = glowing[i]; if (p.users.length !== 0 && repaint(p)) { p.since = frame; repainted.add(p); } else if (p.users.length === 0 || (frame - p.since > STEADY && steady(p))) { p.live = false; glowing[i] = glowing[glowing.length - 1]; glowing.length--; } }
    for (let i = frame % SLICE; i < painted.length; i += SLICE) { const p = painted[i], was = p.live; this.number(p); if (repaint(p)) repainted.add(p); if (p.live && !was) { p.since = frame; glowing.push(p); } }
    // Thousands of things rest. Looked at in every picture: what moves or may change by itself (hot), what the world has computed a new place for or was touched (stirred), what shows a
    // picture or a glow that changed, and a small part of all the others. Only the material is compared more often: a new one must be patched before it is drawn.
    const { meshes, raws, hot } = this;
    // with the short shader every material is met before it is drawn (quick.js, card): then it waits for its turn in the last loop
    if (!this.quick) for (let i = 0; i < meshes.length; i++) { const m = meshes[i].material; if (m !== raws[i] && m) { raws[i] = m; this.dress(entries[i]); } }
    // What the effects hide and show themselves nobody reports: it is always among the hot ones, and asked here.
    // Nine of ten batches show nothing in this picture (visibility.js): those wait for their turn. What leaves one is an entry of its own
    for (let i = hot.length - 1; i >= 0; i--) { const e = hot[i]; if (e.idle && e.at >= 0 && ((i + frame) & IDLE) !== 0) continue; if (e.at >= 0 && !e.pile && shown(e.mesh) !== e.shown) this.turned(e); if (e.at >= 0 && warm(e)) { if (e.pile) e.idle = e.mesh.culled === true; if (!e.idle) this.look(e, frame); } else { e.hot = false; hot[i] = hot[hot.length - 1]; hot.length--; } }
    if (stirred.size) { for (const o of stirred) { const e = this.byMesh.get(o); if (e !== undefined) { if (shown(o) !== e.shown) this.turned(e); this.look(e, frame); } } stirred.clear(); }
    if (repainted.size) for (const p of repainted) for (let i = 0; i < p.users.length; i++) this.look(p.users[i], frame);
    for (let i = frame % SLICE; i < entries.length; i += SLICE) { const e = entries[i], o = meshes[i], m = o.material; if (m !== raws[i] && m) { raws[i] = m; this.dress(e); } if (shown(o) !== e.shown) { this.turned(e); if (e.at < 0) continue; } this.look(e, frame); }
    if (this.resort) this.sort();
    // what counts as moving is always among the hot ones
    if (this.dynChanged) { this.dynamicVersion++; const l = this.dynamics; l.length = 0; for (let i = 0; i < hot.length; i++) if (hot[i].caster && hot[i].dyn && hot[i].at >= 0) l.push(hot[i]); }
  }
  /** Found to be shown or hidden, or taken out of the scene. */
  turned(e) { const o = e.mesh; if (!this.inScene(o)) { this.drop(e); return; } this.again(o); }

  /** Compares one entry with the last look at it: place, shape, picture. */
  look(e, frame) {
    if (!e.visible || e.seen === frame) return; e.seen = frame; const prev = this.prev;      // asked for here: place() makes a new one when it is full, also in the middle of a picture
    // the world counts how often it computed a matrix (src/world/pose.js): nothing to compare while that number stands still
    const tick = e.mesh.hsTick, rests = tick !== undefined ? tick === e.tick : e.pile && (frame + e.at) % SLICE !== 0; e.tick = tick;          // a batch itself stands still, its members move
    const el = e.mesh.matrixWorld.elements, k = e.stamp;
    const d = rests ? 0 : Math.abs(el[12] - prev[k + 9]) + Math.abs(el[13] - prev[k + 10]) + Math.abs(el[14] - prev[k + 11])
      + Math.abs(el[0] - prev[k]) + Math.abs(el[1] - prev[k + 1]) + Math.abs(el[2] - prev[k + 2])
      + Math.abs(el[4] - prev[k + 3]) + Math.abs(el[5] - prev[k + 4]) + Math.abs(el[6] - prev[k + 5])
      + Math.abs(el[8] - prev[k + 6]) + Math.abs(el[9] - prev[k + 7]) + Math.abs(el[10] - prev[k + 8]);
    let touched = false;
    if (d > EPS) {
      restore(e.prevMatrix.elements, prev, k);
      store(prev, k, el);
      e.last = frame; touched = true;
      this.moved.push(e);
    }
    const s = version(e);
    if (s !== e.sig) {
      e.sig = s;
      this.changed.push(e);
      if (!e.mesh.isBatchedMesh) { e.last = frame; touched = true; }      // a batch gets members that stand in the shadow map already, as themselves: what moves leaves it first
    } else if (e.reactive || (this.repainted.size !== 0 && e.paint !== null && this.repainted.has(e.paint))) this.changed.push(e);
    const dyn = frame - e.last < (e.flips > RESTLESS ? LONGER : DYNAMIC_FRAMES);
    if (dyn !== e.dyn) { e.dyn = dyn; if (dyn) e.flips++; if (dyn && !e.hot) { e.hot = true; this.hot.push(e); } if (e.caster) { this.staticVersion++; this.dynChanged = true; } }
    if (touched && dyn && e.caster) this.dynChanged = true;
  }

  /**
   * Which of what moved can be seen? Boats that rock in the pool behind the house, the clock in the study: every picture counted as restless because of them, was not averaged, and they
   * were drawn once more for their motion. frustum: of the picture before, px: pixels of a metre at a distance of one metre.
   */
  see(camera, frustum, px) {
    const { seen, stirs, moved, changed } = this, c = camera.position; seen.length = 0; stirs.length = 0; this.stirring = false;
    for (let i = 0; i < moved.length; i++) {
      const e = moved[i], r = e.mesh.hsRec, s = this.sphere(e), d = Math.max(s.center.distanceTo(c) - s.radius, 0.05), a = e.mesh.matrixWorld.elements, b = e.prevMatrix.elements;
      const way = Math.abs(a[12] - b[12]) + Math.abs(a[13] - b[13]) + Math.abs(a[14] - b[14]) + s.radius * (Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]) + Math.abs(a[4] - b[4]) + Math.abs(a[5] - b[5]) + Math.abs(a[6] - b[6]) + Math.abs(a[8] - b[8]) + Math.abs(a[9] - b[9]) + Math.abs(a[10] - b[10])) * 0.6;
      if (way * px < 0.12 * d) continue; if (e.caster && d < 12 && s.radius > 0.008 && s.radius <= LOUD) stirs.push(e); if (d < 4) this.stirring = true;      // close by it may show in a mirror also when it is out of the picture
      if ((r && r.culled) || !frustum.intersectsSphere(s)) continue; seen.push(e); this.stirring = true;
    }
    let n = 0; for (let i = 0; i < changed.length; i++) { const e = changed[i], r = e.mesh.hsRec; if ((r && r.culled) || !frustum.intersectsSphere(this.sphere(e))) continue; changed[n++] = e; if (!e.reactive) this.stirring = true; } changed.length = n;
  }

  /** World-space bounding sphere of an entry (shared object, copy it). */
  sphere(e) {
    const o = e.mesh;
    if (o.boundingSphere !== undefined) { if (o.boundingSphere === null && o.computeBoundingSphere && (!o.isBatchedMesh || o._matricesTexture)) o.computeBoundingSphere(); if (o.boundingSphere) return _s.copy(o.boundingSphere).applyMatrix4(o.matrixWorld); }
    const g = o.geometry;
    if (!g.boundingSphere) g.computeBoundingSphere();
    return _s.copy(g.boundingSphere).applyMatrix4(o.matrixWorld);
  }

  /**
   * Screen rectangles (uv, grown by `pad`) of everything that moved or changed. Returns the count written to
   * `out` (array of Vector4), or -1 when the whole picture has to be treated as moving.
   */
  rects(camera, viewProjection, frustum, out, sun = null, pad = 0.03) {
    let n = 0;
    /** The shadow of something small that moves: it falls on the way from the thing along the light down to the floor. sun: direction to it. */
    const fall = (e) => {
      const s = this.sphere(e), r = s.radius + 0.05, h = s.center.y - Math.max(floorBelow(s.center.y + 0.05), -1), t = Math.min(Math.max(h, 0) / Math.max(sun.y, 0.12), 3), m = viewProjection.elements;
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; _a.copy(s.center); s.radius = r;
      for (let k = 0, steps = 1 + Math.min(Math.ceil(t / 0.4), 7); k <= steps; k++) {
        s.center.copy(_a).addScaledVector(sun, -t * k / steps); if (!frustum.intersectsSphere(s)) continue;
        for (let c = 0; c < 8; c++) {
          _v.set(s.center.x + (c & 1 ? r : -r), s.center.y + (c & 2 ? r : -r), s.center.z + (c & 4 ? r : -r)); if (m[3] * _v.x + m[7] * _v.y + m[11] * _v.z + m[15] < camera.near) continue;
          _v.applyMatrix4(viewProjection); x0 = Math.min(x0, _v.x); y0 = Math.min(y0, _v.y); x1 = Math.max(x1, _v.x); y1 = Math.max(y1, _v.y);
        }
      }
      return x0 === Infinity ? 0 : put(x0 * 0.5 + 0.49, y0 * 0.5 + 0.49, x1 * 0.5 + 0.51, y1 * 0.5 + 0.51);
    };
    const put = (x0, y0, x1, y1) => {
      if ((x1 - x0) * (y1 - y0) > 0.6) return -1;
      if (n < out.length) out[n++].set(x0, y0, x1, y1);
      else { const r = out[n - 1]; r.set(Math.min(r.x, x0), Math.min(r.y, y0), Math.max(r.z, x1), Math.max(r.w, y1)); }
      return 0;
    };
    const add = (e) => {
      const s = this.sphere(e);
      if (e.reactive && s.radius > 3) return 0;      // steam and drops of the whole house in one: the resolve pass looks at every point anyway
      if (!(s.radius < 1e4)) return -1;
      if (!frustum.intersectsSphere(s)) return 0;
      if (camera.position.distanceTo(s.center) < s.radius * 1.2 + camera.near) return -1;
      _box.makeEmpty();
      for (let c = 0; c < 8; c++) {
        _v.set(s.center.x + (c & 1 ? s.radius : -s.radius), s.center.y + (c & 2 ? s.radius : -s.radius), s.center.z + (c & 4 ? s.radius : -s.radius));
        const w = viewProjection.elements[3] * _v.x + viewProjection.elements[7] * _v.y + viewProjection.elements[11] * _v.z + viewProjection.elements[15];
        if (w < camera.near) return -1;
        _v.applyMatrix4(viewProjection);
        _box.expandByPoint(_v);
      }
      return put(_box.min.x * 0.5 + 0.5 - pad, _box.min.y * 0.5 + 0.5 - pad, _box.max.x * 0.5 + 0.5 + pad, _box.max.y * 0.5 + 0.5 + pad);
    };
    for (const e of this.seen) if (add(e) < 0) return -1;
    if (sun !== null) for (const e of this.stirs) if (fall(e) < 0) return -1;
    for (const e of this.changed) if (e.visible && add(e) < 0) return -1;
    return n;
  }
}

/** Has to be looked at in every picture: it moves, changes by itself, or nobody counts its matrices. */
const warm = (e) => e.live || e.dyn || e.mesh.hsTick === undefined;
/** Cheap: only the thing itself and its parent. Changes further up are found by the regular scan. */
function shown(o) { return o.visible && !!o.parent && o.parent.visible; }       // without a parent it was taken out: the list is made again soon
function store(prev, k, el) {
  prev[k] = el[0]; prev[k + 1] = el[1]; prev[k + 2] = el[2];
  prev[k + 3] = el[4]; prev[k + 4] = el[5]; prev[k + 5] = el[6];
  prev[k + 6] = el[8]; prev[k + 7] = el[9]; prev[k + 8] = el[10];
  prev[k + 9] = el[12]; prev[k + 10] = el[13]; prev[k + 11] = el[14];
}
function restore(el, prev, k) {
  el[0] = prev[k]; el[1] = prev[k + 1]; el[2] = prev[k + 2]; el[3] = 0;
  el[4] = prev[k + 3]; el[5] = prev[k + 4]; el[6] = prev[k + 5]; el[7] = 0;
  el[8] = prev[k + 6]; el[9] = prev[k + 7]; el[10] = prev[k + 8]; el[11] = 0;
  el[12] = prev[k + 9]; el[13] = prev[k + 10]; el[14] = prev[k + 11]; el[15] = 1;
}

/** Goes up when the shape of a mesh changes without its matrix changing. */
function version(e) {
  const o = e.mesh;
  if (o.isBatchedMesh) return o._matricesTexture ? o._matricesTexture.version : 0;
  const p = o.geometry.attributes && o.geometry.attributes.position;
  let s = p ? (p.isInterleavedBufferAttribute ? p.data.version : p.version) : 0;
  if (o.isInstancedMesh) s += o.instanceMatrix.version * 1031 + o.count * 7;
  return s;
}
/** Nothing in it glows and nobody paints on its picture: it did change because its picture got sharper while one came nearer. 1300 of 1500 were asked in every picture for ever because of that (27 Dec). Looked at once in STEADY pictures. */
function steady(p) { const { emissive: e, emissiveMap, map } = p.m; p.since += STEADY; return !emissiveMap && !(e && e.r + e.g + e.b > 0) && !(map && (map.isCanvasTexture || map.isVideoTexture)); }
/** p.now changes with the picture on a screen and with the glow of a lamp. True when it did. The number stays in the object, handing it out would make a new one per material. */
function repaint(p) {
  const m = p.m; let s = 0;
  if (m.map && !m.map.isRenderTargetTexture) s += m.map.version * 65537;
  if (m.emissiveMap && m.emissiveMap !== m.map) s += m.emissiveMap.version * 65539;
  if (m.emissive && m.emissiveIntensity) s += m.emissiveIntensity * (m.emissive.r + m.emissive.g + m.emissive.b) * 0.1307;
  if (s === p.now) return false;
  if (p.now === p.now) p.live = true; p.now = s; return true;      // it did change: from now on every picture asks
}
