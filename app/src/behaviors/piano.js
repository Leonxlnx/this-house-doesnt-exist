// Upright piano (blender/assets/study/piano.py). Every key is a press joint with hs.note and hs.lever; the engine's play mode moves the keys,
// this file lets them sound, turns them about their balance pins, throws the hammers, reads the three pedals and runs the self-playing system.
// Space holds the sustain pedal while somebody plays. With the fallboard closed the keys do not move.
import { PIECES } from './study_music.js';

const RAD = Math.PI / 180;
const STRIKE = 0.026, FALL = 9;              // seconds a hammer needs to the string; how fast it drops back, strokes per second
const CHECK = 0.42;                          // a held key keeps its hammer this far from rest (share of the stroke)
const OPEN = 0.72;                           // the fallboard is out of the way from here on
const SOFT = 0.72, FELT = 0.36;              // how much force the soft and the practice pedal leave
const REST = 1.2;                            // seconds before the self-playing system begins
const GAP = 0.075;                           // a key must be up this long before it can strike again

const show = (n) => { if (!n.matrixAutoUpdate) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; } };

export default {
  name: 'piano',
  setup(node, hs, sys) {
    const T = sys.THREE; this.node = node; this.sys = sys; this.keys = []; this.byNote = new Map(); this.parts = {}; this.inside = []; this.off = []; this.bound = false; this.down = 0; this.shut = null; this.space = false; this.playing = false;
    this.X = new T.Vector3(1, 0, 0); this.q = new T.Quaternion(); this.busy = []; this.auto = { on: false, t: 0, i: 0, held: [] };
    const hammers = new Map();
    node.traverse((n) => {
      const h = n === node ? null : sys.hs(n); if (!h) return;
      if (h.part === 'key' && Number.isFinite(h.note)) this.keys.push({ node: n, note: h.note, lever: h.lever ?? 0.2, q0: n.quaternion.clone(), joint: null, on: false, sound: null, hammer: null });
      else if (h.part === 'hammer') hammers.set(h.note, { node: n, q0: n.quaternion.clone(), stroke: (h.stroke ?? 21) * RAD, s: 0, up: false, live: false, key: null });
      else if (h.part) this.parts[h.part] = n;
      if (h.part === 'action' || h.part === 'hammer') this.inside.push(n);
    });
    for (const k of this.keys) { this.byNote.set(k.note, k); const h = hammers.get(k.note); if (h) { k.hammer = h; h.key = k; } }
    for (const n of node.children) { const nm = n.userData?.name ?? n.name ?? ''; if (/^(tuning_pins|bass_strings|wire_strings)/.test(nm)) this.inside.push(n); }
    if (this.parts.lamp) this.parts.lamp.visible = false;
    const capture = () => { this.free?.(); this.free = sys.input?.capture?.((e) => this.typed(e)); };
    this.off.push(sys.events.on('play', (e) => { if (e.on && e.node === node) { this.playing = true; sys.audio?.piano?.prepare?.(); this.pause(); capture(); } else if (this.playing && !e.on) { this.playing = false; this.free?.(); this.free = null; this.hold(false); } }));
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.free?.(); this.free = null; this.pause(); for (const k of this.keys) { k.sound?.release?.(); k.sound = null; } },

  /** The joints exist as soon as physics has seen the room. */
  bind() {
    const { sys, parts } = this, J = (n) => (n ? sys.joints.of(n) : null); if (this.keys.length && !J(this.keys[0].node)) return; this.bound = true;
    for (const k of this.keys) {
      k.joint = J(k.node); if (!k.joint) continue;
      this.off.push(k.joint.on('press', (e) => this.strike(k, e?.velocity ?? 0.6)), k.joint.on('release', () => this.lift(k)), k.joint.on('change', (v) => { k.node.quaternion.copy(k.q0).multiply(this.q.setFromAxisAngle(this.X, Math.asin(Math.min(0.2, v / k.lever)))); show(k.node); }));
    }
    this.fall = J(parts.fallboard); this.desk = J(parts.desk); this.top = J(parts.lid); this.damp = J(parts.sustain); this.soft = J(parts.soft); this.mute = J(parts.mute); this.player = J(parts.player);
    if (this.fall) { const f = () => this.board(this.fall.open01); this.off.push(this.fall.on('change', f)); f(); }
    if (this.top) { const f = () => this.look(this.top.open01 > 0.004); this.off.push(this.top.on('change', f)); f(); } else this.look(true);
    if (this.damp) this.off.push(this.damp.on('change', () => this.pedal()));
    if (this.player) { this.off.push(this.player.on('open', () => this.start()), this.player.on('close', () => this.pause())); }
  },
  /** Hammers, strings and pins are drawn only while the lid is up. */
  look(open) { if (this.seen === open) return; this.seen = open; for (const n of this.inside) n.visible = open; },
  /** Fallboard: the music desk folds away in time, the keys are locked under the closed board. */
  board(o) {
    const shut = o < OPEN; if (this.desk) { if (o > 0.9 && this.flat !== false) { this.flat = false; this.desk.target(this.desk.max); } else if (o < 0.86 && this.flat !== true) { this.flat = true; this.desk.target(this.desk.min, { speed: 260 }); } }
    if (shut === this.shut) return; this.shut = shut; for (const k of this.keys) if (k.joint) { if (shut) k.joint.lock('fallboard'); else k.joint.unlock(); }
  },
  pedal() { const v = this.damp && this.damp.open01 > 0.45 ? 1 : 0; if (v === this.down) return; this.down = v; this.sys.audio?.piano?.setPedal?.(v); },
  hold(on) { if (on === this.space) return; this.space = on; if (this.damp) this.damp.target(on ? this.damp.max : this.damp.min, on ? { speed: 90, hold: true } : { speed: 90 }); else { this.down = on ? 1 : 0; this.sys.audio?.piano?.setPedal?.(this.down); } },
  typed(e) { if (e.code !== 'Space') return false; this.hold(e.type !== 'keyup'); return e.type !== 'keyup'; },

  force(v) { return Math.min(1, v * (this.mute?.open01 > 0.45 ? FELT : 1) * (this.soft?.open01 > 0.45 ? SOFT : 1)); },
  strike(k, v) {
    k.sound?.release?.(); k.on = true; k.sound = this.sys.audio?.piano?.note?.(k.note, this.force(v), { at: k.node }) ?? null;
    const h = k.hammer; if (h) { h.up = true; if (!h.live) { h.live = true; this.busy.push(h); } }
  },
  lift(k) { k.on = false; k.sound?.release?.(); k.sound = null; },

  // ---------------------------------------------------------------- playing by itself
  /** The music keeps its time also when the person is in another room. */
  get always() { return this.auto?.on === true; },
  start() { const a = this.auto; if (a.on) return; this.sys.audio?.piano?.prepare?.(); a.on = true; a.t = -REST; a.i = 0; a.piece = PIECES[0].notes; if (this.parts.lamp) this.parts.lamp.visible = true; },
  pause() {
    const a = this.auto; if (!a.on) return; a.on = false; for (const h of a.held) this.up(h); a.held.length = 0; if (this.parts.lamp) this.parts.lamp.visible = false;
    if (this.player && this.player.open01 > 0.5) this.player.target(this.player.min);
  },
  /** The key itself goes down; under the closed board only the sound comes. */
  touch(note, v) { const k = this.byNote.get(note); if (!k) return null; if (k.joint && !k.joint.locked) k.joint.finger?.(true, v); else this.strike(k, v); return k; },
  up(h) { const k = h.key; if (!k) return; if (k.joint && !k.joint.locked) k.joint.finger?.(false); else this.lift(k); h.key = null; },
  run(dt) {
    const a = this.auto, n = a.piece; a.t += dt;
    for (let i = a.held.length - 1; i >= 0; i--) { const h = a.held[i]; if (h.end <= a.t) { this.up(h); a.held[i] = a.held[a.held.length - 1]; a.held.pop(); (this.pool ??= []).push(h); } }
    while (a.i < n.length && n[a.i] <= a.t) {
      const note = n[a.i + 2]; for (const h of a.held) if (h.key?.note === note) h.end = 0;
      const h = this.pool?.pop() ?? { key: null, end: 0 }; h.key = this.touch(note, n[a.i + 3]); h.end = a.t + Math.max(0.09, n[a.i + 1]);
      for (let j = a.i + 4; j < n.length && n[j] < h.end + GAP; j += 4) if (n[j + 2] === note && n[j] > n[a.i] + 0.02) { h.end = Math.max(a.t + 0.06, n[j] - GAP); break; }
      if (h.key) a.held.push(h); a.i += 4;
    }
    if (a.i >= n.length && !a.held.length) this.pause();
  },

  update(dt) {
    if (!this.bound) { this.bind(); if (!this.bound) return; }
    if (this.auto.on) this.run(dt);
    for (let i = this.busy.length - 1; i >= 0; i--) {
      const h = this.busy[i]; if (h.up) { h.s += dt / STRIKE; if (h.s >= 1) { h.s = 1; h.up = false; } } else { const to = h.key.on ? CHECK : 0, d = FALL * dt; h.s = h.s > to ? Math.max(to, h.s - d) : Math.min(to, h.s + d); }
      if (this.seen) { h.node.quaternion.copy(h.q0).multiply(this.q.setFromAxisAngle(this.X, -h.stroke * h.s)); show(h.node); }
      if (!h.up && !h.key.on && h.s === 0) { if (!this.seen) { h.node.quaternion.copy(h.q0); show(h.node); } h.live = false; this.busy[i] = this.busy[this.busy.length - 1]; this.busy.pop(); }
    }
  },
  prompt(ev) {
    if (ev?.held) return null; if (ev?.part === 'player') return this.auto.on ? 'Stop the piano' : 'Let the piano play';
    if (ev?.part === 'key' && this.shut) return 'Open the fallboard first'; return null;
  },
};
