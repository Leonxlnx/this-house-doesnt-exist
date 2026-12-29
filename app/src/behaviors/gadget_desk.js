// Small things on a desk that work: {"behavior":"gadget_desk","kind":"calculator"|"router"|"speaker"|"watch"|"stapler"} on the root.
// calculator: press joints with part "k:<label>", a screen (part "screen") that behaves like an LCD. In the hand the number keys of the keyboard work too.
// router: lamps led_a and led_b flicker with the traffic. speaker: keys down, play, up; plays a slow tune on soft tones. watch: hands hour, minute, second. stapler: the arm (part "arm").
const HANDS = { hour: 43200, minute: 3600, second: 60 }, TAU = 2 * Math.PI;
const CODES = { Digit0: '0', Digit1: '1', Digit2: '2', Digit3: '3', Digit4: '4', Digit5: '5', Digit6: '6', Digit7: '7', Digit8: '8', Digit9: '9', Period: '.', Comma: '.', Minus: '−', Equal: '=', Enter: '=', Slash: '÷', Backspace: 'C', KeyC: 'AC', KeyX: '×', KeyP: '+', Numpad0: '0', Numpad1: '1', Numpad2: '2', Numpad3: '3', Numpad4: '4', Numpad5: '5', Numpad6: '6', Numpad7: '7', Numpad8: '8', Numpad9: '9', NumpadDecimal: '.', NumpadAdd: '+', NumpadSubtract: '−', NumpadMultiply: '×', NumpadDivide: '÷', NumpadEnter: '=' };
const DIGITS = 10, OPS = { '+': (a, b) => a + b, '−': (a, b) => a - b, '×': (a, b) => a * b, '÷': (a, b) => a / b };
/** Segments a..g of a seven segment digit. */
const SEG = { 0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg', '-': 'g', E: 'afged' };

/** The way a cheap desk calculator counts: from left to right, no brackets. */
export class Sum {
  constructor() { this.clear(); }
  clear() { this.text = '0'; this.a = null; this.op = null; this.last = null; this.fresh = true; this.error = false; }
  get value() { return parseFloat(this.text); }
  show(v) { if (!Number.isFinite(v) || Math.abs(v) >= 10 ** DIGITS) { this.error = true; this.text = 'E'; return; } let s = Math.abs(v) < 1e-9 ? '0' : String(+v.toPrecision(DIGITS)); if (/e/.test(s)) s = v.toFixed(DIGITS - 1).replace(/\.?0+$/, ''); const n = s.replace(/[-.]/g, '').length; if (n > DIGITS) s = s.slice(0, s.length - (n - DIGITS)).replace(/\.$/, ''); this.text = s; }
  key(k) {
    if (k === 'AC') return this.clear(); if (this.error) return;
    if (/^\d$/.test(k)) { if (this.fresh) { this.text = k; this.fresh = false; } else if (this.text.replace(/[-.]/g, '').length < DIGITS) this.text = this.text === '0' ? k : this.text + k; return; }
    if (k === '.') { if (this.fresh) { this.text = '0.'; this.fresh = false; } else if (!this.text.includes('.')) this.text += '.'; return; }
    if (k === 'C') { this.text = '0'; this.fresh = true; return; }
    if (k === '±') { if (this.value !== 0) this.text = this.text[0] === '-' ? this.text.slice(1) : '-' + this.text; return; }
    if (k === '%') { const v = this.value / 100; this.show(this.op === '+' || this.op === '−' ? this.a * v : v); this.fresh = true; return; }
    if (OPS[k]) { if (this.op && !this.fresh) this.show(OPS[this.op](this.a, this.value)); if (this.error) return; this.a = this.value; this.op = k; this.last = null; this.fresh = true; return; }
    if (k === '=') { if (this.op) { this.last = [this.op, this.value]; this.show(OPS[this.op](this.a, this.value)); this.op = null; } else if (this.last) this.show(OPS[this.last[0]](this.value, this.last[1])); this.fresh = true; }
  }
}
function lcd(c, w, h, sum) {
  c.fillStyle = '#a9b3a0'; c.fillRect(0, 0, w, h); const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, 'rgba(0,0,0,.16)'); g.addColorStop(0.25, 'rgba(0,0,0,0)'); c.fillStyle = g; c.fillRect(0, 0, w, h);
  const W = w / (DIGITS + 1.6), H = h * 0.66, T = W * 0.15, y0 = h * 0.2, seg = (x, s, on) => { c.fillStyle = on ? 'rgba(28,32,30,.90)' : 'rgba(28,32,30,.045)'; const m = y0 + H / 2, l = W * 0.62, p = { a: [x + T * 0.6, y0, l - T * 1.2, T], g: [x + T * 0.6, m - T / 2, l - T * 1.2, T], d: [x + T * 0.6, y0 + H - T, l - T * 1.2, T], f: [x, y0 + T * 0.5, T, H / 2 - T * 0.8], b: [x + l - T, y0 + T * 0.5, T, H / 2 - T * 0.8], e: [x, m + T * 0.3, T, H / 2 - T * 0.8], c: [x + l - T, m + T * 0.3, T, H / 2 - T * 0.8] }[s]; c.fillRect(p[0] - (y0 + H - p[1]) * -0.07, p[1], p[2], p[3]); };
  const cells = []; for (const ch of sum.text) { if (ch === '.') cells[cells.length - 1][1] = true; else cells.push([ch, false]); } if (!sum.text.includes('.')) cells[cells.length - 1][1] = !sum.error;
  for (let i = 0; i <= DIGITS; i++) { const x = w - W * (i + 1.15), q = cells[cells.length - 1 - i]; for (const s of 'abcdefg') seg(x, s, !!q && (SEG[q[0]] ?? '').includes(s)); if (q?.[1]) { c.fillStyle = 'rgba(28,32,30,.90)'; c.fillRect(x + W * 0.72, y0 + H - T, T, T); } }
  if (sum.op) { c.fillStyle = 'rgba(28,32,30,.85)'; c.font = `700 ${Math.round(h * 0.26)}px Arial`; c.textAlign = 'left'; c.textBaseline = 'top'; c.fillText(sum.op, 5, h * 0.04); }
}

// A slow tune: four bars of chords and a melody, MIDI numbers, eighth notes at 78 beats per minute.
const CHORDS = [[45, 60, 64, 67], [50, 60, 65, 69], [43, 59, 62, 65], [48, 59, 64, 67]], TUNE = [76, 0, 74, 72, 0, 71, 72, 0, 69, 0, 72, 74, 0, 72, 69, 0, 71, 0, 74, 71, 0, 69, 67, 0, 71, 72, 0, 67, 64, 0, 0, 0], STEP = 60 / 78 / 2, hz = (m) => 440 * 2 ** ((m - 69) / 12);

export default {
  name: 'gadget_desk',
  setup(node, hs, sys) {
    this.sys = sys; this.kind = hs.kind; this.parts = {}; this.keys = []; this.off = []; this.linked = false; this.wait = 0; this.t = 0; this.last = -1; this.release = 0; this.finger = null; let seed = 1 + ([...String(node.userData?.id ?? node.name)].reduce((a, c) => (a * 33 + c.charCodeAt(0)) >>> 0, 5) % 99991); this.rand = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    node.traverse((n) => { const h = sys.hs(n); if (!h.part) return; this.parts[h.part] = n; if (h.joint === 'press') this.keys.push([h.part, n]); });
    if (this.kind === 'calculator') { const free = sys.input?.capture?.((e) => this.own(e)); if (free) this.off.push(free); this.sum = new Sum(); this.sum.show([0, 48.75, 342.1, 1080][Math.floor(this.rand() * 4)]); this.off.push(sys.events.on('grab', (e) => { if (e.node === this.node && !this.told) { this.told = true; sys.ui?.note?.('The number keys work, X multiplies, P adds, Enter gives the result', 5); } })); }
    if (this.kind === 'speaker') { this.on = false; this.volume = 5; this.step = 0; }
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.screen?.stop?.(); this.screen = null; this.on = false; },
  now() { return new Date(); },
  /** C, X and P are also crouch, lean and the camera: while the calculator is in the hand they belong to it alone. Everything else is asked for once per picture in update(). */
  own(e) { const { sys } = this; if (sys.grab?.held !== this.node || e.type !== 'keydown' || !/^Key[CXP]$/.test(e.code) || e.ctrlKey || e.metaKey || sys.input.enabled === false) return false; if (!e.repeat) this.push('k:' + CODES[e.code]); return true; },
  /** A press on one of the keys. */
  press(part) {
    if (this.kind === 'calculator') { this.sum.key(part.slice(2)); this.screen?.redraw(); }
    else if (this.kind === 'speaker') { if (part === 'play') this.play(!this.on); else { this.volume = Math.max(1, Math.min(10, this.volume + (part === 'up' ? 1 : -1))); this.sys.audio?.tone?.({ at: this.node, freq: 700 + 40 * this.volume, attack: 0.003, hold: 0.03, decay: 0.08, gain: 0.05 }); } }
    else if (this.kind === 'stapler') this.sys.audio?.play?.('latch_appliance', { at: this.node, gain: 0.30, rate: 1.9 });
  },
  play(on) { this.on = on; this.step = 0; this.beat = 0.35; for (const [i, m] of (on ? [72, 79] : [79, 72]).entries()) this.sys.audio?.tone?.({ at: this.node, freq: hz(m), attack: 0.004, hold: 0.05 + i * 0.05, decay: 0.2, gain: 0.05 }); },
  music() {
    const g = 0.012 * this.volume, tone = (m, o) => this.sys.audio?.tone?.({ at: this.node, freq: hz(m), type: 'sine', attack: 0.02, ...o }), i = this.step++ % 32, bar = i >> 3, beat = i & 7, soft = 0.8 + 0.4 * this.rand();
    if (beat === 0) tone(CHORDS[bar][0] + 12, { gain: g * 0.9, hold: STEP * 3, decay: 0.7, partials: [1, 0.35, 0.1] }); if (beat === 0 || beat === 3 || beat === 6) for (const m of CHORDS[bar].slice(1)) tone(m, { gain: g * (beat ? 0.30 : 0.42) * soft, hold: 0.10, decay: 0.75, partials: [1, 0.22, 0.05] });
    if (TUNE[i] && !(this.step > 32 && this.rand() < 0.14)) tone(TUNE[i], { gain: g * 0.62 * soft, attack: 0.008, hold: 0.08, decay: 0.6, partials: [1, 0.4, 0.12, 0.04] });
  },
  update(dt) {
    const { sys } = this;
    if (!this.linked && this.keys.every(([, n]) => sys.joints.of(n))) { this.linked = true; for (const [part, n] of this.keys) this.off.push(sys.joints.of(n).on('press', () => this.press(part))); }
    switch (this.kind) {
      case 'calculator': {
        if (!this.screen && !this.failed && this.parts.screen && sys.screen) {
          this.screen = sys.screen(this.parts.screen, 384, 112, (c) => lcd(c, 384, 112, this.sum), { hz: 0, strength: 0.03 }); this.failed = !this.screen; const m = this.screen?.material;
          if (m) { m.map = this.screen.texture; m.color.setRGB(1, 1, 1); m.roughness = 0.35; m.needsUpdate = true; }                                    // an LCD reflects, it does not shine
        }
        if (sys.grab?.held === this.node && sys.input?.pressed) for (const code in CODES) if (sys.input.pressed(code)) this.push('k:' + CODES[code]); break;
      }
      case 'router': if ((this.wait -= dt) > 0) return; this.busy = this.rand() < 0.94 ? this.busy : !this.busy; this.wait = (this.busy ? 0.05 : 0.16) + (this.busy ? 0.09 : 0.9) * this.rand(); for (const p of ['led_a', 'led_b']) { const l = this.parts[p]; if (l && this.rand() < 0.62) l.visible = !l.visible; } break;
      case 'speaker': if (!this.on) return; this.beat -= dt; let n = 0; while (this.beat <= 0 && n++ < 3) { this.music(); this.beat += STEP * (this.step & 1 ? 1.12 : 0.88); } break;
      case 'watch': { const d = this.now(), s = d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds(); if (s === this.last) return; this.last = s; for (const p in HANDS) { const h = this.parts[p]; if (h) h.rotation.set(0, -TAU * ((s % HANDS[p]) / HANDS[p]), 0); } sys.world?.touch?.(this.node); break; }                            // the dial looks along +y of three.js
    }
  },
  /** The thumb presses a key: the joint moves and does the rest. */
  push(part) { const k = this.keys.find((x) => x[0] === part), j = k && this.linked ? this.sys.joints.of(k[1]) : null; if (!j) { this.press(part); return; } if (this.finger) this.finger.finger(false); j.finger(true, 0.6); this.finger = j; this.release = 0.09; },
  fixed(h) { if (this.release > 0 && (this.release -= h) <= 0 && this.finger) { this.finger.finger(false); this.finger = null; } },
  interact(kind, ev) { if (kind !== 'use' || ev.tool !== true) return false; if (this.kind === 'speaker') { this.push('play'); return true; } if (this.kind === 'stapler') { this.push('arm'); return true; } return false; },
};
