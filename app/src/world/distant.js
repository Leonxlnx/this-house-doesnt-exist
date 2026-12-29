// Everything solid that stands still is drawn with few calls. By itself every material needs a call of its own, because it has pictures of its own size: a kitchen is a hundred calls. Here the
// pictures of all materials lie in stacks of one size, and then everything of a room that gets its light from the same place is one buffer and one shader: a table says for every member
// which layers, which colour, how rough (shader.js and render/quickglsl.js, HS_FAR). Two tiers:
//   far    stacks of the small pictures (256 across, pictures.js keeps them anyway), all rooms. Taken from where one point of them is not larger than a pixel
//   near   stacks of 1024 (relief too, roughness 512) for what the rooms are built of, of 512 for the things in them, only for the rooms around the person. Their pictures are read from the
//          files beside the page. A picture that fits as it is may be seen from anywhere, one that had to be made smaller from where that cannot be seen
//   print  stains, dust and letters on other things, seen through: one call per light instead of one per material, in both tiers (?no=stains)
//   The far batches throw the shadows of the sun too (?no=cast): a map of it was up to a thousand draws and three million triangles, and walking needs a new one every 3 m
//   self   what neither can show yet draws itself, or its batch or flock does, as before
// r.far (0, 1, 2) says which, set in visibility.js for every picture: the others leave it out. Things are cut into pieces of 2 to 3 m with boxes of their own (a merged wall holds the eye in
// its box, but not in the pieces one sees), and every thing has up to four sizes of detail, chosen so that the change is smaller than a pixel.
// Only the main view and the views of the room probes use it: shadows, mirrors and stills draw the real things. A thing that is touched, moved, hidden, holed or painted draws itself at once
// (records.js) and comes back when it rests. '?no=far' leaves all of it out, '?no=near' the near tier, '?no=cells' the pieces, '?no=lods' the coarser sizes, '?no=crowns' the boughs of trees, '?no=joined' many buffers instead of few, '?no=rich' what the short shader
// shows only with two more columns of the table (brushed metal, cloth with light behind it, clear coats, lamps, both sides of doors to the outside).
import * as THREE from 'three';
import { without } from '../render/config.js';
import { flipped, rest } from './pose.js';
import { Note } from './late.js';
import { colours, placeOf, tight } from './batches.js';
import { richer } from './shader.js';
import { Quick } from '../render/quick.js';

const WIDE = 7, ROWS = 2048;                  // the table: 7 x 4 numbers for each material
const LEAST = 2;                              // calls that a batch must save at least
const REST = 1500, SPARE = 48;                // ms a thing lies still before it may come back; layers kept free for rooms that come later
const OFF = 0.001, FINE = 0.00025, NEAREST = 1.1;            // metres a shape may be off in any case, far and near; metres within which nothing is far
const GAP = 300 * 3;                          // corners of triangles that nobody sees but that may be drawn to keep a stretch together
const FAR_CELL = 3, NEAR_CELL = 2.2;          // metres: size of the pieces
const FAR_STEPS = [1, 5, 18], NEAR_STEPS = [1, 4, 14, 45];      // how much more every coarser size may be off
const NEAR_MOST = 260000;                     // corners per buffer of the near tier: 10 MB
const AROUND = 2.5, REACH = 7, KEEP = 40000, LOOK = 500; // metres from a room in sight to the eye from which its near batches are made, REACH: while a third of the layers is free; ms they are kept when it is out of sight; ms between two looks
const LARGE = 2.5;                            // metres of radius: walls and floors come last, what is hidden behind furniture is not shaded
const BC7 = 36492, LINEAR = 0x8e8c, SRGB = 0x8e8d;
/** Layers of the near stacks (colour 1.3 MB each, relief 1.3, roughness 0.3) and how many pixels one point of a picture that was made smaller may cover, standing and walking. */
const NEAR = { low: { layers: [40, 32, 32], mid: [144, 112, 96], reach: [2, 3] }, medium: { layers: [80, 72, 56], mid: [224, 176, 128], reach: [1.3, 2.2] }, still: { layers: [96, 72, 64], mid: [288, 224, 160], reach: [1, 1.7] } }; NEAR.best = NEAR.medium;
const LONELY = 1500;                          // triangles: one that is alone with its light gets a batch of its own from here on, for the pieces and the coarser sizes
const LATE = 700, CALM = 4000;                // ms between two looks for things that came to rest after the batches of their room were made; ms they have to lie still
const JOIN = 900000, SLICE = 390000;          // buffers of one kind become one up to so many corners (28 MB): every one is a call in every picture. What throws shadows up to so many corners of triangles in the map of the sun: that is made in slices, and a batch cannot be cut
const ROW = 262144, HUNGRY = 200;              // bytes of a picture that go to the card in one call; ms after which the work here gets its turn even when the common purse (budget.js) is empty in every picture
const STEP = 2;                               // ms: a job of the page's thread stops for the next one to have a look at the clock
const PART = 6, PART_LONG = 10, PART_LATER = 2.5;    // ms of work on the page's thread in every picture while batches are being made: normally, when a picture takes more than 40 ms anyway, for rooms nobody sees
const PATIENT = 60000;                        // ms the near batches wait for rooms in sight that are still being loaded: these come first
const HANDS = 3, PORTION = 420000;            // workers that make shapes simpler at the same time; corners one of them gets at once. With one worker a house took minutes on a busy machine
const HEAVY = 20000, SOFT = 0.4;              // triangles: a single shape this large (the shingles of a roof) may be shown with a picture 2.5 times softer than others: by itself it is a tenth of the whole picture
const MOST = [640, 448, 288];                 // layers of the small stacks at most
const CAST = 0.003, GRAIN = 0.3;              // metres a shape may be off in the shadow map of the sun (a point of it is 5.5 mm); metres of radius from which a thing is in the coarse map of the whole site
const TREES = 0.5, SWAP = 6;                  // crowns (0.9 showed the dark cores of the shrubs at 10 m, seen 28 Dec): metres a pixel covers one metre away, times this, standing and walking alike (else every tree changed when somebody stops); pictures between two of them that change their size in view
const BOUGHS = /green_(maple|oak|laurel|boxwood|dogwood|crepe|pine|hydrangea)_/;      // pictures of sprays with a last row of boughs (distant_pack.js, CROWN)
const SHOWN = 2600;                           // ms: the list of things that are seen through is made anew every two seconds (render/sceneindex.js), a batch of them counts from then on
const _v = new THREE.Vector3(), _k = new THREE.Vector4(), _b = new THREE.Box3(), _m = new THREE.Matrix4(), _fr = new THREE.Frustum(), nothing = () => {};
const byte = (x) => Math.round(Math.min(Math.max(x, 0), 1) * 255);
const free = (a) => { if (a) a.onUpload(function gone() { this.array = this.array.subarray(0, 0).slice(); }); };      // on the card now, the page does not need it any more

// The short shader with the two columns more (shader.js). When its text is another one than expected only what it showed before goes into the batches.
let learned = typeof Quick.prototype.raw === 'function';
if (learned && !Quick.prototype.raw.hsFar) {
  const raw = Quick.prototype.raw, put = function put(cut, far) { const m = raw.call(this, cut, far); if (far && learned) { try { [m.vertexShader, m.fragmentShader] = richer(m.vertexShader, m.fragmentShader); } catch (e) { learned = false; console.warn(`[distant] ${e.message}`); } } return m; };
  put.hsFar = raw; Quick.prototype.raw = put;
}

/** One stack of pictures of one size on the card. Layer 0 is white. */
export class Stack {
  constructor(renderer, srgb, layers, sharp, side = 256, name = 'far') {
    const gl = (this.gl = renderer.getContext()), T = gl.TEXTURE_2D_ARRAY, A = gl.getExtension('EXT_texture_filter_anisotropic'); gl.getExtension('EXT_texture_compression_bptc');
    this.side = side; this.sizes = Math.log2(side) + 1; this.renderer = renderer; this.format = srgb ? SRGB : LINEAR; this.layers = layers; this.used = 0; this.spare = []; this.known = new Map(); this.tex = gl.createTexture(); this.bind();
    gl.texStorage3D(T, this.sizes, this.format, side, side, layers); gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(T, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(T, gl.TEXTURE_WRAP_T, gl.REPEAT);
    if (A) gl.texParameterf(T, A.TEXTURE_MAX_ANISOTROPY_EXT, sharp);
    this.texture = new THREE.ExternalTexture(this.tex); this.texture.name = `${name} ${srgb ? 'colour' : 'numbers'}`; this.texture.isArrayTexture = true;
    // white as a block of the card: mode 6, both ends 127 with the last bit set, all points at the first end
    const w = new Uint8Array(16); w[0] = 0x40; let bit = 7; for (let i = 0; i < 58; i++, bit++) w[bit >> 3] |= 1 << (bit & 7);
    this.add('', Array.from({ length: this.sizes }, (_, i) => { const s = Math.max(1, side >> i), n = Math.ceil(s / 4) ** 2, d = new Uint8Array(n * 16); for (let k = 0; k < n; k++) d.set(w, k * 16); return { data: d, width: s, height: s }; }));
  }
  bind() { this.renderer.state.bindTexture(this.gl.TEXTURE_2D_ARRAY, this.tex); }
  /** Free layers. */
  get room() { return this.layers - this.used + this.spare.length; }
  take() { return this.spare.length ? this.spare.pop() : this.used < this.layers ? this.used++ : -1; }
  /** Does a picture of this size fit when it is laid side by side until it fills the layer? */
  fits(w, h) { const X = this.side / w, Y = this.side / h; return w >= 4 && h >= 4 && X >= 1 && Y >= 1 && X % 1 === 0 && Y % 1 === 0 && !(w & (w - 1)) && !(h & (h - 1)); }
  /** mips: blocks, the largest first. Smaller or narrower ones are laid side by side until they fill the layer. {layer, x, y}: x, y: how much of the layer is one picture. null: it does not fit. */
  add(key, mips) {
    const old = this.known.get(key); if (old !== undefined) return old; const m = mips?.[0], no = () => { this.known.set(key, null); return null; }; if (!m?.data || !this.fits(m.width, m.height)) return no();
    const layer = this.take(); if (layer < 0) return no(); this.write(layer, mips); const at = { layer, x: m.width / this.side, y: m.height / this.side, texels: Math.sqrt(m.width * m.height) }; this.known.set(key, at); return at;
  }
  write(layer, mips) { for (let l = 0; l < this.sizes; l++) this.level(l, layer, mips); }
  level(l, layer, mips) {
    const { gl, side } = this; this.bind(); {
      const s = Math.max(1, side >> l), n = Math.ceil(s / 4), src = mips[Math.min(l, mips.length - 1)], bw = Math.max(1, Math.ceil(src.width / 4)), bh = Math.max(1, Math.ceil(src.height / 4)); let d = src.data;
      if (bw !== n || bh !== n || d.byteLength !== n * n * 16) { const all = new Uint8Array(n * n * 16); if (bw <= n) for (let y = 0; y < n; y++) { const row = d.subarray((y % bh) * bw * 16, (y % bh) * bw * 16 + bw * 16); for (let x = 0; x < n; x += bw) all.set(x + bw <= n ? row : row.subarray(0, (n - x) * 16), (y * n + x) * 16); } else all.set(d.subarray(0, all.length)); d = all; }
      gl.compressedTexSubImage3D(gl.TEXTURE_2D_ARRAY, l, 0, 0, layer, s, s, 1, this.format, d);
    }
  }
  /** The same as a job: in rows of blocks, and only what the card may still get in this picture (budget.js). */
  *writing(layer, mips, budget) {
    const { gl, side } = this; if (!budget) { this.write(layer, mips); return; }
    for (let l = 0; l < this.sizes; l++) {
      const s = Math.max(1, side >> l), n = Math.ceil(s / 4), src = mips[Math.min(l, mips.length - 1)]; if (l >= mips.length || src.width !== s || src.height !== s || src.data.byteLength !== n * n * 16) { while (!budget.room(n * n * 16)) yield 'wait'; this.level(l, layer, mips); continue; }
      const rows = Math.max(1, Math.floor(ROW / (n * 16))); for (let y = 0; y < n; y += rows) { const m = Math.min(rows, n - y); while (!budget.room(m * n * 16)) yield 'wait'; this.bind(); gl.compressedTexSubImage3D(gl.TEXTURE_2D_ARRAY, l, 0, y * 4, layer, s, m === n ? s : m * 4, 1, this.format, src.data.subarray(y * n * 16, (y + m) * n * 16)); if (m < n) yield; }
    }
    budget.mark();
  }
  dispose() { this.gl.deleteTexture(this.tex); }
}

/** The coarsest size that is not farther off than this. errs: 2.5 times that (distant_pack.js). */
const size = (errs, off) => { let l = errs.length - 1; while (l > 0 && errs[l] > off * 2.5) l--; return l; };

/** Everything of one room that takes its light from the same place, in the order it lies in the room. */
class Sheet extends THREE.BatchedMesh {
  constructor(b, material, visibility, tier) {
    super(b.list.length, b.pos.length / 3, 3, material); this.visibility = visibility; this.tier = tier; this.print = false; this.stamp = 0; this.note = new Note(); this.things = []; this.ready = false; this.culled = true; this.frustumCulled = true; this.perObjectFrustumCulled = false; this.sortObjects = false; this.matrixAutoUpdate = false;
    this.castShadow = false; this.receiveShadow = true; this.raycast = nothing; this.userData.batch = true; this.renderOrder = 0.4; colours(this); this.corners = b.pos.length / 3; this.memory = [b.pos, b.nor, b.uv, b.uv1, b.member, b.index].reduce((s, a) => s + (a?.byteLength ?? 0), 0);
    const g = this.geometry, put = (k, a, n, norm) => { const x = new THREE.BufferAttribute(a, n, norm); free(x); g.setAttribute(k, x); }; put('position', b.pos, 3); put('normal', b.nor, 4, true); put('uv', b.uv, 2); if (b.uv1) put('uv1', b.uv1, 2); put('hsMember', b.member, 1);
    const ix = new THREE.BufferAttribute(b.index, 1); free(ix); g.setIndex(ix); this.bytes = b.index.BYTES_PER_ELEMENT; this._multiDrawBytesPerElement = this.bytes; this._geometryInitialized = true;
    let cost = 0; for (const l of b.list) { const k = size(l.errs, CAST); for (const c of l.cells) cost += c.count[k]; }      // render/shadows.js asks what it costs to portion its work: members x count
    this._geometryInfo.push({ vertexStart: 0, vertexCount: this.corners, reservedVertexCount: this.corners, indexStart: 0, indexCount: b.index.length, reservedIndexCount: b.index.length, start: 0, count: Math.ceil(cost / b.list.length), boundingBox: null, boundingSphere: null, active: true }); this._geometryCount = 1;
    for (let i = 0; i < b.list.length; i++) this.addInstance(0); for (let i = 0; i < b.list.length; i++) this._indirectTexture.image.data[i] = i; this._indirectTexture.needsUpdate = true;
    let most = 0; for (const l of b.list) most += l.cells.length; this._multiDrawStarts = new Int32Array(most); this._multiDrawCounts = new Int32Array(most);
  }
  /** Stretches of the buffer instead of single things (batches.js, runs). Out of sight may lie between, near may not, nor what is drawn in another size: that would be there twice. */
  onBeforeRender(renderer, scene, camera) {
    if (camera?.isOrthographicCamera === true) { this.shadows(renderer, camera); return; } const { note, visibility } = this; if (note.holds(visibility, this)) { this._multiDrawCount = note.n; return; } this.fresh(); note.take(visibility, this);
  }
  fresh() {
    if (this.print) { this.stains(); return; } const { things, bytes, tier } = this, starts = this._multiDrawStarts, counts = this._multiDrawCounts; let n = 0, level = -1, from = 0, last = 0;      // every corner knows its member here, so the list has no empty lines (batches.js, dense)
    for (let i = 0; i < things.length; i++) {
      const f = things[i], r = f.r; if (!f.on || (!r.culled && r.far !== tier)) { level = -1; continue; } if (r.culled || r.far !== tier || (r.card !== undefined && r.card.shut)) continue;
      const l = f.level, { cells, seen } = f;
      for (let k = 0; k < cells.length; k++) {
        if (seen !== null && seen[k] === 0) continue; const c = cells[k], a = c.from[l], m = c.count[l]; if (m === 0) continue;
        if (l === level && a >= last && a - last <= GAP) counts[n - 1] = a + m - from; else { from = a; starts[n] = a * bytes; counts[n++] = m; level = l; } last = a + m;
      }
    }
    this._multiDrawCount = n;
  }
  /** The same for what is seen through: its things count as out of sight for everybody else (visibility.js), and nothing between them may be drawn. `this` is a stand-in here (render/shadows.js, proxyOf) that keeps the numbers of its first picture, so the stamp comes from the batch itself. */
  stains() {
    const { things, bytes } = this, starts = this._multiDrawStarts, counts = this._multiDrawCounts; let n = 0, last = -1;
    for (let i = 0; i < things.length; i++) { const f = things[i]; if (!f.on || f.shown !== f.batch.stamp) continue; for (let k = 0; k < f.cells.length; k++) { if (f.seen !== null && f.seen[k] === 0) continue; const a = f.cells[k].from[0], m = f.cells[k].count[0]; if (m === 0) continue; if (a === last) counts[n - 1] += m; else { starts[n] = a * bytes; counts[n++] = m; } last = a + m; } }
    this._multiDrawCount = n;
  }
  /** What of it throws a shadow into this map: things whose shadow nobody else draws (shade()), as coarse as a point of the map allows. `this` is a stand-in here too. */
  shadows(renderer, camera) {
    this.note.spoil();
    const { things, bytes } = this, starts = this._multiDrawStarts, counts = this._multiDrawCounts, point = (camera.right - camera.left) / (renderer.getRenderTarget()?.width || 2048), off = Math.max(CAST, point * 0.5), least = point > 0.02 ? GRAIN : 0; let n = 0, level = -1, from = 0, last = 0;
    const { planes } = _fr.setFromProjectionMatrix(_m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem, camera.reversedDepth);
    for (let i = 0; i < things.length; i++) {
      const f = things[i], r = f.r; if (!f.cast) { level = -1; continue; } if (r.radius < least || (r.card !== undefined && r.card.shut)) continue; const l = size(f.errs, off);
      for (let k = 0; k < f.cells.length; k++) {
        const c = f.cells[k], a = c.from[l], m = c.count[l]; if (m === 0) continue; const { lo, hi } = c; let out = false; for (let q = 0; q < 6; q++) { const p = planes[q], v = p.normal; if (v.x * (v.x > 0 ? hi[0] : lo[0]) + v.y * (v.y > 0 ? hi[1] : lo[1]) + v.z * (v.z > 0 ? hi[2] : lo[2]) + p.constant < 0) { out = true; break; } } if (out) continue;
        if (l === level && a >= last && a - last <= GAP) counts[n - 1] = a + m - from; else { from = a; starts[n] = a * bytes; counts[n++] = m; level = l; } last = a + m;
      }
    }
    this._multiDrawCount = n;
  }
  onBeforeShadow(renderer, object, camera, shadowCamera) { this.shadows(renderer, shadowCamera); }
  intersectsFrustum(f) { return !(this.culled && f === this.visibility.mainFrustum) && super.intersectsFrustum(f); }
}

export function createDistant(sys, W, warmup) {
  const { visibility, materials, records, batches, work } = W, off = without(sys), never = off.has('far') || !!sys.shot || sys.params.has('nobatch'), noNear = never || off.has('near'), cut = !off.has('cells'), deep = !off.has('lods'), boughs = !off.has('crowns'), few = !off.has('joined'); let grownUp = true, anew = false;
  let trees = TREES;
  const all = [], queue = new Set(), S = { pictures: 0, left: 0, read: 0, bytes: 0, first: 0, done: 0, full: 0, open: 0, begun: 0, beside: 0, own: 0, made: 0, portions: 0, longest: 0, ms: { copy: 0, look: 0, pack: 0, wait: 0, place: 0, near: 0, page: 0 } };      // ms: added up over all jobs that ran side by side
  const workers = []; let nr = 0, open = false, failed = never, full = false, stains = false; const waiting = new Map();      // full: the short shader shows everything solid
  const around = new Map(); let looked = 0, busy = false;      // room id -> {at: when it was wanted last, done}

  // ---------------------------------------------------------------- pictures and tables
  const slots = [['map', 'colour', 1, 'col'], ['normalMap', 'relief', 0.7, 'nrm'], ['orm', 'orm', 0.5, 'orm']];      // the number: how much of its sharpness counts
  const sharpness = () => Math.min(sys.settings.anisotropy ?? 4, 8);
  /** A tier: its stacks, its table with one line per material, and its materials. */
  function shelf(name, layers, sides) {
    const [c, r, o] = ['colour', 'relief', 'orm'].map((k, i) => new Stack(sys.renderer, i === 0, layers[i], sharpness(), sides[i], name)), table = new THREE.DataTexture(new Float32Array(WIDE * ROWS * 4), WIDE, ROWS, THREE.RGBAFormat, THREE.FloatType); table.name = `${name} table`; table.needsUpdate = true;
    const uniforms = { uHsFarCol: { value: c.texture }, uHsFarNrm: { value: r.texture }, uHsFarOrm: { value: o.texture }, uHsFarTab: { value: table } }, base = { color: [1, 1, 1], tint: [1, 1, 1], rough: 1, metal: 1, far: uniforms };
    materials.define({ [`${name}:plain`]: { ...base, type: 'standard' }, [`${name}:leaf`]: { ...base, type: 'foliage', alphaTest: 0.45 } }); return { name, colour: c, relief: r, orm: o, table, rows: new Map(), spare: [], lines: 0, lamps: new Set() };
  }
  let far = null, near = null, mid = null; const fine = () => (near === null ? [] : [near, mid]);
  /** Counts what the rooms need, so that the stacks are not larger than they have to be. */
  function shelves(list) {
    const need = { colour: new Set(), relief: new Set(), orm: new Set() }; for (const r of list) { const t = materials.picturesOf(r.name); if (t) for (const [slot, key] of slots) if (t[slot]) need[key].add(W.pictures?.keyOf(t[slot]) ?? t[slot].source); }
    const all = [...W.rooms.values()].every(there); far = shelf('far', ['colour', 'relief', 'orm'].map((k, i) => (all ? Math.min(need[k].size + 1 + SPARE, MOST[i]) : MOST[i])), [256, 256, 256]);      // rooms that are not there yet bring some of their own (all 21: about as many as there may be)
  }
  /** Writes the line of a material: at: where its pictures are. Returns the six numbers from uv to picture. */
  function line(T, i, r, at, uv) {
    const m = r.material, h = m.userData.hs, d = h.def, u = m.userData.u, t = materials.picturesOf(r.name), o = u.uHsOrm.value, leaf = r.type === 'foliage', D = T.table.image.data; let k = i * WIDE * 4; const put = (...a) => { for (const v of a) D[k++] = v; };
    put(m.color.r, m.color.g, m.color.b, byte(o.x) * 65536 + byte(o.y) * 256 + byte(m.metalness)); put(at.colour.layer, at.relief.layer, at.orm.layer, leaf ? u.hlTranslucency?.value ?? 0.35 : m.sheen > 0 ? m.sheen : 0); put(t?.normalMap ? d.normal ?? 1 : 0, o.w, o.z, leaf ? u.uHsLeaf?.value ?? 0 : 0);
    put(at.colour.x, at.colour.y, at.relief.x, at.relief.y); put(at.orm.x, at.orm.y, r.type === 'decal' ? m.opacity : 0.45 - m.alphaTest, 0);
    const e = m.emissive, s = d.emissive ? m.emissiveIntensity : 0, n = m.ior && d.ior ? d.ior : 0; put(e.r * s, e.g * s, e.b * s, n ? ((n - 1) / (n + 1)) ** 2 : 0.04); put(m.clearcoat ?? 0, m.clearcoatRoughness ?? 0, leaf ? u.uHsLeaf?.value ?? 0.3 : h.cloth ?? 0, h.aniso ?? 0); T.table.needsUpdate = true;
  }
  /** Lamps are switched: the light of its own of these lines. */
  function glow() { for (const T of far ? [far, ...fine()] : []) for (const row of T.lamps) { const s = row.lamp.emissiveIntensity; if (s === row.power) continue; row.power = s; waits = true; const e = row.lamp.emissive, D = T.table.image.data, k = (row.nr * WIDE + 5) * 4; D[k] = e.r * s; D[k + 1] = e.g * s; D[k + 2] = e.b * s; T.table.needsUpdate = true; } }
  const lit = (T, row, r) => { if (!r.material.userData.hs.def.emissive) return; row.lamp = r.material; row.power = r.material.emissiveIntensity; T.lamps.add(row); };
  /** What has the same line: the material, and the group of lamps it shines with. */
  const lineOf = (r) => { const i = r.material.userData.hs; return i.def.emissive ? `${r.name}|${i.group ?? ''}` : r.name; };
  const NONE = { layer: 0, x: 1, y: 1 }, FLAT = [1, 0, 0, 0, 1, 0], uvOf = (t) => { const x = t?.map ?? t?.normalMap ?? t?.orm; if (!x) return FLAT; const e = x.matrix.elements; return [e[0], e[3], e[6], e[1], e[4], e[7]]; };
  /** The line of a material in the far table: {nr, m: uv to picture, texels}. null: something of it does not fit in here. */
  function rowFar(r) {
    const name = lineOf(r), { rows } = far; if (rows.has(name)) return rows.get(name); const no = () => { rows.set(name, null); return null; }, t = materials.picturesOf(r.name); if (rows.size >= ROWS) return no(); const at = {}; let texels = 0;
    for (const [slot, key, weight] of slots) { const x = t?.[slot]; if (!x) { at[key] = NONE; continue; } if (x.format !== BC7) return no(); const p = far[key].add(W.pictures?.keyOf(x) ?? x.source, W.pictures ? W.pictures.small(x) : x.mipmaps); if (!p) return no(); at[key] = p; texels = Math.max(texels, weight / p.texels); S.pictures++; }
    const row = { nr: rows.size, m: uvOf(t), texels: texels > 0 ? 1 / texels : 0, live: true, loss: 0, lamp: null, power: 0 }; line(far, row.nr, r, at); lit(far, row, r); rows.set(name, row); return row;
  }
  /** The same in the near table. Its pictures are ordered, live says that they are there. loss: 1 / points along one picture of what had to be made smaller, 0 = nothing. users: rooms that need it. */
  function rowNear(near, r, room) {
    const name = lineOf(r), { rows } = near, old = rows.get(name), rank = covers(r); if (old !== undefined) { if (old !== null) { old.users.add(room); for (const p of old.shelf) if (p.rank < rank) p.rank = rank; } return old; } const no = () => { rows.set(name, null); return null; }, t = materials.picturesOf(r.name), d = r.material.userData.hs.def, want = [];
    for (const [slot, key, weight, file] of slots) { const x = t?.[slot]; if (!x) continue; if (x.format !== BC7 || !/\.ktx2$/i.test(d[file] ?? '')) return no(); want.push([key, weight, d[file]]); }
    const i = near.spare.length ? near.spare.pop() : near.lines < ROWS ? near.lines++ : -1; if (i < 0) return no(); const row = { nr: i, m: uvOf(t), texels: 0, live: false, loss: 0, users: new Set([room]), shelf: [], name, lamp: null, power: 0 }; rows.set(name, row); lit(near, row, r); const at = { colour: NONE, relief: NONE, orm: NONE }; let missing = want.length, full = false;
    const done = () => { if (missing > 0 || rows.get(name) !== row || full) return; let loss = 0; for (const [key, weight] of want) if (at[key].smaller) loss = Math.max(loss, weight / at[key].texels); row.loss = loss; line(near, i, r, at); row.live = true; };
    for (const [key, weight, path] of want) { const p = picture(near[key], path, rank); if (!p) { full = true; S.full++; continue; } p.users.add(row); row.shelf.push(p); p.ready.then((x) => { if (!x) { full = true; return; } at[key] = x; missing--; done(); }); }
    done(); return row;
  }
  /** A picture of the near tier: read and unpacked beside the page, sent in one piece per picture of the screen. */
  function picture(stack, path, rank) {
    let p = stack.known.get(path); if (p) { if (p.rank < rank) p.rank = rank; return p; } const layer = stack.take(); if (layer < 0) return null;
    p = { layer, stack, path, rank, users: new Set(), gone: false, x: 1, y: 1, texels: 0, smaller: false, ready: null }; stack.known.set(path, p);
    p.ready = reading(p, () => (p.gone ? null : ask({ kind: 'picture', url: new URL(`/build/${path}`, location.href).href, most: stack.side }, [], 1))).then(async (o) => {
      if (p.gone || !o || !stack.fits(o.mips[0].width, o.mips[0].height)) return null; const m = o.mips[0]; p.x = m.width / stack.side; p.y = m.height / stack.side; p.texels = Math.sqrt(m.width * m.height); p.smaller = o.smaller; S.read++; S.bytes += m.data.byteLength * 4 / 3;
      await own((function* () { if (!p.gone) for (const w of stack.writing(layer, o.mips, sys.budget)) { if (p.gone) return; yield w; } yield; })(), () => p.rank > 0.4, 'picture'); return p.gone ? null : p;
    }).catch((e) => { if (!S.told) { S.told = true; sys.report('distant, picture', e); } return null; }); return p;
  }
  /** How much of the view this covers, about: the floor, the ceiling and the worktop have their pictures first, not the spoon in a drawer. Until then each of them is a call of its own. */
  const covers = (r) => { const d = r.center.distanceTo(sys.camera.position); return (r.culled ? 0.3 : 1) * r.radius / Math.max(d - r.radius * 0.7, 0.5); };
  const line_ = []; let hands = 0;      // pictures under way at the same time
  const reading = (p, fn) => new Promise((ok, no) => { line_.push([p, fn, ok, no]); hurry(); });
  function hurry() { while (hands < 6 && line_.length) { let k = 0; for (let i = 1; i < line_.length; i++) if (line_[i][0].rank > line_[k][0].rank) k = i; const [, fn, ok, no] = line_.splice(k, 1)[0]; hands++; Promise.resolve(fn()).then(ok, no).finally(() => { hands--; hurry(); }); } }
  /** This room does not need its lines any more: what nobody else uses gives its layers back. */
  function release(room) { for (const T of fine()) let_(T, room); }
  function let_(near, room) {
    for (const [name, row] of near.rows) { if (row === null) { near.rows.delete(name); continue; } if (!row.users.delete(room) || row.users.size) continue; near.rows.delete(name); near.lamps.delete(row); near.spare.push(row.nr); row.live = false; for (const p of row.shelf) { p.users.delete(row); if (!p.users.size && !p.gone) { p.gone = true; p.stack.known.delete(p.path); p.stack.spare.push(p.layer); } } }
  }

  // ---------------------------------------------------------------- what may go
  const SORTS = new Set(['standard', 'fabric', 'foliage', 'emissive']);
  const kindOf = (r) => { const m = r.material; return r.type === 'decal' ? 'print' : r.type === 'foliage' || m.side !== THREE.FrontSide || m.alphaTest > 0 ? 'leaf' : 'plain'; };      // cloth too: the short shader, which draws all of this, has no sheen. leaf: seen from both sides, with holes
  /** The same in another place and size, but of the sorts that such a batch can show. */
  function able(r) {
    const m = r.material, i = m?.userData?.hs; if (!i || r.custom || r.mix || r.own || !r.shown || r.mesh.material !== m || i.unique || !batches.simple(r)) return false; const d = i.def, leaf = i.type === 'foliage';
    if (i.type === 'decal') return stains && m.transparent && !r.batched && !(m.alphaTest > 0) && !d.emissive && !d.emit && !i.group && m.blending === THREE.NormalBlending && r.mesh.matrixWorld.determinant() > 0;
    if (full) return !m.transparent && SORTS.has(i.type) && !d.emit && r.mesh.matrixWorld.determinant() > 0; if (i.group || m.transparent) return false;
    return (leaf || i.type === 'standard' || i.type === 'fabric') && !d.emissive && !d.emit && !(d.clearcoat > 0) && !d.sheenTint && !(i.cloth > 0) && !(i.aniso > 0) && !i.glow && !i.light?.gate && (leaf || (m.side === THREE.FrontSide && !(m.alphaTest > 0))) && r.mesh.matrixWorld.determinant() > 0;
  }
  const groupOf = (r) => { const i = r.material.userData.hs; return `${kindOf(r)}|${i.mode}|${i.mode === 'env' ? '' : i.light?.key ?? ''}`; };
  /** Who draws it now: things of one batch or flock with the same look are one call at best. */
  const caller = (r) => (r.batched && r.batch ? r.batch : r);
  const settled = (r, now) => !(r.kind === 'prop' && now - r.changedAt < 1000 && r.changedAt > 0);

  // ---------------------------------------------------------------- a room
  /** lane 0: the shapes, by whoever has least to do, 1: the pictures, which have a worker of their own. */
  let forging = null;      // app/far.mjs: gets the jobs instead of a worker
  function ask(job, move, lane = 0) {
    if (forging !== null) return forging(job);
    const hands = Math.max(1, Math.min(HANDS, Math.floor((navigator.hardwareConcurrency ?? 4) / 3))); let k = 0; if (lane === 0) { k = 1; for (let i = 2; i <= hands; i++) if ((workers[i]?.jobs ?? 0) < (workers[k]?.jobs ?? 0)) k = i; }
    const worker = (workers[k] ??= (() => { const w = new Worker(new URL('./distant_worker.js', import.meta.url), { type: 'module' }); w.jobs = 0; w.onmessage = ({ data }) => { w.jobs--; const q = waiting.get(data.id); waiting.delete(data.id); if (!q) return; const f = data.facts; if (f) { S.beside += f.beside; S.own += f.own; S.made += f.made; S.ms.look += f.look; S.ms.pack += f.pack; } if (data.error) q.no(new Error(data.error)); else q.ok(data.out); }; w.onerror = (e) => { for (const q of waiting.values()) q.no(new Error(e.message || 'distant_worker.js')); waiting.clear(); }; return w; })());
    return new Promise((ok, no) => { waiting.set(++nr, { ok, no }); worker.jobs++; worker.postMessage({ id: nr, job }, move); });
  }
  /** fn for all of them, a few at the same time, in their order. */
  const together = (list, many, fn) => { let at = 0; return Promise.all(Array.from({ length: Math.min(many, list.length) }, async () => { while (at < list.length) await fn(list[at++]); })); };
  /** Does it mirror so sharply that one sees when the light on it turns? */
  const shiny = (r, far) => { const m = r.material, o = m.userData.u.uHsOrm.value, least = Math.min(o.x, o.y); return m.clearcoat > 0 || (least < (far ? 0.4 : 0.42) && !(far && least <= 0.02 && /^(homes|yard|site|out|dt|dsk|garage|kid|office|clo|ins|kd|ls|green|study|produce|cabinetry_seat|brick|shm)_/.test(r.name))); };      // least 0.02: a picture says how rough it is, and here nobody knows what stands in it. The palettes of houses, garden and small things are matt but for a few points of them, and far away nobody sees the light turn on those: they had no coarser size at all
  /** Copies the shapes of one group for the worker, a few per picture. */
  function* gather(list, rowOf, cell, least) {
    const shapes = [], known = new Map(), parts = [], things = [], move = new Set(); let t = performance.now();
    for (const r of list) {
      if (performance.now() - t > STEP) { yield; t = performance.now(); } if (!able(r) || !r.mesh.geometry?.attributes.position) continue; if (rowOf === rowFar && sys.budget && !far.rows.has(lineOf(r))) while (!sys.budget.room(180000)) yield 'wait'; const row = rowOf(r), g = r.mesh.geometry; if (!row) { S.left++; continue; } let i = known.get(g);
      if (i === undefined) {
        const t = tight(g), a = (k) => { const x = t.attributes[k]; if (!x) return null; const own = x !== g.attributes[k], array = own ? x.array : x.array.slice(0, x.count * x.itemSize); move.add(array.buffer); return { array, size: x.itemSize, norm: x.normalized }; }, ix = g.index?.array.slice(0, g.index.count) ?? null; if (ix) move.add(ix.buffer);
        known.set(g, (i = shapes.length)); shapes.push({ pos: a('position'), nor: a('normal'), uv: a('uv'), uv1: a('uv1'), index: ix, count: t.attributes.position.count });
      }
      parts.push({ g: i, m: row.m, scale: r.mesh.matrixWorld.getMaxScaleOnAxis(), texels: row.texels, least, whole: r.type === 'decal', leaf: r.type === 'foliage' && !(r.material.userData.hs.def.translucency === 0 && /^(homes|site)_/.test(r.name)), crown: boughs && r.type === 'foliage' && r.material.alphaTest > 0 && BOUGHS.test(r.material.userData.hs.def.col ?? ''), gloss: shiny(r, rowOf === rowFar), cell: cut ? cell : 0 }); things.push({ r, geo: g, row });
    }
    return { shapes, parts, things, move: [...move] };
  }
  // Work on the page's own thread, in portions, once per picture (update). Not with the rooms that are being loaded (work.js): there it waited for minutes in a line of jobs that share 1.5 ms while a picture
  // takes long, and the batches are what makes it short. ?no=own_turn: as it was.
  const turns = [], shared = off.has('own_turn'); let turned = 0, ticking = 0;
  function spend(ms) {
    const t0 = (turned = performance.now()), end = t0 + ms; let now = t0, waits = 0;      // waits: jobs that have nothing to do until the next picture
    while (turns.length) {
      let j = turns[0]; const t1 = now; if (!j.begun) { for (let i = 1; i < turns.length && !j.seen(); i++) if (turns[i].seen()) { j = turns.splice(i, 1)[0]; turns.unshift(j); } j.begun = true; } let r;
      try { r = j.gen.next(); } catch (e) { turns.shift(); j.no(e); continue; } if (r.done) { turns.shift(); j.ok(r.value); } else if (r.value === 'wait') { if (turns.length > 1) turns.push(turns.shift()); if (++waits >= turns.length) { now = performance.now(); break; } } now = performance.now(); if (now - t1 > S.longest) { S.longest = now - t1; S.slowest = j.what; } if (now >= end) break;
    }
    S.ms.page += now - t0; S.portions++;
  }
  /** Goes on while there are no pictures (a hidden tab). */
  function tick() { ticking = 0; if (!turns.length) return; if (performance.now() - turned > 250) spend(20); ticking = setTimeout(tick, 100); }
  const own = (gen, seen, what) => (shared || !(sys.loop?.frames > 0) ? (work.run && seen() ? work.run(gen, seen) : work.idle(gen)) : new Promise((ok, no) => { turns.push({ gen, ok, no, seen, what, begun: false }); if (!ticking) ticking = setTimeout(tick, 100); }));
  const step = (room, gen, what) => own(gen, () => inSight(room), what);
  /** Makes the batches of one tier for a room. live(): false when nobody wants them any more. */
  async function build(room, tier, live) { S.open++; try { await make(room, tier, live); } finally { S.open--; } }
  async function make(room, tier, live = () => true) {
    const recs = records.byRoom.get(room.id); if (failed || !recs?.length || !room.group) return; const sets = new Map(), now = performance.now(), side = tier === 1 ? 'far' : 'near', fine = tier === 2;
    for (const r of recs) { if (r.fars?.[side] || !able(r) || !settled(r, now)) continue; const k = groupOf(r); let s = sets.get(k); if (!s) sets.set(k, (s = [])); s.push(r); }
    const jobs = [];
    for (const [key, list] of sets) {
      if (new Set(list.map(caller)).size < LEAST && !list.some((r) => (r.mesh.geometry.index?.count ?? 0) > LONELY * 3)) continue; const kind = key.split('|')[0]; for (const r of list) r.spot = placeOf(r.center);
      if (kind === 'print') list.sort((a, b) => (a.name < b.name ? 1 : a.name > b.name ? -1 : a.spot - b.spot)); else list.sort((a, b) => (a.radius > LARGE ? 1 : 0) - (b.radius > LARGE ? 1 : 0) || a.spot - b.spot);
      let part = [], n = 0; for (const r of list) { const c = r.mesh.geometry.attributes.position.count; if (part.length && n + c > PORTION) { jobs.push([key, part, n]); part = []; n = 0; } part.push(r); n += c; } if (part.length) jobs.push([key, part, n]);
    }
    const piles = new Map(); jobs.forEach((j, nr) => { j.push(nr); const p = piles.get(j[0]) ?? { left: 0, got: [] }; p.left++; piles.set(j[0], p); });      // of every kind: jobs under way, and what came back: [buffers, things, number of the job]
    const bring = async (pile, key, list, nr) => {
      const [kind, mode] = key.split('|'), T = mode === 'lm' ? near : mid; if (!live() || !room.group) return;
      let t = performance.now(); const lap = (k) => { const n = performance.now(); S.ms[k] += n - t; t = n; }, sent = await step(room, gather(list, fine ? (r) => rowNear(T, r, room.id) : rowFar, fine ? NEAR_CELL : FAR_CELL, fine ? FINE : OFF), 'gather'); lap('copy'); if (!live() || !sent.parts.length || !room.group) return;
      const out = await ask({ kind: 'pack', room: room.id, shapes: sent.shapes, parts: sent.parts, light: mode === 'lm', fine, steps: fine ? NEAR_STEPS : FAR_STEPS, most: fine ? NEAR_MOST : undefined }, sent.move); lap('wait'); for (const b of out) pile.got.push([b, sent.things, nr]);
    };
    await together(jobs.sort((a, b) => b[2] - a[2]), HANDS, async ([key, list, , nr]) => {      // the largest first, so that nobody waits for one at the end
      const pile = piles.get(key), [kind, mode] = key.split('|'), name = fine ? (mode === 'lm' ? near : mid).name : 'far'; try { await bring(pile, key, list, nr); } finally { pile.left--; } if (pile.left > 0 || !live() || !room.group) return;
      const ones = await joined(pile.got, tier === 1 && kind === 'plain'), t = performance.now(); for (const [b, things] of ones) { if (!live()) return; await step(room, place(room, key, b, things, tier, kind === 'print' ? `${name} print` : name), 'place'); } S.ms.place += performance.now() - t;
    });
  }
  /** Buffers of one kind as few as may be (distant_pack.js, join), put together beside the page. got: [[buffers, things, number of the job]]. casts: they throw shadows. */
  async function joined(got, casts) {
    got.sort((a, b) => a[2] - b[2]); if (!few || got.length < 2) return got; const heaps = []; let heap = null, corners = 0, cost = 0;
    for (const g of got) { const n = g[0].pos.length / 3; let c = 0; if (casts) for (const l of g[0].list) { const k = size(l.errs, CAST); for (const q of l.cells) c += q.count[k]; } if (heap === null || corners + n > JOIN || cost + c > SLICE) { heaps.push((heap = [])); corners = cost = 0; } heap.push(g); corners += n; cost += c; }
    return Promise.all(heaps.map(async (l) => { if (l.length === 1) return l[0]; const things = [], at = new Map(); for (const [, t] of l) if (!at.has(t)) { at.set(t, things.length); for (const x of t) things.push(x); } S.joined = (S.joined ?? 0) + l.length - 1; return [await ask({ kind: 'join', list: l.map(([b, t]) => [b, at.get(t)]) }, l.flatMap(([b]) => [b.pos, b.nor, b.uv, b.uv1, b.member, b.index].filter(Boolean).map((a) => a.buffer))), things]; }));
  }
  /** What came back becomes a batch of the room. It is not drawn before its shader is there. */
  function* place(room, key, b, things, tier, shelf) {
    if (!room.group || failed) return; const first = b.list.map((x) => things[x.part].r).find((r) => r.material && groupOf(r) === key && able(r)); if (!first) return; const i = first.material.userData.hs, side = tier === 1 ? 'far' : 'near';
    const print = shelf.endsWith(' print'), m = materials.get(print ? `${shelf.slice(0, -6)}:plain` : `${shelf}:${key.split('|')[0]}`, { mode: i.mode, light: i.mode === 'env' ? null : i.light }), o = new Sheet(b, print ? stainOf(m) : m, visibility, tier); o.print = print; o.name = `${shelf} ${room.id} ${key}`; o.key = key; o.userData.room = room.id; let t0 = -1e9;
    for (let k = 0; k < b.list.length; k++) {
      if (performance.now() - t0 > STEP) { yield; if (!room.group || failed) { empty(o); return; } t0 = performance.now(); } const x = b.list[k], t = things[x.part], r = t.r, cells = x.cells.map((c) => ({ box: c.box, from: c.from, count: c.count, lo: null, hi: null })), flat = new Float64Array(cells.length * 6), f = { r, geo: t.geo, row: t.row, batch: o, nr: k, cells, flat, seen: cells.length > 1 ? new Uint8Array(cells.length) : null, size: tier === 1 ? x.size * ((t.geo.index?.count ?? 0) > HEAVY * 3 ? SOFT : 1) : 0, wide: x.wide, errs: Float64Array.from(deep ? x.errs : x.errs.slice(0, 1)), level: 0, steady: x.steady === true && deep, last: 0, lo: null, hi: null, on: false, cast: false, shown: 0, was: false, lamp: i.glow || r.material?.userData.hs?.glow ? r.material : null };
      cells.forEach((c, q) => { c.lo = flat.subarray(q * 6, q * 6 + 3); c.hi = flat.subarray(q * 6 + 3, q * 6 + 6); }); o.things.push(f); o.setColorAt(k, _k.set(t.row.nr, 0, 0, 1)); if (!r.material || r.mesh.hsRec !== r) continue; const s = (r.fars ??= { r, geo: t.geo, far: null, near: null, changed: 0, past: [], cast: false, dark: false }); if (s[side] === null && s.geo === t.geo && !queue.has(s) && fits(f)) { s[side] = f; seat(f); }
    }
    bound(o); if (print) { o.layers.mask = 0; o.renderOrder = -1; }      // before all glass, as the letters of the flocks (crowd.js): a stain behind a pane does not lie on it
    o.casts = tier === 1 && !print && i.mode !== undefined && key.startsWith('plain') && !off.has('cast');      // it throws its shadow from when its corners are on the card: until then the things do so themselves (below)
    room.group.add(o); rest(o); o.updateMatrixWorld(true); all.push(o);
    Promise.resolve(print ? built(o) : warmup.one(o)).then(() => { o.ready = true; if (!o.casts || o.parent === null || failed) return; o.castShadow = true; flipped.add(o); for (const f of o.things) if (f.on) shade(f, true); }).catch((e) => sys.report('distant', e));
  }
  /** The material of a batch of stains: the short shader with one output, with the light of the place that m has. */
  const inks = new Map(); let text = null;
  function stainOf(m) {
    let q = inks.get(m); if (q) return q; const quick = sys.render.parts.quick, card = quick.card(m), base = card.short[2] ?? quick.make(card, 2); quick.dress(card, base); text ??= (() => { const a = Quick.prototype.raw.hsFar.call(quick, 0, 1); return richer(a.vertexShader, a.fragmentShader, true); })();
    q = new THREE.ShaderMaterial({ name: 'short, stains', vertexShader: text[0], fragmentShader: text[1], defines: { Q_FAR: '' }, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }); q.uniforms = base.uniforms; q.userData.renderInternal = q.userData.hlOutputs = true; inks.set(m, q); return q;
  }
  /** Its shader is there, and the list of what is seen through knows the batch. */
  async function built(o) { const r = sys.renderer, old = r.getRenderTarget(); let p; try { r.setRenderTarget(sys.render.parts.quick.tiny); p = r.compileAsync(o, sys.camera, new THREE.Scene()); } finally { r.setRenderTarget(old); } await p; await new Promise((ok) => { setTimeout(ok, SHOWN); }); }
  const fits = (f) => { const r = f.r; return able(r) && r.mesh.geometry === f.geo && groupOf(r) === f.batch.key; };
  function seat(f) { const m = f.r.mesh; f.batch.setMatrixAt(f.nr, m.matrixWorld); for (const c of f.cells) { const b = c.box; _b.min.set(b[0], b[1], b[2]); _b.max.set(b[3], b[4], b[5]); _b.applyMatrix4(m.matrixWorld); _b.min.toArray(c.lo); _b.max.toArray(c.hi); } if (f.steady) { f.lo = [0, 1, 2].map((k) => Math.min(...f.cells.map((c) => c.lo[k]))); f.hi = [0, 1, 2].map((k) => Math.max(...f.cells.map((c) => c.hi[k]))); } f.on = true; }
  function bound(o) { const box = (o.boundingBox ??= new THREE.Box3()).makeEmpty(); for (const f of o.things) if (f.on) for (const c of f.cells) box.expandByPoint(_v.fromArray(c.lo)).expandByPoint(_v.fromArray(c.hi)); if (box.isEmpty()) box.expandByPoint(_v.set(0, 0, 0)); o.boundingSphere = box.getBoundingSphere(o.boundingSphere ?? new THREE.Sphere()); }

  // ---------------------------------------------------------------- shadows
  /**
   * From now on this batch throws its shadow, or no longer. Things of the house that draw themselves lose their castShadow meanwhile (they are not even looked at then), members of batches and
   * flocks are left out there (batches.js, shaded()): their key asks for castShadow. What does not throw one itself does not get one here.
   */
  let casting = true, dimmed = 0;
  function shade(f, on) {
    const r = f.r, s = r.fars; if (on) {
      if (!casting || !f.batch.casts || !f.batch.castShadow || f.cast || !f.on || !s || s.far !== f || !r.mesh.castShadow || f.errs[0] > CAST * 2.5) return; f.cast = s.cast = true; if (!r.batch && r.kind !== 'prop') { s.dark = true; r.mesh.castShadow = false; flipped.add(r.mesh); } return;
    }
    if (!f.cast) return; f.cast = false; if (!s) return; s.cast = false; if (s.dark) { s.dark = false; r.mesh.castShadow = true; flipped.add(r.mesh); } if (r.batch?.dark) bright(r.batch);
  }
  function bright(b) { b.dark = false; b.castShadow = true; flipped.add(b); }
  /** Batches and flocks whose members all have their shadow from here need not be asked for it, until one leaves (at once) or one comes that has none (here). */
  function dim() {
    for (const b of batches.batches) { if (b.clear || !(b.dark || b.castShadow) || !b.recs.length) continue; let need = false, any = false; for (const r of b.recs) if (r?.batched) { any = true; if (!(r.fars?.cast) && !r.card?.shut) { need = true; break; } } if (b.dark ? need : any && !need) { if (b.dark) bright(b); else { b.dark = true; b.castShadow = false; flipped.add(b); } } }
  }

  // ---------------------------------------------------------------- coming and going
  /** It changed: it draws itself from this picture on. */
  function leave(r) { const s = r.fars; if (!s) return; if (s.far) { shade(s.far, false); s.far.on = false; } if (s.near) s.near.on = false; r.far = 0; visibility.loose = true; s.changed = performance.now(); queue.add(s); }
  function drop(r) { const s = r.fars; if (!s) return; if (s.far) { shade(s.far, false); s.far.on = false; } if (s.near) s.near.on = false; r.far = 0; visibility.loose = true; r.fars = null; queue.delete(s); }
  function update() {
    if (turns.length) { const B = sys.budget, much = turns.some((j) => j.seen()) ? (sys.loop?.ms > 40 ? PART_LONG : PART) : PART_LATER, late = performance.now() - turned > HUNGRY, ms = B?.moving ? Math.max(Math.min(much, B.left()), late ? STEP : 0) : much; if (!B?.moving || (ms > 0.5 && (late || B.ready()))) { const t = performance.now(); spend(ms); B?.spend('stand-ins', performance.now() - t); } } const now = performance.now(); glow(); if (near !== null && now - looked > LOOK) { looked = now; tend(now); } if (now - swept > LATE) { swept = now; sweep(now); } if (now - dimmed > LATE) { dimmed = now; dim(); } if (!queue.size) return; for (const s of queue) if (s.r.batch?.dark && s.r.batched && !s.cast) bright(s.r.batch);      // it came to rest in a batch that throws no shadow because all others in it have theirs from here: until dim() looked again it had none
    const full = new Set(); let n = 0;
    for (const s of queue) {
      if (n >= 40) break; if (s.r.fars !== s) { queue.delete(s); continue; } if (now - s.changed < REST) continue; queue.delete(s); if (s.r.mesh.geometry !== s.geo) { drop(s.r); continue; }
      // another light (a room beside it has come, a drawer beside a doorway is open) or another material: its place there is of no use now, sweep() finds it a new one. The old one is kept in mind: it may come back to it
      for (const side of ['far', 'near']) {
        let f = s[side]; if (f && !fits(f) && able(s.r)) { if (s.past.length > 3) s.past.shift(); s.past.push(f); f = s[side] = null; s.r.tries = 0; }
        if (!f) { const i = s.past.findIndex((p) => p.batch.parent !== null && (p.batch.tier === 1) === (side === 'far') && p.row.nr >= 0 && fits(p)); if (i >= 0) f = s[side] = s.past.splice(i, 1)[0]; }
        if (f && fits(f)) { seat(f); if (side === 'far') shade(f, true); full.add(f.batch); n++; }
      }
      if (!s.far && !s.near && !s.past.length) s.r.fars = null;
    }
    for (const o of full) bound(o);
  }
  const forget = batches.forget, remove = batches.remove;
  function empty(o) { const side = o.tier === 1 ? 'far' : 'near'; for (const f of o.things) { shade(f, false); f.on = false; const r = f.r, s = r.fars; if (!s || s[side] !== f) continue; s[side] = null; if (r.far === o.tier) { r.far = 0; visibility.loose = true; } if (!s.far && !s.near) drop(r); } o.removeFromParent(); o.dispose(); }
  function clean(id, tier) { for (let i = all.length - 1; i >= 0; i--) { const o = all[i]; if (o.userData.room !== id || (tier && o.tier !== tier)) continue; all.splice(i, 1); empty(o); } }
  batches.forget = (r) => { drop(r); return forget(r); };
  const taken = batches.taken; if (taken) batches.taken = (r) => { taken(r); if (r.batch.dark && !r.fars?.cast) bright(r.batch); };      // the same for one that a flock takes in (crowd.js)
  batches.remove = (room) => { for (let i = all.length - 1; i >= 0; i--) if (all[i].parent === room.group && all[i].userData.room !== room.id) { const o = all[i]; all.splice(i, 1); for (const f of o.things) f.r.tries = 0; empty(o); } clean(room.id); if (near !== null && around.has(room.id)) { around.delete(room.id); release(room.id); } return remove(room); };
  records.distant = D();

  // ---------------------------------------------------------------- the rooms around the person
  const wants = (room) => { const V = visibility, home = V.cameraRoom; if (!room.loaded || !room.group || !(V.visibleRooms.has(room.id) || (room.exterior && V.visibleOutside))) return false; if (room.exterior) return home === null; const d = room.aabb.distanceToPoint(sys.camera.position); return room.id === home || d < AROUND || (d < REACH && (around.has(room.id) || roomy())); };
  /** A third of the layers of every near stack is free. */
  const roomy = () => fine().every((T) => [T.colour, T.relief, T.orm].every((s) => s.room * 3 > s.layers));
  function tend(now) {
    if (failed || !open || !S.first || (now - S.first < PATIENT && [...W.rooms.values()].some((r) => !there(r) && inSight(r)))) return; let next = null, gap = Infinity;
    for (const room of W.rooms.values()) { if (!wants(room)) continue; const a = around.get(room.id); if (a) { a.at = now; continue; } const d = room.id === visibility.cameraRoom ? -1 : room.aabb.distanceToPoint(sys.camera.position); if (d < gap) { gap = d; next = room; } }
    if (busy) return; for (const [id, a] of around) if (a.done && now - a.at > KEEP && (next || around.size > 5)) { around.delete(id); clean(id, 2); release(id); break; }      // one after the other
    if (!next) return; const a = { at: now, done: false }; around.set(next.id, a); busy = true; const t0 = performance.now();
    build(next, 2, () => around.get(next.id) === a).catch((e) => { sys.report('distant, near', e); closeNear(); }).finally(() => { a.done = true; busy = false; S.ms.near += performance.now() - t0; });
  }
  // Loose things outdoors belong to no room (records.js: 'outside'), and many a thing comes to rest only after the batches of its room were made: they get batches of their own later
  let swept = 0, turn = 0, sweeping = false;
  const open_ = () => [...W.rooms.values()].find((r) => r.exterior && r.loaded && r.group);
  function sweep(now) {
    if (sweeping || busy || failed || !S.done || work.busy?.()) return; const ids = [...records.byRoom.keys()]; if (!ids.length) return; const id = ids[turn++ % ids.length], room = W.rooms.get(id), home = room ?? open_(); if (!home?.loaded || !home.group) return;
    const inNear = near !== null && around.get(id)?.done, wait = (r, side) => !(r.fars && r.fars[side]) && !((r.tries ?? 0) >= 3) && able(r) && now - (r.changedAt || 0) > CALM;
    for (const [side, tier] of inNear ? [['far', 1], ['near', 2]] : [['far', 1]]) {
      const list = records.byRoom.get(id).filter((r) => wait(r, side) && !(r.fars && queue.has(r.fars))); if (list.length < 2) continue;
      sweeping = true; const a = around.get(id); build({ id, group: home.group }, tier, () => (tier === 1 ? !!home.group : around.get(id) === a)).catch((e) => sys.report('distant, late', e)).finally(() => { sweeping = false; for (const r of list) if (!(r.fars && r.fars[side])) r.tries = (r.tries ?? 0) + 1; }); return;
    }
  }
  function closeNear() { near = mid = null; for (const o of [...all]) if (o.tier === 2) { o.ready = false; for (const f of o.things) f.on = false; } }

  // ---------------------------------------------------------------- start
  /** The room one stands in is there: its batches are made, then those of the others as they come, what is in sight first. */
  async function start() {
    if (open || failed || sys.first) return;      // sys.first: the small house is still shown (start/first.js), nobody would see any of it. look() below asks again every second
    open = true; S.begun = Math.round(performance.now()); await new Promise((ok) => { setTimeout(ok, 300); });
    try {
      full = learned && !off.has('rich') && !!sys.render?.parts?.quick?.on; stains = full && !off.has('stains'); const list = []; for (const r of records.all()) if (able(r)) list.push(r); shelves(list); const q = NEAR[sys.quality] ?? (sys.quality === 'ultra' ? null : NEAR.medium), later = [];
      const first = []; for (const r of relief([...W.rooms.values()])) if (there(r)) (inSight(r) ? first : later).push(r); await together(first, 2, (r) => (r.loaded ? build(r, 1) : null));
      if (!noNear && q) { near = shelf('near', q.layers, [1024, 1024, 512]); mid = shelf('mid', q.mid, [512, 512, 256]); } S.first = Math.round(performance.now());
      await together(later, 2, (r) => (r.loaded ? build(r, 1) : null)); S.done = Math.round(performance.now());
    } catch (e) { fail(e); }
  }
  /** What saves the most calls for its corners comes first: a kitchen of a hundred materials is done while the leaves of the garden (few materials, a third of all corners) would still be under way. Until then everything draws itself, three times as many calls (?no=relief: in the order of the house). */
  function relief(rooms) {
    if (off.has('relief')) return rooms; const worth = new Map(rooms.map((r) => { const looks = new Set(); let n = 1; for (const x of records.byRoom.get(r.id) ?? []) { looks.add(x.material); n += x.mesh.geometry?.attributes.position?.count ?? 0; } return [r, looks.size / n]; })); return rooms.sort((a, b) => worth.get(b) - worth.get(a));
  }
  /** Everything knows this room (world/index.js; without such a word: it is in the scene). */
  const there = (r) => r.ready ?? r.loaded;
  const inSight = (r) => visibility.visibleRooms.has(r.id) || (r.exterior && visibility.visibleOutside);
  function fail(e) { failed = true; for (const o of all) { o.ready = false; for (const f of o.things) { shade(f, false); f.on = false; f.r.far = 0; } } visibility.loose = true; sys.report('distant', e); }
  /** Begins as soon as the room one stands in is there and somebody sees pictures of it; rooms that come later are done when they come. On a busy machine it took minutes until the last one in sight was there. */
  const early = () => { if (!open && sys.loop?.frames > 30 && ((visibility.cameraRoom && there(W.rooms.get(visibility.cameraRoom) ?? {})) || [...W.rooms.values()].every((r) => there(r) || !inSight(r)))) start(); };
  if (!never) { let n = 0; const look = () => { if (open || failed || n++ > 600) return; early(); setTimeout(look, 1000)?.unref?.(); }; setTimeout(look, 1000)?.unref?.(); sys.events.on('loaded', start); sys.events.on('room', (room) => { if (open && far && room?.loaded) build(room, 1).catch(fail); else early(); }); }

  // ---------------------------------------------------------------- every picture
  // For visibility.js: after pick() `slack` is how many metres the eye may go before the answer can be another one (0: ask again in the next picture) and `piece` what draws it. age goes up when the sizes that count have changed. waits: a crown is not yet as it should be, or a lamp was switched.
  let slack = 0, piece = null, age = 0, held = 0, waits = false, mainCoarse = 0, mainSharp = 0;
  let ex = 0, ey = 0, ez = 0, coarse = 0, sharp = 0, tree = 0, stamp = 0, swapped = -1;      // eye; metres a point may cover one metre away, squared: far, near, crowns; number of the picture, and of the last in which a crown changed its size, -1: all of them may
  /** eye, height of the picture / (2 tan(half the angle)) in points of the canvas and in points that are really drawn, still: nobody moves. */
  function begin(eye, canvas, drawn, still, own = true) {
    if ((eye.x - ex) ** 2 + (eye.y - ey) ** 2 + (eye.z - ez) ** 2 > 0.25 || anew) { swapped = -1; anew = false; } else if (swapped < 0) swapped = stamp;      // somewhere else at once, or the eye of a probe or a mirror: everything has its right size at once
    ex = eye.x; ey = eye.y; ez = eye.z; waits = false; if (own && (Math.abs(drawn - held) > held * 0.03 || drawn >= canvas)) held = drawn; const p = still ? canvas : Math.min(own ? held : drawn, canvas), q = sys.settings.far ?? [1, 1.6], n = (NEAR[sys.quality] ?? NEAR.medium).reach, k = still ? 0 : 1; coarse = (q[k] / p) ** 2; sharp = (n[k] / p) ** 2; tree = (trees / canvas) ** 2; if (own && (coarse !== mainCoarse || sharp !== mainSharp)) { mainCoarse = coarse; mainSharp = sharp; age++; }
    stamp++; for (const o of all) { o.culled = true; o.stamp = stamp; }
  }
  /** Which of its pieces are in view (P: four planes, or four for every window one looks through, or null), and the distance of the nearest one, squared. */
  function nearest(f, P) {
    const { flat: B, seen } = f; let least = Infinity;
    for (let i = 0, q = 0; q < B.length; i++, q += 6) {
      const x0 = B[q], y0 = B[q + 1], z0 = B[q + 2], x1 = B[q + 3], y1 = B[q + 4], z1 = B[q + 5];
      if (seen !== null) { let out = false; if (P !== null) for (let w = 0; w < P.length; w += 16) { out = false; for (let k = w; k < w + 16; k += 4) { const a = P[k], b = P[k + 1], c = P[k + 2]; if (a * (a > 0 ? x1 : x0) + b * (b > 0 ? y1 : y0) + c * (c > 0 ? z1 : z0) + P[k + 3] < 0) { out = true; break; } } if (!out) break; } seen[i] = out ? 0 : 1; if (out) continue; }
      const x = x0 > ex ? x0 - ex : ex > x1 ? ex - x1 : 0, y = y0 > ey ? y0 - ey : ey > y1 ? ey - y1 : 0, z = z0 > ez ? z0 - ez : ez > z1 ? ez - z1 : 0, d = x * x + y * y + z * z; if (d < least) least = d;
    }
    return least;
  }
  /** Notes in `slack` how far the eye may go: not nearer than `from`, nor than the size that is drawn allows. Only for what is one piece: of the others it matters which pieces are in view. */
  function until(f, d2, from, k2) { piece = f; if (f.seen !== null || f.steady || f.lamp !== null) return; if (f.level > 0) from = Math.max(from, f.errs[f.level] / Math.sqrt(k2)); slack = Math.sqrt(d2) - from; }
  /** The coarsest size whose fault is smaller than a pixel. */
  function detail(f, d2, k2) { if (f.steady) { grown(f); return; } const e = f.errs, was = f.level; let l = e.length - 1; while (l > 0 && e[l] * e[l] > d2 * k2 * (l > was ? 0.8 : 1)) l--; f.level = l; f.batch.culled = false; }
  /** The same for a crown: by how far away it is as a whole, not the part of it in view (it would change when somebody turns round), and those in view one after the other. */
  function grown(f) {
    const { lo, hi, errs: e, level: was } = f, x = lo[0] > ex ? lo[0] - ex : ex > hi[0] ? ex - hi[0] : 0, y = lo[1] > ey ? lo[1] - ey : ey > hi[1] ? ey - hi[1] : 0, z = lo[2] > ez ? lo[2] - ez : ez > hi[2] ? ez - hi[2] : 0, d2 = (x * x + y * y + z * z) * tree;
    let l = grownUp ? e.length - 1 : 0; while (l > 0 && e[l] * e[l] > d2 * (l > was ? 0.8 : 1)) l--; if (l !== was) { waits = true; if (f.last < stamp - 1 || swapped < 0 || stamp - swapped >= SWAP) { if (f.last >= stamp - 1 && swapped >= 0) swapped = stamp; f.level = l; } } f.last = stamp; f.batch.culled = false;
  }
  /** Who draws this thing now? 0 itself, 1 the far tier, 2 the near one, 3 a batch of stains. */
  function pick(r, s, P) {
    const n = s.near, f = s.far, was = r.far; slack = 0; piece = null;
    if (r.type === 'decal' && n !== null && n.on && n.row.live && n.batch.ready && !r.batched) { const d2 = nearest(n, P), size = n.wide * n.row.loss; if (size === 0 || size * size < d2 * sharp * (n.was ? 1.14 : 1)) { n.was = true; if (d2 < Infinity) { n.shown = stamp; n.batch.culled = false; } until(n, d2, size === 0 ? 0 : size / Math.sqrt(sharp * 1.14), sharp); return 3; } n.was = false; }
    if (r.type === 'decal') { if (f === null || !f.on || !f.batch.ready || r.batched) return 0; const d2 = nearest(f, P); if (!(d2 > NEAREST * NEAREST && f.size * f.size * (f.was ? 0.88 : 1) < d2 * coarse)) { f.was = false; return 0; } if (d2 < Infinity) { f.shown = stamp; f.batch.culled = false; } f.was = true; until(f, d2, Math.max(NEAREST, f.size * Math.sqrt(0.88 / coarse)), coarse); return 3; }
    if ((f ?? n)?.lamp && (f ?? n).lamp.emissiveIntensity > 0) return 0;      // a lamp shade with its bulb behind it has a shader of its own
    if (n !== null && n.on && n.row.live && n.batch.ready) { const d2 = nearest(n, P), size = n.wide * n.row.loss; if (size === 0 || size * size < d2 * sharp * (was === 2 ? 1.14 : 1)) { detail(n, d2, sharp); until(n, d2, size === 0 ? 0 : size / Math.sqrt(sharp * 1.14), sharp); return 2; } }
    if (f !== null && f.on && f.batch.ready) { const d2 = nearest(f, P); if (d2 > NEAREST * NEAREST && f.size * f.size * (was === 1 ? 0.88 : 1) < d2 * coarse) { detail(f, d2, coarse); until(f, d2, Math.max(NEAREST, f.size * Math.sqrt(0.88 / coarse)), coarse); return 1; } }
    return 0;
  }

  function D() {
    return {
      batches: all, leave, drop, update, start, begin, pick, get slack() { return slack; }, get piece() { return piece; }, get age() { return age; }, get waits() { return waits || anew; }, get held() { return held; }, S, NEAREST, able, groupOf,
      /** For comparisons in the running page: trees as boughs, or with every leaf. */
      crowns(on) { grownUp = !!on; trees = on > 0 && on !== true ? on : TREES; anew = true; },
      /** For comparisons in the running page: with and without the shadows of the far batches. */
      cast(on) { casting = on; for (const o of all) if (o.casts) for (const f of o.things) if (f.on) shade(f, on); if (on) dim(); },
      /** For the tool that writes build/far/ (app/far.mjs, in node): works out everything a page would ever ask a worker for in this room, in both tiers. fn(job) answers for it, [] = nothing comes of it here. */
      async forge(room, fn) { forging = fn; full = learned && !off.has('rich'); far ??= shelf('far', [ROWS, ROWS, ROWS], [256, 256, 256]); near ??= shelf('near', [ROWS, ROWS, ROWS], [1024, 1024, 512]); mid ??= shelf('mid', [ROWS, ROWS, ROWS], [512, 512, 256]); try { await build(room, 1); await build(room, 2); } finally { release(room.id); forging = null; } },
      /** Names of the shapes every room has asked for so far (distant_worker.js), for the tool that writes build/far/: [[room, [name]]]. */
      used: async () => { const m = new Map(); for (const k of workers.keys()) if (workers[k] && k > 0) for (const [room, names] of await new Promise((ok, no) => { waiting.set(++nr, { ok, no }); workers[k].jobs++; workers[k].postMessage({ id: nr, job: { kind: 'used' } }); })) { if (!m.has(room)) m.set(room, new Set()); for (const n of names) m.get(room).add(n); } return [...m].map(([r, s]) => [r, [...s]]); },
      /** After visibility.apply(): the pass for what is seen through goes by the layers. */
      veil() { for (const o of all) if (o.print) o.layers.mask = o.culled || !o.ready ? 0 : 1; }, get on() { return all.length > 0 && !failed && sys.settings.far !== null; }, get near() { return near; }, around,
      /** For pictures.js: is this file in the near stacks? Then nobody but a thing in the hand needs it in full size. */
      holds: (path) => fine().some((T) => T.colour.known.has(path) || T.relief.known.has(path) || T.orm.known.has(path)),
      stats: () => {
        const t = [null, { n: 0, calls: 0, runs: 0, tris: 0, things: 0, mb: 0 }, { n: 0, calls: 0, runs: 0, tris: 0, things: 0, mb: 0 }];
        for (const o of all) { const q = t[o.tier]; q.n++; q.mb += o.memory / 1048576; for (const f of o.things) if (f.on) q.things++; if (o.culled || !o.ready) continue; q.calls++; q.runs += o._multiDrawCount; for (let i = 0; i < o._multiDrawCount; i++) q.tris += o._multiDrawCounts[i] / 3; }
        const [, f, n] = t, layers = (s) => (s ? [s.colour, s.relief, s.orm].map((x) => x.layers - x.room) : null); let live = 0, rows = 0; for (const T of fine()) { rows += T.rows.size; for (const r of T.rows.values()) if (r?.live) live++; } let prints = 0; for (const o of all) if (o.print) prints += o.things.length;
        return { far: f.n, farThings: f.things, farCalls: f.calls, farRuns: f.runs, farTris: Math.round(f.tris), farMB: Math.round(f.mb), rows: far?.rows.size ?? 0, layers: layers(far), left: S.left, done: S.done, near: n.n, nearThings: n.things, nearCalls: n.calls, nearRuns: n.runs, nearTris: Math.round(n.tris), nearMB: Math.round(n.mb), nearRooms: [...around.keys()].join(), nearRows: near ? `${live}/${rows}` : null, nearLayers: layers(near), midLayers: layers(mid), nearRead: S.read, nearFull: S.full, stains: prints, first: S.first, farAt: [S.begun, S.first, S.done], farOpen: S.open, farShapes: [S.beside, S.own, S.made], farJoined: S.joined ?? 0, farPortions: [S.portions, Math.round(S.longest), S.slowest ?? ''], farMs: Object.fromEntries(Object.entries(S.ms).map(([k, v]) => [k, Math.round(v)])) };
      },
    };
  }
  return records.distant;
}
