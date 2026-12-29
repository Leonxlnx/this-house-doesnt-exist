// Biscuit, heard from the next room: claws on the boards, the tag on the collar, a shake after a nap, water at the bowl, lying down with a sigh,
// the squeaky bone. When it rings he barks and runs to the door. When somebody squeezes his toy (event 'squeak') or something breaks he comes running as far
// as the next room, listens, says a word and trots off again; not every time, a dog has heard it before.
// One never sees him, so he is only ever in a room that is not in view, and he is quiet at once when somebody comes in there.
// This afternoon he is out for ice with Mark and Theo (cook/FAMILY.md part 1) and is back a quarter of an hour after four; in the morning, in the evening and at night he is home.
import { THREE, bark, between, irregular, isNight, minutes, lifeOf, nextRoom, say, seen, things, tone } from './life_common.js';

const LEFT = 15 * 60 + 40, BACK = 16 * 60 + 21;              // minutes of the day: the pickup drives off, and is back with the ice
const HARD = /glass|ceramic|stone/, CALLED = 1e6;            // what makes a dog look up when it breaks; acts that never come by themselves
const PACE = 0.72, STEPS = 4;                                // seconds for one round of four paws at a walk; claws that touch the floor per round
const ACTS = ['walk', 'shake', 'drink', 'lie', 'scratch', 'toy', 'bark', 'come'], FRONT = new THREE.Vector3(5.8, 0, -0.6), WHINE = [1, 0.25, 0.4, 0.1];            // inside of the front door
const _p = new THREE.Vector3();

export default {
  name: 'life_dog', house: true,
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.r = this.life.rand; this.at = new THREE.Vector3(); this.to = new THREE.Vector3(); this.room = null; this.wait = 0; this.left = 0; this.part = null; this.asked = ''; this.deaf = 0; this.what = 'toy'; this.phase = 'run'; const life = this.life;
    const act = (id, every, first, start, update) => life.act({ id: `dog_${id}`, family: 'dog', loud: 0, every, first, max: 25, when: () => this.home && !!sys.world?.current && (every[0] < CALLED || this.asked === id), start: () => { this.room = nextRoom(sys, this.r, this.at); if (!this.room) return false; this.wait = 0; return start() !== false; }, update: (dt) => this.watched() || update(dt) });
    act('walk', [120, 300], [25, 90], () => { this.goal(); this.left = 8 + Math.floor(this.r() * 14); this.last = this.r() < 0.4; }, (dt) => this.walk(dt));
    act('shake', [260, 640], [70, 240], () => { this.left = 11 + Math.floor(this.r() * 5); this.n = 0; }, (dt) => this.shake(dt));
    act('drink', [380, 900], [120, 400], () => { const b = this.bowl(); if (b === false) return false; this.left = 14 + Math.floor(this.r() * 16); this.n = 0; }, (dt) => this.drink(dt));
    act('lie', [300, 760], [160, 420], () => { this.n = 0; }, (dt) => this.lie(dt));
    act('scratch', [420, 1000], [200, 600], () => { this.left = 9 + Math.floor(this.r() * 8); }, (dt) => { if ((this.wait -= dt) > 0) return false; this.wait = 0.115; say(sys, 'cushion', this.at, 0.10, 1.7); say(sys, 'keys_jingle', this.at, 0.035, 1.9); return --this.left <= 0; });
    act('toy', [340, 900], [90, 420], () => { this.left = 3 + Math.floor(this.r() * 9); this.squeak = between(this.r, 1250, 1500); }, (dt) => this.toy(dt));
    act('bark', [CALLED, CALLED], [CALLED, CALLED], () => { this.left = 3 + Math.floor(this.r() * 4); this.n = 0; this.wait = between(this.r, 0.5, 1.1); this.toward(FRONT); }, (dt) => this.alarm(dt));
    act('come', [CALLED, CALLED], [CALLED, CALLED], () => { this.phase = 'run'; this.n = 0; this.left = 1 + Math.floor(this.r() * 2); this.wait = between(this.r, 0.25, 0.8); this.toward(this.from); }, (dt) => this.come(dt));
    this.from = new THREE.Vector3(); this.off = []; const on = (n, f) => { const u = sys.events?.on?.(n, f); if (typeof u === 'function') this.off.push(u); };
    on('doorbell', () => this.call('bark')); on('squeak', (e) => { if ((e?.loud ?? 1) > 0.3) this.hear(e?.at, 'toy'); });
    on('break', (e) => { if (HARD.test(e?.mat ?? '')) this.hear(e.point, 'crash'); }); on('pane', (e) => { if (e?.state === 'broken' && !e.silent) this.hear(e.point, 'crash'); });
    on('bang', (e) => this.hear(e?.at, 'bang'));                       // what is left of the fireworks (life_town.js): he does not like that at all
  },
  dispose() { for (const id of ACTS) this.life.drop(`dog_${id}`); for (const f of this.off) f(); this.off.length = 0; },
  get home() { const m = minutes(this.sys); return m < LEFT || m >= BACK; },
  /** Drops what he is doing and does this. Only from here: a bark without a bell, minutes later, would be a riddle. */
  call(id) { if (!this.home) return false; for (const x of ACTS) this.life.stop(`dog_${x}`); this.asked = id; const ok = this.life.play(`dog_${id}`); this.asked = ''; return ok; },
  /** at: where the noise was. While he is there and hears his toy again he has more to say; otherwise he answers now and then, once in one to three minutes. */
  hear(at, what) {
    const L = this.life; if (L.is('dog_come')) { if (what === 'toy' && this.phase === 'talk' && this.left < 3) this.left++; return; } if (L.t < this.deaf || L.is('dog_bark') || !this.home) return;
    this.deaf = L.t + between(this.r, 55, 170); if (this.r() > ({ toy: 0.85, bang: 0.5 }[what] ?? 0.7)) return; this.what = what; this.from.copy(at?.isVector3 ? at : this.sys.camera?.position ?? FRONT); this.call('come');
  },
  /** Somebody looks into the room or stands beside him: he has gone. */
  watched() { return !this.room || seen(this.sys, this.room) || this.sys.world?.current === this.room; },
  /** Another point of the same room, two to four metres away. */
  goal() { const b = this.sys.world.plan.rooms.get(this.room).boxes[0]; this.to.set(between(this.r, b.min.x + 0.6, b.max.x - 0.6), this.at.y, between(this.r, b.min.z + 0.6, b.max.z - 0.6)); },
  step(gain) { try { this.sys.audio?.step?.(this.floor(), { at: this.at, gain, db: 33 }); } catch { /* silent */ } say(this.sys, 'button_up', this.at, 0.10 * gain, 1.75 + 0.3 * this.r()); },
  floor() { return /kitchen|mudhall|bath|laundry|powder/.test(this.room ?? '') ? 'stone' : /primary|guest|loft/.test(this.room ?? '') ? 'carpet' : 'wood'; },
  /** The bone of rubber: pressed it goes up, let go it goes down and thinner. Two or three in a row, then he looks whether somebody comes. */
  toy(dt) { if ((this.wait -= dt) > 0) return false; const f = this.squeak * (0.94 + 0.12 * this.r()), len = between(this.r, 0.05, 0.16); tone(this.sys, { at: this.at, freq: f, partials: WHINE, db: 55, gain: 0.5, attack: 0.012, hold: len, decay: 0.03, glide: f * 0.24, cut: 5200 }); tone(this.sys, { at: this.at, freq: f * 0.9, partials: WHINE, db: 46, gain: 0.5, attack: 0.01, hold: 0.05, decay: 0.05, glide: -f * 0.2, cut: 4200, delay: len + 0.09 }); this.wait = this.r() < 0.6 ? between(this.r, 0.24, 0.5) : irregular(this.r, 1.8, 0.8, 5); return --this.left <= 0; },
  /** The way to a place in the house (the front door, a noise), as far as his room goes. */
  toward(p) { const b = this.sys.world.plan.rooms.get(this.room).boxes[0]; this.to.copy(p); this.to.x = Math.max(b.min.x + 0.5, Math.min(b.max.x - 0.5, this.to.x)); this.to.z = Math.max(b.min.z + 0.5, Math.min(b.max.z - 0.5, this.to.z)); this.to.y = this.at.y; },
  /** Two or three barks where he lay, a gallop towards the door, and more barks there. */
  alarm(dt) {
    if ((this.wait -= dt) > 0) return false; _p.subVectors(this.to, this.at); const d = _p.length(), n = this.n++; if (n % 3 === 0 || d < 0.4) { _p.copy(this.at).y += 0.45; bark(this.sys, this.r, _p, 88); this.wait = this.r() < 0.6 ? between(this.r, 0.24, 0.36) : between(this.r, 0.5, 1.1); return --this.left <= 0; }
    this.at.addScaledVector(_p, Math.min(1, 0.42 / d)); this.step(1.2); this.tag(0.16); this.wait = 0.10 + 0.05 * this.r(); return false;
  },
  /** Claws at a gallop, a stop with the tag swinging on, a moment with the head on one side, then a word: a whine or a small bark for the toy, a real one for a crash. And off again. */
  come(dt) {
    if (this.phase === 'go') return this.walk(dt); if ((this.wait -= dt) > 0) return false;
    if (this.phase === 'run') { _p.subVectors(this.to, this.at); const d = _p.length(); if (d > 0.4 && this.n++ < 40) { this.at.addScaledVector(_p, Math.min(1, 0.36 / d)); this.step(1.05); if (this.r() < 0.6) this.tag(0.12); this.wait = 0.10 + 0.05 * this.r(); return false; } this.phase = 'talk'; this.tag(0.2); this.wait = between(this.r, 0.4, 1.1); return false; }
    if (this.left-- > 0) { _p.copy(this.at).y += 0.45; if (this.what === 'crash') bark(this.sys, this.r, _p, 84); else if (this.what === 'toy' && this.r() < 0.45) bark(this.sys, this.r, _p, 77); else this.whine(_p); this.wait = irregular(this.r, 0.9, 0.45, 2.4); return false; }
    this.phase = 'go'; this.goal(); this.left = 5 + Math.floor(this.r() * 5); this.last = false; this.wait = between(this.r, 0.3, 1.2); return false;
  },
  /** Mouth shut: up, a little break, down. */
  whine(at) { const f = between(this.r, 560, 760); tone(this.sys, { at, freq: f, partials: WHINE, db: 60, gain: 0.5, attack: 0.05, hold: between(this.r, 0.16, 0.34), decay: 0.06, glide: f * 0.4, cut: 3200 }); tone(this.sys, { at, freq: f * 1.36, partials: WHINE, db: 56, gain: 0.5, attack: 0.03, hold: 0.12, decay: 0.12, glide: -f * 0.3, cut: 3000, delay: 0.42 }); },
  tag(gain) { say(this.sys, 'keys_jingle', this.at, gain, 1.75 + 0.2 * this.r()); },
  walk(dt) {
    if ((this.wait -= dt) > 0) return false; this.wait = (PACE / STEPS) * (0.85 + 0.3 * this.r()); _p.subVectors(this.to, this.at); const d = _p.length(); if (d < 0.25) this.goal(); else this.at.addScaledVector(_p, 0.17 / d);           // 0.17 m for every paw: a relaxed walk of 0.95 m/s
    this.step(0.7 + 0.4 * this.r()); if (this.r() < 0.3) this.tag(0.035 + 0.04 * this.r()); if (--this.left > 0) return false; if (this.last) { this.last = false; this.left = 1; this.wait = 0.6; say(this.sys, 'cushion', this.at, 0.22, 0.8); return false; } return true;
  },
  /** Head first, then the whole dog: seven turns a second, dying away. */
  shake(dt) { if ((this.wait -= dt) > 0) return false; this.wait = 0.075 + 0.012 * this.n * 0.3; const k = Math.sin((Math.PI * (this.n + 1)) / (this.n + this.left + 1)); this.n++; this.tag(0.10 + 0.22 * k); if (this.n % 2) say(this.sys, 'cloth', this.at, 0.3 * k, 1.5); return --this.left <= 0; },
  bowl() { const l = things(this.sys, 'bowl', /dog.?bowl|bowl.?dog|water bowl/i); if (!l.length) return null; for (const e of l) { e.node.getWorldPosition(_p); const room = this.sys.world.roomAt(_p); if (room && !seen(this.sys, room) && room !== this.sys.world.current) { this.room = room; this.at.copy(_p); return true; } } return false; },
  drink(dt) { if ((this.wait -= dt) > 0) return false; this.wait = 0.29 + 0.05 * this.r(); this.n++; say(this.sys, 'drip', this.at, 0.35 + 0.15 * this.r(), 0.8 + 0.12 * this.r()); if (this.n % 4 === 0) this.tag(0.02); if (this.r() < 0.05) this.wait = 0.9; return --this.left <= 0; },
  /** Two turns on the spot, down, a long breath. */
  lie(dt) {
    if ((this.wait -= dt) > 0) return false; const n = this.n++; if (n < 7) { this.step(0.5); this.wait = 0.22 + 0.08 * this.r(); return false; } if (n === 7) { say(this.sys, 'cushion', this.at, 0.3, 0.75); this.tag(0.09); this.wait = irregular(this.r, 2.2, 1.2, 5); return false; }
    say(this.sys, 'candle_out', this.at, isNight(this.sys) ? 0.12 : 0.17, 0.42); return true;
  },
};
