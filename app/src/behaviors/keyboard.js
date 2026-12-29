// Mechanical keyboard, {"behavior":"keyboard"}: every key is a press joint with its KeyboardEvent.code. A key clicks where it is pressed, long keys sound deeper, no two strokes are alike.
// E sits down to the computer it belongs to (computer.js); without a computer the keys can still be played with a free pointer (interact/play.js).
const DEEP = { Space: 0.74, Enter: 0.86, Backspace: 0.88, ShiftLeft: 0.85, ShiftRight: 0.84, Tab: 0.92, CapsLock: 0.90 };

export default {
  name: 'keyboard',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.keys = []; this.byCode = new Map(); this.off = []; this.n = 0; this.r = 1; node.traverse((n) => { const h = sys.hs(n); if (h?.code) this.keys.push([n, h.code]); }); },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.byCode.clear(); },
  pc() { return (this.sys.byBehavior?.('computer') ?? []).find((c) => c.role === 'main') ?? null; },
  /** Joint of a key, used by the computer: a typed key goes down here as well. */
  keyOf(code) { return this.byCode.get(code) ?? null; },
  rand() { this.r = (this.r * 16807) % 2147483647; return this.r / 2147483647; },
  sound(node, code, down) { const base = (DEEP[code] ?? 1) * (0.95 + 0.10 * this.rand()); this.sys.audio?.play?.('key_press', { at: node, gain: (down ? 0.42 : 0.16) * (0.85 + 0.3 * this.rand()), rate: down ? base : base * 1.32 }); },
  update() {
    if (this.n >= this.keys.length) return; const end = Math.min(this.n + 20, this.keys.length);                                                       // twenty keys per frame, nobody waits for them
    for (; this.n < end; this.n++) { const [n, code] = this.keys[this.n], j = this.sys.joints?.of?.(n); if (!j) return; this.byCode.set(code, j); this.off.push(j.on('press', () => { this.sound(n, code, true); this.pc()?.typed(code); }), j.on('release', () => this.sound(n, code, false))); }
  },
  interact(kind, ev) { if (kind !== 'use' || ev?.held) return false; const pc = this.pc(); if (pc && ev?.part === 'key' && pc.enter()) return true; if (ev?.part !== 'key') return false; return this.sys.play?.enter?.(ev.node ?? this.node) === true; },
  prompt(ev) { if (ev?.held) return null; if (this.pc()?.mode) return ''; return ev?.part === 'key' ? 'Press key, E to use computer' : null; },
};
