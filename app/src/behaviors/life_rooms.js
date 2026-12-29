// Small things indoors that move because the air moves or because nothing stands for ever. When the blower starts or stops, the pressure in the rooms
// changes: a shut door ticks in its latch, one that stands ajar goes on by a hand. With a door or a window open to the garden every gust pushes the doors
// that stand ajar, back and forth, and now and then one falls shut. In the next room something settles: a real push of a tenth of a metre a second.
// The printer of the office remembers page three (cook/FAMILY.md: it is stuck) and tries again.
import { THREE, all, between, eye, irregular, isNight, lifeOf, nextRoom, say, things, tone } from './life_common.js';

const NEAR = 10, CLEAR = 1.35;                               // metres: doors one can hear; so far must a person stand from a door that falls shut
const SHOVE = 0.13;                                          // m/s: a sheet slides some millimetres, a tin does not fall
const QUIET = /^(paper|cardboard|plastic|metal_thin|metal|wood|cork|rubber|leather)$/;
/** What the printer does with page three: [second, what, hertz or gain, how long]. k relay, s stepping motor, r rollers that slip on the paper, b its two tones. */
const PRINT = [[0, 'k', 0.35, 0], [0.7, 's', 330, 0.34], [1.15, 's', 415, 0.18], [1.5, 's', 262, 0.62], [2.5, 's', 392, 0.5], [2.6, 'r', 0.5, 0], [3.6, 's', 392, 0.5], [3.7, 'r', 0.55, 0], [4.9, 's', 370, 0.7], [5.0, 'r', 0.6, 0], [6.2, 's', 247, 0.3], [6.9, 'b', 1760, 0.14], [7.15, 'b', 1320, 0.22]];
const _p = new THREE.Vector3(), _q = new THREE.Vector3(), _i = new THREE.Vector3(), HALF = { x: 1.6, y: 1.3, z: 1.6 };

export default {
  name: 'life_rooms', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.off = []; this.open = new Map(); this.blow = 0; this.look = 0; this.pages = 0; this.leaf = null; const life = this.life, r = this.r;
    const u = sys.events?.on?.('opening', (e) => { const id = String(e?.id ?? ''); if (!id || id.startsWith('life_')) return; if (e.kind === 'window' || /front|patio|garage/.test(id)) { if ((e.open01 ?? 0) > 0.08) this.open.set(id, e.open01); else this.open.delete(id); } }); if (typeof u === 'function') this.off.push(u);
    life.act({ id: 'draught', family: 'door', loud: 0, every: [20, 75], first: [4, 18], max: 12, solo: true, when: () => this.open.size > 0 && (sys.fx?.wind?.speed ?? 0) > 1.6 && this.doors(20) !== null, start: () => { this.leaf = this.doors(20); if (!this.leaf) return false; this.home = this.leaf.value; this.swings = 1 + Math.floor(r() * 3); this.wait = 0; this.to = r() < 0.5 ? 1 : -1; }, update: (dt) => this.swing(dt), stop: () => { this.leaf = null; } });
    life.act({ id: 'settle', family: 'settle', loud: 0, every: [190, 520], first: [50, 190], max: 2, when: () => !!sys.physics?.near && !!sys.world?.current, start: () => this.settle() });
    life.act({ id: 'printer', family: 'office', loud: 1, every: [800, 1900], first: [150, 500], max: 12, when: () => (this.asked || !isNight(sys)) && this.pages < 3 && this.printer() !== null, start: () => { this.step = 0; this.pages++; }, update: (dt, t) => this.print(t) });
  },
  dispose() { for (const id of ['draught', 'settle', 'printer']) this.life.drop(id); for (const f of this.off) f(); this.off.length = 0; },

  update(dt) {
    if ((this.look -= dt) > 0) return; this.look = 0.4; if ((this.seek = (this.seek ?? 0) - 1) <= 0) { this.seek = 8; this.keys(); } const a = all(this.sys, 'life_air')[0], b = a ? a.goal ?? 0 : 0; if (b === this.blow) return; this.blow = b; this.pressure(b > 0 ? 1 : -1);
  },

  // ---------------------------------------------------------------- doors
  /** Leaves on hinges inside the house, never those to the outside. */
  inner(d) { const id = String(d.node.userData?.id ?? d.node.name), j = d.door?.joint; return d.role === 'leaf' && !!j && j.angular !== false && !/front|patio|garage/.test(id) && !j.hand && !j.locked && !j.motor; },
  /** The joint of a door that stands ajar by more than `from` degrees, near the person but not in his hand and not beside him; the nearest one. */
  doors(from) {
    const l = all(this.sys, 'door_lock'), e = eye(this.sys); let best = null, d = NEAR * NEAR; for (let i = 0; i < l.length; i++) { const x = l[i]; if (!this.inner(x)) continue; const j = x.door.joint; if (Math.abs(j.value - j.min) < from) continue; x.node.getWorldPosition(_p); const q = _p.distanceToSquared(e); if (q > CLEAR * CLEAR && q < d && Math.abs(_p.y - e.y) < 3) { d = q; best = j; } } return best;
  },
  /** Two or three slow swings that get smaller; with a strong gust it may fall shut, when nothing else is loud. */
  swing(dt) {
    const j = this.leaf; if (!j || j.hand || j.locked) return true; if ((this.wait -= dt) > 0) return false; if (this.swings-- <= 0) return true; const wind = this.sys.fx?.wind?.speed ?? 0, way = j.value - j.min;
    if (way > 0 && way < 70 && wind > 2.3 && this.r() < 0.22 && this.life.holder === null && this.free(j)) { j.target(j.min, { speed: 190 }); this.life.hush(3); return true; }
    const by = Math.min(24, 5 * wind) * (0.5 + 0.5 * this.r()) * (this.swings + 1) / 2; j.target(Math.max(j.min + 6, Math.min(j.max, this.home + this.to * by)), { speed: 16 + 6 * wind }); if (this.r() < 0.35 && j.node) say(this.sys, 'wood_creak', j.node, 0.12 + 0.1 * this.r(), 1.35 + 0.2 * this.r()); this.to = -this.to; this.wait = between(this.r, 1.3, 2.6); return false;
  },
  /** Nobody stands where the leaf will go. */
  free(j) { if (!j.node?.getWorldPosition) return false; j.node.getWorldPosition(_p); return Math.hypot(_p.x - eye(this.sys).x, _p.z - eye(this.sys).z) > CLEAR; },
  /** The blower starts (1) or stops (-1): the nearest shut door ticks against its strike, the nearest one ajar moves by two degrees. */
  pressure(way) {
    const l = all(this.sys, 'door_lock'), e = eye(this.sys); let shut = null, d = 64; for (let i = 0; i < l.length; i++) { const x = l[i]; if (!this.inner(x) || Math.abs(x.door.joint.value - x.door.joint.min) > 0.5) continue; x.node.getWorldPosition(_p); const q = _p.distanceToSquared(e); if (q < d) { d = q; shut = x.node; } }
    if (shut) say(this.sys, 'latch_door', shut, 0.045 + 0.03 * this.r(), 1.1); const j = this.doors(4); if (j && !j.motor) j.target(Math.max(j.min + 3, Math.min(j.max, j.value - way * between(this.r, 1.5, 4))), { speed: 5 });
  },

  // ---------------------------------------------------------------- the next room
  /** One light thing in a room that is not in view gives way by some millimetres. Nothing that breaks, nothing big. */
  settle() {
    const P = this.sys.physics, room = nextRoom(this.sys, this.r, _q); if (!room) return false; _q.y += 1.0; let pick = null, n = 0; for (const x of P.near(_q, HALF)) { const m = x.mass ?? 1; if (!x.body || x.held || !(m > 0.01 && m < 0.5) || x.hs?.breakable || x.hs?.hang || !QUIET.test(x.mat ?? x.hs?.mat ?? '') || x.lv?.lengthSq?.() > 1e-4) continue; n++; if (this.r() < 1 / n) pick = x; }
    if (!pick) return false; const a = this.r() * 6.283, m = pick.mass; _i.set(Math.cos(a) * SHOVE * m, 0.15 * SHOVE * m, Math.sin(a) * SHOVE * m); P.impulse(pick.node, _i); pick.node.getWorldPosition(_p); const mat = pick.mat ?? pick.hs?.mat; if (mat === 'paper' || mat === 'cardboard') say(this.sys, 'page_turn', _p, 0.14, 0.8 + 0.3 * this.r()); else try { this.sys.audio?.impact?.(mat, 'wood', 0.10, _p); } catch { /* silent */ } return true;
  },

  // ---------------------------------------------------------------- the printer
  printer() { const l = things(this.sys, 'printer', (e) => /printer/i.test(`${e.id ?? ''} ${e.asset ?? ''} ${e.hs?.name ?? ''}`) && !e.hs?.part); return l[0] ?? null; },
  /** Its green key tries page three again, the red one gives up. */
  keys() {
    const p = this.printer()?.node; if (!p || p === this.wired) return; const J = this.sys.joints; p.traverse((n) => { const k = this.sys.hs(n).part, go = /^(key_)?ok$/.test(k ?? ''); if (!go && !/^(key_)?cancel$/.test(k ?? '')) return; const j = J?.of?.(n); if (!j) return; this.wired = p; this.off.push(j.on('press', () => { this.life.stop('printer'); if (go) { this.pages = Math.min(this.pages, 1); this.asked = true; this.life.play('printer'); this.asked = false; } else say(this.sys, 'relay', p, 0.3); })); });
  },
  print(t) {
    const p = this.printer(); if (!p) return true; while (this.step < PRINT.length && t >= PRINT[this.step][0]) { const [, what, x, len] = PRINT[this.step++]; if (what === 'k') say(this.sys, 'relay', p.node, x); else if (what === 'r') say(this.sys, 'page_turn', p.node, x, 1.45); else if (what === 'b') tone(this.sys, { at: p.node, freq: x, db: 52, gain: 0.5, attack: 0.004, hold: len, decay: 0.05 }); else tone(this.sys, { at: p.node, freq: x, partials: [1, 0.5, 0.65, 0.3, 0.35, 0.2, 0.2], db: 47, gain: 0.5, attack: 0.03, hold: len, decay: 0.05, glide: 40, cut: 2600 }); } return this.step >= PRINT.length;
  },
};
