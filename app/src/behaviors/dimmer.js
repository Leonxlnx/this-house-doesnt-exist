// Wall dimmer with a memory: {"behavior":"dimmer","group":"<light group>"} on the plate or on the knob itself, the knob is the rotary or slide
// joint in it. Turning it dims. A click switches off and brings back the brightness it had. (A joint with "light" in its hs is driven by the
// engine and needs no behaviour; do not give it both.)
const LOW = 0.04;                            // below this share of the way the light is off
const FADE = 0.45;                           // seconds a click takes to dim up or down

export default {
  name: 'dimmer',
  setup(node, hs, sys) {
    this.sys = sys; this.id = hs.group ?? null; this.knob = null; this.last = hs.level ?? 0.75; this.quiet = false; this.fading = false; this.off = []; this.nodes = [];
    node.traverse((n) => { const k = sys.hs(n).joint; if (k === 'rotary' || k === 'slide') this.nodes.push(n); });
    if (this.id) this.off.push(sys.events.on('light', (e) => { if (e.id === this.id && !this.quiet) this.follow(e.level); }));
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; },
  get group() { return this.sys.lights.group(this.id); },
  update() {
    if (this.knob) { const l = this.group.goal ?? 0; if (l > 0.1 && !this.fading) this.last = l; return; }          // what is remembered is a brightness somebody left it at, not one the light passed on the way (a change of the time of day sets it twice in one moment)
    if (!this.id || !this.nodes.length) return; const j = this.sys.joints.of(this.nodes[0]); if (!j) return;
    this.knob = j; this.follow(this.group.level || 0);
    this.off.push(j.on('change', () => { if (this.quiet) return; const l = j.open01 < LOW ? 0 : j.open01; if (l > 0.1) this.last = l; this.quiet = true; this.group.set(l, 0.05); this.quiet = false; }));
  },
  follow(level) { const j = this.knob; if (!j || Math.abs(j.open01 - level) < 0.02) return; this.quiet = true; j.set(j.min + (j.max - j.min) * level); this.quiet = false; },
  interact(kind, ev) {
    const j = this.knob; if (kind !== 'use' || !j || ev.held) return false;
    const keep = this.last, to = j.open01 > LOW ? 0 : keep, way = Math.abs(to - j.open01) * (j.max - j.min);
    this.fading = true; j.target(j.min + (j.max - j.min) * to, { speed: Math.max(way / FADE, 1e-3), done: () => { this.last = keep; this.fading = false; } });          // passing the low end must not be remembered
    return true;
  },
  prompt(ev) { return !this.knob || ev?.held ? null : this.knob.open01 > LOW ? 'Turn off light' : 'Turn on light'; },
};
