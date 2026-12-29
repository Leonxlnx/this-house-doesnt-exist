// Projector of the loft: {"behavior":"projector"} on the root, parts lens and led (screen materials: dark until something is drawn on them), power (a press joint). The picture appears on the nearest
// projector_screen.js, its films are in projector_films.js. projector_remote.js calls key(part) with power, up, down, left, right, ok, menu, play, vol_up, vol_down, mute, c1, c2.
// The room gets light from the picture: one small light in front of the cloth follows its brightness.
import { H, ORDER, W, films } from './projector_films.js';
const WARM = 2.6, COOL = 9, REACH = 9, STRENGTH = 0.15, VOLUMES = 12, WATTS = 24;              // seconds until the picture is bright, seconds the fan runs on, metres to the screen, emission of a white pixel, steps, light of a white picture
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), FONT = 'Inter, "Helvetica Neue", Arial, sans-serif';

export default {
  name: 'projector',
  setup(node, hs, sys) {
    this.sys = sys; this.on = false; this.t = 0; this.cool = 0; this.film = 'menu'; this.pick = 0; this.paused = this.muted = false; this.volume = 7; this.time = 0; this.last = 0; this.shown = 0; this.screen = this.lamp = this.fan = this.noise = null; this.playing = null; this.wired = false; this.level = 0; this.off = [];
    this.parts = {}; node.traverse((n) => { const p = sys.hs(n).part; if (p) this.parts[p] = n; }); this.lens = this.led = null;
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.silence(); this.fan?.stop?.(); this.fan = null; this.lamp?.remove?.(); this.lamp = null; this.lens?.stop?.(); this.led?.stop?.(); this.lens = this.led = null; this.screen?.stop?.(); this.screen = null; },
  /** Glass and lamp of the housing. */
  show() {
    const { sys, parts } = this; if (!this.lens && parts.lens) this.lens = sys.screen?.(parts.lens, 64, 64, (c) => { const g = c.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#ffffff'); g.addColorStop(0.45, '#dfeaff'); g.addColorStop(0.8, '#5c6f94'); g.addColorStop(1, '#0a0e18'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); return true; }, { hz: 0, strength: 9 }) ?? null;
    if (!this.led && parts.led) this.led = sys.screen?.(parts.led, 8, 8, (c) => { c.fillStyle = this.on ? '#6fb4ff' : '#ff4a2e'; c.fillRect(0, 0, 8, 8); return true; }, { hz: 0, strength: 2.4 }) ?? null; if (this.lens && !this.on) this.lens.level = 0; if (this.led) { this.led.level = this.on ? 1 : 0.5; this.led.redraw?.(); } this.lit = true;
  },
  /** The cloth it shines on. */
  cloth() { if (this.wall?.node?.parent) return this.wall; const { Vector3 } = this.sys.THREE, p = this.node.getWorldPosition(new Vector3()), q = new Vector3(); let d = REACH; this.wall = null; for (const s of this.sys.byBehavior?.('projector_screen') ?? []) { const l = s.node.getWorldPosition(q).distanceTo(p); if (l < d) { d = l; this.wall = s; } } return this.wall; },

  // ================================================================ keys
  power(on = !this.on) {
    if (on === this.on) return; const { sys } = this, s = this.cloth(); this.on = on; this.t = 0; this.film = 'menu'; this.paused = false; this.show(); this.beep(on ? [880, 1320] : [1320, 880]);
    if (on) { this.time = 0; s?.roll?.(false); const n = s?.picture; if (n && !this.screen) this.screen = sys.screen?.(n, W * (this.fine = sys.shot ? 2 : 1), H * this.fine, (c, t) => this.draw(c, t), { hz: 30, strength: STRENGTH }) ?? null; if (this.screen) { this.screen.hz = 30; this.screen.level = 0; this.screen.redraw?.(); } if (s && !this.lamp) this.lamp = sys.lights?.small?.(s.glow ?? s.node, { type: 'rect', watts: WATTS, kelvin: 6000, range: 6.5, level: 0 }) ?? null; this.fan ??= sys.audio?.loop?.('pc_fan', { at: this.node, gain: 0 }) ?? null; }
    else { this.cool = COOL; this.silence(); if (this.screen) { this.screen.level = 0; this.screen.hz = 0; } this.lamp?.set?.(0); }
  },
  beep(f) { f.forEach((x, i) => { try { this.sys.audio?.tone?.({ at: this.node, freq: x, type: 'sine', db: 46, gain: 0.5, attack: 0.004, hold: 0.07, decay: 0.05, delay: i * 0.13 }); } catch { /* no sound */ } }); },
  key(part) {
    if (part === 'power') return this.power(); const c = /^c([12])$/.exec(part); if (!this.on) { if (c || part === 'ok' || part === 'menu') { this.power(true); if (c) this.next = ORDER[c[1] - 1]; } return; } if (this.t < WARM * 0.6) return; if (c) return this.play(ORDER[c[1] - 1]);
    if (part === 'vol_up' || part === 'vol_down') { this.volume = clamp(this.volume + (part === 'vol_up' ? 1 : -1), 0, VOLUMES); this.muted = false; this.shown = 2.2; } else if (part === 'mute') { this.muted = !this.muted; this.shown = 2.2; } else if (part === 'menu') this.film = 'menu';
    else if (this.film === 'menu') { if (part === 'left' || part === 'right' || part === 'up' || part === 'down') this.pick = 1 - this.pick; else if (part === 'ok' || part === 'play') this.play(ORDER[this.pick]); } else if (part === 'ok' || part === 'play') this.paused = !this.paused; else if (part === 'left') this.time = Math.max(0, this.time - 5); else if (part === 'right') this.time += 5;
  },
  play(name) { if (!films[name]) return; this.film = name; this.pick = Math.max(0, ORDER.indexOf(name)); this.time = 0; this.paused = false; },
  silence() { this.noise?.stop?.(); this.noise = null; this.playing = null; },

  // ================================================================ every picture
  get bright() { return this.on ? clamp((this.t - 0.7) / (WARM - 0.7), 0, 1) ** 1.6 : 0; },
  update(dt) {
    if (!this.wired && this.parts.power && this.sys.joints?.of?.(this.parts.power)) { this.wired = true; this.off.push(this.sys.joints.of(this.parts.power).on('press', () => this.power())); }
    if (!this.lit) this.show(); if (!this.on) { if (this.cool > 0) { this.cool -= dt; if (this.fan) this.fan.gain = 0.5 * Math.min(1, this.cool / 2); if (this.cool <= 0) { this.fan?.stop?.(); this.fan = null; } } return; }
    this.t += dt; if (this.shown > 0) this.shown -= dt; const s = this.cloth(), b = this.bright * (s ? s.open : 0), f = films[this.film]; if (this.next && this.t > WARM) { this.play(this.next); this.next = null; } if (this.fan) this.fan.gain = 0.5 * Math.min(1, this.t / 1.5); if (this.screen) this.screen.level = b; if (this.led) this.led.level = this.t < WARM ? (Math.sin(this.t * 9) > 0 ? 1 : 0.1) : 1;
    const want = b * f.light(this.time) + 0.015 * b; this.level += (want - this.level) * (1 - Math.exp(-dt * 9)); this.lamp?.set?.(this.level); if (this.lens) this.lens.level = this.bright * (0.35 + 0.65 * f.light(this.time)); const sound = f.sound && !this.paused && !this.muted && this.volume > 0 && b > 0.5 ? f.sound : null;
    if (sound !== this.playing) { this.silence(); if (sound) { this.noise = this.sys.audio?.loop?.(sound, { at: s?.node ?? this.node, gain: 0 }) ?? null; this.playing = sound; } } if (this.noise) this.noise.gain = 1.1 * (this.volume / VOLUMES) ** 1.4;
  },
  draw(c, now) {
    const dt = clamp(now - this.last, 0, 0.1); this.last = now; if (!this.on) return false; c.setTransform?.(this.fine ?? 1, 0, 0, this.fine ?? 1, 0, 0); c.globalAlpha = 1; if (!this.paused) this.time += dt; c.save(); films[this.film].draw(c, this.time, this.pick); c.restore();
    if (this.paused) { c.fillStyle = 'rgba(12,14,18,.55)'; c.beginPath(); c.arc(W / 2, H / 2, 44, 0, Math.PI * 2); c.fill(); c.fillStyle = '#fff'; c.fillRect(W / 2 - 16, H / 2 - 19, 11, 38); c.fillRect(W / 2 + 5, H / 2 - 19, 11, 38); }
    if (this.shown > 0) { c.fillStyle = 'rgba(12,14,18,.72)'; c.beginPath(); c.roundRect(W / 2 - 150, H - 78, 300, 40, 12); c.fill(); c.font = `600 18px ${FONT}`; c.textAlign = 'left'; c.textBaseline = 'middle'; c.fillStyle = '#fff'; c.fillText(this.muted ? 'Muted' : 'Volume', W / 2 - 132, H - 57); for (let i = 0; i < VOLUMES; i++) { c.fillStyle = !this.muted && i < this.volume ? '#fff' : 'rgba(255,255,255,.25)'; c.fillRect(W / 2 - 46 + i * 15, H - 65, 10, 16); } }
    return true;
  },
  prompt(ev) { return ev?.held ? null : this.on ? 'Turn off projector' : 'Turn on projector'; },
  interact(kind, ev) { if (kind !== 'use' || ev.held) return false; this.power(); return true; },
};
