// Digital clock: {"behavior":"led_clock"} on the prop, one mesh {"part":"figures"} with all segments of four digits. U of a corner = (digit * 8 + segment + 0.5) / 40, segments a..g, cell 32 = the two dots.
// Segments that are off collapse to a point, so the whole display stays one draw call. Shows the time of this computer, 12 hours.
const ON = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg'];

export default {
  name: 'led_clock',
  setup(node, hs, sys) {
    this.sys = sys; this.mesh = null; this.shown = ''; this.wait = 0; let part = null;
    node.traverse((n) => { if (!part && sys.hs(n).part === 'figures') part = n; });
    part?.traverse((n) => { if (n.isMesh && !this.mesh) this.mesh = n; });
    if (!this.mesh?.geometry?.attributes?.uv) { this.mesh = null; return; }
    const g = this.mesh.geometry = this.mesh.geometry.clone(), { uv, position: p } = g.attributes; this.own = g; this.cells = new Map(); this.home = [];
    for (let i = 0; i < p.count; i++) { const c = Math.floor(uv.getX(i) * 40); if (!this.cells.has(c)) this.cells.set(c, []); this.cells.get(c).push(i); this.home.push([p.getX(i), p.getY(i), p.getZ(i)]); }
    // segments that were off when the file was made lie behind the face: every segment takes the depth of the dots
    const dots = this.cells.get(32) ?? []; let lean = null;
    if (dots.length >= 4) { const h = dots.map((i) => this.home[i]).sort((a, b) => a[1] - b[1]), a = h[0], b = h[h.length - 1]; lean = (y) => a[2] + (b[2] - a[2]) * (y - a[1]) / Math.max(b[1] - a[1], 1e-9); }
    if (lean) for (const h of this.home) h[2] = lean(h[1]);
  },
  dispose() { this.own?.dispose?.(); this.own = null; this.mesh = null; },
  update(dt) {
    if (!this.mesh || (this.wait -= dt) > 0) return; this.wait = 1;
    const d = this.now ? this.now() : new Date(), h = d.getHours() % 12 || 12, m = d.getMinutes(), text = `${String(h).padStart(2, ' ')}${String(m).padStart(2, '0')}`;
    if (text === this.shown) return; this.shown = text; const p = this.mesh.geometry.attributes.position;
    for (const [c, ids] of this.cells) {
      const ch = text[c >> 3], on = c >= 32 || (ch !== ' ' && ON[+ch].includes('abcdefg'[c & 7])), f = this.home[ids[0]];
      for (const i of ids) { const v = on ? this.home[i] : f; p.setXYZ(i, v[0], v[1], v[2]); }
    }
    p.needsUpdate = true; this.sys.world?.touch?.(this.node);
  },
};
