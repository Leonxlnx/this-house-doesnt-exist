// What has the short shader (quick.js: nearly everything solid, and the panes) is drawn here with calls of our own instead of three's renderBufferDirect. three.js looks at every draw as if it had never seen the
// thing: may the shader have changed, the lamps, fog, clipping, 70 numbers with a setter of its own each, blending. That is 0.06 ms per draw on a laptop with an integrated graphics chip, and 250 draws while a room arrives.
// Here a material has a finished plan: which of its numbers belong to it, which are the same for the whole picture (sent once per shader and pass), which picture stands on which place. A thing has its list of
// corners (VAO) from the first draw, which three.js makes as ever.
// Most of the time does not go into arithmetic but into waiting for the memory: a material, its 35 numbers and its 8 pictures are 150 objects that lie all over it. So what a draw needs of a material lies side by
// side in its plan, and the material itself is only looked at again after EVERY pictures (each of them in another one), in every picture while it changes.
//   quick.paint      who draws what has the short shader: three.js, or draw() here. The picture is the same: same programs, same numbers, same order (build/t/straight_draw: every draw of both ways compared at WebGL)
// three.js never notices: every number goes out through its own setters (their memory stays true), pictures and blending through its own notes of the state, and its list of corners is put back before it draws itself.
// A fault never leaves a black picture: whatever throws, and any error the card reports in the first pictures, gives the drawing back to three.js for good and is reported. '?no=straight' does it by hand.
// Without an import of three.js on purpose: it can be put into a running page for a comparison.

const FLOAT = 0x1406, INT = 0x1404, TRIANGLES = 4, SHORT = 0x1403, LONG = 0x1405;
/** Kind of a number of a shader: 1 to 4 = so many floats, 5 = 3 x 3, 7 = one whole number, 10 a picture, 11 a volume, 12 a stack of pictures, 0 = as three.js does it (lists, whole numbers in pairs). */
const KIND = { [FLOAT]: 1, 0x8b50: 2, 0x8b51: 3, 0x8b52: 4, 0x8b5b: 5, [INT]: 7, 0x8b5e: 10, 0x8b62: 10, 0x8dca: 10, 0x8dd2: 10, 0x8b5f: 11, 0x8dc1: 12 };
/** Kinds of pictures that nobody uses in the short shader. A program with one of them stays with three.js. */
const isPicture = (t) => (t >= 0x8b5e && t <= 0x8b62) || (t >= 0x8dc1 && t <= 0x8dc5) || (t >= 0x8dca && t <= 0x8dd8 && t !== 0x8dd0 && t !== 0x8dd1);
const THING = new Set(['modelViewMatrix', 'normalMatrix', 'modelMatrix']), EYE = new Set(['projectionMatrix', 'viewMatrix', 'cameraPosition', 'isOrthographic', 'toneMappingExposure', 'receiveShadow', '_gl_DrawID']);
const TABLES = new Set(['batchingTexture', 'batchingIdTexture', 'batchingColorTexture']);
const CORNERS = new Set(['position', 'normal', 'uv', 'uv1', 'hsMember']);
const MOST = 16;                   // places for pictures that belong to a material or a thing: 0 to 15. What is the same for a whole pass keeps the place from 16 up that world/uniforms.js has given it: other shaders count on finding it there
const SAME = { uHsFarCol: 'qMap', uHsFarNrm: 'qNrm', uHsFarOrm: 'qOrm' };          // the far batches have stacks of pictures instead: never both in one program, so one place for both (flat ones and stacks do not push each other off)
const PATIENCE = 400;              // pictures a program waits until world/uniforms.js has given what it shares a place (that begins some pictures after the start). Without one ('?no=places') it then counts as the material's
const EVERY = 8, LIVELY = 60;      // pictures until a material is looked at again; pictures for which one that was found changed is looked at every time
/** Numbers that quick.js (dress) and the material itself write: they lie in the plan. All others are looked at in every pass, but only once for all materials that share them (the light of a room). */
const OWN = new Set(['qPane', 'qUv', 'qTint', 'qGlow', 'qMore', 'qPlace', 'qKin', 'qBrush', 'qGate', 'qKeep', 'qKind', 'hlGlow', 'uHsOrm']), WIDTH = [0, 1, 2, 3, 4, 9, 0, 1];
const LOOK = [1, 40], NEAR = 3;    // main passes after which the card is asked for an error, once a mark behind them has been reached (ask). The page stands still until the card has taken in what it was sent: 156 ms while the pictures of the house arrive
                                   // (28 Dec 10:15). The first one alone took 214 ms (10:40). So both wait until no room is on its way and the card reaches a mark within NEAR pictures

/** One program on the card: its numbers by kind of owner, and what it was given last. */
class Shader {
  constructor(program, nr) {
    this.program = program; this.id = program.id; this.gl = program.program; this.nr = nr; this.pass = -1; this.eye = null; this.key = null; const u = program.getUniforms(); this.seq = u.seq; const m = u.map;
    this.mv = m.modelViewMatrix; this.normal = m.normalMatrix; this.world = m.modelMatrix; this.projection = m.projectionMatrix; this.view = m.viewMatrix; this.place = m.cameraPosition; this.flat = m.isOrthographic;
    this.matrices = m.batchingTexture; this.ids = m.batchingIdTexture; this.colours = m.batchingColorTexture;
    this.spots = new Map(); let n = 0; for (const x of this.seq) { this.spots.set(x, n); n += 9; } this.last = new Float64Array(n).fill(NaN); this.sent = new Float32Array(n).fill(NaN); this.refs = new Array(n).fill(null);
    this.able = Object.keys(program.getAttributes()).every((k) => CORNERS.has(k)) && this.seq.every((x) => x.seq === undefined && (!isPicture(x.type) || (KIND[x.type] !== undefined && x.size === undefined)));
  }
  /** three.js has drawn with it: what we noted is not true any more. */
  forget() { this.last.fill(NaN); this.sent.fill(NaN); this.refs.fill(null); this.pass = -1; this.eye = null; this.key = null; }
}

/** The numbers of one material, sorted once. */
class Plan {
  constructor(props, shader, uniforms, S) {
    this.props = props; this.program = props.currentProgram; this.shader = shader; this.kinds = []; this.at = []; this.refs = []; this.us = []; this.on = []; this.all = []; this.allOf = []; this.allOn = []; let key = '', room = 0;
    this.nU = []; this.nRef = []; this.nKind = []; this.nAt = []; this.nFrom = []; this.pU = []; this.pRef = []; this.pKind = []; this.pOn = []; this.hands = []; this.until = -1; this.lively = -1; this.edition = -1;
    for (const u of shader.seq) {
      if (THING.has(u.id) || EYE.has(u.id) || TABLES.has(u.id)) continue; const v = uniforms[u.id]; if (v === undefined) continue;          // a table that comes with the thing
      const picture = isPicture(u.type), seat = picture ? S.seats.get(v) : -1;
      // a picture for the whole pass that has no place from 16 up would be pushed off by the next shader of three.js: then it counts as one of the material and is put there with every change
      if (S.shared.has(v) && seat !== undefined) { this.all.push(u); this.allOf.push(v); this.allOn.push(seat); if (picture) u.hlShared = true; key += `${u.id},`; continue; }
      const kind = u.size === undefined ? KIND[u.type] ?? 0 : 0;
      if (kind === 10 && u.id[0] === 'q') { this.pU.push(u); this.pRef.push(v); this.pOn.push(S.unit(u.id)); this.hands.push(null); continue; }
      if (WIDTH[kind] > 0 && OWN.has(u.id)) { this.nU.push(u); this.nRef.push(v); this.nKind.push(kind); this.nAt.push(shader.spots.get(u)); this.nFrom.push(room); room += WIDTH[kind]; continue; }
      this.us.push(u); this.refs.push(v); this.at.push(shader.spots.get(u)); this.kinds.push(kind); this.on.push(picture ? S.unit(u.id) : -1);
    }
    this.holes = [uniforms.batchingTexture, uniforms.batchingIdTexture, uniforms.batchingColorTexture];          // empty tables (quick.js, HOLE) for what is no batch: something of the right sort has to lie there, or the card refuses the draw
    this.n = this.us.length; this.key = key; this.data = new Float32Array(room);
  }
}

export class Straight {
  /** quick: render/quick.js, textures(): what binds pictures inside three.js (fullscreen.js, listen), shared: list of {name: {value}} that are the same for all materials while a pass is drawn. */
  constructor(sys, renderer, quick, textures, shared) {
    Object.assign(this, { sys, renderer, quick, textures }); this.gl = renderer.getContext(); this.multi = this.gl.getExtension('WEBGL_multi_draw'); this.state = renderer.state; this.info = renderer.info;
    this.shared = new Set(); for (const set of shared) for (const k in set) this.shared.add(set[k]); this.seats = new Map();
    this.shaders = new Map(); this.units = new Map(); this.chairs = []; this.pass = 0; this.epoch = 1; this.nr = 0; this.on = false; this.failed = null; this.mains = 0; this.count = { straight: 0, three: 0, first: 0 };
    this.lost = false; this.mine = false; this.was = null; this.shader = null; this.q = null; this.vao = null; this.side = -1; this.turned = false; this.T = null; this.hold = false;
    this.gone = (e) => { e.target.hlLists = undefined; }; this.left = (e) => { e.target.hlHand = null; e.target.hlEdition = -1; this.edition++; }; this.edition = 0; this.asked = []; this.stir = -1; this.fence = null; this.strict = false; this.first = true; this.due = LOOK[0]; this.marked = 0;      // asked: ms that each question to the card took; edition: goes up when a picture leaves the card, then nothing we remember about pictures counts
    this.bound = new Array(MOST).fill(null); this.near = new Array(MOST).fill(null); this.now = 0; this.exact = !!sys.shot; this.four = { x: 0, y: 0, z: 0, w: 0 }; this.triple = { x: 0, y: 0, z: 0 }; this.two = { x: 0, y: 0 }; this.nine = { elements: new Array(9).fill(0) };
    sys.events?.on?.('light', () => { this.stir = this.now + LIVELY; });      // a lamp goes on: its shade glows with it, and not some pictures later when its material comes to its turn
    this.take();
  }

  // ---------------------------------------------------------------- on and off
  take() {
    const self = this, { renderer: r, quick } = this, three = quick.three, render = r.render; this.three = three;
    this.paint = (camera, scene, geometry, q, object, group) => {
      if (self.on) { try { if (self.draw(camera, geometry, q, object, group)) return; } catch (e) { self.fail(e); } }
      // three.js believes that nobody but itself has touched this shader: it is told that all of it has to be sent again
      let s = self.shaders.get(r.properties.get(q).currentProgram); self.leave(); if (s !== undefined) { self.state.useProgram(null); for (const u of s.seq) if (u.hsPass !== undefined) u.hsPass.at = -1; }
      self.count.three++; three.call(r, camera, scene, geometry, q, object, group); if (!self.on) return; s = self.shaderOf(q); if (s !== null) { s.forget(); self.note(geometry, q, object, s); }
    };
    // numbers that are the same for a pass are sent again after it, also when it was begun inside another one (a mirror); and its end three.js finds its own list of corners
    r.render = function (scene, camera) {
      self.leave(); self.pass++; const main = self.on && !self.hold && scene === self.sys.scene && quick.solids, strict = main && self.strict; if (main) self.mains++; if (strict) { const t = performance.now(); for (let i = 0; i < 8 && self.gl.getError(); i++); self.asked.push(Math.round(performance.now() - t)); }
      try { return render.call(r, scene, camera); } finally { self.leave(); self.pass++; if (strict) { self.strict = false; const e = self.gl.getError(); if (e && !self.gl.isContextLost()) self.fail(new Error(`the card refused something (${e}) in picture ${self.mains}`)); } else if (main && self.mains >= self.due) self.mark(); }
    };
    // the graphics card is gone: every list of corners and every picture we know by its handle with it. three.js makes its own anew and draws from then on
    this.sys.canvas?.addEventListener?.('webglcontextlost', () => { this.lost = true; this.fence = null; this.stop(); });
  }
  start() { if (this.failed || this.lost || !this.multi || this.on) return this.on; this.on = true; this.mains = 0; this.strict = false; this.first = true; this.due = LOOK[0]; this.quick.paint = this.paint; return true; }
  stop() { this.on = false; this.leave(); this.quick.paint = this.three; for (const s of this.shaders.values()) s.forget(); }
  fail(e) { this.failed = e; this.stop(); this.sys.report?.('render.straight (three.js draws again)', e); }
  /** three.js is going to draw: its list of corners back, and nothing we remember about blending counts any more. */
  leave() { if (!this.mine) return; this.mine = false; this.gl.bindVertexArray(this.was); this.vao = null; this.shader = null; this.q = null; this.side = -1; }
  /** A mark behind this picture. */
  mark() { const { gl } = this; if (this.fence !== null) gl.deleteSync(this.fence); this.fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); this.due = Infinity; this.marked = this.now; }
  /** Once per picture, before its passes. An error found here may be somebody else's: then one more picture is drawn with a question before and behind it (strict), and only that one decides. */
  next() { this.now++; if (this.fence !== null) this.ask(); }
  ask() { const { gl, fence } = this; if (gl.getSyncParameter(fence, gl.SYNC_STATUS) !== gl.SIGNALED) return; gl.deleteSync(fence); this.fence = null; if (!this.on) return;
    if (this.now - this.marked > NEAR || this.sys.render?.pending?.() > 0 || this.sys.budget?.ready?.() === false) { this.due = this.mains + 30; return; } if (this.first) { this.first = false; this.due = Math.max(LOOK[1], this.mains + 1); }
    const t = performance.now(); if (gl.getError()) this.strict = true; this.asked.push(Math.round(performance.now() - t)); }
  /** Does the plan of this short shader hold what its material says? Then quick.js need not look at the material. */
  knows(q) { const p = q.hlPlan; return p !== undefined && this.on && p.until > this.now && this.stir < this.now && p.epoch === this.epoch && p.edition === this.edition && !this.exact; }
  strange() { this.bound.fill(null); this.near.fill(null); }
  enter() { this.mine = true; this.strange(); this.was = this.gl.getParameter(this.gl.VERTEX_ARRAY_BINDING); }          // the browser answers this from its own notes, without asking the card

  // ---------------------------------------------------------------- what is made once
  /** The place of a picture: the same for its name in every shader, so what two materials have in common stays bound. */
  unit(id) { const name = SAME[id] ?? id; let n = this.units.get(name); if (n === undefined) { n = this.units.size; if (n >= MOST) { this.full = true; return -1; } this.units.set(name, n); } return n; }
  /** Has everything that this shader shares with others a place already? Asked once per picture. */
  ready(s, uniforms) {
    if (s.ready === true) return true; if (s.asked === this.now) return false; s.asked = this.now; s.waits = (s.waits ?? 0) + 1;
    if (s.waits < PATIENCE) for (const u of s.seq) { if (!isPicture(u.type)) continue; const v = uniforms[u.id]; if (v !== undefined && this.shared.has(v) && !this.seats.has(v)) { if (u.hsOnce === true && u.size === undefined && u.cache[0] >= MOST) this.seats.set(v, u.cache[0]); else return false; } }
    return (s.ready = true);
  }
  /** For what three's own setters have to be asked for: a place that always answers with the same number. */
  seat(n) { const T = this.T; return (this.chairs[n] ??= { allocateTextureUnit: () => n, setTexture2D: (t, k) => T.setTexture2D(t, k), setTexture3D: (t, k) => T.setTexture3D(t, k), setTextureCube: (t, k) => T.setTextureCube(t, k), setTexture2DArray: (t, k) => T.setTexture2DArray(t, k) }); }
  /** The shader of a material, known from its first draw on. */
  shaderOf(q) { const program = this.renderer.properties.get(q).currentProgram; if (!program) return null; let s = this.shaders.get(program); if (s === undefined) this.shaders.set(program, (s = new Shader(program, this.nr++))); return s; }
  plan(q) {
    const props = this.renderer.properties.get(q), s = this.shaderOf(q); if (s === null || !s.able || props.__version !== q.version || !props.uniforms || !this.ready(s, props.uniforms)) return null;
    this.full = false; s.tables ??= [...TABLES].map((k) => this.unit(k)); const p = new Plan(props, s, props.uniforms, this); if (this.full) { s.able = false; return null; }          // more pictures than places: this shader stays with three.js
    p.epoch = this.epoch; return (q.hlPlan = p);
  }
  /** After the first draw by three.js: its list of corners for this shape and this shader. It is ours too as long as the shape has the same arrays. */
  note(geometry, q, object, s) {
    if (!s.able || object.isInstancedMesh || geometry.isInstancedBufferGeometry || this.renderer.isContextLost?.()) return; const { gl } = this, vao = gl.getParameter(gl.VERTEX_ARRAY_BINDING); if (!vao) return; const A = geometry.attributes, i = geometry.index;
    const U = this.renderer.properties.get(q).uniforms; for (const u of s.seq) if (u.hsOnce === true && isPicture(u.type) && u.size === undefined && U[u.id] !== undefined && u.cache[0] >= MOST) this.seats.set(U[u.id], u.cache[0]);
    let l = geometry.hlLists; if (l === undefined || l.epoch !== this.epoch) { if (!geometry.hlHeard) { geometry.hlHeard = true; geometry.addEventListener('dispose', this.gone); } l = geometry.hlLists = { epoch: this.epoch, of: [] }; }
    l.of[s.nr] = { vao, position: A.position, normal: A.normal, uv: A.uv, uv1: A.uv1, member: A.hsMember, index: i, type: i === null ? 0 : i.array.BYTES_PER_ELEMENT === 4 ? LONG : SHORT, bytes: i === null ? 1 : i.array.BYTES_PER_ELEMENT }; this.count.first++;
  }

  // ---------------------------------------------------------------- one draw
  /** False: three.js has to do it (the first time, instances, something changed). */
  draw(camera, geometry, q, object, group) {
    const lists = geometry.hlLists; if (lists === undefined || lists.epoch !== this.epoch) return false;
    let p = q.hlPlan; if (p === undefined || p.epoch !== this.epoch || p.program !== p.props.currentProgram || p.props.__version !== q.version) { this.T ??= this.textures(); if (!this.T) return false; p = this.plan(q); if (p === null) return false; }
    const s = p.shader, l = lists.of[s.nr], A = geometry.attributes; if (l === undefined || l.index !== geometry.index || l.position !== A.position || l.normal !== A.normal || l.uv !== A.uv || l.uv1 !== A.uv1 || l.member !== A.hsMember) return false;
    const batch = object.isBatchedMesh === true; let from = 0, many = 0;
    if (batch) { many = object._multiDrawCount; if (l.index === null) return false; }
    else {
      const d = geometry.drawRange; from = d.start; let end = from + d.count; if (group !== null && group !== undefined) { from = Math.max(from, group.start); end = Math.min(end, group.start + group.count); }
      end = Math.min(end, l.index !== null ? l.index.count : l.position.count); from = Math.max(from, 0); many = end - from; if (!(many >= 0)) return true;
    }
    const { gl, state } = this; if (!this.mine) this.enter();
    if (p.until <= this.now || this.stir >= this.now || p.edition !== this.edition || this.exact) this.renew(p);
    const other = state.useProgram(s.gl); if (other && this.shader === s) this.strange(); if (other || this.shader !== s) { this.shader = s; this.q = null; }          // asked every time: what an effect does before its draw may have changed it
    if (s.pass !== this.pass || s.eye !== camera) this.look(s, camera);
    // what belongs to the pass. Two materials of one shader may differ in what they share (world/uniforms.js): then it is sent again
    if (s.key !== p.key) { const { all, allOf, allOn } = p; for (let i = 0; i < all.length; i++) if (allOn[i] >= 0) this.picture(all[i], allOf[i].value, KIND[all[i].type], allOn[i]); else all[i].setValue(gl, allOf[i].value, this.T); s.key = p.key; }
    const turned = object.matrixWorld.determinantAffine() < 0;
    if (this.q !== q) { state.setMaterial(q, turned); this.numbers(p); this.q = q; this.side = q.side; this.turned = turned; }
    else if (this.side !== q.side || this.turned !== turned) { state.setMaterial(q, turned); this.side = q.side; this.turned = turned; }
    const [a, b, c] = s.tables; if (batch) { if (s.matrices !== undefined) this.lay(object._matricesTexture, a); if (s.ids !== undefined) this.lay(object._indirectTexture, b); if (s.colours !== undefined && object._colorsTexture !== null) this.lay(object._colorsTexture, c); }
    if (this.bound[a] === null || this.bound[b] === null || this.bound[c] === null) this.fill(s, p);
    if (s.mv !== undefined) s.mv.setValue(gl, object.modelViewMatrix); if (s.normal !== undefined) s.normal.setValue(gl, object.normalMatrix); if (s.world !== undefined) s.world.setValue(gl, object.matrixWorld);
    if (this.vao !== l.vao) { gl.bindVertexArray(l.vao); this.vao = l.vao; }
    this.count.straight++;
    if (batch) { if (many === 0) return true; const counts = object._multiDrawCounts; this.multi.multiDrawElementsWEBGL(TRIANGLES, counts, 0, l.type, object._multiDrawStarts, 0, many); let n = 0; for (let i = 0; i < many; i++) n += counts[i]; this.info.update(n, TRIANGLES, 1); return true; }
    if (l.index !== null) gl.drawElements(TRIANGLES, many, l.type, from * l.bytes); else gl.drawArrays(TRIANGLES, from, many); this.info.update(many, TRIANGLES, 1); return true;
  }
  /** The eye of a pass, once per shader. */
  seek(u, t, kind, n) { if (t === null || t === undefined) { u.setValue(this.gl, t, this.seat(n)); return; } if (kind === 10) this.T.setTexture2D(t, n); else if (kind === 12) this.T.setTexture2DArray(t, n); else this.T.setTexture3D(t, n); }
  look(s, camera) {
    const { gl } = this; if (s.projection !== undefined) s.projection.setValue(gl, camera.projectionMatrix); if (s.view !== undefined) s.view.setValue(gl, camera.matrixWorldInverse); if (s.flat !== undefined) s.flat.setValue(gl, camera.isOrthographicCamera === true);
    if (s.place !== undefined) { const e = camera.matrixWorld.elements, v = (this.at ??= { x: 0, y: 0, z: 0 }); v.x = e[12]; v.y = e[13]; v.z = e[14]; s.place.setValue(gl, v); } s.eye = camera; s.pass = this.pass; s.key = null; s.refs.fill(null);
    for (const u of s.seq) { const n = isPicture(u.type) ? this.units.get(SAME[u.id] ?? u.id) : undefined; if (n !== undefined && u.hlShared !== true && u.cache[0] !== n) { gl.uniform1i(u.addr, n); u.cache[0] = n; } }
  }
  /** Lays a picture (flat ones: those of a material, the tables of a batch) on its place. Returns it. */
  lay(t, n) {
    let h = t.version === t.hlEdition ? t.hlHand : null; if (h) { if (this.bound[n] !== h) { this.state.bindTexture(0x0de1, h, 0x84c0 + n); this.bound[n] = h; } return h; }
    this.T.setTexture2D(t, n); h = this.renderer.properties.get(t).__webglTexture ?? null; this.bound[n] = h; if (t.isVideoTexture || t.isExternalTexture || t.isRenderTargetTexture) return h;
    if (t.hlHand === undefined) t.addEventListener('dispose', this.left); if (this.renderer.properties.get(t).__version === t.version || t.version === 0) { t.hlHand = h; t.hlEdition = t.version; } return h;
  }
  /** Nothing of ours lies on the places of the tables: the empty ones. */
  fill(s, p) { for (let i = 0; i < 3; i++) { const n = s.tables[i], t = p.holes[i]?.value; if (this.bound[n] === null && t) this.lay(t, n); } }
  /** Reads a material again: quick.js has just written its numbers anew. */
  renew(p) {
    const { nU, nRef, nKind, nFrom, data, pRef, pOn, hands } = p; let changed = p.edition === -1;
    for (let i = 0; i < nU.length; i++) {
      const v = nRef[i].value, k = nKind[i]; let o = nFrom[i], a, b = 0, c = 0, d = 0; if (k === 1 || k === 7) a = +v; else if (k === 5) { for (let j = 0; j < 9; j++) { const x = Math.fround(v.elements[j]); if (data[o + j] !== x) { data[o + j] = x; changed = true; } } continue; } else if (v.x === undefined) { a = v.r; b = v.g; c = v.b; } else { a = v.x; b = v.y; c = v.z; d = v.w; }
      if (data[o] !== Math.fround(a)) { data[o] = a; changed = true; } if (k === 1 || k === 7) continue; if (data[++o] !== Math.fround(b)) { data[o] = b; changed = true; } if (k > 2 && data[++o] !== Math.fround(c)) { data[o] = c; changed = true; } if (k > 3 && data[++o] !== Math.fround(d)) { data[o] = d; changed = true; }
    }
    let film = false; for (let i = 0; i < pRef.length; i++) { const t = pRef[i].value; if (!t) { hands[i] = null; film = true; continue; } const h = this.lay(t, pOn[i]); if (t.version !== t.hlEdition || t.hlHand !== h) film = true; if (hands[i] !== h) { hands[i] = h; changed = true; } }
    if (changed && p.edition !== -1) p.lively = this.now + LIVELY; p.until = this.now + (film || p.lively > this.now ? 1 : p.edition === -1 ? 1 + (this.turns = ((this.turns ?? 0) + 1) % EVERY) : EVERY); p.edition = this.edition; p.film = film; this.q = null;
  }
  picture(u, t, kind, n) {
    const { gl, T } = this; if (t === null || t === undefined) { u.setValue(gl, t, this.seat(n)); return; }          // three's own empty picture
    if (u.cache[0] !== n) { gl.uniform1i(u.addr, n); u.cache[0] = n; } if (kind === 10) T.setTexture2D(t, n); else if (kind === 12) T.setTexture2DArray(t, n); else T.setTexture3D(t, n);
  }
  /** What belongs to the material. A number that this shader has already is not even handed on. */
  numbers(p) {
    const { kinds, at, refs, us, on, n, pU, hands, pOn, nU, nKind, nAt, nFrom, data } = p, { last, sent, refs: had } = p.shader, { gl, T, bound, near } = this;
    for (let i = 0; i < hands.length; i++) { const h = hands[i], m = pOn[i]; if (h === null || p.film) { const t = p.pRef[i].value; if (t) this.lay(t, m); else { pU[i].setValue(gl, t, this.seat(m)); bound[m] = null; } } else if (bound[m] !== h) { this.state.bindTexture(0x0de1, h, 0x84c0 + m); bound[m] = h; } }
    for (let i = 0; i < nU.length; i++) {
      const o = nAt[i], f = nFrom[i], k = nKind[i]; let same = sent[o] === data[f]; for (let j = 1, w = WIDTH[k]; same && j < w; j++) same = sent[o + j] === data[f + j]; if (same) continue; for (let j = 0, w = WIDTH[k]; j < w; j++) sent[o + j] = data[f + j]; let v = data[f];
      if (k === 4) { v = this.four; v.x = data[f]; v.y = data[f + 1]; v.z = data[f + 2]; v.w = data[f + 3]; } else if (k === 3) { v = this.triple; v.x = data[f]; v.y = data[f + 1]; v.z = data[f + 2]; } else if (k === 2) { v = this.two; v.x = data[f]; v.y = data[f + 1]; } else if (k === 5) { v = this.nine; for (let j = 0; j < 9; j++) v.elements[j] = data[f + j]; }
      nU[i].setValue(gl, v, T);
    }
    for (let i = 0; i < n; i++) {
      const r = refs[i], k = kinds[i], o = at[i];
      if (k >= 10) { const m = on[i]; if (near[m] === r) continue; near[m] = r; this.seek(us[i], r.value, k, m); continue; } if (k !== 0 && had[o] === r) continue; had[o] = r; const v = r.value;
      if (k === 4) { if (v.x !== undefined) { if (last[o] === v.x && last[o + 1] === v.y && last[o + 2] === v.z && last[o + 3] === v.w) continue; last[o] = v.x; last[o + 1] = v.y; last[o + 2] = v.z; last[o + 3] = v.w; } }
      else if (k === 3) { if (v.x !== undefined) { if (last[o] === v.x && last[o + 1] === v.y && last[o + 2] === v.z) continue; last[o] = v.x; last[o + 1] = v.y; last[o + 2] = v.z; } }
      else if (k === 1 || k === 7) { if (last[o] === v) continue; last[o] = v; }
      else if (k === 2) { if (v.x !== undefined) { if (last[o] === v.x && last[o + 1] === v.y) continue; last[o] = v.x; last[o + 1] = v.y; } }
      else if (k === 5) { const e = v?.elements; if (e !== undefined) { let same = true; for (let j = 0; j < 9; j++) if (last[o + j] !== e[j]) { same = false; last[o + j] = e[j]; } if (same) continue; } }
      us[i].setValue(gl, v, T);
    }
  }
  stats() { return { on: this.on, lost: this.lost, failed: this.failed?.message ?? null, shaders: this.shaders.size, places: this.units.size, asked: this.asked, ...this.count }; }
}
