// Key rack: with keys in the hand a click hangs the ring on the hook that is nearest to the click and free. The keys hang down and swing out. They stay
// there until somebody takes them or something knocks them off. Hooks: nodes with {"socket": "key"}, the lowest place where a ring rests.
import { THREE, clamp, hsOf, play } from './kitchen_util.js';
import { orient, touch } from './use_common.js';

const DOWN = new THREE.Vector3(0, -1, 0), a = new THREE.Vector3(), b = new THREE.Vector3(), q = new THREE.Quaternion(), RING = 0.0135, NEAR = { x: 0.045, y: 0.055, z: 0.045 }, STILL = { x: 0, y: 0, z: 0 }, KNOCK = 0.03;          // N s that push a ring off its hook

export default {
  name: 'key_rack',
  setup(node, hs, sys) {
    this.sys = sys; this.hooks = []; node.traverse((n) => { const s = hsOf(sys, n).socket; if (s === 'key' || s === 'key_hook') this.hooks.push(n); }); this.hung = []; node.updateWorldMatrix(true, true); this.out = new THREE.Vector3(0, 0, 1).transformDirection(node.matrixWorld);
    const o = sys.events?.on?.('grab', (e) => { const i = this.hung.findIndex((h) => h.node === e?.node); if (i >= 0) this.free(i); }); this.off = typeof o === 'function' ? o : null;
  },
  isKeys(node) { if (!node) return false; const h = hsOf(this.sys, node); return !!h.key || [].concat(h.behavior ?? []).includes('use_keys') || /\bkeys?\b/i.test(h.name ?? ''); },
  /** The free hook nearest to a point. */
  hook(p) { let best = null, d = 1e9; for (const n of this.hooks) { n.getWorldPosition(a); const l = a.distanceTo(p); if (l < d && !this.taken(n, a)) { d = l; best = n; } } return best; },
  taken(n, at) { if (this.hung.some((h) => h.hook === n)) return true; let there = false; b.copy(at); b.y -= 0.03; this.sys.physics?.inside?.(b, NEAR, (r) => { if (!r.held) there = true; }); return there; },
  hang(node, hook) {
    const { sys } = this, ph = sys.physics; if (!ph?.recOf || !hook) return false; if (sys.grab?.held === node) sys.grab.drop(); const r = ph.recOf(node); if (!r?.body) return false; if (this.home(node, r)) return true; hook.getWorldPosition(a);
    const k = sys.interact?.registry?.byNode?.get?.(node)?.find((i) => i.behavior === 'use_keys'), known = k?.learn?.() && k.keys?.length; let c = null;
    if (known) { let x = 0, y = 0; for (const e of k.keys) { x += Math.cos(e.a); y += Math.sin(e.a); } const l = Math.hypot(x, y) || 1; orient(k.n, this.out, b.copy(k.u).multiplyScalar(x / l).addScaledVector(k.w, y / l), DOWN, q); c = k.c; a.y += 0.001 - RING; } else { b.copy(r.bh); const thin = b.x <= b.y && b.x <= b.z ? [1, 0, 0] : b.y <= b.z ? [0, 1, 0] : [0, 0, 1], long = b.x >= b.y && b.x >= b.z ? [1, 0, 0] : b.z >= b.y ? [0, 0, 1] : [0, 1, 0]; orient(new THREE.Vector3(...thin), this.out, new THREE.Vector3(...long), DOWN, q); c = r.bc; a.y -= Math.max(b.x, b.y, b.z) - 0.004; }
    b.copy(c).applyQuaternion(q); a.sub(b); ph.place(node, a, q); r.body.setLinvel(STILL, true); r.body.setAngvel(STILL, true); this.lock(r.body, true); if (known) k.lying = true;
    const h = { node, hook, r, off: null, hit: 0, k: known ? k : null, t: 0, down: known ? b.copy(DOWN).applyQuaternion(q.clone().invert()).clone() : null }; h.off = ph.contacts?.(node, (e) => { if (h.t > 0.3 && (e.impulse ?? 0) > KNOCK) h.hit = 1; }) ?? null; this.hung.push(h); play(sys, 'keys_jingle', node, 0.6); return true;
  },
  /** Things with `"hang"` in their metadata have a nail of their own, tumble.js looks after them: back to it when it is on this rack. */
  home(node, r) { const H = this.sys.tumble?.hung?.get?.(r); if (!H?.back || !H.nail || H.joint || H.nail.distanceTo(this.node.getWorldPosition(b)) > 0.5) return false; q.copy(H.level); a.copy(H.nail).sub(b.copy(H.local).applyQuaternion(q)); this.sys.physics.place(node, a, q); H.back(); if (!H.joint) return false; play(this.sys, 'keys_jingle', node, 0.6); return true; },
  /** It hangs on the hook by itself: the body can neither move nor turn until it is taken or hit. */
  lock(b, on) { b.lockTranslations?.(on, true); b.lockRotations?.(on, true); },
  free(i) { const h = this.hung[i]; this.hung.splice(i, 1); h.off?.(); if (h.r.body?.isValid?.()) this.lock(h.r.body, false); if (h.k) h.k.lying = false; },
  update(dt) {
    for (let i = this.hung.length - 1; i >= 0; i--) {
      const h = this.hung[i], b0 = h.r.body; if (!h.node.parent || !b0?.isValid?.() || h.r.held) { this.free(i); continue; } if (h.hit) { this.free(i); play(this.sys, 'keys_drop', h.node, 0.3); continue; }              // knocked off
      if (h.t > 4) continue; h.t += dt; if (!h.k) continue; const { u, w, n } = h.k, to = Math.atan2(h.down.dot(w), h.down.dot(u)), s = 0.32 * Math.exp(-h.t * 1.5) * Math.cos(h.t * 14) * clamp(4 - h.t);
      for (const e of h.k.keys) { const turn = to - e.a + e.spread * 0.8 + s * (1 + e.spread); e.x = Math.atan2(Math.sin(turn), Math.cos(turn)); e.g.quaternion.setFromAxisAngle(n, e.x); touch(this.sys, e.g); }
    }
  },
  interact(kind, ev) { if (kind !== 'use' || !this.isKeys(ev.held)) return false; const h = this.hook(ev.point); return h ? this.hang(ev.held, h) : false; },
  prompt(ev) { return this.isKeys(ev.held) && this.hook(ev.point) ? 'Hang up the keys' : null; },
  dispose() { for (let i = this.hung.length - 1; i >= 0; i--) this.free(i); this.off?.(); },
};
