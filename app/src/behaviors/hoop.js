// Basketball hoop at the driveway. The net is made of cords (fx.cloth, kind "net") when somebody comes near; balls that fall through the ring are counted and swish.
//   {"behavior": "hoop"} on the root, part "ring" = Empty at the middle of the ring {"r": radius on which the cords hang, "inner": free radius}.
// A throw that would land less than half a metre beside the ring is led in by half of that: aiming with a phone in the hand is harder than with two hands. Nothing else is helped, the rim and the board decide.
import * as THREE from 'three';
import { clamp, hsOf, partsOf, play } from './kitchen_util.js';

const NEAR = 24, G = 9.81, LEAD = 0.5, BESIDE = 0.5, FAR = 9;       // metres: net is there; gravity; share of the miss that is taken away; largest miss; throws from further away are nobody's business
const c = new THREE.Vector3(), p = new THREE.Vector3();

export default {
  name: 'hoop',
  setup(node, hs, sys) {
    this.sys = sys; this.ring = partsOf(sys, node).get('ring') ?? null; const h = this.ring ? hsOf(sys, this.ring) : {}; this.r = h.r ?? 0.2326; this.inner = h.inner ?? 0.2286; this.net = null; this.t = 0; this.close = false; this.count = 0; this.row = 0; this.last = -99; this.balls = new Map(); this.other = new WeakSet(); this.placed = false;
  },
  dispose() { this.net?.dispose?.(); this.net = null; this.balls.clear(); },
  update(dt) {
    if (!this.ring) return; if (!this.placed) { this.ring.getWorldPosition(c); this.at = c.clone(); this.placed = true; }
    if ((this.t -= dt) <= 0) { this.t = 0.4; this.close = !this.sys.camera || this.sys.camera.position.distanceTo(this.at) < NEAR; if (this.close && !this.net) this.net = this.sys.fx?.cloth?.({ at: this.ring, kind: 'net', ring: this.r, size: [0.5, 0.42], radius: 0.0026, color: '#ddd8cb' }) ?? null; }          // greyed by two summers
    const moving = this.sys.physics?.active; if (!this.close || !moving) return; for (const r of moving) if (!this.other.has(r)) this.watch(r);          // only what moves: looking for balls in the whole street cost 2 ms a picture
  },
  /** One look per picture at every ball in the air. */
  watch(rec) {
    const r = rec.bh ? Math.max(rec.bh.x, rec.bh.y, rec.bh.z) : rec.radius ?? 0; if (rec.kind !== 'prop' || !(r > 0.085 && r < 0.14) || !/ball/i.test(rec.hs?.name ?? rec.node.name ?? '')) { this.other.add(rec); return; }
    if (rec.p1 && (Math.abs(rec.p1.x - this.at.x) > FAR + r || Math.abs(rec.p1.z - this.at.z) > FAR + r || Math.abs(rec.p1.y - this.at.y + 0.6) > 4 + r)) return; let b = this.balls.get(rec.node); if (!b) this.balls.set(rec.node, (b = { y: NaN, x: 0, z: 0, led: false, held: false, from: 0 })); const v = rec.lv; rec.node.getWorldPosition(p); const { at } = this;
    if (rec.held) { b.held = true; b.led = false; b.y = NaN; return; }
    if (b.held) { b.held = false; b.from = Math.hypot(p.x - at.x, p.z - at.z); }
    if (!b.led && v && b.from > 0.9 && b.from < FAR && v.y > 1) { b.led = true; this.lead(rec, v); }
    if (b.y > at.y && p.y <= at.y) { const f = (b.y - at.y) / (b.y - p.y), x = b.x + (p.x - b.x) * f, z = b.z + (p.z - b.z) * f; if (Math.hypot(x - at.x, z - at.z) < this.inner - r * 0.55) this.score(rec, v); }
    if (v && v.lengthSq?.() < 0.05) { b.led = false; b.from = 0; } b.x = p.x; b.y = p.y; b.z = p.z;
  },
  /** Where does it come down at the height of the ring? */
  lead(rec, v) {
    const { at } = this, up = v.y, d = up * up - 2 * G * (at.y - p.y); if (d <= 0 || !rec.body) return; const t = (up + Math.sqrt(d)) / G, x = at.x - (p.x + v.x * t), z = at.z - (p.z + v.z * t), miss = Math.hypot(x, z); if (miss > BESIDE || miss < 0.02) return;
    const l = rec.body.linvel(); rec.body.setLinvel({ x: l.x + (x * LEAD) / t, y: l.y, z: l.z + (z * LEAD) / t }, true);
  },
  score(rec, v) {
    const now = this.sys.time ?? 0; this.row = now - this.last < 25 ? this.row + 1 : 1; this.last = now; this.count++; const fast = clamp((v?.length?.() ?? 3) / 5); play(this.sys, 'cloth', this.ring, 0.5 + 0.4 * fast, 1.5);
    this.sys.events?.emit?.('score', { node: this.node, ball: rec.node, count: this.count, row: this.row }); if (this.row === 3 || (this.row > 3 && this.row % 5 === 0)) this.sys.ui?.note?.(`${this.row} in a row`, 2);
  },
};
