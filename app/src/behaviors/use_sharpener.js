// Pencil sharpener. {"behavior": "use_sharpener"}. A pencil in the hand, click on the sharpener: the pencil goes in and is turned; shavings fall out, and it writes a thin line again (use_write gets
// blunter with every metre). The hole is the round island on one end of the little block.
import * as THREE from 'three';
import { Steer, boxOf, having, islands, orient, propOf, sound, v3 } from './use_common.js';
import { little } from './use_little.js';

const TURNS = 3.4, TIME = 1.5, IN = 0.16;            // turns of the pencil, seconds, how deep it goes (share of 6.5 cm: about 1 cm)
const _p = v3(), _d = v3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
export default {
  name: 'use_sharpener',
  setup(node, hs, sys) { this.sys = sys; this.job = null; this.full = 0; },
  dispose() { this.job?.steer.stop(); this.job = null; },
  learn() { if (this.hole) return; const b = boxOf(this.node), s = b.getSize(v3()), k = s.x >= s.z ? 'x' : 'z', ring = islands(this.node).find((e) => { const q = e.box.getSize(_p); return q[k] < 0.003 && q.y > 0.004 && Math.abs(q.y - q[k === 'x' ? 'z' : 'x']) < 0.0015; }), side = ring ? Math.sign(ring.box.getCenter(_d)[k] - b.getCenter(v3())[k]) || 1 : 1; this.out = v3(); this.out[k] = side; this.hole = ring ? ring.box.getCenter(v3()) : b.getCenter(v3()); this.hole[k] = side > 0 ? b.max[k] : b.min[k]; },
  prompt(ev) { return ev?.held && having(this.sys, ev.held, 'sharpen')?.wood ? 'Sharpen' : null; },
  interact(kind, ev) {
    if (kind !== 'use' || ev.tool || !ev.held || this.job) return false; const { sys } = this, w = having(sys, ev.held, 'sharpen'); if (!w?.wood) return false; w.learn(); this.learn(); const steer = new Steer(sys); if (!steer.start(ev.held, w.tip, { speed: 1.1 })) return false; this.job = { steer, w, t: 0, there: false, tick: -1, chips: 0 }; return true;
  },
  fixed(h) {
    const j = this.job; if (!j) return; const { sys, node } = this; if (!j.steer.on || !node.parent) { j.steer.stop(); this.job = null; return; } node.updateWorldMatrix(true, false); _d.copy(this.out).transformDirection(node.matrixWorld); _p.copy(this.hole).applyMatrix4(node.matrixWorld); if (j.there) j.t += h; else if (j.steer.err < 0.004) j.there = true;
    const k = Math.min(1, j.t / TIME), a = k * TURNS * 2 * Math.PI; orient(j.w.from, _d, null, null, _q).premultiply(_q2.setFromAxisAngle(_d, a)); j.steer.aim(_p.addScaledVector(_d, j.there ? -0.065 * IN * Math.min(1, j.t / 0.2) : 0.004), _q); j.steer.fixed(h);
    const n = Math.floor(k * TURNS * 2); if (j.there && n !== j.tick) { j.tick = n; sound(sys, 'sharpen', node, 0.8 + 0.3 * Math.random(), 0.9 + 0.2 * Math.random()); const at = node.localToWorld(boxOf(node).getCenter(v3())).add(v3(0, 0.008, 0)); sys.fx?.crumbs?.({ at, count: 3, size: 0.0012, speed: 0.10, color: '#c9a77a', area: 0.006 }); if (n > 0 && n % 2 === 0 && j.chips++ < 3) { const r = little(sys, 'shaving', at.add(v3(0, 0.006, 0)), { seed: 5 + this.full++ }); r?.body.setLinvel({ x: (Math.random() - 0.5) * 0.25, y: 0.25, z: (Math.random() - 0.5) * 0.25 }, true); } }
    if (k >= 1) { j.w.sharpen(); j.steer.stop(); this.job = null; propOf(sys, node)?.body?.wakeUp(); }
  },
};
