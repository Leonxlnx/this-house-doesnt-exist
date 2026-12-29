// Water that nobody touches: the gas water heater lights its burner after hot water was drawn (and now and then for what it loses by standing), the
// drain hisses, the tank ticks while it cools; and a tap that was not closed firmly drips into its basin until somebody pushes the lever home.
// The tub of the hall bath drips from the start, every five seconds, as it does since weeks (cook/FAMILY.md part 4).
// Tap: the valve of faucet.js lets no stream through on its first 5 %. In that range the seat is not pressed shut, and that is where it drips:
// the further open, the faster. Left at 0.6 % or less it is firmly closed. A click opens and closes the tap as always, which also ends the dripping.
import { partsOf } from './kitchen_util.js';
import { THREE, Voice, all, clamp, ease, irregular, between, lifeOf, say, things } from './life_common.js';

const TANK = { full: 122, call: 115, stand: 0.012, burn: 0.085, draw: 0.30 };      // degrees F: set and switch-on; per second: standing, burner, one tap on hot. A real tank needs 15 minutes, this one about a minute and a half
const LOOSE = [0.006, 0.05];                                 // share of the way of a lever in which it drips
const HALL = /hall/i;                                        // the bath of the children: room f2_hallbath, id shower_hall
const _p = new THREE.Vector3(), DOWN = new THREE.Vector3(0, -1, 0), UP = new THREE.Vector3(0, 1, 0);

export default {
  name: 'life_water', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.T = TANK.call + between(this.r, 0.6, 2); this.on = false; this.heater = null; this.ticks = 0; this.tick = 0; this.look = 0; this.k = 0; this.valves = []; this.key = -1; this.falling = [];
    this.flame = null; this.rumble = null; const life = this.life;
    // somebody turned a tap off without much care. From then on it drips until the lever is pushed home, however long that takes
    life.act({ id: 'drip', family: 'water', loud: 0, every: [600, 1300], first: [15, 45], max: 3, when: () => this.dripping() === 0 && !!this.shutTap(), start: () => this.loosen(this.shutTap(), between(this.r, 0.018, 0.034)) });
  },
  dispose() { this.life.drop('drip'); this.flame?.stop(); this.rumble?.stop(); },

  update(dt) { this.tank(dt); this.taps(dt); },

  // ---------------------------------------------------------------- water heater
  tank(dt) {
    if ((this.look -= dt) <= 0) { this.look = 2; const h = things(this.sys, 'heater', /water.?heater/i)[0]?.node ?? null; if (h !== this.heater) { this.heater = h; this.flame?.stop(); this.rumble?.stop(); this.flame = this.rumble = null; if (h) { this.flame = new Voice(this.sys, 'gas_flame', h, 50); this.rumble = new Voice(this.sys, 'boil', h, 44); } } }
    let hot = 0; const l = all(this.sys, 'faucet'); for (let i = 0; i < l.length; i++) hot += (l[i].flow > 0 ? (l[i].flow / (l[i].max || 1)) * (l[i].mix ?? 0) : 0); this.T -= (TANK.stand + TANK.draw * Math.min(hot, 2)) * dt; if (this.T < 60) this.T = 60; if (!this.heater) { this.on = false; if (this.T < TANK.call) this.T = TANK.full; return; }
    if (!this.on && this.T < TANK.call) { this.on = true; say(this.sys, 'relay', this.heater, 0.3, 0.85); say(this.sys, 'gas_ignite', this.heater, 0.35); say(this.sys, 'gas_whoosh', this.heater, 0.75, 0.9); this.ticks = 6; this.tick = 4; }
    if (this.on) { this.T += TANK.burn * dt; if (this.T > TANK.full) { this.on = false; say(this.sys, 'gas_off', this.heater, 0.5); this.ticks = 10; this.tick = 2; } }
    if (this.k !== 0 || this.on) { this.k = ease(this.k, this.on ? 1 : 0, dt, this.on ? 0.8 : 0.25); if (!this.on && this.k < 0.01) this.k = 0; this.flame?.set(0.5 * this.k, 0.8); this.rumble?.set(this.on ? 0.32 * this.k * clamp((this.T - TANK.call) / 3, 0.2, 1) : 0, 0.7); }        // the lime on the floor of the tank starts to rumble when it gets hot
    if (this.ticks > 0 && (this.tick -= dt) <= 0) { this.ticks--; this.tick = irregular(this.r, this.on ? 6 : 2 + (10 - this.ticks) * 1.6, 0.5, 30); say(this.sys, 'metal_tick', this.heater, 0.15 + 0.2 * this.r(), 0.8 + 0.3 * this.r()); }
  },

  // ---------------------------------------------------------------- taps
  /** Every tap and shower of the loaded rooms: {node, lever, hot, cold, outlet, inst}. The shower set of the hall bath is a tub spout with a lever (behaviour `shower`). */
  find() {
    const F = all(this.sys, 'faucet'), key = this.life.rooms * 1000 + F.length; if (key === this.key) return; this.key = key;
    const add = (node, inst, hs, room) => { if (this.valves.some((v) => v.node === node)) return; const p = partsOf(this.sys, node), v = { node, inst, lever: p.get('lever') ?? p.get('handle_flow') ?? null, hot: p.get('handle_hot') ?? null, cold: p.get('handle_cold') ?? null, outlet: p.get('outlet') ?? p.get('shower_outlet') ?? null, rate: 0, wait: 0, ran: 0, first: false }; v.first = hs.kind === 'tub' && HALL.test(`${room} ${node.userData?.id} ${hs.id}`); if (v.outlet && (v.lever || v.hot || v.cold)) this.valves.push(v); };
    for (let i = this.valves.length - 1; i >= 0; i--) { let n = this.valves[i].node; while (n && n !== this.sys.scene) n = n.parent; if (!n) this.valves.splice(i, 1); }                         // the room was unloaded
    for (const f of F) add(f.node, f, f.hs ?? {}, f.room?.id ?? f.room); for (const e of things(this.sys, 'showers', (x) => [].concat(x.hs?.behavior ?? '').includes('shower'))) add(e.node, all(this.sys, 'shower').find((i) => i.node === e.node) ?? null, e.hs, e.room?.id ?? e.room);           // an entity of the world carries its room, not the name of it
  },
  joint(n) { return n ? this.sys.joints?.of?.(n) ?? null : null; },
  turned(v) { return v.lever ? this.joint(v.lever)?.turned ?? 0 : Math.max(this.joint(v.hot)?.turned ?? 0, this.joint(v.cold)?.turned ?? 0); },
  /** Water comes out: as its behaviour says, or because the lever stands beyond the seat. */
  runs(v, x) { const f = v.inst?.flow; return typeof f === 'number' ? f > 0 : x > LOOSE[1]; },
  /** A tap that is shut and that nobody is using. */
  shutTap() { let pick = null, n = 0; for (let i = 0; i < this.valves.length; i++) { const v = this.valves[i], j = this.joint(v.lever ?? v.hot ?? v.cold); if (!j?.target || j.hand || j.motor || v.inst?.out || Math.abs(j.velocity ?? 0) > 0.01 || j.turned > LOOSE[0]) continue; n++; if (this.r() < 1 / n) pick = v; } return pick; },
  /** Leaves a lever a hair open. */
  loosen(v, share) { const j = v && this.joint(v.lever ?? v.hot ?? v.cold); if (!j) return false; const shut = j.home !== undefined ? j.home / (j.unit || 1) : j.min; j.target(shut + ((j.farValue ?? j.max) - shut) * share); return true; },
  dripping() { let n = 0; for (let i = 0; i < this.valves.length; i++) if (this.valves[i].rate > 0) n++; return n; },
  taps(dt) {
    if (!this.sys.joints?.of) return; this.find();
    for (let i = 0; i < this.valves.length; i++) {
      const v = this.valves[i]; if (v.first && this.loosen(v, 0.013)) v.first = false;
      const x = this.turned(v); if (this.runs(v, x)) { v.rate = 0; v.ran = 1.5; continue; } v.rate = clamp((x - LOOSE[0]) / (LOOSE[1] - LOOSE[0]));
      // after every use a few drops fall out of the spout, then only the loose seat feeds it: one drop in six seconds to two in a second
      if (v.ran > 0) v.ran -= dt * 0.22; const rate = Math.max(v.rate > 0 ? 0.15 + 1.8 * v.rate * v.rate : 0, v.ran > 0 ? v.ran * 1.3 : 0); if (!(rate > 0)) { v.wait = 0; continue; }
      if (v.wait === 0) v.wait = (0.4 + this.r()) / rate; if ((v.wait -= dt) <= 0) { v.wait = ((0.86 + 0.28 * this.r()) * (this.r() < 0.12 ? 1.7 : 1)) / rate; this.fall(v); }       // almost regular, now and then one hangs on
    }
    for (let i = this.falling.length - 1; i >= 0; i--) { const f = this.falling[i]; if ((f.t -= dt) > 0) continue; this.land(f); this.falling.splice(i, 1); }
  },
  /** One drop on its way: how deep it falls gives the time, what it hits gives the sound. */
  fall(t) {
    if (this.falling.length > 6) return; t.outlet.getWorldPosition(_p); const e = this.sys.camera?.position; if (e && e.distanceToSquared(_p) > 400) return; let depth = 0.16, hard = true, hit = null; try { hit = this.sys.physics?.raycast?.(_p, DOWN, 1.2, { exclude: t.node }) ?? null; } catch { /* guess */ }
    if (hit) { depth = hit.distance; hard = hit.rec?.mat === 'metal' || hit.rec?.mat === 'metal_thin'; } this.falling.push({ t: Math.sqrt((2 * depth) / 9.81), at: new THREE.Vector3(_p.x, _p.y - depth, _p.z), hard });
  },
  land(f) { say(this.sys, f.hard ? 'drip_hard' : 'drip', f.at, 0.3 + 0.12 * this.r(), 0.92 + 0.16 * this.r()); try { this.sys.fx?.splash?.({ at: f.at, normal: UP, speed: 0.7, strength: 0.2, count: 3, liquid: 'water', spread: 0.8 }); } catch { /* only a picture */ } },
};
