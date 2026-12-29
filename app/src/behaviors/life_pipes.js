// The pipes in the walls. A tap that is shut with a jerk makes the water knock (the column of water stops, the pipe hits its clamp), the washer does
// the same when its valve closes. After hot water the copper ticks while it shrinks again. The toilet of the powder room loses water, because its
// lever sticks (cook/FAMILY.md part 4: "jiggle it"): now and then its tank fills up for some seconds although nobody was there, until somebody
// moves the lever. The second fridge, the freezer and the drinks fridge come and go like the one in the kitchen.
import { THREE, Voice, all, between, ease, eye, irregular, lifeOf, say, things } from './life_common.js';

const JERK = 0.45, WARM = 14, TICKS = 9;                     // seconds in which a tap has to close to knock; seconds of hot water that warm the pipe through; how often it ticks
const COLD = /freezer|(second|garage|spare|bar|mini|drinks?|beverage|wine).{0,3}(fridge|cooler|refrigerator)|dehumidifier/i;
const _p = new THREE.Vector3(), _q = new THREE.Vector3();

export default {
  name: 'life_pipes', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.taps = new Map(); this.washers = new Map(); this.cold = new Map(); this.look = 0; this.heat = 0; this.wall = new THREE.Vector3(); this.ticks = 0; this.tick = 0; this.knocks = 0; this.knock = 0; this.hit = 0; this.at = new THREE.Vector3(); this.leaks = true; this.lever = null; const life = this.life, r = this.r;
    this.tank = new Voice(sys, 'toilet_refill', this.at);
    life.act({ id: 'refill', family: 'pipes', loud: 0, every: [420, 900], first: [70, 240], max: 16, solo: true, when: () => this.leaks && !!this.toilet(), start: () => { this.toilet().node.getWorldPosition(this.at); this.at.y += 0.62; this.len = between(r, 5, 9); }, update: (dt, t) => { this.tank.set(0.30 * Math.min(1, t * 2) * (t > this.len - 2.5 ? Math.max(0, (this.len - t) / 2.5) : 1), 1.04 + 0.05 * Math.max(0, t - this.len + 2.5)); return t > this.len; }, stop: () => this.tank.stop(0.3) });           // the float shuts the valve slowly: it gets thinner and higher
  },
  dispose() { this.life.drop('refill'); this.tank.stop(0.1); for (const c of this.cold.values()) c.voice.stop(0.1); this.cold.clear(); },

  /** The toilet whose lever sticks: the one of the powder room. */
  toilet() { const l = things(this.sys, 'toilets', (e) => /toilet/i.test(`${e.id ?? ''} ${e.asset ?? ''}`) && /powder/i.test(`${e.id ?? ''} ${e.room?.id ?? e.room ?? ''}`) && ![].concat(e.hs?.prop ?? []).includes(true)); return l[0] ?? null; },

  update(dt) {
    this.flow(dt); if (this.knocks > 0 && (this.knock -= dt) <= 0) { this.knocks--; this.knock = between(this.r, 0.07, 0.13); say(this.sys, 'drawer_knock', this.wall, this.hit, 0.62 + 0.06 * this.r()); this.hit *= 0.45; }
    if (this.ticks > 0 && (this.tick -= dt) <= 0) { const n = TICKS - this.ticks--; this.tick = irregular(this.r, 2.5 + n * 1.7, 0.7, 30); _p.copy(this.wall); _p.y += (this.r() - 0.3) * 1.8; _p.x += (this.r() - 0.5) * 0.8; say(this.sys, 'metal_tick', _p, 0.10 + 0.16 * this.r(), 1.05 + 0.3 * this.r()); }
    if ((this.look -= dt) > 0) return; this.look = 0.5; this.machines(); this.fridges(0.5); this.jiggle();
  },
  /** Every tap: how fast it was closed, and how much hot water ran. */
  flow(dt) {
    const l = all(this.sys, 'faucet'); for (let i = 0; i < l.length; i++) {
      const f = l[i], share = (f.flow ?? 0) / (f.max || 1); let s = this.taps.get(f); if (!s) { if (!(share > 0)) continue; this.taps.set(f, (s = { was: 0, high: 0, since: 9, hot: 0 })); }
      if (share > 0.55) { s.high = share; s.since = 0; } else s.since += dt; if (share > 0) s.hot = Math.min(WARM, s.hot + share * (f.mix ?? 0) * dt);
      if (share <= 0 && s.was > 0) { this.behind(f.node); if (s.since < JERK) this.bang(0.10 + 0.16 * s.high); if (s.hot > WARM * 0.35) { this.ticks = Math.round((TICKS * s.hot) / WARM); this.tick = between(this.r, 1.5, 5); } s.hot = 0; } s.was = share;
    }
  },
  /** The wall behind a thing at the height of the pipes: a hand under it, a hand's breadth behind. */
  behind(node) { node.updateWorldMatrix(true, false); node.getWorldPosition(this.wall); _q.set(0, 0, -1).transformDirection(node.matrixWorld); this.wall.addScaledVector(_q, 0.12); this.wall.y -= 0.35; },
  bang(k) { this.knocks = 1 + (this.r() < 0.6 ? 1 : 0) + (this.r() < 0.25 ? 1 : 0); this.knock = 0.03; this.hit = k; },
  /** The valves of the washer are magnets, they always close with a jerk. */
  machines() { const l = all(this.sys, 'life_laundry'); for (let i = 0; i < l.length; i++) { const m = l[i]; if (m.kind === 'dryer') continue; const was = this.washers.get(m), now = m.what ?? null; if (was === now) continue; this.washers.set(m, now); if (was === 'fill') { this.behind(m.node); this.wall.y += 1.3; this.bang(0.26); } } },
  /** Somebody moved the lever: the flapper sits again. */
  jiggle() { if (!this.leaks || !this.sys.joints?.of) return; const t = this.toilet(); if (!t) return; if (this.of !== t.node) { this.of = t.node; this.lever = null; t.node.traverse((n) => { const h = String(n.userData?.hs ?? ''); if (/"part":\s*"lever"/.test(h)) this.lever = n; }); } const j = this.lever && this.sys.joints.of(this.lever); if (j && (j.open01 ?? 0) > 0.35) { this.leaks = false; this.life.stop('refill'); } },

  // ---------------------------------------------------------------- the other cold machines
  /** Those that have no behaviour of their own. Each has its own rhythm: a chest freezer in a warm garage runs half of the time. */
  fridges(dt) {
    const l = things(this.sys, 'coolers', (e) => COLD.test(`${e.id ?? ''} ${e.asset ?? ''} ${e.hs?.name ?? ''}`) && !e.hs?.prop && !e.hs?.part && ![].concat(e.hs?.behavior ?? []).some((b) => b === 'fridge')); for (const [n, c] of this.cold) if (!n.parent) { c.voice.stop(); this.cold.delete(n); }
    for (let i = 0; i < l.length && i < 4; i++) { const n = l[i].node; let c = this.cold.get(n); if (!c) this.cold.set(n, (c = { voice: new Voice(this.sys, 'fridge_hum', n), on: this.r() < 0.5, t: between(this.r, 20, 260), k: 0, rate: between(this.r, 0.86, 1.14) })); if ((c.t -= dt) <= 0) { c.on = !c.on; c.t = c.on ? between(this.r, 150, 330) : between(this.r, 170, 420); n.getWorldPosition(_p); if (_p.distanceToSquared(eye(this.sys)) < 200) say(this.sys, 'relay', n, c.on ? 0.28 : 0.34, c.on ? 0.9 : 0.75); } c.k = ease(c.k, c.on ? 1 : 0, dt, c.on ? 0.9 : 0.4); if (!c.on && c.k < 0.02) c.k = 0; c.voice.set(0.5 * c.k, c.rate * (0.8 + 0.2 * c.k)); }
  },
};
