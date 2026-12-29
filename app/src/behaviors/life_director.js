// The house lives by itself. This file starts itself (nobody has to place it): one empty node "life" in the scene carries the director and every
// behaviour whose file says `house: true` (furnace, street, garden, dog, ...). What may happen when is decided by class Life in life_common.js.
// All clocks of the house agree: the alarm clock, the clock radio, watches and phones ask now(), and here they get the Saturday of cook/FAMILY.md at the
// hour of the sun outside, not the time of the computer that shows the house.
// It also lends a behaviour to things that name one nobody has written yet: STAND_IN. The real file wins as soon as it exists.
//   ?life=0 nothing happens by itself, ?life=1 also in stills. Console: __house.sys.life.play('robot'), .stop('robot'), .list()
import * as THREE from 'three';
import { lifeOf, houseSeconds, hsOf, undo } from './life_common.js';

/** Behaviour name in the assets -> life_ file that does the same. Wall clocks are also known by their hands. */
export const STAND_IN = {
  clock: 'life_clock', wall_clock: 'life_clock', clock_wall: 'life_clock', ceiling_fan: 'life_fan', washer: 'life_laundry', dryer: 'life_laundry',
};
const NONE = [], TELLS = new Set(['alarm_clock', 'led_clock', 'gadget_screen', 'gadget_desk']), DAY = [2026, 6, 11];         // Saturday, July 11

export default {
  name: 'life_director',
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.todo = []; this.lent = new Map(); this.off = []; const reg = sys.interact?.registry; this.reg = reg; this.told = -1; const date = new Date(...DAY); this.now = () => { const s = Math.floor(houseSeconds(sys)); date.setFullYear(...DAY); date.setHours(Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60, 0); return date; };           // one date for all of them: they read it at once and keep nothing
    const room = (r) => { this.life.rooms++; this.todo.push(r); };
    if (sys.world?.onRoom) this.off.push(sys.world.onRoom(room)); else this.todo.push({ id: null, group: sys.scene });
    const on = (n, f) => { const u = sys.events?.on?.(n, f); if (typeof u === 'function') this.off.push(u); };
    on('room:unload', () => { this.life.rooms++; });
    on('doorbell', () => this.life.hush(18));                       // somebody at the door: nobody starts something loud now
    on('time', () => { if (this.life.t > 0) this.life.pause = Math.max(this.life.pause, 3); });
  },
  dispose() { this.life.stopAll('gone'); undo(this.off); },
  update(dt) {
    if (this.todo.length) this.lend(this.todo.shift());              // one room per picture
    if (this.reg?.version !== this.told) this.agree();
    this.life.update(dt);
  },
  /** Lends the time of the house to everything that shows one. A behaviour that brings its own on the instance keeps it. */
  agree() { this.told = this.reg.version; for (const i of this.reg.list ?? NONE) if (TELLS.has(i.behavior) && !Object.hasOwn(i, 'now')) i.now = this.now; },
  /** Gives the things of a room their stand-ins. */
  lend(room) {
    const reg = this.reg; if (!reg || !room?.group) return; const found = []; room.group.traverse((n) => { const x = n.userData?.hs; if (x && (typeof x === 'object' || x.includes('"behavior"') || x.includes('"hour"'))) found.push(n); });
    for (const n of found) {
      const hs = hsOf(this.sys, n); if (hs.part === 'hour') { const root = this.dial(n); if (root && !reg.byNode.has(root) && !this.dialNamed(root)) this.give(root, 'life_clock', room.id); continue; }
      for (const name of [].concat(hs.behavior ?? NONE)) { const mine = STAND_IN[name]; if (mine && !reg.defs.has(name)) this.give(n, mine, room.id); }
    }
  },
  /** The clock that a hand belongs to: the nearest node above it that has an id or metadata of its own. */
  dial(n) { for (let o = n.parent; o && !o.isScene; o = o.parent) if (o.userData?.id || o.userData?.hs) return hsOf(this.sys, o).part ? null : o; return null; },
  dialNamed(n) { return [].concat(hsOf(this.sys, n).behavior ?? NONE).some((b) => this.reg.defs.has(b) || STAND_IN[b]); },
  give(node, name, room) {
    const reg = this.reg; if (!reg.defs.has(name) || reg.byNode.get(node)?.some((i) => i.behavior === name)) return; const i = reg.add(node, name, room); if (i) this.lent.set(node, name);
  },
};

/** Starts the life of the house once. Returns the director, null without the registry. passive: only what stands still (stills). */
export function boot(sys, { passive = false } = {}) {
  const reg = sys.interact?.registry; if (!reg?.defs || sys.life?.root) return sys.life?.director ?? null; const life = lifeOf(sys), root = new THREE.Object3D(); root.name = 'life'; life.root = root; life.passive = passive; sys.scene.add(root);
  if (!reg.defs.has('life_director')) return null; const names = [...reg.defs.entries()].filter(([, d]) => d?.house && (!passive || d.still)).map(([n]) => n).sort();
  const node = (name) => { const n = new THREE.Object3D(); n.name = name; n.userData = { fx: true }; root.add(n); return n; };
  life.director = reg.add(node('life_director'), 'life_director', null); for (const n of names) reg.add(node(n), n, null);
  root.updateMatrixWorld(true); return life.director;
}

// The registry imports this file while the app starts, long before the first room is there.
const house = globalThis.window === globalThis ? globalThis.__house : null;
house?.ready?.then?.(() => { const s = house.sys, wish = s.params?.get?.('life'); if (wish !== '0') boot(s, { passive: !!s.shot && wish !== '1' }); }).catch?.((e) => house.sys?.report?.('life', e));
