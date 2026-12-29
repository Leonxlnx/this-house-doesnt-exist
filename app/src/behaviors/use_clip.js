// Paper clips, fold-back clips, clothes pegs: they hold sheets together. {"behavior": "use_clip"}. In the hand, right button on paper: it goes over the nearest edge there and holds all sheets that lie
// on each other at this point (a paper clip up to 12, the others up to 30). Whoever takes the lowest sheet takes the whole bundle. Pull the clip off and they are single sheets again.
import * as THREE from 'three';
import { boxOf, carryStuck, isHeld, isPaper, labelOf, orient, recOf, sound, stickTo, tapped, unstick, v3 } from './use_common.js';

const _p = v3(), _d = v3();
export default {
  name: 'use_clip',
  setup(node, hs, sys) { this.sys = sys; const n = labelOf(sys, node); this.kind = /binder|fold/.test(n) ? 'binder' : /peg|pin$/.test(n) ? 'peg' : 'clip'; this.most = this.kind === 'clip' ? 12 : 30; this.holds = []; this.off = sys.events?.on?.('grab', (e) => { if (e.node === node) this.free(); else this.holds = this.holds.filter((q) => q !== e.node); }); },
  dispose() { this.off?.(); this.free(); unstick(this.sys, this.node, false); },
  free() { const l = this.holds.splice(0); if (l.length) sound(this.sys, 'clip', this.node, 0.7, 1.25); for (const n of l) unstick(this.sys, n); },
  sheet(ev) { const r = recOf(this.sys, ev?.node); return r && r.kind === 'prop' && isPaper(r) && !r.held && ev.distance < 1.7 && ev.normal?.y > 0.8 && r.bh.y < 0.006 ? r : null; },
  can(ev) { return this.sheet(ev) ? 'Clip together' : null; },
  /** Sheets below a point, from the top down. */
  stack(rec, point) { const out = [rec], seen = [this.node, rec.node]; _p.copy(point); for (let i = 1; i < this.most; i++) { const hit = this.sys.physics.raycast(_p.setY(point.y + 0.004), _d.set(0, -1, 0), 0.03, { exclude: seen }), r = hit?.rec; if (!r || r.kind !== 'prop' || !isPaper(r) || r.bh.y > 0.006 || r.held) break; out.push(r); seen.push(r.node); } return out; },
  interact(kind, ev) {
    const { sys, node } = this; if (kind === 'drag') return true; if (kind === 'release') { const w = this.wait; this.wait = null; if (w && tapped(ev)) this.put(w); return true; } if (!ev.tool || !isHeld(sys, node)) return false;
    if (kind === 'press') { if (!this.sheet(ev)) return false; this.wait = ev; return true; } return kind === 'use' && !sys.input?.down?.('Mouse2') ? this.put(ev) : false;
  },
  put(ev) {
    const { sys, node } = this, r = this.sheet(ev); if (!r) return false; const b = boxOf(r.node), l = r.node.worldToLocal(ev.point.clone()), x = Math.min(l.x - b.min.x, b.max.x - l.x), z = Math.min(l.z - b.min.z, b.max.z - l.z), a = x < z ? 'x' : 'z', o = a === 'x' ? 'z' : 'x', s = l[a] - b.min[a] < b.max[a] - l[a] ? -1 : 1, me = (this.box ??= boxOf(node)), c = me.getCenter(v3());
    // half its width stays inside the corner; the depth is what goes over the paper
    const half = (this.kind === 'peg' ? me.max.z - me.min.z : this.kind === 'binder' ? me.max.x - me.min.x : me.max.z - me.min.z) / 2; l[o] = Math.max(b.min[o] + half, Math.min(b.max[o] - half, l[o])); l[a] = (s < 0 ? b.min[a] : b.max[a]) - s * 0.012; const list = this.stack(r, r.node.localToWorld(l.clone())), low = list[list.length - 1], n = v3(0, 1, 0).transformDirection(r.node.matrixWorld), into = v3(); into[a] = -s; into.transformDirection(r.node.matrixWorld);
    l[a] = s < 0 ? b.min[a] : b.max[a]; const edge = r.node.localToWorld(l.setY(b.max.y)), under = low.p1.y + boxOf(low.node).min.y, thick = Math.max(0.0006, edge.y - under), mid = edge.clone().addScaledVector(n, -thick / 2), slant = (Math.random() - 0.5) * 0.12; let q, at, to;
    if (this.kind === 'clip') { q = orient(v3(1, 0, 0), into, v3(0, 1, 0), n); at = v3(c.x, me.min.y, c.z); to = edge.clone().addScaledVector(into, (me.max.x - me.min.x) / 2 - 0.0035).addScaledVector(n, -0.00045); } else if (this.kind === 'binder') { const t = me.max.x - me.min.x, H = t * 0.516; q = orient(v3(0, 1, 0), into, v3(0, 0, 1), n); at = v3(c.x, me.min.y + H, c.z); to = mid.addScaledVector(into, t * 0.36); } else { q = orient(v3(-1, 0, 0), into, v3(0, 0, 1), n); at = v3(me.min.x, c.y, c.z); to = mid.addScaledVector(into, 0.017); }
    q.premultiply(new THREE.Quaternion().setFromAxisAngle(n, slant)); if (isHeld(sys, node)) sys.grab.drop(); sys.physics.place(node, to.sub(at.applyQuaternion(q)), q); for (const p of list) if (p !== low) { stickTo(sys, p.node, low.node, { quiet: true }); this.holds.push(p.node); } stickTo(sys, node, low.node, { quiet: true }); sound(sys, 'clip', ev.point); this.count = list.length; return true;
  },
  fixed() { carryStuck(this.sys); },
};
