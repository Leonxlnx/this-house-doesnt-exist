// Behaviours: app/src/behaviors/<name>.js, one instance per node that names one in its hs metadata ({"behavior": "gas_burner"}).
// A behaviour file is imported on its own: when one of them is broken, the others still work.
// Most of them rest: rest.js says which ones may, touch() and stir() wake them.

import { drain } from '../physics/steps.js';
import { hint, lives } from '../world/pose.js';
import { brisk, goesOn, kindOf } from './rest.js';

const EMPTY = [];
/** An instance that fails this often in a row is switched off, it would only fill the error list. */
const GIVE_UP = 60;
/** Rooms nearer than this to the person are always awake, metres. */
const NEAR = 9;
/** While nothing at all moves in the house, `fixed` runs on every fourth physics step with the time of all four. */
const CALM = 4;
/** Seconds without a touch until something counts as left alone; new ones get less, they only have to find their parts. */
const LEFT = 6, FIRST = 2;
/** What rests gets one update in so many pictures, with the time of all of them (seconds, at most). */
const ROUND = 32, LONGEST = 1;
/** Pictures between two looks at who may rest and which rooms are near. */
const LOOK = 12;

const topOf = (node) => { while (node.parent) node = node.parent; return node; };
const parse = (node) => {
  const x = node.userData?.hs; if (!x) return null;
  if (typeof x === 'object') return x;
  try { return JSON.parse(x); } catch { return null; }
};

/** Imports every behaviour file. Returns Map name -> definition. */
export async function loadBehaviors(report) {
  let files = {};
  try { files = import.meta.glob('../behaviors/*.js'); } catch { /* node: tests hand their definitions over themselves */ }
  const defs = new Map();
  await Promise.all(Object.entries(files).map(async ([path, load]) => {
    const file = path.split('/').pop().replace(/\.js$/, '');
    try { const m = await load(), def = m.default; if (def) defs.set(def.name && typeof def !== 'function' ? def.name : file, def); }
    catch (e) { report(`behaviour file ${file}`, e); }
  }));
  return defs;
}

export class Registry {
  constructor(sys, defs = new Map()) {
    this.sys = sys; this.defs = defs;
    this.list = [];                    // all instances
    this.byNode = new Map();           // node -> [instance]
    this.byName = new Map();           // name -> [instance]
    this.missing = new Map();          // behaviour names without a file -> how many nodes want them
    this.chains = new Map();           // node -> instances on it and above it, nearest first
    this.awake = new Set(); this.count = 0;
    this.version = 0;                  // counts up when instances come or go
    this.coming = new Set();           // rooms whose behaviours are being set up: {room, list, gone}
    this.steps = []; this.near = []; this.far = [[], [], [], []]; this.waits = [0, 0, 0, 0]; this.sorted = -1;      // who runs, see sort()
    this.paced = []; this.slow = Array.from({ length: ROUND }, () => []); this.slot = 0;                                // fixtures nobody touches, and things that rest (rest.js)
    this.clock = 0; this.stamp = 0;    // seconds of all updates so far; the same after the last finished one
    this.byRoot = new Map();           // thing (a prop, or what hangs in a room) -> its instances
    this.always = null;                // (h) => {}: runs in every step in which something moves (interact/index.js: what sticks to other things)
    this.restless = /(^|,)rests(,|$)/.test(sys.params?.get?.('no') ?? '');
    this.rested = 0; this.skipped = 0;
  }

  hs(node) { return this.sys.hs?.(node) ?? parse(node) ?? {}; }
  named(name) { return this.byName.get(name) ?? EMPTY; }

  // ---------------------------------------------------------------- building
  /** Starts the behaviours of a loaded room or of one spawned thing. */
  addTree(root, room = null) { drain(this.addSteps(root, room)); }
  /** The same in small pieces. All of them start together at the end: a window looks for its lock in the first picture. Gives back false when the room was unloaded meanwhile. */
  *addSteps(root, room = null) {
    const found = [], job = { room, list: [], gone: false }, top = topOf(root), here = (node, name) => topOf(node) === top && !this.byNode.get(node)?.some((i) => i.behavior === name); this.coming.add(job);
    try {
      // behaviors/use_table.js knows by its name what a small thing is good for; those come first, then what the asset names itself, each once
      const table = this.defs.get('use_table'), look = (node) => {
        if (this.byNode.has(node)) return; const x = parse(node); if (!x) return; let more = null; if (x.prop && table) try { more = table.of(node, x); } catch (e) { this.sys.report('behaviour use_table', e); }
        for (const name of new Set([...(more ?? EMPTY), ...[].concat(x.behavior ?? EMPTY)])) found.push([node, name]);
      };
      look(root); for (const c of [...root.children]) { c.traverse(look); yield; }
      for (const [node, name] of found) { if (job.gone) return false; const inst = here(node, name) ? this.make(node, name, room) : null; if (inst) job.list.push(inst); yield; }        // it may have been broken or taken away before its turn
      if (job.gone) return false; this.start(job.list); return true;
    } finally { this.coming.delete(job); }
  }
  add(node, name, room) { const inst = this.make(node, name, room); if (inst) this.start([inst]); return inst; }
  /** Sets an instance up. It can be found (named, byNode), but does nothing until start(). */
  make(node, name, room) {
    const def = this.defs.get(name); if (!def) { this.missing.set(name, (this.missing.get(name) ?? 0) + 1); return null; }
    const hs = this.hs(node);
    try {
      const inst = typeof def === 'function' ? new def() : Object.create(def);
      inst.node = node; inst.hs = hs; inst.room = room; inst.behavior = name; inst._bad = 0; inst._mute = false; inst._on = false;
      inst._last = this.clock; inst._touched = this.clock - LEFT + FIRST; inst._rest = 0; inst._slot = this.slot++ % ROUND; inst._root = rootOf(node); kindOf(inst, this.restless);
      inst.setup?.(node, hs, this.sys);
      push(this.byNode, node, inst); push(this.byName, name, inst); return inst;
    } catch (e) { this.sys.report(`behaviour ${name} (setup, ${node.userData?.id ?? node.name})`, e); return null; }
  }
  start(list) {
    for (const i of list) if (this.byNode.get(i.node)?.includes(i)) { i._on = true; i._last = this.clock; i._touched = this.clock - LEFT + FIRST; this.list.push(i); push(this.byRoot, i._root, i); if (!i._goes && (i.update || i.fixed)) { lives(i.node); others(i, lives); } }
    this.chains.clear(); this.version++;
  }
  remove(inst) {
    try { inst.dispose?.(); } catch (e) { this.sys.report(`behaviour ${inst.behavior}.dispose`, e); }
    inst._on = false; pull(this.list, inst); pull(this.byNode.get(inst.node), inst); pull(this.byName.get(inst.behavior), inst); pull(this.byRoot.get(inst._root), inst); if (!this.byRoot.get(inst._root)?.length) this.byRoot.delete(inst._root);
    if (!this.byNode.get(inst.node)?.length) this.byNode.delete(inst.node); this.chains.clear(); this.version++;
  }
  removeRoom(room) {
    for (const j of this.coming) if (j.room === room) { j.gone = true; for (const i of j.list) this.remove(i); }
    for (const i of this.list.filter((x) => x.room === room)) this.remove(i);
  }
  removeTree(root) { const gone = []; root.traverse((n) => { const l = this.byNode.get(n); if (l) gone.push(...l); }); for (const i of gone) this.remove(i); }

  /** Behaviours that may answer for a node: its own first, then those of the parts and the thing it belongs to. */
  chain(node) {
    if (!node) return EMPTY; let c = this.chains.get(node); if (c) return c;
    c = []; for (let n = node; n && !n.isScene; n = n.parent) { const l = this.byNode.get(n); if (l) for (const b of l) if (b._on) c.push(b); }
    if (this.chains.size > 4000) this.chains.clear();
    this.chains.set(node, c.length ? c : EMPTY); return c;
  }

  // ---------------------------------------------------------------- running
  /** Rooms that can be seen or are close run at full rate, the others at a quarter of it. */
  wakeRooms() {
    const w = this.sys.world, a = this.awake, at = this.sys.player?.position; a.clear(); a.add(null);
    if (!w?.rooms?.values) return;
    for (const id of w.visibility?.visibleRooms ?? EMPTY) a.add(id);
    if (w.current) a.add(w.current);
    for (const r of w.rooms.values()) if (at && r.aabb?.distanceToPoint?.(at) < NEAR) a.add(r.id);
  }
  isAwake(inst) { return inst.always || this.awake.size <= 1 || inst.room === null || this.awake.has(inst.room); }

  // ---------------------------------------------------------------- resting
  /** Somebody has to do with this one now: it runs at full rate from this picture on, for LEFT seconds at least. */
  touch(b) { b._touched = this.clock; if (b._rest !== 0) this.rouse(b); }
  rouse(b) {
    if (b._rest === 1) b._last = this.stamp; b._rest = 0; hint(b.node); if (!b._on || this.sorted !== this.version) return;          // sort() is due anyway
    if (b.fixed) this.steps.push(b); if (b.update) this.near.push(b);
  }
  /** This node moves or is used: whatever belongs to its thing, or to the thing it hangs in, wakes up. */
  stir(node) { for (let o = node; o; o = o.parent) { const l = this.byRoot.get(o); if (l !== undefined) for (let i = 0; i < l.length; i++) this.touch(l[i]); } }
  /** What the physics has moved since the last picture. The matrices of these nodes are looked at in every picture from now on, too (world/pose.js). */
  stirMoved() {
    const p = this.sys.physics; if (!p) return; const l = p.list;
    if (p.active) for (const r of p.active) if (r.node) { hint(r.node); this.stir(r.node); }
    if (l) for (let i = 0; i < l.length; i++) { const j = l[i]; if (j.qShown === j.qStirred || j.qShown === undefined) continue; j.qStirred = j.qShown; hint(j.node); this.stir(j.node); }
  }

  /**
   * Who runs until the next look: every step, every picture, in every fourth picture (rooms out of sight), a few times a second (fixtures nobody touches) or hardly ever (things that rest).
   * Most of the behaviours of a house have nothing to do in most of its rooms.
   */
  sort() {
    this.sorted = this.version; const { steps, near, far, paced, slow, list } = this, left = this.clock - LEFT; steps.length = near.length = paced.length = 0;
    for (let k = 0; k < 4; k++) far[k].length = 0; for (let k = 0; k < ROUND; k++) slow[k].length = 0;
    let n = 0; for (let i = 0; i < list.length; i++) {
      const b = list[i]; if (b._bad >= GIVE_UP) continue;
      if (b._touched < left) {
        if (b._goes !== null) { if (!goesOn(b)) { b._rest = 1; if (b.update) slow[b._slot].push(b); continue; } }
        else if (b._pace > 0 && !brisk(b)) { b._rest = 2; if (b.update || b._looks) paced.push(b); continue; }
      }
      b._rest = 0; const on = this.isAwake(b); if (b.fixed && on) steps.push(b); if (b.update) (on ? near : far[n++ & 3]).push(b);
    }
  }
  /** Every physics step, before the world moves. */
  fixed(h) {
    if (this.sorted !== this.version) this.sort(); const l = this.steps; if (!l.length && !this.always) return;
    this.rested += h; if (this.sys.physics?.calm === true && ++this.skipped < CALM) return; const dt = this.rested; this.rested = 0; this.skipped = 0; if (this.always) this.always(dt);
    for (let i = 0; i < l.length; i++) if (l[i]._on) this.guard(l[i], 'fixed', dt);              // one of them may take another one away
  }
  update(dt) {
    const before = this.stamp = this.clock; this.clock = before + dt; if (this.count++ % LOOK === 0) { this.wakeRooms(); this.sort(); } else if (this.sorted !== this.version) this.sort();
    this.stirMoved(); const { near, far, paced, waits, clock } = this;
    for (let i = 0; i < near.length; i++) { const b = near[i]; if (!b._on) continue; const t = b._last === before ? dt : clock - b._last; b._last = clock; this.guard(b, 'update', t); }
    for (let k = 0; k < 4; k++) {
      waits[k] += dt; if ((this.count + k) % 4 !== 0 && waits[k] <= 0.09) continue; waits[k] = 0;
      for (let i = 0, l = far[k]; i < l.length; i++) { const b = l[i]; if (!b._on || b._last === clock) continue; const t = b._last === before ? dt : clock - b._last; b._last = clock; this.guard(b, 'update', t); }
    }
    for (let i = 0; i < paced.length; i++) {
      const b = paced[i]; if (b._rest !== 2 || !b._on || clock - b._last < b._pace) continue; const t = clock - b._last; b._last = clock;
      if (b._looks) this.guard(b, 'fixed', Math.min(t, 0.1)); if (b.update) this.guard(b, 'update', t); if (b._rest === 2 && brisk(b)) this.rouse(b);
    }
    for (let i = 0, l = this.slow[this.count % ROUND]; i < l.length; i++) { const b = l[i]; if (b._rest !== 1 || !b._on) continue; const t = Math.min(clock - b._last, LONGEST); b._last = clock; this.guard(b, 'update', t); }
    this.stamp = clock;
  }
  guard(b, hook, dt) {
    try { b[hook](dt); b._bad = 0; }
    catch (e) { this.sys.report(`behaviour ${b.behavior}.${hook}`, e); if (++b._bad === GIVE_UP) this.version++, this.sys.report(`behaviour ${b.behavior}`, new Error(`switched off after ${GIVE_UP} failures in a row (${b.node.userData?.id ?? b.node.name})`)); }
  }
  /** Asks the behaviours of a target, nearest first. Returns the instance that took the event, or null. */
  ask(chain, kind, ev) {
    for (const b of chain) {
      if (!b.interact) continue; this.touch(b);
      try { if (b.interact(kind, ev) === true) { this.stir(b.node); others(b, hint); return b; } } catch (e) { this.sys.report(`behaviour ${b.behavior}.interact(${kind})`, e); }
    }
    return null;
  }
  /** The first prompt a behaviour of the chain offers. '' means: show nothing at all. */
  prompt(chain, ev) {
    for (const b of chain) {
      if (!b.prompt || b._mute) continue;
      try { const t = b.prompt(ev); if (typeof t === 'string') return t; } catch (e) { b._mute = true; this.sys.report(`behaviour ${b.behavior}.prompt (switched off)`, e); }
    }
    return null;
  }
}

/** The thing a node belongs to: the loose thing itself, or what hangs in the room (or in the scene) as a whole. */
function rootOf(node) { let o = node; for (; o.parent && !o.parent.isScene && o.parent.userData?.room === undefined; o = o.parent) if (parse(o)?.prop) return o; return o; }
/** Nodes of other things an instance keeps in its fields: it may move them. */
function others(b, fn) {
  const see = (v) => { if (v?.isObject3D && v !== b.node && !v.isScene && !v.isCamera && !v.isLight) fn(v); };
  for (const k in b) { if (k === 'node' || k === '_root' || !Object.hasOwn(b, k)) continue; const v = b[k]; if (!v || typeof v !== 'object') continue; if (v.isObject3D) see(v); else if (Array.isArray(v)) { if (v.length < 65) for (const x of v) see(x); } else if (v instanceof Map && v.size < 65) for (const x of v.values()) see(x); }
}
const push = (map, key, v) => { const l = map.get(key); if (l) l.push(v); else map.set(key, [v]); };
const pull = (list, v) => { const i = list ? list.indexOf(v) : -1; if (i >= 0) list.splice(i, 1); };
