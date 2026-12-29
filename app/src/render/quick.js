// No picture ever waits for a shader. three.js draws a thing with the shader of its material, and when the driver has not finished that one the page stands still until it has: 1 to 5
// seconds each, 60 to 100 of them. Here every draw of a pass is looked at first (renderer.renderBufferDirect):
//   the long shader is ready               it is used, nothing changes
//   it is not, and the thing is solid      one short shader for all materials takes its place (quickglsl.js): the same light and pictures, no dust, no threads
//   the thing is glass, water, a print     two short shaders for all of them (panes, on every level but the stills). Until those are there it is left out: hardly to be seen
//   other things one sees through          left out until their own shader is there
// The long ones are ordered here too, a few at a time, what is in the picture most often first. So the house opens with ten small shaders.
// Low keeps the short one for everything solid, medium for all but brushed metal and screens (config.js, short). What stands far away (world/distant.js) has no other.
// Stills (converge) wait for the long ones of what they show. '?no=quick' leaves all of this out.
import * as THREE from 'three';
import { QUICK_VERTEX, QUICK_FRAGMENT, DEPTH_VERTEX, DEPTH_FRAGMENT, PANE_FRAGMENT, PRINT_FRAGMENT, LAMPS } from './quickglsl.js';
import { proxyOf } from './shadows.js';
import { share } from '../world/uniforms.js';

const ATONCE = 2, PAUSE = 3, PORTION = 2;         // long shaders the driver has in hand at the same time (the rest of the processor belongs to the picture); pictures between two orders, because writing one text costs 2 to 5 ms; ms of work per picture
const MOST = 60, SMALL = 0.07;                     // draws that the depth may cost before the picture; radius by distance below which a single thing does not hide enough to be worth one
/** Radius of the largest thing in a batch. One that does not tell (world/distant.js) counts as large. */
const largest = (o) => { const { recs } = o; if (!recs || recs.length === 0) return Infinity; if (o.hlLargest === undefined || o.hlMembers !== recs.length) { let m = 0; for (const r of recs) if (r && r.radius > m) m = r.radius; o.hlLargest = m; o.hlMembers = recs.length; } return o.hlLargest; };
const DARK = new THREE.Vector3();
const KINDS = 4;                       // mesh, batch, batch with a table of colours, instances. 4: with bones or shapes to blend, only the long shader can do that
const kindOf = (o) => (o.isBatchedMesh ? (o._colorsTexture ? 2 : 1) : o.isInstancedMesh ? (o.instanceColor || o.morphTexture ? 4 : 3) : o.isSkinnedMesh || o.geometry.morphAttributes?.position ? 4 : 0);
/** One program for mesh, batch and batch with colours (quickglsl.js, qKind): what it reads and the thing does not have is empty. Every place for a picture needs one of its own kind, or WebGL refuses the draw. */
const dot = (data, format, type) => { const t = new THREE.DataTexture(data, 1, 1, format, type); t.needsUpdate = true; return { value: t }; };
const HOLE = { batchingTexture: dot(new Float32Array([1, 0, 0, 0]), THREE.RGBAFormat, THREE.FloatType), batchingIdTexture: dot(new Uint32Array(1), THREE.RedIntegerFormat, THREE.UnsignedIntType), batchingColorTexture: dot(new Float32Array([1, 1, 1, 1]), THREE.RGBAFormat, THREE.FloatType) };
const EMPTY = [HOLE, { batchingColorTexture: HOLE.batchingColorTexture }, null, null];
/** What three.js has noted for a batch with colours, as it would be for a thing of kind k: it compares these two with the thing at every draw. */
const as = (p, k) => (k === 2 || k === 3 ? p : { ...p, batchingColor: false, batching: k === 1 });
/** Materials with the same signature have the same shader (nearly always: it only decides who is asked for first). */
const signature = (m, k) => `${k}|${m.type}|${m.defines ? Object.keys(m.defines).join() : m.name}|${m.side}|${m.alphaTest > 0}|${m.clearcoat > 0}|${m.sheen > 0}|${m.emissiveMap ? 1 : 0}|${m.normalMap?.format}|${m.transparent}`;
const SOLID = new Set(['standard', 'fabric', 'foliage', 'emissive', 'screen', 'mirror']), SHEER = { glass: 'pane', water: 'pane', decal: 'print' };

/**
 * What is known about one material: ready[k] = its long shader for things of kind k can be used, short[k] = the short one with the numbers of this material, wants[k] = a thing that waits for the long one.
 * from: the material whose numbers count. For a mirror that is the one of the world, mirrors.js has put another in its place.
 */
class Card {
  constructor(m) {
    this.m = m; this.from = m.userData.standIn ?? m; this.info = this.from.userData.hs?.def ? this.from.userData.hs : null; this.version = m.version;
    this.ready = [false, false, false, false, false]; this.short = [null, null, null, null]; this.wants = [null, null, null, null, null]; this.sig = ['', '', '', '', '']; this.hits = 0; const i = this.info;
    this.solid = this.able(); this.sheer = this.veil();
    /** 0: the short shader shows it as well (since 27 Dec 24:00 also brushed metal, screens and lamp shades). 2: not at all (a mirror that shows the room) */
    this.special = !this.solid ? 0 : this.from !== m ? 2 : 0; this.far = !!i?.def.far;
  }
  able() { const i = this.info; return i !== null && SOLID.has(i.type) && !this.m.transparent && this.from.userData.u !== undefined; }
  /** The short shader for what one sees through that fits, or null. A material that somebody has given a text of his own keeps it. */
  veil() { const i = this.info, { m } = this; return i !== null && this.from === m && m.transparent === true && !(m.alphaTest > 0) && !i.def.far && !m.vertexColors && m.userData.u !== undefined ? SHEER[i.type] ?? null : null; }
  /** The material says needsUpdate: another shader or, mostly, the same one again. Solid things wait for the answer with the short one, one picture long. For glass three.js looks by itself, as ever. */
  renew() { this.version = this.m.version; this.solid = this.able(); const s = this.veil(); if (s !== this.sheer) { this.sheer = s; this.short.fill(null); } if (this.solid) for (let i = 0; i < 5; i++) this.ready[i] = false; }
}

export class Quick {
  /** target(): the buffers of the main pass, lights(): list of the lamps in the scene (sceneindex.js), glass: the scene of what is seen through. */
  constructor(sys, renderer, shared, target, lights, glass) {
    Object.assign(this, { sys, renderer, shared, target, lights, glass }); this.on = true; this.there = false; this.keep = 0; this.cards = new WeakMap(); this.queue = new Set(); this.wait = 0; this.last = null; this.skipped = 0; this.stood = 0; this.built = 0; this.masters = new Map();
    this.open = new Map(); this.known = new WeakSet(); this.solids = false; this.strays = 0; this.stray = null; this.texts = new Set();      // program -> the materials that wait for it, programs that can be used, signatures that have one
    this.panes = false; this.sheets = new Map();          // the short shaders for what one sees through, made when the first thing of a kind is met
    this.depths = null; this.fresh = false; this.depth = true; this.laid = 0; this.small = SMALL; this.calm = 0; this.stamp = 0;          // see lay(). fresh: nothing of this picture has been drawn yet, laid: draws of the last time, stamp: which time it was
    const vec = () => ({ value: Array.from({ length: LAMPS }, () => new THREE.Vector4()) });
    this.lamps = share({ qLampP: vec(), qLampC: vec(), qLampD: vec() });
    this.tiny = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, count: 3 });
    this.install(); this.first = this.prepare().then((ms) => { this.there = true; if (typeof document !== 'undefined') setTimeout(() => { try { this.rest(); } catch (e) { this.sys.report?.('render.quick', e); } }, 6000); return ms; });
  }

  // ---------------------------------------------------------------- the short shader
  raw(cut, far) {
    const m = new THREE.ShaderMaterial({ name: far ? 'short, far' : 'short', vertexShader: QUICK_VERTEX, fragmentShader: QUICK_FRAGMENT, defines: { ...(cut ? { Q_CUT: '' } : null), ...(far ? { Q_FAR: '' } : null) } });
    m.userData.renderInternal = m.userData.hlOutputs = true; return m;
  }
  /** Orders the four kinds of it (with holes or not, far or near). The entry that three.js makes for each is copied for all materials afterwards, so that none of them has to be looked up (0.2 ms each, 800 of them). */
  prepare() {
    const r = this.renderer, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); g.setIndex([0, 1, 2]);
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(9), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(6), 2));      // three.js counts them into the name of a program: without them the first thing drawn did not find it and stood still for a second one
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(), batch = (paint) => { const b = new THREE.BatchedMesh(1, 3, 3); b.addInstance(b.addGeometry(g)); if (paint) b.setColorAt(0, new THREE.Vector4(1, 1, 1, 1)); return b; };
    const samples = [new THREE.Mesh(g), batch(false), batch(true), new THREE.InstancedMesh(g, null, 1)], list = [];
    /** Orders one program, and notes the version as seen: at the first draw three.js would look it up again under another name (number of lamps, side) and stand still for a second one. */
    this.compile = (m, k) => { const old = r.getRenderTarget(); samples[k].material = m; scene.children = [samples[k]]; r.setRenderTarget(this.tiny); try { r.compile(scene, cam); } finally { r.setRenderTarget(old); scene.children = []; } const p = r.properties.get(m); p.__version = m.version; return p; };
    for (const far of [0, 1]) for (const cut of [0, 1]) { const m = this.raw(cut, far), p = this.compile(m, 2); list.push(p.currentProgram); for (const k of far ? [2] : [0, 1, 2]) this.masters.set(`${k}${cut}${far}`, { m, p: as(p, k) }); }
    const depth = (k) => { const m = new THREE.ShaderMaterial({ name: 'depth first', vertexShader: DEPTH_VERTEX, fragmentShader: DEPTH_FRAGMENT, colorWrite: false, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 4, uniforms: { qKind: { value: k }, ...EMPTY[k] } }); m.userData.renderInternal = m.userData.hlOutputs = true; return m; };
    this.depths = [depth(0), depth(1), depth(2), null]; const d = this.compile(this.depths[2], 2); list.push(d.currentProgram);
    for (const k of [0, 1]) { const m = this.depths[k]; Object.assign(r.properties.get(m), as(d, k), { uniforms: m.uniforms, uniformsList: null, programs: new Map(d.programs), programVariants: new Map(), __version: m.version }); }
    // instances (cords, crumbs, slivers) are rare: ordered when the first one is met, or some seconds after everything else
    this.master = (k, cut, far) => { const key = `${k}${cut}${far}`; let s = this.masters.get(key); if (!s) { const m = this.raw(cut, far); this.masters.set(key, (s = { m, p: this.compile(m, k) })); } return s; };
    this.rest = () => { this.master(3, 0, 0); this.master(3, 1, 0); const m = depth(3); this.compile(m, 3); this.depths[3] = m; };
    return this.until(list);
  }
  /** A short shader for what one sees through: name 'pane' or 'print', k = kind of thing. Ordered when the first such thing is met, used as soon as it is there. */
  sheet(name, k) {
    const key = name + k; let s = this.sheets.get(key); if (s) return s; if (k < 2) { const all = this.sheet(name, 2); s = { m: all.m, p: as(all.p, k), ready: false }; } else { const m = this.veil(name); s = { m, p: this.compile(m, k), ready: false }; } this.sheets.set(key, s); return s;
  }
  veil(name) { const m = new THREE.ShaderMaterial({ name: `short, ${name}`, vertexShader: QUICK_VERTEX, fragmentShader: name === 'pane' ? PANE_FRAGMENT : PRINT_FRAGMENT, transparent: true, depthWrite: false }); m.userData.renderInternal = m.userData.hlOutputs = true; return m; }
  /** Resolves when all of these programs can be used, or after a time. */
  until(list, longest = 180000) {
    const t0 = performance.now(); return new Promise((ok) => { const look = () => { if (list.every((p) => !p || p.isReady()) || performance.now() - t0 > longest) ok(performance.now() - t0); else setTimeout(look, 25); }; look(); });
  }
  /** Everything that has been ordered so far: the passes of the picture, the sky, the short shaders. For the end of the loading picture. */
  settled(longest) { return this.until([...(this.renderer.info.programs ?? [])].filter((p) => p.isReady && !this.open.has(p)), longest); }

  /** The short shader with the numbers of this material. */
  make(card, k) {
    const { info } = card, m = card.from, far = info.def.far ? 1 : 0, cut = m.alphaTest > 0 ? 1 : 0, sheer = card.sheer, master = sheer ? this.sheet(sheer, k) : this.master(k, cut, far), u = m.userData.u, none = this.sys.lights?.open?.probes ?? {};
    const q = sheer ? this.veil(sheer) : this.raw(cut, far), U = {
      qPane: { value: new THREE.Vector4(info.type === 'water' ? 2 : info.type === 'glass' && !info.thin ? 1 : 0, info.type === 'water' ? 0.02 : 0.04, 1, 0) }, hlSceneTex: { value: null }, uHeld: { value: 1 }, uOut: { value: new THREE.Vector2(1, 0) }, uIndoors: { value: 0 }, hlGlow: { value: DARK }, ...this.shared, ...this.lamps, ...none, ...u, qUv: { value: null }, qMap: { value: null }, qNrm: { value: null }, qOrm: { value: null }, qEmi: { value: null },
      qTint: { value: new THREE.Vector4() }, qGlow: { value: new THREE.Vector4() }, qMore: { value: new THREE.Vector4() }, qPlace: { value: new THREE.Vector4() }, qKin: { value: info.flock ? 1 : 0 }, qBrush: { value: info.aniso ?? 0 }, qGate: { value: info.mode === 'lm' && info.light?.gate ? 1 : 0 },
      qKeep: { value: new THREE.Vector2(info.aniso > 0 || info.type === 'screen' ? 1 : 0, info.type === 'screen' && !info.def.emit ? 1 : 0) }, qKind: { value: k }, ...EMPTY[k],
    };
    if (!m.map || m.map === this.sys.world.textures.white) U.hlGlow = { value: DARK };      // the bulb behind a shade is placed by its picture
    q.uniforms = U; q.forceSinglePass = true;
    // the entry of the sample, with the numbers of this one. The version is noted as seen, so three.js has nothing to look up
    Object.assign(this.renderer.properties.get(q), master.p, { uniforms: U, uniformsList: null, programs: new Map(master.p.programs), programVariants: new Map(), receiveShadow: undefined, __version: q.version });
    return (card.short[k] = q);
  }
  /** Brings the numbers up to date: pictures get sharp, lamps are switched on, screens change. */
  dress(card, q) {
    const { info } = card, m = card.from, U = q.uniforms, u = m.userData.u, c = m.color, W = this.sys.world.textures, i = info.def.ior;
    U.qMap.value = m.map; U.qNrm.value = m.normalMap; U.qOrm.value = m.roughnessMap;
    const t = m.map && m.map !== W.white ? m.map : m.normalMap && m.normalMap !== W.flat ? m.normalMap : m.roughnessMap ?? m.map; if (t) { if (t.matrixAutoUpdate) t.updateMatrix(); U.qUv.value = t.matrix; }
    U.qTint.value.set(c.r, c.g, c.b, m.metalness);
    const e = m.emissive, s = m.emissiveIntensity, pic = m.emissiveMap; U.qGlow.value.set(e.r * s, e.g * s, e.b * s, pic ? 1 : 0); U.qEmi.value = pic ?? W.white;
    U.qMore.value.set(m.normalScale.x, m.clearcoat ?? 0, m.clearcoatRoughness ?? 0, info.type === 'foliage' ? u.uHsLeaf?.value ?? 0.3 : info.cloth);
    U.qPlace.value.set(info.mode === 'lm' ? 0 : info.mode === 'env' ? 2 : 1, info.mode === 'lm' ? 1 : 0, m.alphaTest, i ? ((i - 1) / (i + 1)) ** 2 : 0.04);
    q.side = m.side; q.polygonOffset = m.polygonOffset; q.polygonOffsetFactor = m.polygonOffsetFactor; q.polygonOffsetUnits = m.polygonOffsetUnits; q.depthWrite = m.depthWrite; q.visible = m.visible; q.colorWrite = m.colorWrite;
    if (card.sheer !== null) { U.qPane.value.z = m.opacity; q.depthTest = m.depthTest; q.blending = m.blending; q.blendEquation = m.blendEquation; q.blendSrc = m.blendSrc; q.blendDst = m.blendDst; q.blendSrcAlpha = m.blendSrcAlpha; q.blendDstAlpha = m.blendDstAlpha; q.blendEquationAlpha = m.blendEquationAlpha; q.premultipliedAlpha = m.premultipliedAlpha; }
  }

  /**
   * Only the depth of what the short shader is going to draw, right before the picture: 32 draws without a picture or a number, about 1.1 ms on the card. After that a point is shaded once and not for every
   * thing that lies behind another one, and shading is what the opaque pass costs. It lies a little behind the real surface (polygonOffset), so the picture itself always passes. Left out: what has holes, what is
   * pushed back, what a long shader draws (it may move its corners), and what is small. Only a few large things instead of all of it bring nothing (measured 27 Dec: 28.6, 28.6 and 23.7 ms).
   */
  lay(draw, camera, scene) {
    const r = this.renderer, list = r.renderLists.get(scene, 0).opaque, eye = camera.position; let n = 0; this.stamp++;
    for (let i = 0; i < list.length; i++) {
      const it = list[i], o = it.object, m = it.material; if (m.transparent || m.alphaTest > 0 || (m.polygonOffset && (m.polygonOffsetFactor > 0 || m.polygonOffsetUnits > 0)) || (m.userData.renderInternal === true && m.userData.standIn === undefined)) continue;
      const card = m.hsCard ?? this.card(m), k = kindOf(o), rec = o.hsRec; if (!card.solid || k >= KINDS || (card.far ? this.sys.shot : this.keep <= card.special) || (o.isBatchedMesh ? this.small > SMALL && largest(o) < this.small * 5 : rec && rec.radius < this.small * rec.center.distanceTo(eye))) continue;
      const p = this.depths[k]; if (p === null) continue; p.side = m.side; if (o.isBatchedMesh && o.hlOnce === undefined) this.once(o); o.onBeforeRender(r, scene, camera, it.geometry, m, it.group); o.modelViewMatrix.multiplyMatrices(camera.matrixWorldInverse, o.matrixWorld); draw(camera, scene, it.geometry, p, o, it.group); n++; if (o.isBatchedMesh) o.hlOnce = this.stamp;
    }
    // right after a room has come in nothing is put together yet: 110 single things were laid (27 Dec), nearly as many draws again as the picture itself, most of them batches of small things. Then only the larger ones
    this.laid = n; if (n > MOST) { this.small = Math.min(this.small * 1.15, 0.5); this.calm = 0; } else if (this.small > SMALL && ++this.calm > 90 && n < MOST * 0.75) this.small = Math.max(this.small / 1.05, SMALL);      // and only after a while more of them again
  }
  /** A batch looks through its members for what is seen (up to 1.5 ms for all of them on the full machine). It has just done so for the depth: in the picture right after it that answer counts. Stand-ins and other cameras ask as ever. */
  once(o) {
    const self = this, ask = o.onBeforeRender; o.hlOnce = -1;
    o.onBeforeRender = function (r, scene, camera, geometry, material, group) { if (this === o && self.solids && o.hlOnce === self.stamp && scene === self.sys.scene && camera === self.sys.camera) return; ask.call(this, r, scene, camera, geometry, material, group); };
  }

  // ---------------------------------------------------------------- every draw
  card(m) { let c = this.cards.get(m); if (c === undefined) { this.meet?.(m); this.cards.set(m, (c = new Card(m))); m.hsCard = c; } return c; }
  /** Is the long shader there? If not it is noted that somebody wants it. */
  long(card, k, o) {
    if (card.ready[k]) return true; card.hits++; if (card.wants[k] === null) { card.wants[k] = o; card.sig[k] = signature(card.m, k); this.queue.add(card); } return false;
  }
  install() {
    // straight: what draws beside three.js (straight.js) or null. three: the way of three.js. paint: who draws what has the short shader, one of the two
    const self = this, r = this.renderer, three = r.renderBufferDirect; this.straight = null; this.paint = this.three = three;
    const draw = (camera, scene, geometry, material, object, group) => { if (self.straight !== null) self.straight.leave(); three.call(r, camera, scene, geometry, material, object, group); };
    r.renderBufferDirect = function (camera, scene, geometry, material, object, group) {
      if (self.fresh && self.solids && scene === self.sys.scene) { self.fresh = false; self.stamp++; if (self.depth && self.there && self.on) self.lay(self.paint, camera, scene); }
      // The pass for everything solid fills three pictures, what is seen through writes one: WebGL refuses such a draw (GL_INVALID_OPERATION, missing fragment shader outputs). index.js hides
      // what it knows to be transparent, but a thing that is given another glass (picked up: other light) stands in its list up to 32 pictures later. The pass for glass draws it anyway
      if (self.solids && material.transparent === true && scene === self.sys.scene) { self.strays++; self.stray?.(object); return undefined; }
      // passes of their own (sun shadows, velocity) have small shaders and scenes of their own
      if (!self.on || (material.userData.renderInternal === true && material.userData.standIn === undefined) || (scene !== self.sys.scene && scene !== self.glass)) return draw(camera, scene, geometry, material, object, group);
      const card = material.hsCard ?? self.card(material), k = kindOf(object); if (card.version !== material.version) card.renew();
      if (card.solid && k < KINDS) {
        if (self.keep <= card.special && (!card.far || self.sys.shot) && self.long(card, k, object)) return draw(camera, scene, geometry, material, object, group);
        if (!self.there) { self.skipped++; return undefined; }
        if (k === 3 && !self.master(3, material.alphaTest > 0 ? 1 : 0, 0).p.currentProgram.isReady()) { self.skipped++; return undefined; }
        const q = card.short[k] ?? self.make(card, k); if (self.last !== q) { self.last = q; if (self.straight === null || !self.straight.knows(q)) self.dress(card, q); } self.stood++; return self.paint(camera, scene, geometry, q, object, group);
      }
      if (card.sheer !== null && self.panes && k < KINDS && self.keep > 0) {
        if (!self.there) { self.skipped++; return undefined; } const s = self.sheet(card.sheer, k); if (!s.ready && !(s.ready = s.p.currentProgram?.isReady() ?? false)) { self.skipped++; return undefined; }
        const q = card.short[k] ?? self.make(card, k); if (self.last !== q) { self.last = q; if (self.straight === null || !self.straight.knows(q)) self.dress(card, q); } self.stood++; return self.paint(camera, scene, geometry, q, object, group);
      }
      if (self.long(card, k, object)) return draw(camera, scene, geometry, material, object, group); self.skipped++; return undefined;
    };
  }
  /**
   * keep: 0 the short shader only until the long one is there (ultra, stills on high), 1 for good where it shows the same (medium, high), 2 for everything solid (low). ?short=0 in the address asks for the long ones.
   * Why high does not wait for them any more: ANGLE builds a shader for its first output only, beside the picture. Ours write three (the picture, light that corners hide, direction), so Direct3D builds each of them
   * once more at its first use, in the thread that shows the picture: 1.4 to 4.5 s each, 36 of them, at every start (trace of 26 Dec 13:50).
   */
  configure(q) { const own = this.sys.params?.get?.('short'); this.keep = own != null && own !== '' ? +own : (this.sys.shot ? q.shortStill : undefined) ?? q.short ?? 0; }
  /** Order of drawing: number of the shader (sceneindex.js). 1 = the short one. */
  number(m) { const c = m.hsCard; return c === undefined || (c.solid && (this.keep > c.special || !c.ready.includes(true))) ? 1 : (this.renderer.properties.get(m).currentProgram?.id ?? 0) + 10; }

  // ---------------------------------------------------------------- the long ones
  /** Before the passes of a picture. at: how many shaders the driver may have in hand. */
  step(at = ATONCE) {
    this.last = null; this.skipped = 0; this.stood = 0; this.straight?.next(); this.shine(); if (!this.on || (!this.open.size && !this.queue.size)) return; const t0 = performance.now();
    for (const [program, waiting] of this.open) {
      if (!program.isReady()) continue; this.open.delete(program); this.known.add(program); for (const [card, k, version] of waiting) this.put(card, k, version, program);
      if (at <= ATONCE) break;                     // the first use of a shader costs a moment: one per picture
    }
    if (!this.queue.size) return; this.wait--;
    // what is missing comes before what only looks a little simpler, then what is drawn most often. What has the same shader is asked for together
    const sum = new Map(), all = [...this.queue]; let seen = 0; for (const c of all) { const s = c.sig[c.wants.findIndex((x) => x !== null)] ?? ''; c.at = s; seen += c.hits; sum.set(s, (sum.get(s) ?? 0) + c.hits + (c.hits > 0 ? (c.solid ? 0 : 1e6) + (c.special ? 1e3 : 0) : 0)); c.hits = 0; }
    all.sort((a, b) => sum.get(b.at) - sum.get(a.at));
    for (const c of all) {
      const old = this.texts.has(c.at), idle = sum.get(c.at) === 0;
      if (!old && (this.wait > 0 || this.open.size >= (idle ? Math.min(at, 1) : at) || (idle && seen > 0))) continue;
      this.queue.delete(c); for (let k = 0; k < 5; k++) if (c.wants[k] !== null) { const o = c.wants[k]; c.wants[k] = null; this.order(c, k, o); }
      if (!old) this.wait = at > ATONCE ? 0 : PAUSE; if (performance.now() - t0 > PORTION) break;
    }
  }
  /** Asks for the long shader of a material. It is there at once when another material has the same. */
  order(card, k, o) {
    const { sys, renderer } = this, { m } = card, scene = sys.scene, all = scene.children, old = renderer.getRenderTarget(); if (o.isBatchedMesh && !o._matricesTexture) return;
    try {
      scene.children = all.filter((x) => x.isLight && x.visible); renderer.setRenderTarget(this.target()); renderer.compile(proxyOf(o, m), sys.camera, scene);
      const program = renderer.properties.get(m).currentProgram; card.version = m.version; this.texts.add(card.sig[k]); if (!program) return;
      if (this.known.has(program)) this.put(card, k, m.version, program); else { let w = this.open.get(program); if (!w) { this.open.set(program, (w = [])); this.built++; } w.push([card, k, m.version]); }
    } catch (e) { sys.report?.('render.quick', e); } finally { scene.children = all; renderer.setRenderTarget(old); }
  }
  put(card, k, version, program) { if (card.version !== version || card.m.version !== version) return; card.ready[k] = true; card.m.hsProg = program.id + 10; }
  /** Until everything that render() shows has its long shader (stills). */
  async complete(render, longest = 170000) {
    if (!this.on) return; const t0 = performance.now(), gl = this.renderer.getContext(), since = new Map(); let calm = 0;
    while (calm < 2) {
      // some are finished and the driver never says so: a still waited the whole 170 s for one of them (28 Dec, k_glass_dark). Asked for its result it is there after 3 s
      for (const p of this.open.keys()) { const now = performance.now(), from = since.get(p); if (from === undefined) since.set(p, now); else if (now - from > 6000) { gl.getProgramParameter(p.program, gl.LINK_STATUS); since.set(p, now); break; } }
      render(); const missing = this.open.size + [...this.queue].filter((c) => c.hits > 0).length; calm = missing ? 0 : calm + 1;
      if (performance.now() - t0 > longest) { console.warn(`[render] ${missing} shaders are still being built, their things are shown with the short one`); return; }
      for (let i = 0; i < 4 && missing; i++) { this.step(10); await new Promise((ok) => { setTimeout(ok, 25); }); }
    }
  }

  /** The small lamps as numbers for the short shader, those that shine only. */
  shine() {
    const { qLampP: P, qLampC: C, qLampD: D } = this.lamps; let n = 0;
    for (const l of this.lights()) {
      if (!(l.intensity > 0) || !(l.isPointLight || l.isSpotLight) || n >= LAMPS) continue; const e = l.matrixWorld.elements, p = P.value[n], c = C.value[n], i = l.intensity;
      p.set(e[12], e[13], e[14], l.distance || 30); c.set(l.color.r * i, l.color.g * i, l.color.b * i, -2);
      if (l.isSpotLight) { c.w = Math.cos(l.angle); const t = l.target.matrixWorld.elements, x = t[12] - e[12], y = t[13] - e[13], z = t[14] - e[14], s = 1 / (Math.hypot(x, y, z) || 1); D.value[n].set(x * s, y * s, z * s, Math.cos(l.angle * (1 - l.penumbra))); }
      n++;
    }
    for (; n < LAMPS; n++) P.value[n].w = 0;
  }
  stats() { return { waiting: this.queue.size, inHand: this.open.size, built: this.built, stood: this.stood, skipped: this.skipped }; }
}
