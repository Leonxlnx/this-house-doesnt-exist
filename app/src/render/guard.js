// A net under the newer parts of the material shader. A graphics card (or a mistake in here) that cannot build a program with one of them in it would
// leave its things black. So every new program with such a part is asked once, when it is ready anyway, whether it was linked. If one was not,
// the part is left out from then on, as '?no=<part>' does it, and the reason is reported. Costs one question per program.
// define, name in config.js. A program with two parts loses the first of them first
const PARTS = [['HL_BRUSHED', 'brushed'], ['HL_GLOW', 'glow'], ['HL_CLOTH', 'cloth'], ['HL_PANE', 'panes'], ['HL_LCD', 'screenglass'], ['HL_KEEP', 'screenglass'], ['MIRROR_OUT', 'mirrorout']];

export class Guard {
  constructor(sys, renderer, patches, mirrors = null) { this.sys = sys; this.renderer = renderer; this.patches = patches; this.mirrors = mirrors; this.asked = new WeakSet(); }

  /** Once per frame. Looks at one program at most: the answer comes from another process. */
  look() {
    const list = this.renderer.info?.programs, gl = this.renderer.getContext?.(); if (!list || !gl) return;
    for (const p of list) {
      if (this.asked.has(p)) continue;
      const key = String(p.cacheKey), hit = PARTS.find(([d]) => key.includes(d));
      if (!hit) { this.asked.add(p); continue; }
      if (!p.program || (p.isReady && !p.isReady())) continue;
      this.asked.add(p);
      if (gl.isContextLost() || gl.getProgramParameter(p.program, gl.LINK_STATUS) !== false) return;
      const log = String(gl.getProgramInfoLog(p.program) ?? '').slice(0, 600);
      if (hit[1] === 'mirrorout') this.mirrors?.leaveOut(hit[1]); else this.patches.leaveOut(hit[1]);
      this.sys.report?.(`render.${hit[1]}`, new Error(`left out, a shader with it did not link: ${log}`));
      return;
    }
  }
}
