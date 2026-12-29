// Shaders that can come later. A part of the material shaders that takes the driver long to build and that nobody misses in the first minute (dust and scratches,
// wear.js: more than half of the building time of a shader) is left out at the start. While somebody walks around, the full shaders are built beside the running
// picture, a few at a time on the threads of the driver, and all materials change over in one picture when the last one is there.
import * as THREE from 'three';
import { proxyOf } from './shadows.js';
import { apartOf, packed } from './onepicture.js';
import { isMissing } from '../core/stubs.js';

const TOGETHER = [16, 4];                 // small shaders that are used for the first time in one go, a large one goes alone: before the change to the engine and after it. Every go waits for the card once, 60 to 1200 ms while it is busy: four at a time, 13 shaders held up the change for 1.0 to 2.6 s (28 Dec 10:42)
const ASK = 5;                            // ms of questions to them in one piece
const PATIENCE = 12000;                  // ms a finished shader waits for its first use before it counts as ready without it
const SLOW = 1500, FEW = 2;              // ms after which a shader is seen unfinished, and how many of them there may be: more, and the driver builds them anew (first visit), it has none of them kept. SEEN unfinished: the time until its answer alone is long as well when only the page stood still
const QUICK = 250, GIVEUP = [1000, 3000]; // ms: a mark that comes back later than this says that the card process is busy; how long to try for a quick one, before the change to the engine and after it
const PORTION = 3, ATONCE = 3;           // ms of work per picture; shaders the driver has in hand at the same time: the rest of the processor belongs to the picture
const kind = (o) => (o.isBatchedMesh ? 1 : o.isInstancedMesh ? 2 : o.isSkinnedMesh ? 4 : 8);
const next = () => new Promise((ok) => { let done = false; const go = () => { if (!done) { done = true; ok(); } }; if (typeof requestAnimationFrame === 'function') requestAnimationFrame(go); setTimeout(go, 100); });

export class LaterShaders {
  /** entries(): list of {mesh} of the scene (sceneindex.js), target(): the buffers of the main pass, redo(m): the defines of a material anew, without building. */
  constructor(sys, renderer, entries, target, redo) { Object.assign(this, { sys, renderer, entries, target, redo }); this.busy = false; this.built = 0; this.ahead = new Ahead(sys, renderer); }

  /** Materials in the scene with a mesh each that shows them, what is in view first. single: also those that only draw things which lie in a batch. */
  list(single) {
    const seen = new Set(), out = [];
    for (const { mesh } of this.entries()) {
      const rec = mesh.hsRec, lies = !!rec?.batched; if (!mesh.parent || lies !== single) continue;
      for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) { const k = `${m?.id}|${kind(mesh)}`; if (!m?.isMeshStandardMaterial || !m.userData.hs || seen.has(k)) continue; seen.add(k); out.push({ mesh, m, late: (mesh.isBatchedMesh ? mesh.culled : rec?.culled) ? 1 : 0 }); }
    }
    return out.sort((a, b) => a.late - b.late);
  }

  /** Builds the shader a material has after on(), and leaves the material as it was. Returns what three.js keeps for it, to be put in place later. */
  build(mesh, m, on, off) {
    const { sys, renderer } = this, scene = sys.scene, p = renderer.properties.get(m); if (mesh.isBatchedMesh && !mesh._matricesTexture) return null;
    const keep = { ...p }, all = scene.children, lights = all.filter((o) => o.isLight && o.visible), old = renderer.getRenderTarget(); let made = null;
    try {
      on(); this.redo(m); scene.children = lights; renderer.setRenderTarget(this.target()); renderer.compile(proxyOf(mesh, m), sys.camera, scene);
      made = { m, version: m.version, program: p.currentProgram, uniforms: p.uniforms, lights: p.lightsStateVersion }; this.built++;
    } finally { scene.children = all; renderer.setRenderTarget(old); off(); this.redo(m); Object.assign(p, keep); if (!keep.currentProgram) { p.currentProgram = undefined; m.needsUpdate = true; } }
    return made;
  }

  /**
   * on(), off(): switch the part on and off in the texts of the shaders. all(): defines of all materials anew after on().
   * Resolves true when everything has changed over.
   */
  async run(on, off, all, stop = () => false) {
    if (this.busy) return false; this.busy = true; const ready = new Map(), open = new Set();
    try {
      const room = async (n) => { for (;;) { for (const x of open) if (!x.program?.isReady || x.program.isReady()) open.delete(x); if (open.size <= n) return; await next(); } };
      // rooms that arrive meanwhile are found in the next round
      for (let round = 0; round < 6; round++) {
        let fresh = 0, t = performance.now();
        for (const { mesh, m } of this.list(false)) {
          const k = `${m.id}|${kind(mesh)}`; if (ready.has(k)) continue; if (stop()) return false; if (!mesh.parent) continue;
          const made = this.build(mesh, m, on, off); fresh++; ready.set(k, made); if (made?.program) open.add(made);
          if (open.size >= ATONCE) await room(ATONCE - 1); if (performance.now() - t > PORTION) { await next(); t = performance.now(); }
        }
        await room(0); if (!fresh && !this.sys.world?.work?.waiting) break; await next();
      }
      if (stop()) return false; on(); all();
      for (const x of ready.values()) if (x) this.put(x);
      const done = new Set([...ready.values()].filter(Boolean).map((x) => x.m)); this.sys.world.materials.each((m) => { if (!done.has(m)) m.needsUpdate = true; });
      this.busy = false; this.singles(); return true;
    } catch (e) { this.sys.report?.('render.later', e); return false; } finally { this.busy = false; }
  }

  /** The same for one material that is given another text: change() puts it in place and returns what takes it back. */
  async text(mesh, m, change) {
    try {
      let back = null; const x = this.build(mesh, m, () => { back = change(); }, () => back?.()); if (!x?.program) { change(); m.needsUpdate = true; return true; }
      while (x.program.isReady && !x.program.isReady()) await next(); change(); this.put(x); return true;
    } catch (e) { this.sys.report?.('render.later', e); return false; }
  }

  /** Directly to the new shader: asking three.js for it would cost a millisecond per material, all in one picture. */
  put(x) {
    const p = this.renderer.properties.get(x.m); if (x.m.version !== x.version || !p.programs) { x.m.needsUpdate = true; return; }
    p.currentProgram = x.program; p.uniforms = x.uniforms; p.uniformsList = null; p.lightsStateVersion = x.lights;
  }

  /** Things that lie in a batch need a shader of their own when somebody picks them up: built one after the other afterwards. */
  async singles() {
    const { sys } = this; let t = performance.now();
    try { for (const { mesh, m } of this.list(true)) { if (!mesh.parent) continue; const x = this.build(mesh, m, () => {}, () => {}); while (x?.program?.isReady && !x.program.isReady()) await next(); if (performance.now() - t > PORTION) { await next(); t = performance.now(); } } } catch (e) { sys.report?.('render.later', e); }
  }
}

/**
 * The small shaders of shadows, movement and hidden things. three.js makes such a one at the first draw that needs it and asks for it in the same breath: the page then stands still until the driver has it, a dozen times
 * in the first pictures. Here each is ordered right after the start with a sample of every kind of thing (mesh, batch, batch with colours, instances), beside everything else, and nobody asks for it. The samples have what
 * the real things have (directions, uv), and those that are drawn into the house itself are ordered with its lamps: three.js counts all of that into the name of a shader. '?no=ahead' leaves it out, and the waiting for the first use with it. '?no=behind' leaves out what is ordered beside the small house (behind).
 */
let names = null;
/** Numbers of WebGL -> their names, for the kinds of samplers. */
const NAMES = (gl) => (names ??= new Map(Object.getOwnPropertyNames(WebGL2RenderingContext).filter((k) => /SAMPLER/.test(k)).map((k) => [gl[k], k])));
const ASIDE = new Set(['atmosphere', 'reflections', 'gtao', 'wear specks']);      // passes that are ordered early, but that the first picture can do without
export class Ahead {
  constructor(sys, renderer) {
    Object.assign(this, { sys, renderer }); this.many = !/(^|,)overlap(,|$)/.test(sys?.params?.get?.('no') ?? ''); this.list = []; this.step = 0; this.keep = []; const off = sys?.shot || /(^|,)ahead(,|$)/.test(sys?.params?.get?.('no') ?? ''); let tries = 0;
    if (off || typeof renderer?.compile !== 'function' || typeof document === 'undefined') return;
    const go = () => { const R = sys.render; if (R?.parts) R.pending ??= () => this.pending(); try { if (R?.parts && this.go(R.parts)) return; } catch (e) { sys.report?.('render.ahead', e); return; } if (++tries < 1500) setTimeout(go, this.todo?.length ? 4 : 40); }; setTimeout(go, 0); this.early = !/(^|,)behind(,|$)/.test(sys.params?.get?.('no') ?? ''); this.listen(); this.pump();
  }
  /**
   * Every program is held (see hold) from the moment it is there. And whoever orders the shader of a part of the picture himself (renderInternal: passes, stains of far things, the town) has its version counted as seen: three.js would
   * look it up once more at the first draw, by then in a scene with other lamps, find no such name and build the same text a second time INSIDE the picture (27,858 characters for the stains, at every start, 28 Dec 05:00).
   */
  listen() {
    const { renderer } = this, list = renderer.info.programs, compile = renderer.compile, me = this; if (!Array.isArray(list)) return;
    list.push = function push(...a) { for (const p of a) me.holdOne(p); return Array.prototype.push.apply(this, a); };
    renderer.compile = function (...a) { const out = compile.apply(this, a); for (const m of out ?? []) if (m?.userData?.renderInternal === true) { const e = renderer.properties.get(m); if (e.currentProgram) e.__version = m.version; } return out; };
  }
  /** One of each kind. They stay, because their shaders would be thrown away with them. */
  samples() {
    const g = new THREE.BufferGeometry(), f = (n) => new THREE.BufferAttribute(new Float32Array(3 * n), n); g.setAttribute('position', f(3)); g.setAttribute('normal', f(3)); g.setAttribute('uv', f(2)); g.setIndex([0, 1, 2]);
    const batch = (paint) => { const b = new THREE.BatchedMesh(1, 3, 3); b.addInstance(b.addGeometry(g)); if (paint) b.setColorAt(0, new THREE.Vector4(1, 1, 1, 1)); return b; };
    return [new THREE.Mesh(g), batch(false), batch(true), new THREE.InstancedMesh(g, null, 1)];
  }
  /** lamps: the lamps of the scene it is drawn in, null for a scene of its own. The version counts as seen: or three.js looks the shader up again at the first draw, under another name when a lamp has come since. */
  order(m, o, lamps = null) {
    const { renderer, sys } = this, old = renderer.getRenderTarget(), scene = lamps ? sys.scene : (this.empty ??= new THREE.Scene()), all = scene.children, was = o.material; this.tiny ??= new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType });
    try { o.material = m; scene.children = lamps ?? []; renderer.setRenderTarget(this.tiny); renderer.compile(o, sys.camera, scene); const e = renderer.properties.get(m), p = e.currentProgram; e.__version = m.version; if (p) this.list.push(p); } finally { o.material = was; scene.children = all; renderer.setRenderTarget(old); }
  }
  /** Returns true when there is nothing left to order. */
  go({ shadows, temporal, ground }) {
    const { sys } = this, S = (this.things ??= this.samples()), [mesh, plain, paint, many] = S;
    if (this.step === 0) {
      // a few ms each on a free machine, but all ten in one go were 1.3 s of a full one (28 Dec 02:52): in portions
      const { opaque } = shadows, cut = (o) => { const m = shadows.depthMaterial(); m.map = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); m.alphaTest = 0.5; this.keep.push(m); this.order(m, o); };
      this.todo ??= [() => this.order(opaque[0], mesh), () => this.order(opaque[1], plain), () => this.order(opaque[1], paint), () => this.order(opaque[2], many), () => cut(mesh), () => cut(paint), () => cut(many), () => this.order(temporal.mover, mesh), () => this.order(ground.flat, mesh)];
      for (const t = performance.now(); this.todo.length && performance.now() - t < PORTION;) this.todo.shift()(); if (!this.todo.length) this.step = 1; return false;
    }
    // what is drawn into the house itself: as soon as its lamps are there
    const lamps = sys.scene?.children.filter((x) => x.isLight && x.visible) ?? []; if (!lamps.length) return false; if (this.step === 1) { this.step = 2; this.boxes(mesh, lamps); const W = sys.render.parts.waiting; if (W?.on && typeof W.plain === 'function') this.order(W.plain(), mesh); }
    this.dust(sys.render.parts); return !!this.dusty;
  }
  /** The boxes that ask the card what is hidden (world/occlusion.js) are made in the first picture of the engine, and that one waited for their shader. An equal material has the same. */
  boxes(mesh, lamps) { const m = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide, fog: false, toneMapped: false }); m.name = 'occlusion box'; m.allowOverride = false; m.userData.renderInternal = true; this.sys.render.patchMaterial?.(m); this.keep.push(m); this.order(m, mesh, lamps); }
  /** The specks in the sun (wear.js) are drawn into the canvas itself, and nobody misses them until their two shaders can be used. */
  dust(parts) {
    const { sys, renderer } = this, M = sys.wear?.motes; if (this.dusty || typeof M?.build !== 'function' || !parts.shared || sys.quality === 'low') return; this.dusty = true; if (!M.ready) M.build(parts);
    const old = renderer.getRenderTarget(), list = M.scene.children.map((o) => o.material); renderer.setRenderTarget(null); try { renderer.compile(M.scene, sys.camera); } finally { renderer.setRenderTarget(old); } M.scene.visible = false;
    const all = list.map((m) => { const e = renderer.properties.get(m); e.__version = m.version; return e.currentProgram; }), look = () => { if (all.every((p) => !p || p.isReady())) M.scene.visible = true; else setTimeout(look, 100); }; look();
  }
  /**
   * While somebody walks in the small house nothing draws the engine, so nobody orders what only shaders of their own can show (quick.js, step): the lawn, the mirror, water, cloth and small lights were ordered one after the other
   * after the change, some 27 of them until 50 s later, and were not to be seen until then. Here they are ordered beside, and the samples of fx are made as soon as nothing else is on its way.
   * Only when the driver has them kept from another day. Built anew they were 75 to 118 s of work beside the rooms, and the rooms, which the change waits for, took 38 and 60 s instead of 10 (three first visits, 28 Dec 06:20 to 06:50).
   */
  behind() {
    const { sys } = this, F = sys.first, q = sys.render?.parts?.quick, { fx } = sys; if (!this.early || !F || F.gone || !q?.there || this.step < 2 || !sys.render.compileTarget || this.slow > FEW) return; if (q.queue.size || q.open.size) q.step(ATONCE);
    if (!this.watered && !isMissing(fx) && typeof fx.warm === 'function' && !fx.samples && !q.open.size && !q.queue.size && !this.busy) { this.watered = true; fx.warm(); }
  }
  /** How many shaders the present picture needs that the driver has not finished. 0: it can be drawn without standing still. Those that have a stand-in (quick.js) and those for later (fx, see behind) do not count. */
  pending() {
    const q = this.sys.render?.parts?.quick; let n = q && !q.there ? 1 : 0; if (this.step === 0) n++;
    this.hold(); for (const p of this.renderer.info.programs ?? []) if (!ASIDE.has(p.name) && !p.name?.startsWith('fx_') && !q?.open.has(p) && !p.isReady()) n++; return n;
  }
  /**
   * The first use of a finished shader still costs: the page asks for its list of numbers and waits until the card process has worked off everything it was given before, and the driver turns the shader into the language of the
   * card inside the first draw. All of them in the first picture of the engine were a picture of 5 s (27 Dec, full machine). So "ready" means from here on: the driver has it AND it was used once. Everybody who asks a shader
   * (quick.js, world/uniforms.js, compileAsync of three.js) gets this answer, and nobody waits for a shader any more.
   */
  hold() { for (const p of this.renderer.info.programs ?? []) if (p.hlDriver === undefined) this.holdOne(p); }
  holdOne(p) {
    if (p.hlDriver !== undefined || typeof p.isReady !== 'function') return; const ask = p.isReady, done = (this.touched ??= new WeakSet()); let since = 0; p.hlDriver = ask; p.hlBorn = performance.now();
    p.isReady = () => { if (done.has(p)) return true; if (!ask.call(p)) return false; const t = performance.now(); since ||= t; return t - since > PATIENCE; };
  }
  /**
   * Uses finished shaders for the first time, in two steps. Every question to a program waits until the card process has put it together and has worked off all it was given before: up to 2.1 s in one piece, right after the change
   * (28 Dec 05:49, full machine). So first something is sent that needs no answer and has the same effect (a place for a name that nobody has), with a mark behind it. When the mark is back the questions are answered at once: small
   * shaders are asked for their numbers, a large one is drawn with as well. True while something is left. The mark has to come back quickly, or another one is sent: a late one says that the card process
   * is busy, and behind that the question waited all the same, 3.9 s after the change (28 Dec 07:04, first visit) and 4.3 s in the small house (fast_start, 06:34).
   */
  touch() {
    const { renderer } = this, gl = renderer.getContext(), done = (this.touched ??= new WeakSet()); this.hold();
    if (this.sent) {
      const { fence, list, at, from } = this.sent, now = performance.now(); if (gl.clientWaitSync(fence, 0, 0) === gl.TIMEOUT_EXPIRED) return true; gl.deleteSync(fence); this.sent = null;
      if (now - at > QUICK && now - from < GIVEUP[this.sys.first && !this.sys.first.gone ? 0 : 1]) { this.mark(gl, list, from); return true; }
      this.next = list;
    }
    if (this.next?.length) { for (const t = performance.now(); this.next.length && performance.now() - t < ASK;) { const p = this.next.shift(); if (!p.program) continue; done.add(p); try { this.use(gl, p); } catch (e) { this.sys.report?.('render.touch', e); } } if (this.next.length) return true; }
    const list = [], early = this.sys.first && !this.sys.first.gone, most = TOGETHER[early && this.many ? 0 : 1], later = (p) => ASIDE.has(p.name) || p.name?.startsWith('fx_'); let open = false, all = renderer.info.programs ?? []; if (early) all = [...all].sort((a, b) => later(a) - later(b));      // what the change waits for first
    for (const p of all) {
      if (done.has(p) || !p.program) continue; open = true; if (!p.hlDriver()) { if (!p.hlSlow && performance.now() - p.hlBorn > SLOW) { p.hlSlow = true; this.slow = (this.slow ?? 0) + 1; } continue; } const large = !!gl.hlLarge?.has(p.program); if (large && list.length > 0) continue; list.push(p); if (large || list.length >= most) break;
    }
    if (list.length > 0) { for (const p of list) gl.bindAttribLocation(p.program, 15, 'hlNobody'); this.mark(gl, list, performance.now()); }
    return open;
  }
  mark(gl, list, from) { const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); if (fence) this.sent = { fence, list, from, at: performance.now() }; gl.flush(); }
  /** The two shaders for what one sees through (quick.js) were ordered when the first pane was met, in the very moment of the change to the engine, and it waited 4 to 17 s for them (28 Dec). Now as soon as the solid ones are there. */
  panes() {
    const q = this.sys.render?.parts?.quick; if (this.sheets || !q?.there || !q.compile || typeof q.sheet !== 'function') return; this.sheets = true;
    if (!/(^|,)quickglass(,|$)/.test(this.sys.params?.get?.('no') ?? '')) for (const name of ['pane', 'print']) q.sheet(name, 2);
  }
  /** Goes on beside the pictures, whoever draws them: often while shaders are on their way, seldom when there are none. */
  pump() {
    const { renderer } = this, t0 = performance.now(), tick = () => { let open = false; if (!renderer.getContext().isContextLost()) try { this.panes(); this.behind(); open = this.busy = this.touch(); } catch (e) { this.sys.report?.('render.touch', e); } else { this.sent = this.bare = null; } setTimeout(tick, open ? 12 : performance.now() - t0 < 120000 ? 60 : 250); }; setTimeout(tick, 30);
  }
  /** A triangle without a size, true when it was drawn. Only with onepicture.js, because it says what a shader writes, and only for the large ones that nobody has drawn with yet. */
  use(gl, p) {
    const u = p.getUniforms(), { renderer } = this, { state } = renderer; p.getAttributes(); if (!gl.hlLarge?.has(p.program) || !apartOf(renderer) || u.seq.some((x) => x.cache?.length > 0)) return false;
    const whole = gl.hlWhole.has(p.program), to = whole ? (this.whole ??= packed(4, 4, null, 'first use')) : (this.tiny ??= new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType })), old = renderer.getRenderTarget(), lay = gl.getParameter(gl.VERTEX_ARRAY_BINDING), S = new Map([[gl.SAMPLER_2D, [0, gl.TEXTURE_2D]], [gl.SAMPLER_CUBE, [1, gl.TEXTURE_CUBE_MAP]], [gl.SAMPLER_3D, [2, gl.TEXTURE_3D]], [gl.SAMPLER_2D_ARRAY, [3, gl.TEXTURE_2D_ARRAY]]]);
    const list = []; for (let i = 0, n = gl.getProgramParameter(p.program, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p.program, i); if (S.has(a.type)) list.push([a, S.get(a.type)]); else if (/SAMPLER/.test(NAMES(gl).get(a.type) ?? '')) return false; }
    try {
      if (whole) to.depthBuffer = false; renderer.setRenderTarget(to); state.useProgram(p.program); this.bare ??= gl.createVertexArray(); gl.bindVertexArray(this.bare);
      for (const [unit, type] of S.values()) { state.activeTexture(gl.TEXTURE0 + unit); state.bindTexture(type); }
      for (const [a, [unit]] of list) { const at = gl.getUniformLocation(p.program, a.name); if (a.size > 1) gl.uniform1iv(at, new Int32Array(a.size).fill(unit)); else gl.uniform1i(at, unit); }
      gl.drawArrays(gl.TRIANGLES, 0, 3); this.used = (this.used ?? 0) + 1; return true;
    } finally { gl.bindVertexArray(lay); renderer.setRenderTarget(old); }
  }
}
