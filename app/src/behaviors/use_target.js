// What a tool can work on: paper, cardboard, notes. {"behavior": "use_target"} says nothing by itself; when somebody holds a pen, scissors, a stapler or an eraser and
// presses the left button here, the tool gets the press, exactly as with the right button. A tool has can(ev): the word for the prompt, or null.
import { carryStuck, having } from './use_common.js';
export default {
  name: 'use_target',
  setup(node, hs, sys) { this.sys = sys; this.tool = null; },
  fixed() { carryStuck(this.sys); },
  ask(ev) { if (!ev?.held || ev.tool) return null; const b = having(this.sys, ev.held, 'can'); return b && b.can(ev) ? b : null; },
  prompt(ev) { if (!ev?.held) return null; const b = having(this.sys, ev.held, 'can'); return b?.can(ev) ?? null; },
  interact(kind, ev) {
    if (kind === 'drag' || kind === 'release') { const t = this.tool; if (kind === 'release') this.tool = null; return t ? t.interact(kind, ev) : false; }
    const b = this.ask(ev); if (!b) return false; ev.tool = true; if (b.interact(kind, ev)) { this.tool = kind === 'press' ? b : null; return true; } ev.tool = false; return false;
  },
};
