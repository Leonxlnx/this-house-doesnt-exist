// Loose cushions of a sofa: {"behavior":"sofa_cushion","role":"seat"|"back","slot":1..3}, props. The sofa has an empty {"seat":true,"slot":n} per place.
// A click on a cushion that lies where it belongs sits down there. Holding the button takes the cushion out; one that lies somewhere else is
// picked up by a click like any other thing. Whoever sits sinks in: the cushions of that place give way and come back slowly.
const HOME = 0.09, TURN = 0.90;              // how far (metres, cosine) a cushion may have moved and still be a place to sit
const DEPTH = { seat: 0.052, back: 0.034 };  // metres the middle is pressed in
const WIDTH = { seat: [0.19, 0.17], back: [0.20, 0.17] };        // half size of the dent across and along
const SINK = 7, RISE = 1.5;                  // per second

export default {
  name: 'sofa_cushion',
  setup(node, hs, sys) {
    const { Vector3, Quaternion } = sys.THREE; this.sys = sys; this.role = hs.role === 'back' ? 'back' : 'seat'; this.slot = hs.slot ?? 0; this.dent = this.shown = 0; this.goal = 0; this.shape = null;
    this.home = { p: node.position.clone(), q: node.quaternion.clone(), parent: node.parent }; this.p = new Vector3(); this.q = new Quaternion(); this.seat = null;
    node.parent?.traverse((n) => { const h = sys.hs(n); if (!this.seat && h.seat && h.slot === this.slot) this.seat = n; });
    this.off = [sys.events.on('seat', (e) => { this.goal = e.node === this.seat && this.inPlace ? 1 : 0; }), sys.events.on('stand', () => { this.goal = 0; }), sys.events.on('grab', (e) => { if (e.node === this.node) this.goal = 0; })];
  },
  dispose() { for (const f of this.off) f(); this.off.length = 0; if (this.shape) { this.shape.mesh.geometry = this.shape.old; this.shape.geometry.dispose(); this.shape = null; } },
  /** Is it still on the sofa, where it was made? The pose is compared in the frame of the sofa, a prop may have been moved to another parent. */
  get inPlace() {
    const { node, home, p, q } = this; if (!home.parent) return false;
    if (node.parent === home.parent) { p.copy(node.position); q.copy(node.quaternion); } else { node.getWorldPosition(p); home.parent.worldToLocal(p); node.getWorldQuaternion(q); q.premultiply(home.parent.getWorldQuaternion(TMP(this)).invert()); }
    return p.distanceTo(home.p) < HOME && Math.abs(q.dot(home.q)) > TURN;
  },
  interact(kind, ev) {
    if (kind !== 'use' || ev.held || !this.seat || this.sys.player.seated === this.seat || !this.inPlace) return false;
    return this.sys.player.seat(this.seat) !== false;
  },
  prompt(ev) { return !ev?.held && this.seat && this.inPlace ? 'Sit down' : null; },

  update(dt) {
    if (this.goal === this.dent && this.dent === this.shown) return;
    this.dent += (this.goal - this.dent) * (1 - Math.exp(-dt * (this.goal > this.dent ? SINK : RISE))); if (Math.abs(this.goal - this.dent) < 0.003) this.dent = this.goal;
    if (Math.abs(this.dent - this.shown) > 0.012 || this.dent === this.goal) { this.shown = this.dent; this.press(this.dent); }
  },
  /** Own copy of the cover, made at the first use: `w` is the share of the dent at every vertex, on the side the person touches. */
  prepare() {
    let mesh = null; this.node.traverse((n) => { if (!mesh && n.isMesh && !n.name.startsWith('col_')) mesh = n; }); if (!mesh) return false;
    const old = mesh.geometry, geometry = old.clone(), P = geometry.attributes.position, N = geometry.attributes.normal, n = P.count, p = new Float32Array(n * 3), m = new Float32Array(n * 3), w = new Float32Array(n), gx = new Float32Array(n), gz = new Float32Array(n), { BufferAttribute } = this.sys.THREE;
    old.computeBoundingBox(); const b = old.boundingBox, [sx, sz] = WIDTH[this.role], cx = (b.min.x + b.max.x) / 2, cz = (b.min.z + b.max.z) / 2 + (this.role === 'seat' ? 0.06 : 0.02), top = b.max.y, low = b.min.y, depth = DEPTH[this.role];
    for (let i = 0; i < n; i++) {
      const x = P.getX(i), y = P.getY(i), z = P.getZ(i), u = (x - cx) / sx, v = (z - cz) / sz, h = (y - low) / (top - low), up = Math.min(1, Math.max(0, (h - 0.35) / 0.4)), g = Math.exp(-(u * u + v * v) * 0.5) * up * depth;
      p[3 * i] = x; p[3 * i + 1] = y; p[3 * i + 2] = z; w[i] = g; gx[i] = (g * u) / sx; gz[i] = (g * v) / sz;                 // height of the dent and its slope
      if (N) { m[3 * i] = N.getX(i); m[3 * i + 1] = N.getY(i); m[3 * i + 2] = N.getZ(i); }
    }
    geometry.setAttribute('position', new BufferAttribute(p.slice(), 3)); if (N) geometry.setAttribute('normal', new BufferAttribute(m.slice(), 3));
    geometry.boundingSphere = old.boundingSphere?.clone() ?? null; this.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); mesh.geometry = geometry; this.shape = { mesh, old, geometry, p, m, w, gx, gz, n }; return true;
  },
  press(k) {
    if (!this.shape && !this.prepare()) return; const { geometry, p, m, w, gx, gz, n } = this.shape, P = geometry.attributes.position, N = geometry.attributes.normal, a = P.array, b = N?.array;
    for (let i = 0, j = 0; i < n; i++, j += 3) {
      a[j + 1] = p[j + 1] - w[i] * k; if (!b) continue;
      const ny = m[j + 1], x = m[j] - ny * gx[i] * k, z = m[j + 2] - ny * gz[i] * k, l = 1 / (Math.sqrt(x * x + ny * ny + z * z) || 1); b[j] = x * l; b[j + 1] = ny * l; b[j + 2] = z * l;
    }
    P.needsUpdate = true; if (N) N.needsUpdate = true; this.sys.world?.touch?.(this.node);
  },
};
const TMP = (self) => (self.tmp ??= new self.sys.THREE.Quaternion());
