// What goes to the card with a change of material. three.js walks through all uniforms of a shader every time (70 to 90 in this house) and gives every picture the next
// free place, so that what all materials have in common (the maps of the sun, the reflections of the rooms, the lamps) is sent and bound again at every one of 300 changes.
// Three helps, none of them to be noticed by other modules:
//   memory   arrays of vectors, colours and numbers are only sent when they differ from what this shader has got
//   once     uniforms that are the same object for all materials (share()), and the lamps of the scene, go to every shader once per pass
//   places   their pictures have a place of their own from 16 up and stay there, whatever material comes next ('?no=places' leaves once and places out)
import { without } from '../render/config.js';

const SIZE = { 0x8b50: 2, 0x8b51: 3, 0x8b52: 4 }, FLOAT = 0x1406, f = Math.fround;                  // gl.FLOAT_VEC2, _VEC3, _VEC4

function remember(u, n) {
  const all = u.setValue, sent = new Float32Array(u.size * n).fill(NaN), send = `uniform${n}fv`;
  u.setValue = (gl, v, textures) => {
    if (v.length < u.size || v[0].x === undefined) { sent.fill(NaN); all.call(u, gl, v, textures); return; }      // plain numbers: as before
    let same = true;
    for (let i = 0, k = 0; i < u.size && same; i++, k += n) { const e = v[i]; same = sent[k] === f(e.x) && sent[k + 1] === f(e.y) && (n < 3 || sent[k + 2] === f(e.z)) && (n < 4 || sent[k + 3] === f(e.w)); }
    if (same) return; for (let i = 0; i < u.size; i++) v[i].toArray(sent, i * n); gl[send](u.addr, sent);
  };
}

/**
 * A single vector or colour goes to the card as four loose numbers in three.js, and every number in such a call is an object of its own for the browser:
 * 200 kB per picture in the kitchen. From a small typed array nothing has to be made.
 */
function single(u, n) {
  const all = u.setValue, sent = new Float32Array(n).fill(NaN), send = `uniform${n}fv`;
  u.setValue = (gl, v, textures) => {
    if (v.x !== undefined) { if (sent[0] === f(v.x) && sent[1] === f(v.y) && (n < 3 || sent[2] === f(v.z)) && (n < 4 || sent[3] === f(v.w))) return; sent[0] = v.x; sent[1] = v.y; if (n > 2) sent[2] = v.z; if (n > 3) sent[3] = v.w; }
    else if (n === 3 && v.r !== undefined) { if (sent[0] === f(v.r) && sent[1] === f(v.g) && sent[2] === f(v.b)) return; sent[0] = v.r; sent[1] = v.g; sent[2] = v.b; }
    else { sent.fill(NaN); u.cache.length = 0; all.call(u, gl, v, textures); return; }                         // a plain list of numbers: as before
    gl[send](u.addr, sent);
  };
}
function number(u) { const sent = new Float32Array(1).fill(NaN); u.setValue = (gl, v) => { if (v === undefined || sent[0] === f(v)) return; sent[0] = v; gl.uniform1fv(u.addr, sent); }; }
/** Also the members of structures (lamps). */
function teach(list) { for (const u of list) { if (u.seq) teach(u.seq); else if (SIZE[u.type]) (u.size ? remember : single)(u, SIZE[u.type]); else if (u.type === FLOAT && !u.size) number(u); } }

// ------------------------------------------------------------------ once per pass
const common = new WeakSet();
/** These uniforms ({name: {value}}) are the same objects in every material that has them, and nobody changes a value while a pass is being drawn. Returns them. */
export function share(set) { for (const k in set) if (set[k] && typeof set[k] === 'object') common.add(set[k]); return set; }

/** three.js gives every material an own object for these, all with the same value: the lamps of the scene, and its table for reflections. */
const LAMPS = new Set(['ambientLightColor', 'lightProbe', 'sunLights', 'sunLightShadows', 'sunShadowMatrix', 'sunShadowCascade', 'directionalLights', 'directionalLightShadows', 'directionalShadowMatrix', 'spotLights', 'spotLightShadows', 'spotLightMatrix', 'pointLights', 'pointLightShadows', 'pointShadowMatrix', 'hemisphereLights', 'rectAreaLights', 'dfgLUT', 'ltc_1', 'ltc_2']);
/** Kinds of samplers (WebGL 2). */
const isPicture = (t) => (t >= 0x8b5e && t <= 0x8b62) || (t >= 0x8dc1 && t <= 0x8dc5) || (t >= 0x8dca && t <= 0x8dd8 && t !== 0x8dd0 && t !== 0x8dd1);
const FIRST = 16;

export class UniformPlans {
  /** places: how many pictures can be bound at the same time (both stages together). */
  constructor(places) {
    this.pass = 0; this.edition = 0; this.last = places - 2;          // the very last place is where three.js puts a picture that it sends to the card
    this.places = new Map(); this.sent = 0; this.kept = 0; this.textures = null;
  }
  /** A place that always answers with the same number: three's own setter does the rest. */
  place(key) {
    let p = this.places.get(key); if (p) return p; const n = FIRST + this.places.size; if (n > this.last) return null; const self = this;
    p = { n, allocateTextureUnit: () => n, setTexture2D: (t, k) => self.textures.setTexture2D(t, k), setTexture3D: (t, k) => self.textures.setTexture3D(t, k), setTextureCube: (t, k) => self.textures.setTextureCube(t, k), setTexture2DArray: (t, k) => self.textures.setTexture2DArray(t, k) };
    this.places.set(key, p); return p;
  }
  make(seq, values) {
    const own = [], ownOf = [], all = [], allOf = [], at = [];
    for (const u of seq) {
      const v = values[u.id], lamp = LAMPS.has(u.id), picture = isPicture(u.type); let p = null, once = (lamp || common.has(v)) && u.hsMixed !== true;
      if (once && picture) { p = u.size === undefined ? this.place(lamp ? u.id : v) : null; if (!p) once = false; }
      // the same uniform of one shader may not be common for one material and private for another: then it is private for all of them
      if (u.hsOnce !== undefined && u.hsOnce !== once) { if (u.hsMixed !== true) { u.hsMixed = true; this.edition++; } once = false; } u.hsOnce = once;
      if (once) { all.push(u); allOf.push(v); at.push(p); } else { own.push(u); ownOf.push(v); }
    }
    const head = all[0] ?? null; if (head && !head.hsPass) head.hsPass = { at: -1, n: 0 };
    return (seq.hsPlan = { edition: this.edition, own, ownOf, all, allOf, at, state: head ? head.hsPass : null });
  }
  upload(gl, seq, values, textures) {
    let plan = seq.hsPlan; if (plan === undefined || plan.edition !== this.edition) { plan = this.make(seq, values); if (plan.edition !== this.edition) plan = this.make(seq, values); }
    this.textures = textures; const { own, ownOf, state } = plan;
    if (state !== null && (state.at !== this.pass || state.n < plan.all.length)) {
      const { all, allOf, at } = plan; state.at = this.pass; state.n = plan.all.length; this.sent++;
      for (let i = 0, n = all.length; i < n; i++) all[i].setValue(gl, allOf[i].value, at[i] === null ? textures : at[i]);
    } else this.kept++;
    for (let i = 0, n = own.length; i < n; i++) { const v = ownOf[i]; if (v.needsUpdate !== false) own[i].setValue(gl, v.value, textures); }
  }
}

/** Returns a function that looks for new shaders, one per call: call it once per picture. */
export function createUniformMemory(renderer, sys = null) {
  const done = new WeakSet(); let plans = null, tried = !!sys && without(sys).has('places');
  /** The class behind the uniforms is not exported by three.js, but every shader has one of its objects. */
  function install(uniforms) {
    tried = true; const C = uniforms.constructor, gl = renderer.getContext(), places = gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS); if (typeof C.upload !== 'function' || !(places >= 20) || typeof renderer.render !== 'function') return;
    plans = new UniformPlans(places); const draw = renderer.render; renderer.render = function render(scene, camera) { plans.pass++; try { return draw.call(renderer, scene, camera); } finally { plans.pass++; } };
    C.upload = (gl2, seq, values, textures) => plans.upload(gl2, seq, values, textures);
  }
  const look = () => {
    for (const p of renderer.info.programs ?? []) {
      if (done.has(p) || !p.isReady()) continue;                          // asking a shader that is still being built would stop the page
      done.add(p); const u = p.getUniforms(); if (!tried) install(u); teach(u.seq); return;
    }
  };
  look.stats = () => (plans ? { once: plans.sent, kept: plans.kept, places: plans.places.size } : null);
  return look;
}
