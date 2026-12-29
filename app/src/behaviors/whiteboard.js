// Whiteboard, {"behavior":["whiteboard","use_target"],"write":true}: what a marker writes here stays wet enough to be wiped. Every stroke on its Ink (use_ink.js) is marked soft, then use_eraser.js takes it off like pencil.
// The writing that is there since May belongs to the picture of the board: it has dried in and stays, everybody knows that.
import { Ink } from './use_ink.js';

export default {
  name: 'whiteboard',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.next = 0; this.seen = new WeakSet(); },
  update() {
    const { sys } = this; if (sys.time < this.next) return; this.next = sys.time + 0.25; const ink = Ink.of(sys, this.node, false); if (!ink?.faces) return;
    for (const f of ink.faces.values()) for (let i = f.strokes.length - 1; i >= 0; i--) { const s = f.strokes[i]; if (this.seen.has(s)) break; s.soft = true; this.seen.add(s); }
  },
  prompt() { return null; },
};
