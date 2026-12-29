// The house cools down when the sun is gone: floor boards, stairs and rafters shrink and let go, one creak here, one there, dense in the first
// minutes after sunset and rare later. In the afternoon sun it is the other way round and much rarer: the siding ticks. The wind pushes the frame.
import { B, THREE, eye, irregular, isDay, lifeOf, say, seen } from './life_common.js';

/** Where wood is under load, Blender metres: stairs, landings, the long spans of both floors, rafters. [x, y, z, rate]: long beams creak lower. */
const SPOTS = [[7.4, 1.2, 1.4, 1], [7.4, 3.4, 2.6, 1.05], [6.0, 4.9, 3.4, 0.9], [8.5, 6.3, 3.4, 0.85], [12.6, 6.4, 3.3, 0.72], [13.9, 9.3, 3.3, 0.7], [7.6, 8.9, 3.3, 0.75], [2.4, 8.2, 3.3, 0.8], [2.8, 9.0, 3.4, 0.9], [2.4, 2.1, 3.3, 0.85], [11.0, 2.5, 3.3, 0.9], [10.3, 9.2, 3.4, 0.95], [14.0, 9.0, 6.2, 0.8], [3.4, 8.8, 6.2, 0.78], [12.4, 2.6, 6.2, 0.85], [8.2, 6.3, 6.3, 0.9], [5.2, 6.0, 8.8, 0.7], [11.0, 6.0, 8.8, 0.7]];
const COOL = 900;                                            // seconds: after a quarter of an hour the skin of the house has mostly caught up with the evening air
const _p = new THREE.Vector3();

export default {
  name: 'life_wood', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.spots = SPOTS.map(([x, y, z, rate]) => ({ at: B(x, y, z), rate })); this.last = null; this.since = isDay(sys) ? Infinity : COOL * 0.5; this.left = 0; this.wait = 0; this.spot = null; const life = this.life;
    const u = sys.events?.on?.('time', ({ preset } = {}) => { const day = preset === 'afternoon' || preset === 'morning'; if (!day && this.day) this.since = 0; this.day = day; const a = life.byId.get('creak'); if (a && !this.day) a.due = Math.min(a.due, life.t + 6 + 14 * this.r()); }); this.day = isDay(sys); this.off = typeof u === 'function' ? u : null;
    life.act({ id: 'creak', family: 'wood', loud: 0, every: [30, 90], first: [20, 70], max: 12, when: () => this.life.t >= (this.not ?? 0), start: () => this.go(), update: (dt) => this.work(dt), stop: () => this.pace() });
  },
  dispose() { this.life.drop('creak'); this.off?.(); },
  update(dt) { this.since += dt; },
  /** 1 right after sunset, going down to 0.12 for the rest of the night; 0.1 in daylight. */
  get stress() { return isDay(this.sys) ? 0.1 : 0.12 + 0.88 * Math.exp(-this.since / COOL); },
  pace() { this.not = this.life.t + irregular(this.r, 26 / this.stress, 8, 600); },
  /** Not in the room somebody looks at: one never sees where it comes from. Prefer a place that was not the last one, within 11 m. */
  go() {
    let n = 0, pick = null; const e = eye(this.sys); for (const s of this.spots) { if (s === this.last) continue; const d = s.at.distanceTo(e); if (d > 11 || d < 1.2) continue; const room = this.sys.world?.plan ? this.sys.world.roomAt(s.at) : null; if (room && seen(this.sys, room) && this.r() < 0.6) continue; n++; if (this.r() < 1 / n) pick = s; }
    if (!pick) return false; this.last = this.spot = pick; this.left = this.r() < 0.3 ? 2 : 1; this.wait = 0; return true;
  },
  work(dt) {
    if ((this.wait -= dt) > 0) return false; if (this.left-- <= 0) return true; const s = this.spot, k = 0.5 + 0.5 * this.stress; _p.copy(s.at); _p.x += (this.r() - 0.5) * 1.5; _p.z += (this.r() - 0.5) * 1.5;
    if (isDay(this.sys)) say(this.sys, 'metal_tick', _p, 0.16 * k, 0.6 + 0.2 * this.r()); else say(this.sys, 'wood_creak', _p, (0.25 + 0.35 * this.r()) * k, s.rate * (0.85 + 0.2 * this.r()));
    this.wait = irregular(this.r, 1.4, 0.25, 4); return false;
  },
};
